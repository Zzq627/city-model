"""
第1步：只做三件事 —— 地面 + 天空 + 太阳
"""
import bpy

# 清理默认立方体
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=True)

# 地面：200m 大平面
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"

# 天空色
world = bpy.context.scene.world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.7, 1.0, 1.0)

# 太阳光
bpy.ops.object.light_add(type='SUN', location=(50, -30, 80))
bpy.context.active_object.data.energy = 4.0

# 相机
bpy.ops.object.camera_add(location=(80, -80, 60))
cam = bpy.context.active_object
cam.name = "MainCamera"
from mathutils import Vector
cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.camera = cam
cam.data.lens = 35

# 渲染引擎
bpy.context.scene.render.engine = 'BLENDER_EEVEE'
bpy.context.scene.render.resolution_x = 640
bpy.context.scene.render.resolution_y = 360

# 保存 .blend 进度
bpy.ops.wm.save_as_mainfile(filepath="C:/Users/DELL/Desktop/city-model/step1.blend")

# 渲染截图
bpy.context.scene.render.filepath = "C:/Users/DELL/Desktop/city-model/step1_preview.png"
bpy.ops.render.render(write_still=True)
print("✓ 第1步完成：地面 + 天空 + 太阳")
