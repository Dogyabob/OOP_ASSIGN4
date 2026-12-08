from __future__ import annotations

from abc import ABC, abstractmethod


class TargetingStrategy(ABC):
    """공격 타워가 사거리 안의 적 중 누구를 칠지 고르는 방식"""
    name = ""

    def select(self, tower, enemies):
        candidates = [e for e in enemies if e.alive and tower.in_range(e)]
        if not candidates:
            return None
        return self.pick(tower, candidates)

    @abstractmethod
    def pick(self, tower, candidates):
        """후보가 1명 이상일 때 하나 고르기"""


class FirstTarget(TargetingStrategy):
    """선두: 경로를 가장 많이 간 적"""
    name = "선두"

    def pick(self, tower, candidates):
        return max(candidates, key=lambda e: e.progress)


class ClosestTarget(TargetingStrategy):
    name = "가까운 적"

    def pick(self, tower, candidates):
        return min(candidates, key=lambda e: tower.pos.distance_to(e.pos))


class StrongestTarget(TargetingStrategy):
    name = "체력 많은 적"

    def pick(self, tower, candidates):
        return max(candidates, key=lambda e: e.hp)