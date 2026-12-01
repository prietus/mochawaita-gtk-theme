# Mochawaita

**Catppuccin Mocha in the shape of Adwaita, for GTK.**

A complete GTK theme using the [Catppuccin Mocha](https://catppuccin.com/palette)
palette with the look of Adwaita/libadwaita, in all 14 accents. It also ships an
icon theme that tints the Adwaita icons and the icons of your installed
applications.

It is not written from scratch: it recolors
[adw-gtk3](https://github.com/lassekongo83/adw-gtk3) (the GTK3 port of
libadwaita), so every widget is covered.

## Installation (Arch Linux)

Install [`mochawaita-gtk-theme-git`](https://aur.archlinux.org/packages/mochawaita-gtk-theme-git)
from the AUR with your helper of choice:

```sh
aurgus -S mochawaita-gtk-theme-git
```

Or build it by hand:

```sh
git clone https://aur.archlinux.org/mochawaita-gtk-theme-git.git
cd mochawaita-gtk-theme-git
makepkg -si
```

Then enable it for your user:

```sh
mochawaita apply            # mauve accent
mochawaita apply lavender   # or any other accent
```

Restart your open GTK apps to see the change (`nautilus -q` for Nautilus).

Accents: `rosewater` `flamingo` `pink` `mauve` `red` `maroon` `peach` `yellow`
`green` `teal` `sky` `sapphire` `blue` `lavender`.

## What you get

| Part | How it is applied |
|---|---|
| GTK3 | `Mochawaita-<accent>` themes in `/usr/share/themes` |
| GTK4 without libadwaita | the same themes |
| libadwaita apps (Nautilus, etc.) | they ignore the GTK theme; `apply` recolors them through `~/.config/gtk-4.0/gtk.css` |
| Icons | `Mochawaita` icon theme in `/usr/share/icons`, inherits from Adwaita |

GTK2 and Qt are not covered.

## The `mochawaita` command

| Command | What it does |
|---|---|
| `mochawaita apply [accent]` | enables the theme and icons for your user |
| `mochawaita revert` | undoes `apply` |
| `mochawaita status` | shows what is installed and active |
| `sudo mochawaita icons --system [accent]` | regenerates the system icons; with an accent, changes the folder color |
| `mochawaita icons [accent]` | generates a copy of the icons in your home |
| `mochawaita build <dir> [accent...]` | generates the GTK themes (used by the `PKGBUILD`) |

`apply` only touches your user:

- gsettings: `gtk-theme`, `icon-theme`, `color-scheme`, `accent-color`
- `~/.config/gtk-4.0/gtk.css` and `~/.config/gtk-{3,4}.0/settings.ini`
  (only if they do not exist or were written by mochawaita; if they are yours,
  it warns and leaves them alone)
- `~/.local/share/icons/Mochawaita-<accent>`: the folders in your accent, when
  it is not the system-wide one (see [Icons](#icons))
- `~/.config/fuzzel/fuzzel.ini`, if present: adds `icon-theme=Mochawaita`
  (fuzzel does not read the GTK icon theme). If another one is set, it is left
  alone.

`revert` resets the gsettings keys to the GNOME defaults, not to whatever you
had before.

## Icons

The icon theme is generated on each machine, because it depends on the
installed apps:

- **Adwaita**: folders, file types, devices. Folders take the accent color.
- **Applications**: the `hicolor` and `pixmaps` icons from `/usr/share`,
  `/usr/local/share` and system Flatpak, tinted to the closest Mocha hue.
- Symbolic icons are left alone: GTK already paints them in the text color.

The package installs a pacman hook that regenerates them automatically whenever
installed icons or launchers change.

The folder color of the system icons is one for everybody
(`/etc/mochawaita.conf`, `mauve` by default). `apply` with another accent
gives your user folders of that color anyway: it writes a small icon theme,
`Mochawaita-<accent>`, in `~/.local/share/icons` with just the folders, which
takes everything else from the system one, and makes it your icon theme. To
change the system color instead:

```sh
sudo mochawaita icons --system blue
```

Apps installed only in your home (or user Flatpak) are not seen by the hook. To
include them, `mochawaita icons` generates a full copy in
`~/.local/share/icons`, which takes priority over the system one. That copy is
not kept up to date: rerun the command (or `mochawaita apply`) after installing
apps.

## Without packaging

From a checkout of the repo, `bin/mochawaita apply [accent]` generates the theme
and icons in `~/.local/share` and enables them, without installing anything
system-wide. It needs Python 3 with Pillow, `rsvg-convert` (librsvg) and
`adwaita-icon-theme`. There is no hook in this mode: rerun the command after
installing apps.

## Layout

```
bin/mochawaita        command launcher
mochawaita/theme.py   generates the GTK themes (palette and color mapping)
mochawaita/icons.py   generates the icon theme
mochawaita/cli.py     apply / revert / icons / build / status
src/adw-gtk3-dark/    unmodified base (adw-gtk3 v6.5)
packaging/arch/       PKGBUILD, pacman hook and configuration
```

To change which color goes where (window background, bars, popovers…), edit
`semantic()` in `mochawaita/theme.py`. Icon contrast is tuned with `DIM`,
`DIM_NEUTRAL` and `NEUTRAL_GAMMA` in `mochawaita/icons.py`.

## Limitations

- Flatpak apps do not see system GTK themes by default.
- The old PNG icons from `AdwaitaLegacy` are inherited untinted.
- An app whose `.desktop` file uses an absolute path as its icon cannot be
  overridden by a theme.
- Near-black icons are hard to see on the dark background.

## License and credits

LGPL-2.1-or-later, see [LICENSE](LICENSE).

- `src/adw-gtk3-dark/` and the generated CSS derive from
  [adw-gtk3](https://github.com/lassekongo83/adw-gtk3) (LGPL-2.1).
- The palette is from [Catppuccin](https://github.com/catppuccin/catppuccin) (MIT).
- The generated icons derive from
  [adwaita-icon-theme](https://gitlab.gnome.org/GNOME/adwaita-icon-theme)
  (LGPL-3.0 / CC-BY-SA-3.0) and from each application's own icons, which keep
  their own licenses; that is why they are generated on each machine and not
  distributed.
