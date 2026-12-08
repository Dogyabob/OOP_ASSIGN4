from __future__ import annotations
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING
import pygame
if TYPE_CHECKING:
    from game import Game

class Entity(ABC):
    """화면 위에 존재하는 모든 것.
    
        약속
        - pos: 픽셀 좌표 (pygame.Vector2, 객체의 중심)
        - alive: False로 바꾸면 Game이 프레임 끝에 목록에서 제거한다. 직접 리스트에서 remove 하지 않는다.
        - update(dt, game): dt는 초 단위(배속은 Game이 이미 곱해서 넘김)
        """
    def __init__(self):
        self.pos = pygame.Vector2(0, 0)
        self.alive = True
    @abstractmethod
    def update(self, dt: float, game: Game) -> None:
        """프레임 마다 갱신"""
        pass

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        """프레임 마다 그리기"""
        pass