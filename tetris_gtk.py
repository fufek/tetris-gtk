#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 fufek
# SPDX-License-Identifier: MIT OR Apache-2.0 OR GPL-3.0-or-later

# -*- coding: utf-8 -*-
"""Tetris — graficzny interfejs GTK4, natywny pod COSMIC DE.

Wymaga: gir1.2-gtk-4.0 (sudo apt install gir1.2-gtk-4.0).
Sterowanie: ←/→ ruch, ↓ soft drop, ↑/x obrót CW, z obrót CCW,
spacja hard drop, p pauza, r nowa gra, q/Esc wyjście.
"""
import math
import sys
import time

try:
    import gi
except ImportError:
    sys.exit("Brak python3-gi: sudo apt install python3-gi gir1.2-gtk-4.0")

try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gdk", "4.0")
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
except ValueError:
    sys.exit("Brak GTK4: sudo apt install gir1.2-gtk-4.0")

from gi.repository import GLib, Gdk, Gtk, Pango, PangoCairo

from tetris import Game, BOARD_HEIGHT, BOARD_WIDTH, PREVIEW_COUNT, ROTATIONS

# Kolory klocków (RGB) — dopasowane do ciemnego motywu COSMIC.
COLORS = {
    "I": (0.13, 0.76, 0.85),
    "O": (0.95, 0.79, 0.30),
    "T": (0.69, 0.42, 0.92),
    "S": (0.35, 0.83, 0.47),
    "Z": (0.90, 0.29, 0.30),
    "J": (0.30, 0.50, 0.90),
    "L": (0.90, 0.54, 0.24),
}
BG_COLOR = (0.06, 0.06, 0.10, 1.0)
GRID_COLOR = (1.0, 1.0, 1.0, 0.05)
TEXT_COLOR = (1.0, 1.0, 1.0, 0.9)


def rounded_rect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def draw_block(cr, px, py, size, color, alpha=1.0, ghost=False):
    """Rysuje klocek: zaokrąglony prostokąt + subtelne cieniowanie 3D."""
    inset = max(1.0, size * 0.04)
    x, y = px + inset, py + inset
    w = h = size - 2 * inset
    r = size * 0.16
    if ghost:
        cr.set_source_rgba(*color, alpha * 0.16)
        rounded_rect(cr, x, y, w, h, r)
        cr.fill()
        cr.set_source_rgba(*color, alpha * 0.55)
        cr.set_line_width(max(1.0, size * 0.045))
        rounded_rect(cr, x, y, w, h, r)
        cr.stroke()
        return
    cr.set_source_rgba(*color, alpha)
    rounded_rect(cr, x, y, w, h, r)
    cr.fill()
    # podświetlenie górnej krawędzi
    cr.save()
    rounded_rect(cr, x, y, w, h, r)
    cr.clip()
    cr.set_source_rgba(1, 1, 1, 0.18 * alpha)
    cr.rectangle(x, y, w, h * 0.28)
    cr.fill()
    cr.set_source_rgba(0, 0, 0, 0.22 * alpha)
    cr.rectangle(x, y + h * 0.78, w, h * 0.22)
    cr.fill()
    cr.restore()
    cr.set_source_rgba(*[c * 0.45 for c in color], alpha)
    cr.set_line_width(max(1.0, size * 0.04))
    rounded_rect(cr, x, y, w, h, r)
    cr.stroke()


def draw_text(cr, cx, cy, text, px_size, rgba=TEXT_COLOR, bold=True):
    layout = PangoCairo.create_layout(cr)
    fd = Pango.FontDescription()
    fd.set_size(px_size * Pango.SCALE)
    if bold:
        fd.set_weight(Pango.Weight.BOLD)
    layout.set_font_description(fd)
    layout.set_text(text, -1)
    w, h = layout.get_pixel_size()
    PangoCairo.update_layout(cr, layout)
    cr.set_source_rgba(*rgba)
    cr.move_to(cx - w / 2, cy - h / 2)
    PangoCairo.show_layout(cr, layout)


class TetrisWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Tetris")
        self.set_default_size(560, 720)

        self.game = Game()
        self.paused = False
        self._last_drop = time.monotonic()

        # --- nagłówek (headerbar renderuje się natywnie w COSMIC) -----------
        hb = Gtk.HeaderBar()
        btn_new = Gtk.Button(label="Nowa gra")
        btn_new.set_tooltip_text("Nowa gra (r)")
        btn_new.connect("clicked", lambda *_: self.new_game())
        btn_pause = Gtk.Button(label="Pauza")
        btn_pause.set_tooltip_text("Pauza (p)")
        btn_pause.connect("clicked", lambda *_: self.toggle_pause())
        self._btn_pause = btn_pause
        hb.pack_start(btn_new)
        hb.pack_end(btn_pause)
        self.set_titlebar(hb)

        # --- plansza ---------------------------------------------------------
        self.board_da = Gtk.DrawingArea()
        self.board_da.set_size_request(300, 600)
        self.board_da.set_draw_func(self._draw_board)
        self.board_da.set_hexpand(False)
        self.board_da.set_vexpand(False)

        # --- panel boczny ------------------------------------------------------
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        side.set_margin_top(12)
        side.set_margin_bottom(12)
        side.set_margin_start(12)
        side.set_margin_end(12)

        side.append(self._label("NASTĘPNY"))
        self.preview_da = Gtk.DrawingArea()
        self.preview_da.set_size_request(96, 3 * 72)
        self.preview_da.set_draw_func(self._draw_preview)
        side.append(self.preview_da)

        self.score_lbl = Gtk.Label()
        self.level_lbl = Gtk.Label()
        self.lines_lbl = Gtk.Label()
        for lbl in (self.score_lbl, self.level_lbl, self.lines_lbl):
            side.append(lbl)

        hints = self._label(
            "←/→ ruch    ↓ soft drop\n↑/x CW   z CCW   spacja hard drop\n"
            "p pauza   r nowa gra   q wyjście", 0.55)
        hints.set_valign(Gtk.Align.END)
        hints.set_vexpand(True)
        side.append(hints)

        main = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        main.set_margin_top(6)
        main.set_margin_bottom(6)
        main.set_margin_start(6)
        main.set_margin_end(6)
        main.append(self.board_da)
        main.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        main.append(side)
        self.set_child(main)

        # --- klawiatura + pętla czasu -----------------------------------------
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)

        GLib.timeout_add(16, self._tick)
        self._update_labels()

    # ------------------------------------------------------------------ UI --
    @staticmethod
    def _label(text, alpha=0.8, scale=1.0):
        lbl = Gtk.Label()
        lbl.set_markup(
            "<span alpha='{}' size='{}'>{}  </span>".format(
                int(alpha * 65535), int(scale * Pango.SCALE * 1.1), text))
        lbl.set_halign(Gtk.Align.START)
        return lbl

    def _update_labels(self):
        def stat(name, value):
            return ("<span size='small' alpha='65%'>{}  </span>"
                    "<span size='x-large' weight='bold' font_features='tnum'>{}</span>"
                    ).format(name, value)
        self.score_lbl.set_markup(stat("WYNIK ", self.game.score))
        self.level_lbl.set_markup(stat("POZIOM ", self.game.level))
        self.lines_lbl.set_markup(stat("LINIE ", self.game.lines))
        self._btn_pause.set_label("Wznów" if self.paused else "Pauza")

    def new_game(self):
        self.game = Game()
        self.paused = False
        self._last_drop = time.monotonic()
        self._update_labels()

    def toggle_pause(self):
        if not self.game.game_over:
            self.paused = not self.paused
            self._last_drop = time.monotonic()
            self._update_labels()

    # ------------------------------------------------------------- rysowanie --
    def _draw_board(self, da, cr, width, height):
        cell = min(width / BOARD_WIDTH, height / BOARD_HEIGHT)
        bw, bh = cell * BOARD_WIDTH, cell * BOARD_HEIGHT
        ox, oy = (width - bw) / 2, (height - bh) / 2

        cr.save()
        rounded_rect(cr, ox, oy, bw, bh, 8)
        cr.set_source_rgba(*BG_COLOR)
        cr.fill_preserve()
        cr.clip()

        # siatka
        cr.set_source_rgba(*GRID_COLOR)
        for i in range(1, BOARD_WIDTH):
            cr.move_to(ox + i * cell, oy)
            cr.line_to(ox + i * cell, oy + bh)
            cr.stroke()
        for j in range(1, BOARD_HEIGHT):
            cr.move_to(ox, oy + j * cell)
            cr.line_to(ox + bw, oy + j * cell)
            cr.stroke()

        def cell_px(x, y):
            return ox + x * cell, oy + y * cell

        # zablokowane klocki
        for y in range(BOARD_HEIGHT):
            for x in range(BOARD_WIDTH):
                name = self.game.board.grid[y][x]
                if name:
                    draw_block(cr, *cell_px(x, y), cell, COLORS[name])

        piece = self.game.piece
        if piece is not None:
            # duch (miejsce lądowania)
            gy = self.game.ghost_y()
            if gy != piece.y:
                for x, y in piece.cells():
                    if 0 <= y < BOARD_HEIGHT:
                        draw_block(cr, *cell_px(x, gy + (y - piece.y)),
                                   cell, COLORS[piece.name], ghost=True)
            for x, y in piece.cells():
                if 0 <= y < BOARD_HEIGHT:
                    draw_block(cr, *cell_px(x, y), cell, COLORS[piece.name])

        # nakładki: pauza / koniec gry
        if self.paused or self.game.game_over:
            cr.set_source_rgba(0, 0, 0, 0.60)
            cr.paint()
            cx, cy = ox + bw / 2, oy + bh / 2
            if self.game.game_over:
                draw_text(cr, cx, cy - 26, "KONIEC GRY", 30)
                draw_text(cr, cx, cy + 18, "wynik: {}".format(self.game.score), 16,
                          rgba=(1, 1, 1, 0.75), bold=False)
                draw_text(cr, cx, cy + 48, "r — nowa gra", 14, rgba=(1, 1, 1, 0.55))
            else:
                draw_text(cr, cx, cy, "PAUZA", 30)
        cr.restore()

    def _draw_preview(self, da, cr, width, height):
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        slot = height / PREVIEW_COUNT
        size = min(width / 5.0, slot / 5.0)
        for i, name in enumerate(self.game.next_pieces):
            cells = ROTATIONS[name][0]
            min_x = min(x for x, _ in cells)
            max_x = max(x for x, _ in cells)
            min_y = min(y for _, y in cells)
            max_y = max(y for _, y in cells)
            pw, ph = (max_x - min_x + 1) * size, (max_y - min_y + 1) * size
            bx = (width - pw) / 2
            by = i * slot + (slot - ph) / 2
            for cx, cy in cells:
                draw_block(cr, bx + (cx - min_x) * size, by + (cy - min_y) * size,
                           size, COLORS[name])

    # ----------------------------------------------------------------- logika --
    def _tick(self):
        game = self.game
        if not game.game_over and not self.paused:
            now = time.monotonic()
            if now - self._last_drop >= game.drop_interval():
                game.tick()
                self._last_drop = now
        self._update_labels()
        self.board_da.queue_draw()
        self.preview_da.queue_draw()
        return GLib.SOURCE_CONTINUE

    def _on_key(self, ctrl, keyval, keycode, state):
        name = Gdk.keyval_name(keyval)
        game = self.game
        if game.game_over:
            if name in ("r", "R", "Return", "KP_Enter", "space"):
                self.new_game()
            elif name in ("q", "Q", "Escape"):
                self.destroy()
            return True
        if name == "Left":
            game.move(-1, 0)
        elif name == "Right":
            game.move(1, 0)
        elif name == "Down":
            game.soft_drop()
        elif name in ("Up", "x", "X"):
            game.rotate(1)
        elif name in ("z", "Z"):
            game.rotate(-1)
        elif name == "space":
            game.hard_drop()
            self._last_drop = time.monotonic()
        elif name in ("p", "P"):
            self.toggle_pause()
        elif name in ("r", "R"):
            self.new_game()
        elif name in ("q", "Q", "Escape"):
            self.destroy()
        else:
            return False
        self._update_labels()
        self.board_da.queue_draw()
        self.preview_da.queue_draw()
        return True


class TetrisApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.tetris.cursed")

    def do_activate(self):
        win = self.props.active_window
        if win is None:
            win = TetrisWindow(self)
        win.present()


if __name__ == "__main__":
    TetrisApp().run(sys.argv)
