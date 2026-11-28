"""Native Tk presentation; all gameplay decisions belong to Game."""

import tkinter as tk

from tetris.game import BOARD_H, BOARD_W, GAME_OVER, PAUSED, RUNNING, SHAPE_COLORS, Game
from tetris.highscore import load_best, save_best

CELL = 28
INTERVAL_MS = 500
BACKGROUND = "#172824"
PANEL = "#20332e"
EMPTY_CELL = "#1c302a"
GRID = "#293e35"
TEXT = "#f1e7d1"
MUTED = "#aabcae"
ACCENT = "#dab979"
STATUS_LABELS = {RUNNING: "进行中", PAUSED: "已暂停", GAME_OVER: "游戏结束 · Game Over"}
KEYS = ("Left", "Right", "Up", "Down", "space", "p", "P", "r", "R", "q", "Escape")


class TetrisApp:
    def __init__(self, root, game=None):
        self.root = root
        self.game = game if game is not None else Game()
        self._after_id = None
        self._closed = False
        self.best = load_best()
        self._best_saved = False
        root.title("方块下落")
        root.configure(bg=BACKGROUND)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Destroy>", self.on_destroy, add="+")

        heading = tk.Frame(root, bg=BACKGROUND)
        heading.pack(fill="x", padx=24, pady=(20, 16))
        tk.Label(heading, text="方块下落", bg=BACKGROUND, fg=TEXT,
                 font=("Helvetica", 25, "bold")).pack(anchor="w")
        tk.Label(heading, text="落下 · 排列 · 留出新的空间", bg=BACKGROUND,
                 fg=MUTED, font=("Helvetica", 11)).pack(anchor="w", pady=(5, 0))

        content = tk.Frame(root, bg=BACKGROUND)
        content.pack(padx=24, pady=(0, 20))
        self.canvas = tk.Canvas(content, width=BOARD_W * CELL, height=BOARD_H * CELL,
                                bg=EMPTY_CELL, highlightthickness=0, borderwidth=0)
        self.canvas.pack(side="left")
        self.canvas.bind("<Button-1>", lambda event: self.canvas.focus_set())

        panel = tk.Frame(content, bg=PANEL, width=210, height=BOARD_H * CELL)
        panel.pack(side="left", fill="y", padx=(18, 0))
        panel.pack_propagate(False)
        self.score_text = tk.StringVar(root)
        self.lines_text = tk.StringVar(root)
        self.best_text = tk.StringVar(root)
        self.status_text = tk.StringVar(root)
        self._label(panel, "本局分数", MUTED, 11, pady=(20, 4))
        tk.Label(panel, textvariable=self.score_text, bg=PANEL, fg=ACCENT,
                 font=("Helvetica", 32, "bold")).pack(anchor="w", padx=18)
        tk.Label(panel, textvariable=self.lines_text, bg=PANEL, fg=TEXT,
                 font=("Helvetica", 12)).pack(anchor="w", padx=18, pady=(4, 8))
        self._label(panel, "最高分", MUTED, 11)
        tk.Label(panel, textvariable=self.best_text, bg=PANEL, fg=ACCENT,
                 font=("Helvetica", 20, "bold")).pack(anchor="w", padx=18, pady=(0, 18))
        self._label(panel, "下一块", MUTED, 11)
        self.preview = tk.Canvas(panel, width=4 * CELL, height=3 * CELL,
                                 bg=PANEL, highlightthickness=0, borderwidth=0)
        self.preview.pack(anchor="w", padx=18, pady=(10, 16))
        tk.Label(panel, textvariable=self.status_text, bg=PANEL, fg=ACCENT,
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=18)
        self._label(panel, "操作", MUTED, 11, pady=(28, 10))
        self._label(panel, "←  →   左右移动\n↑         顺时针旋转\n↓         软降一格\nSpace   直接落底\nP         暂停 / 继续\nR         重新开始\nQ / Esc  退出", TEXT, 11)
        for key in KEYS:
            root.bind(f"<{key}>", self.on_key)
        self.refresh()

    @staticmethod
    def _label(parent, text, color, size, pady=0):
        tk.Label(parent, text=text, bg=PANEL, fg=color, justify="left",
                 font=("Helvetica", size)).pack(anchor="w", padx=18, pady=pady)

    @staticmethod
    def _draw_cell(canvas, x, y, color):
        left, top = x * CELL, y * CELL
        canvas.create_rectangle(left + 2, top + 2, left + CELL - 2, top + CELL - 2,
                                fill=color, outline="")
        canvas.create_line(left + 5, top + 5, left + CELL - 6, top + 5,
                           fill=TEXT, width=1)

    def refresh(self):
        if self._closed:
            return
        self.canvas.delete("all")
        for y, row in enumerate(self.game.board):
            for x, piece in enumerate(row):
                self.canvas.create_rectangle(x * CELL, y * CELL, (x + 1) * CELL,
                                             (y + 1) * CELL, fill=EMPTY_CELL, outline=GRID)
                if piece is not None:
                    self._draw_cell(self.canvas, x, y, SHAPE_COLORS[piece])
        if self.game.current is not None:
            color = SHAPE_COLORS[self.game.current[0]]
            for x, y in self.game.current_cells():
                self._draw_cell(self.canvas, x, y, color)
        self.score_text.set(f"{self.game.score:05d}")
        self.lines_text.set(f"已消除  {self.game.lines}  行")
        if self.game.state == GAME_OVER and not self._best_saved:
            self._best_saved = True
            self.best = save_best(self.game.score)
        self.best_text.set(f"{self.best:05d}")
        self.status_text.set(STATUS_LABELS[self.game.state])
        self.preview.delete("all")
        for x, y in self.game.cells(self.game.next_piece, 0, (0, 0)):
            self._draw_cell(self.preview, x, y, SHAPE_COLORS[self.game.next_piece])
        if self.game.state in (PAUSED, GAME_OVER):
            middle = BOARD_H * CELL / 2
            self.canvas.create_rectangle(10, middle - 52, BOARD_W * CELL - 10,
                                         middle + 52, fill=BACKGROUND, outline=ACCENT)
            self.canvas.create_text(BOARD_W * CELL / 2, middle - 14,
                                    text=STATUS_LABELS[self.game.state], fill=TEXT,
                                    font=("Helvetica", 17, "bold"))
            hint = "按 P 继续" if self.game.state == PAUSED else "按 R 开始新的一局"
            self.canvas.create_text(BOARD_W * CELL / 2, middle + 20, text=hint,
                                    fill=MUTED, font=("Helvetica", 12))

    def handle_key(self, keysym):
        if self._closed:
            return
        if keysym in ("q", "Escape"):
            self.close()
            return
        if keysym == "Left":
            self.game.move(-1)
        elif keysym == "Right":
            self.game.move(1)
        elif keysym == "Up":
            self.game.rotate()
        elif keysym == "Down":
            self.game.soft_drop()
        elif keysym == "space":
            self.game.hard_drop()
        elif keysym in ("p", "P"):
            self.game.toggle_pause()
        elif keysym in ("r", "R"):
            self._best_saved = False
            self.game.reset()
        self.refresh()

    def on_key(self, event):
        self.handle_key(event.keysym)
        return "break"

    def on_tick(self):
        self._after_id = None
        if self._closed:
            return
        self.game.tick()
        self.refresh()
        self._after_id = self.root.after(INTERVAL_MS, self.on_tick)

    def start(self):
        if self._closed:
            return
        self.refresh()
        if self._after_id is None:
            self._after_id = self.root.after(INTERVAL_MS, self.on_tick)

    def on_destroy(self, event):
        if event.widget == self.root:
            self._closed = True
            if self._after_id is not None:
                self.root.after_cancel(self._after_id)
                self._after_id = None

    def close(self):
        if not self._closed:
            self.root.destroy()


def main():
    root = tk.Tk()
    app = TetrisApp(root)
    app.start()
    root.mainloop()
