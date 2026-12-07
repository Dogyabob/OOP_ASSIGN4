import pygame, config
from resources import get_font

CELL = tuple[int, int]

class Map:
    def __init__(self):
        self.path_cells : set[CELL] = self._build_path_cells(config.PATH_WAYPOINTS)
        self.path : list[pygame.Vector2] = [self.cell_to_pos(c) for c in config.PATH_WAYPOINTS]
        self.decorations : dict[CELL, str] = {c : "pond" for c in config.POND_CELLS}
        self.buildable : set[CELL] = {(c, r) 
                                      for c in range(config.GRID_COLS) 
                                      for r in range(config.GRID_ROWS) 
                                      if (c,r) not in self.path_cells and (c,r) not in self.decorations}

    @staticmethod
    def cell_to_pos(cell: CELL) -> pygame.Vector2:
        return pygame.Vector2(cell[0]*config.CELL_SIZE + config.CELL_SIZE/2, cell[1]*config.CELL_SIZE + config.CELL_SIZE/2 + config.MAP_TOP)

    def can_build(self, cell: CELL) -> bool:
        return cell in self.buildable
    

    @staticmethod
    def _build_path_cells(waypoints : list[CELL]) -> set[CELL]:
        cells = set()
        for (c1, r1) , (c2, r2) in zip(waypoints, waypoints[1:]):
            for c in range(min(c1, c2), max(c1, c2) + 1):
                for r in range(min(r1, r2), max(r1, r2) + 1):
                    cells.add((c, r))
        return cells
    
    def draw(self, surface: pygame.Surface) -> None:
        size = config.CELL_SIZE
        for c in range(config.GRID_COLS):
            for r in range(config.GRID_ROWS):
                rect = pygame.Rect(c*size, r*size + config.MAP_TOP, size, size)
                #색 정하기
                if (c, r) in self.path_cells:
                    color = config.COLOR_PATH
                elif self.decorations.get((c, r)) == "pond":
                    color = config.COLOR_POND
                else:
                    color = config.COLOR_GRASS
                pygame.draw.rect(surface, color, rect)
                pygame.draw.rect(surface, config.COLOR_GRID, rect, 1) #윤곽선 그리기

        small, label = get_font(14), get_font(16)
        # 청룡호 이름
        pond_center = (self.cell_to_pos(config.POND_CELLS[0]) + self.cell_to_pos(config.POND_CELLS[-1])) / 2
        text = label.render("청룡호", True, (40, 80, 140))
        surface.blit(text, text.get_rect(center=pond_center))
        # 건물 이름 (글자만)
        for cell, name in config.BUILDING_LABELS.items():
            text = small.render(name, True, config.COLOR_LABEL)
            surface.blit(text, text.get_rect(center=self.cell_to_pos(cell)))
        # 정문 / 310관
        for cell, name, color in ((config.GATE_CELL, "정문", config.COLOR_GATE),
                                    (config.GOAL_CELL, "310관", config.COLOR_GOAL)):
            rect = pygame.Rect(0, 0, size, size)
            rect.center = self.cell_to_pos(cell)
            pygame.draw.rect(surface, color, rect)
            text = small.render(name, True, config.COLOR_TEXT)
            surface.blit(text, text.get_rect(center=rect.center))