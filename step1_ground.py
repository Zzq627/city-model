"""
================================================
第1步：地面与基础场景
================================================
这个脚本会：
  1. 清理默认场景
  2. 创建一块大型地面（城市地基）
  3. 设置浅蓝色的天空背景
  4. 添加一盏太阳光
  5. 调整相机到俯瞰视角

运行方式：
  在 Blender 的 Scripting 工作区打开此文件 → 点击 Run Script (▶️)
  或者命令行：
  "D:\blender-5.1.0-windows-x64\blender.exe" --python step1_ground.py
================================================
"""

import bpy
import math

# ──────────────────────────────────────
# 1. 清理场景：删除默认的立方体
# ──────────────────────────────────────
# bpy.data.objects 包含场景中所有物体
# 遍历并选中所有物体，然后删除
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=True)

# ──────────────────────────────────────
# 2. 创建地面（一个大平面）
# ──────────────────────────────────────
# 使用 bpy.ops.mesh.primitive_plane_add() 添加平面
# size 参数控制边长（单位：米，Blender 默认单位）
bpy.ops.mesh.primitive_plane_add(
    size=200,          # 200m × 200m 的大地面
    location=(0, 0, 0)  # 放在世界坐标原点
)

# 给这个地面起个名字，方便以后找到它
ground = bpy.context.active_object
ground.name = "Ground"
print(f"✓ 创建了地面: {ground.name}")

# ──────────────────────────────────────
# 3. 设置天空背景（世界颜色）
# ──────────────────────────────────────
# 获取当前场景
scene = bpy.context.scene

# 获取世界（控制背景/环境）
world = scene.world
world.name = "CitySky"

# 使用 bpy.data.worlds 访问世界数据
# node_tree 是世界着色器节点树
world.use_nodes = True  # 启用节点系统
bg_node = world.node_tree.nodes["Background"]

# 设置天空色：浅天蓝色 (R=0.4, G=0.7, B=1.0，数值范围 0~1)
bg_node.inputs["Color"].default_value = (0.4, 0.7, 1.0, 1.0)
# 设置亮度：1.0 是标准亮度
bg_node.inputs["Strength"].default_value = 1.0
print("✓ 天空背景设为浅天蓝色")

# ──────────────────────────────────────
# 4. 添加太阳光
# ──────────────────────────────────────
# SUN 类型的光源模拟平行太阳光，会在所有方向均匀照明
bpy.ops.object.light_add(
    type='SUN',
    location=(50, -30, 80)  # 放在场景右上方
)
sun = bpy.context.active_object
sun.name = "Sun"

# 设置太阳光强度和颜色
sun.data.energy = 5.0  # 强度，默认10有点太亮
sun.data.color = (1.0, 0.95, 0.85)  # 暖色调（偏黄白）
print(f"✓ 添加了太阳光: {sun.name}")

# ──────────────────────────────────────
# 5. 设置相机
# ──────────────────────────────────────
# 添加一台相机
bpy.ops.object.camera_add(
    location=(80, -80, 60)  # 放在场景右前方高处
)
camera = bpy.context.active_object
camera.name = "MainCamera"

# 让相机朝向场景中心（地面原点）
from mathutils import Vector
direction = Vector((0, 0, 0)) - camera.location
camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

# 把当前相机设为场景的活动相机
scene.camera = camera

# 设置焦距（单位毫米，数值越大越"望远"）
camera.data.lens = 35  # 35mm 有点广角的感觉
print(f"✓ 添加了相机: {camera.name}")

# ──────────────────────────────────────
# 6. 渲染设置（为后面的步骤做准备）
# ──────────────────────────────────────
# 设置渲染引擎为 EEVEE（Blender 的实时渲染器，速度快）
scene.render.engine = 'BLENDER_EEVEE'

# 设置渲染分辨率
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100  # 100% 分辨率

print("✓ 渲染设置完成")

# ──────────────────────────────────────
# 完成！
# ──────────────────────────────────────
print("\n================================================")
print("  第1步完成！现在你应该能看到：")
print("  - 一块灰色的巨大地面")
print("  - 浅蓝色的天空背景")
print("  - 太阳光和相机已就位")
print("")
print("  试试用鼠标中键旋转视角，滚轮缩放")
print("  准备就绪后，请运行 step2_roads.py")
print("================================================")
