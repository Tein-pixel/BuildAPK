extends Node
func artifact_label(app_name: String, build_number: int) -> String:
    return "%s · build %d" % [app_name, build_number]
func _ready() -> void:
    print(artifact_label("BuildAPK", 1))
