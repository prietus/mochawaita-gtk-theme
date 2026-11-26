"""mochawaita: activa el tema para tu usuario y (re)genera los iconos."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import icons, theme
from .theme import ACCENTS, DEFAULT_ACCENT, GNOME_ACCENT, theme_name

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "adw-gtk3-dark"          # solo existe en un checkout del repo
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
        die(f"acento desconocido: {accent}\n  opciones: {' '.join(ACCENTS)}")
    return accent


# ---------------------------------------------------------------- estado ----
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
    """Acento del tema Mochawaita activo para este usuario, si lo hay."""
    name = gsettings("get", IFACE, "gtk-theme") or ""
    accent = name.removeprefix("Mochawaita-")
    return accent if name.startswith("Mochawaita-") and accent in ACCENTS else None


def owned(path, mark):
    """True si el archivo no existe o lo escribio mochawaita."""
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
    """fuzzel no lee el tema de iconos de GTK: lleva el suyo en fuzzel.ini."""
    f = fuzzel_ini()
    if not f.is_file():
        return
    lines = f.read_text().splitlines(keepends=True)
    want = f"icon-theme={ICON_THEME}\n"
    theirs = [ln for ln in lines if ln.startswith("icon-theme=")]
    if want in theirs:
        return
    if theirs:
        print(f"AVISO: {f} ya tiene otro icon-theme; no lo toco "
              f"(pon icon-theme={ICON_THEME} a mano).")
        return
    for i, ln in enumerate(lines):
        if ln.strip() == "[main]":
            lines.insert(i + 1, want)
            break
    else:                              # sin cabecera: las claves sueltas son de [main]
        lines.insert(0, want)
    f.write_text("".join(lines))       # escribe a traves de enlaces simbolicos
    print(f"fuzzel: icon-theme={ICON_THEME}")


def fuzzel_unset():
    f = fuzzel_ini()
    if not f.is_file():
        return
    lines = f.read_text().splitlines(keepends=True)
    kept = [ln for ln in lines if ln.strip() != f"icon-theme={ICON_THEME}"]
    if len(kept) != len(lines):
        f.write_text("".join(kept))
        print("fuzzel: icon-theme eliminado")


# -------------------------------------------------------------- comandos ----
def log_for(quiet):
    return (lambda *_: None) if quiet else print


def cmd_apply(args):
    accent = check_accent(args.accent or current_accent() or system_accent() or DEFAULT_ACCENT)
    name = theme_name(accent)
    user_themes, user_icons = data_home() / "themes", data_home() / "icons"

    # tema GTK: el del paquete, o generado en el home desde un checkout
    if (SYS_THEMES / name).is_dir():
        where = SYS_THEMES / name
    elif SRC.is_dir():
        where = theme.build_theme(SRC, user_themes, accent)
    else:
        die(f"el tema {name} no esta instalado en {SYS_THEMES}")
    print(f"tema: {where}")

    # iconos: los de sistema (los mantiene el hook) o una copia en el home
    sys_icons = (SYS_ICONS / ICON_THEME).is_dir()
    if (user_icons / ICON_THEME).is_dir() or not sys_icons:
        path, n, n_apps = icons.build_icons(accent, user_icons)
        print(f"iconos: {path}  ({n} de Adwaita + {n_apps} de apps, carpetas en {accent})")
    else:
        sys_acc = system_accent() or DEFAULT_ACCENT
        print(f"iconos: {SYS_ICONS / ICON_THEME}  (carpetas en {sys_acc})")
        if sys_acc != accent:
            print(f"  las carpetas son de todo el sistema y siguen en {sys_acc}; para cambiarlas:\n"
                  f"    sudo mochawaita icons --system {accent}")

    conf = config_home()
    # las apps libadwaita ignoran gtk-theme: se recolorean con el gtk.css de usuario
    css = conf / "gtk-4.0" / "gtk.css"
    if owned(css, CSS_MARK):
        css.parent.mkdir(parents=True, exist_ok=True)
        css.write_text(theme.override_css(accent))
    else:
        print(f"AVISO: {css} ya existe y no es de mochawaita; no lo toco.\n"
              f"       Las apps libadwaita no cambiaran de color hasta que lo quites.")
    # respaldo para apps que no leen gsettings (XWayland, etc.)
    for v in ("3.0", "4.0"):
        ini = conf / f"gtk-{v}" / "settings.ini"
        if owned(ini, INI_MARK):
            ini.parent.mkdir(parents=True, exist_ok=True)
            ini.write_text(f"{INI_MARK}\n[Settings]\ngtk-theme-name={name}\n"
                           f"gtk-icon-theme-name={ICON_THEME}\n"
                           "gtk-application-prefer-dark-theme=true\n")
        else:
            print(f"AVISO: {ini} ya existe; pon gtk-theme-name={name} a mano si hace falta.")

    if shutil.which("gsettings"):
        gsettings("set", IFACE, "gtk-theme", name)
        gsettings("set", IFACE, "icon-theme", ICON_THEME)
        gsettings("set", IFACE, "color-scheme", "prefer-dark")
        gsettings("set", IFACE, "accent-color", GNOME_ACCENT[accent])
    else:
        print("AVISO: no encuentro gsettings; solo quedan los settings.ini.")
    fuzzel_set()
    print(f"listo: {name} activo. Reinicia las apps GTK abiertas para verlo.")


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
    shutil.rmtree(data_home() / "icons" / ICON_THEME, ignore_errors=True)
    for key in ("gtk-theme", "icon-theme", "accent-color"):
        gsettings("reset", IFACE, key)
    fuzzel_unset()
    print("revertido: gtk-theme, icon-theme y accent-color vuelven al valor por defecto.")


def cmd_icons(args):
    log = log_for(args.quiet)
    if args.system:
        if os.geteuid() != 0:
            die("icons --system necesita root (sudo mochawaita icons --system)")
        accent = check_accent(args.accent or system_accent() or DEFAULT_ACCENT)
        if args.accent and args.accent != system_accent():
            SYS_CONF.write_text(
                "# Acento de las carpetas del tema de iconos Mochawaita (todo el sistema).\n"
                "# Cambialo con: sudo mochawaita icons --system <acento>\n"
                f"accent={accent}\n")
        dest = SYS_ICONS
    else:
        accent = check_accent(args.accent or current_accent() or system_accent() or DEFAULT_ACCENT)
        dest = data_home() / "icons"
    path, n, n_apps = icons.build_icons(accent, dest, system=args.system, log=log)
    print(f"mochawaita: {n} iconos de Adwaita + {n_apps} de apps en {path} (carpetas en {accent})")


def cmd_build(args):
    if not SRC.is_dir():
        die(f"no encuentro la base adw-gtk3 en {SRC} (build solo funciona desde el repo)")
    for accent in map(check_accent, args.accents or ACCENTS):
        print(theme.build_theme(SRC, args.dest, accent))


def cmd_status(args):
    cur = current_accent()
    print("tema activo:   ", gsettings("get", IFACE, "gtk-theme") or "?")
    print("iconos activos:", gsettings("get", IFACE, "icon-theme") or "?")
    for label, root in (("sistema", SYS_THEMES), ("usuario", data_home() / "themes")):
        found = sorted(p.name.removeprefix("Mochawaita-") for p in root.glob("Mochawaita-*"))
        print(f"temas ({label}):", " ".join(found) or "-")
    for label, root in (("sistema", SYS_ICONS), ("usuario", data_home() / "icons")):
        print(f"iconos ({label}):", "si" if (root / ICON_THEME).is_dir() else "-")
    print("acento de las carpetas de sistema:", system_accent() or f"{DEFAULT_ACCENT} (por defecto)")
    if cur is None:
        print("mochawaita no esta activo para este usuario: mochawaita apply [acento]")


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="mochawaita",
        description="Catppuccin Mocha con forma de Adwaita, para GTK.",
        epilog="acentos: " + " ".join(ACCENTS))
    sub = p.add_subparsers(dest="cmd", required=True, metavar="comando")

    a = sub.add_parser("apply", help="activa el tema y los iconos para tu usuario")
    a.add_argument("accent", nargs="?", metavar="acento",
                   help=f"por defecto el actual, o {DEFAULT_ACCENT}")
    a.set_defaults(fn=cmd_apply)

    r = sub.add_parser("revert", help="deshace 'apply'")
    r.set_defaults(fn=cmd_revert)

    i = sub.add_parser("icons", help="regenera los iconos tintados")
    i.add_argument("accent", nargs="?", metavar="acento", help="color de las carpetas")
    i.add_argument("--system", action="store_true",
                   help="en /usr/share/icons, para todo el sistema (root; lo usa el hook de pacman)")
    i.add_argument("--quiet", action="store_true", help="solo una linea de resumen")
    i.set_defaults(fn=cmd_icons)

    b = sub.add_parser("build", help="genera los temas GTK en un directorio (empaquetado)")
    b.add_argument("dest", type=Path, metavar="dir")
    b.add_argument("accents", nargs="*", metavar="acento", help="por defecto, todos")
    b.set_defaults(fn=cmd_build)

    s = sub.add_parser("status", help="muestra que hay instalado y activo")
    s.set_defaults(fn=cmd_status)

    args = p.parse_args(argv)
    args.fn(args)
