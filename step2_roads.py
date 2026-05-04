"""
================================================
第2步：道路网络
================================================
这个脚本会：
  1. 创建十字形主干道（东西向 + 南北向）
  2. 添加几条次要道路
  3. 在主干道两侧加上人行道
  4. 给道路添加深灰色沥青材质

运行方式：在 Blender Scripting 工作区打开 → Run Script (▶️)
================================================
"""

import bpy

# ──────────────────────────────────────
# 辅助函数：创建一条道路
# ──────────────────────────────────────
def create_road(name, location, scale, color=(0.15, 0.15, 0.15, 1.0)):
    """
    创建一条道路（拉伸的立方体）
    name     = 道路名称
    location = (x, y, z) 位置
    scale    = (x, y, z) 缩放（长, 宽, 厚）
    color    = 路面颜色
    """
    bpy.ops.mesh.primitive_cube_add(location=location)
    road = bpy.context.active_object
    road.name = name
    road.scale = scale

    # 创建沥青材质
    mat = bpy.data.materials.new(name=f"{name}_Mat")
    mat.use_nodes = False  # 简单材质，不用节点
    mat.diffuse_color = color  # 深灰色
    mat.roughness = 0.9  # 粗糙表面
    road.data.materials.append(mat)

    return road


def create_sidewalk(name, location, scale):
    """创建人行道（浅灰色略有抬高的条带）"""
    bpy.ops.mesh.primitive_cube_add(location=location)
    sidewalk = bpy.context.active_object
    sidewalk.name = name
    sidewalk.scale = scale

    mat = bpy.data.materials.new(name=f"{name}_Mat")
    mat.use_nodes = False
    mat.diffuse_color = (0.55, 0.55, 0.55, 1.0)  # 浅灰色
    mat.roughness = 0.7
    sidewalk.data.materials.append(mat)

    return sidewalk


# ──────────────────────────────────────
# 1. 清理场景
# ──────────────────────────────────────
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=True)

# ──────────────────────────────────────
# 2. 先创建基础场景（地面 + 阳光 + 相机）
# ──────────────────────────────────────
# 地面
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
ground_mat = bpy.data.materials.new(name="Ground_Mat")
ground_mat.use_nodes = False
ground_mat.diffuse_color = (0.25, 0.35, 0.15, 1.0)  # 深绿色（草地）
ground_mat.roughness = 1.0
ground.data.materials.append(ground_mat)

# 天空
world = bpy.context.scene.world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.4, 0.7, 1.0, 1.0)

# 阳光
bpy.ops.object.light_add(type='SUN', location=(50, -30, 80))
bpy.context.active_object.data.energy = 5.0
bpy.context.active_object.data.color = (1.0, 0.95, 0.85)

# 相机
bpy.ops.object.camera_add(location=(90, -90, 70))
camera = bpy.context.active_object
camera.name = "MainCamera"
from mathutils import Vector
direction = Vector((0, 0, 0)) - camera.location
camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.camera = camera
camera.data.lens = 35

# 渲染设置
bpy.context.scene.render.engine = 'BLENDER_EEVEE'
bpy.context.scene.render.resolution_x = 1920
bpy.context.scene.render.resolution_y = 1080

# ──────────────────────────────────────
# 3. 创建主干道（十字交叉）
# ──────────────────────────────────────
# 东西向主干道：长条穿过整个地面
# scale = (长半轴, 宽半轴, 高半轴)，1单位对应2m
create_road(
    name="MainRoad_EW",       # East-West 东西向
    location=(0, 0, 0.03),    # 略高于地面
    scale=(100, 6, 0.03),     # 长200m, 宽12m, 厚0.06m
    color=(0.12, 0.12, 0.14, 1.0)  # 深沥青色
)

# 南北向主干道
create_road(
    name="MainRoad_NS",       # North-South 南北向
    location=(0, 0, 0.03),
    scale=(6, 100, 0.03),     # 宽12m, 长200m, 厚0.06m
    color=(0.12, 0.12, 0.14, 1.0)
)

print("✓ 主干道十字交叉完成")

# ──────────────────────────────────────
# 4. 人行道（主干道两侧）
# ──────────────────────────────────────
# 东西向主干道 - 南侧人行道
create_sidewalk(
    name="Sidewalk_EW_S",
    location=(0, -8, 0.06),   # 道路南边8m
    scale=(100, 1.5, 0.04)     # 宽3m, 厚0.08m
)

# 东西向主干道 - 北侧人行道
create_sidewalk(
    name="Sidewalk_EW_N",
    location=(0, 8, 0.06),
    scale=(100, 1.5, 0.04)
)

# 南北向主干道 - 西侧人行道
create_sidewalk(
    name="Sidewalk_NS_W",
    location=(-8, 0, 0.06),
    scale=(1.5, 100, 0.04)
)

# 南北向主干道 - 东侧人行道
create_sidewalk(
    name="Sidewalk_NS_E",
    location=(8, 0, 0.06),
    scale=(1.5, 100, 0.04)
)

print("✓ 人行道完成")

# ──────────────────────────────────────
# 5. 次要道路（更窄一些）
# ──────────────────────────────────────
# 两条东西向次要道路
secondary_roads = [
    ("SecRoad_E1", (0, 25, 0.025), (100, 4, 0.02)),
    ("SecRoad_E2", (0, -25, 0.025), (100, 4, 0.02)),
    ("SecRoad_N1", (25, 0, 0.025), (4, 100, 0.02)),
    ("SecRoad_N2", (-25, 0, 0.025), (4, 100, 0.02)),
]

for name, loc, scl in secondary_roads:
    create_road(
        name=name,
        location=loc,
        scale=scl,
        color=(0.18, 0.18, 0.20, 1.0)  # 稍浅一点区分次干道
    )

print("✓ 次要道路完成")

# ──────────────────────────────────────
# 6. 道路交叉口的标线块（装饰用）
# ──────────────────────────────────────
intersections = [
    (0, 0),      # 中心十字路口
    (0, 25), (0, -25),   # 东西向次干道交叉
    (25, 0), (-25, 0),   # 南北向次干道交叉
    (25, 25), (25, -25), (-25, 25), (-25, -25),  # 四个角
]

for ix, iy in intersections:
    bpy.ops.mesh.primitive_cube_add(
        location=(ix, iy, 0.035)
    )
    marker = bpy.context.active_object
    marker.name = f"Intersection_{ix}_{iy}"
    marker.scale = (3, 3, 0.025)  # 6x6的交叉口标记

    # 浅色路面标记
    mat = bpy.data.materials.new(name=f"Inter_{ix}_{iy}_Mat")
    mat.use_nodes = False
    mat.diffuse_color = (0.25, 0.25, 0.27, 1.0)
    mat.roughness = 0.8
    marker.data.materials.append(mat)

print("✓ 交叉路口标记完成")

# ──────────────────────────────────────
# 完成！
# ──────────────────────────────────────
print("\n================================================")
print("  第2步完成！现在你应该能看到：")
print("  - 十字形主干道（深灰色）")
print("  - 主干道两侧的浅色人行道")
print("  - 4条次要道路")
print("  - 9个交叉路口")
print("")
print("  用鼠标中键旋转看看道路布局吧")
print("  下一步：运行 step3_buildings.py 添加建筑")
print("================================================")
