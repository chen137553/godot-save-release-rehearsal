extends RefCounted

# The probe never opens a file. Each action must see the exact directory
# previously acknowledged by the parent for this particular build.
static func run(game, args: PackedStringArray) -> void:
	if args.size() != 2 or args[0] != "--rehearse":
		return
	var phase := args[1]
	var base := OS.get_environment("TRIAL_ROOT").replace("\\", "/")
	var user_dir := ProjectSettings.globalize_path("user://").replace("\\", "/").simplify_path().trim_suffix("/")
	var os_dir := OS.get_user_data_dir().replace("\\", "/").simplify_path().trim_suffix("/")
	var prefix := base + "/roaming/"
	var isolated := base.is_absolute_path() and user_dir == os_dir and user_dir.begins_with(prefix)
	var relative := user_dir.trim_prefix(prefix) if isolated else ""
	var release := OS.has_feature("windows") and OS.has_feature("x86_64") \
			and OS.has_feature("template") and OS.has_feature("release")
	var reply := {
		"phase": phase, "pid": OS.get_process_id(), "release": release,
		"engine": Engine.get_version_info().string,
		"version": ProjectSettings.get_setting("application/config/version"),
		"user": relative
	}
	if phase != "probe":
		if not release or relative.is_empty() or relative != OS.get_environment("TRIAL_EXPECTED_USER"):
			reply.user = ""
			print("TRIAL " + JSON.stringify(reply))
			return
		match phase:
			"seed":
				game.take_compass()
				reply.save = _save(game)
			"upgrade", "restart":
				var outcome: String = game.load_game()
				reply.load = _state(game)
				reply.load.status = outcome
				if phase == "upgrade" and outcome == "loaded":
					game.light_beacon()
					reply.save = _save(game)
	print("TRIAL " + JSON.stringify(reply))


static func _state(game) -> Dictionary:
	return {"has_compass": game.has_compass(), "beacon_lit": game.beacon_lit}


static func _save(game) -> Dictionary:
	var ok: bool = game.save_game()
	var state := _state(game)
	state.status = "saved" if ok else "error"
	return state
