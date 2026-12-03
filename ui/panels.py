from abc import ABC, abstractmethod

import pygame


class UIPanel(ABC):
    def __init__(self, game, rect: pygame.Rect):
        self.game = game
        self.rect = rect

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None: ...

    @abstractmethod
    def handle_click(self, pos) -> bool:
        """클릭을 처리했으면 True (맵으로 전달 안 함)."""


class HUD(UIPanel):              # 상단 바: 골드, 목숨, 웨이브, 속도, 웨이브 시작
    def __init__(self, game):
        super().__init__(game, pygame.Rect(0, 0, 960, 48))

    def draw(self, surface) -> None:
        pass  # TODO

    def handle_click(self, pos) -> bool:
        return False  # TODO


class ShopPanel(UIPanel):        # 하단 구매 패널
    def __init__(self, game):
        super().__init__(game, pygame.Rect(0, 576, 960, 64))
        self.selected_cls: type | None = None

    def draw(self, surface) -> None:
        pass  # TODO

    def handle_click(self, pos) -> bool:
        return False  # TODO


class TowerInfoPanel(UIPanel):   # 타워 정보창
    def __init__(self, game):
        super().__init__(game, pygame.Rect(760, 48, 200, 528))
        self.tower = None   # 선택된 타워 (0..1)

    def draw(self, surface) -> None:
        pass  # TODO

    def handle_click(self, pos) -> bool:
        return False  # TODO
