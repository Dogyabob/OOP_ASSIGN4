from enum import Enum, auto

class EventType(Enum):
    """게임에서 발생할 수 있는 이벤트 타입"""
    ENEMY_KILLED = auto()
    ENEMY_ESCAPED = auto()
    TOWERS_STUNNED = auto()
    BREAK_TIME = auto()
    BOSS_ESCAPED = auto()

class GameState(Enum):
    """게임의 상태"""
    MENU = auto()
    BUILD = auto()
    WAVE = auto()
    WIN = auto()
    LOSE = auto()