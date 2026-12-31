from .checkers import CheckersGame
from .chess import ChessGame
from .chinese_checkers import ChineseCheckersGame
from .connect6 import Connect6Game
from .go import GoGame
from .gomoku import GomokuGame
from .reversi import ReversiGame
from .xiangqi import XiangqiGame

CATALOG = [
    ChessGame,
    GomokuGame,
    GoGame,
    XiangqiGame,
    ReversiGame,
    CheckersGame,
    Connect6Game,
    ChineseCheckersGame,
]
