"""Check which three or four distinct bonus windows can all be perfectly covered.

Numbers 0..15 name original cell contents. A three-of-a-kind uses token 16
and its merge uses token 17. Distinct possible bonus ranks have distinct
tokens, because every projected board has minimum occupancy 15.
"""
from itertools import combinations, permutations


def neighbours(cell):
    return [i for i in range(16) if abs(i // 4 - cell // 4) + abs(i % 4 - cell % 4) == 1]


def strips(row, col):
    vertical = [[i for i in (s - 4, s, s + 4) if 0 <= i < 16] for s in (4 * row, 4 * row + 3)]
    horizontal = [[s + i for i in (col - 1, col, col + 1) if 0 <= i < 4] for s in (0, 12)]
    return vertical + horizontal


def triple_template(copies):
    outcomes = []
    for direction in range(4):
        board = [16 if i in copies else i for i in range(16)]
        entry = None
        for lane in range(4):
            line = [4 * lane + j if direction < 2 else lane + 4 * j for j in range(4)]
            if direction % 2:
                line.reverse()
            for source, target in zip(line[1:], line):
                tile, old = board[source], board[target]
                if tile is not None and (old is None or tile == old == 16):
                    board[source], board[target] = None, tile if old is None else 17
                    assert entry in (None, line[-1])
                    entry = line[-1]
        ids = [] if entry is None else [board[cell] for cell in neighbours(entry)]
        outcomes.append(ids if len(set(ids)) == 3 else [])
    return outcomes


def assign(contacts, windows, ranks, tokens):
    if not windows:
        return True
    for order in permutations(range(windows[0], windows[0] + 3)):
        new = dict(zip(contacts[0], order))
        if all(ranks.get(token, rank) == rank and tokens.get(rank, token) == token for token, rank in new.items()):
            if assign(contacts[1:], windows[1:], ranks | new, tokens | {rank: token for token, rank in new.items()}):
                return True
    return False


def feasible(templates, windows):
    for shape in templates:
        for choices in permutations(shape, len(windows)):
            if all(len(c) == 3 for c in choices) and assign(choices, windows, {}, {}):
                return True
    return False


if __name__ == "__main__":
    templates = [strips(r, c) for r in range(4) for c in range(4)]
    templates += [triple_template(p) for p in combinations(range(16), 3)]
    triples = [list(w) for w in combinations(range(6), 3) if feasible(templates, w)]
    assert not any(feasible(templates, w) for w in combinations(range(6), 4))
    expected = [[0, 1, 4], [0, 1, 5], [0, 2, 5], [0, 3, 4], [0, 3, 5], [0, 4, 5], [1, 2, 5], [1, 4, 5]]
    assert triples == expected
    print("Checked 16 edge-strip and 560 three-of-a-kind templates. Allowed triples:", triples)
