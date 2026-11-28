import unittest

from tetris.game import (
    BOARD_H, BOARD_W, GAME_OVER, PAUSED, PIECES, RUNNING,
    SCORE_TABLE, SHAPES, SHAPE_COLORS, Game,
)


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.spawn_piece("T")

    def spawn_piece(self, name):
        self.game.next_piece = name
        self.assertTrue(self.game.spawn())

    def fill_rows_with_gap(self, count):
        self.spawn_piece("I")
        self.assertTrue(self.game.rotate())
        gap_x = self.game.current_cells()[0][0]
        for y in range(BOARD_H - count, BOARD_H):
            self.game.board[y] = ["J" if x != gap_x else None for x in range(BOARD_W)]

    def test_seven_pieces_defined(self):
        self.assertEqual(set(PIECES), {"I", "O", "T", "S", "Z", "J", "L"})
        self.assertEqual(set(SHAPES), set(PIECES))
        self.assertEqual(set(SHAPE_COLORS), set(PIECES))
        for name, rotations in SHAPES.items():
            with self.subTest(piece=name):
                self.assertEqual(len(rotations), 4)
                for shape in rotations:
                    self.assertEqual(len(shape), 4)
                    self.assertEqual(len(set(shape)), 4)
                    self.assertTrue(all(0 <= x < 4 and 0 <= y < 4 for x, y in shape))

    def test_spawn_only_produces_valid_pieces(self):
        for _ in range(200):
            self.assertTrue(self.game.spawn())
            self.assertIn(self.game.current[0], PIECES)
            self.assertIn(self.game.next_piece, PIECES)
            self.assertEqual(self.game.pos, (3, 0))
            self.assertFalse(self.game.collides(*self.game.current, self.game.pos))

    def test_move_left_right(self):
        for distance in (-1, 1):
            before = self.game.current_cells()
            position = self.game.pos
            self.assertTrue(self.game.move(distance))
            self.assertEqual(self.game.pos, (position[0] + distance, position[1]))
            self.assertEqual(self.game.current_cells(), [(x + distance, y) for x, y in before])

    def test_move_blocked_by_wall(self):
        for direction in (-1, 1):
            for _ in range(BOARD_W):
                self.game.move(direction)
            position = self.game.pos
            cells = self.game.current_cells()
            self.assertFalse(self.game.move(direction))
            self.assertEqual(self.game.pos, position)
            self.assertEqual(self.game.current_cells(), cells)
            self.assertTrue(all(0 <= x < BOARD_W for x, _ in cells))

    def test_move_blocked_by_locked_cells(self):
        right_x, right_y = max(self.game.current_cells())
        self.game.board[right_y][right_x + 1] = "O"
        position = self.game.pos
        self.assertFalse(self.game.move(1))
        self.assertEqual(self.game.pos, position)
        self.assertEqual(self.game.board[right_y][right_x + 1], "O")

    def test_soft_drop_moves_down_and_stops_at_floor(self):
        position = self.game.pos
        self.assertTrue(self.game.soft_drop())
        self.assertEqual(self.game.pos, (position[0], position[1] + 1))
        for _ in range(BOARD_H):
            self.game.soft_drop()
        position = self.game.pos
        current = self.game.current
        self.assertEqual(max(y for _, y in self.game.current_cells()), BOARD_H - 1)
        self.assertFalse(self.game.soft_drop())
        self.assertEqual(self.game.pos, position)
        self.assertEqual(self.game.current, current)
        self.assertTrue(all(cell is None for row in self.game.board for cell in row))
        self.game.tick()
        self.assertEqual(sum(cell is not None for row in self.game.board for cell in row), 4)
        self.assertEqual(self.game.pos, (3, 0))

    def test_rotate_cycles_four_states(self):
        for piece in PIECES:
            with self.subTest(piece=piece):
                self.spawn_piece(piece)
                cells = self.game.current_cells()
                for rotation in (1, 2, 3, 0):
                    self.assertTrue(self.game.rotate())
                    self.assertEqual(self.game.current, (piece, rotation))
                self.assertEqual(self.game.current_cells(), cells)

    def test_rotate_rejected_at_wall(self):
        self.spawn_piece("I")
        self.assertTrue(self.game.rotate())
        for _ in range(BOARD_W):
            self.game.move(-1)
        self.assertEqual(min(x for x, _ in self.game.current_cells()), 0)
        before = (self.game.current, self.game.pos, self.game.current_cells())
        self.assertFalse(self.game.rotate())
        self.assertEqual((self.game.current, self.game.pos, self.game.current_cells()), before)

    def test_rotate_rejected_on_collision(self):
        target = set(self.game.cells("T", 1, self.game.pos))
        blocked_x, blocked_y = next(iter(target - set(self.game.current_cells())))
        self.game.board[blocked_y][blocked_x] = "J"
        before = (self.game.current, self.game.pos)
        self.assertFalse(self.game.rotate())
        self.assertEqual((self.game.current, self.game.pos), before)
        self.assertEqual(self.game.board[blocked_y][blocked_x], "J")

    def test_hard_drop_locks_and_spawns(self):
        self.spawn_piece("I")
        self.game.next_piece = "O"
        self.assertGreater(self.game.hard_drop(), 0)
        self.assertEqual(sum(cell is not None for row in self.game.board for cell in row), 4)
        self.assertEqual(self.game.current, ("O", 0))
        self.assertEqual(self.game.pos, (3, 0))
        self.assertEqual(self.game.score, 0)

    def test_single_line_clear_scores_100(self):
        self.spawn_piece("I")
        self.game.board[-1] = [None if 3 <= x <= 6 else "L" for x in range(BOARD_W)]
        self.game.board[-2][0] = "T"
        self.game.hard_drop()
        self.assertEqual((self.game.score, self.game.lines), (100, 1))
        self.assertEqual(self.game.board[-1][0], "T")
        self.assertTrue(all(cell is None for cell in self.game.board[0]))
        self.assertEqual(len(self.game.board), BOARD_H)

    def test_double_and_tetris_scoring(self):
        for count in (2, 3, 4):
            with self.subTest(lines=count):
                self.game.reset()
                self.fill_rows_with_gap(count)
                self.game.hard_drop()
                self.assertEqual((self.game.score, self.game.lines), (SCORE_TABLE[count], count))
        # A second clear in the same game must add to the first four-line clear.
        self.fill_rows_with_gap(2)
        self.game.hard_drop()
        self.assertEqual((self.game.score, self.game.lines), (1100, 6))

    def test_game_over_when_spawn_collides(self):
        self.game.board[0] = ["Z"] * BOARD_W
        self.game.board[1] = ["Z"] * BOARD_W
        self.assertFalse(self.game.spawn())
        self.assertEqual(self.game.state, GAME_OVER)
        self.assertIsNone(self.game.current)
        self.assertEqual(self.game.current_cells(), [])
        snapshot = [row[:] for row in self.game.board]
        self.game.tick()
        self.game.toggle_pause()
        self.assertFalse(self.game.move(1))
        self.assertFalse(self.game.rotate())
        self.assertFalse(self.game.soft_drop())
        self.assertEqual(self.game.hard_drop(), 0)
        self.assertEqual(self.game.board, snapshot)
        self.assertEqual(self.game.state, GAME_OVER)
        # The ordinary lock -> spawn path must also detect a blocked birth area.
        self.game.reset()
        self.spawn_piece("O")
        for _ in range(BOARD_H):
            self.game.soft_drop()
        self.game.next_piece = "O"
        self.game.board[0][4] = "J"
        self.game.tick()
        self.assertEqual(self.game.state, GAME_OVER)
        self.assertIsNone(self.game.current)

    def test_pause_blocks_tick_and_resumes(self):
        before = (self.game.pos, self.game.current, [row[:] for row in self.game.board])
        self.game.toggle_pause()
        self.assertEqual(self.game.state, PAUSED)
        self.game.tick()
        self.assertFalse(self.game.move(-1))
        self.assertFalse(self.game.rotate())
        self.assertFalse(self.game.soft_drop())
        self.assertEqual(self.game.hard_drop(), 0)
        self.game.lock()
        self.assertEqual((self.game.pos, self.game.current, self.game.board), before)
        self.game.toggle_pause()
        self.assertEqual(self.game.state, RUNNING)
        self.game.tick()
        self.assertEqual(self.game.pos, (before[0][0], before[0][1] + 1))

    def test_reset_fully_clears(self):
        for previous_state in (RUNNING, PAUSED, GAME_OVER):
            with self.subTest(state=previous_state):
                self.game.reset()
                self.fill_rows_with_gap(2)
                self.game.hard_drop()
                self.game.move(-1)
                self.game.rotate()
                self.game.hard_drop()
                self.assertGreater(self.game.score, 0)
                self.assertTrue(any(cell is not None for row in self.game.board for cell in row))
                self.game.state = previous_state
                self.game.reset()
                self.assertEqual((self.game.score, self.game.lines, self.game.state), (0, 0, RUNNING))
                self.assertTrue(all(cell is None for row in self.game.board for cell in row))
                self.assertEqual(len(self.game.board), BOARD_H)
                self.assertTrue(all(len(row) == BOARD_W for row in self.game.board))
                self.assertEqual(len({id(row) for row in self.game.board}), BOARD_H)
                self.assertIn(self.game.current[0], PIECES)
                self.assertIn(self.game.next_piece, PIECES)


if __name__ == "__main__":
    unittest.main()
