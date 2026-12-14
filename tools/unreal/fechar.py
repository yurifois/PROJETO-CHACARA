import unreal
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("fechando")
unreal.SystemLibrary.quit_editor()
