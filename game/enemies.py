from __future__ import annotations

import random

import pygame

from config import (BREAK_DURATION, BREAK_WARNING_TIME, ENEMY_STATS, HOMEWORK_SPLIT_COUNT, PROFESSOR_FIRST_SKILL_DELAY, PROFESSOR_SKILL_COOLDOWN, REELS_STUN_DURATION, REELS_STUN_RADIUS)
from game.entity import Entity
from game.enums import EventType
from resources import load_image

class Enemy(Entity):
    """모든 적의 부모 클래스"""
    stats_key = ""          #자식 클래스가 config.ENEMY 로 덮을 예정
    color = (200, 200, 200) #사진이 없을 때 그릴 도형 색
    radius = 12             #그림 반지름 (사진은 지름 크기로 그림)

    def __init__(self, path: list[pygame.Vector2]):
        super().__init__()
        stats = ENEMY_STATS[self.stats_key]
        self.name = stats["name"]
        self.max_hp = stats["hp"]
        self.hp = self.max_hp
        self.base_speed = stats["speed"]    
        self.speed = self.base_speed        #현재 속도
        self.reward = stats["reward"]
        self.path = path                    #꺾이는 지점 목록
        self.pos = pygame.Vector2(path[0])  #위치
        self.path_index = 1                 #다음에 갈 꺾임 지점 번호(0이 출발)
        self.progress = 0.0                 #걸어온 거리. 타워의 선두 판단에 필요
        self.effects = []
        self.image_name = f"{self.stats_key}.png"   #assets/images/ 안의 사진 파일 이름

    def update(self, dt: float, game) -> None:
        if not self.alive:          #죽은 적은 행동X
            return
        self.update_effects(dt)      #상태효과 시간 줄이기
        arrived = self.move(dt)
        if arrived:
            self.alive = False
            self.on_escape(game)


    def move(self, dt: float) -> bool:
        """길을 따라 speed * dt 만큼 이동. 마지막 지점에 도착하면 true"""
        remaining = self.speed * dt
        while remaining > 0 and self.path_index < len(self.path):
            target = self.path[self.path_index]     #다음 꺾임 지점
            distance = self.pos.distance_to(target)
            if distance <= remaining:               #
                self.pos = pygame.Vector2(target)
                self.progress += distance
                remaining -= distance
                self.path_index += 1
            else:
                direction = (target - self.pos).normalize()
                self.pos += direction * remaining
                self.progress += remaining
                remaining = 0
        return self.path_index >= len(self.path)
    

    def draw(self, surface: pygame.Surface) -> None:
        """사진(없으면 원) + 머리 위 체력바"""
        center = (round(self.pos.x), round(self.pos.y))
        size = self.radius * 2
        image = load_image(self.image_name, (size, size))
        if image is not None:
            surface.blit(image, image.get_rect(center=center))
        else:
            pygame.draw.circle(surface, self.color, center, self.radius)
        bar_width = self.radius * 2
        left = center[0] - self.radius
        top = center[1] - self.radius - 7
        pygame.draw.rect(surface, (60, 60, 60), (left, top, bar_width, 4))
        pygame.draw.rect(surface, (80, 200, 90), (left, top, bar_width * self.hp / self.max_hp, 4))


    def on_escape(self, game) -> None:
        """310관 도착 (교수님은 이 매서드 덮어씀)"""
        game.event_bus.publish(EventType.ENEMY_ESCAPED, enemy=self)


    def take_damage(self, amount: float, game):
        if not self.alive:
            return
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False;
            game.event_bus.publish(EventType.ENEMY_KILLED, enemy=self)
            self.on_death(game)


    def on_death(self, game):
        """처치 시 특수능력. 없는게 디폴트 (Homework, Reels 가 덮어씀)"""
        pass


    def continue_from(self, other):
        """other이 죽은 자리에서 이어 출발(작은 과제, 무임승차 빌런용)"""
        self.pos = pygame.Vector2(other.pos)
        self.path_index = other.path_index
        self.progress = other.progress


    def apply_effect(self, effect):
        for old in self.effects:
            if type(old) is type(effect):
                old.duration = effect.duration
                return
        self.effects.append(effect)
        effect.apply(self)


    def update_effects(self, dt):
        for effect in self.effects[:]:
            effect.duration -= dt
            if effect.duration <= 0:
                effect.expire(self)
                self.effects.remove(effect)
            


class Homework(Enemy):
    """과제: 죽으면 작은 과제 2개로 분열"""
    stats_key = "homework"
    color = (245, 245, 245)
    radius = 16

    def on_death(self, game):
        split_gap = 20
        for i in range(HOMEWORK_SPLIT_COUNT):
            mini = MiniHomework(self.path)
            mini.continue_from(self)
            mini.move(i * split_gap / mini.speed)  #미니과제끼리 간격 두기
            game.spawn_enemy(mini)


class MiniHomework(Enemy):
    """작은 과제"""
    stats_key = "mini_homework"
    color = (225, 225, 225)
    radius = 12


class Exam(Enemy):
    """시험: 느리고 튼튼함. 중간고사/기말고사 사진 중 하나로 랜덤 등장"""
    stats_key = "exam"
    color = (90, 90, 200)
    radius = 20
    image_names = ["exam.png", "exam_final.png"]   #중간고사, 기말고사

    def __init__(self, path):
        super().__init__(path)
        self.image_name = random.choice(self.image_names)   #생성할 때 한 번만 고름 (draw에서 고르면 매 프레임 바뀜)


class Reels(Enemy):
    """릴스: 죽으면 주변 타워 스턴"""
    stats_key = "reels"
    color = (230, 80, 160)
    radius = 15

    def __init__(self, path):
        super().__init__(path)
        self.stun_radius = REELS_STUN_RADIUS

    def on_death(self, game) -> None:
        game.event_bus.publish(EventType.TOWERS_STUNNED,
                               pos=pygame.Vector2(self.pos),
                               radius=self.stun_radius,
                               duration=REELS_STUN_DURATION)

    
class Freeloader(Enemy):
    stats_key = "freeloader"
    color = (120, 120, 120)
    radius = 14


class Professor(Enemy):
    """교수님 (보스): 10초마다 쉬는시간(모든 타워 정지3초).
    310관 도착 시 바로 패배"""
    stats_key = "professor"
    color = (40, 40, 40)
    radius = 26

    def __init__(self, path: list[pygame.Vector2]):
        super().__init__(path)
        self.skill_cooldown = PROFESSOR_SKILL_COOLDOWN  #쉬는시간 간격
        self.skill_timer = PROFESSOR_FIRST_SKILL_DELAY  #다음 쉬는시간까지 남은 시간
        self.warning = False                            #True 면 UI 가 쉬는시간 예고

    def update(self, dt: float, game) -> None:
        super().update(dt, game)
        if not self.alive:
            self.warning = False
            return
        self.skill_timer -= dt
        self.warning = 0 < self.skill_timer <= BREAK_WARNING_TIME   #쉬는 시간 직전 1초
        if self.skill_timer <= 0:
            self.break_time(game)
            self.skill_timer += self.skill_cooldown

    def break_time(self, game) -> None:
        game.event_bus.publish(EventType.BREAK_TIME, duration=BREAK_DURATION)


    def on_escape(self, game) -> None:
        """부모 메서드 덮어씀. BOSS_ESCAPED를 부르기 위해"""
        game.event_bus.publish(EventType.BOSS_ESCAPED, enemy=self)


ENEMY_CLASSES = {
    "homework": Homework,
    "mini_homework": MiniHomework,
    "exam": Exam,
    "reels": Reels,
    "freeloader": Freeloader,
    "professor": Professor,
}