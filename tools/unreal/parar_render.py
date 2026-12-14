import unreal
mrq = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
ex = mrq.get_active_executor()
if ex:
    ex.cancel_all_jobs()
print("render cancelado" if ex else "nenhum render ativo")
