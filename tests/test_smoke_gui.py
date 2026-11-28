import tkinter as tk
import unittest

from tetris.app import CELL, INTERVAL_MS, KEYS, TetrisApp
from tetris.game import BOARD_H, BOARD_W, GAME_OVER, PAUSED, RUNNING, Game


class GuiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()

        def _raise(exc, val, tb):
            raise val

        cls.root.report_callback_exception = _raise
        cls.game = Game()
        cls.app = TetrisApp(cls.root, cls.game)
        cls.root.update()
        cls.root.focus_force()
        cls.root.update()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        self.game.reset()
        self.game.next_piece = "T"
        self.assertTrue(self.game.spawn())
        self.app.refresh()
        self.root.focus_force()
        self.root.update()

    def press(self, keysym):
        self.root.event_generate(f"<KeyPress-{keysym}>")
        self.root.update()

    def test_window_and_board_render(self):
        self.assertTrue(self.root.winfo_viewable())
        self.assertEqual(self.app.canvas.winfo_width(), BOARD_W * CELL)
        self.assertEqual(self.app.canvas.winfo_height(), BOARD_H * CELL)
        self.assertGreater(len(self.app.canvas.find_all()), BOARD_W * BOARD_H)
        self.assertGreater(len(self.app.preview.find_all()), 0)
        # Exercise the actual timer without making other key tests timing-dependent.
        position = self.game.pos
        self.app.start()
        timer_id = self.app._after_id
        self.app.start()
        self.assertEqual(self.app._after_id, timer_id)
        self.root.after(INTERVAL_MS + 80, self.root.quit)
        try:
            self.root.mainloop()
            self.assertGreater(self.game.pos[1], position[1])
        finally:
            if self.app._after_id is not None:
                self.root.after_cancel(self.app._after_id)
                self.app._after_id = None

    def test_left_and_right_keys(self):
        position = self.game.pos
        self.press("Left")
        self.assertEqual(self.game.pos, (position[0] - 1, position[1]))
        self.press("Right")
        self.assertEqual(self.game.pos, position)

    def test_down_key_soft_drops(self):
        position = self.game.pos
        self.press("Down")
        self.assertEqual(self.game.pos, (position[0], position[1] + 1))

    def test_up_key_rotates(self):
        piece, rotation = self.game.current
        self.press("Up")
        self.assertEqual(self.game.current, (piece, (rotation + 1) % 4))

    def test_space_key_hard_drops(self):
        self.game.next_piece = "O"
        self.press("space")
        self.assertEqual(sum(cell is not None for row in self.game.board for cell in row), 4)
        self.assertEqual(self.game.current, ("O", 0))
        self.assertEqual(self.game.pos, (3, 0))

    def test_p_key_pauses(self):
        for key in ("p", "P"):
            with self.subTest(key=key):
                self.press(key)
                self.assertEqual(self.game.state, PAUSED)
                self.assertEqual(self.app.status_text.get(), "已暂停")
                position = self.game.pos
                self.press("Down")
                self.press("space")
                self.assertEqual(self.game.pos, position)
                self.press(key)
                self.assertEqual(self.game.state, RUNNING)

    def test_r_key_restarts(self):
        for key in ("r", "R"):
            with self.subTest(key=key):
                self.press("space")
                self.press("Left")
                self.assertTrue(any(cell is not None for row in self.game.board for cell in row))
                self.press(key)
                self.assertEqual((self.game.score, self.game.lines, self.game.state), (0, 0, RUNNING))
                self.assertTrue(all(cell is None for row in self.game.board for cell in row))
                self.assertEqual(self.game.pos, (3, 0))
                self.assertEqual(self.app.score_text.get(), "00000")

    def test_bindings_registered(self):
        for key in KEYS:
            with self.subTest(key=key):
                self.assertTrue(self.root.bind(f"<{key}>"))



    def test_second_game_over_also_persists(self):
        """RND-003：按 R 重开后的第二局也要存最高分。"""
        import os
        import tempfile
        import tetris.app as app_mod
        import tetris.highscore as hs

        path = os.path.join(tempfile.mkdtemp(), "best.json")
        orig_save = app_mod.save_best
        app_mod.save_best = lambda score: hs.save_best(score, path)
        try:
            self.game.score = 100
            self.game.state = GAME_OVER
            self.app.refresh()
            self.assertEqual(hs.load_best(path), 100)

            self.press("r")
            self.assertEqual(self.game.score, 0)

            self.game.score = 500
            self.game.state = GAME_OVER
            self.app.refresh()
            self.assertEqual(hs.load_best(path), 500)
        finally:
            app_mod.save_best = orig_save

if __name__ == "__main__":
    unittest.main()
