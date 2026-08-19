# -*- coding: utf-8 -*-
"""验证：封闭环 + 多余边 时当前算法行为（用户反馈问题）。"""
import bpy
import bmesh
import importlib.util

_spec = importlib.util.spec_from_file_location("fs_alg", r"C:\Users\hasee\blender-fill-select\fill_select.py")
fs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fs)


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


def one_attached_edge(bm, ring):
    """找一条'一端在环上、另一端在环外'的边（连接环与相邻纬线）。"""
    rv = set()
    for e in ring:
        rv.update(e.verts)
    for e in bm.edges:
        if e in ring:
            continue
        a, b = e.verts
        if (a in rv) != (b in rv):
            return e
    return None


def select_edges(bm, edges):
    for e in bm.edges:
        e.select = False
    for e in edges:
        e.select = True
    bmesh.update_edit_mesh(bpy.context.active_object.data)


def run_case(name, edges, expect_desc):
    sel_edges = [e for e in bm.edges if e.select]
    groups = fs.group_edges_into_rings(sel_edges)
    print(f"[check] {name}: 选中边数={len(sel_edges)}, 分组数={len(groups)}, 各组大小={[len(g) for g in groups]}")
    print(f"[check] {name}: 各组闭合={[fs.is_closed_ring(g) for g in groups]}")
    res = fs.fill_select_from_edges(bm)
    bmesh.update_edit_mesh(obj.data)  # 对齐 operator：fill 后提交再读
    bm2 = bmesh.from_edit_mesh(obj.data)
    sel = [f for f in bm2.faces if f.select]
    print(f"[check] {name}: 填充面数={len(sel)} (fill返回={len(res) if res else res}) 期望≈{expect_desc}")


def main():
    global bm, obj
    obj = build_sphere()
    bm = bmesh.from_edit_mesh(obj.data)

    # 案例1：一条封闭环(纬线2) + 一条附着边
    ring, _ = ring_by_lat(bm, 2)
    extra = one_attached_edge(bm, ring)
    select_edges(bm, ring | {extra})
    run_case("封闭环+1附着边", None, "72（单环内部）")

    # 案例2：一条封闭环 + 多条附着边（模拟手选多选）
    ring, _ = ring_by_lat(bm, 2)
    extras = set()
    for _ in range(5):
        e = one_attached_edge(bm, ring)
        if e is None:
            break
        extras.add(e)
        # 排除已选，继续找下一个：改用"不在ring也不在extras"
        ring_set = set(ring) | extras
    select_edges(bm, ring | extras)
    run_case("封闭环+5附着边", None, "72（单环内部）")

    # 案例3：两条封闭环 + 一条附着边（应仍走两环之间）
    ring2, _ = ring_by_lat(bm, 2)
    ring6, _ = ring_by_lat(bm, 6)
    extra = one_attached_edge(bm, ring2)
    select_edges(bm, ring2 | ring6 | {extra})
    run_case("两环+1附着边", None, "96（两环之间）")


if __name__ == "__main__":
    main()
