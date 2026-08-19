# -*- coding: utf-8 -*-
"""在 UV 球上验证"两条纬线环 → 选中之间面带"算法。"""
import bpy
import bmesh
from collections import deque

# 载入算法函数
import sys
sys.path.insert(0, r"C:\Users\hasee\blender-fill-select\test")
from algorithm_probe import faces_between_rings


def build_sphere():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0)
    obj = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    return obj


def select_latitude_rings(bm, lat1, lat2):
    """选中两条纬线（纬度环上的边）。纬度环 = 处于同高度 z 的边。"""
    # 环 edge = 两端点 z 近似相等的边（水平环边）
    ring_edges_by_z = {}
    for e in bm.edges:
        z0, z1 = e.verts[0].co.z, e.verts[1].co.z
        if abs(z0 - z1) < 1e-3:  # 水平边
            ring_edges_by_z.setdefault(round((z0 + z1) / 2, 3), []).append(e)
    zs = sorted(ring_edges_by_z)
    # ring_count=12 纬线，取第 lat1/lat2 条
    ringA = ring_edges_by_z[zs[lat1]]
    ringB = ring_edges_by_z[zs[lat2]]
    for e in bm.edges:
        e.select = False
    for e in ringA + ringB:
        e.select = True
    return set(ringA), set(ringB)


def main():
    obj = build_sphere()
    bm = bmesh.from_edit_mesh(obj.data)
    bm.faces.ensure_lookup_table()

    # 取两条纬线环：纬线 2 和纬线 6（之间有 3 条面环）
    ringA, ringB = select_latitude_rings(bm, 2, 6)
    print(f"环A {len(ringA)} 边, 环B {len(ringB)} 边")

    # 期望：两环之间包含 3 条纬线面带（每带 24 面）? 需验证
    sel = faces_between_rings(bm, ringA, ringB)
    print(f"选中面数: {len(sel)}")

    # 验证：所有选中面都应位于两条纬线之间（z 范围在环A和环B之间）
    zA = [v.co.z for e in ringA for v in e.verts]
    zB = [v.co.z for e in ringB for v in e.verts]
    zmin, zmax = min(min(zA), min(zB)), max(max(zA), max(zB))
    outside = [f for f in sel if any(v.co.z < zmin - 1e-3 or v.co.z > zmax + 1e-3 for v in f.verts)]
    print(f"越界面数: {len(outside)} (期望 0)")
    ok1 = len(outside) == 0

    # 验证：选中面数 > 0 且为 24 的倍数（纬线带完整）
    ok2 = len(sel) > 0 and len(sel) % 24 == 0
    print(f"面数是24的倍数: {ok2} ({len(sel)})")

    # 验证：选中面数 = 期望的带数
    # 纬线2到纬线6之间 = 纬线2-3,3-4,4-5,5-6 共4条带 × 每带24面 = 96
    expected = 4 * 24
    ok3 = len(sel) == expected
    print(f"选中{expected}面(4带×24): {ok3} ({len(sel)})")

    print("=" * 40)
    print("算法验证:", "全部通过 ✅" if (ok1 and ok2 and ok3) else "有失败 ❌")


if __name__ == "__main__":
    main()