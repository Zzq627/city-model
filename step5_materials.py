"""
================================================
第5步：材质与灯光
================================================
这个脚本会展示如何使用 Blender 节点材质系统：
  1. 用 Principled BSDF 节点创建逼真材质
  2. 玻璃幕墙、混凝土、沥青、金属等材质
  3. 设置更好的环境光和 HDRI 风格天空
  4. 路灯加发光效果

运行方式：在 Blender Scripting 工作区打开 → Run Script (▶️)
================================================
"""

import bpy
import random
from mathutils import Vector

random.seed(42)

# ──────────────────────────────────────
# 辅助函数：通过节点创建材质
# ──────────────────────────────────────
def create_node_material(name, base_color, roughness, metallic=0.0,
                          specular=0.5, emission_strength=0.0,
                          emission_color=(0, 0, 0, 1)):
    """
    使用 Principled BSDF 节点创建材质
    这是 Blender 的标准 PBR 材质系统

    base_color        = (r, g, b, a) 基础颜色
    roughness         = 0.0(光滑) ~ 1.0(粗糙)
    metallic          = 0.0(非金属) ~ 1.0(金属)
    specular          = 高光强度
    emission_strength = 发光强度 (>0 表示自发光)
    emission_color    = 发光颜色
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True  # 开启节点系统
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    # 清空默认节点
    nodes.clear()

    # --- 创建节点 ---
    # 输出节点（必须有的最终输出）
    output_node = nodes.new(type='ShaderNodeOutputMaterial')
    output_node.location = (400, 0)

    # Principled BSDF（核心材质节点）
    principled = nodes.new(type='ShaderNodeBsdfPrincipled')
    principled.location = (0, 0)

    # 连接 Principled → 输出
    links.new(principled.outputs['BSDF'], output_node.inputs['Surface'])

    # --- 设置材质参数 ---
    principled.inputs['Base Color'].default_value = base_color
    principled.inputs['Roughness'].default_value = roughness
    principled.inputs['Metallic'].default_value = metallic
    principled.inputs['Specular IOR Level'].default_value = specular

    # 发光
    if emission_strength > 0:
        principled.inputs['Emission Color'].default_value = emission_color
        principled.inputs['Emission Strength'].default_value = emission_strength

    return mat


def create_glass_material(name, tint_color=(0.6, 0.7, 0.8, 1.0)):
    """创建玻璃幕墙材质（带一点颜色，有反射）"""
    return create_node_material(
        name=name,
        base_color=tint_color,
        roughness=0.15,       # 很光滑
        metallic=0.05,        # 极少量金属感
        specular=1.0,         # 高反射
    )


def create_concrete_material(name, gray_level=0.5):
    """创建混凝土材质"""
    return create_node_material(
        name=name,
        base_color=(gray_level, gray_level, gray_level, 1.0),
        roughness=0.7,        # 粗糙表面
        metallic=0.0,
        specular=0.2,
    )


def create_road_material(name):
    """创建沥青路面材质"""
    return create_node_material(
        name=name,
        base_color=(0.08, 0.08, 0.1, 1.0),
        roughness=0.9,
        metallic=0.0,
        specular=0.05,
    )


def create_grass_material(name):
    """创建草地材质"""
    return create_node_material(
        name=name,
        base_color=(0.15, 0.35, 0.08, 1.0),
        roughness=1.0,
        metallic=0.0,
        specular=0.0,
    )


def create_water_material(name):
    """创建水面材质（带一点蓝色发光模拟水）"""
    return create_node_material(
        name=name,
        base_color=(0.2, 0.4, 0.6, 1.0),
        roughness=0.05,
        metallic=0.0,
        specular=1.0,
    )


def create_emission_material(name, color, strength=3.0):
    """创建发光材质（用于灯泡等）"""
    return create_node_material(
        name=name,
        base_color=color,
        roughness=0.1,
        metallic=0.0,
        specular=0.5,
        emission_strength=strength,
        emission_color=color,
    )


# ──────────────────────────────────────
# 辅助函数：建造建筑（复用 step3 的逻辑）
# ──────────────────────────────────────
def create_building(name, location, width, depth, height):
    """创建一栋建筑并设置材质"""
    z_pos = height / 2

    bpy.ops.mesh.primitive_cube_add(
        location=(location[0], location[1], z_pos)
    )
    building = bpy.context.active_object
    building.name = name
    building.scale = (width / 2, depth / 2, height / 2)

    # 根据距离和随机决定建筑类型
    dist = (location[0]**2 + location[1]**2) ** 0.5

    rng = random.random()
    if dist < 15 and rng < 0.5:
        # 市中心高楼：玻璃幕墙
        tint = random.choice([
            (0.5, 0.65, 0.75, 1.0),   # 蓝灰
            (0.55, 0.7, 0.65, 1.0),   # 青绿
            (0.4, 0.55, 0.7, 1.0),    # 深蓝
        ])
        mat = create_glass_material(f"{name}_Glass", tint)
    elif rng < 0.7:
        # 普通混凝土
        gray = random.uniform(0.3, 0.65)
        mat = create_concrete_material(f"{name}_Concrete", gray)
    else:
        # 深色外观
        gray = random.uniform(0.1, 0.3)
        mat = create_concrete_material(f"{name}_Dark", gray)

    building.data.materials.append(mat)
    return building


# ──────────────────────────────────────
# 1. 清理场景 + 基础环境
# ──────────────────────────────────────
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=True)

print("⏳ 正在生成城市（包含材质和灯光）...")

# ── 地面 ──
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
ground.data.materials.append(create_grass_material("Ground_Mat"))

# ── 天空（使用渐变天空节点）──
world = bpy.context.scene.world
world.use_nodes = True
nodes = world.node_tree.nodes
links = world.node_tree.links

# 清空世界节点
nodes.clear()

# 使用 Sky Texture 节点创建更真实的天空
sky_tex = nodes.new(type='ShaderNodeTexSky')
sky_tex.location = (-200, 0)
# 设置太阳方向（和我们的太阳光一致）
sky_tex.sun_direction = (0.3, -0.2, 0.9)
sky_tex.turbidity = 2.2      # 2.2 = 晴朗天空
sky_tex.ground_albedo = 0.3   # 地面反射

bg_node = nodes.new(type='ShaderNodeBackground')
bg_node.location = (0, 0)
bg_node.inputs['Strength'].default_value = 1.2

output_node = nodes.new(type='ShaderNodeOutputWorld')
output_node.location = (200, 0)

links.new(sky_tex.outputs['Color'], bg_node.inputs['Color'])
links.new(bg_node.outputs['Background'], output_node.inputs['Surface'])

print("✓ Sky Texture 天空设置完成")

# ── 太阳光 ──
bpy.ops.object.light_add(type='SUN', location=(50, -30, 80))
sun = bpy.context.active_object
sun.name = "Sun"
sun.data.energy = 4.0
sun.data.color = (1.0, 0.95, 0.85)
# 设置太阳角度（与 Sky Texture 匹配）
sun.data.angle = 0.53  # 太阳视角约0.53度

print("✓ 太阳光设置完成")

# ── 相机 ──
bpy.ops.object.camera_add(location=(90, -90, 70))
camera = bpy.context.active_object
camera.name = "MainCamera"
direction = Vector((0, 0, 0)) - camera.location
camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.camera = camera
camera.data.lens = 35

# ── 渲染设置 ──
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080

# EEVEE 设置提高画质
scene.eevee.taa_render_samples = 64       # 抗锯齿采样
scene.eevee.use_shadows = True
scene.eevee.use_raytracing = True         # 光线追踪（如果支持）
scene.eevee.use_gtao = True               # 环境光遮蔽

# ──────────────────────────────────────
# 2. 道路网络（带材质）
# ──────────────────────────────────────
road_mat = create_road_material("Road_Mat")

def quick_road(name, loc, scale):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(road_mat)

quick_road("MainRoad_EW", (0, 0, 0.03), (100, 6, 0.03))
quick_road("MainRoad_NS", (0, 0, 0.03), (6, 100, 0.03))
quick_road("SecRoad_E1", (0, 25, 0.025), (100, 4, 0.02))
quick_road("SecRoad_E2", (0, -25, 0.025), (100, 4, 0.02))
quick_road("SecRoad_N1", (25, 0, 0.025), (4, 100, 0.02))
quick_road("SecRoad_N2", (-25, 0, 0.025), (4, 100, 0.02))

# 人行道材质
sidewalk_mat = create_node_material("Sidewalk_Mat", (0.55, 0.55, 0.55, 1.0), 0.7)
for loc, scl in [
    ((0, 8, 0.06), (100, 1.5, 0.04)),
    ((0, -8, 0.06), (100, 1.5, 0.04)),
    ((8, 0, 0.06), (1.5, 100, 0.04)),
    ((-8, 0, 0.06), (1.5, 100, 0.04)),
]:
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = f"Sidewalk_{loc[0]}_{loc[1]}"
    obj.scale = scl
    obj.data.materials.append(sidewalk_mat)

print("✓ 道路网络（带 PBR 材质）完成")

# ──────────────────────────────────────
# 3. 建筑群
# ──────────────────────────────────────
blocks = [
    ("NE_Inner",  10, 23,  10, 23),
    ("NW_Inner", -23, -10,  10, 23),
    ("SE_Inner",  10, 23, -23, -10),
    ("SW_Inner", -23, -10, -23, -10),
    ("E_North",   27, 50,   2, 23),
    ("E_Mid",     27, 50, -23, -2),
    ("E_South",   27, 50, -50, -27),
    ("W_North",  -50, -27,   2, 23),
    ("W_Mid",    -50, -27, -23, -2),
    ("W_South",  -50, -27, -50, -27),
    ("N_Center", -23, 23,  27, 50),
    ("S_Center", -23, 23, -50, -27),
]

building_count = 0
for block_name, x_min, x_max, y_min, y_max in blocks:
    block_w = x_max - x_min
    block_d = y_max - y_min

    center_x = (x_min + x_max) / 2
    center_y = (y_min + y_max) / 2
    dist = (center_x**2 + center_y**2) ** 0.5

    max_height = max(8, 30 - dist * 0.4)
    min_height = max(4, max_height * 0.4)

    cols = max(2, int(block_w / 8))
    rows = max(2, int(block_d / 8))
    spacing_x = block_w / cols
    spacing_y = block_d / rows

    for row in range(rows):
        for col in range(cols):
            bx = x_min + spacing_x * (col + 0.5) + random.uniform(-1.5, 1.5)
            by = y_min + spacing_y * (row + 0.5) + random.uniform(-1.5, 1.5)
            bx = max(x_min + 2, min(x_max - 2, bx))
            by = max(y_min + 2, min(y_max - 2, by))

            bw = random.uniform(3.0, 5.5)
            bd = random.uniform(3.0, 5.5)
            bh = random.uniform(min_height, max_height)

            # 市中心地标
            if dist < 20 and random.random() < 0.15:
                bh *= 1.8

            create_building(f"Bldg_{block_name}_{row}_{col}", (bx, by, 0), bw, bd, bh)
            building_count += 1

print(f"✓ 建筑群完成（{building_count} 栋，带高级材质）")

# ──────────────────────────────────────
# 4. 行道树
# ──────────────────────────────────────
tree_count = 0
for x in range(-90, 91, 6):
    for side in [9.5, -9.5]:
        if abs(x) > 8 or abs(side) > 8:
            if random.random() < 0.7:
                th = random.uniform(1.8, 2.8)

                # 树干
                bpy.ops.mesh.primitive_cylinder_add(
                    vertices=8, radius=0.12, depth=th,
                    location=(x, side, th / 2)
                )
                trunk = bpy.context.active_object
                trunk.name = f"Tree_{x}_{side}_T"
                trunk.data.materials.append(
                    create_node_material("Trunk_Brown", (0.25, 0.15, 0.07, 1.0), 0.9)
                )

                # 树冠
                cr = random.uniform(1.2, 1.8)
                bpy.ops.mesh.primitive_uv_sphere_add(
                    segments=16, ring_count=8, radius=cr,
                    location=(x, side, th + cr * 0.6)
                )
                crown = bpy.context.active_object
                crown.name = f"Tree_{x}_{side}_C"
                crown.data.materials.append(
                    create_node_material("Crown_Green",
                        (random.uniform(0.1, 0.25), random.uniform(0.25, 0.45), 0.08, 1.0),
                        0.7)
                )
                tree_count += 1

print(f"✓ 行道树完成（{tree_count} 棵）")

# ──────────────────────────────────────
# 5. 路灯（带发光材质）
# ──────────────────────────────────────
lamp_emission_mat = create_emission_material(
    "Lamp_Glow", (1.0, 0.9, 0.6, 1.0), strength=5.0
)
lamp_pole_mat = create_node_material(
    "Lamp_Pole", (0.1, 0.1, 0.12, 1.0), 0.3, metallic=0.8
)

light_count = 0
for x in range(-75, 76, 12):
    for side in [6.5, -6.5]:
        if abs(x) > 8:
            px, py = x, side

            # 灯柱
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=8, radius=0.06, depth=5.0,
                location=(px, py, 2.55)
            )
            pole = bpy.context.active_object
            pole.name = f"Lamp_{px}_{py}_P"
            pole.data.materials.append(lamp_pole_mat)

            # 灯泡
            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=12, ring_count=6, radius=0.2,
                location=(px, py, 5.2)
            )
            bulb = bpy.context.active_object
            bulb.name = f"Lamp_{px}_{py}_B"
            bulb.data.materials.append(lamp_emission_mat)

            light_count += 1

print(f"✓ 路灯完成（{light_count} 盏，带发光材质）")

# ──────────────────────────────────────
# 6. 中心广场 + 喷泉
# ──────────────────────────────────────

# 广场平台
bpy.ops.mesh.primitive_cylinder_add(
    vertices=32, radius=5, depth=0.05, location=(0, 0, 0.03)
)
plaza = bpy.context.active_object
plaza.name = "Plaza"
plaza.data.materials.append(
    create_node_material("Plaza_Stone", (0.45, 0.42, 0.38, 1.0), 0.6)
)

# 喷泉底座
bpy.ops.mesh.primitive_cylinder_add(
    vertices=32, radius=1.2, depth=0.4, location=(0, 1.5, 0.25)
)
fb = bpy.context.active_object
fb.name = "Fountain_Base"
fb.data.materials.append(
    create_node_material("Fountain_Stone", (0.4, 0.4, 0.42, 1.0), 0.3)
)

# 喷泉水池
bpy.ops.mesh.primitive_cylinder_add(
    vertices=32, radius=2.5, depth=0.08, location=(0, 1.5, 0.06)
)
pool = bpy.context.active_object
pool.name = "Pool"
pool.data.materials.append(create_water_material("Pool_Water"))

print("✓ 广场与喷泉完成")

# ──────────────────────────────────────
# 完成！
# ──────────────────────────────────────
print("\n================================================")
print("  第5步完成！现在你应该能看到：")
print(f"  - 使用了 Principled BSDF 节点材质的完整城市")
print("  - Sky Texture 逼真天空")
print("  - 玻璃幕墙高楼（市中心带蓝色反光）")
print("  - 粗糙混凝土建筑（外围区域）")
print(f"  - {light_count} 盏发光的暖黄色路灯")
print("  - 喷泉水池带水面材质")
print("")
print("  试着按 F12 渲染一张看看效果吧！🎨")
print("  下一步：step6_final.py 整合所有元素")
print("================================================")
