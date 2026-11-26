"""Genera el tema de iconos "Mochawaita": los iconos a color de Adwaita
(carpetas, tipos de archivo, dispositivos...) y los de las aplicaciones
instaladas (hicolor + pixmaps), tintados con la paleta Catppuccin Mocha.
Lo demas (simbolicos incluidos, que GTK ya pinta con el color del texto) se
hereda de Adwaita.
"""
import colorsys
import os
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from .theme import ACCENTS, HUES, P, rgb

ICON_THEME = "Mochawaita"
ADWAITA = Path("/usr/share/icons/Adwaita")
DIRS = {  # dir -> (contexto, tipo)
    "scalable/places": "Places", "scalable/mimetypes": "MimeTypes",
    "scalable/devices": "Devices", "scalable/status": "Status",
    "16x16/places": "Places", "16x16/mimetypes": "MimeTypes",
    "16x16/devices": "Devices", "16x16/emblems": "Emblems",
}
L_MID = 0.50   # luminosidad de un color "puro" en los iconos originales
HILITE = (244, 246, 253)   # brillos: casi blanco, con el matiz frio de text
NEUTRAL_GAMMA = 1.8
DIM = 0.28         # cuanto se oscurecen los colores hacia mantle (0 = pastel puro)
DIM_NEUTRAL = 0.14 # idem para los grises; los blancos no se oscurecen (ver _neutral)
L_REF = 0.80   # los tonos claros de Adwaita caen sobre el pastel de Mocha


def _hls(c):
    return colorsys.rgb_to_hls(*(x / 255 for x in c))


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _dim(c, amount=None):
    return _lerp(c, rgb("mantle"), DIM if amount is None else amount)


def _neutral(light):
    """Grises: los medios y claros bajan a overlay/surface para hacer de fondo.
    Los blancos de verdad se quedan claros y sin oscurecer, para que los
    detalles blancos (letras, simbolos) destaquen sobre los colores."""
    c = _lerp(rgb("crust"), rgb("text"), light ** NEUTRAL_GAMMA)
    white = max(0.0, min(1.0, (light - 0.82) / 0.18))
    c = _lerp(c, HILITE, 0.35 * white)
    return _dim(c, DIM_NEUTRAL * (1 - white))


def _shade(name, light):
    """Tono Mocha para un color de luminosidad dada, sin recortar el rango:
    un color puro (L~0.5) cae en el pastel tal cual, los mas oscuros se apagan
    hacia mantle y los mas claros suben hacia blanco. Asi se conserva el
    sombreado del icono en vez de aplanarlo."""
    target = rgb(name)
    if light <= L_MID:
        return _dim(_lerp(rgb("mantle"), target, 0.12 + 0.88 * (light / L_MID) ** 0.85))
    return _dim(_lerp(target, HILITE, 0.3 * ((light - L_MID) / (1 - L_MID)) ** 1.5))


@lru_cache(maxsize=None)
def tint(c, folder, accent=None):
    """Color Adwaita -> Mocha conservando el sombreado relativo. Con folder,
    el azul de las carpetas pasa al acento."""
    hue, light, sat = _hls(c)
    neutral = _neutral(light)
    if sat < 0.12:
        out = neutral
    else:
        if folder and accent and 0.5 <= hue <= 0.72:                 # azul carpeta -> acento
            target = accent
        elif sat < 0.5 and 0.04 < hue < 0.13:             # marrones
            target = "flamingo"
        else:
            def dist(n):
                d = abs(_hls(rgb(n))[0] - hue)
                return min(d, 1 - d)
            target = min(HUES, key=dist)
        if folder and target == accent:
            th, tl, ts = _hls(rgb(target))
            nl = max(0.15, min(tl + 0.05, tl + (light - L_REF) * 0.6))
            col = _dim(tuple(x * 255 for x in colorsys.hls_to_rgb(th, nl, ts)))
        else:
            col = _shade(target, light)
        out = _lerp(neutral, col, min(1.0, sat / 0.4))
    return tuple(max(0, min(255, round(x))) for x in out)


HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])")


def tint_svg(src, dst, folder, accent):
    def sub(m):
        h = m.group(1)
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        c = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        return "#%02x%02x%02x" % tint(c, folder, accent)
    dst.write_text(HEX.sub(sub, src.read_text()))


def tint_png(src, dst, folder, accent):
    from PIL import Image
    im = Image.open(src).convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = tint((r, g, b), folder, accent) + (a,)
    im.save(dst)


# ------------------------------------------------- iconos de aplicaciones ---
RASTER = 256                       # lado maximo de los PNG generados
APP_SVG, APP_PNG = "scalable/apps", "256x256/apps"
_ANCHORS = sorted((_hls(rgb(n))[0], n) for n in HUES)

def tint_smooth(c):
    """Como tint(), pero mezclando entre los dos tonos Mocha vecinos para que
    los degradados de los PNG no hagan bandas."""
    hue, light, sat = _hls(c)
    neutral = _neutral(light)
    if sat < 0.02:
        return neutral
    n = len(_ANCHORS)
    for i in range(n):
        (h0, a), (h1, b) = _ANCHORS[i], _ANCHORS[(i + 1) % n]
        span = (h1 - h0) % 1.0
        off = (hue - h0) % 1.0
        if off <= span:
            t = off / span if span else 0.0
            for _ in range(2):                      # pegarse al tono mas cercano
                t = t * t * (3 - 2 * t)
            col = _lerp(_shade(a, light), _shade(b, light), t)
            break
    k = min(1.0, max(0.0, (sat - 0.02) / 0.38))
    return _lerp(neutral, col, k)


_LUT = None


def lut():
    global _LUT
    if _LUT is None:
        from PIL import ImageFilter
        _LUT = ImageFilter.Color3DLUT.generate(
            33, lambda r, g, b: tuple(
                x / 255 for x in tint_smooth((r * 255, g * 255, b * 255))))
    return _LUT


def tint_raster(im, dst):
    from PIL import Image
    im = im.convert("RGBA")
    if max(im.size) > RASTER:
        im.thumbnail((RASTER, RASTER), Image.LANCZOS)
    alpha = im.getchannel("A")
    out = im.convert("RGB").filter(lut())
    out.putalpha(alpha)
    out.save(dst)


RGB_FN = re.compile(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)")
NAMED_SVG = re.compile(r"((?:fill|stroke|stop-color|flood-color|color)\s*[:=]\s*\"?\s*)(white|black)\b")


def tint_app_svg(src, dst):
    """SVG de app: se retinta el texto si es vectorial puro; si lleva imagenes
    incrustadas o CSS raro se rasteriza y se tinta por pixeles."""
    try:
        text = src.read_text()
    except (UnicodeDecodeError, OSError):
        return False
    if "<image" in text or "data:image" in text:
        return False

    def hexsub(m):
        h = m.group(1)
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        return "#%02x%02x%02x" % tint(tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)), False)
    text = HEX.sub(hexsub, text)
    text = RGB_FN.sub(lambda m: "#%02x%02x%02x" % tint(
        tuple(min(255, int(g)) for g in m.groups()), False), text)
    text = NAMED_SVG.sub(lambda m: m.group(1) + "#%02x%02x%02x" % tint(
        (255, 255, 255) if m.group(2) == "white" else (0, 0, 0), False), text)
    dst.write_text(text)
    return True


SYSTEM_DIRS = ["/usr/local/share", "/usr/share", "/var/lib/flatpak/exports/share"]


def data_dirs(system=False):
    """Donde buscar apps. system: solo rutas de sistema (hook de pacman, root)."""
    if system:
        cand = SYSTEM_DIRS
    else:
        home = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
        env = (os.environ.get("XDG_DATA_DIRS") or "").split(":")
        cand = [home, *filter(None, env), home / "flatpak/exports/share", *SYSTEM_DIRS]
    seen, out = set(), []
    for d in map(Path, cand):
        if d not in seen and d.is_dir():
            seen.add(d)
            out.append(d)
    return out


def desktop_icon_names(dirs):
    names = set()
    for d in dirs:
        for f in (d / "applications").rglob("*.desktop") if (d / "applications").is_dir() else ():
            try:
                for ln in f.read_text(errors="replace").splitlines():
                    if ln.startswith("Icon="):
                        names.add(ln[5:].strip())
            except OSError:
                pass
    return names


def find_app_icons(dirs):
    """nombre -> mejor archivo fuente (SVG si hay; si no, el PNG mas grande)."""
    wanted = desktop_icon_names(dirs)
    best = {}        # nombre -> (puntuacion, ruta)

    def offer(name, score, path):
        if name.endswith("-symbolic") or name.endswith("-symbolic-rtl"):
            return
        if name not in best or score > best[name][0]:
            best[name] = (score, path)

    for rank, d in enumerate(dirs):
        prio = -rank * 0.001                      # ante empate gana el primer dir
        hic = d / "icons" / "hicolor"
        if hic.is_dir():
            for sized in hic.iterdir():
                apps = sized / "apps"
                if not apps.is_dir() or sized.name == "symbolic":
                    continue
                m = re.match(r"(\d+)x\d+(@\d+)?$", sized.name)
                for f in apps.iterdir():
                    if not f.is_file():
                        continue
                    if f.suffix == ".svg":
                        offer(f.stem, 1e6 + prio, f)
                    elif f.suffix == ".png" and m:
                        size = int(m.group(1)) * (int(m.group(2)[1:]) if m.group(2) else 1)
                        offer(f.stem, min(size, 512) + prio, f)
        pix = d / "pixmaps"
        if pix.is_dir():
            for f in pix.iterdir():
                if f.is_file() and f.stem in wanted and f.suffix in (".svg", ".png", ".xpm"):
                    offer(f.stem, (5e5 if f.suffix == ".svg" else 1) + prio, f)
    absolute = sorted(n for n in wanted if n.startswith("/"))
    missing = sorted(n for n in wanted if not n.startswith("/") and n not in best
                     and not n.endswith("-symbolic"))
    return {n: p for n, (_, p) in best.items()}, absolute, missing


def build_apps(out, dirs, log):
    from PIL import Image
    icons, absolute, missing = find_app_icons(dirs)
    svg_dir, png_dir = out / APP_SVG, out / APP_PNG
    svg_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    n_svg = n_png = 0
    failed = []
    for name, path in sorted(icons.items()):
        try:
            if path.suffix == ".svg":
                if tint_app_svg(path, svg_dir / f"{name}.svg"):
                    n_svg += 1
                    continue
                with tempfile.TemporaryDirectory() as tmp:
                    png = Path(tmp) / "i.png"
                    subprocess.run(["rsvg-convert", "-w", str(RASTER), "-h", str(RASTER),
                                    "-a", str(path), "-o", str(png)],
                                   check=True, capture_output=True)
                    tint_raster(Image.open(png), png_dir / f"{name}.png")
            else:
                tint_raster(Image.open(path), png_dir / f"{name}.png")
            n_png += 1
        except Exception as e:                    # un icono roto no para el resto
            failed.append(f"{name} ({type(e).__name__})")
    if failed:
        log("  no se pudieron tintar: " + ", ".join(failed))
    if absolute:
        log("  con ruta absoluta en su .desktop (no se pueden sustituir por tema): "
            + ", ".join(absolute))
    if missing:
        log(f"  {len(missing)} apps usan iconos de Adwaita u otros temas (heredados): "
            + ", ".join(missing[:12]) + (" ..." if len(missing) > 12 else ""))
    sections = [
        f"[{APP_SVG}]\nContext=Applications\nSize=128\nMinSize=8\nMaxSize=512\nType=Scalable\n",
        f"[{APP_PNG}]\nContext=Applications\nSize={RASTER}\nMinSize=8\nMaxSize=512\nType=Scalable\n",
    ]
    return sections, n_svg + n_png


def build_icons(accent, dest_root, system=False, log=print):
    """Genera dest_root/Mochawaita y lo sustituye de una vez. Devuelve
    (ruta, n_iconos_adwaita, n_iconos_apps)."""
    if accent not in ACCENTS:
        raise ValueError(f"acento desconocido: {accent}")
    dest_root = Path(dest_root)
    dest_root.mkdir(parents=True, exist_ok=True)
    final, out = dest_root / ICON_THEME, dest_root / f".{ICON_THEME}.tmp"
    if out.exists():
        shutil.rmtree(out)
    sections, count = [], 0
    for d, context in DIRS.items():
        s = ADWAITA / d
        if not s.is_dir():
            continue
        o = out / d
        o.mkdir(parents=True)
        for f in sorted(s.iterdir()):
            # las carpetas normales se piden como mimetypes/inode-directory
            folder = d.endswith("/places") or "directory" in f.name or "folder" in f.name
            if f.is_symlink():
                os.symlink(os.readlink(f), o / f.name)
            elif f.suffix == ".svg":
                tint_svg(f, o / f.name, folder, accent)
                count += 1
            elif f.suffix == ".png":
                tint_png(f, o / f.name, folder, accent)
                count += 1
        if d.startswith("scalable"):
            sections.append(f"[{d}]\nContext={context}\nSize=128\nMinSize=8\nMaxSize=512\nType=Scalable\n")
        else:
            sections.append(f"[{d}]\nContext={context}\nSize=16\nType=Fixed\n")
    app_sections, n_apps = build_apps(out, data_dirs(system), log)
    sections += app_sections
    dirs = ",".join([d for d in DIRS if (out / d).is_dir()] + [APP_SVG, APP_PNG])
    (out / "index.theme").write_text(
        f"[Icon Theme]\nName={ICON_THEME}\n"
        f"Comment=Adwaita y apps tintados con Catppuccin Mocha ({accent})\n"
        f"Example=folder\nInherits=Adwaita,AdwaitaLegacy,hicolor\nDirectories={dirs}\n\n"
        + "\n".join(sections)
    )
    if final.exists():
        shutil.rmtree(final)
    out.rename(final)
    if shutil.which("gtk-update-icon-cache"):
        subprocess.run(["gtk-update-icon-cache", "-q", "-f", str(final)],
                       check=False, capture_output=True)
    return final, count, n_apps
