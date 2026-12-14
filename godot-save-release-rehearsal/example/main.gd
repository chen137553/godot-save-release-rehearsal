extends CenterContainer

const Trial := preload("res://trial.gd")
var voyage := preload("res://voyage.gd").new()
var status: Label


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.has("--rehearse"):
		Trial.run(voyage, args)
		get_tree().quit()
		return

	var menu := VBoxContainer.new()
	add_child(menu)
	status = Label.new()
	menu.add_child(status)
	_button(menu, "Take the tide compass", voyage.take_compass)
	_button(menu, "Light the beacon", voyage.light_beacon)
	_button(menu, "Save voyage", func(): return "Saved" if voyage.save_game() else "Save failed")
	_button(menu, "Continue voyage", voyage.load_game)
	_refresh()


func _button(menu: VBoxContainer, caption: String, action: Callable) -> void:
	var button := Button.new()
	button.text = caption
	button.pressed.connect(func():
		var result: Variant = action.call()
		_refresh(str(result) if result != null else "")
	)
	menu.add_child(button)


func _refresh(message := "") -> void:
	status.text = "TIDEWATCH   v%s\nCompass %s    Beacon %s\n%s" % [
		ProjectSettings.get_setting("application/config/version"),
		"found" if voyage.has_compass() else "missing",
		"lit" if voyage.beacon_lit else "dark",
		message
	]
