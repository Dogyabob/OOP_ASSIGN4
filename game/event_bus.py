""""
발행:  game.event_bus.publish(EventType.ENEMY_KILLED, enemy=self)
구독:  event_bus.subscribe(EventType.ENEMY_KILLED, player.on_enemy_killed)
      → 콜백은 publish에 넘긴 키워드 인자를 그대로 받는다. 예) def on_enemy_killed(self, enemy): ...

| 이벤트          | 발행      | 넘기는 값                      | 구독 → 하는 일                              |
|-----------------|-----------|--------------------------------|---------------------------------------------|
| ENEMY_KILLED    | Enemy     | enemy                          | Game(무임승차 20%), Player(골드 +reward)    |
| ENEMY_ESCAPED   | Enemy     | enemy                          | Player(목숨 −1)                             |
| TOWERS_STUNNED  | Reels     | pos, radius, duration          | Game(반경 안 타워 stun, 커피 50% 감소)      |
| BREAK_TIME      | Professor | duration                       | Game(모든 타워 pause, 커피 무관)            |
| BOSS_ESCAPED    | Professor | enemy                          | Game(즉시 패배)                             |
"""

from game.enums import EventType

class EventBus:
    def __init__(self):
        self.listeners = {event: [] for event in EventType}

    def subscribe(self, event: EventType, callback):
        self.listeners[event].append(callback)

    def publish(self, event: EventType, **data):
        for callback in self.listeners[event]:
            callback(**data)