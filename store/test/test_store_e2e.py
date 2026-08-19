# -*- coding: utf-8 -*-
"""官方扩展端到端验证：加载 + operator 调用 + 单/双环算法。"""
import sys
import bpy
import bmesh
import addon_utils

MOD = "bl_ext.user_default.fill_select_between"
OP = "bl_ext.fill_select_between"


def build_sphere():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0)
    obj = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    return obj


def ring_by_lat(bm, lat):
    ring = {}
    for e in bm.edges:
        if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-3:
            ring.setdefault(round((e.verts[0].co.z + e.verts[1].co.z) / 2, 3), []).append(e)
    zs = sorted(ring)
    return set(ring[zs[lat]]), zs[lat]


def select_edges(bm, edges):
    for e in bm.edges:
        e.select = False
    for e in edges:
        e.select = True
    bmesh.update_edit_mesh(bpy.context.active_object.data)


def main():
    obj = build_sphere()  # 先建场景，再 enable（read_factory_settings 会清注册）
    ok = addon_utils.enable(MOD, default_set=True, persistent=True)
    print("[check] 扩展启用:", "PASS" if ok else "FAIL")
    print("[check] operator 可调用:", "PASS" if hasattr(bpy.ops, "bl_ext") and hasattr(bpy.ops.bl_ext, "fill_select_between") else "FAIL")

    bm = bmesh.from_edit_mesh(obj.data)

    # 双环：两环之间 96 面
    ring2, _ = ring_by_lat(bm, 2)
    ring6, _ = ring_by_lat(bm, 6)
    select_edges(bm, ring2 | ring6)
    res = getattr(bpy.ops.bl_ext, "fill_select_between")()
    bm = bmesh.from_edit_mesh(obj.data)
    sel = [f for f in bm.faces if f.select]
    print("[check] 双环之间=96:", "PASS" if res == {"FINISHED"} and len(sel) == 96 else f"FAIL {res} {len(sel)}")

    # 单环：闭合环内部 72 面
    bm = bmesh.from_edit_mesh(obj.data)
    ring1, _ = ring_by_lat(bm, 2)
    select_edges(bm, ring1)
    res = getattr(bpy.ops.bl_ext, "fill_select_between")()
    bm = bmesh.from_edit_mesh(obj.data)
    sel = [f for f in bm.faces if f.select]
    print("[check] 单环内部=72:", "PASS" if res == {"FINISHED"} and len(sel) == 72 else f"FAIL {res} {len(sel)}")

    # 无选中 → 取消
    bm = bmesh.from_edit_mesh(obj.data)
    select_edges(bm, set())
    res = getattr(bpy.ops.bl_ext, "fill_select_between")()
    print("[check] 无选中取消:", "PASS" if res == {"CANCELLED"} else f"FAIL {res}")

    # 快捷键已注册（代码注册的是 Shift+Q）
    found = False
    for km in bpy.context.window_manager.keyconfigs.addon.keymaps:
        if km.name == "Mesh":
            for kmi in km.keymap_items:
                if kmi.idname == OP and kmi.shift and kmi.type == "Q":
                    found = True
    print("[check] 快捷键 Shift+Q:", "PASS" if found else "FAIL")


if __name__ == "__main__":
    main()