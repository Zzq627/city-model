"""
================================================
第6步：完整城市生成器（整合版）
================================================
这是一个完整的城市建模脚本，整合了前面所有步骤。
你可以修改下方 "可调参数" 区域的数值来定制城市。

运行方式：在 Blender Scripting 工作区打开 → Run Script (▶️)

生成内容包括：
  - 地面 + 天空 + 光照
  - 道路网格（主干道 + 次要道路 + 人行道）
  - 建筑群（带 PBR 材质，市中心高楼）
  - 行道树 + 路灯
  - 中心广场 + 喷泉
================================================
"""

import bpy
import random
import math
from mathutils import Vector

# ╔══════════════════════════════════════════════════════════╗
# ║            可调参数（修改这里来定制你的城市）              ║
# ╚══════════════════════════════════════════════════════════╝

SEED = 42                     # 随机种子（改数字=不同城市布局）
CITY_SIZE = 200               # 城市总大小（米），默认200×200
BUILDING_DENSITY = 1.0        # 建筑密度 (0.5=稀疏, 1.0=正常, 1.5=密集)
TREE_DENSITY = 1.0            # 树木密度 (0.5=稀疏, 1.0=正常)
SKY_TURBIDITY = 2.5           # 天空浑浊度 (2=晴, 5=薄雾, 10=阴)
SUN_ENERGY = 4.0              # 太阳光强度
CAMERA_HEIGHT = 70            # 相机高度（米）
CAMERA_DISTANCE = 90          # 相机离中心距离（米）

# 道路设置
MAIN_ROAD_WIDTH = 12          # 主干道宽度（米）
SEC_ROAD_WIDTH = 8            # 次要道路宽度（米）
SIDEWALK_WIDTH = 3            # 人行道宽度（米）

# 建筑设置
MAX_BUILDING_HEIGHT = 35      # 最高建筑高度（米）
MIN_BUILDING_HEIGHT = 5       # 最低建筑高度（米）

# ╔══════════════════════════════════════════════════════════╗
# ║                  代码开始（不用修改）                      ║
# ╚══════════════════════════════════════════════════════════╝

random.seed(SEED)

# ──────────────────────────────────────
# 材质工厂
# ──────────────────────────────────────
def make_material(name, base_color, roughness=0.5, metallic=0.0,
                  specular=0.5, emission_strength=0.0, emission_color=(0, 0, 0, 1)):
    """创建 Principled BSDF 节点材质"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new(type='ShaderNodeOutputMaterial')
    out.location = (400, 0)
    bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    bsdf.location = (0, 0)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    bsdf.inputs['Base Color'].default_value = base_color
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Specular IOR Level'].default_value = specular

    if emission_strength > 0:
        bsdf.inputs['Emission Color'].default_value = emission_color
        bsdf.inputs['Emission Strength'].default_value = emission_strength

    return mat


# ──────────────────────────────────────
# 场景初始化
# ──────────────────────────────────────
def setup_scene():
    """清理场景并设置基础环境"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=True)

    # 地面
    half = CITY_SIZE / 2
    bpy.ops.mesh.primitive_plane_add(size=CITY_SIZE, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "Ground"
    ground.data.materials.append(
        make_material("Ground", (0.18, 0.35, 0.10, 1.0), roughness=1.0, specular=0.0)
    )

    # 天空（使用 Sky Texture 节点）
    world = bpy.context.scene.world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    sky = nodes.new(type='ShaderNodeTexSky')
    sky.location = (-200, 0)
    sky.sun_direction = (0.3, -0.2, 0.85)
    sky.turbidity = SKY_TURBIDITY
    sky.ground_albedo = 0.3

    bg = nodes.new(type='ShaderNodeBackground')
    bg.location = (0, 0)
    bg.inputs['Strength'].default_value = 1.2

    out_w = nodes.new(type='ShaderNodeOutputWorld')
    out_w.location = (200, 0)

    links.new(sky.outputs['Color'], bg.inputs['Color'])
    links.new(bg.outputs['Background'], out_w.inputs['Surface'])

    # 太阳光
    bpy.ops.object.light_add(type='SUN', location=(50, -30, 80))
    sun = bpy.context.active_object
    sun.name = "Sun"
    sun.data.energy = SUN_ENERGY
    sun.data.color = (1.0, 0.95, 0.85)
    sun.data.angle = 0.53

    # 相机
    bpy.ops.object.camera_add(
        location=(CAMERA_DISTANCE, -CAMERA_DISTANCE, CAMERA_HEIGHT)
    )
    camera = bpy.context.active_object
    camera.name = "MainCamera"
    direction = Vector((0, 0, 0)) - camera.location
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = camera
    camera.data.lens = 35

    # 渲染设置
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.eevee.taa_render_samples = 64
    scene.eevee.use_shadows = True
    scene.eevee.use_gtao = True

    print("✓ 场景初始化完成")


# ──────────────────────────────────────
# 道路系统
# ──────────────────────────────────────
def build_roads():
    """创建完整的道路网络"""
    road_mat = make_material("Road", (0.07, 0.07, 0.09, 1.0), roughness=0.9, specular=0.05)
    side_mat = make_material("Sidewalk", (0.5, 0.5, 0.5, 1.0), roughness=0.7)

    half = CITY_SIZE / 2
    mw = MAIN_ROAD_WIDTH / 2   # 主干道半宽
    sw = SEC_ROAD_WIDTH / 2    # 次干道半宽
    sdw = SIDEWALK_WIDTH       # 人行道宽度

    def add_road(name, loc, scale):
        bpy.ops.mesh.primitive_cube_add(location=loc)
        obj = bpy.context.active_object
        obj.name = name
        obj.scale = scale
        obj.data.materials.append(road_mat)

    def add_sidewalk(name, loc, scale):
        bpy.ops.mesh.primitive_cube_add(location=loc)
        obj = bpy.context.active_object
        obj.name = name
        obj.scale = scale
        obj.data.materials.append(side_mat)

    # 主干道（十字交叉）
    add_road("MainRoad_EW", (0, 0, 0.03), (half, mw, 0.03))
    add_road("MainRoad_NS", (0, 0, 0.03), (mw, half, 0.03))

    # 人行道
    sidewalk_offset = mw + sdw / 2
    add_sidewalk("SW_EW_N", (0, sidewalk_offset, 0.06), (half, sdw / 2, 0.04))
    add_sidewalk("SW_EW_S", (0, -sidewalk_offset, 0.06), (half, sdw / 2, 0.04))
    add_sidewalk("SW_NS_E", (sidewalk_offset, 0, 0.06), (sdw / 2, half, 0.04))
    add_sidewalk("SW_NS_W", (-sidewalk_offset, 0, 0.06), (sdw / 2, half, 0.04))

    # 次要道路
    sec_spacing = 25
    sec_road_mat = make_material("SecRoad", (0.15, 0.15, 0.17, 1.0), roughness=0.9, specular=0.05)
    for offset in [sec_spacing, -sec_spacing]:
        add_road(f"SecRoad_EY{offset}", (0, offset, 0.025), (half, sw, 0.02))
        add_road(f"SecRoad_NX{offset}", (offset, 0, 0.025), (sw, half, 0.02))
        # 把材质替换成次干道材质
        bpy.context.active_object.data.materials.clear()
        bpy.context.active_object.data.materials.append(sec_road_mat)

    print("✓ 道路网络完成")


# ──────────────────────────────────────
# 建筑系统
# ──────────────────────────────────────
def build_buildings():
    """在道路网格之间生成建筑群"""
    half = CITY_SIZE / 2
    mw = MAIN_ROAD_WIDTH / 2
    sw = SEC_ROAD_WIDTH / 2
    sdw = SIDEWALK_WIDTH
    setback = mw + sdw + 1   # 建筑退让道路的距离

    # 定义区块边界
    sec_spacing = 25
    edges = [-half + 5, -sec_spacing, 0, sec_spacing, half - 5]

    # 准备材质缓存
    glass_tints = [
        (0.5, 0.65, 0.75, 1.0),
        (0.55, 0.7, 0.65, 1.0),
        (0.45, 0.6, 0.7, 1.0),
        (0.35, 0.5, 0.65, 1.0),
    ]

    building_count = 0

    for i in range(len(edges) - 1):
        for j in range(len(edges) - 1):
            x_min, x_max = edges[i], edges[i + 1]
            y_min, y_max = edges[j], edges[j + 1]

            # 跳过道路所在的区域
            if (x_min < mw and x_max > -mw):  # N-S主路
                continue
            if (y_min < mw and y_max > -mw):  # E-W主路
                continue

            # 跳过次要道路
            skip = False
            for offset in [sec_spacing, -sec_spacing]:
                if x_min < offset + sw and x_max > offset - sw:
                    skip = True
                if y_min < offset + sw and y_max > offset - sw:
                    skip = True
            if skip:
                continue

            # 添加建筑退让
            bx_min = x_min + setback if x_min > 0 else x_min + 1
            bx_max = x_max - setback if x_max > 0 else x_max - 1
            by_min = y_min + setback if y_min > 0 else y_min + 1
            by_max = y_max - setback if y_max > 0 else y_max - 1

            block_w = bx_max - bx_min
            block_d = by_max - by_min

            if block_w < 5 or block_d < 5:
                continue

            # 距市中心距离
            cx, cy = (bx_min + bx_max) / 2, (by_min + by_max) / 2
            dist = math.sqrt(cx**2 + cy**2)

            max_h = min(MAX_BUILDING_HEIGHT, 35 - dist * 0.35)
            min_h = max(MIN_BUILDING_HEIGHT, max_h * 0.3)

            # 计算能放几栋建筑
            cols = max(1, int(block_w / 8 * BUILDING_DENSITY))
            rows = max(1, int(block_d / 8 * BUILDING_DENSITY))

            sx = block_w / max(cols, 1)
            sy = block_d / max(rows, 1)

            for row in range(min(rows, 6)):  # 限制每区块最多6行
                for col in range(min(cols, 6)):
                    bx = bx_min + sx * (col + 0.5) + random.uniform(-1, 1)
                    by = by_min + sy * (row + 0.5) + random.uniform(-1, 1)

                    # 确保在边界内
                    bx = max(bx_min + 1.5, min(bx_max - 1.5, bx))
                    by = max(by_min + 1.5, min(by_max - 1.5, by))

                    bw = random.uniform(3.0, 5.0)
                    bd = random.uniform(3.0, 5.0)
                    bh = random.uniform(min_h, max_h)

                    # 地标建筑
                    is_landmark = dist < 18 and random.random() < 0.12
                    if is_landmark:
                        bh *= 2.0
                        bw *= 1.3
                        bd *= 1.3

                    # 创建建筑立方体
                    z_pos = bh / 2
                    bpy.ops.mesh.primitive_cube_add(
                        location=(bx, by, z_pos)
                    )
                    bldg = bpy.context.active_object
                    bldg.name = f"Bldg_{building_count}"
                    bldg.scale = (bw / 2, bd / 2, bh / 2)

                    # 分配材质
                    r = random.random()
                    if is_landmark or (dist < 15 and r < 0.4):
                        mat = make_material(
                            f"Glass_{building_count}",
                            random.choice(glass_tints),
                            roughness=0.15, specular=1.0, metallic=0.05
                        )
                    elif r < 0.6:
                        g = random.uniform(0.3, 0.6)
                        mat = make_material(
                            f"Concrete_{building_count}",
                            (g, g, g, 1.0), roughness=0.7, specular=0.2
                        )
                    else:
                        g = random.uniform(0.1, 0.3)
                        mat = make_material(
                            f"Dark_{building_count}",
                            (g, g, g + 0.02, 1.0), roughness=0.5
                        )

                    bldg.data.materials.append(mat)
                    building_count += 1

    print(f"✓ 建筑群完成（{building_count} 栋）")
    return building_count


# ──────────────────────────────────────
# 绿化系统
# ──────────────────────────────────────
def build_trees():
    """沿主干道种植行道树"""
    trunk_mat = make_material("Trunk", (0.22, 0.13, 0.06, 1.0), roughness=0.9)
    half = CITY_SIZE / 2
    mw = MAIN_ROAD_WIDTH / 2
    sdw = SIDEWALK_WIDTH
    tree_offset = mw + sdw + 1.5

    count = 0
    spacing = max(4, int(6 / TREE_DENSITY))

    for x in range(int(-half + 10), int(half - 9), spacing):
        for side in [tree_offset, -tree_offset]:
            if abs(x) < 12:  # 跳过市中心路口
                continue
            if random.random() < 0.75 * TREE_DENSITY:
                th = random.uniform(1.8, 3.0)

                # 树干
                bpy.ops.mesh.primitive_cylinder_add(
                    vertices=8, radius=0.12, depth=th,
                    location=(x, side, th / 2)
                )
                bpy.context.active_object.data.materials.append(trunk_mat)
                bpy.context.active_object.name = f"Tree_T_{count}"

                # 树冠
                cr = random.uniform(1.3, 2.0)
                crown_mat = make_material(
                    f"Crown_{count}",
                    (random.uniform(0.1, 0.25), random.uniform(0.25, 0.4), 0.07, 1.0),
                    roughness=0.7
                )
                bpy.ops.mesh.primitive_uv_sphere_add(
                    segments=12, ring_count=6, radius=cr,
                    location=(x, side, th + cr * 0.5)
                )
                bpy.context.active_object.data.materials.append(crown_mat)
                bpy.context.active_object.name = f"Tree_C_{count}"

                count += 1

    print(f"✓ 行道树完成（{count} 棵）")
    return count


# ──────────────────────────────────────
# 路灯系统
# ──────────────────────────────────────
def build_streetlights():
    """沿道路放置路灯"""
    pole_mat = make_material("Pole", (0.08, 0.08, 0.1, 1.0),
                             roughness=0.3, metallic=0.8)
    bulb_mat = make_material("Bulb", (1.0, 0.9, 0.6, 1.0),
                             roughness=0.1, emission_strength=5.0,
                             emission_color=(1.0, 0.9, 0.6, 1.0))

    half = CITY_SIZE / 2
    mw = MAIN_ROAD_WIDTH / 2
    light_offset = mw + 1

    count = 0
    for x in range(int(-half + 15), int(half - 14), 12):
        for side in [light_offset, -light_offset]:
            if abs(x) < 10:
                continue

            # 灯柱
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=8, radius=0.05, depth=5.0,
                location=(x, side, 2.55)
            )
            bpy.context.active_object.data.materials.append(pole_mat)
            bpy.context.active_object.name = f"Light_P_{count}"

            # 灯泡
            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=10, ring_count=5, radius=0.18,
                location=(x, side, 5.2)
            )
            bpy.context.active_object.data.materials.append(bulb_mat)
            bpy.context.active_object.name = f"Light_B_{count}"

            count += 1

    print(f"✓ 路灯完成（{count} 盏）")
    return count


# ──────────────────────────────────────
# 中心广场
# ──────────────────────────────────────
def build_plaza():
    """在市中心创建广场和喷泉"""
    plaza_mat = make_material("Plaza", (0.42, 0.40, 0.36, 1.0), roughness=0.55)
    stone_mat = make_material("Stone", (0.38, 0.38, 0.40, 1.0), roughness=0.3)
    water_mat = make_material("Water", (0.2, 0.4, 0.6, 1.0),
                              roughness=0.05, specular=1.0)

    # 圆形广场
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=32, radius=5.5, depth=0.05, location=(0, 0, 0.03)
    )
    bpy.context.active_object.data.materials.append(plaza_mat)
    bpy.context.active_object.name = "Plaza"

    # 喷泉水池
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=32, radius=2.8, depth=0.08, location=(0, 1.8, 0.06)
    )
    bpy.context.active_object.data.materials.append(water_mat)
    bpy.context.active_object.name = "Fountain_Pool"

    # 喷泉底座
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24, radius=1.0, depth=0.5, location=(0, 1.8, 0.3)
    )
    bpy.context.active_object.data.materials.append(stone_mat)
    bpy.context.active_object.name = "Fountain_Base"

    # 喷泉柱
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16, radius=0.15, depth=1.0, location=(0, 1.8, 0.8)
    )
    bpy.context.active_object.data.materials.append(stone_mat)
    bpy.context.active_object.name = "Fountain_Pillar"

    # 喷泉顶球
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=16, ring_count=8, radius=0.25, location=(0, 1.8, 1.35)
    )
    bpy.context.active_object.data.materials.append(
        make_material("Fountain_Top", (0.5, 0.52, 0.55, 1.0), roughness=0.2, metallic=0.3)
    )
    bpy.context.active_object.name = "Fountain_Top"

    # 广场边缘装饰环
    bpy.ops.mesh.primitive_torus_add(
        major_radius=5.2, minor_radius=0.1, location=(0, 0, 0.08)
    )
    bpy.context.active_object.data.materials.append(
        make_material("Ring", (0.35, 0.33, 0.30, 1.0), roughness=0.3, metallic=0.5)
    )
    bpy.context.active_object.name = "Plaza_Ring"

    print("✓ 中心广场完成")


# ──────────────────────────────────────
# 主流程
# ──────────────────────────────────────
def main():
    print("\n" + "=" * 50)
    print("   🏙️  小型城市建模 - 完整版")
    print("=" * 50 + "\n")

    print(f"城市大小: {CITY_SIZE}×{CITY_SIZE}m")
    print(f"随机种子: {SEED}")
    print(f"建筑密度: {BUILDING_DENSITY}")
    print(f"树木密度: {TREE_DENSITY}\n")

    setup_scene()
    build_roads()
    n_buildings = build_buildings()
    n_trees = build_trees()
    n_lights = build_streetlights()
    build_plaza()

    print("\n" + "=" * 50)
    print("   🎉 城市建模完成！")
    print(f"   {n_buildings} 栋建筑 | {n_trees} 棵树 | {n_lights} 盏路灯")
    print("")
    print("   试试这些操作：")
    print("   - 鼠标中键旋转视角")
    print("   - Shift+鼠标中键平移")
    print("   - 按 F12 渲染画面")
    print("   - 按 Numpad 0 切换到相机视角")
    print("=" * 50)


# 运行！
main()
