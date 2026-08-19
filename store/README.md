# Fill Select Between

A C4D-style **U+F** fill selection for Blender:

- **Select two edge loops** → instantly select all faces between them.
- **Select one closed loop** → instantly select all faces it encloses (the region inside the loop).

Works in Blender **4.2+** (verified on 4.2 / 4.5 / 5.0 / 5.1), in **Edit Mode** and **Weight Paint Mode**.

---

## Installation

Install from the Blender Extensions Platform (recommended):
**Edit → Preferences → Add-ons → search "Fill Select Between" → enable it.**

Manual install (zip):
1. **Edit → Preferences → Add-ons → "Install from Disk…"**
2. Pick `fill_select_between.zip`
3. Enable it

> If you previously installed an older local add-on with module name `fill_select`, uninstall it first to avoid duplicate operators.

---

## Usage

**Two loops → faces between them:**
1. Enter **Edit Mode** (Tab) and **select two edge loops** (each a complete ring — e.g. two latitudes; rings may be open or closed).
2. Press **`Shift + Q`**.
3. All faces between the two loops are selected.

**One closed loop → faces inside it:**
1. Select **one complete closed loop** (e.g. a latitude/longitude ring on a sphere).
2. Press **`Shift + Q`**.
3. All faces enclosed by the loop are selected (the **smaller** side counts as inside, e.g. the cap of a sphere).
4. Extra scattered edges/open chains don't matter — as long as one closed loop exists, its inside is filled and the extra edges are ignored.

**Mouse-position fill (C4D-style):**
Selected edges cut the mesh into several enclosed regions (outer cap, between two loops, small inner loops…). When there are multiple closed loops and automatic detection is ambiguous, **hover the mouse over the region you want**, then press `Shift + Q` to fill exactly that region. E.g. with Suzanne's chin where several loops are mixed, hover below the mouth → fill the outermost cap loop.

> **How it works:** mouse fill relies on the face adjacency graph (whether faces share an edge). The mouse position only decides *which* region; the mesh must be **connected** (you can walk from one loop to the other across shared edges). Disconnected meshes can't be filled between two loops.

---

## Shortcuts

- Default: **`Shift + Q`** (Edit Mode, the **only entry point**; the default keymap has no binding, so no conflicts).
- Rebind in **Preferences → Keymap** by searching for `fill_select`.

---

## Notes

- Only works on the currently **visible/selectable connected** mesh.
- Selection is the "narrowest band": if several paths run between the two loops, only the strip between them is selected — it does not spread to the whole mesh.
- Loops don't have to be closed; open chains (e.g. a single edge along the top of a patch) also work as a loop.
- With multiple selected edges: **exactly one closed loop → fill its inside**; two or more closed loops / no closed loop → the two largest groups are used as the two loops, the rest are ignored.
- A single closed loop mixed with scattered edges/open chains still fills correctly (fixed in v1.0.1).
- **Closed loops are recognized even when mixed with opposite/branch edges** (v1.0.3): even if opposite-loop edges attach to the loop (vertex degree becomes 3+), the loop is still recognized and filled — it is no longer split apart.
- **On planar meshes, a big loop nesting small loops fills the big loop's inside** (v1.0.3): e.g. an outer big loop + small loops made by inner cross-edges are treated as a cap — all faces enclosed by the big loop are selected.
- Closed-loop inside detection: **planar meshes** (e.g. tic-tac-toe grid/plane) use the loop's 2D polygon — all faces enclosed by the loop are selected (single cell, outer big loop, concave loops all correct, independent of how many faces are enclosed); **curved meshes** (e.g. sphere) select the smaller side (the cap). v1.0.2 fix: on planar meshes, an outer big loop no longer mis-selects the small center faces.

---

## File Structure

```
store/
├── blender_manifest.toml   # Official extension metadata (id, version, author, license)
├── __init__.py             # Operator + shortcut registration, i18n (EN default / 中文)
├── fill_select.py          # Core algorithms (two-loop BFS, closed-loop inside, mouse fill)
└── LICENSE                 # GPL-3.0-or-later
```

## License

**GNU GPL-3.0-or-later**. See [LICENSE](LICENSE).

(c) 2024-2026 lunna-sku
