from __future__ import annotations

from abc import abstractmethod

import pygame

from config import (COLOR_RANGE, MAX_TOWER_LEVEL, SELL_RATIO, TOWER_STATS,
                    UPGRADE_COST_RATIO, UPGRADE_DAMAGE_BONUS)
from game.entity import Entity
from game.projectiles import Projectile, SplashProjectile
from game.status_effects import SlowEffect
from game.targeting import ClosestTarget, FirstTarget, StrongestTarget
from resources import load_image


class Tower(Entity):
    """모든 타워의 부모. 설치/업그레이드/판매, 스턴과 쉬는시간 정지"""
    stats_key = ""
    color = (200, 200, 200)

    def __init__(self, cell, pos):
        super().__init__()
        stats = TOWER_STATS[self.stats_key]
        self.name = stats["name"]
        self.cost = stats["cost"]
        self.range = stats["range"]
        self.cell = cell
        self.pos = pygame.Vector2(pos)
        self.level = 1
        self.invested = self.cost  #구매 + 업그레이드에 쓴 골드
        self.stun_reduction = 0.0  #커피 범위 안이면 0.5
        self.stun_timer = 0.0  #릴스 스턴
        self.pause_timer = 0.0  #교수님 쉬는시간

    @property
    def disabled(self) -> bool:
        return self.stun_timer > 0 or self.pause_timer > 0

    def update(self, dt: float, game) -> None:
        self.stun_timer = max(0.0, self.stun_timer - dt)
        self.pause_timer = max(0.0, self.pause_timer - dt)

    def draw(self, surface: pygame.Surface) -> None:
        center = (round(self.pos.x), round(self.pos.y))
        image = load_image(f"{self.stats_key}.png", (42, 42))
        if image:
            surface.blit(image, image.get_rect(center=center))
            if self.disabled:
                shade = pygame.Surface((42, 42), pygame.SRCALPHA)
                pygame.draw.circle(shade, (90, 90, 90, 150), (21, 21), 21)
                surface.blit(shade, shade.get_rect(center=center))
        else:
            color = (130, 130, 130) if self.disabled else self.color
            pygame.draw.circle(surface, color, center, 18)
        for i in range(self.level):
            pygame.draw.circle(surface, (255, 255, 255), (center[0] - 8 + i * 8, center[1] + 12), 3)

    def draw_range(self, surface: pygame.Surface) -> None:
        center = (round(self.pos.x), round(self.pos.y))
        pygame.draw.circle(surface, COLOR_RANGE, center, self.range, 2)

    def in_range(self, other) -> bool:
        return self.pos.distance_to(other.pos) <= self.range

    def can_upgrade(self) -> bool:
        return self.level < MAX_TOWER_LEVEL

    def upgrade_cost(self) -> int:
        return int(self.cost * UPGRADE_COST_RATIO)

    def upgrade(self) -> None:
        """골드 확인과 차감은 Game이 하고, 여기서는 레벨만 올림"""
        self.invested += self.upgrade_cost()
        self.level += 1

    def sell_value(self) -> int:
        return int(self.invested * SELL_RATIO)

    def stun(self, duration: float) -> None:
        self.stun_timer = max(self.stun_timer, duration * (1 - self.stun_reduction))

    def pause(self, duration: float) -> None:
        #쉬는시간은 커피 효과 없음
        self.pause_timer = max(self.pause_timer, duration)

    def reset_buff(self) -> None:
        self.stun_reduction = 0.0

    def receive_buff(self, speed_bonus: float, stun_reduction: float) -> None:
        self.stun_reduction = max(self.stun_reduction, stun_reduction)


class AttackTower(Tower):
    targetings = [FirstTarget, ClosestTarget, StrongestTarget]

    def __init__(self, cell, pos):
        super().__init__(cell, pos)
        stats = TOWER_STATS[self.stats_key]
        self.base_damage = stats["damage"]
        self.damage = self.base_damage
        self.cooldown = stats["cooldown"]
        self.speed_bonus = 0.0
        self.targeting = FirstTarget()
        self.reload = 0.0  #다음 공격까지 남은 시간

    def update(self, dt: float, game) -> None:
        super().update(dt, game)
        if self.disabled:
            return
        self.reload -= dt * (1 + self.speed_bonus)
        if self.reload > 0:
            return
        target = self.find_target(game.enemies)
        if target:
            self.attack(target, game)
            self.reload = self.cooldown

    def find_target(self, enemies):
        return self.targeting.select(self, enemies)

    def cycle_targeting(self) -> None:
        i = self.targetings.index(type(self.targeting))
        self.targeting = self.targetings[(i + 1) % len(self.targetings)]()

    def upgrade(self) -> None:
        super().upgrade()
        self.damage = int(self.base_damage * (1 + UPGRADE_DAMAGE_BONUS * (self.level - 1)))

    def reset_buff(self) -> None:
        super().reset_buff()
        self.speed_bonus = 0.0

    def receive_buff(self, speed_bonus: float, stun_reduction: float) -> None:
        super().receive_buff(speed_bonus, stun_reduction)
        self.speed_bonus = max(self.speed_bonus, speed_bonus)

    @abstractmethod
    def attack(self, target, game) -> None:
        """공격 방식은 타워마다 다름"""


class Student(AttackTower):
    """학생: 단일 공격"""
    stats_key = "student"
    color = (70, 130, 220)

    def attack(self, target, game) -> None:
        game.projectiles.append(Projectile(self.pos, target, self.damage))


class CampusCat(AttackTower):
    """중냥이: 맞은 적 감속"""
    stats_key = "campus_cat"
    color = (240, 190, 70)

    def attack(self, target, game) -> None:
        stats = TOWER_STATS[self.stats_key]
        slow = SlowEffect(stats["slow_ratio"], stats["slow_duration"])
        game.projectiles.append(Projectile(self.pos, target, self.damage, slow))


class Cafeteria(AttackTower):
    """학식: 범위 피해"""
    stats_key = "cafeteria"
    color = (220, 90, 80)

    def attack(self, target, game) -> None:
        radius = TOWER_STATS[self.stats_key]["splash_radius"]
        game.projectiles.append(SplashProjectile(self.pos, target, self.damage, radius))


class SupportTower(Tower):
    @abstractmethod
    def apply_buff(self, towers) -> None:
        """범위 안 타워에 버프 주기"""


class Coffee(SupportTower):
    """커피: 범위 안 타워 공속 증가, 릴스 스턴 감소"""
    stats_key = "coffee"
    color = (130, 85, 50)

    def __init__(self, cell, pos):
        super().__init__(cell, pos)
        stats = TOWER_STATS[self.stats_key]
        self.speed_by_level = stats["speed_bonus_by_level"]
        self.buff_stun = stats["stun_reduction"]

    @property
    def buff_speed(self) -> float:
        return self.speed_by_level[self.level - 1]

    def apply_buff(self, towers) -> None:
        if self.disabled:
            return
        for tower in towers:
            if tower is not self and self.in_range(tower):
                tower.receive_buff(self.buff_speed, self.buff_stun)


def update_buffs(towers) -> None:
    """Game.update()에서 타워 update 전에 매 프레임 호출"""
    for tower in towers:
        tower.reset_buff()
    for tower in towers:
        if isinstance(tower, SupportTower):
            tower.apply_buff(towers)


TOWER_CLASSES = [Student, CampusCat, Cafeteria, Coffee]