# -*- coding: utf-8 -*-
"""验证 fill_select_between 扩展的 i18n：默认英文 + zh_HANS 切中文。5.0.1 无头跑。"""
import bpy
import addon_utils
from bpy.app.translations import pgettext_rpt, pgettext

MOD = "bl_ext.user_default.fill_select_between"
OP = "bl_ext.fill_select_between"
DESC = "Select all faces between two edge loops, or inside a closed loop (C4D-style U+F)."

prefs = bpy.context.preferences.view
prefs.language = "DEFAULT"  # 英文（默认）
bpy.ops.wm.read_factory_settings(use_empty=True)  # 先建场景再 enable（会清注册）
ok = addon_utils.enable(MOD, default_set=True, persistent=True)
print("[check] 扩展启用:", "PASS" if ok else "FAIL")

import importlib
mod = importlib.import_module("bl_ext.user_default.fill_select_between")
cls = mod.MESH_OT_fill_select
print("[check] bl_label 默认英文:", "PASS" if cls.bl_label == "Fill Select Between" else f"FAIL {cls.bl_label!r}")
print("[check] bl_description 默认英文:", "PASS" if cls.bl_description == DESC else f"FAIL {cls.bl_description!r}")

# --- 英文默认下 report 文案是英文 ---
r = pgettext_rpt("Fill: {} faces selected")
print("[check] report 英文默认:", "PASS" if r == "Fill: {} faces selected" else f"FAIL {r}")
r = pgettext_rpt("Please select two edge loops (each a full ring) or one closed loop.")
print("[check] warning 英文默认:", "PASS" if r == "Please select two edge loops (each a full ring) or one closed loop." else f"FAIL {r}")

# --- 切到简体中文 ---
prefs.language = "zh_HANS"
print("[check] locale 已切换:", "PASS" if bpy.app.translations.locale == "zh_HANS" else f"FAIL {bpy.app.translations.locale}")
r = pgettext("Fill Select Between", "Operator")
print("[check] label zh Operator ctx:", "PASS" if r == "填充选择" else f"FAIL {r!r}")
r = pgettext("Fill Select Between")
print("[check] label zh * ctx:", "PASS" if r == "填充选择" else f"FAIL {r!r}")
r = pgettext(DESC, "OperatorTip")
print("[check] desc zh OperatorTip ctx:", "PASS" if r == "选中两条循环边之间的所有面，或单条闭合循环围住的面（模拟 C4D U+F）。" else f"FAIL {r!r}")
r = pgettext_rpt("Fill: {} faces selected")
print("[check] report zh:", "PASS" if r == "填充选择：选中 {} 个面" else f"FAIL {r!r}")
r = pgettext_rpt("Please select two edge loops (each a full ring) or one closed loop.")
print("[check] warning zh:", "PASS" if r == "请先选中两条循环边（各为一个环），或一条闭合循环边。" else f"FAIL {r!r}")
r = pgettext_rpt(" (Shift+Q fills at the mouse position)")
print("[check] hint zh:", "PASS" if r == "（Shift+Q 可按鼠标位置精确填充）" else f"FAIL {r!r}")

# 实际跑一次 operator（英文默认，验证报告不炸 + 算法正常）
prefs.language = "DEFAULT"
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0)
obj = bpy.context.active_object
bpy.ops.object.mode_set(mode="EDIT")
import bmesh
bm = bmesh.from_edit_mesh(obj.data)
# 选两条纬线环（z 近似为 ±0.5 的两环）
ring = {}
for e in bm.edges:
    if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-3:
        ring.setdefault(round((e.verts[0].co.z + e.verts[1].co.z) / 2, 3), []).append(e)
zs = sorted(ring)
for e in bm.edges:
    e.select = False
for e in set(ring[zs[2]]) | set(ring[zs[6]]):
    e.select = True
bmesh.update_edit_mesh(obj.data)
res = getattr(bpy.ops.bl_ext, "fill_select_between")()
bm = bmesh.from_edit_mesh(obj.data)
sel = [f for f in bm.faces if f.select]
print("[check] 双环之间=96:", "PASS" if res == {"FINISHED"} and len(sel) == 96 else f"FAIL {res} {len(sel)}")

print("DONE")
