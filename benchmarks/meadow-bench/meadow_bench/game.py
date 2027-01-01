"""Portable translation of the project's v38::CGame and V87 observation rules."""
from dataclasses import dataclass
from functools import lru_cache
from operator import index
from secrets import randbits

DIRECTIONS = "LRUD"
POINTS = (0, 0, 0) + tuple(3 ** (r - 2) for r in range(3, 16))
Board = tuple[int, ...]


def face(rank: int) -> int:
    return rank if rank < 3 else 3 << (rank - 3)


def score(board: Board) -> int:
    return sum(map(POINTS.__getitem__, board))


@dataclass(frozen=True, slots=True)
class View:
    """Ranks in row-major order. All fields are public or derivable from public history."""
    board: Board
    preview: tuple[int, ...]
    remaining: tuple[int, int, int]
    cycle: tuple[int, int, int]  # position, bonus seen, excluded slots
    action_mask: tuple[bool, ...]
    turns: int
    score: int

    @property
    def legal(self):
        return tuple(i for i, allowed in enumerate(self.action_mask) if allowed)


def _lines(d):
    return tuple(tuple((4 * lane + j if d < 2 else 4 * j + lane)
                       for j in (range(4) if d % 2 == 0 else range(3, -1, -1)))
                 for lane in range(4))


LINES = tuple(_lines(d) for d in range(4))


def merge(a, b):
    if not a or not b:
        return 0
    if a + b == 3:
        return 3
    return a + 1 if a == b and a >= 3 else 0


@lru_cache(maxsize=65536)
def _slide(row):
    out = list(row)
    for j in range(1, 4):
        a, b = out[j], out[j - 1]
        if not a:
            continue
        result = merge(a, b) if b else a
        if result:
            out[j - 1], out[j] = result, 0
    return tuple(out)


def _direction(action):
    d = index(action)
    if isinstance(action, bool) or not 0 <= d < 4:
        raise ValueError("action must be 0, 1, 2 or 3")
    return d


def project(board: Board, action: int) -> tuple[Board, tuple[int, ...]]:
    """A deterministic swipe before entry. Empty entry cells mean a blocked swipe."""
    out = list(board)
    cells = []
    for i, j, k, l in LINES[_direction(action)]:
        row = board[i], board[j], board[k], board[l]
        moved = _slide(row)
        if moved != row:
            out[i], out[j], out[k], out[l] = moved
            cells.append(l)
    return tuple(out), tuple(cells)


class _Rng:
    """32-bit reproducibility stream shared with training/v3/ntuple-fast.h."""
    def __init__(self, seed):
        self.state = seed & 0xffffffff

    def choose(self, n):
        self.state = (self.state * 1664525 + 1013904223) & 0xffffffff
        return (self.state * n) >> 32

    def shuffle(self, a):
        for i in range(len(a)-1, 0, -1):
            j = self.choose(i+1)
            a[i], a[j] = a[j], a[i]


class Game:
    """Core environment. Keep this instance with the referee and give policies only View."""
    def __init__(self, reward="score"):
        if reward not in ("score", "win"):
            raise ValueError("unknown reward")
        self.reward = reward
        self._over = True

    def _normal(self):
        if not self._bag:
            self._bag = [1] * 4 + [2] * 4 + [3] * 4
            self._rng.shuffle(self._bag)
            self._remaining = [4, 4, 4]
        card = self._bag.pop()
        self._remaining[card-1] -= 1
        return card

    def reset(self, seed=None):
        self._rng = _Rng(randbits(32) if seed is None else index(seed))
        self._bag = []
        initial = [self._normal() for _ in range(9)] + [0] * 7
        self._rng.shuffle(initial)
        self._turns = 0
        self._slot = None
        self._cycle = (0, 0, 0)
        self._over = False
        self._board = tuple(initial)
        self._preview = (self._normal(),)
        self._mask = self._moves()
        return self._view(), self._info()

    def _moves(self):
        return tuple(bool(project(self._board, d)[1]) for d in range(4))

    def _draw(self):
        pos, used, excluded = self._cycle
        if not pos:
            self._slot = self._rng.choose(21)
        width = max(self._board) - 6
        if width > 0 and pos == self._slot:
            # Even a single window consumes one draw in the reference engine.
            first = 4 + self._rng.choose(max(1, width-2))
            self._preview = tuple(range(first, first+min(3, width)))
            used = 1
        else:
            self._preview = (self._normal(),)
            excluded += int(width > 0)
        self._cycle = (pos+1, used, excluded) if pos < 20 else (0, 0, 0)

    def _view(self):
        return View(self._board, self._preview, tuple(self._remaining), self._cycle,
                    self._mask, self._turns, score(self._board))

    def _info(self, blocked=False):
        return {"score": score(self._board), "won": 15 in self._board,
                "max_tile": face(max(self._board)), "blocked": blocked}

    def step(self, action):
        if self._over:
            raise RuntimeError("call reset() before stepping")
        d = _direction(action)
        if not self._mask[d]:
            return self._view(), 0, False, False, self._info(True)
        before = score(self._board)
        board, cells = project(self._board, d)
        self._turns += 1
        if 15 in board:
            self._board = board
            self._mask = (False,)*4
        else:
            entry = cells[self._rng.choose(len(cells))]
            choices = self._preview
            card = choices[self._rng.choose(len(choices))] if len(choices)>1 else choices[0]
            self._board = board[:entry] + (card,) + board[entry+1:]
            self._mask = self._moves()
        self._over = not any(self._mask)
        if self._over:
            self._preview = ()
        else:
            self._draw()
        info = self._info()
        reward = info["score"] - before if self.reward == "score" else int(info["won"])
        return self._view(), reward, self._over, False, info
