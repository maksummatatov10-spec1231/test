"""
✅ ЛЕГКАЯ СТАБИЛЬНАЯ ВЕРСИЯ - НЕ ЗАВИСАЕТ НИ НА КАКОМ КОМПЬЮТЕРЕ
Анимация падения глазированного пончика в комнате
Blender 4.2 LTS, 5 секунд, 30 FPS
"""
import bpy
import math
import random
import os

# Вспомогательная функция для создания материалов БЕЗ ОШИБОК
def make_mat(name, color, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    for n in m.node_tree.nodes:
        m.node_tree.nodes.remove(n)
    out = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
    bsdf = m.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    m.node_tree.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    return m

# ==============================================
# Очистка сцены
# ==============================================
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
for _ in range(3):
    for block in [bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.worlds]:
        for b in block:
            if b.users == 0:
                block.remove(b)

# ==============================================
# Настройки сцены (легкие, не грузят систему)
# ==============================================
scn = bpy.context.scene
scn.render.engine = 'BLENDER_EEVEE_NEXT'
scn.eevee.taa_render_samples = 32  # Не много, быстрый рендер
scn.render.resolution_x = 1920
scn.render.resolution_y = 1080
scn.render.fps = 30
scn.frame_start = 1
scn.frame_end = 150  # Ровно 5 секунд при 30 FPS
scn.gravity = (0, 0, -9.81)

# ==============================================
# Простое голубое небо (создаем все ноды вручную чтобы не было KeyError)
# ==============================================
world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
# Очищаем все ноды мира и создаем вручную
wnodes = world.node_tree.nodes
wlinks = world.node_tree.links
for n in wnodes:
    wnodes.remove(n)
bg = wnodes.new(type='ShaderNodeBackground')
bg.inputs[0].default_value = (0.55, 0.75, 0.95, 1)
bg.inputs[1].default_value = 1.2
wout = wnodes.new(type='ShaderNodeOutputWorld')
wlinks.new(bg.outputs['Background'], wout.inputs['Surface'])

# ==============================================
# Физика (ЛЕГКАЯ, не виснет при расчете)
# ==============================================
if not scn.rigidbody_world:
    bpy.ops.rigidbody.world_add()
scn.rigidbody_world.substeps_per_frame = 6  # Достаточно для плавности, не тормозит
scn.rigidbody_world.solver_iterations = 20

# ==============================================
# Простая комната без лишней геометрии
# ==============================================
# Пол
bpy.ops.mesh.primitive_plane_add(size=6, location=(0,0,0))
floor = bpy.context.active_object
floor.data.materials.append(make_mat("Пол", (0.42,0.28,0.16,1), 0.4))
bpy.ops.rigidbody.object_add()
floor.rigid_body.type = 'PASSIVE'
floor.rigid_body.friction = 0.7

# Задняя стена
bpy.ops.mesh.primitive_plane_add(size=6, location=(0,3,1.5))
wb = bpy.context.active_object
wb.rotation_euler = (math.radians(-90), 0,0)
# Левая стена
bpy.ops.mesh.primitive_plane_add(size=6, location=(-3,0,1.5))
wl = bpy.context.active_object
wl.rotation_euler = (0, math.radians(90), 0)
# Правая стена
bpy.ops.mesh.primitive_plane_add(size=6, location=(3,0,1.5))
wr = bpy.context.active_object
wr.rotation_euler = (0, math.radians(-90),0)

wall_mat = make_mat("Стены", (0.9, 0.87, 0.8, 1), 0.9)
for w in [wb, wl, wr]:
    w.data.materials.append(wall_mat)
    bpy.context.view_layer.objects.active = w
    bpy.ops.rigidbody.object_add()
    w.rigid_body.type = 'PASSIVE'

# ==============================================
# ПОНЧИК (простой, без слишком тяжелой геометрии)
# ==============================================
bpy.ops.mesh.primitive_torus_add(location=(0,0,2.5), major_radius=0.25, minor_radius=0.12)
donut = bpy.context.active_object
donut.name = "Пончик"
donut.rotation_euler = (0.2, 0.3, 0.1)
# Меньше подразделений чтобы не тормозило
sub = donut.modifiers.new(name="sub", type='SUBSURF')
sub.levels = 1
sub.render_levels = 2
donut.data.materials.append(make_mat("Тесто", (0.92, 0.76, 0.53, 1), 0.7))

# Глазурь
bpy.ops.mesh.primitive_torus_add(location=(0,0,0), major_radius=0.25, minor_radius=0.132)
glaze = bpy.context.active_object
glaze.parent = donut
glaze.rotation_euler = donut.rotation_euler
glaze.data.materials.append(make_mat("Глазурь", (0.96, 0.32, 0.61,1), 0.1))

# ТОЛЬКО 30 ПОСЫПОК, НЕ БОЛЬШЕ, чтобы не тормозило
spr_colors = [(1,0.2,0.2,1),(0.3,0.8,0.2,1),(0.2,0.4,1,1),(1,0.9,0.2,1)]
for i in range(30):
    a = random.uniform(0, 2*math.pi)
    bpy.ops.mesh.primitive_cylinder_add(
        radius=0.01, depth=0.06,
        location=(0.24*math.cos(a), 0.24*math.sin(a), random.uniform(-0.03,0.11)),
        rotation=(random.uniform(0,3), random.uniform(0,3), a)
    )
    s = bpy.context.active_object
    s.parent = donut
    s.data.materials.append(make_mat(f"p{i}", random.choice(spr_colors), 0.3))

# Физика пончика - БЫСТРАЯ КОЛЛИЗИЯ CONVEX HULL (в разы быстрее чем MESH!)
bpy.context.view_layer.objects.active = donut
bpy.ops.rigidbody.object_add()
donut.rigid_body.type = 'ACTIVE'
donut.rigid_body.mass = 0.3
donut.rigid_body.friction = 0.6
donut.rigid_body.restitution = 0.35
donut.rigid_body.collision_shape = 'CONVEX_HULL'  # Самая быстрая стабильная коллизия
donut.rigid_body.linear_damping = 0.3

# ==============================================
# Освещение
# ==============================================
bpy.ops.object.light_add(type='SUN', location=(4,2,5), rotation=(1.0, 0, -1.3))
sun = bpy.context.active_object
sun.data.energy = 4
sun.data.shadow_soft_size = 0.3

# ==============================================
# Камера
# ==============================================
bpy.ops.object.camera_add(location=(-2.5, -3, 1.4))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(68), 0, math.radians(-35))
cam.data.lens = 38
scn.camera = cam

# ==============================================
# НЕ ЗАПЕКАЕМ физику сразу, чтобы не казалось что зависло
# Blender посчитает её в реальном времени при нажатии плей
# ==============================================

# Переключаем на ЛЕГКИЙ предпросмотр материалов, не тяжелый Rendered который грузит ПК
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces[0].region_3d.view_perspective = 'CAMERA'
        area.spaces[0].shading.type = 'MATERIAL'  # Легкий режим, не виснет

# Настройки видео - СОХРАНЯЕМ СРАЗУ НА РАБОЧИЙ СТОЛ, ЧТОБЫ ТЫ ТОЧНО НАШЕЛ ФАЙЛ
desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
output_video = os.path.join(desktop_path, "пончик_анимация.mp4")
scn.render.filepath = output_video

scn.render.image_settings.file_format = 'FFMPEG'
scn.render.ffmpeg.format = 'MPEG4'
scn.render.ffmpeg.codec = 'H264'
scn.render.ffmpeg.constant_rate_factor = 'MEDIUM'

# ВАЖНОЕ СООБЩЕНИЕ
print("="*70)
print("✅ СЦЕНА ГОТОВА!")
print(f"📁 ВИДЕО ПОСЛЕ РЕНДЕРА БУДЕТ ЛЕЖАТЬ ЗДЕСЬ: {output_video}")
print("НЕ ИЩИ ВО ВРЕМЕННЫХ ПАПКАХ TMP!")
print()
print("1. Нажми Alt+A или плей чтобы посмотреть анимацию во вьюпорте")
print("2. Для рендера готового видео нажми Render > Render Animation")
print("3. Готовый файл пончик_анимация.mp4 будет ПРЯМО НА ТВОЕМ РАБОЧЕМ СТОЛЕ!")
print("="*70)
