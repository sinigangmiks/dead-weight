extends Control

## Shared script for M1 stub scenes (LAN, Locker, Practice).

@onready var back_btn: Button = $SafeArea/VBox/Footer/BackButton


func _ready() -> void:
	back_btn.pressed.connect(_on_back)


func _on_back() -> void:
	AudioManager.play_sfx("ui_back")
	TransitionManager.transition_to("res://scenes/ui/TitleScreen.tscn", TransitionManager.MODE_BOOT)
