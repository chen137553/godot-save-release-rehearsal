"""Build the three Windows x64 examples from one copy of the game."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE / "example"
BUILDS = [
    ("v1", "Tidewatch", "1.0.0"),
    ("v2", "Tidewatch", "2.0.0"),
    ("renamed", "TidewatchRenamed", "2.0.0"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, default=HERE / ".tools/Godot_v4.8-stable_win64.exe")
    parser.add_argument("--template", type=Path, default=HERE / ".tools/windows_release_x86_64.exe")
    args = parser.parse_args()
    if not args.godot.is_file() or not args.template.is_file():
        parser.error("provide the Godot editor and matching Windows x64 release template")
    with tempfile.TemporaryDirectory(dir=HERE, prefix=".export-") as tmp:
        project = Path(tmp) / "game"
        project.mkdir()
        for ext in ("*.gd", "*.tscn", "project.godot"):
            for src in EXAMPLE.glob(ext):
                shutil.copyfile(src, project / src.name)
        preset = (EXAMPLE / "export_presets.cfg").read_text(encoding="utf-8")
        template = json.dumps(args.template.resolve().as_posix(), ensure_ascii=False)
        (project / "export_presets.cfg").write_text(
            preset.replace('custom_template/release=""', f"custom_template/release={template}"),
            encoding="utf-8",
        )
        env = os.environ.copy()
        for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "TEMP", "TMP"):
            folder = Path(tmp) / key
            folder.mkdir()
            env[key] = str(folder)
        for name in ("Desktop", "Documents", "Downloads", "Music", "Videos", "Pictures"):
            (Path(env["USERPROFILE"]) / name).mkdir()

        def editor(*options):
            result = subprocess.run(
                [args.godot.resolve(), "--headless", "--path", project, *options],
                cwd=project, env=env, capture_output=True, timeout=120,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if result.returncode or b"ERROR:" in result.stderr:
                for line in result.stderr.decode(errors="replace").splitlines():
                    if "ERROR:" in line:
                        print(line.replace(tmp, "<temp>").replace(Path(tmp).as_posix(), "<temp>"))
                raise SystemExit(f"Godot {options[0]} failed ({result.returncode})")

        editor("--import")
        settings = project / "project.godot"
        original = settings.read_text(encoding="utf-8")
        for variant, name, version in BUILDS:
            config = original.replace('config/name="Tidewatch"', f'config/name="{name}"')
            config = config.replace('config/version="1.0.0"', f'config/version="{version}"')
            settings.write_text(config, encoding="utf-8")
            target = HERE / "build" / variant / "Tidewatch.exe"
            target.parent.mkdir(parents=True, exist_ok=True)
            editor("--export-release", "Windows Desktop", target)
            if not target.is_file() or target.stat().st_size <= args.template.stat().st_size:
                raise SystemExit("expected a Windows release with its PCK embedded")
            print(variant, version, name, target.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
