#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 fufek
# SPDX-License-Identifier: MIT OR Apache-2.0 OR GPL-3.0-or-later

# -*- coding: utf-8 -*-
"""Testy jednostkowe logiki tetris.py (bez curses)."""
import unittest

from tetris import (
    BOARD_WIDTH, BOARD_HEIGHT, Game, Piece, Board,
    SHAPES, ROTATIONS, kicks_for,
)


def cells_set(piece, rotation=None):
    return set(piece.cells(rotation))


class TestCollision(unittest.TestCase):
    def setUp(self):
        self.board = Board()

    def test_fresh_board_has_no_collision(self):
        piece = Piece("O", x=4, y=0)
        self.assertFalse(self.board.collides(piece))

    def test_left_wall(self):
        piece = Piece("O", x=0, y=0)
        self.assertTrue(self.board.collides(piece, dx=-1))

    def test_right_wall(self):
        piece = Piece("O", x=BOARD_WIDTH - 2, y=0)
        self.assertTrue(self.board.collides(piece, dx=1))

    def test_floor(self):
        piece = Piece("O", x=0, y=BOARD_HEIGHT - 2)
        self.assertTrue(self.board.collides(piece, dy=1))

    def test_locked_cells(self):
        self.board.grid[BOARD_HEIGHT - 1][5] = "T"
        piece = Piece("O", x=4, y=BOARD_HEIGHT - 2)
        # O zajmuje kolumny 4-5; kolumna 5 na dnie jest zajęta
        self.assertTrue(self.board.collides(piece))
        piece2 = Piece("O", x=6, y=BOARD_HEIGHT - 2)
        self.assertFalse(self.board.collides(piece2))

    def test_above_board_is_allowed(self):
        piece = Piece("O", x=4, y=-2)  # nad planszą brak kolizji
        self.assertFalse(self.board.collides(piece))

    def test_rotation_collision_with_locked_cells(self):
        self.board.grid[2][5] = "J"
        piece = Piece("T", x=4, y=0)
        self.assertFalse(self.board.collides(piece))              # orientacja 0 OK
        self.assertTrue(self.board.collides(piece, rotation=1))   # po obrocie CW koliduje


class TestRotation(unittest.TestCase):
    def test_all_seven_pieces_have_four_states(self):
        for name in SHAPES:
            self.assertEqual(len(ROTATIONS[name]), 4)

    def test_rotation_preserves_cell_count(self):
        for name in SHAPES:
            for r in range(4):
                self.assertEqual(len(ROTATIONS[name][r]), 4, name)

    def test_T_rotate_cw(self):
        piece = Piece("T", x=3, y=3)
        game = Game(seed=0)
        game.board = Board()
        game.piece = piece
        self.assertTrue(game.rotate(1))
        self.assertEqual(piece.rotation, 1)
        self.assertEqual(cells_set(piece), {(4, 3), (4, 4), (5, 4), (4, 5)})

    def test_O_rotation_is_identity(self):
        piece = Piece("O", x=4, y=5)
        before = cells_set(piece)
        game = Game(seed=0)
        game.board = Board()
        game.piece = piece
        self.assertTrue(game.rotate(1))
        self.assertEqual(piece.rotation, 1)
        self.assertEqual(cells_set(piece), before)

    def test_wall_kick_at_floor(self):
        # T przy podłodze: zwykły obrót CW wystaje poza dno, kick ratuje sytuację.
        game = Game(seed=0)
        game.board = Board()
        piece = Piece("T", x=3, y=BOARD_HEIGHT - 2)
        game.piece = piece
        # pozycja startowa jest ważna
        self.assertFalse(game.board.collides(piece))
        # naiwny obrót koliduje z podłogą...
        self.assertTrue(game.board.collides(piece, rotation=1))
        # ...ale rotate() stosuje kick i się udaje
        self.assertTrue(game.rotate(1))
        self.assertFalse(game.board.collides(piece))
        self.assertNotEqual((piece.x, piece.y), (3, BOARD_HEIGHT - 2))

    def test_rotation_fails_when_no_kick_fits(self):
        # Pionowy I w studni szerokości 1 — obrót do poziomu nie zmieści się
        # nawet z żadnym kickiem.
        game = Game(seed=0)
        game.board = Board()
        for y in range(16, 20):
            for x in range(BOARD_WIDTH):
                if x != 5:
                    game.board.grid[y][x] = "J"
        piece = Piece("I", x=3, y=16, rotation=1)  # pion w kolumnie 5
        game.piece = piece
        self.assertFalse(game.board.collides(piece))
        self.assertFalse(game.rotate(1))
        self.assertEqual((piece.x, piece.y, piece.rotation), (3, 16, 1))

    def test_kick_tables_exist_for_all_transitions(self):
        adjacent = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 3), (1, 0), (2, 1), (3, 2)]
        for name in ("J", "L", "S", "T", "Z", "I"):
            for start, target in adjacent:
                self.assertTrue(kicks_for(name, start, target))


class TestLineClearing(unittest.TestCase):
    def make_game(self):
        game = Game(seed=42)
        game.board = Board()
        game.piece = Piece("T", x=4, y=0)
        return game

    def test_full_rows_detected(self):
        game = self.make_game()
        for x in range(BOARD_WIDTH):
            game.board.grid[19][x] = "J"
        self.assertEqual(game.board.full_rows(), [19])

    def test_no_full_rows(self):
        game = self.make_game()
        for x in range(BOARD_WIDTH - 1):
            game.board.grid[19][x] = "J"
        self.assertEqual(game.board.full_rows(), [])

    def test_clear_single_line_scores_and_counts(self):
        game = self.make_game()
        for x in range(BOARD_WIDTH):
            game.board.grid[19][x] = "J"
        cleared = game.clear_lines()
        self.assertEqual(cleared, 1)
        self.assertEqual(game.lines, 1)
        self.assertEqual(game.score, 100)
        self.assertEqual(game.level, 1)
        self.assertTrue(all(c is None for c in game.board.grid[19]))

    def test_clear_moves_upper_rows_down(self):
        game = self.make_game()
        for x in range(BOARD_WIDTH):
            game.board.grid[19][x] = "J"
        game.board.grid[18][0] = "L"
        game.clear_lines()
        self.assertEqual(game.board.grid[19][0], "L")
        self.assertIsNone(game.board.grid[18][0])

    def test_clear_two_lines(self):
        game = self.make_game()
        for y in (18, 19):
            for x in range(BOARD_WIDTH):
                game.board.grid[y][x] = "J"
        cleared = game.clear_lines()
        self.assertEqual(cleared, 2)
        self.assertEqual(game.score, 300)

    def test_level_up_after_ten_lines(self):
        game = self.make_game()
        game.lines = 9
        game.level = 1
        for x in range(BOARD_WIDTH):
            game.board.grid[19][x] = "J"
        game.clear_lines()
        self.assertEqual(game.lines, 10)
        self.assertEqual(game.level, 2)

    def test_lock_piece_clears_completed_row(self):
        game = Game(seed=1)
        game.board = Board()
        # Ostatni wiersz pełny oprócz kolumny 9 — pionowy I (rot 1) domyka go.
        for x in range(BOARD_WIDTH - 1):
            game.board.grid[19][x] = "J"
        piece = Piece("I", x=7, y=16, rotation=1)  # komórki: (9,16..19)
        game.piece = piece
        game.lock_piece()
        self.assertEqual(game.lines, 1)
        self.assertEqual(game.score, 100)  # lock bez punktów za drop
        # wiersz wyczyszczony; 3 komórki I nad nim przesunęły się w dół
        remaining = [c for row in game.board.grid for c in row if c == "I"]
        self.assertEqual(len(remaining), 3)


class TestGameFlow(unittest.TestCase):
    def test_seven_bag_gives_all_pieces(self):
        game = Game(seed=7)
        drawn = set()
        for _ in range(7):
            game.spawn()
            drawn.add(game.piece.name)
        self.assertEqual(drawn, set(SHAPES))

    def test_gravity_tick_locks_piece(self):
        game = Game(seed=3)
        game.board = Board()
        game.piece = Piece("O", x=4, y=BOARD_HEIGHT - 2)
        game.tick()  # nie może spaść -> lock + spawn nowego
        self.assertEqual(game.board.grid[BOARD_HEIGHT - 1][4], "O")
        self.assertEqual(game.board.grid[BOARD_HEIGHT - 1][5], "O")
        self.assertIsNotNone(game.piece)

    def test_hard_drop_score_and_lock(self):
        game = Game(seed=3)
        game.board = Board()
        game.piece = Piece("O", x=4, y=0)
        game.hard_drop()
        # odległość spadania: (H-2) - 0 = 18 -> 36 pkt, + lock
        self.assertEqual(game.score, 36)
        self.assertEqual(game.board.grid[BOARD_HEIGHT - 1][4], "O")

    def test_soft_drop_scores_one_point(self):
        game = Game(seed=3)
        game.board = Board()
        game.piece = Piece("O", x=4, y=0)
        start = game.score
        self.assertTrue(game.soft_drop())
        self.assertEqual(game.score, start + 1)
        self.assertEqual(game.piece.y, 1)

    def test_game_over_on_blocked_spawn(self):
        game = Game(seed=5)
        # zapełniamy górny obszar spawnu
        for x in range(BOARD_WIDTH):
            game.board.grid[0][x] = "J"
            game.board.grid[1][x] = "J"
        game.spawn()
        self.assertTrue(game.game_over)

    def test_move_left_right(self):
        game = Game(seed=9)
        game.board = Board()
        game.piece = Piece("O", x=4, y=0)
        self.assertTrue(game.move(-1, 0))
        self.assertEqual(game.piece.x, 3)
        self.assertTrue(game.move(1, 0))
        self.assertFalse(game.move(-99, 0))


if __name__ == "__main__":
    unittest.main()
