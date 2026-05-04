"""
================================================
第3步：建筑群
================================================
这个脚本会：
  1. 在道路之间的区块内放置建筑
  2. 建筑靠近市中心更高（CBD效果）
  3. 随机变化建筑宽度、深度、颜色
  4. 建筑有简单的灰度材质

运行方式：在 Blender Scripting 工作区打开 → Run Script (▶️)
================================================
"""

import bpy
import random
from mathutils import Vector

# ──────────────────────────────────────
# 0. 设置随机种子（保证每次运行结果一致，方便调试）
# ──────────────────────────────────────
random.seed(42)

# ──────────────────────────────────────
# 辅助函数
# ──────────────────────────────────────
def create_building(name, location, width, depth, height, color):
    """
    创建一栋建筑（一个立方体）
    name     = 建筑名称
    location = (x, y, z) 位置（z = 建筑底部高度）
    width    = 宽度（x方向）
    depth    = 深度（y方向）
    height   = 高度（z方向）
    color    = (r, g, b, a) 颜色
    """
    # 建筑的 z 位置 = 地面高度 + 建筑高度的一半
    # 因为 Blender 立方体的 origin 在几何中心
    z_pos = height / 2

    bpy.ops.mesh.primitive_cube_add(
        location=(location[0], location[1], z_pos)
    )
    building = bpy.context.active_object
    building.name = name
    building.scale = (width / 2, depth / 2, height / 2)

    # 创建建筑材质
    mat = bpy.data.materials.new(name=f"{name}_Mat")
    mat.use_nodes = False
    mat.diffuse_color = color
    mat.roughness = 0.5  # 中等粗糙度（像混凝土外墙）
    mat.specular_intensity = 0.1  # 低反光
    building.data.materials.append(mat)

    return building


# ──────────────────────────────────────
# 1. 清理场景 + 创建基础场景
# ──────────────────────────────────────
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=True)

# 地面
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
mat = bpy.data.materials.new(name="Ground_Mat")
mat.use_nodes = False
mat.diffuse_color = (0.25, 0.35, 0.15, 1.0)
mat.roughness = 1.0
ground.data.materials.append(mat)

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

# ──────────────────────────────────────
# 2. 创建道路网络（和 step2 一样，精简版）
# ──────────────────────────────────────
def quick_road(name, loc, scale, color=(0.12, 0.12, 0.14, 1.0)):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    m = bpy.data.materials.new(name=f"{name}_M")
    m.use_nodes = False
    m.diffuse_color = color
    m.roughness = 0.9
    obj.data.materials.append(m)

# 主干道
quick_road("MainRoad_EW", (0, 0, 0.03), (100, 6, 0.03))
quick_road("MainRoad_NS", (0, 0, 0.03), (6, 100, 0.03))

# 次要道路
quick_road("SecRoad_E1", (0, 25, 0.025), (100, 4, 0.02), (0.18, 0.18, 0.20, 1.0))
quick_road("SecRoad_E2", (0, -25, 0.025), (100, 4, 0.02), (0.18, 0.18, 0.20, 1.0))
quick_road("SecRoad_N1", (25, 0, 0.025), (4, 100, 0.02), (0.18, 0.18, 0.20, 1.0))
quick_road("SecRoad_N2", (-25, 0, 0.025), (4, 100, 0.02), (0.18, 0.18, 0.20, 1.0))

print("✓ 道路网络完成")

# ──────────────────────────────────────
# 3. 定义城市区块
# ──────────────────────────────────────
# 每个区块是一个矩形区域 (x_min, x_max, y_min, y_max)
# 道路宽约12m(主干)或8m(次干)，人行道约3m
# 所以建筑从道路边缘退让约2m

blocks = [
    # 内圈4个区块（靠市中心，会生成更高建筑）
    ("NE_Inner",  10, 23,  10, 23),
    ("NW_Inner", -23, -10,  10, 23),
    ("SE_Inner",  10, 23, -23, -10),
    ("SW_Inner", -23, -10, -23, -10),

    # 外圈8个区块（城市外围，建筑较矮）
    # 东侧
    ("E_North",  27, 50,  2, 23),
    ("E_Mid",    27, 50, -23, -2),
    ("E_South",  27, 50, -50, -27),
    # 西侧
    ("W_North", -50, -27,  2, 23),
    ("W_Mid",   -50, -27, -23, -2),
    ("W_South", -50, -27, -50, -27),
    # 北侧（中间）
    ("N_Center", -23, 23,  27, 50),
    # 南侧（中间）
    ("S_Center", -23, 23, -50, -27),
]

# ──────────────────────────────────────
# 4. 在每个区块内放置建筑
# ──────────────────────────────────────
building_count = 0

for block_name, x_min, x_max, y_min, y_max in blocks:
    # 计算区块尺寸
    block_w = x_max - x_min   # 区块宽度
    block_d = y_max - y_min   # 区块深度

    # 计算这个区块距离市中心的远近
    # 市中心在 (0, 0)，越近建筑越高
    center_x = (x_min + x_max) / 2
    center_y = (y_min + y_max) / 2
    dist_from_center = (center_x**2 + center_y**2) ** 0.5

    # 根据距离决定建筑高度范围
    # 市中心最高 30m，边缘最低 5m
    max_height = max(8, 30 - dist_from_center * 0.4)
    min_height = max(4, max_height * 0.4)

    # 决定在这个区块内放多少栋建筑
    # 每栋建筑占地约 4-6m 宽, 4-6m 深，加上间距约2m
    cols = max(2, int(block_w / 8))   # 每行几栋
    rows = max(2, int(block_d / 8))   # 每列几栋

    # 实际间距
    spacing_x = block_w / cols
    spacing_y = block_d / rows

    for row in range(rows):
        for col in range(cols):
            # 计算建筑位置（加一点随机偏移让布局更自然）
            bx = x_min + spacing_x * (col + 0.5) + random.uniform(-1.5, 1.5)
            by = y_min + spacing_y * (row + 0.5) + random.uniform(-1.5, 1.5)

            # 限制建筑不要超出区块边界
            bx = max(x_min + 2, min(x_max - 2, bx))
            by = max(y_min + 2, min(y_max - 2, by))

            # 随机建筑尺寸
            bw = random.uniform(3.0, 5.5)  # 宽度 3-5.5m
            bd = random.uniform(3.0, 5.5)  # 深度 3-5.5m
            bh = random.uniform(min_height, max_height)  # 高度

            # 随机颜色（灰度 + 偶尔暖灰偏棕）
            rng = random.random()
            if rng < 0.6:
                # 中灰到浅灰
                gray = random.uniform(0.25, 0.55)
                color = (gray, gray, gray, 1.0)
            elif rng < 0.8:
                # 暖灰（带点棕色）
                base = random.uniform(0.3, 0.5)
                color = (base + 0.05, base, base - 0.05, 1.0)
            elif rng < 0.9:
                # 白色/米白
                base = random.uniform(0.7, 0.9)
                color = (base, base - 0.02, base - 0.06, 1.0)
            else:
                # 深灰/深色玻璃外观
                base = random.uniform(0.08, 0.2)
                color = (base, base + 0.02, base + 0.05, 1.0)

            # 地标建筑：20% 概率在市中心附近生成稍高且颜色特殊的建筑
            if dist_from_center < 20 and random.random() < 0.2:
                bh *= 1.5  # 更高
                color = (random.uniform(0.4, 0.6),
                         random.uniform(0.5, 0.7),
                         random.uniform(0.7, 0.85), 1.0)  # 蓝灰色玻璃

            building_count += 1
            create_building(
                name=f"Bldg_{block_name}_{row}_{col}",
                location=(bx, by, 0),
                width=bw,
                depth=bd,
                height=bh,
                color=color
            )

print(f"✓ 建筑群完成，共生成 {building_count} 栋建筑")

# ──────────────────────────────────────
# 完成！
# ──────────────────────────────────────
print("\n================================================")
print("  第3步完成！现在你应该能看到：")
print(f"  - {building_count} 栋建筑分布在道路两侧")
print("  - 市中心附近建筑更高（CBD效果）")
print("  - 各种灰色调的建筑物")
print("")
print("  旋转视角查看城市天际线吧 🏙️")
print("  下一步：运行 step4_details.py 添加绿化与路灯")
print("================================================")
