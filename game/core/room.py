"""Defines the Room class, which represents a single room in the dungeon.
Each Room has a grid layout, doors to other rooms, and can contain gold drops.
The Room class is responsible for:
- Initializing the room's grid and doors based on its position in the map
- Randomly placing gold drops within the room
- Providing a method to add doors to the grid for collision detection
- Storing the room's position in the overall map for reference by the game engine"""


import pygame
import random
from config import WIDTH, HEIGHT, ROWS, COLS, TILE_SIZE, MAP_COLS, MAP_ROWS

class Room:
    #Basic initialization of the room, including setting up the grid and randomly placing random amounts of gold
    def __init__(self, gx, gy):
        self.grid_pos = (gx, gy)
        self.doors = {} 
        
        if gy > 0: self.doors['N'] = (gx, gy - 1)
        if gy < MAP_ROWS - 1: self.doors['S'] = (gx, gy + 1)
        if gx < MAP_COLS - 1: self.doors['E'] = (gx + 1, gy)
        if gx > 0: self.doors['W'] = (gx - 1, gy)
        
        self.corners = {
            'NE': random.random() < 0.5,
            'NW': random.random() < 0.5,
            'SE': random.random() < 0.5,
            'SW': random.random() < 0.5
        }
        self.corner_sizes = {
            'NE': random.choice([4, 5, 6]),
            'NW': random.choice([4, 5, 6]),
            'SE': random.choice([4, 5, 6]),
            'SW': random.choice([4, 5, 6])
        }
        self.diag_doors = {}
        
        self.grid = [[0 for _ in range(COLS)] for _ in range(ROWS)]
        self.portal_angle = 0
        
        self.build_physical_room()
        
        self.gold_drops = []
        num_spawns = random.choices([1, 2], weights=[0.7, 0.3])[0]
        for _ in range(num_spawns):
            r = random.random()
            if r < 0.60:
                amt = random.choice([1, 3])
            elif r < 0.90:
                amt = random.choice([4, 6])
            else:
                amt = random.choice([8, 10])
            self.gold_drops.append({'rect': self._make_coin_rect(), 'amount': amt, 'collected': False})
    # Helper method to create a random rectangle for a gold drop
    def _make_coin_rect(self):
        while True:
            cx = random.randint(100, WIDTH - 100)
            cy = random.randint(100, (ROWS * TILE_SIZE) - 100)
            tx, ty = cx // TILE_SIZE, cy // TILE_SIZE
            if 0 <= tx < COLS and 0 <= ty < ROWS:
                if self.grid[ty][tx] == 0:
                    return pygame.Rect(cx, cy, 20, 20)
    # Fills the room's grid with walls around the edges and empty space inside
    def build_physical_room(self):
        for y in range(ROWS):
            for x in range(COLS):
                if x == 0 or x == COLS - 1 or y == 0 or y == ROWS - 1:
                    self.grid[y][x] = 1
                else:
                    self.grid[y][x] = 0
                    
        # Block off corners diagonally in the grid if cuts are active with procedural sizes
        if self.corners.get('NW'):
            size = self.corner_sizes['NW']
            for y in range(ROWS):
                for x in range(COLS):
                    if x + y <= size:
                        self.grid[y][x] = 1
        if self.corners.get('NE'):
            size = self.corner_sizes['NE']
            for y in range(ROWS):
                for x in range(COLS):
                    if (COLS - 1 - x) + y <= size:
                        self.grid[y][x] = 1
        if self.corners.get('SW'):
            size = self.corner_sizes['SW']
            for y in range(ROWS):
                for x in range(COLS):
                    if x + (ROWS - 1 - y) <= size:
                        self.grid[y][x] = 1
        if self.corners.get('SE'):
            size = self.corner_sizes['SE']
            for y in range(ROWS):
                for x in range(COLS):
                    if (COLS - 1 - x) + (ROWS - 1 - y) <= size:
                        self.grid[y][x] = 1
    # Adds the doors to the grid by marking the appropriate tiles with a special value (2) for collision detection
    def add_doors_to_grid(self):
        mid_x, mid_y = COLS // 2, ROWS // 2
        if 'N' in self.doors:
            self.grid[0][mid_x] = 2
        if 'S' in self.doors:
            self.grid[ROWS - 1][mid_x] = 2
        if 'E' in self.doors:
            self.grid[mid_y][COLS - 1] = 2
        if 'W' in self.doors:
            self.grid[mid_y][0] = 2

    def get_diag_portal_tile(self, diag_dir):
        if diag_dir not in self.corners or not self.corners[diag_dir]:
            return None
        size = self.corner_sizes[diag_dir]
        if diag_dir == 'NW':
            y = size // 2
            x = size - y + 1
            return (x, y)
        elif diag_dir == 'NE':
            y = size // 2
            x = COLS - 1 - (size - y + 1)
            return (x, y)
        elif diag_dir == 'SW':
            y = ROWS - 1 - (size // 2)
            x = size - (size // 2) + 1
            return (x, y)
        elif diag_dir == 'SE':
            y = ROWS - 1 - (size // 2)
            x = COLS - 1 - (size - (size // 2) + 1)
            return (x, y)
        return None

    def get_diag_visual_shift(self, diag_dir):
        if diag_dir == 'NW': return (-1, -1)
        elif diag_dir == 'NE': return (1, -1)
        elif diag_dir == 'SW': return (-1, 1)
        elif diag_dir == 'SE': return (1, 1)
        return (0, 0)