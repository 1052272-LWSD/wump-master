#Particle effects for visuals.

#This module defines all particles for picking up coins and transition effect for portals. 

import pygame
import random
import math
from config import WIDTH, HEIGHT

class Particle:
    # Basic particle that moves and fades out over time.
    def __init__(self, x, y, dx, dy, color, decay, size):
        #Initialize a new particle with movement and fade properties.
        # Store starting position
        self.x = x
        self.y = y
        # Store velocity (movement per frame)
        self.dx = dx
        self.dy = dy
        # Store visual properties
        self.color = color
        # Life starts at 255 (fully visible) and counts down to 0 (invisible)
        self.life = 255
        # How much life to subtract each frame
        self.decay = decay
        # Visual size of the particle
        self.size = size

    def update(self):
        # Move the particle and fade it out over time.
        
        # Move the particle by adding its velocity to its position
        self.x += self.dx
        self.y += self.dy
        # Reduce the particle's life (fade it out)
        self.life -= self.decay

    def draw(self, surface):
        #Draw the particle as a small square on the screen.
        # Only draw if the particle still has life (hasn't faded completely)
        if self.life > 0:
            # Create a small temporary image surface to draw on
            s = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            # Fill it with the particle color, with transparency based on life
            # The life value (0-255) becomes the alpha (transparency)
            s.fill((*self.color, max(0, int(self.life))))
            # Draw this small surface onto the main game screen at the particle's position
            surface.blit(s, (int(self.x), int(self.y)))

class SparkleParticle(Particle):
    # A sparkle particle that looks like a star and moves in a random direction.
    def draw(self, surface):
        #Draw the sparkle as a star shape (a circle with lines) instead of a square.
        # Only draw if the particle still has life (hasn't faded completely)
        if self.life > 0:
            # Calculate the transparency (alpha) based on remaining life
            alpha = max(0, int(self.life))
            # Draw a star/sparkle shape
            pygame.draw.circle(surface, (*self.color, alpha), (int(self.x), int(self.y)), int(self.size/2))
            pygame.draw.line(surface, (*self.color, alpha), (int(self.x - self.size), int(self.y)), (int(self.x + self.size), int(self.y)), 2)
            pygame.draw.line(surface, (*self.color, alpha), (int(self.x), int(self.y - self.size)), (int(self.x), int(self.y + self.size)), 2)

class ParticleSystem:
    # Manages all particles in the game, including creating new ones and updating/drawing existing ones.
    def __init__(self):
        #Create a new empty particle system.
        # Start with an empty list of particles
        self.particles = []

    def emit_dirt(self, x, y, move_dx, move_dy):
        #Create a dirt particle at the player's feet when they walk, with a random brown color and slow decay.
        # Pick a random brown color so dirt particles don't all look identical
        color = random.choice([(70, 45, 15), (90, 60, 20), (50, 30, 10)])
        # Very slow decay so footprints stick around for a while
        decay = random.uniform(1.5, 3) 
        # Random size so particles don't look too uniform
        size = random.randint(4, 7)

        # Add random offset near player's feet (not exactly at center)
        # This spreads out the particles so they don't form a perfect line
        px = x + random.uniform(-6, 6)
        py = y + random.uniform(-6, 6)
        
        # Create the particle with velocity (0, 0) so it doesn't move
        # It will just sit in place and fade
        self.particles.append(Particle(px, py, 0, 0, color, decay, size))

    def emit_sparkle(self, x, y):
        """Create multiple sparkle particles when gold is collected.
        
        Sparkles shoot out in different directions from the coin's position,
        creating a magical effect. Each sparkle is a star shape.
        
        Args:
            x, y: Center position where the coin was collected
        """
        # Create 8 sparkle particles radiating outward
        for _ in range(8):
            # Give each sparkle a random outward velocity
            dx = random.uniform(-2, 2)   # Random left-right speed
            dy = random.uniform(-2, 2)   # Random up-down speed
            # All sparkles are golden yellow (like coins)
            color = (255, 230, 100)
            # Each sparkle fades at a slightly different speed
            decay = random.uniform(5, 15)
            # Create and add the sparkle to the system
            self.particles.append(SparkleParticle(x, y, dx, dy, color, decay, random.randint(4, 8)))

    def update(self):
        """Update all particles and remove any that have faded away.
        
        This is called once per game frame to animate all particles.
        """
        # Loop through every particle and update it (move and fade)
        for p in self.particles:
            p.update()
        # Remove any particles that have completely faded (life <= 0)
        # This keeps the particle list clean and prevents drawing invisible particles
        
        self.particles = [p for p in self.particles if p.life > 0]
        

    def draw(self, surface):
        """Draw all particles onto the screen.
        
        Args:
            surface: The game screen to draw particles onto
        """
        # Loop through every particle and draw it
        for p in self.particles:
            p.draw(surface)

class TransitionEffect:
    """Creates a tunnel/portal animation when the player moves between rooms.
    
    This effect consists of lines radiating outward from the center of the screen,
    combined with a dark overlay that fades in and out. It gives the impression of
    moving through a tunnel or portal when transitioning between rooms.
    """
    def __init__(self):
        """Initialize an inactive transition effect."""
        # Start with the effect off
        self.active = False
        # Timer counts down from duration to 0 while the effect is active
        self.timer = 0
        # How long the effect lasts (in frames, so 40 frames at 60 FPS ≈ 0.67 seconds)
        self.duration = 40 # frames
        # List of lines that radiate outward from the center
        self.lines = []
        self.mode = 'PORTAL'
        
    def start(self, mode='PORTAL'):
        self.active = True
        self.mode = mode
        if mode == 'PIT':
            self.duration = 150 # 2.5 seconds at 60 FPS
            self.timer = self.duration
            self.lines = []
            # Create falling red lines: [x, y, speed, length, thickness]
            for _ in range(60):
                x = random.randint(0, WIDTH)
                y = random.randint(-150, HEIGHT)
                speed = random.uniform(12, 28)
                length = random.randint(30, 90)
                thickness = random.randint(2, 4)
                self.lines.append([x, y, speed, length, thickness])
        else:
            self.duration = 40
            self.timer = self.duration
            self.lines = []
            # Create tunnel lines coming from center
            for _ in range(50):
                angle = random.uniform(0, math.pi * 2)
                speed = random.uniform(10, 30)
                self.lines.append([angle, speed, 0]) # angle, speed, distance from center
            
    def update(self):
        """Update the transition animation each frame.
        
        This decreases the timer and makes the lines grow outward.
        When the timer reaches 0, the effect stops.
        """
        # If the effect isn't active, do nothing
        if not self.active:
            return
        
        # Count down the timer
        self.timer -= 1
        
        # When time runs out, deactivate the effect
        if self.timer <= 0:
            self.active = False
            return
            
        if self.mode == 'PIT':
            # Make all the lines grow outward
            for line in self.lines:
                # Increment y coordinate by its speed
                line[1] += line[2]
                # If a line goes below the screen, wrap it back to the top
                if line[1] > HEIGHT:
                    line[1] = random.randint(-150, -50)
                    line[0] = random.randint(0, WIDTH)
                    line[2] = random.uniform(12, 28)
        else:
            for line in self.lines:
                line[2] += line[1] # increase distance

    def draw(self, surface):
        """Draw the tunnel transition effect onto the screen.
        
        Creates a dark overlay with radiating lines that gives the impression
        of moving through a tunnel or portal.
        
        Args:
            surface: The game screen to draw the effect onto
        """
        if not self.active:
            return
            
        # Create a temporary transparent surface to draw the effect on
        # (so we can blend it with the game world underneath)
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        
        # Calculate how visible the effect should be based on time
        # As timer counts down, alpha increases (effect gets more visible)
        alpha = int((self.timer / self.duration) * 255)
        
        if self.mode == 'PIT':
            # Dark red overlay tint
            overlay.fill((30, 5, 5, min(230, alpha)))
            for line in self.lines:
                x, y, _, length, thickness = line
                # Draw neon-red downward vertical lines
                pygame.draw.line(overlay, (255, 30, 30, min(255, alpha)), (int(x), int(y)), (int(x), int(y + length)), thickness)
        else:
            # Fill the overlay with a dark purple color that fades in as the effect plays
            overlay.fill((20, 10, 40, min(255, alpha)))
            # Find the center of the screen
            center_x, center_y = WIDTH // 2, HEIGHT // 2
            # Draw each radiating line
            for line in self.lines:
                # Extract the angle and current distance of this line
                angle, _, dist = line
                
                # Calculate the start point of the line (at current distance)
                # Using trigonometry (cos and sin) to find the point in the line's direction
                x1 = center_x + math.cos(angle) * dist
                y1 = center_y + math.sin(angle) * dist

                # Calculate the end point of the line (50 pixels further out)
                x2 = center_x + math.cos(angle) * (dist + 50)
                y2 = center_y + math.sin(angle) * (dist + 50)
                
                # Draw a line from the start point to the end point
                # The line is purple and gets fainter as the timer counts down
                pygame.draw.line(overlay, (150, 100, 255, alpha), (x1, y1), (x2, y2), 3)
        # Finally, draw the entire overlay onto the game screen    
        surface.blit(overlay, (0, 0))
