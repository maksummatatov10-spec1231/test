"""
🏎️ Анимация краш-тест автомобиля
Стабильная версия, не зависает, для Blender 4.2 LTS
Длительность: 4 секунды, 30 FPS = 120 кадров
Что происходит:
1. Легковой автомобиль разгоняется и врезается в прочный бетонный барьер на скорости
2. При ударе отлетают бампер и колеса
3. Камера стоит как на официальных краш-тестах (стационарно сбоку)
4. Реалистичные тени, асфальт, небо
5. Готовое видео автоматически сохраняется на Рабочий стол
"""
import bpy
import math
import os

# Вспомогательная функция для создания материалов без ошибок
def make_mat(name, color, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    for n in m.node_tree.nodes:
        m.node_tree.nodes.remove(n)
    out = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
    bsdf = m.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    m.node_tree.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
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
# Настройки сцены
# ==============================================
scn = bpy.context.scene
scn.render.engine = 'BLENDER_EEVEE_NEXT'
scn.eevee.taa_render_samples = 32
scn.render.resolution_x = 1920
scn.render.resolution_y = 1080
scn.render.fps = 30
scn.frame_start = 1
scn.frame_end = 120  # 4 секунды
scn.gravity = (0, 0, -9.81)

# ==============================================
# Небо (серое пасмурное как на полигоне для краштестов)
# ==============================================
world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
wnodes = world.node_tree.nodes
wlinks = world.node_tree.links
for n in wnodes:
    wnodes.remove(n)
bg = wnodes.new(type='ShaderNodeBackground')
bg.inputs[0].default_value = (0.6, 0.62, 0.65, 1)
bg.inputs[1].default_value = 1.0
wout = wnodes.new(type='ShaderNodeOutputWorld')
wlinks.new(bg.outputs['Background'], wout.inputs['Surface'])

# ==============================================
# Физика
# ==============================================
if not scn.rigidbody_world:
    bpy.ops.rigidbody.world_add()
scn.rigidbody_world.substeps_per_frame = 8
scn.rigidbody_world.solver_iterations = 20

# ==============================================
# Полигон: асфальт и бетонный барьер
# ==============================================
# Асфальтовая дорога
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
road = bpy.context.active_object
road.data.materials.append(make_mat("Асфальт", (0.18,0.18,0.19,1), 0.85))
bpy.ops.rigidbody.object_add()
road.rigid_body.type = 'PASSIVE'
road.rigid_body.friction = 0.9

# Бетонный барьер для столкновения
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.75), scale=(1,3,1.5))
barrier = bpy.context.active_object
barrier.data.materials.append(make_mat("Бетон", (0.55,0.55,0.53,1), 0.9))
bpy.ops.rigidbody.object_add()
barrier.rigid_body.type = 'PASSIVE'
barrier.rigid_body.friction = 1.0
barrier.rigid_body.restitution = 0.05

# ==============================================
# АВТОМОБИЛЬ (простая модель легковушки)
# ==============================================
# Кузов автомобиля
bpy.ops.mesh.primitive_cube_add(size=1, location=(-10, 0, 0.5), scale=(2.2, 1.0, 0.6))
car_body = bpy.context.active_object
car_body.name = "Кузов"
car_body.data.materials.append(make_mat("КузовКрасный", (0.8, 0.1, 0.1, 1), 0.3, metal=0.6))
# Анимация движения к барьеру (разгон до столкновения на 60 кадре = 2 секунды)
car_body.keyframe_insert(data_path="location", frame=1)
car_body.location = (0.5, 0, 0.5)
car_body.keyframe_insert(data_path="location", frame=60)
# После удара немного отскакивает
car_body.location = (-0.3, 0, 0.4)
car_body.keyframe_insert(data_path="location", frame=70)
car_body.location = (0.1, 0, 0.4)
car_body.keyframe_insert(data_path="location", frame=120)
# Наклон кузова при ударе
car_body.rotation_euler = (0,0,0)
car_body.keyframe_insert(data_path="rotation_euler", frame=58)
car_body.rotation_euler = (math.radians(8), 0, 0)
car_body.keyframe_insert(data_path="rotation_euler", frame=65)
car_body.rotation_euler = (math.radians(2), 0, 0)
car_body.keyframe_insert(data_path="rotation_euler", frame=120)

# Крыша
bpy.ops.mesh.primitive_cube_add(size=1, location=(-10, 0, 1.0), scale=(1.1,0.9,0.45))
car_roof = bpy.context.active_object
car_roof.parent = car_body
car_roof.data.materials.append(make_mat("Крыша", (0.75,0.08,0.08,1), 0.3, metal=0.6))

# Передний бампер (ОТЛЕТАЕТ при ударе!)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-10, 0, 0.35), scale=(0.3,1.05,0.25))
bumper = bpy.context.active_object
bumper.name = "Бампер"
bumper.data.materials.append(make_mat("Бампер", (0.12,0.12,0.12,1), 0.7))
bumper.parent = car_body
bumper.matrix_parent_inverse = car_body.matrix_world.inverted()
bumper.location = (2.3, 0, -0.15)
# До удара стоит на месте как приклеенный
bumper.keyframe_insert(data_path="location", frame=59)
bumper.keyframe_insert(data_path="rotation_euler", frame=59)
# Включаем физику после удара - он отлетает
bpy.context.view_layer.objects.active = bumper
bpy.ops.rigidbody.object_add()
bumper.rigid_body.type = 'ACTIVE'
bumper.rigid_body.mass = 15
bumper.rigid_body.enabled = False
bumper.rigid_body.keyframe_insert(data_path="enabled", frame=59)
bumper.rigid_body.enabled = True
bumper.rigid_body.keyframe_insert(data_path="enabled", frame=60)
bumper.rigid_body.friction = 0.5
bumper.rigid_body.restitution = 0.3

# Колеса (тоже отлетают при ударе)
wheel_positions = [
    (-1.5, -1.0, 0.25),
    (-1.5, 1.0, 0.25),
    (1.5, -1.0, 0.25),
    (1.5, 1.0, 0.25)
]
for idx, pos in enumerate(wheel_positions):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=0.2, location=(pos[0]-10, pos[1], pos[2]), rotation=(math.radians(90),0,0))
    wheel = bpy.context.active_object
    wheel.name = f"Колесо_{idx}"
    wheel.data.materials.append(make_mat("Резина", (0.1,0.1,0.1,1), 0.9))
    wheel.parent = car_body
    wheel.matrix_parent_inverse = car_body.matrix_world.inverted()
    wheel.location = pos
    # До удара стоят на месте
    wheel.keyframe_insert(data_path="location", frame=59)
    wheel.keyframe_insert(data_path="rotation_euler", frame=59)
    # Включаем физику - отлетают
    bpy.context.view_layer.objects.active = wheel
    bpy.ops.rigidbody.object_add()
    wheel.rigid_body.type = 'ACTIVE'
    wheel.rigid_body.mass = 8
    wheel.rigid_body.enabled = False
    wheel.rigid_body.keyframe_insert(data_path="enabled", frame=59)
    wheel.rigid_body.enabled = True
    wheel.rigid_body.keyframe_insert(data_path="enabled", frame=60)
    wheel.rigid_body.friction = 0.7

# Включаем физику кузова после удара для реалистичного отскока
bpy.context.view_layer.objects.active = car_body
bpy.ops.rigidbody.object_add()
car_body.rigid_body.type = 'ACTIVE'
car_body.rigid_body.mass = 1200
car_body.rigid_body.enabled = False
car_body.rigid_body.keyframe_insert(data_path="enabled", frame=59)
car_body.rigid_body.enabled = True
car_body.rigid_body.keyframe_insert(data_path="enabled", frame=60)
car_body.rigid_body.friction = 0.8
car_body.rigid_body.restitution = 0.1

# ==============================================
# Освещение как на полигоне - яркие прожектора
# ==============================================
bpy.ops.object.light_add(type='SUN', location=(5, -8, 10), rotation=(math.radians(55), 0, math.radians(30)))
sun = bpy.context.active_object
sun.data.energy = 3.5
sun.data.shadow_soft_size = 0.3

# ==============================================
# Камера - сбоку, как на официальных краш-тестах
# ==============================================
bpy.ops.object.camera_add(location=(-1, -8, 1.2))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(80), 0, math.radians(0))
cam.data.lens = 35
scn.camera = cam

# ==============================================
# Легкий предпросмотр чтобы не висло
# ==============================================
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces[0].region_3d.view_perspective = 'CAMERA'
        area.spaces[0].shading.type = 'MATERIAL'

# ==============================================
# Сохраняем видео сразу на Рабочий стол!
# ==============================================
desktop = os.path.join(os.path.expanduser("~"), "Desktop")
output = os.path.join(desktop, "краш_тест_анимация.mp4")
scn.render.filepath = output
scn.render.image_settings.file_format = 'FFMPEG'
scn.render.ffmpeg.format = 'MPEG4'
scn.render.ffmpeg.codec = 'H264'
scn.render.ffmpeg.constant_rate_factor = 'MEDIUM'

print("="*70)
print("🏎️ КРАШ-ТЕСТ ГОТОВ!")
print(f"📁 ГОТОВОЕ ВИДЕО БУДЕТ ЗДЕСЬ: {output}")
print()
print("1. Нажми Alt+A чтобы посмотреть анимацию во вьюпорте")
print("2. Для рендера нажми Render > Render Animation")
print("3. Видео появится прямо на Рабочем столе!")
print("="*70)
