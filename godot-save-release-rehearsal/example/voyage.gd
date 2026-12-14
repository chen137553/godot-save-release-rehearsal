extends RefCounted

const SLOT := "user://voyage.dat"
const COMPASS := "tide_compass"

var inventory: Array = []
var beacon_lit := false


func take_compass() -> void:
	if not has_compass():
		inventory.append(COMPASS)


func has_compass() -> bool:
	return inventory.has(COMPASS)


func light_beacon() -> void:
	if has_compass():
		beacon_lit = true


func save_game() -> bool:
	var file := FileAccess.open(SLOT, FileAccess.WRITE)
	if file == null:
		return false
	var stored := file.store_var({"inventory": inventory, "beacon_lit": beacon_lit})
	file.flush()
	var ok := stored and file.get_error() == OK
	file.close()
	return ok


func load_game() -> String:
	if not FileAccess.file_exists(SLOT):
		return "missing"
	var file := FileAccess.open(SLOT, FileAccess.READ)
	if file == null:
		return "error"
	var data: Variant = file.get_var(false)
	file.close()
	if not data is Dictionary or not data.get("inventory") is Array or not data.get("beacon_lit") is bool:
		return "error"
	inventory = data.inventory
	beacon_lit = data.beacon_lit
	return "loaded"
