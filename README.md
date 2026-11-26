# Mochawaita

**Catppuccin Mocha con forma de Adwaita, para GTK.**

Tema GTK completo con la paleta [Catppuccin Mocha](https://catppuccin.com/palette),
con la forma de Adwaita/libadwaita. Incluye un tema de iconos que tiñe los
iconos de Adwaita y los de las aplicaciones instaladas.

No es un tema escrito desde cero: un script recolorea
[adw-gtk3](https://github.com/lassekongo83/adw-gtk3) (el port GTK3 de
libadwaita), así que todos los widgets están cubiertos.

## Qué incluye

| Parte | Cómo se aplica |
|---|---|
| GTK3 | tema `Catppuccin-Mocha` (CSS + imágenes reteñidas) |
| GTK4 sin libadwaita | tema `Catppuccin-Mocha` |
| Apps libadwaita (Nautilus, etc.) | ignoran el tema GTK; se recolorean con `~/.config/gtk-4.0/gtk.css` |
| Iconos | tema de iconos `Catppuccin-Mocha`, hereda de Adwaita |

GTK2 y Qt quedan fuera.

## Requisitos

- GTK 3 y/o GTK 4, `gsettings`
- Python 3 con Pillow (`python-pillow`)
- `rsvg-convert` (`librsvg`)
- `adwaita-icon-theme` (base de los iconos)

## Instalación

```sh
./install.sh            # genera, instala y activa (acento: el último usado, o mauve)
./install.sh lavender   # con otro acento
```

Acentos: `rosewater` `flamingo` `pink` `mauve` `red` `maroon` `peach` `yellow`
`green` `teal` `sky` `sapphire` `blue` `lavender`.

Reinicia las apps GTK abiertas para ver el cambio (`nautilus -q` para Nautilus).

Qué toca en el sistema:

- `~/.local/share/themes/Catppuccin-Mocha` y `~/.local/share/icons/Catppuccin-Mocha`
- `~/.config/gtk-4.0/gtk.css` y `~/.config/gtk-{3,4}.0/settings.ini`
  (solo si no existen o son de este tema; si son tuyos, avisa y no los pisa)
- gsettings: `gtk-theme`, `icon-theme`, `color-scheme`, `accent-color`
- `~/.config/fuzzel/fuzzel.ini`, si existe: añade `icon-theme=Catppuccin-Mocha`
  (fuzzel no lee el tema de iconos de GTK). Si ya tiene otro `icon-theme`, no lo toca.

Para deshacerlo: `./install.sh --uninstall`. Las claves de gsettings vuelven al
valor por defecto de GNOME, no al que tuvieras antes.

## Iconos

`icons.py` genera el tema de iconos en `icons/` (no se versiona, depende de cada
máquina):

- **Adwaita**: carpetas, tipos de archivo, dispositivos. Las carpetas toman el
  color de acento.
- **Aplicaciones**: busca los iconos de `hicolor` y `pixmaps` en todos los
  `XDG_DATA_DIRS` (incluido Flatpak) y los tiñe al tono Mocha más cercano.
- Los iconos simbólicos no se tocan: GTK ya los pinta con el color del texto.

Tras instalar una app nueva hay que regenerarlos:

```sh
./install.sh --icons
```

### Hook de pacman (Arch)

Para que se regeneren solos después de cada transacción de pacman:

```sh
./install.sh --hook     # pide sudo
```

Instala `/etc/pacman.d/hooks/catppuccin-mocha-icons.hook` a partir de la
plantilla `pacman/catppuccin-mocha-icons.hook.in`, con tu usuario y la ruta de
este repo. Si mueves el repo, vuelve a ejecutarlo.

## Estructura

```
build.py            genera el tema GTK (paleta y mapeo de colores, arriba del archivo)
icons.py            genera el tema de iconos
install.sh          instala, activa, desinstala, hook
src/adw-gtk3-dark/  base sin modificar (adw-gtk3 v6.5)
Catppuccin-Mocha/   tema generado (acento mauve)
libadwaita/gtk.css  override generado para apps libadwaita
pacman/             plantilla del hook
```

Para cambiar qué color va en cada sitio (fondo de ventana, barras, popovers…)
edita el diccionario `SEM` de `build.py` y vuelve a ejecutar `./install.sh`.

## Limitaciones

- Las apps Flatpak no ven `~/.local/share/themes` por defecto.
- Los iconos PNG antiguos de `AdwaitaLegacy` se heredan sin teñir.
- Una app cuyo `.desktop` use una ruta absoluta como icono no se puede
  sustituir por tema (el script lo avisa).
- Los iconos casi negros quedan poco visibles sobre el fondo oscuro.

## Licencia y créditos

LGPL-2.1-or-later, ver [LICENSE](LICENSE).

- `src/adw-gtk3-dark/` y el CSS generado derivan de
  [adw-gtk3](https://github.com/lassekongo83/adw-gtk3) (LGPL-2.1).
- La paleta es de [Catppuccin](https://github.com/catppuccin/catppuccin) (MIT).
- Los iconos generados derivan de
  [adwaita-icon-theme](https://gitlab.gnome.org/GNOME/adwaita-icon-theme)
  (LGPL-3.0 / CC-BY-SA-3.0) y de los iconos de cada aplicación, que conservan
  su propia licencia; por eso no se incluyen en el repo.
