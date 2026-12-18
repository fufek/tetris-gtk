[English](README.md) | [Polski](README.pl.md)

# Tetris (GTK4 & Terminal)

Classic Tetris game written in Python in two variants: windowed (**GTK4**) and terminal (**curses**). Built with Claude Code on Pop!_OS.

## Features
- All 7 standard tetrominoes with rotation and wall kicks
- Next-piece preview, scoring, and level progression
- Two run modes: graphical (`tetris_gtk.py`) and console (`tetris.py`)
- Unit test suite (`test_tetris.py`)

## Running the Game

### Terminal version (uses Python standard library only)
```bash
python3 tetris.py
```

### Windowed GTK4 version (Pop!_OS / Ubuntu)
```bash
python3 tetris_gtk.py
```
*(If using local GObject Introspection typelib files, run with `GI_TYPELIB_PATH=/tmp/gir-local/usr/lib/x86_64-linux-gnu/girepository-1.0 python3 tetris_gtk.py`).*

### Unit Tests
```bash
python3 -m unittest test_tetris.py
```

## Controls
- **Left / Right Arrows:** Move piece
- **Up Arrow:** Rotate piece
- **Down Arrow:** Soft drop
- **Space:** Hard drop
- **Q / Esc:** Quit game

## License

Tri-licensed under any of:
- [MIT License](LICENSE-MIT) (`MIT`)
- [Apache License 2.0](LICENSE-APACHE) (`Apache-2.0`)
- [GNU General Public License v3.0](LICENSE-GPL) (`GPL-3.0-or-later`)

at your option.

### Contribution

Unless you explicitly state otherwise, any contribution intentionally submitted for inclusion in the work by you shall be tri-licensed as above, without any additional terms or conditions.

## Origin Story

Read how this project was built in a single autonomous AI session: [STORY.md](STORY.md)
