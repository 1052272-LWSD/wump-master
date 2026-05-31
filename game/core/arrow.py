import pygame
from config import *
# This is the most basic arrow type - just a simple projectile that flies in a straight line until it hits something or leaves the room bounds.
class Arrow:
    # This function initializes the arrow's position, direction, speed, and active status. The arrow starts as active and will be deactivated when it leaves the room bounds or hits something.
    def __init__(self, room_id, x, y, direction):
        self.room_id = room_id
        self.rect = pygame.Rect(x, y, 18, 18)
        self.direction = direction
        self.speed = 8
        self.active = True
    # This function updates the arrow's position based on its direction(decided based on clicked button) and speed. If the arrow moves outside the room bounds, it is marked as inactive so it can be removed from the game.

    def update(self):
        if self.direction == "N":
            self.rect.y -= self.speed
        elif self.direction == "S":
            self.rect.y += self.speed
        elif self.direction == "W":
            self.rect.x -= self.speed
        elif self.direction == "E":
            self.rect.x += self.speed

        # destroy if arrow leaves room bounds
        if (self.rect.x < 0 or self.rect.x > WIDTH or
            self.rect.y < 0 or self.rect.y > HEIGHT):
            self.active = False
#Adds the arrow image
    def draw(self, screen, img=None):
        if img is not None:
            screen.blit(img, self.rect)
        else:
            # Fallback: Draws a bright yellow square so you can see it without the asset
            pygame.draw.rect(screen, (255, 255, 0), self.rect)
