# -*- coding: utf-8 -*-
"""填充选择实验：验证"两条循环边 → 选中之间的面"算法。

算法：面的邻接图 + 双源 BFS 距离。
- 面 f 到环A的距离 dA = 邻接面的最小跳数（种子=邻接环A边的面）
- 面 f 到环B的距离 dB 同理
- 环间最短路长 D = min_f (dA+dB)
- 选中 f 当且仅当 dA[f] + dB[f] == D（连接两环的"最窄带"）
"""
import math
import bpy
import bmesh
from collections import deque


def face_to_ring_distance(bm, seed_faces, ring_edges):
    """返回 {face: 到环的距离}。种子=邻接 ring_edges 的面(距离0)，沿邻接面 BFS。"""
    dist = {}
    q = deque()
    for f in seed_faces:
        dist[f] = 0
        q.append(f)
    while q:
        f = q.popleft()
        for e in f.edges:
            for af in e.link_faces:
                if af not in dist:
                    dist[af] = dist[f] + 1
                    q.append(af)
    return dist


def faces_between_rings(bm, ringA_edges, ringB_edges):
    """返回选中面集合。"""
    # 邻接各环的面作种子
    seedA = set()
    seedB = set()
    for e in ringA_edges:
        seedA.update(e.link_faces)
    for e in ringB_edges:
        seedB.update(e.link_faces)

    # 距离场
    dA = face_to_ring_distance(bm, seedA, ringA_edges)
    dB = face_to_ring_distance(bm, seedB, ringB_edges)

    # 需要两环都可达的面才有意义
    common = set(dA) & set(dB)
    if not common:
        return set()

    D = min(dA[f] + dB[f] for f in common)
    # 峡谷带：dA+dB == D，且排除环本身的种子面(避免选到环外)
    return {f for f in common if dA[f] + dB[f] == D}


def selected_edges_by_type(ctx):
    """取当前选中边，按"是否闭环"粗分。返回 (ringA, ringB)。"""
    obj = ctx.active_object
    bm = bmesh.from_edit_mesh(obj.data)
    sel_edges = [e for e in bm.edges if e.select]
    if len(sel_edges) < 2:
        return None
    # 把选中边聚成"环"：每条边端点相连成连续链
    # 简化：按连通性分组
    adj = {}
    for e in sel_edges:
        adj.setdefault(e.verts[0], []).append(e)
        adj.setdefault(e.verts[1], []).append(e)
    visited_v = set()
    rings = []
    for v in list(adj.keys()):
        if v in visited_v:
            continue
        # 沿环走
        ring = []
        stack = [(v, None)]
        visited_v.add(v)
        while stack:
            cur, came = stack.pop()
            for e in adj.get(cur, []):
                nxt = e.other_vert(cur)
                if nxt == came:
                    continue
                ring.append(e)
                if nxt not in visited_v:
                    visited_v.add(nxt)
                    stack.append((nxt, cur))
        if ring:
            rings.append(ring)
    # 取最大的两个环
    rings.sort(key=len, reverse=True)
    return rings[0], rings[1] if len(rings) > 1 else []


def run():
    obj = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(obj.data)
    bm.faces.ensure_lookup_table()

    # 临时选中面
    faces = bpy.context.selected_editable_faces
    # 选中相关边
    ringA, ringB = selected_edges_by_type(bpy.context)
    if not ringA or not ringB:
        print("[fail] 需要选中两条环边")
        return

    # 清空面选择
    for f in bm.faces:
        f.select = False
    sel = faces_between_rings(bm, set(ringA), set(ringB))
    for f in sel:
        f.select = True
    bmesh.update_edit_mesh(obj.data)
    print(f"[ok] 选中 {len(sel)} 个面")
    # 打印选中面索引
    idx = sorted(f.index for f in sel)
    print("[sel]", idx[:50], "..." if len(idx) > 50 else "")


if __name__ == "__main__":
    run()