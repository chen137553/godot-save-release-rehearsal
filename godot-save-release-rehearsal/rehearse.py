"""Run one native Windows save handoff. Only use trusted, instrumented releases."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import tempfile
import uuid

VERSION = "0.1.0"
CODES = {
    "passed": 0, "progress_mismatch": 1, "launch_failed": 2, "timeout": 3,
    "isolation_failed": 4, "protocol_error": 5, "game_error": 6,
}


class Failure(Exception):
    def __init__(self, kind, expected, actual):
        self.kind, self.expected, self.actual = kind, expected, actual


def require(ok, kind, expected, actual):
    if not ok:
        raise Failure(kind, expected, actual)


def fingerprint(exe):
    """Only inspect the supplied package. Never parse or copy save files."""
    try:
        with exe.open("rb") as stream:
            header = stream.read(64)
            stream.seek(int.from_bytes(header[60:64], "little"))
            x64 = header[:2] == b"MZ" and stream.read(6) == b"PE\x00\x00\x64\x86"
            require(exe.suffix.lower() == ".exe" and x64, "launch_failed", "windows_x64", "invalid_exe")
            stream.seek(0)
            info = {"exe_sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
        pack = exe.with_suffix(".pck")
        if pack.is_file():
            with pack.open("rb") as stream:
                info["pck_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        return info
    except OSError:
        raise Failure("launch_failed", "readable_package", "package_unavailable") from None


def inspect_tree(folder):
    """Reject reparse points before following any directory in the test profile."""
    files = 0
    for path in folder.iterdir():
        meta = path.lstat()
        require(not meta.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                "isolation_failed", "plain_tree", "reparse_point")
        if stat.S_ISDIR(meta.st_mode):
            files += inspect_tree(path)
        else:
            files += 1
    return files


def checked_user(root, value):
    # The game sends only the portion below APPDATA, after comparing both Godot APIs.
    require(isinstance(value, str) and value and "\\" not in value and ":" not in value
            and all(part not in ("", ".", "..") for part in value.split("/")),
            "isolation_failed", "relative_user_dir", "unsafe_user_dir")
    roaming = root / "roaming"
    path = roaming / value
    resolved = path.resolve()
    require(path.is_dir() and resolved.is_relative_to(roaming) and resolved != roaming,
            "isolation_failed", "directory_inside_profile", "unconfirmed_directory")
    return path


def launch(exe, phase, env, root, timeout, event):
    cmd = [exe, "--headless", "--no-header", "--", "--rehearse", phase]
    try:
        child = subprocess.Popen(
            cmd, env=env, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except OSError:
        raise Failure("launch_failed", "started", "os_launch_error") from None
    with child:
        event["pid"] = child.pid
        try:
            out, err = child.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            child.kill()
            child.communicate()
            event["terminated"] = True
            event["exit_code"] = child.returncode
            raise Failure("timeout", "exit_before_deadline", "deadline_exceeded") from None
        event["exit_code"] = child.returncode
    require(child.returncode == 0, "game_error", 0, child.returncode)
    require(b"ERROR:" not in err, "game_error", "clean_runtime", "runtime_error")
    # Never put raw output, filenames, error text, or arbitrary child JSON in a report.
    messages = [line[6:] for line in out.splitlines() if line.startswith(b"TRIAL ")]
    require(len(messages) == 1, "protocol_error", "one_reply", "missing_or_multiple")
    try:
        reply = json.loads(messages[0])
    except (ValueError, RecursionError):
        raise Failure("protocol_error", "json_reply", "malformed_reply") from None
    require(isinstance(reply, dict) and reply.get("phase") == phase
            and reply.get("pid") == child.pid and reply.get("release") is True,
            "protocol_error", "live_release_reply", "wrong_process_phase_or_build")
    return reply


def check_progress(report, stage, observation, status, lit):
    report["stage"] = stage
    require(isinstance(observation, dict) and observation.get("status") in
            ("saved", "loaded", "missing", "error")
            and type(observation.get("has_compass")) is bool and type(observation.get("beacon_lit")) is bool,
            "protocol_error", "game_observation", "invalid_observation")
    expected = {"status": status, "has_compass": True, "beacon_lit": lit}
    actual = {key: observation[key] for key in expected}
    report["checks"].append({"stage": stage, "expected": expected, "actual": actual})
    if actual != expected:
        kind = "game_error" if actual["status"] == "error" else "progress_mismatch"
        raise Failure(kind, expected, actual)


def exercise(report, paths, root, timeout):
    env = os.environ.copy()
    for key, name in (("APPDATA", "roaming"), ("LOCALAPPDATA", "local"),
                      ("USERPROFILE", "profile"), ("TEMP", "tmp"), ("TMP", "tmp")):
        directory = root / name
        directory.mkdir(exist_ok=True)
        env[key] = str(directory)
    env["TRIAL_ROOT"] = str(root)
    users = {}

    def run(build, phase):
        report["stage"] = f"{build}.{phase}"
        package = report["packages"][build]
        expected_user = users.get(build, "")
        if phase != "probe":
            inspect_tree(root)
            checked_user(root, expected_user)
        event = {"stage": report["stage"], "exit_code": None}
        report["processes"].append(event)
        data = launch(paths[build], phase, dict(env, TRIAL_EXPECTED_USER=expected_user),
                      root, timeout, event)
        files = inspect_tree(root)
        user = data.get("user")
        checked_user(root, user)
        engine, version = data.get("engine"), data.get("version")
        require(isinstance(engine, str) and re.fullmatch(
                    r"4\.[0-9]+(\.[0-9]+)?-(stable|rc[0-9]+|beta[0-9]+) \((official|custom_build)\)", engine)
                and isinstance(version, str) and re.fullmatch(r"v?[0-9]+(\.[0-9]+){0,3}", version),
                "protocol_error", "release_versions", "invalid_version")
        if phase == "probe":
            require(files == 0, "isolation_failed", "no_files_before_seed", "early_file")
            users[build] = user
            package.update(godot=engine, version=version)
            event.update(user_inside_root=True, files_after_probe=files)
        else:
            require(user == expected_user, "isolation_failed", "probed_directory", "directory_changed")
            require((engine, version) == (package["godot"], package["version"]),
                    "protocol_error", "probed_build", "version_changed")
        return data

    for build in ("v1", "v2"):
        run(build, "probe")
    same = checked_user(root, users["v1"]).samefile(checked_user(root, users["v2"]))
    report["same_user_dir"] = same

    seed = run("v1", "seed")
    check_progress(report, "v1.save", seed.get("save"), "saved", False)
    report["v1_user_files_after_save"] = inspect_tree(checked_user(root, users["v1"]))
    require(report["v1_user_files_after_save"] > 0,
            "game_error", "file_after_save", "no_user_file")

    # A different directory is safe inside the root. Let V2 actually try to load.
    upgrade = run("v2", "upgrade")
    check_progress(report, "v2.load", upgrade.get("load"), "loaded", False)
    require(same, "isolation_failed", "same_user_dir", "different_user_dir")
    check_progress(report, "v2.save", upgrade.get("save"), "saved", True)

    restart = run("v2", "restart")
    check_progress(report, "v2.restart.load", restart.get("load"), "loaded", True)


def rehearse(old, new, timeout=15):
    report = {
        "tool_version": VERSION, "run_id": uuid.uuid4().hex,
        "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "windows": platform.win32_ver()[1], "python": platform.python_version(),
        "timeout_seconds": timeout, "packages": {}, "processes": [], "checks": [],
        "stage": "setup", "failure_stage": None,
    }
    try:
        require(os.name == "nt", "launch_failed", "windows", "other_host")
        paths = {"v1": old.absolute(), "v2": new.absolute()}
        for build, path in paths.items():
            report["stage"] = f"{build}.launch"
            report["packages"][build] = fingerprint(path)
        require(not old.samefile(new), "launch_failed", "two_packages", "same_executable")
        report["stage"] = "isolation"
        with tempfile.TemporaryDirectory(prefix=".trial-", dir=Path(__file__).resolve().parent) as tmp:
            exercise(report, paths, Path(tmp), timeout)
            report["stage"] = "cleanup"
        report["status"] = "passed"
    except Failure as failure:
        report.update(status=failure.kind, failure_stage=report["stage"],
                      expected=failure.expected, actual=failure.actual)
    except OSError:
        report.update(status="isolation_failed", failure_stage=report["stage"],
                      expected="accessible_temporary_profile", actual="filesystem_error")
    del report["stage"]
    report["exit_code"] = CODES[report["status"]]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("v1", type=Path)
    parser.add_argument("v2", type=Path)
    parser.add_argument("--timeout", type=float, default=15, help="seconds per process")
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("timeout must be a positive finite number")
    result = rehearse(args.v1, args.v2, args.timeout)
    print(json.dumps(result, indent=2))
    return result["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
