"""mochawaita: enable the theme for your user and (re)generate the icons."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import icons, theme
from .theme import ACCENTS, DEFAULT_ACCENT, GNOME_ACCENT, theme_name

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "adw-gtk3-dark"          # only present in a repo checkout
SYS_THEMES = Path("/usr/share/themes")
SYS_ICONS = Path("/usr/share/icons")
SYS_CONF = Path("/etc/mochawaita.conf")
ICON_THEME = icons.ICON_THEME
IFACE = "org.gnome.desktop.interface"
CSS_MARK = "/* Mochawaita"
INI_MARK = "# Mochawaita"


def data_home():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")


def config_home():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def die(msg):
    sys.exit(f"mochawaita: {msg}")


def check_accent(accent):
    if accent not in ACCENTS:
        die(f"unknown accent: {accent}\n  choices: {' '.join(ACCENTS)}")
    return accent


# ----------------------------------------------------------------- state ----
def gsettings(*args):
    if not shutil.which("gsettings"):
        return None
    r = subprocess.run(["gsettings", *args], capture_output=True, text=True)
    return r.stdout.strip().strip("'") if r.returncode == 0 else None


def system_accent():
    try:
        for ln in SYS_CONF.read_text().splitlines():
            key, _, value = ln.partition("=")
            if key.strip() == "accent" and value.strip() in ACCENTS:
                return value.strip()
    except OSError:
        pass
    return None


def current_accent():
    """Accent of the Mochawaita theme active for this user, if any."""
    name = gsettings("get", IFACE, "gtk-theme") or ""
    accent = name.removeprefix("Mochawaita-")
    return accent if name.startswith("Mochawaita-") and accent in ACCENTS else None


def owned(path, mark):
    """True if the file does not exist or was written by mochawaita."""
    try:
        return path.read_text(errors="replace").startswith(mark)
    except FileNotFoundError:
        return True
    except OSError:
        return False


# ---------------------------------------------------------------- fuzzel ----
def fuzzel_ini():
    return config_home() / "fuzzel" / "fuzzel.ini"


def fuzzel_set():
    """fuzzel does not read the GTK icon theme: it has its own in fuzzel.ini."""
    f = fuzzel_ini()
    if not f.is_file():
        return
    lines = f.read_text().splitlines(keepends=True)
    want = f"icon-theme={ICON_THEME}\n"
    theirs = [ln for ln in lines if ln.startswith("icon-theme=")]
    if want in theirs:
        return
    if theirs:
        print(f"WARNING: {f} already sets another icon-theme; leaving it alone "
              f"(set icon-theme={ICON_THEME} by hand).")
        return
    for i, ln in enumerate(lines):
        if ln.strip() == "[main]":
            lines.insert(i + 1, want)
            break
    else:                              # no header: bare keys belong to [main]
        lines.insert(0, want)
    f.write_text("".join(lines))       # writes through symlinks
    print(f"fuzzel: icon-theme={ICON_THEME}")


def fuzzel_unset():
    f = fuzzel_ini()
    if not f.is_file():
        return
    lines = f.read_text().splitlines(keepends=True)
    kept = [ln for ln in lines if ln.strip() != f"icon-theme={ICON_THEME}"]
    if len(kept) != len(lines):
        f.write_text("".join(kept))
        print("fuzzel: icon-theme removed")


# -------------------------------------------------------------- commands ----
def log_for(quiet):
    return (lambda *_: None) if quiet else print


def cmd_apply(args):
    accent = check_accent(args.accent or current_accent() or system_accent() or DEFAULT_ACCENT)
    name = theme_name(accent)
    user_themes, user_icons = data_home() / "themes", data_home() / "icons"

    # GTK theme: the packaged one, or generated in the home from a checkout
    if (SYS_THEMES / name).is_dir():
        where = SYS_THEMES / name
    elif SRC.is_dir():
        where = theme.build_theme(SRC, user_themes, accent)
    else:
        die(f"theme {name} is not installed in {SYS_THEMES}")
    print(f"theme: {where}")

    # icons: the system ones (kept fresh by the hook) or a copy in the home
    # The system folders have one color for everybody: with another accent,
    # the user gets a small theme of their own with just the folders.
    sys_icons = (SYS_ICONS / ICON_THEME).is_dir()
    icon_theme = ICON_THEME
    if (user_icons / ICON_THEME).is_dir() or not sys_icons:
        path, n, n_apps = icons.build_icons(accent, user_icons)
        print(f"icons: {path}  ({n} from Adwaita + {n_apps} from apps, {accent} folders)")
    else:
        sys_acc = system_accent() or DEFAULT_ACCENT
        print(f"icons: {SYS_ICONS / ICON_THEME}  ({sys_acc} folders)")
        if sys_acc != accent:
            path, n = icons.build_folders(accent, user_icons)
            icon_theme = icons.folders_theme(accent)
            print(f"icons: {path}  ({n} {accent} folders over the system ones)")

    conf = config_home()
    # libadwaita apps ignore gtk-theme: they are recolored through the user gtk.css
    css = conf / "gtk-4.0" / "gtk.css"
    if owned(css, CSS_MARK):
        css.parent.mkdir(parents=True, exist_ok=True)
        css.write_text(theme.override_css(accent))
    else:
        print(f"WARNING: {css} already exists and is not mochawaita's; leaving it alone.\n"
              f"         libadwaita apps will not be recolored until you remove it.")
    # fallback for apps that do not read gsettings (XWayland, etc.)
    for v in ("3.0", "4.0"):
        ini = conf / f"gtk-{v}" / "settings.ini"
        if owned(ini, INI_MARK):
            ini.parent.mkdir(parents=True, exist_ok=True)
            ini.write_text(f"{INI_MARK}\n[Settings]\ngtk-theme-name={name}\n"
                           f"gtk-icon-theme-name={icon_theme}\n"
                           "gtk-application-prefer-dark-theme=true\n")
        else:
            print(f"WARNING: {ini} already exists; set gtk-theme-name={name} by hand if needed.")

    if shutil.which("gsettings"):
        gsettings("set", IFACE, "gtk-theme", name)
        gsettings("set", IFACE, "icon-theme", icon_theme)
        gsettings("set", IFACE, "color-scheme", "prefer-dark")
        gsettings("set", IFACE, "accent-color", GNOME_ACCENT[accent])
    else:
        print("WARNING: gsettings not found; only the settings.ini files were written.")
    fuzzel_set()
    print(f"done: {name} is active. Restart open GTK apps to see it.")


def cmd_revert(args):
    conf = config_home()
    css = conf / "gtk-4.0" / "gtk.css"
    if css.is_file() and owned(css, CSS_MARK):
        css.unlink()
    for v in ("3.0", "4.0"):
        ini = conf / f"gtk-{v}" / "settings.ini"
        if ini.is_file() and owned(ini, INI_MARK):
            ini.unlink()
    for d in (data_home() / "themes").glob("Mochawaita-*"):
        shutil.rmtree(d)
    for d in (data_home() / "icons").glob(f"{ICON_THEME}*"):
        shutil.rmtree(d, ignore_errors=True)
    for key in ("gtk-theme", "icon-theme", "accent-color"):
        gsettings("reset", IFACE, key)
    fuzzel_unset()
    print("reverted: gtk-theme, icon-theme and accent-color are back to their defaults.")


def cmd_icons(args):
    log = log_for(args.quiet)
    if args.system:
        if os.geteuid() != 0:
            die("icons --system needs root (sudo mochawaita icons --system)")
        accent = check_accent(args.accent or system_accent() or DEFAULT_ACCENT)
        if args.accent and args.accent != system_accent():
            SYS_CONF.write_text(
                "# Folder accent of the Mochawaita icon theme (system-wide).\n"
                "# Change it with: sudo mochawaita icons --system <accent>\n"
                f"accent={accent}\n")
        dest = SYS_ICONS
    else:
        accent = check_accent(args.accent or current_accent() or system_accent() or DEFAULT_ACCENT)
        dest = data_home() / "icons"
    path, n, n_apps = icons.build_icons(accent, dest, system=args.system, log=log)
    print(f"mochawaita: {n} Adwaita icons + {n_apps} app icons in {path} ({accent} folders)")


def cmd_build(args):
    if not SRC.is_dir():
        die(f"adw-gtk3 base not found in {SRC} (build only works from the repo)")
    for accent in map(check_accent, args.accents or ACCENTS):
        print(theme.build_theme(SRC, args.dest, accent))


def cmd_status(args):
    cur = current_accent()
    print("active theme:", gsettings("get", IFACE, "gtk-theme") or "?")
    print("active icons:", gsettings("get", IFACE, "icon-theme") or "?")
    for label, root in (("system", SYS_THEMES), ("user", data_home() / "themes")):
        found = sorted(p.name.removeprefix("Mochawaita-") for p in root.glob("Mochawaita-*"))
        print(f"themes ({label}):", " ".join(found) or "-")
    for label, root in (("system", SYS_ICONS), ("user", data_home() / "icons")):
        print(f"icons ({label}):", "yes" if (root / ICON_THEME).is_dir() else "-")
    print("system folder accent:", system_accent() or f"{DEFAULT_ACCENT} (default)")
    if cur is None:
        print("mochawaita is not active for this user: mochawaita apply [accent]")


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="mochawaita",
        description="Catppuccin Mocha in the shape of Adwaita, for GTK.",
        epilog="accents: " + " ".join(ACCENTS))
    sub = p.add_subparsers(dest="cmd", required=True, metavar="command")

    a = sub.add_parser("apply", help="enable the theme and icons for your user")
    a.add_argument("accent", nargs="?",
                   help=f"defaults to the current one, or {DEFAULT_ACCENT}")
    a.set_defaults(fn=cmd_apply)

    r = sub.add_parser("revert", help="undo 'apply'")
    r.set_defaults(fn=cmd_revert)

    i = sub.add_parser("icons", help="regenerate the tinted icons")
    i.add_argument("accent", nargs="?", help="folder color")
    i.add_argument("--system", action="store_true",
                   help="in /usr/share/icons, system-wide (root; used by the pacman hook)")
    i.add_argument("--quiet", action="store_true", help="print only a one-line summary")
    i.set_defaults(fn=cmd_icons)

    b = sub.add_parser("build", help="generate the GTK themes into a directory (packaging)")
    b.add_argument("dest", type=Path, metavar="dir")
    b.add_argument("accents", nargs="*", metavar="accent", help="all of them by default")
    b.set_defaults(fn=cmd_build)

    s = sub.add_parser("status", help="show what is installed and active")
    s.set_defaults(fn=cmd_status)

    args = p.parse_args(argv)
    args.fn(args)
