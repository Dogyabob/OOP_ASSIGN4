# OOP_ASSIGN4
# 과제 4 – 중앙대 타워 디펜스 설계 & 규칙 한눈에 보기 (2026-12-03)

Python + pygame / 마감 12/8(화) 23:59 eClass (팀장 고은정 제출) / 발표 12/9(수) Class 02 Team 1
⏳ = 아직 확정 안 됨(추천안). 나머지는 확정.

---

## 1. 게임 규칙

| 구분 | 규칙 |
|---|---|
| 목숨 | 5개. 일반 적이 310관 도착 시 −1, 0이면 패배. **교수님 도착 시 즉시 패배** |
| 골드 | 시작 150, 웨이브 클리어 +30 |
| 설치 | 격자 칸(길·청룡호 제외)에만. **준비 단계·웨이브 중 모두** 설치·업그레이드·판매·타겟 변경 가능 |
| 업그레이드 | 최대 Lv.3, 비용 = 기본가의 70%, 공격 타워는 단계당 공격력 +50% |
| 커피 업그레이드 ⏳ | 공속 버프 +30% → +45% → +60%, 스턴 감소 50%는 고정 |
| 판매 | 투자액(구매+업그레이드)의 50% 환불 |
| 타겟 변경 | 공격 타워 정보창 버튼: 선두 → 가까운 적 → 체력 많은 적 (순환) |
| 웨이브 진행 | 준비 단계에서 "웨이브 시작" 버튼으로 시작. 클리어 후 다시 준비 단계 |
| 웨이브 클리어 | 예정된 적이 모두 등장했고, 화면에 남은 적(무임승차 포함)이 0 |
| 교수님 등장 | 5웨이브 일반 적이 다 나오고 **3초 뒤**. 첫 쉬는시간은 등장 **10초 후**, 이후 10초마다 |
| 쉬는시간 | 1초 예고("쉬는시간!") 후 모든 타워 3초 정지. **커피 효과 없음** |
| 릴스 스턴 | 처치 지점 반경 80 안의 타워 1.5초 스턴. 커피 범위 안이면 50% 감소 |
| 무임승차 빌런 | 적이 처치된 자리에서 20% 확률 등장 (무임승차 처치 시 제외), 처치 골드 0 |
| 과제 분열 | 죽은 자리에서 작은 과제 2개 생성 |
| 배속 | x1 / x2 전환 |
| 데모 모드 ⏳ | F1 → 골드 9999 (발표용) |
| 다시 하기 | 결과 화면에서 처음부터 다시 |

## 2. 타워

| 타워 | 클래스 | 가격 | 공격력 | 공격 간격 | 사거리 | 특수 |
|---|---|---|---|---|---|---|
| 학생 | Student | 50 | 10 | 1.0s | 120 | 단일 공격 |
| 중냥이 | CampusCat | 70 | 4 | 1.0s | 110 | 맞은 적 2초간 40% 감속 |
| 학식 | Cafeteria | 100 | 8 | 1.5s | 100 | 반경 50 범위 피해 |
| 커피 | Coffee | 80 | – | – | 100 | 범위 내 타워 공속 +30%, 릴스 스턴 −50% |

## 3. 적

| 적 | 클래스 | 체력 | 속도(px/s) | 골드 | 특수 |
|---|---|---|---|---|---|
| 과제 | Homework | 30 | 72 | 5 | 죽으면 작은 과제 2개 |
| 작은 과제 | MiniHomework | 12 | 90 | 2 | – |
| 시험 | Exam | 150 | 42 | 15 | – |
| 릴스 | Reels | 40 | 84 | 8 | 처치 시 주변 타워 스턴 |
| 무임승차 빌런 | Freeloader | 15 | 132 | 0 | 처치 지점에서 20% 등장 |
| 교수님 (보스) | Professor | 1500 | 30 | – | 쉬는시간 스킬 |

## 4. 웨이브 (예상 약 5분)

| 웨이브 | 구성 | 등장 간격 |
|---|---|---|
| 1 | 과제 6 | 1.5s |
| 2 | 과제 6, 시험 2 | 1.2s |
| 3 | 과제 6, 릴스 4, 시험 2 | 1.0s |
| 4 | 과제 8, 시험 4, 릴스 4 | 1.0s |
| 5 | 과제 6, 시험 2, 릴스 3 → 3초 후 교수님 | 1.0s |

## 5. 구현 약속 (모든 파트 공통, 확정)

| 항목 | 약속 |
|---|---|
| 화면 | 768×736, 60FPS. 상단 바 40px / 맵 768×576 / 하단 패널 120px |
| 칸 | 48px, 16열 × 12행 |
| 좌표 | `pos`는 픽셀 단위 `pygame.Vector2`. 칸 ↔ 픽셀 변환은 `Map.cell_to_pos()`만 사용 |
| 시간 | `dt`는 초 단위 float |
| update | 모든 엔티티(적·타워·투사체)는 `update(dt, game)`. game으로 적 목록·경로·event_bus 접근 |
| 배속 | `Game`이 `dt * time_scale`로 곱해서 넘김. 각 객체는 배속 신경 안 씀 |
| 삭제 | 각자 `alive = False`만 설정, 목록에서 제거는 `Game`이 프레임 끝에 일괄 처리 |
| 숫자 | 가격·체력·속도 등 모든 수치는 `config.py`에만. 다른 파일에 숫자 직접 쓰지 않기 |
| 글꼴·이미지 | 루트의 `resources.py`만 사용. 글꼴은 `get_font(size)` (한글 지원, 크기별 캐시), 이미지는 `load_image(name, size)` (`assets/images/`에서 불러옴, 없으면 `None` → 도형으로 대신 그리기). `pygame.font.Font()` 직접 호출 금지 |
| 투사체 | 날아가는 중 표적이 죽으면 투사체도 사라짐 |
| 선두 기준 | 경로를 가장 많이 진행한 적 (310관에 가장 가까운 적) |
| 효과 중복 | 감속·스턴은 쌓이지 않고 남은 시간만 갱신. 커피 여러 개 → 가장 큰 버프 하나만 |
| 사거리 | 타워 중심 ↔ 적 중심 거리(px) |
| 생성 위치 | 작은 과제·무임승차 빌런은 죽은 적의 위치·경로 진행도를 이어받아 출발 |
| 이벤트 | `EventBus` + `EventType` Enum 사용 (아래 표) |

| 이벤트 | 발행 | 구독 → 하는 일 |
|---|---|---|
| ENEMY_KILLED | Enemy | Game(무임승차 생성), Player(골드) |
| ENEMY_ESCAPED | Enemy | Player(목숨 −1) |
| TOWERS_STUNNED | Reels | Game(주변 타워 stun, 커피 50% 감소) |
| BREAK_TIME | Professor | Game(모든 타워 pause, 커피 무관) |
| BOSS_ESCAPED | Professor | Game(패배) |

## 6. 진행 방식 ⏳

| 항목 | 추천안 |
|---|---|
| 분담 | 김도현: 뼈대·통합 (`main`, `config`, `game`, `map`, `player`, `entity`, `event_bus`, 실행 파일) / 이도현: 적·웨이브 (`enemies`, `status_effects`, `wave`) + 사진 / 고은정: 타워 (`towers`, `targeting`, `projectile`) / 오윤주: UI (`ui`) |
| 코드 외 역할 | 김도현 기획 · 이도현 데모 영상 · 고은정 보고서 · 오윤주 발표 (각자 자기 파트 "구현 이슈" 3~5줄을 12/4까지 고은정에게) |
| 코드 공유 | GitHub 비공개 저장소 (Google Drive로 코드 공유 금지 — 덮어쓰기 사고) |
| 버전 | **Python 3.12 + pygame 2.6.1 고정** (pygame 설치 파일이 3.13까지만 있음 — 3.14 설치 금지) |
| 글꼴 | 나눔고딕 또는 Noto Sans KR을 `assets/`에 동봉 |
| 주석 | 한글 주석, 이름은 영어 snake_case |
| 사진 | 9장: 타워 4 + 적 4 + 교수님(칠판·강의실 사진). 먼저 도형으로 완성 후 12/5에 교체 |

## 7. 일정

| 날짜 | 할 일 |
|---|---|
| 12/3 (목) | 뼈대 코드 공유 → 각자 파트 구현 시작 |
| 12/4 (금) | 파트 구현, 저녁 1차 통합 |
| 12/5 (토) | 버그 수정·밸런스·사진 교체, 밤에 기능 동결 |
| 12/6 (일) | 데모 영상 촬영, 화면 캡처, 보고서·PPT 초안, UML 최종 갱신 |
| 12/7 (월) | 보고서·PPT 완성, 영어 대본, 리허설 |
| 12/8 (화) | 실행 파일·zip, **23:59 eClass 제출** |
| 12/9 (수) | 발표 |

---

## 부록 A. 화면 배치

- 상단 바: 웨이브, 남은 적, 골드, 목숨(하트), 배속 버튼 / 교수님 등장 시 보스 체력바
- 하단 패널: 타워 4종 구매 버튼 + 웨이브 시작 버튼
- 타워 클릭 시 정보창(레벨, 업그레이드, 판매, 타겟 변경) + 사거리 원
- 경로(정문 → 310관) 꺾임 지점 (열, 행): (13,-1) → (13,1) → (8,1) → (8,3) → (12,3) → (12,5) → (9,5) → (9,7) → (7,7) → (7,9) → (3,9) → (3,11) → (7,11) — 34칸(1632px). 행 -1은 상단 바 뒤에서 출발
- 정문 표시 칸 (13,0), 310관(도착) 칸 (7,11)
- 장식: 청룡호(6~7열, 1~2행) 설치 불가. 학생회관(8,0)·208관(8,9)·영신관(14,2)·법학관(3,8)·중앙도서관(11,6)은 글자만 (설치 가능)
- 미리보기: layout_preview_v2.png

## 부록 B. 클래스 구조 (UML/class_diagram.png, 생성 스크립트 UML/gen_class.py)

- Game: state, time_scale, map, player, wave_manager, event_bus, panels, enemies, towers, projectiles, screen, clock, running / run(), handle_input(), update(dt), draw(), place_tower(), upgrade_tower(), sell_tower(), spawn_enemy(), check_end(), restart(), _tower_at(), on_enemy_killed(enemy), on_towers_stunned(pos, radius, duration), on_break_time(duration), on_boss_escaped(enemy)
- GameState(Enum): MENU, BUILD, WAVE, WIN, LOSE
- Map: path, path_cells, buildable, decorations / can_build(), cell_to_pos(), _build_path_cells(), draw()
- Player: gold, lives / spend(), earn(), lose_life(), on_enemy_killed(), on_enemy_escaped()
- EventBus: listeners / subscribe(), publish() — EventType(Enum) 5종
- UIPanel(ABC): game, rect / draw(), handle_click()
  - HUD(상단 바 + 결과 화면): speed_button, restart_button, texts, seen / popup(), game_over, on_enemy_killed(), on_enemy_escaped(), on_towers_stunned(), on_break_time() — EventBus 구독
  - ShopPanel: selected_cls, tower_buttons, start_button / TowerInfoPanel: tower, upgrade_button, sell_button, target_button
- Button: rect, text, enabled / is_clicked(), draw() — FloatingText: text, pos, color, born / done, draw()
- Entity(ABC): pos, alive / update(dt, game), draw()
- Enemy(Entity, 추상): name, hp, max_hp, base_speed, speed, reward, path, path_index, progress, effects / update(), draw(), move(), take_damage(amount, game), on_death(), on_escape(), continue_from(), apply_effect(), update_effects()
  - Homework, MiniHomework, Exam, Freeloader, Reels(stun_radius), Professor(skill_cooldown, skill_timer, warning / break_time(), on_escape())
- Tower(Entity, 추상): name, cell, cost, invested, level, range, stun_reduction, stun_timer, pause_timer / disabled, update(), draw(), draw_range(), in_range(), can_upgrade(), upgrade_cost(), upgrade(), sell_value(), stun(), pause(), reset_buff(), receive_buff()
  - AttackTower(추상): base_damage, damage, cooldown, reload, speed_bonus, targeting / find_target(), cycle_targeting(), attack() — Student, CampusCat, Cafeteria
  - SupportTower(추상): apply_buff() — Coffee(speed_by_level, buff_stun / buff_speed)
- TargetingStrategy(ABC): select(), pick()(추상) — FirstTarget, ClosestTarget, StrongestTarget
- Projectile(Entity): target, speed, damage, effect / on_hit(enemies, game), hit() — SplashProjectile(splash_radius)
- StatusEffect(ABC): duration / apply(), expire() — SlowEffect(ratio)
- WaveManager: waves, current_index, spawn_timer, queue, boss_timer / has_next_wave(), start_next_wave(), update(), is_cleared(game) — Wave: entries, interval, boss, boss_delay / spawn_order()