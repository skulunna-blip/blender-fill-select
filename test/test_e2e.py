# -*- coding: utf-8 -*-
"""端到端测试：真实启用插件，在 UV 球上选中两环，执行 fill_select operator。"""
import bpy


def build_sphere():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0)
    obj = bpy.context.active_object
    bpy.ops.object.mode_set(mode="EDIT")
    return obj


def select_two_latitude_rings(obj, lat1, lat2):
    """选中两条纬线环边（连带正确设置顶点选择，避免退出编辑模式时
    selection flush 把误留选中的顶点重新"冲刷"回其它边上）。"""
    import bmesh
    bm = bmesh.from_edit_mesh(obj.data)
    ring_edges_by_z = {}
    for e in bm.edges:
        if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-3:
            ring_edges_by_z.setdefault(round((e.verts[0].co.z + e.verts[1].co.z) / 2, 3), []).append(e)
    zs = sorted(ring_edges_by_z)
    target = set(ring_edges_by_z[zs[lat1]] + ring_edges_by_z[zs[lat2]])
    for v in bm.verts:
        v.select = False
    for e in bm.edges:
        e.select = False
    for f in bm.faces:
        f.select = False
    for e in target:
        e.select = True
        e.verts[0].select = True
        e.verts[1].select = True
    bmesh.update_edit_mesh(obj.data)
    return bm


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
    # 1. 先建球（read_factory_settings 会清空 addon 注册，必须先建）
    obj = build_sphere()

    # 2. 启用插件
    mod = _load_addon()
    print("[check] addon 启用:", "PASS" if hasattr(bpy.ops.mesh, "fill_select") else "FAIL")
    assert hasattr(bpy.ops.mesh, "fill_select"), "operator 未注册"

    # 3. 选中两环
    select_two_latitude_rings(obj, 2, 6)

    # 3. 执行 operator
    res = bpy.ops.mesh.fill_select()
    print("[check] operator 执行:", "PASS" if res == {"FINISHED"} else str(res))

    # 4. 验证选中面
    import bmesh
    bm = bmesh.from_edit_mesh(obj.data)
    sel_faces = [f for f in bm.faces if f.select]
    print(f"[check] 选中面数=96:", "PASS" if len(sel_faces) == 96 else f"FAIL {len(sel_faces)}")

    # 5. 验证快捷键注册（Shift+Q）
    kc = bpy.context.window_manager.keyconfigs.addon
    found = any(
        kmi.idname == "mesh.fill_select" and kmi.type == "Q" and kmi.shift
        for km in kc.keymaps if km.name == "Mesh"
        for kmi in km.keymap_items
    )
    print("[check] 快捷键 Shift+Q 注册:", "PASS" if found else "FAIL")

    # 6. 验证完整 re-register/unregister 循环不抛错（插件重装可靠性）
    found_menu = _register_cycle_ok(mod)
    print("[check] register/unregister 循环正常:", "PASS" if found_menu else "FAIL")

    # 7. 权重绘制模式下也能直接用（不用先切回编辑模式）：
    #    先在编辑模式重新选中两环（re-register 卸载过一次插件，重新选一遍保险），
    #    切到 WEIGHT_PAINT，开面遮罩，直接调 operator，不切回编辑模式。
    bpy.ops.object.mode_set(mode="EDIT")
    select_two_latitude_rings(obj, 2, 6)
    obj.data.use_paint_mask = True
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    res = bpy.ops.mesh.fill_select()
    print("[check] 权重绘制模式下 operator 执行:", "PASS" if res == {"FINISHED"} else str(res))
    sel_faces_wp = [i for i, p in enumerate(obj.data.polygons) if p.select]
    print(f"[check] 权重绘制模式选中面数=96:",
          "PASS" if len(sel_faces_wp) == 96 else f"FAIL {len(sel_faces_wp)}")
    bpy.ops.object.mode_set(mode="EDIT")

    # 8. 注销
    mod.unregister()
    print("端到端测试完成")


def _register_cycle_ok(mod):
    """卸载并重装插件，完整 register/unregister 循环不抛异常。"""
    mod.unregister()
    mod.register()
    return hasattr(bpy.ops.mesh, "fill_select")


if __name__ == "__main__":
    main()