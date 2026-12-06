from __future__ import annotations

import pygame

from config import PROJECTILE_SPEED
from game.entity import Entity


class Projectile(Entity):
    """표적을 따라가서 맞으면 피해. 날아가는 중 표적이 죽으면 같이 사라짐"""
    color = (60, 60, 60)
    radius = 4

    def __init__(self, pos, target, damage, effect=None):
        super().__init__()
        self.pos = pygame.Vector2(pos)
        self.target = target
        self.damage = damage
        self.speed = PROJECTILE_SPEED
        self.effect = effect

    def update(self, dt: float, game) -> None:
        if not self.target.alive:
            self.alive = False
            return
        step = self.speed * dt
        if self.pos.distance_to(self.target.pos) <= step:
            self.pos = pygame.Vector2(self.target.pos)
            self.on_hit(game.enemies, game)
            self.alive = False
        else:
            self.pos.move_towards_ip(self.target.pos, step)

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.circle(surface, self.color, (round(self.pos.x), round(self.pos.y)), self.radius)

    def on_hit(self, enemies, game) -> None:
        self.hit(self.target, game)

    def hit(self, enemy, game) -> None:
        if self.effect:
            enemy.apply_effect(self.effect)
        enemy.take_damage(self.damage, game)


class SplashProjectile(Projectile):
    """맞은 자리 반경 안의 적 모두에게 피해"""
    color = (220, 120, 40)
    radius = 6

    def __init__(self, pos, target, damage, splash_radius):
        super().__init__(pos, target, damage)
        self.splash_radius = splash_radius

    def on_hit(self, enemies, game) -> None:
        # 과제가 죽으면 작은 과제가 목록에 추가되므로 복사본으로 돈다
        for enemy in enemies[:]:
            if enemy.alive and self.pos.distance_to(enemy.pos) <= self.splash_radius:
                self.hit(enemy, game)