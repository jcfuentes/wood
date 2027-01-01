"""Parts, and how they are laid out on the boards you buy. All sizes are in millimetres."""

from typing import NamedTuple

from common.cutting_order import first_then_longest
from common.guide_common import fmt


class Part(NamedTuple):
    """One piece of wood with square ends, cut to a length."""
    id: str                                      # such as S1.2; written on the piece
    code: str                                    # such as S; parts with one code are the same kind of part
    length: float


def pack(pieces, room, kerf):
    """Lay pieces on as few boards as the first-fit rule finds, longest piece first.

    pieces: anything with a length. room: mm of a board that can be used. One saw cut (kerf) is
    counted between two pieces, and none after the last one. Every piece must fit on an empty board.
    """
    boards = []
    for piece in sorted(pieces, key=lambda piece: -piece.length):
        for board in boards:
            if sum(other.length for other in board) + kerf * len(board) + piece.length <= room + 1e-9:
                board.append(piece)
                break
        else:
            boards.append([piece])
    return boards


class BoardPlan:
    """The parts of a design on boards of one length: boards is a list of lists of parts.

    cut_first: a length whose parts lie at the start of their boards, to be cut before the longest ones.
    """

    def __init__(self, parts, stock, kerf, trim, cut_first=None):
        self.stock, self.kerf, self.trim = stock, kerf, trim
        self.start = trim + kerf if trim else 0.0          # lost at the start of each board: the end trim and its cut
        room = stock - self.start
        longest = max(part.length for part in parts)
        if longest > room + 1e-9:
            after = f", which leaves {fmt(room)} mm after the end trim" if trim else ""
            raise ValueError(f"longest piece ({fmt(longest)} mm) is longer than the stock board ({fmt(stock)} mm{after})")
        self.cut_first = cut_first
        order = first_then_longest(cut_first)
        self.boards = [sorted(board, key=lambda part: order(part.length)) for board in pack(parts, room, kerf)]

    def free(self, board):
        """mm left at the end of a board."""
        return self.stock - self.start - sum(part.length for part in board) - self.kerf * (len(board) - 1)

    def board_pieces(self):
        """The (part ID, length) pairs on each board, in cutting order."""
        return [[(part.id, part.length) for part in board] for board in self.boards]


def cut_list(parts, names):
    """Rows (code, name, length, quantity, IDs), in the order of names, which is {code: name}.

    A code whose parts have different lengths gets a row for each length.
    """
    unknown = {part.code for part in parts} - set(names)
    if unknown:
        raise ValueError(f"no name for the parts with code {', '.join(sorted(unknown))}")
    rows = []
    for code, name in names.items():
        lengths = {}
        for part in parts:
            if part.code == code:
                lengths.setdefault(round(part.length, 2), []).append(part)
        for same in lengths.values():
            ids = f"{same[0].id} ... {same[-1].id}" if len(same) > 1 else same[0].id
            rows.append((code, name, same[0].length, len(same), ids))
    return rows
