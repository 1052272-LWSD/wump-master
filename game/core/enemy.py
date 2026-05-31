# Contains enemy classes: Spider, Bat, and SuperBat. Each has a unique behavior and appearance. Also has a fallback drawing for each. 

import pygame
import random
import math
import os
from config import SPIDER_SMALL_HP, SPIDER_BIG_HP
from systems.asset_loader import load_image


class Enemy:
    #Base class for all enemies. 

    def __init__(self, x, y, size, hp, speed, color):
        self.rect = pygame.Rect(x, y, size, size)
        self.hp = hp
        self.speed = speed
        self.color = color
        self.active = True
        self.is_big = False
        self.image = None  # Child classes will populate this

    def update(self, player_rect):
        # Base enemy does not have behavior, child classes will override this method with specific movement patterns and actions.
        pass

    def draw(self, screen):
        # Draw the enemy using its image if available, otherwise fallback to a simple rectangle. Child classes can override this for custom drawing (like circles for bats).        
        if self.active:
            if self.image:
                screen.blit(self.image, self.rect)
            else:
                # Fallback to simple rectangle drawing if image loading failed
                pygame.draw.rect(screen, self.color, self.rect)

class Spider(Enemy):
    # Spider enemy that chases the player with a slight random speed variation. All spiders are big spiders with higher HP and a custom image.
    img_big = None
    
    # Basic initalization.
    def __init__(self, x, y, is_big=False):
        # Small spiders removed; force all spiders to be big
        is_big = True
        size = 35
        hp = SPIDER_BIG_HP
        base_speed = 0.5
        speed = base_speed + random.uniform(-0.15, 0.15)
        color = (50, 40, 40)
        # Initialize base Enemy attributes
        super().__init__(x, y, size, hp, speed, color)
        self.is_big = True
        self.fx = float(x)
        self.fy = float(y)

        # Lazy loading caching pattern (only big image now)
        if Spider.img_big is None:
            Spider.img_big = load_enemy_image("spider_big.png", size, size)

        self.image = Spider.img_big
        
# Update method for moving the spider. 
    def update(self, player_rect):
        if not self.active:
            return
        # Move horizontally towards player    
        if self.rect.centerx < player_rect.centerx:
            self.fx += self.speed
        elif self.rect.centerx > player_rect.centerx:
            self.fx -= self.speed
        # Move vertically towards player    
        if self.rect.centery < player_rect.centery:
            self.fy += self.speed
        elif self.rect.centery > player_rect.centery:
            self.fy -= self.speed
        # Update actual position    
        self.rect.x = int(self.fx)
        self.rect.y = int(self.fy)
class Bat(Enemy):
    #Bat enemy that charges at the player then flees after stealing gold.
    
    img_bat = None

    def __init__(self, x, y):
        super().__init__(x, y, 24, 1, 5.0, (80, 80, 100)) # Bumped size up slightly to 24px for visual clarity
        self.fleeing = False
        self.flee_dir_x = 0
        self.flee_dir_y = 0
        self.fx = float(x)
        self.fy = float(y)
        self.charge_timer = random.randint(30, 90)
        self.vx = 0
        self.vy = 0

        # Lazy load bat image
        if Bat.img_bat is None:
            Bat.img_bat = load_enemy_image("bat.png", self.rect.width, self.rect.height)
        self.image = Bat.img_bat

    def update(self, player_rect):
        #Update bat behavior: charge then flee.
        
        if not self.active:
            return

        # Handle fleeing state    
        if self.fleeing:
            self.fx += self.flee_dir_x * self.speed
            self.fy += self.flee_dir_y * self.speed
            self.rect.x = int(self.fx)
            self.rect.y = int(self.fy)
            return

        
        # Charging state
        if self.charge_timer > 0:
            self.charge_timer -= 1
            if self.charge_timer == 0:
                dx = player_rect.centerx - self.rect.centerx
                dy = player_rect.centery - self.rect.centery
                dist = math.hypot(dx, dy)
                if dist != 0:
                    self.vx = (dx / dist) * (self.speed * 2.0)
                    self.vy = (dy / dist) * (self.speed * 2.0)
        else:
            self.fx += self.vx
            self.fy += self.vy
            
        self.rect.x = int(self.fx)
        self.rect.y = int(self.fy)

    def steal(self):
        #Make the bat flee after stealing gold.
        
        self.fleeing = True
        self.flee_dir_x = random.choice([-1, 1])
        self.flee_dir_y = random.choice([-1, 1])

    def draw(self, screen):
        #Draw the bat with custom circle fallback.
        
        if not self.active:
            return
        if self.image:
            screen.blit(self.image, self.rect)
        else:
            cx, cy = self.rect.center
            pygame.draw.circle(screen, self.color, (cx, cy), 10)


class SuperBat(Enemy):
    """Super Bat boss enemy that teleports the player when touched."""
    
    img_super_bat = None

    def __init__(self, x, y):
        # Super Bats are bigger: 75 width, 50 height to match 1.5 aspect ratio of user's custom sprite
        size_w = 75
        size_h = 50
        super().__init__(x, y, 48, 5, 6.5, (255, 215, 0)) # 48 hit box size, 5 HP, speed 6.5, gold color
        self.rect = pygame.Rect(x, y, size_w, size_h)
        self.fx = float(x)
        self.fy = float(y)
        
        # Lazy load super bat image
        if SuperBat.img_super_bat is None:
            SuperBat.img_super_bat = load_enemy_image("super_bat.png", size_w, size_h)
        self.image = SuperBat.img_super_bat

    def update(self, player_rect):
        """Smooth pursuit of the player."""
        if not self.active:
            return
        
        # Smooth pursuit flying towards player's center
        dx = player_rect.centerx - self.rect.centerx
        dy = player_rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist != 0:
            self.fx += (dx / dist) * self.speed
            self.fy += (dy / dist) * self.speed
            
        self.rect.x = int(self.fx)
        self.rect.y = int(self.fy)

    def draw(self, screen):
        """Draw the super bat with custom circle fallback."""
        if not self.active:
            return
        if self.image:
            screen.blit(self.image, self.rect)
        else:
            cx, cy = self.rect.center
            pygame.draw.circle(screen, self.color, (cx, cy), 20)


# Optional: Add helper to safely load images with a fallback shape if missing
def load_enemy_image(filename, width, height):
    image = load_image(filename, (width, height))
    if image is None:
        print(f"Warning: Asset '{filename}' not found. Using primitive fallback.")
    return image

