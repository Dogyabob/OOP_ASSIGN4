from __future__ import annotations

from abc import ABC, abstractmethod



class StatusEffect(ABC):
    """적에게 걸리는 상태 효과의 부모
    duration: 남은 시간"""


    def __init__(self, duration: float):
        self.duration = duration


    @abstractmethod
    def apply(self, enemy) -> None:
        """효과 처음 걸릴 때 적 바꿈"""


    @abstractmethod
    def expire(self, enemy) -> None:
        """효과 끝날 때 적 바꿈"""


class SlowEffect(StatusEffect):
    """감속: (ex)ratio = 0.4  => 40% 느려짐 (속도 * 60%)"""


    def __init__(self, ratio: float, duration: float):
        super().__init__(duration)
        self.ratio = ratio

    def apply(self, enemy) -> None:
        #항상 base_speed 에서 계산 (중첩X)
        enemy.speed = enemy.base_speed * (1 - self.ratio)

    def expire(self, enemy) -> None:
        enemy.speed = enemy.base_speed