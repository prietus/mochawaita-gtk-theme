# Mochawaita

**Catppuccin Mocha con forma de Adwaita, para GTK.**

Tema GTK completo con la paleta [Catppuccin Mocha](https://catppuccin.com/palette)
y la forma de Adwaita/libadwaita, en los 14 acentos. Incluye un tema de iconos
que tiñe los iconos de Adwaita y los de las aplicaciones instaladas.

No es un tema escrito desde cero: recolorea
[adw-gtk3](https://github.com/lassekongo83/adw-gtk3) (el port GTK3 de
libadwaita), así que todos los widgets están cubiertos.

## Instalación (Arch Linux)

```sh
git clone https://github.com/prietus/mochawaita-gtk-theme
cd mochawaita-gtk-theme/packaging/arch
makepkg -si
```

Y para activarlo en tu usuario:

```sh
mochawaita apply            # acento mauve
mochawaita apply lavender   # u otro acento
```

Reinicia las apps GTK abiertas para ver el cambio (`nautilus -q` para Nautilus).

Acentos: `rosewater` `flamingo` `pink` `mauve` `red` `maroon` `peach` `yellow`
`green` `teal` `sky` `sapphire` `blue` `lavender`.

## Qué incluye

| Parte | Cómo se aplica |
|---|---|
| GTK3 | temas `Mochawaita-<acento>` en `/usr/share/themes` |
| GTK4 sin libadwaita | los mismos temas |
| Apps libadwaita (Nautilus, etc.) | ignoran el tema GTK; `apply` las recolorea con `~/.config/gtk-4.0/gtk.css` |
| Iconos | tema de iconos `Mochawaita` en `/usr/share/icons`, hereda de Adwaita |

GTK2 y Qt quedan fuera.

## El comando `mochawaita`

| Comando | Qué hace |
|---|---|
| `mochawaita apply [acento]` | activa tema e iconos para tu usuario |
| `mochawaita revert` | deshace `apply` |
| `mochawaita status` | muestra qué hay instalado y activo |
| `sudo mochawaita icons --system [acento]` | regenera los iconos de sistema; con acento, cambia el color de las carpetas |
| `mochawaita icons [acento]` | genera una copia de los iconos en tu home |
| `mochawaita build <dir> [acento...]` | genera los temas GTK (lo usa el `PKGBUILD`) |

`apply` toca solo tu usuario:

- gsettings: `gtk-theme`, `icon-theme`, `color-scheme`, `accent-color`
- `~/.config/gtk-4.0/gtk.css` y `~/.config/gtk-{3,4}.0/settings.ini`
  (solo si no existen o son de mochawaita; si son tuyos, avisa y no los pisa)
- `~/.config/fuzzel/fuzzel.ini`, si existe: añade `icon-theme=Mochawaita`
  (fuzzel no lee el tema de iconos de GTK). Si ya tiene otro, no lo toca.

`revert` deja las claves de gsettings en el valor por defecto de GNOME, no en el
que tuvieras antes.

## Iconos

El tema de iconos se genera en cada máquina, porque depende de las apps
instaladas:

- **Adwaita**: carpetas, tipos de archivo, dispositivos. Las carpetas toman el
  color de acento.
- **Aplicaciones**: los iconos de `hicolor` y `pixmaps` de `/usr/share`,
  `/usr/local/share` y Flatpak de sistema, teñidos al tono Mocha más cercano.
- Los iconos simbólicos no se tocan: GTK ya los pinta con el color del texto.

El paquete instala un hook de pacman que los regenera solo cuando cambian los
iconos o lanzadores instalados.

El color de las carpetas es único para todo el sistema (`/etc/mochawaita.conf`,
por defecto `mauve`) y no cambia con `apply`. Para cambiarlo:

```sh
sudo mochawaita icons --system blue
```

Las apps instaladas solo en tu home (o Flatpak de usuario) no las ve el hook.
Para incluirlas, `mochawaita icons` genera una copia completa en
`~/.local/share/icons`, que tiene prioridad sobre la de sistema; esa copia no se
actualiza sola, hay que repetir el comando (o `mochawaita apply`) cuando
instales apps.

## Sin empaquetar

Desde un checkout del repo, `bin/mochawaita apply [acento]` genera el tema y los
iconos en `~/.local/share` y los activa, sin instalar nada en el sistema.
Requiere Python 3 con Pillow, `rsvg-convert` (librsvg) y `adwaita-icon-theme`.
En ese modo no hay hook: repite el comando tras instalar apps.

## Estructura

```
bin/mochawaita        lanzador del comando
mochawaita/theme.py   genera los temas GTK (paleta y mapeo de colores)
mochawaita/icons.py   genera el tema de iconos
mochawaita/cli.py     apply / revert / icons / build / status
src/adw-gtk3-dark/    base sin modificar (adw-gtk3 v6.5)
packaging/arch/       PKGBUILD, hook de pacman y configuración
```

Para cambiar qué color va en cada sitio (fondo de ventana, barras, popovers…)
edita `semantic()` en `mochawaita/theme.py`. El contraste de los iconos se
ajusta con `DIM`, `DIM_NEUTRAL` y `NEUTRAL_GAMMA` en `mochawaita/icons.py`.

## Limitaciones

- Las apps Flatpak no ven los temas GTK del sistema por defecto.
- Los iconos PNG antiguos de `AdwaitaLegacy` se heredan sin teñir.
- Una app cuyo `.desktop` use una ruta absoluta como icono no se puede
  sustituir por tema.
- Los iconos casi negros quedan poco visibles sobre el fondo oscuro.

## Licencia y créditos

LGPL-2.1-or-later, ver [LICENSE](LICENSE).

- `src/adw-gtk3-dark/` y el CSS generado derivan de
  [adw-gtk3](https://github.com/lassekongo83/adw-gtk3) (LGPL-2.1).
- La paleta es de [Catppuccin](https://github.com/catppuccin/catppuccin) (MIT).
- Los iconos generados derivan de
  [adwaita-icon-theme](https://gitlab.gnome.org/GNOME/adwaita-icon-theme)
  (LGPL-3.0 / CC-BY-SA-3.0) y de los iconos de cada aplicación, que conservan
  su propia licencia; por eso se generan en cada máquina y no se distribuyen.
