from config import START_GOLD, START_LIVES

class Player:
    """플레이어 정보를 관리하는 클래스"""
    def __init__(self):
        self.gold = START_GOLD
        self.lives = START_LIVES

    def spend(self, amount) -> bool:
        if self.gold >= amount:
            self.gold -= amount
            return True
        return False
    
    def earn(self, amount) -> None:
        self.gold += amount

    def lose_life(self) -> None:
        if self.lives > 0:
            self.lives -= 1

    def on_enemy_killed(self, enemy) -> None:
        self.earn(enemy.reward)

    def on_enemy_escaped(self, enemy) -> None:
        self.lose_life()