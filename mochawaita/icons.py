"""Generate the "Mochawaita" icon theme: the full-color Adwaita icons (folders,
file types, devices...) and the icons of installed applications (hicolor +
pixmaps), tinted with the Catppuccin Mocha palette. Everything else (including
symbolic icons, which GTK already paints in the text color) is inherited from
Adwaita.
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
DIRS = {  # dir -> icon context
    "scalable/places": "Places", "scalable/mimetypes": "MimeTypes",
    "scalable/devices": "Devices", "scalable/status": "Status",
    "16x16/places": "Places", "16x16/mimetypes": "MimeTypes",
    "16x16/devices": "Devices", "16x16/emblems": "Emblems",
}
L_MID = 0.50   # lightness of a "pure" color in the original icons
HILITE = (244, 246, 253)   # highlights: near white, with the cool tint of text
NEUTRAL_GAMMA = 1.8
DIM = 0.28         # how much colors are darkened toward mantle (0 = pure pastel)
DIM_NEUTRAL = 0.14 # same for greys; whites are not darkened (see _neutral)
L_REF = 0.80   # Adwaita's light shades land on the Mocha pastel


def _hls(c):
    return colorsys.rgb_to_hls(*(x / 255 for x in c))


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _dim(c, amount=None):
    return _lerp(c, rgb("mantle"), DIM if amount is None else amount)


def _neutral(light):
    """Greys: mid and light ones drop to overlay/surface so they act as a
    backdrop. True whites stay light and undimmed, so white details (letters,
    symbols) stand out against the colors."""
    c = _lerp(rgb("crust"), rgb("text"), light ** NEUTRAL_GAMMA)
    white = max(0.0, min(1.0, (light - 0.82) / 0.18))
    c = _lerp(c, HILITE, 0.35 * white)
    return _dim(c, DIM_NEUTRAL * (1 - white))


def _shade(name, light):
    """Mocha shade for a color of the given lightness, without clipping the
    range: a pure color (L~0.5) lands on the pastel as is, darker ones fade
    toward mantle and lighter ones rise toward white. This keeps the icon's
    shading instead of flattening it."""
    target = rgb(name)
    if light <= L_MID:
        return _dim(_lerp(rgb("mantle"), target, 0.12 + 0.88 * (light / L_MID) ** 0.85))
    return _dim(_lerp(target, HILITE, 0.3 * ((light - L_MID) / (1 - L_MID)) ** 1.5))


@lru_cache(maxsize=None)
def tint(c, folder, accent=None):
    """Adwaita color -> Mocha, keeping the relative shading. With folder, the
    folder blue becomes the accent."""
    hue, light, sat = _hls(c)
    neutral = _neutral(light)
    if sat < 0.12:
        out = neutral
    else:
        if folder and accent and 0.5 <= hue <= 0.72:                 # folder blue -> accent
            target = accent
        elif sat < 0.5 and 0.04 < hue < 0.13:             # browns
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


# ------------------------------------------------------ application icons ---
RASTER = 256                       # largest side of the generated PNGs
APP_SVG, APP_PNG = "scalable/apps", "256x256/apps"
_ANCHORS = sorted((_hls(rgb(n))[0], n) for n in HUES)

def tint_smooth(c):
    """Like tint(), but blending between the two neighbouring Mocha hues so
    gradients in PNGs do not band."""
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
            for _ in range(2):                      # stick to the nearest hue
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
    """App SVG: recolor the source if it is pure vector; if it embeds images it
    is rasterized and tinted per pixel instead (returns False)."""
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
    """Where to look for apps. system: system paths only (pacman hook, root)."""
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
    """name -> best source file (SVG if any; otherwise the largest PNG)."""
    wanted = desktop_icon_names(dirs)
    best = {}        # name -> (score, path)

    def offer(name, score, path):
        if name.endswith("-symbolic") or name.endswith("-symbolic-rtl"):
            return
        if name not in best or score > best[name][0]:
            best[name] = (score, path)

    for rank, d in enumerate(dirs):
        prio = -rank * 0.001                      # on a tie the first dir wins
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
        except Exception as e:                    # one broken icon must not stop the rest
            failed.append(f"{name} ({type(e).__name__})")
    if failed:
        log("  could not be tinted: " + ", ".join(failed))
    if absolute:
        log("  absolute icon path in their .desktop (a theme cannot override them): "
            + ", ".join(absolute))
    if missing:
        log(f"  {len(missing)} apps use icons from Adwaita or other themes (inherited): "
            + ", ".join(missing[:12]) + (" ..." if len(missing) > 12 else ""))
    sections = [
        f"[{APP_SVG}]\nContext=Applications\nSize=128\nMinSize=8\nMaxSize=512\nType=Scalable\n",
        f"[{APP_PNG}]\nContext=Applications\nSize={RASTER}\nMinSize=8\nMaxSize=512\nType=Scalable\n",
    ]
    return sections, n_svg + n_png


def is_folder(d, name):
    """Icons that take the accent. Plain folders are requested as
    mimetypes/inode-directory."""
    return d.endswith("/places") or "directory" in name or "folder" in name


def folders_theme(accent):
    return f"{ICON_THEME}-{accent}"


def build_folders(accent, dest_root):
    """Generate dest_root/Mochawaita-<accent>: only the icons that take the
    accent (the folders), everything else inherited from Mochawaita. It lets
    a user have folders of another color than the system-wide ones. Returns
    (path, n_icons)."""
    if accent not in ACCENTS:
        raise ValueError(f"unknown accent: {accent}")
    dest_root = Path(dest_root)
    dest_root.mkdir(parents=True, exist_ok=True)
    name = folders_theme(accent)
    final, out = dest_root / name, dest_root / f".{name}.tmp"
    if out.exists():
        shutil.rmtree(out)
    sections, count = [], 0
    for d, context in DIRS.items():
        s = ADWAITA / d
        files = sorted(f for f in s.iterdir() if is_folder(d, f.name)) if s.is_dir() else []
        if not files:
            continue
        o = out / d
        o.mkdir(parents=True)
        for f in files:
            if f.is_symlink():
                os.symlink(os.readlink(f), o / f.name)
            elif f.suffix == ".svg":
                tint_svg(f, o / f.name, True, accent)
                count += 1
            elif f.suffix == ".png":
                tint_png(f, o / f.name, True, accent)
                count += 1
        if d.startswith("scalable"):
            sections.append(f"[{d}]\nContext={context}\nSize=128\nMinSize=8\nMaxSize=512\nType=Scalable\n")
        else:
            sections.append(f"[{d}]\nContext={context}\nSize=16\nType=Fixed\n")
    dirs = ",".join(d for d in DIRS if (out / d).is_dir())
    (out / "index.theme").write_text(
        f"[Icon Theme]\nName={name}\n"
        f"Comment=Mochawaita with {accent} folders\n"
        f"Example=folder\nInherits={ICON_THEME},Adwaita,AdwaitaLegacy,hicolor\nDirectories={dirs}\n\n"
        + "\n".join(sections)
    )
    if final.exists():
        shutil.rmtree(final)
    out.rename(final)
    if shutil.which("gtk-update-icon-cache"):
        subprocess.run(["gtk-update-icon-cache", "-q", "-f", str(final)],
                       check=False, capture_output=True)
    return final, count


def build_icons(accent, dest_root, system=False, log=print):
    """Generate dest_root/Mochawaita and swap it in at once. Returns
    (path, n_adwaita_icons, n_app_icons)."""
    if accent not in ACCENTS:
        raise ValueError(f"unknown accent: {accent}")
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
            folder = is_folder(d, f.name)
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
        f"Comment=Adwaita and app icons tinted with Catppuccin Mocha ({accent})\n"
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
