# -*- coding: utf-8 -*-
"""复现：井字网格（3x3 格子平面）上的填充选择行为。"""
import bpy
import bmesh
import importlib.util

_spec = importlib.util.spec_from_file_location("fs_alg", r"C:\Users\hasee\blender-fill-select\fill_select.py")
fs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fs)


def build_grid():
    """3x3 格子平面（井字），坐标 x,y ∈ [-1.5, 1.5]。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=3, y_subdivisions=3, size=3.0)
    obj = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    return obj


def cell_boundary_edges(bm, cx, cy):
    """选中 (cx,cy) 格子（0..2）四周的封闭边。格子中心坐标 cx-1.0, cy-1.0。"""
    x0, x1 = cx - 1.0 - 0.5, cx - 1.0 + 0.5
    y0, y1 = cy - 1.0 - 0.5, cy - 1.0 + 0.5
    out = set()
    for e in bm.edges:
        a, b = e.verts
        ax, ay = a.co.x, a.co.y
        bx, by = b.co.x, b.co.y
        # 边在格子边界上（水平的 y=const 或 竖直的 x=const），且两端都在格子边上
        if (abs(ay - y0) < 1e-4 or abs(ay - y1) < 1e-4) and abs(by - ay) < 1e-4 and y0 - 1e-4 <= ay <= y1 + 1e-4:
            if x0 - 1e-4 <= ax <= x1 + 1e-4 and x0 - 1e-4 <= bx <= x1 + 1e-4:
                out.add(e)
        if (abs(ax - x0) < 1e-4 or abs(ax - x1) < 1e-4) and abs(bx - ax) < 1e-4 and x0 - 1e-4 <= ax <= x1 + 1e-4:
            if y0 - 1e-4 <= ay <= y1 + 1e-4 and y0 - 1e-4 <= by <= y1 + 1e-4:
                out.add(e)
    return out


def select_edges(bm, edges):
    for e in bm.edges:
        e.select = False
    for e in edges:
        e.select = True
    bmesh.update_edit_mesh(bpy.context.active_object.data)


def report(name, bm, expected):
    sel_edges = [e for e in bm.edges if e.select]
    groups = fs.group_edges_into_rings(sel_edges)
    closed = [fs.is_closed_ring(g) for g in groups]
    res = fs.fill_select_from_edges(bm)
    bm2 = bmesh.from_edit_mesh(obj.data)
    sel = [f for f in bm2.faces if f.select]
    cells = []
    for f in sel:
        cx = f.calc_center_median()
        cells.append(f"{cx.x:.0f},{cx.y:.0f}")
    print(f"[check] {name}: 选中边={len(sel_edges)} 分组={[len(g) for g in groups]} 闭合={closed} → 填充面={len(sel)} 格=[{','.join(cells)}] 期望={expected}")


def main():
    global obj
    obj = build_grid()
    bm = bmesh.from_edit_mesh(obj.data)

    # 场景1：正中间格子 (1,1) 的封闭边 → 期望只选中它（1 面）
    bm = bmesh.from_edit_mesh(obj.data)
    b = cell_boundary_edges(bm, 1, 1)
    select_edges(bm, b)
    report("中间格子(1,1)", bm, "中间 1 面")

    # 场景2：角落格子 (0,0) 的封闭边 → 期望只选中它（1 面）
    bm = bmesh.from_edit_mesh(obj.data)
    b = cell_boundary_edges(bm, 0, 0)
    select_edges(bm, b)
    report("角落格子(0,0)", bm, "角落 1 面")

    # 场景3：中间格子 + 多余散边
    bm = bmesh.from_edit_mesh(obj.data)
    b = cell_boundary_edges(bm, 1, 1)
    extra = next(e for e in bm.edges if e not in b)
    select_edges(bm, b | {extra})
    report("中间格子+1散边", bm, "中间 1 面")

    # 场景4：外圈环（最外矩形边界 12 条边）→ 期望 9 面（环围住全部格子）
    bm = bmesh.from_edit_mesh(obj.data)
    b = set()
    for e in bm.edges:
        a, bv = e.verts
        ax, ay = a.co.x, a.co.y
        bx, by = bv.co.x, bv.co.y
        on_outer = (abs(ax) > 1.49 and abs(bx) > 1.49) or (abs(ay) > 1.49 and abs(by) > 1.49)
        if on_outer:
            b.add(e)
    select_edges(bm, b)
    report("外圈环(12边)", bm, "9 面（全部）")

    # 场景5：十字环（5 格子：中心+上下左右）外轮廓 → 期望 5 面（凹多边形）
    cross = {(1,1),(1,2),(1,0),(0,1),(2,1)}
    def cell_of(f):
        c = f.calc_center_median()
        return (int(c.x + 1.5), int(c.y + 1.5))
    bm = bmesh.from_edit_mesh(obj.data)
    b = set()
    for e in bm.edges:
        lf = e.link_faces
        # 外轮廓边：至少一个相邻面在十字内、且存在不在十字内的相邻面（或无相邻面）
        in_cross = [f for f in lf if cell_of(f) in cross]
        out_cross = [f for f in lf if cell_of(f) not in cross]
        if in_cross and (out_cross or len(lf) == 1):
            b.add(e)
    select_edges(bm, b)
    report("十字环(5格)", bm, "5 面")

    # 场景6：外圈大环 + 内部完整横线（y=-0.5）→ 横线拼出小环，但大环是封口 → 填大环内部 9 面
    bm = bmesh.from_edit_mesh(obj.data)
    b = set()
    for e in bm.edges:
        a, bv = e.verts
        ax, ay = a.co.x, a.co.y
        bx, by = bv.co.x, bv.co.y
        on_outer = (abs(ax) > 1.49 and abs(bx) > 1.49) or (abs(ay) > 1.49 and abs(by) > 1.49)
        if on_outer:
            b.add(e)
    hline = set()
    for e in bm.edges:
        a, bv = e.verts
        if abs((a.co.y + bv.co.y) / 2 + 0.5) < 1e-4 and abs(a.co.y - bv.co.y) < 1e-4:
            hline.add(e)
    select_edges(bm, b | hline)
    report("外圈大环+内部横线", bm, "9 面（封口内全部）")


if __name__ == "__main__":
    main()
