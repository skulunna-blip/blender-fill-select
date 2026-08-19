# -*- coding: utf-8 -*-
"""验证：闭合环 + 对边循环边 混选时，封口优先（用户反馈，v1.0.3）。

圆柱：16 段、3 层环（顶 z=1 / 中 z=0 / 底 z=-1），顶盖是 1 个 n-gon。
- 只有闭合环 → 填环内（顶盖 1 面）
- 闭合环 + 竖向对边 → 仍填闭合环内（对边边不能拆散封口）
- 两条闭合环 + 竖向对边 → 填两环之间的侧面（32 面）
"""
import bpy
import bmesh
import importlib.util

_spec = importlib.util.spec_from_file_location("fs_alg", r"C:\Users\hasee\blender-fill-select\fill_select.py")
fs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fs)

FAILED = []


def build_cylinder():
    """圆柱：16 段、3 层环（顶 z=1 / 中 z=0 / 底 z=-1）。

    primitive_cylinder_add 只有 2 层顶点环（顶/底），在此之上对 16 条竖向边
    各加 1 个中段，得到中腰环。最终：48 verts / 50 faces（32 侧面 + 顶盖 + 底盖）。
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1.0, depth=2.0)
    obj = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(obj.data)
    vertical = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.5]
    bmesh.ops.subdivide_edges(bm, edges=vertical, cuts=1)
    bmesh.update_edit_mesh(obj.data)
    return obj


def ring_by_z(bm, z):
    """z=±1 顶/底，z=0 中腰。返回该 z 上的纬线环（闭合）。"""
    out = set()
    for e in bm.edges:
        a, b = e.verts
        if abs((a.co.z + b.co.z) / 2 - z) < 1e-3 and abs(a.co.z - b.co.z) < 1e-3:
            out.add(e)
    return out


def vertical_edge(bm, lat_index):
    """找一条竖向边（两端 z 不同）。"""
    seen = []
    for e in bm.edges:
        if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.5:
            seen.append(e)
    return seen[lat_index]


def select_edges(bm, edges):
    for e in bm.edges:
        e.select = False
    for e in edges:
        e.select = True
    bmesh.update_edit_mesh(bpy.context.active_object.data)


def check(name, bm, expect_count, note=""):
    """运行算法并断言选中面数。对齐 operator 行为：fill 后提交 update_edit_mesh 再读。"""
    res = fs.fill_select_from_edges(bm)
    bmesh.update_edit_mesh(bpy.context.active_object.data)  # 模拟 operator 提交
    bm2 = bmesh.from_edit_mesh(bpy.context.active_object.data)
    sel = [f for f in bm2.faces if f.select]
    n = len(sel)
    zs = sorted({round(f.calc_center_median().z, 1) for f in sel})
    ok = (n == expect_count)
    if not ok:
        FAILED.append(name)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: 面={n} (期望 {expect_count}) z分布={zs} {note}")


def main():
    global obj
    obj = build_cylinder()
    bm = bmesh.from_edit_mesh(obj.data)

    # 场景1：只有顶部闭合环 → 填顶盖(1 面)
    bm = bmesh.from_edit_mesh(obj.data)
    top = ring_by_z(bm, 1.0)
    select_edges(bm, top)
    check("仅顶环", bm, 1, "闭合环 → 内部(顶盖 n-gon)")

    # 场景2：顶环 + 1条竖向对边 → 仍填顶环内部
    bm = bmesh.from_edit_mesh(obj.data)
    top = ring_by_z(bm, 1.0)
    v1 = {vertical_edge(bm, 0)}
    select_edges(bm, top | v1)
    check("顶环+1竖向边", bm, 1, "封口优先，忽略散边")

    # 场景3：顶环 + 2条竖向对边 → 仍填顶环内部（v1.0.3 修复点）
    bm = bmesh.from_edit_mesh(obj.data)
    top = ring_by_z(bm, 1.0)
    v1 = {vertical_edge(bm, 0)}
    v2 = {vertical_edge(bm, 4)}
    select_edges(bm, top | v1 | v2)
    check("顶环+2竖向边", bm, 1, "封口优先，对边不拆环")

    # 场景4：顶环 + 底环 + 2竖向边 → 两闭合环之间 = 全部侧面 32 面
    bm = bmesh.from_edit_mesh(obj.data)
    top = ring_by_z(bm, 1.0)
    bot = ring_by_z(bm, -1.0)
    v1 = {vertical_edge(bm, 0)}
    v2 = {vertical_edge(bm, 4)}
    select_edges(bm, top | bot | v1 | v2)
    check("顶环+底环+2竖向边", bm, 32, "两条闭合环 → 之间(侧面)")

    # 回归：顶环 + 底环（无对边）→ 两环之间 32 面
    bm = bmesh.from_edit_mesh(obj.data)
    top = ring_by_z(bm, 1.0)
    bot = ring_by_z(bm, -1.0)
    select_edges(bm, top | bot)
    check("顶环+底环", bm, 32, "纯两环 → 之间(侧面)")

    # 回归：只有两条竖向对边（无闭合环）→ 开放链，走两环逻辑
    bm = bmesh.from_edit_mesh(obj.data)
    v1 = {vertical_edge(bm, 0)}
    v2 = {vertical_edge(bm, 4)}
    select_edges(bm, v1 | v2)
    res = fs.fill_select_from_edges(bm)
    bm2 = bmesh.from_edit_mesh(bpy.context.active_object.data)
    sel = [f for f in bm2.faces if f.select]
    zs = sorted({round(f.calc_center_median().z, 1) for f in sel})
    print(f"[info] 仅2竖向边(无环): 面={len(sel)} z分布={zs}（开放链兜底，不报错即可）")

    print()
    if FAILED:
        print(f"结果: {len(FAILED)} 个 FAIL -> {FAILED}")
        raise SystemExit(1)
    print("结果: 全部 PASS")


if __name__ == "__main__":
    main()
