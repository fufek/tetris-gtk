# The Story Behind `tetris-gtk`

It started as a stress test—just a blank directory in `/tmp/tetris-test`, a handful of rules in `CLAUDE.md`, and an autonomous AI agent running on Pop!_OS through OpenRouter's free tier.

The goal was simple: build a playable terminal Tetris in Python using nothing more than `curses`, write unit tests for wall kicks and line clears, and prove that an unattended coding loop could survive on free tokens without hitting a wall.

The agent didn't stop at the terminal. Before the daily 50-request quota ran dry, it spun up a second, full windowed edition in **GTK4** (`tetris_gtk.py`), wrestled with Xwayland screenshots and Pango markup tags, patched its own `Gdk` version warnings, and passed every unit test on the final request before the `429` rate limit hit.

Rescued from `/tmp` before a reboot could wipe it away, the project found a permanent home in `~/Projects/tetris-gtk`—complete with bilingual documentation, automated CI tests, and a tri-license (`MIT OR Apache-2.0 OR GPL-3.0-or-later`) so anyone can fork, remix, or play it freely.
