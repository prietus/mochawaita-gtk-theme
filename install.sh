#!/bin/sh
# Instala y activa Catppuccin-Mocha.
#   ./install.sh [acento]    genera, instala y activa (sin acento: el ultimo usado, o mauve)
#   ./install.sh --icons     solo regenera los iconos (lo que ejecuta el hook de pacman)
#   ./install.sh --hook      instala el hook de pacman (pide sudo)
#   ./install.sh --uninstall deshace todo, hook incluido
set -eu
cd "$(dirname "$0")"
THEME=Catppuccin-Mocha
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/themes"
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
MARK="/* $THEME"

owned() { [ ! -e "$1" ] || head -c 64 "$1" | grep -qF "$2"; }

HOOK=/etc/pacman.d/hooks/catppuccin-mocha-icons.hook
saved_accent() { cat .accent 2>/dev/null || echo mauve; }

install_icons() {
    ./icons.py "$1"
    mkdir -p "$ICONS"
    rm -rf "$ICONS/$THEME"
    cp -r "icons/$THEME" "$ICONS/"
    gtk-update-icon-cache -q -f "$ICONS/$THEME" 2>/dev/null || true
}

# fuzzel no lee el tema de iconos de GTK: lleva el suyo en fuzzel.ini
FUZZEL="$CONF/fuzzel/fuzzel.ini"
fuzzel_set() {
    [ -f "$FUZZEL" ] || return 0
    if grep -q "^icon-theme=$THEME\$" "$FUZZEL"; then return 0; fi
    if grep -q '^icon-theme=' "$FUZZEL"; then
        echo "AVISO: $FUZZEL ya tiene otro icon-theme; no lo toco (pon icon-theme=$THEME a mano)."
        return 0
    fi
    tmp=$(mktemp)
    if grep -q '^\[main\]' "$FUZZEL"; then
        awk -v l="icon-theme=$THEME" '{print} /^\[main\]/ && !d {print l; d=1}' "$FUZZEL" > "$tmp"
    else                                   # sin cabecera: las claves sueltas son de [main]
        { echo "icon-theme=$THEME"; cat "$FUZZEL"; } > "$tmp"
    fi
    cat "$tmp" > "$FUZZEL"                 # cat y no mv: respeta enlaces simbolicos
    rm -f "$tmp"
    echo "fuzzel: icon-theme=$THEME"
}
fuzzel_unset() {
    [ -f "$FUZZEL" ] && grep -q "^icon-theme=$THEME\$" "$FUZZEL" || return 0
    tmp=$(mktemp)
    grep -v "^icon-theme=$THEME\$" "$FUZZEL" > "$tmp" || true
    cat "$tmp" > "$FUZZEL"
    rm -f "$tmp"
    echo "fuzzel: icon-theme eliminado"
}

case "${1:-}" in
--icons)
    install_icons "$(saved_accent)" | grep -E '^(apps:|ok:)' || true
    exit 0 ;;
--hook)
    tmp=$(mktemp)
    sed -e "s|@USER@|$(id -un)|g" -e "s|@HOME@|$HOME|g" -e "s|@DIR@|$(pwd)|g" \
        pacman/catppuccin-mocha-icons.hook.in > "$tmp"
    sudo install -Dm644 "$tmp" "$HOOK"
    rm -f "$tmp"
    echo "hook instalado en $HOOK"
    exit 0 ;;
esac

if [ "${1:-}" = "--uninstall" ]; then
    rm -rf "$DEST/$THEME" "$ICONS/$THEME"
    gsettings reset org.gnome.desktop.interface icon-theme
    if [ -e "$CONF/gtk-4.0/gtk.css" ] && owned "$CONF/gtk-4.0/gtk.css" "$MARK"; then rm "$CONF/gtk-4.0/gtk.css"; fi
    for v in 3.0 4.0; do
        f="$CONF/gtk-$v/settings.ini"
        if [ -e "$f" ] && owned "$f" "# $THEME"; then rm "$f"; fi
    done
    gsettings reset org.gnome.desktop.interface gtk-theme
    gsettings reset org.gnome.desktop.interface accent-color
    fuzzel_unset
    if [ -e "$HOOK" ]; then sudo rm -f "$HOOK" && echo "hook de pacman eliminado"; fi
    echo "desinstalado; gtk-theme vuelve al valor por defecto"
    exit 0
fi

ACCENT="${1:-$(saved_accent)}"
./build.py "$ACCENT"
echo "$ACCENT" > .accent
install_icons "$ACCENT"

mkdir -p "$DEST" "$CONF/gtk-3.0" "$CONF/gtk-4.0"
rm -rf "$DEST/$THEME"
cp -r "$THEME" "$DEST/"

# apps libadwaita ignoran gtk-theme: se recolorean con el gtk.css de usuario
if owned "$CONF/gtk-4.0/gtk.css" "$MARK"; then
    cp libadwaita/gtk.css "$CONF/gtk-4.0/gtk.css"
else
    echo "AVISO: $CONF/gtk-4.0/gtk.css ya existe y no es de este tema; no lo toco."
    echo "       Añade a mano el contenido de $(pwd)/libadwaita/gtk.css"
fi

# respaldo para apps que no leen gsettings (XWayland, etc.)
for v in 3.0 4.0; do
    f="$CONF/gtk-$v/settings.ini"
    if owned "$f" "# $THEME"; then
        printf '# %s\n[Settings]\ngtk-theme-name=%s\ngtk-icon-theme-name=%s\ngtk-application-prefer-dark-theme=true\n' "$THEME" "$THEME" "$THEME" > "$f"
    else
        echo "AVISO: $f ya existe; pon gtk-theme-name=$THEME a mano si hace falta."
    fi
done

gsettings set org.gnome.desktop.interface gtk-theme "$THEME"
gsettings set org.gnome.desktop.interface icon-theme "$THEME"
gsettings set org.gnome.desktop.interface color-scheme prefer-dark
gsettings set org.gnome.desktop.interface accent-color purple
fuzzel_set
echo "listo: $THEME activo. Reinicia las apps GTK abiertas para verlo."
