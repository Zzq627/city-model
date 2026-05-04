"""
第2步：加载场景 → 添加道路 → 渲染 → 保存
"""
import bpy

# 加载上一步的 .blend
bpy.ops.wm.open_mainfile(filepath="C:/Users/DELL/Desktop/city-model/step1.blend")
bpy.context.scene.render.resolution_x = 640
bpy.context.scene.render.resolution_y = 360

# 沥青材质（用简单颜色，避免节点树兼容问题）
road_mat = bpy.data.materials.new(name="Road")
road_mat.diffuse_color = (0.08, 0.08, 0.1, 1.0)
road_mat.roughness = 0.9

# 东西向主干道（长条盒子）
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.03))
ew = bpy.context.active_object
ew.name = "MainRoad_EW"
ew.scale = (100, 6, 0.03)
ew.data.materials.append(road_mat)

# 南北向主干道
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.03))
ns = bpy.context.active_object
ns.name = "MainRoad_NS"
ns.scale = (6, 100, 0.03)
ns.data.materials.append(road_mat)

# 4条次要道路
sec_mat = bpy.data.materials.new(name="SecRoad")
sec_mat.diffuse_color = (0.15, 0.15, 0.17, 1.0)
sec_mat.roughness = 0.9

for off in [25, -25]:
    for axis, name, scl in [
        ("x", f"SecRoad_N_{off}", (4, 100, 0.02)),
        ("y", f"SecRoad_E_{off}", (100, 4, 0.02)),
    ]:
        loc = (off, 0, 0.025) if axis == "x" else (0, off, 0.025)
        bpy.ops.mesh.primitive_cube_add(location=loc)
        obj = bpy.context.active_object
        obj.name = name
        obj.scale = scl
        obj.data.materials.append(sec_mat)

print("✓ 道路网络：2条主干道 + 4条次要道路")

# 保存 + 渲染
bpy.ops.wm.save_as_mainfile(filepath="C:/Users/DELL/Desktop/city-model/step2.blend")
bpy.context.scene.render.filepath = "C:/Users/DELL/Desktop/city-model/step2_preview.png"
bpy.ops.render.render(write_still=True)
print("✓ 第2步完成")
