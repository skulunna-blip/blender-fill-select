# Fill Select Between

A C4D-style **U+F** fill selection add-on for Blender.

- **Select two edge loops** → instantly select all faces between them.
- **Select one closed loop** → instantly select all faces it encloses.
- C4D-style **mouse-position fill**: hover the region you want, press `Shift+Q`.

Works in Blender **4.2+** (verified on 4.2 / 4.5 / 5.0 / 5.1), in **Edit Mode** and **Weight Paint Mode**.

> User-facing text is English by default; Simplified Chinese is provided through Blender's translation system — switch Blender's language to see it.

## Repository layout

```
├── store/                  # Official extension package (upload this to the platform)
│   ├── blender_manifest.toml   # Extension metadata (id, version, license, support)
│   ├── __init__.py             # Operator + shortcut registration, i18n
│   ├── fill_select.py          # Core algorithms
│   └── README.md / LICENSE
├── __init__.py             # Legacy add-on version (module name `fill_select`)
├── fill_select.py          # Core algorithms (legacy)
├── test/                   # Headless verification scripts
└── LICENSE                 # GPL-3.0-or-later
```

## Install / report issues

- **Install:** from the Blender Extensions Platform, or download the release zip and use *Edit → Preferences → Add-ons → "Install from Disk…"*.
- **Report issues:** use the [Issues](https://github.com/skulunna-blip/blender-fill-select/issues) page.

See [store/README.md](store/README.md) for full usage, shortcuts and behavior notes.

## License

**GNU GPL-3.0-or-later**. See [LICENSE](LICENSE).

(c) 2024-2026 lunna-sku
