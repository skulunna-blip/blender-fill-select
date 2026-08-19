# -*- coding: utf-8 -*-
"""验证 fill_select 扩展副本的边选择同步修复：
权重模式选中两行环 → fill_select 只填环间带（8 面），不是全选 16 面。
依赖 weight_manager 扩展提供 _grow_edge_loop。
"""
import bpy, addon_utils, bmesh, sys

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4, size=2)
obj = bpy.context.active_object
bpy.context.view_layer.objects.active = obj

wm = sys.modules.get("bl_ext.user_default.weight_manager") or \
    addon_utils.enable("bl_ext.user_default.weight_manager", default_set=True)
fs = addon_utils.enable("bl_ext.user_default.fill_select_between", default_set=True)
print("[SYNC] weight_manager:", wm.__name__ if wm else None)
print("[SYNC] fill_select:", fs.__name__ if fs else None)
if fs is None:
    print("=== 结果: FAIL (fill_select enable 失败) ===")
    bpy.ops.wm.quit_blender()
    raise SystemExit(1)

# 选两行环：行1(y=-0.5) + 行3(y=0.5)
bm = bmesh.new(); bm.from_mesh(obj.data)
bm.edges.ensure_lookup_table(); bm.verts.ensure_lookup_table()
row1 = wm._grow_edge_loop(bm, next(e for e in bm.edges
                                   if sorted(v.index for v in e.verts) == sorted((1*5+0, 1*5+1))))
row3 = wm._grow_edge_loop(bm, next(e for e in bm.edges
                                   if sorted(v.index for v in e.verts) == sorted((3*5+0, 3*5+1))))
bm.free()
wm._set_edge_selection(obj, "PAINT_WEIGHT", row1, add=False)
wm._set_edge_selection(obj, "PAINT_WEIGHT", row3, add=True)
print("[SYNC] mesh 选中边:", sum(1 for e in obj.data.edges if e.select))

bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
res = bpy.ops.bl_ext.fill_select_between()
wp_sel = [i for i, p in enumerate(obj.data.polygons) if p.select]
bpy.ops.object.mode_set(mode="OBJECT")
ok = res == {"FINISHED"} and 0 < len(wp_sel) < 16
print(f"[SYNC] fill 返回 {res}，填出 {len(wp_sel)} 面（期望 >0 且 <16）")
print("=== 结果:", "PASS" if ok else "FAIL", "===")
bpy.ops.wm.quit_blender()
