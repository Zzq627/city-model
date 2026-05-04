"""
================================================
🏙️ 一键城市生成器
================================================
在 Blender 中运行此脚本即可立刻生成一座完整的微型城市。

使用方法：
  1. 打开 Blender
  2. 切换到 Scripting 工作区
  3. 打开此文件 → 点击 Run Script (▶️)

或者命令行一键启动：
  "D:\blender-5.1.0-windows-x64\blender.exe" --python city_all_in_one.py

你可以修改下方 "城市参数" 来定制城市外观
================================================
"""

import bpy
import random
import math
from mathutils import Vector

# ═══════════════════════════════════════════
#           城市参数（修改这里！）
# ═══════════════════════════════════════════
SEED = 42              # 换数字 = 不同城市
CITY_SIZE = 200        # 城市大小（米）
BUILDING_DENSITY = 1.0 # 建筑密度 0.5~1.5
TREE_AMOUNT = 1.0      # 树木数量 0~2
SKY_TURBIDITY = 2.5    # 天空 2=晴天 5=多云
SUN_POWER = 4.0        # 阳光强度
CAMERA_POS = (90, -90, 70)  # 相机位置 (x, y, z)

# ═══════════════════════════════════════════
#          以下代码可以不用管
# ═══════════════════════════════════════════

random.seed(SEED)

# ---- 材质工具 ----
def mat(name, color, rough=0.5, metal=0.0, spec=0.5, emit=0.0, emit_color=(0, 0, 0, 1)):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    bsdf = m.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (0, 0)
    out = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
    out.location = (300, 0)
    m.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Specular IOR Level'].default_value = spec
    if emit > 0:
        bsdf.inputs['Emission Color'].default_value = emit_color
        bsdf.inputs['Emission Strength'].default_value = emit
    return m

# ---- 清理场景 ----
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=True)
print("⏳ 正在生成城市...\n")

# ---- 地面 ----
half = CITY_SIZE / 2
bpy.ops.mesh.primitive_plane_add(size=CITY_SIZE, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(
    mat("Ground", (0.18, 0.35, 0.10, 1.0), rough=1.0, spec=0.0))
bpy.context.active_object.name = "Ground"

# ---- 天空 ----
w = bpy.context.scene.world
w.use_nodes = True
wn = w.node_tree.nodes
wn.clear()
sky = wn.new('ShaderNodeTexSky')
sky.turbidity = SKY_TURBIDITY
sky.sun_direction = (0.3, -0.2, 0.85)
bg = wn.new('ShaderNodeBackground')
bg.inputs['Strength'].default_value = 1.2
o = wn.new('ShaderNodeOutputWorld')
w.node_tree.links.new(sky.outputs['Color'], bg.inputs['Color'])
w.node_tree.links.new(bg.outputs['Background'], o.inputs['Surface'])

# ---- 太阳 ----
bpy.ops.object.light_add(type='SUN', location=(50, -30, 80))
bpy.context.active_object.data.energy = SUN_POWER
bpy.context.active_object.data.color = (1.0, 0.95, 0.85)

# ---- 相机 ----
bpy.ops.object.camera_add(location=CAMERA_POS)
cam = bpy.context.active_object
cam.name = "MainCamera"
cam.data.lens = 35
bpy.context.scene.camera = cam
d = Vector((0, 0, 0)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ---- 渲染 ----
bpy.context.scene.render.engine = 'BLENDER_EEVEE'
bpy.context.scene.render.resolution_x = 1920
bpy.context.scene.render.resolution_y = 1080
bpy.context.scene.eevee.taa_render_samples = 64

# ---- 道路 ----
road_mat = mat("Road", (0.07, 0.07, 0.09, 1.0), rough=0.9, spec=0.05)
sec_mat = mat("SecRoad", (0.15, 0.15, 0.17, 1.0), rough=0.9, spec=0.05)
sw_mat = mat("Sidewalk", (0.5, 0.5, 0.5, 1.0), rough=0.7)

mw, sw, sdw = 6, 4, 1.5  # 主干半宽, 次干半宽, 人行半宽

for name, loc, scl, mt in [
    ("Main_EW", (0, 0, 0.03), (half, mw, 0.03), road_mat),
    ("Main_NS", (0, 0, 0.03), (mw, half, 0.03), road_mat),
    ("Sec_E1", (0, 25, 0.025), (half, sw, 0.02), sec_mat),
    ("Sec_E2", (0, -25, 0.025), (half, sw, 0.02), sec_mat),
    ("Sec_N1", (25, 0, 0.025), (sw, half, 0.02), sec_mat),
    ("Sec_N2", (-25, 0, 0.025), (sw, half, 0.02), sec_mat),
    # 人行道
    ("SW_1", (0, mw+sdw, 0.06), (half, sdw, 0.04), sw_mat),
    ("SW_2", (0, -mw-sdw, 0.06), (half, sdw, 0.04), sw_mat),
    ("SW_3", (mw+sdw, 0, 0.06), (sdw, half, 0.04), sw_mat),
    ("SW_4", (-mw-sdw, 0, 0.06), (sdw, half, 0.04), sw_mat),
]:
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scl
    obj.data.materials.append(mt)

print("✓ 道路网络")

# ---- 建筑 ----
glass_tints = [
    (0.5, 0.65, 0.75, 1.0), (0.55, 0.7, 0.65, 1.0),
    (0.45, 0.6, 0.7, 1.0), (0.35, 0.5, 0.65, 1.0),
]
# 定义建筑区块：每个区块 (name, x_min, x_max, y_min, y_max)
# 区块在道路之间，避免道路和人行道
setback = mw + sdw + 2  # 主干道退让距离
sec_setback = sw + 1    # 次干道退让距离

blocks = [
    # 内圈4个区块（市中心）
    ("NE_Inner",  setback, 25 - sec_setback,  setback, 25 - sec_setback),
    ("NW_Inner", -25 + sec_setback, -setback,  setback, 25 - sec_setback),
    ("SE_Inner",  setback, 25 - sec_setback, -25 + sec_setback, -setback),
    ("SW_Inner", -25 + sec_setback, -setback, -25 + sec_setback, -setback),
    # 外圈区块
    ("E_N", 25 + sec_setback, half - 5,  setback, 25 - sec_setback),
    ("E_M", 25 + sec_setback, half - 5, -25 + sec_setback, -setback),
    ("E_S", 25 + sec_setback, half - 5, -half + 5, -25 - sec_setback),
    ("W_N", -half + 5, -25 - sec_setback,  setback, 25 - sec_setback),
    ("W_M", -half + 5, -25 - sec_setback, -25 + sec_setback, -setback),
    ("W_S", -half + 5, -25 - sec_setback, -half + 5, -25 - sec_setback),
    ("N_W", -25 + sec_setback, -setback, 25 + sec_setback, half - 5),
    ("N_E",  setback, 25 - sec_setback, 25 + sec_setback, half - 5),
    ("S_W", -25 + sec_setback, -setback, -half + 5, -25 - sec_setback),
    ("S_E",  setback, 25 - sec_setback, -half + 5, -25 - sec_setback),
]
bldg_n = 0

for _, x1, x2, y1, y2 in blocks:
    bw, bd = x2 - x1, y2 - y1
    if bw < 5 or bd < 5: continue

    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    dist = math.sqrt(cx**2 + cy**2)
    max_h = min(35, 35 - dist * 0.35)
    min_h = max(5, max_h * 0.3)

    cols = max(1, int(bw / 8 * BUILDING_DENSITY))
    rows = max(1, int(bd / 8 * BUILDING_DENSITY))
    sx, sy = bw / cols, bd / rows

    for r in range(min(rows, 5)):
        for c in range(min(cols, 5)):
            bx = x1 + sx * (c + 0.5) + random.uniform(-1, 1)
            by = y1 + sy * (r + 0.5) + random.uniform(-1, 1)
            bx = max(x1 + 1.5, min(x2 - 1.5, bx))
            by = max(y1 + 1.5, min(y2 - 1.5, by))

            bw2 = random.uniform(3, 5)
            bd2 = random.uniform(3, 5)
            bh2 = random.uniform(min_h, max_h)

            if dist < 18 and random.random() < 0.12:
                bh2 *= 2.0; bw2 *= 1.3; bd2 *= 1.3

            bpy.ops.mesh.primitive_cube_add(
                location=(bx, by, bh2 / 2))
            obj = bpy.context.active_object
            obj.name = f"Bldg_{bldg_n}"
            obj.scale = (bw2 / 2, bd2 / 2, bh2 / 2)

            rng = random.random()
            if (dist < 15 and rng < 0.4) or bh2 > 30:
                m = mat(f"G_{bldg_n}", random.choice(glass_tints),
                        rough=0.15, spec=1.0, metal=0.05)
            elif rng < 0.6:
                g = random.uniform(0.3, 0.6)
                m = mat(f"C_{bldg_n}", (g, g, g, 1.0), rough=0.7, spec=0.2)
            else:
                g = random.uniform(0.1, 0.3)
                m = mat(f"D_{bldg_n}", (g, g, g + 0.02, 1.0), rough=0.5)
            obj.data.materials.append(m)
            bldg_n += 1

print(f"✓ 建筑群 ({bldg_n} 栋)")

# ---- 树木 ----
trunk_m = mat("Trunk", (0.22, 0.13, 0.06, 1.0), rough=0.9)
tree_n = 0
tree_off = mw + sdw + 1.5

for x in range(int(-half + 10), int(half - 9), max(4, int(6 / TREE_AMOUNT))):
    for side in [tree_off, -tree_off]:
        if abs(x) < 12 or random.random() > 0.75 * TREE_AMOUNT:
            continue
        th = random.uniform(1.8, 3.0)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=8, radius=0.12, depth=th, location=(x, side, th / 2))
        bpy.context.active_object.data.materials.append(trunk_m)
        bpy.context.active_object.name = f"Trunk_{tree_n}"

        cr = random.uniform(1.3, 2.0)
        cm = mat(f"Cr_{tree_n}", (random.uniform(0.1, 0.25),
                 random.uniform(0.25, 0.4), 0.07, 1.0), rough=0.7)
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=12, ring_count=6, radius=cr,
            location=(x, side, th + cr * 0.5))
        bpy.context.active_object.data.materials.append(cm)
        bpy.context.active_object.name = f"Crown_{tree_n}"
        tree_n += 1

print(f"✓ 树木 ({tree_n} 棵)")

# ---- 路灯 ----
pole_m = mat("Pole", (0.08, 0.08, 0.1, 1.0), rough=0.3, metal=0.8)
bulb_m = mat("Bulb", (1.0, 0.9, 0.6, 1.0), rough=0.1, emit=5.0,
             emit_color=(1.0, 0.9, 0.6, 1.0))
light_n = 0
light_off = mw + 1

for x in range(int(-half + 15), int(half - 14), 12):
    for side in [light_off, -light_off]:
        if abs(x) < 10: continue
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=8, radius=0.05, depth=5.0, location=(x, side, 2.55))
        bpy.context.active_object.data.materials.append(pole_m)
        bpy.context.active_object.name = f"Pole_{light_n}"
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=10, ring_count=5, radius=0.18, location=(x, side, 5.2))
        bpy.context.active_object.data.materials.append(bulb_m)
        bpy.context.active_object.name = f"Bulb_{light_n}"
        light_n += 1

print(f"✓ 路灯 ({light_n} 盏)")

# ---- 广场 ----
bpy.ops.mesh.primitive_cylinder_add(
    vertices=32, radius=5.5, depth=0.05, location=(0, 0, 0.03))
bpy.context.active_object.data.materials.append(
    mat("Plaza", (0.42, 0.40, 0.36, 1.0), rough=0.55))
bpy.context.active_object.name = "Plaza"

bpy.ops.mesh.primitive_torus_add(
    major_radius=5.2, minor_radius=0.1, location=(0, 0, 0.08))
bpy.context.active_object.data.materials.append(
    mat("Ring", (0.35, 0.33, 0.30, 1.0), rough=0.3, metal=0.5))
bpy.context.active_object.name = "Plaza_Ring"

# 喷泉
bpy.ops.mesh.primitive_cylinder_add(
    vertices=32, radius=2.8, depth=0.08, location=(0, 1.8, 0.06))
bpy.context.active_object.data.materials.append(
    mat("Water", (0.2, 0.4, 0.6, 1.0), rough=0.05, spec=1.0))
bpy.context.active_object.name = "Fountain_Pool"

for loc, rad, dep, nm in [
    ((0, 1.8, 0.3), 1.0, 0.5, "F_Base"),
    ((0, 1.8, 0.8), 0.15, 1.0, "F_Pillar"),
]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rad, depth=dep, location=loc)
    bpy.context.active_object.data.materials.append(
        mat("Stone", (0.38, 0.38, 0.40, 1.0), rough=0.3))
    bpy.context.active_object.name = nm

bpy.ops.mesh.primitive_uv_sphere_add(
    segments=16, ring_count=8, radius=0.25, location=(0, 1.8, 1.35))
bpy.context.active_object.data.materials.append(
    mat("F_Top", (0.5, 0.52, 0.55, 1.0), rough=0.2, metal=0.3))
bpy.context.active_object.name = "Fountain_Top"

print("✓ 中心广场\n")

# ---- 完成 ----
print("=" * 50)
print(f"  🎉 城市生成完毕！")
print(f"  {bldg_n} 栋建筑 | {tree_n} 棵树 | {light_n} 盏路灯")
print("")
print("  操作提示：")
print("  鼠标中键拖拽 = 旋转视角")
print("  滚轮         = 缩放")
print("  Shift+中键   = 平移")
print("  Numpad 0     = 相机视角")
print("  F12          = 渲染画面")
print("=" * 50)
