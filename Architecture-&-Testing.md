# Architecture & Testing

## Project Structure
- `tetris.py` — Self-contained game engine and terminal `curses` renderer.
- `tetris_gtk.py` — Graphical desktop interface using `Gtk 4.0`, `Gdk 4.0`, `Pango`, and `Cairo` rendering.
- `test_tetris.py` — Automated unit tests validating board collisions, piece rotations, and line-clearing logic.
- `.github/workflows/tests.yml` — Continuous Integration workflow running `unittest` on every push to `main`.

## Pop!_OS Desktop Integration
Install `tetris-gtk.desktop` into `~/.local/share/applications/` and ensure `gir1.2-gtk-4.0` is installed system-wide so the launcher works across reboots.
