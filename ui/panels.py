"""화면 UI: 상단 바(HUD), 하단 구매 패널(ShopPanel), 타워 정보창(TowerInfoPanel). [담당: 오윤주]

약속
- 패널은 게임 상태를 읽어서 그리기만 하고, 골드 차감·타워 생성 같은 규칙은 Game 메서드를 호출해서 맡긴다.
- handle_click(pos)가 True를 돌려주면 그 클릭은 패널이 처리한 것 → Game은 맵 클릭으로 넘기지 않는다.
- 글꼴·이미지는 resources.py만 사용한다.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import pygame

import config
from game.enemies import Freeloader, Homework, Professor
from game.enums import EventType, GameState
from game.status_effects import SlowEffect
from game.towers import TOWER_CLASSES, AttackTower, Coffee
from resources import get_font, load_image

# ---------------- UI 전용 색 / 배치 ----------------
COLOR_BUTTON = (85, 90, 110)
COLOR_BUTTON_HOVER = (105, 112, 138)
COLOR_BUTTON_DISABLED = (70, 70, 80)
COLOR_BUTTON_SELECTED = (70, 150, 95)
COLOR_BUTTON_START = (200, 90, 80)
COLOR_TEXT_DIM = (150, 150, 160)
COLOR_GOLD = (250, 205, 70)
COLOR_HEART = (235, 80, 95)
COLOR_INFO_BG = (35, 40, 55)
COLOR_WARNING = (230, 60, 60)
COLOR_STUN = (190, 120, 255)
COLOR_SLOW = (90, 170, 255)
COLOR_BUFF = (255, 170, 90)
PADDING = 10

# 타워 설명 (하단 버튼에 마우스를 올리면 맵 왼쪽 위에 표시)
def tower_description(key: str) -> str:
    s = config.TOWER_STATS[key]
    if key == "student":
        return "단일 공격"
    if key == "campus_cat":
        return f"맞은 적 {s['slow_duration']:g}초간 {int(s['slow_ratio'] * 100)}% 감속"
    if key == "cafeteria":
        return f"반경 {s['splash_radius']} 범위 피해"
    if key == "coffee":
        bonus = " / ".join(f"{int(b * 100)}%" for b in s["speed_bonus_by_level"])
        return f"범위 안 타워 공속 +{bonus} (Lv별), 릴스 스턴 -{int(s['stun_reduction'] * 100)}%"
    return ""


class FloatingText:
    """잠깐 떠올랐다 사라지는 글자 (스킬 발동·효과 표시용). 배속과 상관없이 실제 시간 기준."""
    LIFETIME = 1000   # ms
    RISE = 28         # px

    def __init__(self, text: str, pos, color, size: int = 16):
        self.text = text
        self.pos = pygame.Vector2(pos)
        self.color = color
        self.size = size
        self.born = pygame.time.get_ticks()

    @property
    def done(self) -> bool:
        return pygame.time.get_ticks() - self.born >= self.LIFETIME

    def draw(self, surface: pygame.Surface) -> None:
        t = (pygame.time.get_ticks() - self.born) / self.LIFETIME
        label = get_font(self.size).render(self.text, True, self.color)
        label.set_alpha(int(255 * (1 - t)))
        outline = get_font(self.size).render(self.text, True, (20, 20, 30))
        outline.set_alpha(int(200 * (1 - t)))
        center = (self.pos.x, self.pos.y - self.RISE * t)
        surface.blit(outline, outline.get_rect(center=(center[0] + 1, center[1] + 1)))
        surface.blit(label, label.get_rect(center=center))


class Button:
    """사각형 버튼 하나. 위치·글자·활성 여부만 들고 있고, 누르면 할 일은 패널이 정한다."""

    def __init__(self, rect: pygame.Rect, text: str = "", enabled: bool = True,
                 color: tuple = COLOR_BUTTON, font_size: int = 16):
        self.rect = rect
        self.text = text
        self.enabled = enabled
        self.color = color
        self.font_size = font_size

    def is_clicked(self, pos) -> bool:
        return self.enabled and self.rect.collidepoint(pos)

    def draw(self, surface: pygame.Surface) -> None:
        if not self.enabled:
            color = COLOR_BUTTON_DISABLED
        elif self.rect.collidepoint(pygame.mouse.get_pos()) and self.color == COLOR_BUTTON:
            color = COLOR_BUTTON_HOVER
        else:
            color = self.color
        pygame.draw.rect(surface, color, self.rect, border_radius=6)
        text_color = config.COLOR_TEXT if self.enabled else COLOR_TEXT_DIM
        label = get_font(self.font_size).render(self.text, True, text_color)
        surface.blit(label, label.get_rect(center=self.rect.center))


class UIPanel(ABC):
    def __init__(self, game, rect: pygame.Rect):
        self.game = game
        self.rect = rect

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None: ...

    @abstractmethod
    def handle_click(self, pos) -> bool:
        """클릭을 처리했으면 True (맵으로 전달 안 함)."""


# =====================================================================
class HUD(UIPanel):
    """상단 바: 웨이브, 남은 적, 골드, 목숨, 배속 버튼 / 보스 체력바 / 쉬는시간 예고 / 결과 화면"""

    def __init__(self, game):
        super().__init__(game, pygame.Rect(0, 0, config.SCREEN_WIDTH, config.TOP_BAR_HEIGHT))
        self.speed_button = Button(pygame.Rect(self.rect.right - 70, 6, 60, 28), font_size=16)
        w, h = 200, 50
        self.restart_button = Button(
            pygame.Rect((config.SCREEN_WIDTH - w) // 2, config.SCREEN_HEIGHT // 2 + 40, w, h),
            "다시 하기", color=COLOR_BUTTON_SELECTED, font_size=22)
        self.texts: list[FloatingText] = []
        self.seen: set[int] = set()        # 이미 "등장!" 표시한 적 (무임승차·교수님)

        # Observer: 게임 이벤트를 구독해서 스킬 발동을 글자로 보여준다 (게임 규칙은 건드리지 않음)
        bus = game.event_bus
        bus.subscribe(EventType.ENEMY_KILLED, self.on_enemy_killed)
        bus.subscribe(EventType.ENEMY_ESCAPED, self.on_enemy_escaped)
        bus.subscribe(EventType.TOWERS_STUNNED, self.on_towers_stunned)
        bus.subscribe(EventType.BREAK_TIME, self.on_break_time)

    # ---------------- 이벤트 → 글자 ----------------
    def popup(self, text: str, pos, color, size: int = 16) -> None:
        self.texts.append(FloatingText(text, pos, color, size))

    def on_enemy_killed(self, enemy) -> None:
        if enemy.reward > 0:
            self.popup(f"+{enemy.reward}G", enemy.pos + (0, -24), COLOR_GOLD, 14)
        if isinstance(enemy, Homework):
            self.popup("분열!", enemy.pos, config.COLOR_TEXT, 18)

    def on_enemy_escaped(self, enemy) -> None:
        self.popup("목숨 -1", self.game.map.cell_to_pos(config.GOAL_CELL) + (0, -20), COLOR_HEART, 18)

    def on_towers_stunned(self, pos, radius: float, duration: float) -> None:
        self.popup("릴스 스턴!", pos, COLOR_STUN, 20)

    def on_break_time(self, duration: float) -> None:
        boss = self._boss()
        if boss is not None:
            self.popup("쉬는시간 발동!", boss.pos + (0, -24), COLOR_WARNING, 18)

    def _check_new_enemies(self) -> None:
        """무임승차 빌런·교수님이 새로 나타나면 '등장!' 표시"""
        for e in self.game.enemies:
            if id(e) in self.seen or not isinstance(e, (Freeloader, Professor)):
                continue
            self.seen.add(id(e))
            if isinstance(e, Professor):
                self.popup("교수님 등장!", e.pos + (0, 30), COLOR_WARNING, 22)
            else:
                self.popup("무임승차!", e.pos, (200, 200, 200), 15)

    def _draw_status_labels(self, surface) -> None:
        """지금 걸려 있는 효과를 타워·적 머리 위에 작게 표시"""
        small = get_font(12)
        for t in self.game.towers:
            if t.pause_timer > 0:
                text, color = "정지", COLOR_WARNING
            elif t.stun_timer > 0:
                text, color = "스턴", COLOR_STUN
            elif getattr(t, "speed_bonus", 0) > 0:
                text, color = "공속↑", COLOR_BUFF
            else:
                continue
            label = small.render(text, True, color)
            surface.blit(label, label.get_rect(center=(t.pos.x, t.pos.y - 26)))
        for e in self.game.enemies:
            if any(isinstance(fx, SlowEffect) for fx in e.effects):
                label = small.render("감속", True, COLOR_SLOW)
                surface.blit(label, label.get_rect(center=(e.pos.x, e.pos.y - e.radius - 14)))

    @property
    def game_over(self) -> bool:
        return self.game.state in (GameState.WIN, GameState.LOSE)

    def _remaining_enemies(self) -> int:
        wm = self.game.wave_manager
        boss_waiting = 1 if wm.boss_timer is not None else 0
        return len(wm.queue) + boss_waiting + sum(e.alive for e in self.game.enemies)

    def _boss(self) -> Professor | None:
        return next((e for e in self.game.enemies if isinstance(e, Professor) and e.alive), None)

    # ---------------- 그리기 ----------------
    def draw(self, surface) -> None:
        game = self.game
        if not self.game_over:
            self._check_new_enemies()
            self._draw_status_labels(surface)
        self.texts = [t for t in self.texts if not t.done]
        for text in self.texts:
            text.draw(surface)

        pygame.draw.rect(surface, config.COLOR_TOP_BAR, self.rect)
        font = get_font(18)
        y = self.rect.centery

        # 웨이브 / 남은 적
        wm = game.wave_manager
        wave_no = max(wm.current_index + 1, 0)
        self._blit_left(surface, font, f"웨이브 {wave_no}/{len(wm.waves)}", PADDING, y)
        self._blit_left(surface, font, f"남은 적 {self._remaining_enemies()}", 130, y)

        boss = self._boss()
        if boss is not None:
            self._draw_boss_bar(surface, boss)
        else:
            # 골드 / 목숨
            pygame.draw.circle(surface, COLOR_GOLD, (262, y), 8)
            self._blit_left(surface, font, f"{game.player.gold}", 276, y, COLOR_GOLD)
            for i in range(config.START_LIVES):
                self._draw_heart(surface, (370 + i * 22, y), filled=i < game.player.lives)

        # 배속 버튼
        self.speed_button.text = f"x{game.time_scale}"
        self.speed_button.color = COLOR_BUTTON_SELECTED if game.time_scale > 1 else COLOR_BUTTON
        self.speed_button.draw(surface)

        if boss is not None and boss.warning:
            self._draw_banner(surface, "쉬는시간!", COLOR_WARNING)
        if self.game_over:
            self._draw_result(surface)

    def _draw_boss_bar(self, surface, boss: Professor) -> None:
        """교수님 등장 중에는 가운데에 보스 체력바 (골드·목숨은 오른쪽으로 좁혀서 표시)"""
        font = get_font(16)
        y = self.rect.centery
        bar = pygame.Rect(240, y - 8, 230, 16)
        pygame.draw.rect(surface, (70, 30, 35), bar, border_radius=4)
        fill = bar.copy()
        fill.width = int(bar.width * boss.hp / boss.max_hp)
        pygame.draw.rect(surface, COLOR_WARNING, fill, border_radius=4)
        label = font.render(f"{boss.name} {int(boss.hp)}/{boss.max_hp}", True, config.COLOR_TEXT)
        surface.blit(label, label.get_rect(center=bar.center))
        # 골드 / 목숨 (짧게)
        self._blit_left(surface, font, f"골드 {self.game.player.gold}", 485, y, COLOR_GOLD)
        self._draw_heart(surface, (600, y), filled=True)
        self._blit_left(surface, font, f"{self.game.player.lives}", 614, y)

    @staticmethod
    def _blit_left(surface, font, text, x, center_y, color=config.COLOR_TEXT) -> None:
        label = font.render(text, True, color)
        surface.blit(label, label.get_rect(midleft=(x, center_y)))

    @staticmethod
    def _draw_heart(surface, center, filled: bool) -> None:
        x, y = center
        color = COLOR_HEART if filled else (90, 90, 100)
        pygame.draw.circle(surface, color, (x - 4, y - 3), 5)
        pygame.draw.circle(surface, color, (x + 4, y - 3), 5)
        pygame.draw.polygon(surface, color, [(x - 9, y - 1), (x + 9, y - 1), (x, y + 9)])

    @staticmethod
    def _draw_banner(surface, text: str, color) -> None:
        font = get_font(40)
        label = font.render(text, True, config.COLOR_TEXT)
        box = label.get_rect(center=(config.SCREEN_WIDTH // 2, config.MAP_TOP + 60)).inflate(40, 16)
        pygame.draw.rect(surface, color, box, border_radius=10)
        surface.blit(label, label.get_rect(center=box.center))

    def _draw_result(self, surface) -> None:
        dim = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 160))
        surface.blit(dim, (0, 0))
        win = self.game.state == GameState.WIN
        title = "종강!" if win else "F 학점..."
        sub = "310관을 끝까지 지켜냈다!" if win else "310관이 함락됐다. 9학기 확정"
        cx, cy = config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2
        t = get_font(56).render(title, True, COLOR_GOLD if win else COLOR_WARNING)
        surface.blit(t, t.get_rect(center=(cx, cy - 60)))
        s = get_font(22).render(sub, True, config.COLOR_TEXT)
        surface.blit(s, s.get_rect(center=(cx, cy)))
        self.restart_button.draw(surface)

    # ---------------- 클릭 ----------------
    def handle_click(self, pos) -> bool:
        if self.game_over:
            if self.restart_button.is_clicked(pos):
                self.game.restart()
            return True                     # 결과 화면에서는 맵 클릭 막기
        if self.speed_button.is_clicked(pos):
            scales = config.TIME_SCALES
            self.game.time_scale = scales[(scales.index(self.game.time_scale) + 1) % len(scales)]
            return True
        return self.rect.collidepoint(pos)  # 상단 바 위 클릭은 맵으로 안 넘김


# =====================================================================
class ShopPanel(UIPanel):
    """하단 패널: 타워 4종 구매 버튼 + 웨이브 시작 버튼. 선택 중이면 맵에 설치 미리보기."""

    BUTTON_W = 128
    START_W = 180

    def __init__(self, game):
        top = config.SCREEN_HEIGHT - config.BOTTOM_PANEL_HEIGHT
        super().__init__(game, pygame.Rect(0, top, config.SCREEN_WIDTH, config.BOTTOM_PANEL_HEIGHT))
        self.selected_cls: type | None = None
        h = self.rect.height - PADDING * 2
        self.tower_buttons: list[tuple[type, pygame.Rect]] = [
            (cls, pygame.Rect(PADDING + i * (self.BUTTON_W + PADDING), top + PADDING, self.BUTTON_W, h))
            for i, cls in enumerate(TOWER_CLASSES)
        ]
        self.start_button = Button(
            pygame.Rect(self.rect.right - self.START_W - PADDING, top + PADDING, self.START_W, h),
            font_size=20)

    def _can_start_wave(self) -> bool:
        return self.game.state == GameState.BUILD and self.game.wave_manager.has_next_wave()

    # ---------------- 그리기 ----------------
    def draw(self, surface) -> None:
        self._draw_preview(surface)
        pygame.draw.rect(surface, config.COLOR_PANEL, self.rect)
        for index, (cls, rect) in enumerate(self.tower_buttons):
            self._draw_tower_button(surface, index, cls, rect)

        wm = self.game.wave_manager
        if self.game.state == GameState.WAVE:
            self.start_button.text = "웨이브 진행 중"
        else:
            self.start_button.text = f"웨이브 {wm.current_index + 2} 시작"
        self.start_button.enabled = self._can_start_wave()
        self.start_button.color = COLOR_BUTTON_START
        self.start_button.draw(surface)

        if self.game.state in (GameState.WIN, GameState.LOSE):
            dim = pygame.Surface(self.rect.size, pygame.SRCALPHA)
            dim.fill((0, 0, 0, 160))
            surface.blit(dim, self.rect)
            return
        hovered = next((cls for cls, rect in self.tower_buttons
                        if rect.collidepoint(pygame.mouse.get_pos())), None)
        if hovered is not None:
            self._draw_tooltip(surface, hovered)

    def _draw_tooltip(self, surface, cls: type) -> None:
        """하단 타워 버튼에 마우스를 올리면 맵 왼쪽 위에 설명 표시"""
        s = config.TOWER_STATS[cls.stats_key]
        lines = [(f"{s['name']}  {s['cost']} G", config.COLOR_TEXT, 18)]
        if "damage" in s:
            lines.append((f"공격력 {s['damage']}  공격 간격 {s['cooldown']}s  사거리 {s['range']}", COLOR_TEXT_DIM, 14))
        else:
            lines.append((f"사거리 {s['range']}", COLOR_TEXT_DIM, 14))
        lines.append((tower_description(cls.stats_key), COLOR_GOLD, 14))
        rendered = [get_font(size).render(text, True, color) for text, color, size in lines]
        width = max(r.get_width() for r in rendered) + PADDING * 2
        height = sum(r.get_height() + 4 for r in rendered) + PADDING * 2
        box = pygame.Rect(8, config.MAP_TOP + 8, width, height)
        pygame.draw.rect(surface, COLOR_INFO_BG, box, border_radius=8)
        pygame.draw.rect(surface, cls.color, box, 2, border_radius=8)
        y = box.top + PADDING
        for r in rendered:
            surface.blit(r, (box.left + PADDING, y))
            y += r.get_height() + 4

    def _draw_tower_button(self, surface, index: int, cls: type, rect: pygame.Rect) -> None:
        stats = config.TOWER_STATS[cls.stats_key]
        affordable = self.game.player.gold >= stats["cost"]
        if cls is self.selected_cls:
            bg = COLOR_BUTTON_SELECTED
        elif rect.collidepoint(pygame.mouse.get_pos()) and affordable:
            bg = COLOR_BUTTON_HOVER
        else:
            bg = COLOR_BUTTON if affordable else COLOR_BUTTON_DISABLED
        pygame.draw.rect(surface, bg, rect, border_radius=8)

        # 아이콘: assets/images/<stats_key>.png 이 있으면 사진, 없으면 타워 색 원
        icon_center = (rect.centerx, rect.top + 30)
        image = load_image(f"{cls.stats_key}.png", (40, 40))
        if image is not None:
            surface.blit(image, image.get_rect(center=icon_center))
        else:
            pygame.draw.circle(surface, cls.color, icon_center, 18)

        text_color = config.COLOR_TEXT if affordable else COLOR_TEXT_DIM
        name = get_font(17).render(stats["name"], True, text_color)
        surface.blit(name, name.get_rect(center=(rect.centerx, rect.top + 64)))
        cost = get_font(15).render(f"{stats['cost']} G", True, COLOR_GOLD if affordable else COLOR_TEXT_DIM)
        surface.blit(cost, cost.get_rect(center=(rect.centerx, rect.top + 85)))
        key = get_font(12).render(str(index + 1), True, COLOR_TEXT_DIM)   # 단축키 표시
        surface.blit(key, (rect.left + 6, rect.top + 4))

    def _draw_preview(self, surface) -> None:
        """타워를 고른 상태에서 마우스가 맵 위에 있으면 설치 가능(초록)/불가(빨강) 칸 + 사거리 표시"""
        if self.selected_cls is None:
            return
        x, y = pygame.mouse.get_pos()
        col, row = x // config.CELL_SIZE, (y - config.MAP_TOP) // config.CELL_SIZE
        if not (0 <= col < config.GRID_COLS and 0 <= row < config.GRID_ROWS):
            return
        cell = (col, row)
        ok = (self.game.map.can_build(cell) and self.game._tower_at(cell) is None
              and self.game.player.gold >= config.TOWER_STATS[self.selected_cls.stats_key]["cost"])
        center = self.game.map.cell_to_pos(cell)
        overlay = pygame.Surface((config.CELL_SIZE, config.CELL_SIZE), pygame.SRCALPHA)
        overlay.fill((*(config.COLOR_VALID if ok else config.COLOR_INVALID), 110))
        surface.blit(overlay, overlay.get_rect(center=center))
        if ok:
            radius = config.TOWER_STATS[self.selected_cls.stats_key]["range"]
            pygame.draw.circle(surface, config.COLOR_RANGE, center, radius, 2)

    # ---------------- 클릭 ----------------
    def handle_click(self, pos) -> bool:
        if not self.rect.collidepoint(pos):
            return False
        for cls, rect in self.tower_buttons:
            if rect.collidepoint(pos):
                # 같은 버튼을 다시 누르면 선택 해제
                self.selected_cls = None if cls is self.selected_cls else cls
                self.game.panels[2].tower = None
                return True
        if self.start_button.is_clicked(pos) and self._can_start_wave():
            self.game.wave_manager.start_next_wave()
            self.game.state = GameState.WAVE
        return True                         # 패널 빈 곳 클릭도 맵으로 안 넘김


# =====================================================================
class TowerInfoPanel(UIPanel):
    """맵에서 타워를 클릭하면 그 옆에 뜨는 정보창: 레벨·능력치 + 업그레이드/판매/타겟 변경"""

    WIDTH = 190
    ROW_H = 30

    def __init__(self, game):
        super().__init__(game, pygame.Rect(0, 0, self.WIDTH, 0))
        self.tower = None   # 선택된 타워 (0..1)
        self.upgrade_button = Button(pygame.Rect(0, 0, 0, 0), font_size=15)
        self.sell_button = Button(pygame.Rect(0, 0, 0, 0), font_size=15)
        self.target_button = Button(pygame.Rect(0, 0, 0, 0), font_size=15)

    def _stat_lines(self) -> list[str]:
        t = self.tower
        lines = [f"사거리 {t.range}"]
        if isinstance(t, AttackTower):
            lines.insert(0, f"공격력 {t.damage}  공격 간격 {t.cooldown}s")
            if t.speed_bonus > 0:
                lines.append(f"커피 버프 공속 +{int(t.speed_bonus * 100)}%")
        elif isinstance(t, Coffee):
            lines.insert(0, f"주변 공속 +{int(t.buff_speed * 100)}%")
            lines.append(f"릴스 스턴 -{int(t.buff_stun * 100)}%")
        if t.pause_timer > 0:
            lines.append("쉬는시간 (정지)")
        elif t.stun_timer > 0:
            lines.append("스턴!")
        return lines

    def _layout(self) -> None:
        """선택된 타워 위치에 맞춰 정보창과 버튼 위치를 계산 (타워 오른쪽, 자리가 없으면 왼쪽)"""
        t = self.tower
        rows = 1 + len(self._stat_lines()) + (3 if isinstance(t, AttackTower) else 2)
        height = PADDING * 2 + rows * self.ROW_H
        x = int(t.pos.x) + config.CELL_SIZE // 2 + 6
        if x + self.WIDTH > config.SCREEN_WIDTH:
            x = int(t.pos.x) - config.CELL_SIZE // 2 - 6 - self.WIDTH
        map_bottom = config.MAP_TOP + config.MAP_HEIGHT
        y = min(max(int(t.pos.y) - height // 2, config.MAP_TOP + 4), map_bottom - height - 4)
        self.rect = pygame.Rect(x, y, self.WIDTH, height)

        bx, bw = x + PADDING, self.WIDTH - PADDING * 2
        by = self.rect.bottom - PADDING - self.ROW_H
        buttons = [self.sell_button, self.upgrade_button]
        if isinstance(t, AttackTower):
            buttons.insert(0, self.target_button)
        for button in buttons:      # 아래에서부터 쌓기
            button.rect = pygame.Rect(bx, by + 2, bw, self.ROW_H - 4)
            by -= self.ROW_H

    def _refresh_buttons(self) -> None:
        t = self.tower
        if t.can_upgrade():
            cost = t.upgrade_cost()
            self.upgrade_button.text = f"업그레이드 ({cost} G)"
            self.upgrade_button.enabled = self.game.player.gold >= cost
        else:
            self.upgrade_button.text = "최대 레벨"
            self.upgrade_button.enabled = False
        self.sell_button.text = f"판매 (+{t.sell_value()} G)"
        self.sell_button.color = COLOR_BUTTON_START
        if isinstance(t, AttackTower):
            self.target_button.text = f"타겟: {t.targeting.name}"

    # ---------------- 그리기 ----------------
    def draw(self, surface) -> None:
        if self.tower is None or not self.tower.alive or self.game.state in (GameState.WIN, GameState.LOSE):
            return
        self._layout()
        self._refresh_buttons()
        pygame.draw.rect(surface, COLOR_INFO_BG, self.rect, border_radius=8)
        pygame.draw.rect(surface, config.COLOR_RANGE, self.rect, 2, border_radius=8)

        x, y = self.rect.left + PADDING, self.rect.top + PADDING
        t = self.tower
        title = get_font(18).render(f"{t.name}  Lv.{t.level}/{config.MAX_TOWER_LEVEL}", True, config.COLOR_TEXT)
        surface.blit(title, (x, y + 4))
        y += self.ROW_H
        for line in self._stat_lines():
            color = COLOR_WARNING if line.endswith(("!", "(정지)")) else COLOR_TEXT_DIM
            surface.blit(get_font(14).render(line, True, color), (x, y + 6))
            y += self.ROW_H

        self.upgrade_button.draw(surface)
        self.sell_button.draw(surface)
        if isinstance(t, AttackTower):
            self.target_button.draw(surface)

    # ---------------- 클릭 ----------------
    def handle_click(self, pos) -> bool:
        if self.tower is None or not self.tower.alive:
            return False
        self._layout()
        if not self.rect.collidepoint(pos):
            return False
        self._refresh_buttons()
        if self.upgrade_button.is_clicked(pos):
            self.game.upgrade_tower(self.tower)
        elif self.sell_button.is_clicked(pos):
            self.game.sell_tower(self.tower)
            self.tower = None
        elif isinstance(self.tower, AttackTower) and self.target_button.is_clicked(pos):
            self.tower.cycle_targeting()
        return True                         # 정보창 위 클릭은 맵으로 안 넘김
