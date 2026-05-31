"""Defines the Wumpus boss character, including its movement, minion spawning, and drawing logic. 
The Wumpus can spawn at different portals and will chase the player while periodically spawning minions (Spiders and Bats) to attack the player. 
The class also includes methods for resetting position and drawing the Wumpus on the screen."""

import pygame
import random
from config import WIDTH, HEIGHT, ROWS, TILE_SIZE, C_WUMPUS
from core.enemy import Spider, Bat

class Wumpus:
    #Basic initialization of the Wumpus, including its position, health, speed, and spawn timer.
    def __init__(self):
        self.rect = pygame.Rect(0, 0, 100, 100)
        self.hp = 100
        self.speed = 1.0
        self.awake = False
        self.spawn_timer = 0
        
    # This method resets the Wumpus's position to a default location and resets the spawn timer.
    def reset_position(self):
        self.rect.x = 80
        self.rect.y = 80
        self.spawn_timer = 0
    
    # This method is called to spawn the Wumpus at a specific portal location based on the direction the player entered from. 
    # It sets the Wumpus's position accordingly and starts a spawn timer before it becomes active.
    def spawn_at_portal(self, from_dir):
        if from_dir == 'N':
            self.rect.x = WIDTH // 2 - 50
            self.rect.y = 50
        elif from_dir == 'S':
            self.rect.x = WIDTH // 2 - 50
            self.rect.y = (ROWS * TILE_SIZE) - 100
        elif from_dir == 'E':
            self.rect.x = WIDTH - 100
            self.rect.y = (ROWS * TILE_SIZE) // 2 - 50
        elif from_dir == 'W':
            self.rect.x = 50
            self.rect.y = (ROWS * TILE_SIZE) // 2 - 50
        else:
            self.reset_position()
        self.spawn_timer = 60 # 1 second delay before first spawn
    # Update method for moving the Wumpus towards the player and handling minion spawning. The Wumpus will move towards the player's position and periodically spawn Spiders and Bats around itself to attack the player. The spawn timer determines how often new minions are spawned.
    def update(self, player_rect, enemies_list):
        if not self.awake:
            return

        # Move towards player
        if player_rect.centerx < self.rect.centerx:
            self.rect.x -= self.speed
        if player_rect.centerx > self.rect.centerx:
            self.rect.x += self.speed
        if player_rect.centery < self.rect.centery:
            self.rect.y -= self.speed
        if player_rect.centery > self.rect.centery:
            self.rect.y += self.speed

        # Minion Spawner logic
        self.spawn_timer -= 1
        if self.spawn_timer <= 0:
            self.spawn_timer = random.randint(120, 240) # Every 2-4 seconds
            num_spawns = random.randint(2, 4)
            for _ in range(num_spawns):
                spawn_x = self.rect.centerx + random.randint(-80, 80)
                spawn_y = self.rect.centery + random.randint(-80, 80)
                if random.random() < 0.3:
                    enemies_list.append(Bat(spawn_x, spawn_y))
                else:
                    is_big = random.random() < 0.2
                    enemies_list.append(Spider(spawn_x, spawn_y, is_big))
    # This method draws the Wumpus on the screen. If an image is provided, it blits the image at the Wumpus's position. 
    # Otherwise, it draws a simple circle as a placeholder.
    def draw(self, screen, image=None):
        if not self.awake:
            return

        if image is not None:
            screen.blit(image, self.rect)
        else:
            pygame.draw.circle(screen, (120, 80, 160), self.rect.center, self.rect.width // 2)