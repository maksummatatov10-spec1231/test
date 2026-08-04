"""
🏭 Анимация: Краш-тест под ГИДРАВЛИЧЕСКИМ ПРЕССОМ
Стабильная версия для Blender 4.2 LTS
Длительность 6 секунд 30 FPS = 180 кадров
Сценарий:
1. Массивный стальной пресс стоит над красным автомобилем на станине
2. Пресс медленно опускается вниз
3. При давлении кузов автомобиля сминается, колеса отлетают в стороны
4. В конце пресс останавливается, сплющив машину в лепешку
5. Индустриальный темный цех, яркий верхний свет, реалистичные тени
6. Готовое видео сохраняется прямо на Рабочий стол
"""
import bpy
import math
import os

# Вспомогательная функция для создания материалов без ошибок
def make_mat(name, color, rough=0.5, metal=0.0):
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
scn.frame_end = 180  # 6 секунд
scn.gravity = (0, 0, -9.81)

# ==============================================
# Темный индустриальный фон цеха
# ==============================================
world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
wnodes = world.node_tree.nodes
wlinks = world.node_tree.links
for n in wnodes:
    wnodes.remove(n)
bg = wnodes.new(type='ShaderNodeBackground')
bg.inputs[0].default_value = (0.12, 0.12, 0.13, 1)
bg.inputs[1].default_value = 0.5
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
# Конструкция пресса
# ==============================================
# Мощная стальная станина (нижний стол пресса)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,0.25), scale=(4,4,0.5))
press_table = bpy.context.active_object
press_table.data.materials.append(make_mat("СтальСтанина", (0.25,0.26,0.28,1), 0.4, metal=0.9))
bpy.ops.rigidbody.object_add()
press_table.rigid_body.type = 'PASSIVE'

# Вертикальные стойки пресса
bpy.ops.mesh.primitive_cube_add(size=1, location=(-2.2,0,2.5), scale=(0.3,3,5))
pillar_left = bpy.context.active_object
pillar_left.data.materials.append(make_mat("СтальСтойки", (0.3,0.3,0.31,1), 0.35, metal=0.9))
bpy.ops.rigidbody.object_add()
pillar_left.rigid_body.type = 'PASSIVE'

bpy.ops.mesh.primitive_cube_add(size=1, location=(2.2,0,2.5), scale=(0.3,3,5))
pillar_right = bpy.context.active_object
pillar_right.data.materials.append(make_mat("СтальСтойки", (0.3,0.3,0.31,1), 0.35, metal=0.9))
bpy.ops.rigidbody.object_add()
pillar_right.rigid_body.type = 'PASSIVE'

# Верхняя перекладина
bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,5.0), scale=(5,3,0.4))
top_beam = bpy.context.active_object
top_beam.data.materials.append(make_mat("СтальВерх", (0.3,0.3,0.31,1), 0.35, metal=0.9))
bpy.ops.rigidbody.object_add()
top_beam.rigid_body.type = 'PASSIVE'

# Гидравлический поршень который двигается
bpy.ops.mesh.primitive_cylinder_add(radius=0.4, depth=2.5, location=(0,0,3.5))
piston = bpy.context.active_object
piston.name = "Поршень"
piston.data.materials.append(make_mat("СтальПоршень", (0.35,0.35,0.37,1), 0.3, metal=0.95))
bpy.ops.rigidbody.object_add()
piston.rigid_body.type = 'PASSIVE'

# Пресс-плита (та что давит на объект)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,2.2), scale=(2.5,2.5,0.3))
press_plate = bpy.context.active_object
press_plate.name = "ПрессПлита"
press_plate.data.materials.append(make_mat("СтальПлита", (0.22,0.22,0.23,1), 0.25, metal=0.98))
press_plate.parent = piston
press_plate.matrix_parent_inverse = piston.matrix_world.inverted()
press_plate.location = (0, 0, -1.4)
bpy.ops.rigidbody.object_add()
press_plate.rigid_body.type = 'PASSIVE'

# АНИМАЦИЯ ДВИЖЕНИЯ ПРЕССА
# Начальное положение - поршень поднят
piston.location = (0,0,3.5)
piston.keyframe_insert(data_path="location", frame=1)
# Первые 2 секунды - пауза, пресс стоит
piston.keyframe_insert(data_path="location", frame=60)
# Следующие 2.5 секунды - опускается и сминает машину
piston.location = (0,0,1.65)
piston.keyframe_insert(data_path="location", frame=135)
# Остановка, финальное положение - машина сплющена
piston.keyframe_insert(data_path="location", frame=180)

# ==============================================
# Автомобиль под прессом
# ==============================================
# Кузов
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.9), scale=(1.8, 1.0, 0.55))
car = bpy.context.active_object
car.name = "Автомобиль"
car.data.materials.append(make_mat("КузовКрасный", (0.75,0.08,0.08,1), 0.3, metal=0.6))
# Анимация сминания кузова под прессом
car.scale = (1,1,1)
car.location = (0,0,0.9)
car.keyframe_insert(data_path="scale", frame=1)
car.keyframe_insert(data_path="location", frame=1)
car.keyframe_insert(data_path="scale", frame=85)
car.keyframe_insert(data_path="location", frame=85)
# Когда пресс давит - кузов плющится вниз
car.scale = (1.15, 1.1, 0.25)
car.location = (0,0,0.7)
car.keyframe_insert(data_path="scale", frame=140)
car.keyframe_insert(data_path="location", frame=140)
car.keyframe_insert(data_path="scale", frame=180)
car.keyframe_insert(data_path="location", frame=180)

# Бампер (отлетает при сдавливании)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.7), scale=(0.3,1.05,0.2))
bumper = bpy.context.active_object
bumper.name = "Бампер"
bumper.data.materials.append(make_mat("Бампер", (0.12,0.12,0.12,1), 0.7))
bumper.parent = car
bumper.matrix_parent_inverse = car.matrix_world.inverted()
bumper.location = (1.9, 0, -0.2)
bumper.keyframe_insert(data_path="location", frame=100)
bumper.keyframe_insert(data_path="rotation_euler", frame=100)
# Включаем физику когда пресс сминает кузов
bpy.context.view_layer.objects.active = bumper
bpy.ops.rigidbody.object_add()
bumper.rigid_body.type = 'ACTIVE'
bumper.rigid_body.mass = 10
bumper.rigid_body.enabled = False
bumper.rigid_body.keyframe_insert(data_path="enabled", frame=100)
bumper.rigid_body.enabled = True
bumper.rigid_body.keyframe_insert(data_path="enabled", frame=101)

# 4 Колеса (отлетают в стороны)
wheel_pos = [
    (-1.1, -1.0, 0.6), (-1.1, 1.0, 0.6),
    (1.1, -1.0, 0.6), (1.1, 1.0, 0.6)
]
for idx, pos in enumerate(wheel_pos):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=0.18, location=(pos[0], pos[1], pos[2]), rotation=(math.radians(90),0,0))
    wheel = bpy.context.active_object
    wheel.name = f"Колесо_{idx}"
    wheel.data.materials.append(make_mat("Резина", (0.1,0.1,0.1,1), 0.9))
    wheel.parent = car
    wheel.matrix_parent_inverse = car.matrix_world.inverted()
    wheel.location = pos
    wheel.keyframe_insert(data_path="location", frame=105)
    wheel.keyframe_insert(data_path="rotation_euler", frame=105)
    bpy.context.view_layer.objects.active = wheel
    bpy.ops.rigidbody.object_add()
    wheel.rigid_body.type = 'ACTIVE'
    wheel.rigid_body.mass = 7
    wheel.rigid_body.enabled = False
    wheel.rigid_body.keyframe_insert(data_path="enabled", frame=105)
    wheel.rigid_body.enabled = True
    wheel.rigid_body.keyframe_insert(data_path="enabled", frame=106)

# ==============================================
# Освещение - яркие прожектора сверху как на съемках
# ==============================================
bpy.ops.object.light_add(type='AREA', location=(0,0,5.5))
top_light = bpy.context.active_object
top_light.data.energy = 2500
top_light.data.size = 4
top_light.data.use_shadow = True

bpy.ops.object.light_add(type='AREA', location=(-3.5,0,2.5))
side_light = bpy.context.active_object
side_light.data.energy = 600
side_light.data.size = 2

# ==============================================
# Камера - фронтальный ракурс как на классических видео с прессом
# ==============================================
bpy.ops.object.camera_add(location=(0, -6, 1.8))
cam = bpy.context.active_object
cam.rotation_euler = (math.radians(78), 0, 0)
cam.data.lens = 38
scn.camera = cam

# ==============================================
# Легкий предпросмотр чтобы не висло
# ==============================================
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces[0].region_3d.view_perspective = 'CAMERA'
        area.spaces[0].shading.type = 'MATERIAL'

# ==============================================
# Сохраняем видео на Рабочий стол
# ==============================================
desktop = os.path.join(os.path.expanduser("~"), "Desktop")
output = os.path.join(desktop, "пресс_краштест_анимация.mp4")
scn.render.filepath = output
scn.render.image_settings.file_format = 'FFMPEG'
scn.render.ffmpeg.format = 'MPEG4'
scn.render.ffmpeg.codec = 'H264'
scn.render.ffmpeg.constant_rate_factor = 'MEDIUM'

print("="*70)
print("🏭 КРАШ-ТЕСТ ПОД ПРЕССОМ ГОТОВ!")
print(f"📁 ГОТОВОЕ ВИДЕО БУДЕТ НА РАБОЧЕМ СТОЛЕ: {output}")
print()
print("1. Alt+A - посмотреть анимацию во вьюпорте")
print("2. Render > Render Animation - отрендерить готовое видео")
print("="*70)
