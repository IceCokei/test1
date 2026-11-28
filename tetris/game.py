"""Pure falling-block rules, independent of any display system."""

import random

BOARD_W = 10
BOARD_H = 20
PIECES = ("I", "O", "T", "S", "Z", "J", "L")
RUNNING, PAUSED, GAME_OVER = "running", "paused", "game_over"
SPAWN_POS = (3, 0)
SCORE_TABLE = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}

SHAPES: dict[str, tuple[tuple[tuple[int, int], ...], ...]] = {
    "I": (
        ((0, 1), (1, 1), (2, 1), (3, 1)),
        ((2, 0), (2, 1), (2, 2), (2, 3)),
        ((0, 2), (1, 2), (2, 2), (3, 2)),
        ((1, 0), (1, 1), (1, 2), (1, 3)),
    ),
    "O": (
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (2, 1)),
    ),
    "T": (
        ((1, 0), (0, 1), (1, 1), (2, 1)),
        ((1, 0), (1, 1), (2, 1), (1, 2)),
        ((0, 1), (1, 1), (2, 1), (1, 2)),
        ((1, 0), (0, 1), (1, 1), (1, 2)),
    ),
    "S": (
        ((1, 0), (2, 0), (0, 1), (1, 1)),
        ((1, 0), (1, 1), (2, 1), (2, 2)),
        ((1, 1), (2, 1), (0, 2), (1, 2)),
        ((0, 0), (0, 1), (1, 1), (1, 2)),
    ),
    "Z": (
        ((0, 0), (1, 0), (1, 1), (2, 1)),
        ((2, 0), (1, 1), (2, 1), (1, 2)),
        ((0, 1), (1, 1), (1, 2), (2, 2)),
        ((1, 0), (0, 1), (1, 1), (0, 2)),
    ),
    "J": (
        ((0, 0), (0, 1), (1, 1), (2, 1)),
        ((1, 0), (2, 0), (1, 1), (1, 2)),
        ((0, 1), (1, 1), (2, 1), (2, 2)),
        ((1, 0), (1, 1), (0, 2), (1, 2)),
    ),
    "L": (
        ((2, 0), (0, 1), (1, 1), (2, 1)),
        ((1, 0), (1, 1), (1, 2), (2, 2)),
        ((0, 1), (1, 1), (2, 1), (0, 2)),
        ((0, 0), (1, 0), (1, 1), (1, 2)),
    ),
}

# A warm mineral palette, shared by the board and the next-piece preview.
SHAPE_COLORS: dict[str, str] = {
    "I": "#79b5a5",
    "O": "#dab979",
    "T": "#b9a0c9",
    "S": "#a7b978",
    "Z": "#d98d84",
    "J": "#87a4c6",
    "L": "#d6a078",
}


class Game:
    def __init__(self):
        self.rng = random.Random()
        self.reset()

    def cells(self, piece: str, rot: int, pos: tuple[int, int]) -> list[tuple[int, int]]:
        origin_x, origin_y = pos
        return [(origin_x + x, origin_y + y) for x, y in SHAPES[piece][rot]]

    def current_cells(self) -> list[tuple[int, int]]:
        if self.current is None or self.pos is None:
            return []
        return self.cells(*self.current, self.pos)

    def collides(self, piece: str, rot: int, pos: tuple[int, int]) -> bool:
        return any(
            x < 0 or x >= BOARD_W or y >= BOARD_H
            or (y >= 0 and self.board[y][x] is not None)
            for x, y in self.cells(piece, rot, pos)
        )

    def spawn(self) -> bool:
        piece = self.next_piece
        self.next_piece = self.rng.choice(PIECES)
        if self.collides(piece, 0, SPAWN_POS):
            self.state = GAME_OVER
            self.current = None
            self.pos = None
            return False
        self.current = (piece, 0)
        self.pos = SPAWN_POS
        return True

    def move(self, dx: int) -> bool:
        if self.state != RUNNING or self.current is None or self.pos is None:
            return False
        target = (self.pos[0] + dx, self.pos[1])
        if self.collides(*self.current, target):
            return False
        self.pos = target
        return True

    def rotate(self) -> bool:
        if self.state != RUNNING or self.current is None or self.pos is None:
            return False
        piece, rotation = self.current
        target_rotation = (rotation + 1) % 4
        if self.collides(piece, target_rotation, self.pos):
            return False
        self.current = (piece, target_rotation)
        return True

    def soft_drop(self) -> bool:
        if self.state != RUNNING or self.current is None or self.pos is None:
            return False
        target = (self.pos[0], self.pos[1] + 1)
        if self.collides(*self.current, target):
            return False
        self.pos = target
        return True

    def hard_drop(self) -> int:
        if self.state != RUNNING or self.current is None:
            return 0
        distance = 0
        while self.soft_drop():
            distance += 1
        self.lock()
        return distance

    def tick(self) -> None:
        if self.state != RUNNING:
            return
        if not self.soft_drop():
            self.lock()

    def lock(self) -> None:
        if self.state != RUNNING or self.current is None:
            return
        occupied = self.current_cells()
        if any(y < 0 for _, y in occupied):
            self.state = GAME_OVER
            self.current = None
            self.pos = None
            return
        piece = self.current[0]
        for x, y in occupied:
            self.board[y][x] = piece
        cleared = self.clear_lines()
        self.score += SCORE_TABLE[cleared]
        self.lines += cleared
        self.spawn()

    def clear_lines(self) -> int:
        remaining = [row for row in self.board if any(cell is None for cell in row)]
        cleared = BOARD_H - len(remaining)
        self.board = [[None] * BOARD_W for _ in range(cleared)] + remaining
        return cleared

    def toggle_pause(self) -> None:
        if self.state == RUNNING:
            self.state = PAUSED
        elif self.state == PAUSED:
            self.state = RUNNING

    def reset(self) -> None:
        self.board: list[list[str | None]] = [[None] * BOARD_W for _ in range(BOARD_H)]
        self.score = 0
        self.lines = 0
        self.state = RUNNING
        self.current: tuple[str, int] | None = None
        self.pos: tuple[int, int] | None = None
        self.next_piece = self.rng.choice(PIECES)
        self.spawn()
