from __future__ import annotations

from config import WAVES
from game.enemies import ENEMY_CLASSES


class Wave:
    """웨이브 하나"""

    def __init__(self, entries: list[tuple[str, int]], interval: float, 
                 boss : str | None = None, boss_delay: float = 0.0):
        self.entries = entries          #[("homework", 4), ("exam", 2)]
        self.interval = interval        #등장 간격(초)
        self.boss = boss                #보스 키 (없으면 None)
        self.boss_delay = boss_delay    #일반 적 다 나온 뒤 보스까지 대기(초)

    def spawn_order(self) -> list[str]:
        """[("homework", 2), ("exam", 1)] -> ["homework", "homework", "exam"]"""
        order = []
        for key, count in self.entries:
            order += [key] * count
        return order



class WaveManager:
    """웨이브 순서와 몹 보낼 시간 관리"""

    def __init__(self):
        self.waves = [Wave(**data) for data in WAVES]
        self.current_index = -1     #지금 웨이브 번호(시작 전엔 -1)
        self.spawn_timer = 0.0      #다음 적까지 남은 시간(초)
        self.queue = []             #대기 중인 적
        self.boss_timer = None      #보스 등장까지 남은 시간. 대기 or None


    def has_next_wave(self) -> bool:
        return self.current_index + 1 < len(self.waves)

    
    def start_next_wave(self) -> None:
        self.current_index += 1
        wave = self.waves[self.current_index]
        self.queue = wave.spawn_order()
        self.spawn_timer = 0.0      #첫 적은 바로
        self.boss_timer = None


    def update(self, dt: float, game) -> None:
        if self.current_index < 0:  #아직 시작 전
            return
        wave = self.waves[self.current_index]
        if self.queue:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                key = self.queue.pop(0)      #맨 앞 적 꺼내기
                game.spawn_enemy(ENEMY_CLASSES[key](game.map.path))
                self.spawn_timer += wave.interval
                if not self.queue and wave.boss:
                    self.boss_timer = wave.boss_delay
        elif self.boss_timer is not None:
            self.boss_timer -= dt
            if self.boss_timer <= 0:
                game.spawn_enemy(ENEMY_CLASSES[wave.boss](game.map.path))
                self.boss_timer = None
        
    def is_cleared(self, game) -> bool:
        """적 다 나옴 + 살아 있는 적X"""
        if self.queue or self.boss_timer is not None:
            return False
        return not any(e.alive for e in game.enemies)