"""Cria o voo de câmera (Level Sequence) e manda renderizar no Movie Render Queue.
Uso (via ue_run.py): video.py [largura altura]   padrão 1920 1080 (prévia). Quadros PNG em
E:/Claude/chacara-film/unreal/render/<largura>p/; junte com ffmpeg depois.
Pontos em coordenadas da maquete (x, z em metros como src/data.js; h = altura em metros).
"""
import math, sys
import unreal

W = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1920
H = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1080
FPS = 24
SEQ = "/Game/Chacara/SEQ_Voo"
LEVEL = "/Game/Chacara/L_Chacara"
OUT = f"E:/Claude/chacara-film/unreal/render/{H}p"

# (segundo, posição (x,z,h), alvo (x,z,h), lente mm)
CHAVES = [
    (0.0, (-127, -6, 3.5), (-108, -6, 2.5), 24),    # na estrada de terra, de frente para o portão
    (4.0, (-112, -6, 5.0), (-80, -4, 2.0), 24),     # passando pelo portão
    (8.0, (-90, 14, 18), (-40, 4, 2), 26),          # entrando no lote
    (12.0, (-55, 48, 22), (-24, 12, 3), 30),        # casas de lado
    (16.0, (-75, 90, 80), (-15, -5, 0), 24),        # sobe para a vista geral
]
# filme final: tomadas com corte seco entre elas. (duração s, [(fração 0-1, posição, alvo, lente)])
TOMADAS = [
    (8, [(0, (-128, -6.2, 1.7), (-100, -6.2, 1.6), 24), (1, (-117.5, -6.2, 1.8), (-100, -6.2, 1.6), 24)]),          # portão e placa
    (7, [(0, (-107, -6.5, 3.2), (-70, -14, 2), 22), (1, (-98, -9, 15), (-55, -30, 1), 22)]),   # já do lado de dentro: não atravessa o telhadinho                       # sobe por cima do portão
    (10, [(0, (-92, -62, 18), (-54, -50, 2), 26), (.5, (-82, -24, 16), (-54, -48, 2), 26), (1, (-46, -16, 15), (-54, -50, 2), 26)]),   # casa 1 e piscina
    (9, [(0, (-16, -48, 15), (9, -21, 2), 24), (.5, (8, -52, 16), (10, -21, 2), 24), (1, (36, -42, 14), (12, -20, 2), 24)]),          # casas 3 e 4
    (9, [(0, (-60, 30, 22), (-26, 13, 2), 26), (.5, (-46, 46, 18), (-26, 12, 2), 26), (1, (-14, 46, 16), (-27, 12, 2), 26)]),         # casa 2
    (8, [(0, (38, 8, 18), (60, 42, 2), 24), (.5, (68, 6, 18), (60, 42, 2), 24), (1, (92, 28, 20), (62, 42, 2), 24)]),                 # caseiro e depósitos
    (10, [(0, (20, -105, 35), (-10, 0, 0), 22), (1, (-30, -170, 120), (-5, 5, 0), 22)]),                           # sobe para a vista geral
]
CHAVES, t0 = [], 0.0
for dur, ks in TOMADAS:
    for k, (f, pos, alvo, lente) in enumerate(ks):
        fim = k == len(ks) - 1
        # a última chave segura o valor (CONSTANT) até o 1º quadro da próxima tomada: corte seco, sem rastro de movimento
        CHAVES.append((t0 + f * (dur - 1 / 24), pos, alvo, lente, "corte" if fim else "auto"))
    t0 += dur
CHAVES_FILME = CHAVES

# modo "fotos": cada vista das fotos de drone fica parada 16 quadros; o último de cada uma é a foto de comparação
FOTOS = {
    "casa2_0587": ((-58, 28, 24), (-26, 15, 2), 24),
    "casa1_0581": ((-100, -58, 22), (-55, -57, 2), 24),
    "portao_0586": ((-118.5, -6.2, 1.6), (-100, -6.2, 1.3), 22),   # alvo além do portão: o traço no portão bateria no telhadinho
    "casa3_0591": ((-30, 25, 18), (3, -20, 2), 22),
    "casa4_0596": ((35, -19, 11), (16, -20, 1), 20),
}
MODO_FOTOS = len(sys.argv) > 1 and sys.argv[1] == "fotos"
if MODO_FOTOS:
    W, H, HOLD = 1600, 900, 16
    CHAVES = []
    for i, (p, t, l) in enumerate(FOTOS.values()):
        CHAVES += [(i * HOLD / 24, p, t, l), ((i * HOLD + HOLD - 1) / 24, p, t, l)]
    OUT = "E:/Claude/chacara-film/unreal/render/fotos"
# modo "pano": em cada ponto, 6 faces de cubo (90°) paradas HOLD quadros; o último de cada face vira o panorama 360°
PANOS = {
    "portao": (-121, -6.2, 1.7), "entrada": (-102, -9, 1.7), "casa1": (-68, -47, 1.7), "piscina": (-50, -31, 1.7),
    "casa2": (-38, 4, 1.7), "casas3e4": (12, -36, 1.7), "caseiro": (45, 34, 1.7),
    "drone_baixo": (-30, -20, 30), "drone_alto": (-20, -5, 90),
}
FACES = [("r", 0, 90), ("l", 0, -90), ("u", 90, 0), ("d", -90, 0), ("f", 0, 0), ("b", 0, 180)]   # ordem rludfb do ffmpeg v360
MODO_PANO = len(sys.argv) > 1 and sys.argv[1] == "pano"
if MODO_PANO:
    so = sys.argv[2:] if len(sys.argv) > 2 else list(PANOS)
    MODO_FOTOS, HOLD = True, 12
    W = H = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 1600
    EV = next((float(a[3:]) for a in sys.argv if a.startswith("ev=")), -0.7)   # exposição fixa: sem emenda entre as faces
    so = [n for n in so if n in PANOS]
    CHAVES, k = [], 0
    for n in so:
        for _, pt, yw in FACES:
            CHAVES += [(k * HOLD / 24, PANOS[n], ("rot", pt, yw), 18), ((k * HOLD + HOLD - 1) / 24, PANOS[n], ("rot", pt, yw), 18)]
            k += 1
    OUT = "E:/Claude/chacara-film/unreal/render/pano"
    print("panos", so)
DUR = CHAVES[-1][0] + 1 / 24

eal = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level(LEVEL)


WORLD = unreal.EditorLevelLibrary.get_editor_world()


def chao(x, z):
    """altura do terreno (cm) no ponto da maquete, por traço vertical que ignora vegetação."""
    hits = unreal.SystemLibrary.line_trace_multi(WORLD, unreal.Vector(x * 100, z * 100, 20000),
                                                 unreal.Vector(x * 100, z * 100, -20000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
                                                 unreal.DrawDebugTrace.NONE, True)
    for h in hits or []:
        t = h.to_tuple()
        ator = t[9] if len(t) > 9 else None
        if ator and str(ator.get_folder_path()).startswith("Chacara/Vegetacao"):
            continue
        return t[4].z
    return 0.0


def ue(p):   # h = metros acima do chão naquele ponto
    return unreal.Vector(p[0] * 100, p[1] * 100, chao(p[0], p[1]) + p[2] * 100)


def rot(p, t):
    if t[0] == "rot":
        return (0.0, float(t[1]), float(t[2]))
    d = ue(t) - ue(p)
    return (0.0, math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), math.degrees(math.atan2(d.y, d.x)))


if eal.does_asset_exist(SEQ):
    eal.delete_asset(SEQ)
seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset("SEQ_Voo", "/Game/Chacara", unreal.LevelSequence,
                                                              unreal.LevelSequenceFactoryNew())
seq.set_display_rate(unreal.FrameRate(FPS, 1))
seq.set_tick_resolution(unreal.FrameRate(24000, 1))   # fina: o motion blur precisa de subamostras entre quadros
nf = int(DUR * FPS)
seq.set_playback_start(0)
seq.set_playback_end(nf)

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "CameraVoo":
        eas.destroy_actor(a)
cam = eas.spawn_actor_from_class(unreal.CineCameraActor, ue(CHAVES[0][1]))
cam.set_actor_label("CameraVoo")
cam.set_folder_path("Chacara")
cc = cam.get_cine_camera_component()
fb = cc.get_editor_property("filmback")
fb.set_editor_property("sensor_width", 36.0)
fb.set_editor_property("sensor_height", 36.0 if MODO_PANO else 20.25)
cc.set_editor_property("filmback", fb)
foc = cc.get_editor_property("focus_settings")
foc.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
cc.set_editor_property("focus_settings", foc)
if MODO_PANO:
    pp = cc.get_editor_property("post_process_settings")
    for k, v in {"auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL, "auto_exposure_apply_physical_camera_exposure": False,
                 "auto_exposure_bias": EV, "vignette_intensity": 0.0, "lens_flare_intensity": 0.0, "bloom_intensity": 0.0}.items():
        pp.set_editor_property("override_" + k, True)
        pp.set_editor_property(k, v)
    cc.set_editor_property("post_process_settings", pp)
    cc.set_editor_property("post_process_blend_weight", 1.0)

b = seq.add_possessable(cam)
tr = b.add_track(unreal.MovieScene3DTransformTrack)
sec = tr.add_section()
sec.set_range(0, nf)
ch = sec.get_all_channels()          # loc x,y,z, rot x(roll),y(pitch),z(yaw), escala x,y,z
cb = seq.add_possessable(cc)
ft = cb.add_track(unreal.MovieSceneFloatTrack)
ft.set_property_name_and_path("CurrentFocalLength", "CurrentFocalLength")
fs = ft.add_section()
fs.set_range(0, nf)
fch = fs.get_all_channels()[0]

yaw_prev = None
for t, p, alvo, lente, *modo in [c if len(c) == 5 else (*c, "auto") for c in CHAVES]:
    f = unreal.FrameNumber(int(round(t * FPS)))
    loc = ue(p)
    roll, pitch, yaw = rot(p, alvo)
    if yaw_prev is not None and not MODO_PANO:                       # sem giro de 360° entre chaves
        while yaw - yaw_prev > 180:
            yaw -= 360
        while yaw - yaw_prev < -180:
            yaw += 360
    yaw_prev = yaw
    for c, v in zip(ch[:6], (loc.x, loc.y, loc.z, roll, pitch, yaw)):
        c.add_key(f, v, interpolation=unreal.MovieSceneKeyInterpolation.CONSTANT if (MODO_FOTOS or modo[0] == "corte") else unreal.MovieSceneKeyInterpolation.AUTO)
    fch.add_key(f, float(lente), interpolation=unreal.MovieSceneKeyInterpolation.CONSTANT if MODO_FOTOS else unreal.MovieSceneKeyInterpolation.AUTO)

cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
cs = cut.add_section()
cs.set_range(0, nf)
bid = unreal.MovieSceneObjectBindingID()
bid.set_editor_property("guid", b.get_id())
cs.set_camera_binding_id(seq.get_binding_id(b) if hasattr(seq, "get_binding_id") else bid)
eal.save_loaded_asset(seq)
les.save_current_level()

# ---------------------------------------------------------------- Movie Render Queue
mrq = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
q = mrq.get_queue()
for j in list(q.get_jobs()):
    q.delete_job(j)
job = q.allocate_new_job(unreal.MoviePipelineExecutorJob)
job.sequence = unreal.SoftObjectPath(SEQ)
job.map = unreal.SoftObjectPath(LEVEL)
job.job_name = f"Chacara_{H}p"
cfg = job.get_configuration()
outs = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
outs.output_directory = unreal.DirectoryPath(OUT)
outs.output_resolution = unreal.IntPoint(W, H)
outs.file_name_format = "quadro_{frame_number}"
outs.zero_pad_frame_numbers = 4
outs.use_custom_frame_rate = True
outs.output_frame_rate = unreal.FrameRate(FPS, 1)
cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
aa.spatial_sample_count = 1
aa.temporal_sample_count = 1 if (MODO_FOTOS or W < 1000) else (4 if H <= 1080 else 8)   # < 1000 px: teste rápido do trajeto
aa.override_anti_aliasing = True
aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE
aa.engine_warm_up_count = 64
aa.render_warm_up_count = 64
aa.use_camera_cut_for_warm_up = False
gs = cfg.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
gs.cinematic_quality_settings = True
gs.texture_streaming = unreal.MoviePipelineTextureStreamingMethod.FULLY_LOAD
cv = cfg.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
for k, v in {"r.MotionBlurQuality": 4, "r.Lumen.ScreenProbeGather.DownsampleFactor": 8,
             "r.Shadow.Virtual.SMRT.RayCountDirectional": 8, "r.DepthOfFieldQuality": 2}.items():
    cv.add_or_update_console_variable(k, float(v))
mrq.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
print("render iniciado", W, H, nf, "quadros ->", OUT)
