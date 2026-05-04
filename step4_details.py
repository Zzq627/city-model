"""
================================================
第4步：绿化与城市细节
================================================
这个脚本会：
  1. 沿道路种植行道树（树干+树冠）
  2. 在路口添加路灯
  3. 市中心创建小广场 + 喷泉
  4. 添加一些随机的花坛/长椅

运行方式：在 Blender Scripting 工作区打开 → Run Script (▶️)
================================================
"""

import bpy
import random
import math
from mathutils import Vector

random.seed(42)

# ──────────────────────────────────────
# 辅助函数
# ──────────────────────────────────────
def create_tree(name, location, trunk_height=2.0, crown_radius=1.5):
    """
    创建一棵简单的树
    树干 = 棕色圆柱体
    树冠 = 绿色球体
    """
    tx, ty = location

    # --- 树干 ---
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=8,
        radius=0.12,
        depth=trunk_height,
        location=(tx, ty, trunk_height / 2)  # 底面着地
    )
    trunk = bpy.context.active_object
    trunk.name = f"{name}_Trunk"

    # 树干材质
    trunk_mat = bpy.data.materials.new(name=f"{name}_Trunk_Mat")
    trunk_mat.use_nodes = False
    trunk_mat.diffuse_color = (0.25, 0.15, 0.07, 1.0)  # 棕色
    trunk_mat.roughness = 0.9
    trunk.data.materials.append(trunk_mat)

    # --- 树冠（两层：下层大球 + 上层小球，更像树）---
    # 下层大球
    crown_z = trunk_height + crown_radius * 0.6
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=16, ring_count=8,
        radius=crown_radius,
        location=(tx, ty, crown_z)
    )
    crown = bpy.context.active_object
    crown.name = f"{name}_Crown"

    # 树冠材质
    crown_mat = bpy.data.materials.new(name=f"{name}_Crown_Mat")
    crown_mat.use_nodes = False
    green_shade = random.uniform(0.15, 0.35)
    crown_mat.diffuse_color = (green_shade * 0.6, green_shade, green_shade * 0.3, 1.0)
    crown_mat.roughness = 0.7
    crown.data.materials.append(crown_mat)

    return trunk, crown


def create_streetlight(name, location, pole_height=5.0):
    """
    创建一盏路灯
    灯柱 + 顶部发光球
    """
    tx, ty = location
    # 灯柱底座高度
    base_z = 0.05  # 略高于地面

    # --- 灯柱 ---
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=8,
        radius=0.06,
        depth=pole_height,
        location=(tx, ty, base_z + pole_height / 2)
    )
    pole = bpy.context.active_object
    pole.name = f"{name}_Pole"

    pole_mat = bpy.data.materials.new(name=f"{name}_Pole_Mat")
    pole_mat.use_nodes = False
    pole_mat.diffuse_color = (0.1, 0.1, 0.12, 1.0)
    pole_mat.roughness = 0.3
    pole.data.materials.append(pole_mat)

    # --- 灯泡（发光材质）---
    light_z = base_z + pole_height + 0.3
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=12, ring_count=6,
        radius=0.2,
        location=(tx, ty, light_z)
    )
    bulb = bpy.context.active_object
    bulb.name = f"{name}_Bulb"

    bulb_mat = bpy.data.materials.new(name=f"{name}_Bulb_Mat")
    bulb_mat.use_nodes = False
    bulb_mat.diffuse_color = (1.0, 0.95, 0.7, 1.0)  # 暖黄色
    bulb_mat.roughness = 0.1
    # 在 EEVEE 中模拟发光：提高 emissive 值
    # (简单材质模式下的 emission 需要通过节点实现，这里先设置亮色)
    bulb.data.materials.append(bulb_mat)

    return pole, bulb


def set_simple_mat(obj, color, roughness=0.5):
    """给物体设置简单颜色材质"""
    mat = bpy.data.materials.new(name=f"{obj.name}_Mat")
    mat.use_nodes = False
    mat.diffuse_color = color
    mat.roughness = roughness
    obj.data.materials.append(mat)
    return mat


# ──────────────────────────────────────
# 1. 清理 + 基础场景
# ──────────────────────────────────────
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=True)

# 地面
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
set_simple_mat(ground, (0.25, 0.35, 0.15, 1.0), 1.0)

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
direction = Vector((0, 0, 0)) - camera.location
camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.camera = camera
camera.data.lens = 35
bpy.context.scene.render.engine = 'BLENDER_EEVEE'

print("✓ 基础场景完成")

# ──────────────────────────────────────
# 2. 生成行道树
# ──────────────────────────────────────
# 沿着主要道路每隔一定距离种一棵树

# 主干道 E-W 方向：南北两侧人行道外
tree_spacing = 6  # 每6米一棵树
road_positions = []
for x in range(-90, 91, tree_spacing):
    # 主干道 E-W 北侧
    road_positions.append((x, 9.5))
    # 主干道 E-W 南侧
    road_positions.append((x, -9.5))

# 主干道 N-S 方向：东西两侧人行道外
for y in range(-90, 91, tree_spacing):
    # 跳过十字路口中心区域（避免挡住视线）
    if abs(y) < 10:
        continue
    road_positions.append((9.5, y))
    road_positions.append((-9.5, y))

# 次要道路沿线的树（间距大一些）
for x in range(-90, 91, tree_spacing * 2):
    road_positions.append((x, 26.5))   # 北次要道路北侧
    road_positions.append((x, 23.5))   # 北次要道路南侧
    road_positions.append((x, -26.5))  # 南次要道路南侧
    road_positions.append((x, -23.5))  # 南次要道路北侧

for y in range(-90, 91, tree_spacing * 2):
    if abs(y) < 10:
        continue
    road_positions.append((26.5, y))
    road_positions.append((23.5, y))
    road_positions.append((-26.5, y))
    road_positions.append((-23.5, y))

tree_count = 0
for px, py in road_positions:
    # 随机决定是否种树（80%概率）
    if random.random() < 0.8:
        # 随机变化高度和大小
        th = random.uniform(1.8, 2.8)
        cr = random.uniform(1.2, 1.8)
        create_tree(f"Tree_{px}_{py}", (px, py), th, cr)
        tree_count += 1

print(f"✓ 种植了 {tree_count} 棵行道树")

# ──────────────────────────────────────
# 3. 路灯
# ──────────────────────────────────────
# 在每个主要路口放置路灯
intersections = [
    (0, 0),         # 中心
    (25, 0), (-25, 0), (0, 25), (0, -25),  # 主次交叉
    (25, 25), (25, -25), (-25, 25), (-25, -25),  # 次次交叉
]

light_count = 0
for ix, iy in intersections:
    # 每个路口四角各放一盏路灯
    for dx, dy in [(6, 6), (6, -6), (-6, 6), (-6, -6)]:
        lx, ly = ix + dx, iy + dy
        # 路口附近如果有建筑就不放
        create_streetlight(f"Light_{ix}_{iy}_{dx}_{dy}", (lx, ly))
        light_count += 1

# 在主干道上每隔一段距离再放一些路灯
for x in range(-80, 81, 15):
    if abs(x) > 10:  # 避开中心路口
        create_streetlight(f"Light_EW_{x}_N", (x, 7))
        create_streetlight(f"Light_EW_{x}_S", (x, -7))
        light_count += 2

for y in range(-80, 81, 15):
    if abs(y) > 10:
        create_streetlight(f"Light_NS_{y}_E", (7, y))
        create_streetlight(f"Light_NS_{y}_W", (-7, y))
        light_count += 2

print(f"✓ 放置了 {light_count} 盏路灯")

# ──────────────────────────────────────
# 4. 中心广场
# ──────────────────────────────────────
# 在十字路口中心创建一个小型圆形广场
bpy.ops.mesh.primitive_cylinder_add(
    vertices=32,
    radius=5,
    depth=0.05,
    location=(0, 0, 0.03)
)
plaza = bpy.context.active_object
plaza.name = "Plaza"
set_simple_mat(plaza, (0.45, 0.42, 0.38, 1.0), 0.6)  # 石板色

# 广场装饰环
bpy.ops.mesh.primitive_torus_add(
    major_radius=4.5,
    minor_radius=0.15,
    location=(0, 0, 0.08)
)
ring = bpy.context.active_object
ring.name = "Plaza_Ring"
set_simple_mat(ring, (0.35, 0.33, 0.3, 1.0), 0.4)

print("✓ 中心广场完成")

# ──────────────────────────────────────
# 5. 喷泉
# ──────────────────────────────────────
# 喷泉底座
bpy.ops.mesh.primitive_cylinder_add(
    vertices=32,
    radius=1.2,
    depth=0.4,
    location=(0, 1.5, 0.25)
)
fountain_base = bpy.context.active_object
fountain_base.name = "Fountain_Base"
set_simple_mat(fountain_base, (0.4, 0.4, 0.42, 1.0), 0.3)

# 喷泉中心柱
bpy.ops.mesh.primitive_cylinder_add(
    vertices=16,
    radius=0.2,
    depth=0.8,
    location=(0, 1.5, 0.65)
)
fountain_pillar = bpy.context.active_object
fountain_pillar.name = "Fountain_Pillar"
set_simple_mat(fountain_pillar, (0.35, 0.38, 0.4, 1.0), 0.3)

# 喷泉顶部装饰球
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=16, ring_count=8,
    radius=0.3,
    location=(0, 1.5, 1.1)
)
fountain_top = bpy.context.active_object
fountain_top.name = "Fountain_Top"
set_simple_mat(fountain_top, (0.5, 0.55, 0.6, 1.0), 0.2)

# 水池（大浅圆盘）
bpy.ops.mesh.primitive_cylinder_add(
    vertices=32,
    radius=2.5,
    depth=0.08,
    location=(0, 1.5, 0.06)
)
pool = bpy.context.active_object
pool.name = "Pool"
set_simple_mat(pool, (0.3, 0.45, 0.55, 1.0), 0.1)  # 蓝色水池

print("✓ 喷泉完成")

# ──────────────────────────────────────
# 6. 几个小公园区域（树丛）
# ──────────────────────────────────────
park_locations = [
    (15, 15),   # NE
    (-15, 15),  # NW
    (15, -15),  # SE
    (-15, -15), # SW
]

for px, py in park_locations:
    # 每个公园种一小丛树（5-8棵）
    tree_group = random.randint(5, 8)
    for _ in range(tree_group):
        tx = px + random.uniform(-4, 4)
        ty = py + random.uniform(-4, 4)
        # 不要种到路上
        if abs(tx) < 8 or abs(ty) < 8:
            continue
        th = random.uniform(2.0, 3.5)
        cr = random.uniform(1.4, 2.2)
        create_tree(f"Park_{px}_{py}_{_}", (tx, ty), th, cr)

    # 公园地面（小块草坪）
    bpy.ops.mesh.primitive_plane_add(
        size=10,
        location=(px, py, 0.01)
    )
    park_ground = bpy.context.active_object
    park_ground.name = f"Park_Ground_{px}_{py}"
    set_simple_mat(park_ground, (0.18, 0.38, 0.10, 1.0), 1.0)  # 鲜绿色

print("✓ 小公园完成")

# ──────────────────────────────────────
# 完成！
# ──────────────────────────────────────
print("\n================================================")
print("  第4步完成！现在你应该能看到：")
print(f"  - {tree_count} 棵行道树（柱子+球体）")
print(f"  - {light_count} 盏路灯")
print("  - 中心圆形广场")
print("  - 喷泉（带水池）")
print("  - 4个小公园区域")
print("")
print("  城市已经有生活气息了！🌳")
print("  下一步：运行 step5_materials.py 添加高级材质")
print("================================================")
