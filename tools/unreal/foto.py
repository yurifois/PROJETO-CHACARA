"""Tira fotos do nível aberto a partir de câmeras definidas em coordenadas da maquete.
Uso (via ue_run.py): foto.py nome:x,z,altura:alvo_x,alvo_z,alvo_altura[:fov] ...
x/z como em src/data.js (metros), altura em metros acima de 0. Grava em E:/Claude/chacara-film/unreal/fotos/.
"""
import math, os, sys
import unreal

OUT = "E:/Claude/chacara-film/unreal/fotos"
os.makedirs(OUT, exist_ok=True)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if a.get_actor_label().startswith("FotoCam_"):
        eas.destroy_actor(a)
for spec in sys.argv[1:]:
    parts = spec.split(":")
    nome = parts[0]
    x, z, h = map(float, parts[1].split(","))
    tx, tz, th = map(float, parts[2].split(","))
    fov = float(parts[3]) if len(parts) > 3 else 60
    p = unreal.Vector(x * 100, z * 100, h * 100)       # maquete (x, z) -> Unreal (x, y): Y do Blender = -z, Y do UE = -Y
    t = unreal.Vector(tx * 100, tz * 100, th * 100)
    d = t - p
    rot = unreal.Rotator(0, math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), math.degrees(math.atan2(d.y, d.x)))
    cam = eas.spawn_actor_from_class(unreal.CineCameraActor, p, rot)
    cam.set_actor_label("FotoCam_" + nome)
    cc = cam.get_cine_camera_component()
    cc.set_editor_property("current_focal_length", 36 / (2 * math.tan(math.radians(fov) / 2)) * 0.666)
    f = os.path.join(OUT, nome + ".png").replace("\\", "/")
    unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, f, cam)
    print("FOTO", f)
