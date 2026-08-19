# -*- coding: utf-8 -*-
"""Fill Select — 填充选择核心算法。

模拟 C4D 的 U+F：
- 选中两条循环边 → 选中它们之间的所有面
- 选中一条完整闭合循环边 → 选中它围住的所有面（内部）

双环算法：面的邻接图 + 双源 BFS 距离。
- 每个面到环A的图距离 dA（邻接环A边的面距离=1，逐层递增）
- 每个面到环B的图距离 dB
- 环间最短路长 D = min_f(dA+dB)
- 选中 f 当且仅当 dA[f] + dB[f] == D（连接两环的最窄带）

单环算法：沿环边把面邻接图"切开"成两个连通分量，
选中面数较小的那侧（环围住的内部，如球冠）。
"""
from collections import deque


def face_to_ring_distance(bm, seed_faces):
    """返回 {face: 到环距离}。种子=邻接环边的面(距离1)，沿面邻接 BFS。"""
    dist = {}
    q = deque()
    for f in seed_faces:
        dist[f] = 1
        q.append(f)
    while q:
        f = q.popleft()
        d = dist[f]
        for e in f.edges:
            for af in e.link_faces:
                if af is not f and af not in dist:
                    dist[af] = d + 1
                    q.append(af)
    return dist


def faces_between_rings(bm, ringA, ringB):
    """返回选中面集合（两条环之间的面带）。"""
    seedA = set()
    seedB = set()
    for e in ringA:
        seedA.update(e.link_faces)
    for e in ringB:
        seedB.update(e.link_faces)

    dA = face_to_ring_distance(bm, seedA)
    dB = face_to_ring_distance(bm, seedB)

    common = set(dA) & set(dB)
    if not common:
        return set()

    D = min(dA[f] + dB[f] for f in common)
    return {f for f in common if dA[f] + dB[f] == D}


def group_edges_into_rings(edges):
    """把选中边按连通性聚成环/链。返回列表，每项是一个边集合。
    按"顶点度=2 的闭合回路"优先，开放链兜底。
    """
    if not edges:
        return []

    # 顶点 → 邻接选中边
    adj = {}
    for e in edges:
        adj.setdefault(e.verts[0], []).append(e)
        adj.setdefault(e.verts[1], []).append(e)

    # 标记非流形顶点（度 != 2）作为切点
    visited_v = set()
    groups = []

    def follow(start_v):
        """从一个顶点出发收集连通的边组，遇度!=2的顶点停下。"""
        group = []
        stack = [(start_v, None)]
        seen_e = set()
        while stack:
            v, came = stack.pop()
            for e in adj.get(v, []):
                if e in seen_e:
                    continue
                seen_e.add(e)
                group.append(e)
                nxt = e.other_vert(v)
                if len(adj.get(nxt, [])) != 2:
                    continue  # 端点或分叉处停下
                stack.append((nxt, v))
        return group, seen_e

    all_seen = set()
    for v, elist in adj.items():
        if v in visited_v:
            continue
        # 从当前顶点出发
        group, seen_e = follow(v)
        if group:
            groups.append(group)
            all_seen.update(seen_e)
            for e in group:
                visited_v.add(e.verts[0])
                visited_v.add(e.verts[1])

    # 未覆盖的边（如孤立桥接边）
    leftover = [e for e in edges if e not in all_seen]
    if leftover:
        groups.append(leftover)

    # 按大小降序
    groups.sort(key=len, reverse=True)
    return groups


def extract_two_rings(bm):
    """从当前选中边中提取两条最大环。返回 (ringA_edges, ringB_edges) 或 (None, None)。"""
    sel_edges = [e for e in bm.edges if e.select]
    if len(sel_edges) < 2:
        return None, None

    rings = group_edges_into_rings(sel_edges)
    # 优先闭环（首尾相接）——这里简化：取最大的两个组
    if len(rings) < 2:
        return None, None
    return rings[0], rings[1]


def is_closed_ring(ring_edges):
    """环是否闭合：环内每个顶点的度都为 2（首尾相接成圈）。"""
    vert_deg = {}
    for e in ring_edges:
        vert_deg[e.verts[0]] = vert_deg.get(e.verts[0], 0) + 1
        vert_deg[e.verts[1]] = vert_deg.get(e.verts[1], 0) + 1
    return all(deg == 2 for deg in vert_deg.values())


def _find_closed_loops(sel_edges, max_states=400000):
    """从选中边里找出所有「闭合环」（简单环），即使环上混选了对边/分支边。

    返回闭合环边集列表，按「分支惩罚小 → 环边长」排序；找不到返回 []。

    为什么不能直接用 group_edges_into_rings + is_closed_ring：
    对边/分支边接在环顶点上时，环顶点在选中里的度会变成 3+，
    group_edges_into_rings 会在那里切断环，闭合检测就失效了。

    原理：
    - 有界 DFS 枚举选中边里的简单环（顶点不重复）。
    - 分支惩罚 = 环上每个顶点在「完整选中」里度数超出 2 的部分之和。
      惩罚越小越像一条干净的闭合环（混入的分支边越少）；环越大越优先。
    - 环太多超过上限时，返回已找到的最优环（宁可退化也不卡死）。
    """
    adj = {}
    for e in sel_edges:
        adj.setdefault(e.verts[0], []).append(e)
        adj.setdefault(e.verts[1], []).append(e)

    cycles = []  # (penalty, edges_tuple)
    seen = set()  # frozenset(edges) 去重
    state_count = [0]

    def branch_penalty(cycle_edges):
        deg_in = {}
        for e in cycle_edges:
            deg_in[e.verts[0]] = deg_in.get(e.verts[0], 0) + 1
            deg_in[e.verts[1]] = deg_in.get(e.verts[1], 0) + 1
        return sum(max(0, len(adj.get(v, [])) - 2) for v in deg_in)

    def best_of(cyc):
        """返回所有去重后的闭合环（按惩罚升序、长度降序排序）。

        不能只留最小惩罚的环：混选的附着边会让某些真环顶点度变 3、惩罚增大，
        只留最小惩罚会丢掉它们（如球体 ring2+ring6+1 附着边，ring2 惩罚1、
        ring6 惩罚0，若只留惩罚0 会丢 ring2，两环之间就退化成单环）。
        这里全部保留，由 fill 层用"嵌套/封口优先"再决定用哪个。
        """
        if not cyc:
            return []
        cyc.sort(key=lambda c: (c[0], -len(c[1])))
        out = []
        seen_e = set()
        for pen, edges in cyc:
            key = frozenset(edges)
            if key in seen_e:
                continue
            seen_e.add(key)
            out.append(set(edges))
        return out

    for start_e in sel_edges:
        a, b = start_e.verts
        for start_v in (a, b):
            stack = [(start_e.other_vert(start_v), (start_e,),
                      frozenset((start_e.other_vert(start_v),)))]
            while stack:
                state_count[0] += 1
                if state_count[0] > max_states:
                    return best_of(cycles)  # 环太多 → 退化为已找到的最优环
                v, path, used_v = stack.pop()
                for e in adj.get(v, []):
                    if e in path:
                        continue
                    nxt = e.other_vert(v)
                    if nxt in used_v:
                        continue
                    if nxt == start_v:
                        cycle = path + (e,)
                        key = frozenset(cycle)
                        if key not in seen:
                            seen.add(key)
                            cycles.append((branch_penalty(cycle), cycle))
                    else:
                        stack.append((nxt, path + (e,), used_v | {nxt}))

    return best_of(cycles)


def _order_ring_verts(ring_edges):
    """把闭合环的边整理成有序顶点列表（用于多边形判定）。"""
    adj = {}
    for e in ring_edges:
        a, b = e.verts
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    start = next(iter(adj))
    verts = [start]
    cur, prev = start, None
    for _ in range(len(ring_edges)):
        nxt = None
        for nb in adj[cur]:
            if nb is not prev:
                nxt = nb
                break
        if nxt is None or nxt is start:
            break
        verts.append(nxt)
        prev, cur = cur, nxt
    return verts


def _newell_normal(verts):
    """Newell's method 求多边形法线（对任意/凹多边形稳定）。"""
    import math
    n = [0.0, 0.0, 0.0]
    for i, v in enumerate(verts):
        a = v.co
        b = verts[(i + 1) % len(verts)].co
        n[0] += (a.y - b.y) * (a.z + b.z)
        n[1] += (a.z - b.z) * (a.x + b.x)
        n[2] += (a.x - b.x) * (a.y + b.y)
    ln = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
    if ln < 1e-8:
        return None
    return (n[0] / ln, n[1] / ln, n[2] / ln)


def _ring_2d_frame(rverts, n):
    """把环投影到局部 2D 平面，返回 (ux,uy,uz, vx,vy,vz, poly[(u,v)...])。"""
    import math
    nx, ny, nz = n
    ref = (0.0, 0.0, 1.0) if abs(nz) < 0.9 else (1.0, 0.0, 0.0)
    ux, uy, uz = (ny * ref[2] - nz * ref[1], nz * ref[0] - nx * ref[2], nx * ref[1] - ny * ref[0])
    lu = math.sqrt(ux * ux + uy * uy + uz * uz)
    if lu < 1e-8:
        return None
    ux, uy, uz = ux / lu, uy / lu, uz / lu
    vx, vy, vz = (ny * uz - nz * uy, nz * ux - nx * uz, nx * uy - ny * ux)
    poly = [(v.co.x * ux + v.co.y * uy + v.co.z * uz,
             v.co.x * vx + v.co.y * vy + v.co.z * vz) for v in rverts]
    return ux, uy, uz, vx, vy, vz, poly


def _point_in_poly2d(px, py, poly):
    """射线法判断点是否在 2D 多边形内（支持凹多边形）。"""
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > py) != (yj > py):
            xcross = (xj - xi) * (py - yi) / (yj - yi) + xi
            if px < xcross:
                inside = not inside
        j = i
    return inside


def _mesh_is_flat(faces, threshold_deg=10.0):
    """网格是否近似平面（所有面法线夹角 < 阈值）。决定用 2D 还是分量判定。"""
    import math
    avg = [0.0, 0.0, 0.0]
    for f in faces:
        n = f.normal
        avg[0] += n.x
        avg[1] += n.y
        avg[2] += n.z
    ln = math.sqrt(avg[0] * avg[0] + avg[1] * avg[1] + avg[2] * avg[2])
    if ln < 1e-8:
        return False
    ax, ay, az = avg[0] / ln, avg[1] / ln, avg[2] / ln
    cos_min = math.cos(math.radians(threshold_deg))
    for f in faces:
        d = f.normal.x * ax + f.normal.y * ay + f.normal.z * az
        if d < cos_min:
            return False
    return True


def _point_in_poly_or_on_edge(px, py, poly, eps=1e-4):
    """点在多边形内（含边界）。先检查是否在任一条边上（对共享边的环稳定），
    否则用射线法。"""
    m = len(poly)
    for i in range(m):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % m]
        segx, segy = x2 - x1, y2 - y1
        L2 = segx * segx + segy * segy
        if L2 < 1e-12:
            continue
        t = max(0.0, min(1.0, ((px - x1) * segx + (py - y1) * segy) / L2))
        dx, dy = px - (x1 + t * segx), py - (y1 + t * segy)
        if dx * dx + dy * dy < eps * eps:
            return True
    return _point_in_poly2d(px, py, poly)


def _ring_contains(outer_edges, inner_edges):
    """outer 的 2D 多边形是否包含 inner 的所有顶点（含边界）。

    用于判定"嵌套"：大环（封口轮廓）+ 内部细节环（对边/分支边拼出的环）时，
    应填大环内部而不是"两环之间"。
    """
    rverts = _order_ring_verts(outer_edges)
    if len(rverts) < 3:
        return False
    n = _newell_normal(rverts)
    if n is None:
        return False
    frame = _ring_2d_frame(rverts, n)
    if frame is None:
        return False
    ux, uy, uz, vx, vy, vz, poly = frame
    for e in inner_edges:
        for v in e.verts:
            px = v.co.x * ux + v.co.y * uy + v.co.z * uz
            py = v.co.x * vx + v.co.y * vy + v.co.z * vz
            if not _point_in_poly_or_on_edge(px, py, poly):
                return False
    return True


def _ring_neighbor_flat(bm, ring_edges):
    """环邻接的面是否近似共面（平面网格）——只有平面网格才可信"环包含"判定，
    避免把曲面（如圆柱顶/底同心环）误判为嵌套。"""
    faces = set()
    for e in ring_edges:
        faces.update(e.link_faces)
    return _mesh_is_flat(list(faces))


def faces_inside_closed_ring(bm, ring_edges):
    """单条闭合环：返回环围住的内部面。

    判定"内部"：
    - 平面网格（如井字/平面）：直接对环做 2D 多边形包含判定，
      选"面中心落在环投影多边形内"的所有面。不受环围住面数多少影响
      （单个格子、外圈大环、凹形环都正确）。
    - 曲面网格（如球体）：回退"较小分量"（球冠 vs 球身）。
    """
    ring_set = set(ring_edges)
    seed = set()
    for e in ring_edges:
        seed.update(e.link_faces)

    # 沿非环边做 BFS，收集环两边的连通面（用于曲面回退 & 全网格）
    seen = set()
    components = []
    for s in seed:
        if s in seen:
            continue
        comp = []
        q = deque([s])
        seen.add(s)
        while q:
            f = q.popleft()
            comp.append(f)
            for e in f.edges:
                if e in ring_set:
                    continue  # 不跨越环边
                for af in e.link_faces:
                    if af is not f and af not in seen:
                        seen.add(af)
                        q.append(af)
        components.append(comp)

    if not components:
        return set()

    all_faces = [f for comp in components for f in comp]

    # 平面网格 → 2D 多边形包含判定（不依赖分量数量/大小）
    if _mesh_is_flat(all_faces):
        rverts = _order_ring_verts(ring_edges)
        if len(rverts) >= 3:
            n = _newell_normal(rverts)
            if n is not None:
                frame = _ring_2d_frame(rverts, n)
                if frame is not None:
                    ux, uy, uz, vx, vy, vz, poly = frame
                    inside = []
                    for f in all_faces:
                        c = f.calc_center_median()
                        if _point_in_poly2d(c.x * ux + c.y * uy + c.z * uz,
                                            c.x * vx + c.y * vy + c.z * vz,
                                            poly):
                            inside.append(f)
                    if inside:
                        return set(inside)

    # 曲面网格 / 判定失败 → 环没切开网格则无法确定
    if len(components) < 2:
        return set()
    # 内部 = 面数较少的那个分量（球冠 vs 球身）
    inner = min(components, key=len)
    return set(inner)


def fill_select_from_edges(bm):
    """主入口：基于选中边选面。

    - 选中两条环边 → 两环之间的面带
    - 选中一条闭合环边（即使混有对边循环边/散边/开放链）→ 环围住的内部面
    返回选中面列表；无效选择返回 None。
    """
    sel_edges = [e for e in bm.edges if e.select]
    if len(sel_edges) < 2:
        return None

    def _apply(sel):
        """把 sel 设为唯一选中的面。

        不能调 select_flush_mode()：fill 要的是"精确选中这组面"，
        而 flush 会把选中面的边界边标记选中、再连带选中共享这些边的
        邻接面（如圆柱两环之间 32 侧面会被 flush 成 34，把顶盖/底盖带进来）。
        所以直接清空三层选择后再设面，不做双向 flush。"""
        if not sel:
            return []
        for v in bm.verts:
            v.select = False
        for e in bm.edges:
            e.select = False
        for f in bm.faces:
            f.select = False
        for f in sel:
            f.select = True
        return list(sel)

    # 闭合环优先：即使在环上混选了分支/对边边，也能识别出闭合环（v1.0.3）
    closed = _find_closed_loops(sel_edges)
    if len(closed) == 1:
        return _apply(faces_inside_closed_ring(bm, closed[0]))

    # 两条以上闭合环 → 优先"最大环包含其余环"（嵌套封口）：
    # 平面网格上，若最大环包含所有其他环的顶点（如井字外圈大环 + 内部对边边
    # 拼出的小环），说明大环才是要的封口轮廓 → 填大环内部。
    # 否则（互不包含，如圆柱顶/底环）→ 用最大的两条填"之间"。
    if len(closed) >= 2:
        closed.sort(key=len, reverse=True)
        largest = closed[0]
        others = closed[1:]
        if others and _ring_neighbor_flat(bm, largest) and all(_ring_contains(largest, c) for c in others):
            return _apply(faces_inside_closed_ring(bm, largest))
        ringA, ringB = closed[0], closed[1]
    else:
        # 无闭合环 → 回退到最大的两个组（原两环逻辑）
        rings = group_edges_into_rings(sel_edges)
        if len(rings) < 2:
            return None
        ringA, ringB = rings[0], rings[1]

    return _apply(faces_between_rings(bm, ringA, ringB))


def component_around_face(bm, sel_edges, seed):
    """返回种子面所在的连通分量：沿"非选中边"flood，选中边是墙。

    鼠标填充的核心：把当前选中的边当作分割线，网格被切成若干片
    被围住的区域（外圈、封口内、两环之间……），鼠标命中哪个面，
    就返回那个面所在的那一片。
    """
    sel_set = set(sel_edges)
    comp = set()
    q = deque([seed])
    comp.add(seed)
    while q:
        f = q.popleft()
        for e in f.edges:
            if e in sel_set:
                continue  # 不跨越选中边
            for af in e.link_faces:
                if af is not f and af not in comp:
                    comp.add(af)
                    q.append(af)
    return comp


def fill_at_mouse(bm, obj, region, rv3d, mouse_xy):
    """按鼠标位置填充（C4D 式）：把鼠标 3D 射线打到网格上，
    命中面所在的、被选中边围住的连通区域就是要填的区域。

    返回面集合；鼠标不在 3D 视图 / 射线没打中 / 无选中边时返回 None。
    """
    from mathutils import Vector

    sel_edges = [e for e in bm.edges if e.select]
    if len(sel_edges) < 2:
        return None

    if region is None or rv3d is None:
        return None

    # 鼠标坐标越界（如菜单按钮在 3D 视口外）→ 视为未命中，回退自动填充
    mx, my = mouse_xy
    if not (0 <= mx <= region.width and 0 <= my <= region.height):
        return None

    try:
        from bpy_extras.view3d_utils import (
            region_2d_to_origin_3d,
            region_2d_to_vector_3d,
        )
        origin_w = region_2d_to_origin_3d(region, rv3d, Vector(mouse_xy))
        dir_w = region_2d_to_vector_3d(region, rv3d, Vector(mouse_xy))
    except Exception:
        return None

    mat = obj.matrix_world
    if mat.determinant() == 0.0:
        return None
    imat = mat.inverted()

    try:
        from mathutils.bvhtree import BVHTree
        bvh = BVHTree.FromBMesh(bm)
        origin = imat @ origin_w
        direction = imat.to_3x3() @ dir_w
        loc, normal, idx, dist = bvh.ray_cast(origin, direction)
    except Exception:
        return None
    if idx is None:
        return None

    seed = bm.faces[idx]
    return component_around_face(bm, sel_edges, seed)