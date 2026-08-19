# -*- coding: utf-8 -*-
"""Fill Select — 填充选择 (模拟 C4D U+F)

选中两条循环边 → 一键选中它们之间的所有面。
Blender 5.0+ 可在 Mesh Edit 模式 / 权重绘制模式使用，默认快捷键 Shift+Q（可自定义）。

用户可见文本全部英文（官方扩展审核要求），中文等语言通过 Blender 翻译系统
（bpy.app.translations）按 UI 语言自动切换：默认英文，界面是简体中文时显示中文。

插件元信息兼容 4.x / 5.x（在 5.0.1 验证）。
"""
import bpy
import bmesh

from bpy.app.translations import pgettext_rpt as rpt_

bl_info = {
    "name": "Fill Select (填充选择)",
    "author": "Unity→Blender",
    "version": (1, 1, 1),
    "blender": (4, 0, 0),
    "location": "Mesh Edit / 权重绘制 > 快捷键 Shift+Q",
    "description": "选中两条循环边后，一键选中它们之间的所有面（模拟 C4D 的 U+F），编辑模式和权重绘制模式都能用",
    "category": "Mesh",
}

from . import fill_select  # noqa: E402

_EDITABLE_MODES = ("EDIT_MESH", "PAINT_WEIGHT")

# ---------------------------------------------------------------------------
# 用户可见文本（默认英文）。简体中文按 Blender UI 语言切换，规则同 store 版。
# ---------------------------------------------------------------------------
_TRANSLATIONS = {
    ("Operator", "Fill Select"): "填充选择",
    ("operator_default", "Fill Select"): "填充选择",
    ("*", "Fill Select"): "填充选择",
    ("OperatorTip", "Select all faces between two edge loops, or inside a closed loop (C4D-style U+F)."): "选中两条循环边之间的所有面，或单条闭合循环围住的面（模拟 C4D U+F）。",
    ("Tip", "Select all faces between two edge loops, or inside a closed loop (C4D-style U+F)."): "选中两条循环边之间的所有面，或单条闭合循环围住的面（模拟 C4D U+F）。",
    ("*", "Select all faces between two edge loops, or inside a closed loop (C4D-style U+F)."): "选中两条循环边之间的所有面，或单条闭合循环围住的面（模拟 C4D U+F）。",
    ("*", "Please select two edge loops (each a full ring) or one closed loop."): "请先选中两条循环边（各为一个环），或一条闭合循环边。",
    ("Report", "Please select two edge loops (each a full ring) or one closed loop."): "请先选中两条循环边（各为一个环），或一条闭合循环边。",
    ("*", "The mouse did not hit any mesh in the 3D viewport; fell back to auto-fill from the selected edges."): "鼠标未命中 3D 视图中的网格，已改用选边自动填充。",
    ("Report", "The mouse did not hit any mesh in the 3D viewport; fell back to auto-fill from the selected edges."): "鼠标未命中 3D 视图中的网格，已改用选边自动填充。",
    ("*", "No connected faces found between the loops or inside the loop."): "未在环之间/环内部找到相连的面。",
    ("Report", "No connected faces found between the loops or inside the loop."): "未在环之间/环内部找到相连的面。",
    ("*", "Fill: {} faces selected"): "填充选择：选中 {} 个面",
    ("Report", "Fill: {} faces selected"): "填充选择：选中 {} 个面",
    ("*", "Mouse fill: {} faces selected"): "鼠标填充：选中 {} 个面",
    ("Report", "Mouse fill: {} faces selected"): "鼠标填充：选中 {} 个面",
    ("*", " (Shift+Q fills at the mouse position)"): "（Shift+Q 可按鼠标位置精确填充）",
    ("Report", " (Shift+Q fills at the mouse position)"): "（Shift+Q 可按鼠标位置精确填充）",
}

_translations_dict = {
    "zh_HANS": dict(_TRANSLATIONS),
    "zh_CN": dict(_TRANSLATIONS),
}


class MESH_OT_fill_select(bpy.types.Operator):
    """Fill Select: select faces between two edge loops, or inside a closed loop."""
    bl_idname = "mesh.fill_select"
    bl_label = "Fill Select"
    bl_description = "Select all faces between two edge loops, or inside a closed loop (C4D-style U+F)."
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return (
            context.scene is not None
            and context.active_object is not None
            and context.active_object.type == "MESH"
            and context.mode in _EDITABLE_MODES
        )

    def invoke(self, context, event):
        # C4D 式：鼠标位置决定填哪片被选中边围住的区域。
        # 快捷键（Shift+Q）触发时 context 就是 3D 视口，region/rv3d 直接可用，
        # event.mouse_region_x/y 是鼠标在视口内的坐标（悬停处），最准。
        self._mouse = (event.mouse_region_x, event.mouse_region_y)
        self._region = context.region
        self._rv3d = context.region_data
        return self.execute(context)

    def execute(self, context):
        obj = context.active_object
        is_edit = context.mode == "EDIT_MESH"
        if is_edit:
            bm = bmesh.from_edit_mesh(obj.data)
        else:
            # 权重绘制等非编辑模式：mesh 上的选择状态（点/边/面 select 标记）
            # 和编辑模式共用同一份数据，直接从 mesh 读一份 bmesh 副本操作，
            # 完事再整体写回（同 weight_tools.py 的写回方式），不强制切编辑模式。
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            # bmesh.from_mesh 不会读回非编辑网格的选择位（默认全选），
            # 必须手动按 mesh.edges[i].select 同步边选择——否则权重模式
            # 下看不到别的插件（如 Weight Manager 边环选择）写入的选中环。
            sel_edges = {i for i, e in enumerate(obj.data.edges) if e.select}
            for e in bm.edges:
                e.select = e.index in sel_edges
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()

        sel = None
        via_mouse = False
        had_mouse = getattr(self, "_mouse", None) is not None
        if had_mouse:
            sel = fill_select.fill_at_mouse(bm, obj, self._region, self._rv3d, self._mouse)
            via_mouse = sel is not None
        if sel is None:
            sel = fill_select.fill_select_from_edges(bm)
        if sel is None:
            if not is_edit:
                bm.free()
            self.report({"WARNING"}, rpt_("Please select two edge loops (each a full ring) or one closed loop."))
            return {"CANCELLED"}
        if not sel:
            if not is_edit:
                bm.free()
            if had_mouse and not via_mouse:
                self.report(
                    {"WARNING"},
                    rpt_("The mouse did not hit any mesh in the 3D viewport; fell back to auto-fill from the selected edges."),
                )
            else:
                self.report({"WARNING"}, rpt_("No connected faces found between the loops or inside the loop."))
            return {"CANCELLED"}

        # 精确选中 sel，不调 select_flush_mode()（会把选中面的边界边连带选上）
        for v in bm.verts:
            v.select = False
        for e in bm.edges:
            e.select = False
        for f in bm.faces:
            f.select = False
        for f in sel:
            f.select = True

        if is_edit:
            bmesh.update_edit_mesh(obj.data)
        else:
            bm.to_mesh(obj.data)
            bm.free()
            obj.data.update()
            area = context.area
            if area:
                area.tag_redraw()
        if via_mouse:
            msg = rpt_("Mouse fill: {} faces selected").format(len(sel))
        else:
            msg = rpt_("Fill: {} faces selected").format(len(sel))
        if not had_mouse:
            msg += rpt_(" (Shift+Q fills at the mouse position)")
        self.report({"INFO"}, msg)
        return {"FINISHED"}


addon_keymaps = []


def register():
    bpy.app.translations.register(__name__, _translations_dict)
    bpy.utils.register_class(MESH_OT_fill_select)

    # 快捷键：Shift+Q（默认 keymap 中无绑定，不冲突）
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    if kc:
        km = kc.keymaps.new(name="Mesh", space_type="EMPTY")
        kmi = km.keymap_items.new(MESH_OT_fill_select.bl_idname, "Q", "PRESS", shift=True)
        addon_keymaps.append((km, kmi))


def unregister():
    for km, kmi in addon_keymaps:
        km.keymap_items.remove(kmi)
    addon_keymaps.clear()

    bpy.utils.unregister_class(MESH_OT_fill_select)
    bpy.app.translations.unregister(__name__)


if __name__ == "__main__":
    register()
    print("[FillSelect] 插件已注册。选中两条循环边后按 Shift+Q。")
