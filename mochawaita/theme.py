"""Genera los temas GTK Mochawaita-<acento> recoloreando adw-gtk3-dark
(adw-gtk3 v6.5, LGPL-2.1, lassekongo83/adw-gtk3) con la paleta Catppuccin Mocha.
"""
import colorsys
import re
import shutil
from functools import lru_cache
from pathlib import Path

BASE = "adw-gtk3 v6.5"

# --------------------------------------------------------------- paleta ----
P = dict(
    rosewater="#f5e0dc", flamingo="#f2cdcd", pink="#f5c2e7", mauve="#cba6f7",
    red="#f38ba8", maroon="#eba0ac", peach="#fab387", yellow="#f9e2af",
    green="#a6e3a1", teal="#94e2d5", sky="#89dceb", sapphire="#74c7ec",
    blue="#89b4fa", lavender="#b4befe",
    text="#cdd6f4", subtext1="#bac2de", subtext0="#a6adc8",
    overlay2="#9399b2", overlay1="#7f849c", overlay0="#6c7086",
    surface2="#585b70", surface1="#45475a", surface0="#313244",
    base="#1e1e2e", mantle="#181825", crust="#11111b",
)
ACCENTS = ["rosewater", "flamingo", "pink", "mauve", "red", "maroon", "peach",
           "yellow", "green", "teal", "sky", "sapphire", "blue", "lavender"]
NEUTRALS = ["text", "subtext1", "subtext0", "overlay2", "overlay1", "overlay0",
            "surface2", "surface1", "surface0", "base", "mantle", "crust"]

DEFAULT_ACCENT = "mauve"
# acento Mocha -> nombre de acento de GNOME (gsettings accent-color)
GNOME_ACCENT = {
    "rosewater": "pink", "flamingo": "pink", "pink": "pink", "mauve": "purple",
    "red": "red", "maroon": "red", "peach": "orange", "yellow": "yellow",
    "green": "green", "teal": "teal", "sky": "blue", "sapphire": "blue",
    "blue": "blue", "lavender": "purple",
}


def theme_name(accent):
    return f"Mochawaita-{accent}"


def rgb(name):
    h = P[name].lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgba(name, a):
    r, g, b = rgb(name)
    return f"rgba({r}, {g}, {b}, {a})"


def mix(a, b, f=0.5):
    ca, cb = rgb(a), rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * f) for x, y in zip(ca, cb))


def semantic(accent):
    """Colores semanticos de libadwaita -> Mocha."""
    return {
        "accent_bg_color": P[accent], "accent_fg_color": P["crust"], "accent_color": P[accent],
        "destructive_bg_color": P["red"], "destructive_fg_color": P["crust"], "destructive_color": P["red"],
        "success_bg_color": P["green"], "success_fg_color": P["crust"], "success_color": P["green"],
        "warning_bg_color": P["yellow"], "warning_fg_color": P["crust"], "warning_color": P["yellow"],
        "error_bg_color": P["red"], "error_fg_color": P["crust"], "error_color": P["red"],
        "window_bg_color": P["base"], "window_fg_color": P["text"],
        "view_bg_color": P["base"], "view_fg_color": P["text"],
        "headerbar_bg_color": P["mantle"], "headerbar_fg_color": P["text"],
        "headerbar_border_color": P["text"], "headerbar_backdrop_color": P["base"],
        "headerbar_shade_color": rgba("crust", 0.36),
        "headerbar_darker_shade_color": rgba("crust", 0.9),
        "sidebar_bg_color": P["mantle"], "sidebar_fg_color": P["text"],
        "sidebar_backdrop_color": P["mantle"],
        "sidebar_shade_color": rgba("crust", 0.25), "sidebar_border_color": rgba("crust", 0.36),
        "secondary_sidebar_bg_color": mix("base", "mantle"), "secondary_sidebar_fg_color": P["text"],
        "secondary_sidebar_backdrop_color": mix("base", "mantle"),
        "secondary_sidebar_shade_color": rgba("crust", 0.25),
        "secondary_sidebar_border_color": rgba("crust", 0.36),
        "card_bg_color": rgba("text", 0.06), "card_fg_color": P["text"],
        "card_shade_color": rgba("crust", 0.36),
        "dialog_bg_color": P["base"], "dialog_fg_color": P["text"],
        "popover_bg_color": P["surface0"], "popover_fg_color": P["text"],
        "popover_shade_color": rgba("crust", 0.25),
        "thumbnail_bg_color": P["surface0"], "thumbnail_fg_color": P["text"],
        "shade_color": rgba("crust", 0.25),
        "scrollbar_outline_color": rgba("crust", 0.95),
        "panel_bg_color": P["crust"], "panel_fg_color": P["text"],
    }


# Paleta con nombre de GNOME (blue_1 ... dark_5) -> Mocha
RAMPS = {
    "blue": ["sky", "sapphire", "blue", "blue", "blue"],
    "green": ["teal", "green", "green", "green", "green"],
    "yellow": ["yellow"] * 5,
    "orange": ["peach"] * 5,
    "red": ["maroon", "maroon", "red", "red", "red"],
    "purple": ["pink", "mauve", "mauve", "mauve", "mauve"],
    "brown": ["rosewater", "flamingo", "flamingo", "flamingo", "flamingo"],
    "light": ["text", "text", "subtext1", "subtext0", "overlay2"],
    "dark": ["overlay0", "surface2", "surface1", "surface0", "crust"],
}
NAMED = {f"{k}_{i + 1}": P[v] for k, vs in RAMPS.items() for i, v in enumerate(vs)}

# Acentos del sistema (gsettings accent-color) para GTK4
ACCENT_VARS = {
    "blue": "blue", "teal": "teal", "green": "green", "yellow": "yellow",
    "orange": "peach", "red": "red", "pink": "pink", "purple": "mauve", "slate": "overlay2",
}

# ------------------------------------------- colores fijos -> mas cercano ---
HUES = ["red", "peach", "yellow", "green", "teal", "sky", "sapphire", "blue",
        "lavender", "mauve", "pink"]


def _hls(c):
    return colorsys.rgb_to_hls(*(x / 255 for x in c))


def nearest(hexstr):
    h = hexstr.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(ch * 2 for ch in h)
    alpha = h[6:8]
    c = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    hue, light, sat = _hls(c)
    if sat < 0.15 or light < 0.08 or light > 0.97:
        best = min(NEUTRALS, key=lambda n: abs(_hls(rgb(n))[1] - light))
    elif sat < 0.5 and 0.04 < hue < 0.13:        # marrones de Adwaita
        best = "flamingo" if light < 0.6 else "rosewater"
    else:
        def dist(n):
            d = abs(_hls(rgb(n))[0] - hue)
            return min(d, 1 - d)
        best = min(HUES, key=dist)
    return P[best] + alpha


HEX_RE = re.compile(r"(?<=[\s(,:])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![\w-])")
WHITE_RE = re.compile(r"(?<![\w@-])white(?![\w-])")
BLACK_RE = re.compile(r"(?<![\w@-])black(?![\w-])")


def recolor_common(css):
    css = HEX_RE.sub(lambda m: nearest(m.group(0)), css)
    css = WHITE_RE.sub(P["text"], css)
    css = BLACK_RE.sub(P["crust"], css)
    return css


def per_rule(css, fn):
    """Aplica fn(selector, cuerpo) -> cuerpo a cada regla hoja."""
    return re.sub(r"([^{}]+)\{([^{}]*)\}",
                  lambda m: f"{m.group(1)}{{{fn(m.group(1), m.group(2))}}}", css)


# ---------------------------------------------------------------- GTK 3 ----
@lru_cache(maxsize=None)
def _gtk3_parts(css_path):
    """(cabecera de @define-color, cuerpo recoloreado): no dependen del acento."""
    lines = Path(css_path).read_text().splitlines(keepends=True)
    n = 0
    while n < len(lines) and lines[n].startswith("@define-color"):
        n += 1
    header, body = lines[:n], "".join(lines[n:])

    def fix(sel, decls):
        # texto sobre fondos de acento: oscuro, no blanco
        if "suggested-action" in sel:
            decls = re.sub(r"(?<![\w-])color: white", "color: @accent_fg_color", decls)
        if "destructive-action" in sel:
            decls = re.sub(r"(?<![\w-])color: white", "color: @destructive_fg_color", decls)
        if re.search(r"switch:checked\s*>?\s*slider", sel):
            decls = decls.replace("background-color: white", "background-color: @accent_fg_color")
        # avatares: gradiente pastel + iniciales oscuras
        if "linear-gradient(#" in decls:
            decls = re.sub(r"(?<![\w-])color: #[0-9a-fA-F]+", f"color: {P['crust']}", decls)
        return decls

    body = per_rule(body, fix)
    body = recolor_common(body)
    body = re.sub(r"rgba\(255, 255, 255, ([\d.]+)\)", lambda m: rgba("text", m.group(1)), body)
    body = re.sub(r"rgba\(0, 0, 0, ([\d.]+)\)", lambda m: rgba("crust", m.group(1)), body)
    return tuple(header), body


def build_gtk3(src, out, accent):
    header, body = _gtk3_parts(str(src / "gtk-3.0" / "gtk.css"))
    sem = semantic(accent)
    values = {**NAMED, **{k: v for k, v in sem.items() if not k.startswith("secondary_")}}
    defs, seen = [], set()
    for ln in header:
        name, value = re.match(r"@define-color (\S+) (.*);", ln).groups()
        if name in seen:            # upstream redefine *_color @*_color (bucle)
            continue
        seen.add(name)
        value = values.get(name, value)
        value = WHITE_RE.sub(P["text"], BLACK_RE.sub(P["crust"], value))
        defs.append(f"@define-color {name} {value};\n")
    for name, color in P.items():
        defs.append(f"@define-color mocha_{name} {color};\n")

    banner = f"/* {theme_name(accent)} - generado por mochawaita sobre {BASE} */\n"
    d = out / "gtk-3.0"
    d.mkdir(parents=True)
    (d / "gtk.css").write_text(banner + "".join(defs) + body)
    (d / "gtk-dark.css").symlink_to("gtk.css")
    build_assets(src / "gtk-3.0" / "assets", d / "assets", accent)
    thumb = src / "gtk-3.0" / "thumbnail.png"
    if thumb.exists():
        tint_png(thumb, d / "thumbnail.png", accent)


def tint_png(src, dst, accent):
    """Los PNG de adw-gtk3 son grises planos: negro->crust, gris claro->text."""
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    lo, hi = rgb("crust"), rgb("text")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if max(r, g, b) - min(r, g, b) > 24:         # pixel con color: al acento
                t = min(1.0, (0.299 * r + 0.587 * g + 0.114 * b) / 150)
                hi_c = rgb(accent)
            else:
                t = min(1.0, (r + g + b) / 3 / 210)
                hi_c = hi
            px[x, y] = tuple(round(l + (h - l) * t) for l, h in zip(lo, hi_c)) + (a,)
    im.save(dst)


def build_assets(src, dst, accent):
    dst.mkdir(parents=True)
    for f in sorted(src.iterdir()):
        if f.suffix == ".png" and ".symbolic." not in f.name:
            tint_png(f, dst / f.name, accent)
        else:
            shutil.copy2(f, dst / f.name)


# ---------------------------------------------------------------- GTK 4 ----
def override_css(accent):
    """Bloque de colores valido para el tema GTK4 y para apps libadwaita
    (lo que va en ~/.config/gtk-4.0/gtk.css)."""
    sem = {k: v for k, v in semantic(accent).items() if not k.startswith("panel_")}
    defs = "".join(f"@define-color {k} {v};\n" for k, v in {**NAMED, **sem}.items())
    legacy = (
        "@define-color theme_bg_color @window_bg_color;\n"
        "@define-color theme_fg_color @window_fg_color;\n"
        "@define-color theme_base_color @view_bg_color;\n"
        "@define-color theme_text_color @view_fg_color;\n"
        "@define-color theme_selected_bg_color @accent_bg_color;\n"
        "@define-color theme_selected_fg_color @accent_fg_color;\n"
    )
    v = []
    for k, c in NAMED.items():
        v.append(f"  --{k.replace('_', '-')}: {c};")
    for k, c in ACCENT_VARS.items():
        v.append(f"  --accent-{k}: {P[c]};")
    for k, c in sem.items():
        v.append(f"  --{k.replace('_', '-')}: {c};")
    v += [
        f"  --active-toggle-bg-color: {rgba('text', 0.2)};",
        f"  --active-toggle-fg-color: {P['text']};",
        f"  --overview-bg-color: {P['mantle']};",
        f"  --overview-fg-color: {P['text']};",
    ]
    for name, color in P.items():
        v.append(f"  --mocha-{name}: {color};")
    root = ":root {\n" + "\n".join(v) + "\n}\n"
    extra = (
        "\n/* el tirador del switch activo, oscuro sobre el acento pastel */\n"
        "switch > slider, scale > trough > slider { background-color: var(--mocha-text); }\n"
        "switch:checked > slider { background-color: var(--accent-fg-color); }\n"
        "tooltip.background { background-color: " + rgba("crust", 0.95) + "; color: var(--mocha-text); }\n"
    )
    return (
        f"/* {theme_name(accent)} - paleta (generado por mochawaita) */\n"
        + defs + legacy
        + "@media (prefers-color-scheme: dark) {\n" + defs + "}\n"
        + root
        + "@media (prefers-color-scheme: dark) {\n" + root + "}\n"
        + extra
    )


@lru_cache(maxsize=None)
def _gtk4_parts(src_dir):
    """(libadwaita.css, libadwaita-tweaks.css) recoloreados: no dependen del acento."""
    s = Path(src_dir)

    def fix(sel, decls):
        if "linear-gradient(#" in decls:
            decls = re.sub(r"(?<![\w-])color: #[0-9a-fA-F]+", f"color: {P['crust']}", decls)
        return decls

    def recolor(css):
        css = recolor_common(css)
        css = re.sub(r"(?i)rgb\(255 255 255\s*/\s*([\d.]+%)\)",
                     lambda m: "rgb(%d %d %d / %s)" % (*rgb("text"), m.group(1)), css)
        css = re.sub(r"(?i)rgb\(0 0 (?:0|6|12)\s*/\s*([\d.]+%)\)",
                     lambda m: "rgb(%d %d %d / %s)" % (*rgb("crust"), m.group(1)), css)
        return per_rule(css, fix)

    tweaks = (s / "libadwaita-tweaks.css").read_text()
    # fuera las definiciones de acento azul de upstream; las pone override_css()
    tweaks = re.sub(r"@define-color accent_[a-z_]+ [^;]+;\n", "", tweaks)
    tweaks = re.sub(r":root \{.*?\}\n", "", tweaks, count=1, flags=re.S)
    return recolor((s / "libadwaita.css").read_text()), recolor(tweaks)


def build_gtk4(src, out, accent):
    s, d = src / "gtk-4.0", out / "gtk-4.0"
    d.mkdir(parents=True)
    main_css, tweaks = _gtk4_parts(str(s))
    (d / "libadwaita.css").write_text(main_css)
    (d / "libadwaita-tweaks.css").write_text(tweaks)
    (d / "mocha.css").write_text(override_css(accent))
    (d / "gtk.css").write_text(
        f"/* {theme_name(accent)} - generado por mochawaita sobre {BASE} */\n"
        "@import url('libadwaita.css');\n"
        "@import url('libadwaita-tweaks.css');\n"
        "@import url('mocha.css');\n"
    )
    (d / "gtk-dark.css").symlink_to("gtk.css")
    shutil.copytree(s / "assets", d / "assets")


def build_theme(src, dest_root, accent):
    """Genera dest_root/Mochawaita-<acento> a partir de src (adw-gtk3-dark)."""
    if accent not in ACCENTS:
        raise ValueError(f"acento desconocido: {accent}")
    name = theme_name(accent)
    dest_root = Path(dest_root)
    dest_root.mkdir(parents=True, exist_ok=True)
    out, tmp = dest_root / name, dest_root / f".{name}.tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()
    (tmp / "index.theme").write_text(
        "[Desktop Entry]\nType=X-GNOME-Metatheme\n"
        f"Name={name}\nComment=Catppuccin Mocha ({accent}) con forma de Adwaita\nEncoding=UTF-8\n\n"
        f"[X-GNOME-Metatheme]\nGtkTheme={name}\nIconTheme=Mochawaita\n"
    )
    build_gtk3(Path(src), tmp, accent)
    build_gtk4(Path(src), tmp, accent)
    if out.exists():
        shutil.rmtree(out)
    tmp.rename(out)
    return out
