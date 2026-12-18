#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 fufek
# SPDX-License-Identifier: MIT OR Apache-2.0 OR GPL-3.0-or-later

# -*- coding: utf-8 -*-
"""Terminalowy Tetris — czysty Python, tylko biblioteka standardowa (curses).

Sterowanie: strzałki (lewo/prawo/dół), strzałka w górę lub 'x' = obrót CW,
'z' = obrót CCW, spacja = hard drop, 'p' = pauza, 'q' / Q = wyjście.
"""
import curses
import random
import time

BOARD_WIDTH = 10
BOARD_HEIGHT = 20
PREVIEW_COUNT = 3

# (rozmiar boksu, komórki (x, y) w orientacji startowej)
SHAPES = {
    "I": (4, ((0, 1), (1, 1), (2, 1), (3, 1))),
    "O": (2, ((0, 0), (1, 0), (0, 1), (1, 1))),
    "T": (3, ((1, 0), (0, 1), (1, 1), (2, 1))),
    "S": (3, ((1, 0), (2, 0), (0, 1), (1, 1))),
    "Z": (3, ((0, 0), (1, 0), (1, 1), (2, 1))),
    "J": (3, ((0, 0), (0, 1), (1, 1), (2, 1))),
    "L": (3, ((2, 0), (0, 1), (1, 1), (2, 1))),
}


def _build_rotations():
    """4 stany obrotu (CW) dla każdego klocka; (x, y) -> (n-1-y, x)."""
    rotations = {}
    for name, (n, cells) in SHAPES.items():
        states = [tuple(sorted(cells))]
        for _ in range(3):
            cells = tuple(sorted((n - 1 - y, x) for x, y in cells))
            states.append(cells)
        rotations[name] = states
    return rotations


ROTATIONS = _build_rotations()

# Kick-offsety SRS (układ współrzędnych: y rośnie w dół).
JLSTZ_KICKS = {
    (0, 1): ((0, 0), (-1, 0), (-1, -1), (-2, 0), (-2, -1)),
    (1, 0): ((0, 0), (1, 0), (1, 1), (2, 0), (2, 1)),
    (1, 2): ((0, 0), (1, 0), (1, 1), (2, 0), (2, 1)),
    (2, 1): ((0, 0), (-1, 0), (-1, -1), (-2, 0), (-2, -1)),
    (2, 3): ((0, 0), (1, 0), (1, -1), (2, 0), (2, -1)),
    (3, 2): ((0, 0), (-1, 0), (-1, 1), (-2, 0), (-2, 1)),
    (3, 0): ((0, 0), (-1, 0), (-1, 1), (-2, 0), (-2, 1)),
    (0, 3): ((0, 0), (1, 0), (1, -1), (2, 0), (2, -1)),
}
I_KICKS = {
    (0, 1): ((0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2)),
    (1, 0): ((0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)),
    (1, 2): ((0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)),
    (2, 1): ((0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)),
    (2, 3): ((0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2)),
    (3, 2): ((0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2)),
    (3, 0): ((0, 0), (1, 0), (-2, 0), (1, 2), (-2, -1)),
    (0, 3): ((0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)),
}
O_KICKS = {r: ((0, 0),) for r in JLSTZ_KICKS}


def kicks_for(name, start, target):
    if name == "O":
        return O_KICKS[(start, target)]
    if name == "I":
        return I_KICKS[(start, target)]
    return JLSTZ_KICKS[(start, target)]


LINE_SCORES = {1: 100, 2: 300, 3: 500, 4: 800}


class Piece:
    __slots__ = ("name", "rotation", "x", "y")

    def __init__(self, name, x=0, y=0, rotation=0):
        self.name = name
        self.rotation = rotation
        self.x = x
        self.y = y

    def cells(self, rotation=None):
        r = self.rotation if rotation is None else rotation
        return [(self.x + cx, self.y + cy) for cx, cy in ROTATIONS[self.name][r]]

    def rotated(self, direction):
        return (self.rotation + direction) % 4


class Board:
    def __init__(self, width=BOARD_WIDTH, height=BOARD_HEIGHT):
        self.width = width
        self.height = height
        self.grid = [[None] * width for _ in range(height)]

    def in_bounds(self, x, y):
        return 0 <= x < self.width and y < self.height  # y < 0 = nad planszą (dozwolone)

    def collides(self, piece, dx=0, dy=0, rotation=None):
        for x, y in piece.cells(rotation):
            x += dx
            y += dy
            if x < 0 or x >= self.width or y >= self.height:
                return True
            if y >= 0 and self.grid[y][x] is not None:
                return True
        return False

    def full_rows(self):
        return [y for y in range(self.height) if all(c is not None for c in self.grid[y])]

    def remove_rows(self, rows):
        for y in sorted(rows, reverse=True):  # od dołu, żeby indeksy były stabilne
            del self.grid[y]
        for _ in rows:
            self.grid.insert(0, [None] * self.width)


class Game:
    def __init__(self, seed=None):
        self.board = Board()
        self.rng = random.Random(seed)
        self.bag = []
        self.queue = []
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False
        self.piece = None
        for _ in range(PREVIEW_COUNT + 1):
            self.queue.append(self._draw_from_bag())
        self.spawn()

    # -- losowanie (system "7-bag") ------------------------------------------
    def _draw_from_bag(self):
        if not self.bag:
            self.bag = list(SHAPES)
            self.rng.shuffle(self.bag)
        return self.bag.pop()

    @property
    def next_pieces(self):
        return self.queue[:PREVIEW_COUNT]

    def drop_interval(self):
        return max(0.05, 0.6 - 0.05 * (self.level - 1))

    # -- cykl życia klocka ----------------------------------------------------
    def spawn(self):
        name = self.queue.pop(0)
        self.queue.append(self._draw_from_bag())
        cells = ROTATIONS[name][0]
        min_y = min(y for _, y in cells)
        piece = Piece(name, x=(self.board.width - SHAPES[name][0]) // 2, y=-min_y)
        if self.board.collides(piece):
            self.game_over = True
        self.piece = piece

    def lock_piece(self):
        piece = self.piece
        for x, y in piece.cells():
            if y < 0:  # zablokowany nad planszą = koniec gry
                self.game_over = True
            else:
                self.board.grid[y][x] = piece.name
        self.piece = None
        cleared = self.clear_lines()
        if not self.game_over:
            self.spawn()
        return cleared

    def clear_lines(self):
        rows = self.board.full_rows()
        if not rows:
            return 0
        self.board.remove_rows(rows)
        n = len(rows)
        self.lines += n
        self.score += LINE_SCORES.get(n, 0) * self.level
        self.level = self.lines // 10 + 1
        return n

    # -- ruch ------------------------------------------------------------------
    def move(self, dx, dy):
        if self.board.collides(self.piece, dx, dy):
            return False
        self.piece.x += dx
        self.piece.y += dy
        return True

    def rotate(self, direction=1):
        target = self.piece.rotated(direction)
        for dx, dy in kicks_for(self.piece.name, self.piece.rotation, target):
            if not self.board.collides(self.piece, dx, dy, target):
                self.piece.x += dx
                self.piece.y += dy
                self.piece.rotation = target
                return True
        return False

    def soft_drop(self):
        if self.move(0, 1):
            self.score += 1
            return True
        self.lock_piece()
        return False

    def hard_drop(self):
        dist = 0
        while self.move(0, 1):
            dist += 1
        self.score += 2 * dist
        self.lock_piece()

    def tick(self):
        if not self.move(0, 1):
            self.lock_piece()

    def ghost_y(self):
        y = self.piece.y
        while not self.board.collides(self.piece, 0, y - self.piece.y + 1):
            y += 1
        return y


# =============================================================================
# Interfejs (curses)
# =============================================================================
PIECE_COLORS = {
    "I": curses.COLOR_CYAN,
    "O": curses.COLOR_YELLOW,
    "T": curses.COLOR_MAGENTA,
    "S": curses.COLOR_GREEN,
    "Z": curses.COLOR_RED,
    "J": curses.COLOR_BLUE,
    "L": curses.COLOR_WHITE,
}
COLOR_PAIRS = {}


def _init_colors():
    if not curses.has_colors():
        return
    curses.start_color()
    curses.use_default_colors()
    for i, (name, color) in enumerate(PIECE_COLORS.items(), start=1):
        curses.init_pair(i, color, -1)
        COLOR_PAIRS[name] = curses.color_pair(i)


def _cell_attr(name, dim=False):
    attr = COLOR_PAIRS.get(name, 0)
    return attr | curses.A_DIM if dim else attr


def _addstr(stdscr, y, x, text, attr=0):
    try:  # pisanie w prawy dolny róg ekranu zwraca ERR w curses
        stdscr.addstr(y, x, text, attr)
    except curses.error:
        pass


def draw_board(stdscr, game, ox, oy):
    board = game.board
    for y in range(board.height):
        for x in range(board.width):
            name = board.grid[y][x]
            text = "[]" if name else " ."
            _addstr(stdscr, oy + y, ox + 2 * x, text,
                          _cell_attr(name) if name else curses.A_DIM)

    def put(cells, name, dim=False):
        for x, y in cells:
            if 0 <= y < board.height:
                _addstr(stdscr, oy + y, ox + 2 * x, "[]", _cell_attr(name, dim))

    if game.piece is not None:
        gy = game.ghost_y()
        if gy != game.piece.y:
            put([(x, gy + (y - game.piece.y)) for x, y in game.piece.cells()], game.piece.name, dim=True)
        put(game.piece.cells(), game.piece.name)
    try:
        _addstr(stdscr, oy - 1, ox - 1, "+" + "-" * (2 * board.width) + "+")
        _addstr(stdscr, oy + board.height, ox - 1, "+" + "-" * (2 * board.width) + "+")
        for y in range(board.height):
            _addstr(stdscr, oy + y, ox - 1, "|")
            _addstr(stdscr, oy + y, ox + 2 * board.width, "|")
    except curses.error:
        pass


def draw_preview(stdscr, game, ox, oy):
    _addstr(stdscr, oy, ox, "NEXT")
    for i, name in enumerate(game.next_pieces):
        cells = ROTATIONS[name][0]
        min_y = min(y for _, y in cells)
        for cx, cy in cells:
            _addstr(stdscr, oy + 1 + i * 4 + (cy - min_y), ox + 2 * cx, "[]",
                          _cell_attr(name))


def draw_panel(stdscr, game, ox, oy):
    _addstr(stdscr, oy, ox, "TETRIS")
    draw_preview(stdscr, game, ox, oy + 2)
    y = oy + 2 + 4 * PREVIEW_COUNT + 1
    _addstr(stdscr, y, ox, "SCORE  {:>6}".format(game.score))
    _addstr(stdscr, y + 1, ox, "LEVEL  {:>6}".format(game.level))
    _addstr(stdscr, y + 2, ox, "LINES  {:>6}".format(game.lines))
    _addstr(stdscr, y + 4, ox, "←/→ ruch   ↓ soft")
    _addstr(stdscr, y + 5, ox, "↑/x CW  z CCW")
    _addstr(stdscr, y + 6, ox, "spacja hard drop")
    _addstr(stdscr, y + 7, ox, "p pauza  q wyjście")


def draw(stdscr, game, paused):
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    need_h = BOARD_HEIGHT + 4
    need_w = 2 * BOARD_WIDTH + 30
    if height < need_h or width < need_w:
        _addstr(stdscr, 0, 0, "Terminal za mały: min {}x{}.".format(need_w, need_h))
        return
    ox, oy = 2, 2
    draw_board(stdscr, game, ox, oy)
    draw_panel(stdscr, game, ox + 2 * BOARD_WIDTH + 4, oy)
    if paused:
        _addstr(stdscr, oy + BOARD_HEIGHT // 2, ox + 4, "  PAUZA (p)  ", curses.A_REVERSE)
    if game.game_over:
        _addstr(stdscr, oy + BOARD_HEIGHT // 2, ox + 2, " KONIEC GRY: r restart, q wyjście ", curses.A_REVERSE)
    stdscr.refresh()


def game_loop(stdscr):
    _init_colors()
    stdscr.nodelay(True)
    stdscr.keypad(True)
    curses.curs_set(0)

    game = Game()
    paused = False
    last_drop = time.time()

    while True:
        if not game.game_over and not paused:
            if time.time() - last_drop >= game.drop_interval():
                game.tick()
                last_drop = time.time()

        key = stdscr.getch()
        if key in (ord("q"), ord("Q")):
            return
        elif key == ord("p"):
            if not game.game_over:
                paused = not paused
        elif game.game_over:
            if key in (ord("r"), ord("R")):
                game = Game()
                paused = False
                last_drop = time.time()
        elif paused:
            continue
        elif key == curses.KEY_LEFT:
            game.move(-1, 0)
        elif key == curses.KEY_RIGHT:
            game.move(1, 0)
        elif key == curses.KEY_DOWN:
            game.soft_drop()
        elif key in (curses.KEY_UP, ord("x"), ord("X")):
            game.rotate(1)
        elif key in (ord("z"), ord("Z")):
            game.rotate(-1)
        elif key == ord(" "):
            game.hard_drop()
            last_drop = time.time()

        draw(stdscr, game, paused)
        time.sleep(0.01)


def main(stdscr):
    game_loop(stdscr)


if __name__ == "__main__":
    curses.wrapper(main)
