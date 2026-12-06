"""게임 전체 관리: 메인 루프, 상태, 객체 목록, 설치·업그레이드·판매, 이벤트 처리. [담당: 김도현]

개발용 단축키 (UI가 완성되기 전 테스트용)
  1~4: 타워 선택(학생/중냥이/학식/커피) → 맵 클릭으로 설치     ESC: 선택 해제
  맵의 타워 클릭: 선택 → U: 업그레이드, S: 판매, T: 타겟 변경
  SPACE: 웨이브 시작   TAB: 배속 x1/x2   F1: 데모 모드(골드 9999)   R: 다시 하기
"""
from __future__ import annotations

import random

import pygame

import config
from game.enemies import Enemy, Freeloader
from game.enums import EventType, GameState
from game.event_bus import EventBus
from game.map import Map
from game.player import Player
from game.projectiles import Projectile
from game.towers import TOWER_CLASSES, AttackTower, Tower, update_buffs
from game.wave import WaveManager
from resources import get_font
from ui.panels import HUD, ShopPanel, TowerInfoPanel, UIPanel


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(config.TITLE)
        self.screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.restart()

    # ================= 시작 / 다시 하기 =================
    def restart(self) -> None:
        """모든 상태를 처음으로 되돌린다 (R 키, 결과 화면의 다시 하기)."""
        self.state = GameState.BUILD
        self.time_scale = config.TIME_SCALES[0]
        self.map = Map()
        self.player = Player()
        self.wave_manager = WaveManager()
        self.event_bus = EventBus()
        self.panels: list[UIPanel] = [HUD(self), ShopPanel(self), TowerInfoPanel(self)]
        self.enemies: list[Enemy] = []
        self.towers: list[Tower] = []
        self.projectiles: list[Projectile] = []

        bus = self.event_bus
        bus.subscribe(EventType.ENEMY_KILLED, self.player.on_enemy_killed)
        bus.subscribe(EventType.ENEMY_KILLED, self.on_enemy_killed)
        bus.subscribe(EventType.ENEMY_ESCAPED, self.player.on_enemy_escaped)
        bus.subscribe(EventType.TOWERS_STUNNED, self.on_towers_stunned)
        bus.subscribe(EventType.BREAK_TIME, self.on_break_time)
        bus.subscribe(EventType.BOSS_ESCAPED, self.on_boss_escaped)

    # ================= 메인 루프 =================
    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(config.FPS) / 1000.0
            for event in pygame.event.get():
                self.handle_input(event)
            self.update(dt)
            self.draw()
            pygame.display.flip()
        pygame.quit()

    def update(self, dt: float) -> None:
        if self.state not in (GameState.BUILD, GameState.WAVE):
            return
        dt *= self.time_scale                       # 배속은 여기서만 곱한다

        if self.state == GameState.WAVE:
            self.wave_manager.update(dt, self)
        update_buffs(self.towers)                   # 커피 버프: 매 프레임 초기화 후 다시 적용
        # 업데이트 중 적·투사체가 새로 추가될 수 있어서 복사본으로 돈다
        for group in (self.towers, self.enemies, self.projectiles):
            for obj in group[:]:
                if obj.alive:
                    obj.update(dt, self)

        # 삭제는 프레임 끝에 한꺼번에 (각자는 alive = False만)
        self.enemies = [e for e in self.enemies if e.alive]
        self.towers = [t for t in self.towers if t.alive]
        self.projectiles = [p for p in self.projectiles if p.alive]
        info = self.panels[2]
        if info.tower is not None and not info.tower.alive:
            info.tower = None

        self.check_end()

    def check_end(self) -> None:
        if self.player.lives <= 0:
            self.state = GameState.LOSE
        elif self.state == GameState.WAVE and self.wave_manager.is_cleared(self):
            if self.wave_manager.has_next_wave():
                self.player.earn(config.WAVE_CLEAR_BONUS)
                self.state = GameState.BUILD
            else:
                self.state = GameState.WIN

    # ================= 타워 설치 / 업그레이드 / 판매 =================
    def place_tower(self, tower_cls: type[Tower], cell) -> None:
        if not self.map.can_build(cell) or self._tower_at(cell) is not None:
            return
        if self.player.spend(config.TOWER_STATS[tower_cls.stats_key]["cost"]):
            self.towers.append(tower_cls(cell, self.map.cell_to_pos(cell)))

    def upgrade_tower(self, tower: Tower) -> None:
        if tower.can_upgrade() and self.player.spend(tower.upgrade_cost()):
            tower.upgrade()

    def sell_tower(self, tower: Tower) -> None:
        self.player.earn(tower.sell_value())
        tower.alive = False

    def _tower_at(self, cell) -> Tower | None:
        return next((t for t in self.towers if t.alive and t.cell == cell), None)

    # ================= 적 추가 (WaveManager, Homework가 호출) =================
    def spawn_enemy(self, enemy: Enemy) -> None:
        self.enemies.append(enemy)

    # ================= EventBus 구독 =================
    def on_enemy_killed(self, enemy: Enemy) -> None:
        """20% 확률로 그 자리에서 무임승차 빌런 등장 (무임승차 처치 시 제외)."""
        if not isinstance(enemy, Freeloader) and random.random() < config.FREELOADER_CHANCE:
            freeloader = Freeloader(self.map.path)
            freeloader.continue_from(enemy)
            self.spawn_enemy(freeloader)

    def on_towers_stunned(self, pos, radius: float, duration: float) -> None:
        for tower in self.towers:
            if tower.pos.distance_to(pos) <= radius:
                tower.stun(duration)

    def on_break_time(self, duration: float) -> None:
        for tower in self.towers:
            tower.pause(duration)

    def on_boss_escaped(self, enemy: Enemy) -> None:
        self.state = GameState.LOSE

    # ================= 입력 =================
    def handle_input(self, event: pygame.event.Event) -> None:
        _, shop, info = self.panels
        if event.type == pygame.QUIT:
            self.running = False

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if any(panel.handle_click(event.pos) for panel in self.panels):
                return
            x, y = event.pos
            col, row = x // config.CELL_SIZE, (y - config.MAP_TOP) // config.CELL_SIZE
            if not (0 <= col < config.GRID_COLS and 0 <= row < config.GRID_ROWS):
                return
            if shop.selected_cls is not None:
                self.place_tower(shop.selected_cls, (col, row))
            else:
                info.tower = self._tower_at((col, row))

        elif event.type == pygame.KEYDOWN:
            key = event.key
            if pygame.K_1 <= key <= pygame.K_4:
                shop.selected_cls = TOWER_CLASSES[key - pygame.K_1]
                info.tower = None
            elif key == pygame.K_ESCAPE:
                shop.selected_cls = None
                info.tower = None
            elif key == pygame.K_SPACE:
                if self.state == GameState.BUILD and self.wave_manager.has_next_wave():
                    self.wave_manager.start_next_wave()
                    self.state = GameState.WAVE
            elif key == pygame.K_TAB:
                scales = config.TIME_SCALES
                self.time_scale = scales[(scales.index(self.time_scale) + 1) % len(scales)]
            elif key == pygame.K_F1:
                self.player.gold = config.DEMO_GOLD
            elif key == pygame.K_r:
                self.restart()
            elif info.tower is not None:
                if key == pygame.K_u:
                    self.upgrade_tower(info.tower)
                elif key == pygame.K_s:
                    self.sell_tower(info.tower)
                    info.tower = None
                elif key == pygame.K_t and isinstance(info.tower, AttackTower):
                    info.tower.cycle_targeting()

    # ================= 그리기 =================
    def draw(self) -> None:
        self.screen.fill(config.COLOR_BG)
        self.map.draw(self.screen)
        for group in (self.towers, self.enemies, self.projectiles):
            for obj in group:
                obj.draw(self.screen)
        info = self.panels[2]
        if info.tower is not None:
            info.tower.draw_range(self.screen)
        for panel in self.panels:
            panel.draw(self.screen)

        # TODO(오윤주): HUD·결과 화면이 완성되면 아래 임시 표시 삭제
        selected = self.panels[1].selected_cls
        wm = self.wave_manager
        text = (f"[임시] {self.state.name}  웨이브 {wm.current_index + 1}/{len(wm.waves)}"
                f"  골드 {self.player.gold}  목숨 {self.player.lives}  x{self.time_scale}"
                f"  선택 {selected.__name__ if selected else '-'}  적 {len(self.enemies)}")
        self.screen.blit(get_font(16).render(text, True, config.COLOR_TEXT), (10, 10))
