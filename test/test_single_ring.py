# -*- coding: utf-8 -*-
"""单环(闭合→内部) + 双环(之间) 联合验证。"""
import bpy
import bmesh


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


def _load_addon():
    """从根目录把 addon 包加载注册（不依赖系统 addon 目录）。"""
    import sys, os, importlib.util
    root = r"C:\Users\hasee\blender-fill-select"
    spec = importlib.util.spec_from_file_location(
        "fill_select", os.path.join(root, "__init__.py"),
        submodule_search_locations=[root])
    mod = importlib.util.module_from_spec(spec)
    sys.modules["fill_select"] = mod
    spec.loader.exec_module(mod)
    mod.register()
    return mod


def main():
    obj = build_sphere()
    _load_addon()
    print("[check] 插件启用:", "PASS" if hasattr(bpy.ops.mesh, "fill_select") else "FAIL")

    # ===== 测试1：单条闭合环 → 选中环围住的内部（较小分量）=====
    bm = bmesh.from_edit_mesh(obj.data)
    ring, z = ring_by_lat(bm, 2)
    select_edges(bm, ring)
    res = bpy.ops.mesh.fill_select()
    bm = bmesh.from_edit_mesh(obj.data)
    sel = [f for f in bm.faces if f.select]
    # 纬线2 (z=-0.707) 围住的是 72 面的球冠
    expected = 72
    print(f"[check] 单环内部面数={expected}:", "PASS" if res == {"FINISHED"} and len(sel) == expected else f"FAIL {res} {len(sel)}")
    # 越界检查：选中面都在环下方（z <= z 环）
    outside = [f for f in sel if any(v.co.z > z + 1e-3 for v in f.verts)]
    print("[check] 无越界:", "PASS" if not outside else f"FAIL {len(outside)}")

    # ===== 测试2：单环在球上不同位置 =====
    for lat, expect in [(1, 48), (4, 120)]:
        bm = bmesh.from_edit_mesh(obj.data)
        ring, z = ring_by_lat(bm, lat)
        select_edges(bm, ring)
        res = bpy.ops.mesh.fill_select()
        bm = bmesh.from_edit_mesh(obj.data)
        sel = [f for f in bm.faces if f.select]
        print(f"[check] 单环纬线{lat} 内部={expect}:", "PASS" if len(sel) == expect else f"FAIL {len(sel)}")

    # ===== 测试3：双环 → 之间面带（原有功能回归）=====
    bm = bmesh.from_edit_mesh(obj.data)
    ring2, _ = ring_by_lat(bm, 2)
    ring6, _ = ring_by_lat(bm, 6)
    select_edges(bm, ring2 | ring6)
    res = bpy.ops.mesh.fill_select()
    bm = bmesh.from_edit_mesh(obj.data)
    sel = [f for f in bm.faces if f.select]
    print("[check] 双环之间=96:", "PASS" if res == {"FINISHED"} and len(sel) == 96 else f"FAIL {res} {len(sel)}")

    # ===== 测试4：无选中 → 取消 =====
    bm = bmesh.from_edit_mesh(obj.data)
    select_edges(bm, set())
    res = bpy.ops.mesh.fill_select()
    print("[check] 无选中取消:", "PASS" if res == {"CANCELLED"} else f"FAIL {res}")


if __name__ == "__main__":
    main()
