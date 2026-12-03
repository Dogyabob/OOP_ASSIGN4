#-------------화면--------------
FPS = 60
TITLE = "중앙대 타워 디펜스"
TOP_BAR_HEIGHT = 40            # 상단 바 (HUD)
BOTTOM_PANEL_HEIGHT = 120      # 하단 패널 (구매 버튼)
CELL_SIZE = 48                 # 한 칸 48px
GRID_COLS = 16
GRID_ROWS = 12
MAP_TOP = TOP_BAR_HEIGHT       # 맵이 시작하는 y 좌표 (40)
MAP_HEIGHT = GRID_ROWS * CELL_SIZE 
SCREEN_WIDTH = CELL_SIZE * GRID_COLS
SCREEN_HEIGHT = CELL_SIZE * GRID_ROWS + TOP_BAR_HEIGHT + BOTTOM_PANEL_HEIGHT
#------------맵--------------
# 적 경로 꺾임 지점 (열, 행). 정문(위) → 310관(아래). 행 -1은 화면 위 바깥(상단 바 뒤)에서 출발
PATH_WAYPOINTS = [(13, -1), (13, 1), (8, 1), (8, 3), (12, 3), (12, 5), (9, 5), (9, 7), (7, 7), (7, 9), (3, 9), (3, 11), (7, 11)]
GATE_CELL = (13, 0)            # 정문 표시 칸
GOAL_CELL = (7, 11)             # 310관 (도착 지점)
POND_CELLS = [(6, 1), (7, 1), (6, 2), (7, 2)]   # 청룡호 (설치 불가)
BUILDING_LABELS = {            # 글자만 표시 (설치는 가능)
    (8, 0): "학생회관",
    (8, 9): "208관",
    (14, 2): "영신관",
    (3, 8): "법학관",
    (11, 6): "중앙도서관",
}
# ---------------- 플레이어 / 진행 ----------------
START_GOLD = 150
START_LIVES = 5
WAVE_CLEAR_BONUS = 30
DEMO_GOLD = 9999               # F1 데모 모드
TIME_SCALES = [1, 2]           # 배속 x1 / x2
# ---------------- 타워 ----------------
MAX_TOWER_LEVEL = 3
UPGRADE_COST_RATIO = 0.7       # 업그레이드 비용 = 기본 가격 × 0.7
UPGRADE_DAMAGE_BONUS = 0.5     # 단계당 공격력 +50% (기본 공격력 기준)
SELL_RATIO = 0.5               # 판매 시 투자액의 50% 환불

TOWER_STATS = {
    "student": {"name": "학생", "cost": 50, "damage": 10, "cooldown": 1.0, "range": 120},
    "campus_cat": {"name": "중냥이", "cost": 70, "damage": 4, "cooldown": 1.0, "range": 110,
                   "slow_ratio": 0.4, "slow_duration": 2.0},
    "cafeteria": {"name": "학식", "cost": 100, "damage": 8, "cooldown": 1.5, "range": 100,
                  "splash_radius": 50},
    "coffee": {"name": "커피", "cost": 80, "range": 100,
               "speed_bonus_by_level": [0.30, 0.45, 0.60],   # Lv.1/2/3 공속 버프
               "stun_reduction": 0.5},                        # 릴스 스턴 시간 −50% (쉬는시간에는 적용 안 됨)
}
PROJECTILE_SPEED = 420         # 투사체 속도 (px/초)
# ---------------- 적 ----------------
ENEMY_STATS = {
    "homework": {"name": "과제", "hp": 30, "speed": 72, "reward": 5},
    "mini_homework": {"name": "작은 과제", "hp": 12, "speed": 90, "reward": 2},
    "exam": {"name": "시험", "hp": 150, "speed": 42, "reward": 15},
    "reels": {"name": "릴스", "hp": 40, "speed": 84, "reward": 8},
    "freeloader": {"name": "무임승차 빌런", "hp": 15, "speed": 132, "reward": 0},
    "professor": {"name": "교수님", "hp": 1500, "speed": 30, "reward": 0},
}
HOMEWORK_SPLIT_COUNT = 2       # 과제가 죽으면 작은 과제 2개
REELS_STUN_RADIUS = 80
REELS_STUN_DURATION = 1.5
FREELOADER_CHANCE = 0.2        # 적 처치 시 무임승차 빌런 등장 확률
PROFESSOR_FIRST_SKILL_DELAY = 10.0   # 등장 후 첫 쉬는시간까지
PROFESSOR_SKILL_COOLDOWN = 10.0
BREAK_WARNING_TIME = 1.0       # "쉬는시간!" 예고
BREAK_DURATION = 3.0           # 모든 타워 정지 시간 (커피 무관)
# ---------------- 웨이브 ----------------
# entries: (적 키, 마리 수) / interval: 등장 간격(초) / boss: 일반 적이 다 나온 뒤 boss_delay초 후 등장
WAVES = [
    {"entries": [("homework", 6)], "interval": 1.5},
    {"entries": [("homework", 6), ("exam", 2)], "interval": 1.2},
    {"entries": [("homework", 6), ("reels", 4), ("exam", 2)], "interval": 1.0},
    {"entries": [("homework", 8), ("exam", 4), ("reels", 4)], "interval": 1.0},
    {"entries": [("homework", 6), ("exam", 2), ("reels", 3)], "interval": 1.0,
     "boss": "professor", "boss_delay": 3.0},
]
# ---------------- 색 (사진으로 바꾸기 전 임시 도형용) ----------------
COLOR_BG = (232, 238, 225)
COLOR_GRASS = (200, 222, 190)
COLOR_GRID = (180, 195, 170)
COLOR_PATH = (205, 185, 150)
COLOR_POND = (150, 200, 235)
COLOR_GATE = (90, 110, 170)
COLOR_GOAL = (220, 90, 90)
COLOR_LABEL = (120, 130, 120)
COLOR_TOP_BAR = (40, 50, 70)
COLOR_PANEL = (60, 60, 75)
COLOR_TEXT = (255, 255, 255)
COLOR_RANGE = (80, 120, 200)
COLOR_VALID = (60, 180, 90)
COLOR_INVALID = (230, 40, 40)