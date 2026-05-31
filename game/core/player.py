#Player module - handles the player character's movement and rendering.

import pygame
import math
import os
from config import WIDTH, ROWS, TILE_SIZE, C_PLAYER, PLAYER_HEALTH_MAX
from core.particle import ParticleSystem

class Player:
    """Represents the player character in the game.
    
    The Player class handles:
    - Movement speed and direction
    - Health management
    - Visual effects like bobbing animation and particle trails
    - Drawing the player sprite to the screen
    It also loads the player sprite image from disk and provides a fallback visual if the image can't be loaded.
    """
    def __init__(self):
        """Initialize a new player at the center of the screen.
        
        Sets up the player's starting position, health, particle system,
        and loads the player sprite image from disk.
        """
        # Create a rectangle for the player positioned at screen center
        # The rectangle is 30x30 pixels
        self.rect = pygame.Rect(WIDTH // 2 - 15, (ROWS * TILE_SIZE) // 2 - 15, 30, 30)
        # How many pixels the player moves per frame when moving
        self.speed = 4
        # Current health (can be reduced by damage, restored by items)
        self.health = PLAYER_HEALTH_MAX
        # Maximum possible health
        self.max_health = PLAYER_HEALTH_MAX
        # Particle system for creating footprint/dirt effects when walking
        self.particles = ParticleSystem()
        
        # Timer that increases while walking - used for bobbing animation
        self.bob_timer = 0
        # Track whether the player is currently moving
        self.is_moving = False
        
        self.facing_dir = 'N'
        # The player sprite image will be stored here
        self.fallback_image = None
        # Build the path to the player sprite image file
        path = os.path.join("assets", "player.png")
        # Try to load the player sprite image
        try:
            # Load the image from disk with transparency support
            img = pygame.image.load(path).convert_alpha()
            # Resize the image to 48x48 pixels
            self.fallback_image = pygame.transform.scale(img, (48, 48))
        except (pygame.error, FileNotFoundError):
            # If the image can't be loaded, we'll draw a colored square instead
            pass

    def update(self, dx, dy):
        """Update the player state each frame.
        
        Updates movement animation, particle effects, and the bobbing timer.
        This should be called once per frame with the movement change.
        
        Args:
            dx: Horizontal movement delta (positive for right, negative for left)
            dy: Vertical movement delta (positive for down, negative for up)
        """
        # Check if the player is currently moving
        # is_moving is True if dx OR dy is non-zero
        self.is_moving = dx != 0 or dy != 0
        # If the player is moving, create visual effects
        if self.is_moving:
            # Increment the bob timer to animate the bobbing effect
            self.bob_timer += 0.2
            # Create dirt particles at the player's feet that trail behind
            # (slightly above the bottom of the player's rect)
            self.particles.emit_dirt(self.rect.centerx, self.rect.bottom - 5, dx, dy)
            if dx > 0:
                self.facing_dir = 'E'
            elif dx < 0:
                self.facing_dir = 'W'
            elif dy > 0:
                self.facing_dir = 'S'
            elif dy < 0:
                self.facing_dir = 'N'
        else:
            # When standing still, reset the bob timer
            self.bob_timer = 0
        # Update all particles (move them, fade them, remove dead ones)
        self.particles.update()

    def get_movement_delta(self, keys):
        """Calculate how much the player should move based on keyboard input.
        
        Checks which movement keys are pressed and returns the resulting
        movement deltas (dx for horizontal, dy for vertical movement).
        
        Args:
            keys: List of which keys are currently pressed
        
        Returns the amount to move in the x and y directions based on input:
        """
        # Start with no movement
        dx = 0
        dy = 0
        # Check for upward movement (W key or Up arrow)
        # Negative dy moves upward on screen
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= self.speed
        # Check for downward movement (S key or Down arrow)
        # Positive dy moves downward on screen
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += self.speed
        # Check for leftward movement (A key or Left arrow)
        # Negative dx moves leftward on screen
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= self.speed
        # Check for rightward movement (D key or Right arrow)
        # Positive dx moves rightward on screen
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += self.speed
        # Return the calculated movement amounts
        return dx, dy

    def handle_movement(self, keys):
        """Process keyboard input and update player movement.
        
        This is the main entry point for handling player movement.
        It gets the movement from keyboard input and updates the player state.
        
        Args:
            keys: Dictionary of which keys are currently pressed
        
        Returns the movement deltas (dx, dy) that should be applied to the player's position.
        """
        # Get the movement direction from keyboard input
        dx, dy = self.get_movement_delta(keys)
        # Update the player with the movement amount
        self.update(dx, dy)
        # Return the movement so the game engine can apply collision detection
        return dx, dy

    def draw(self, screen, image=None):
        """Draw the player and all particle effects to the screen.
        
        Renders the player sprite with bobbing and rotation animations when
        walking, and displays all particle effects (footprints, etc.).
        
        Args:
            screen: The game screen surface to draw onto
            image: The player sprite image to use, use fallback if none
        """
        # First draw all particle effects (footprints, etc.)
        self.particles.draw(screen)

        # Calculate the bobbing offset (vertical movement) while walking
        bob_offset = 0
        if self.is_moving:
            # Use sine wave to create smooth up-and-down bobbing motion
            # abs() makes it always positive (0 to 1), * 5 gives 0-5 pixel range
            bob_offset = abs(math.sin(self.bob_timer)) * 5

        # Create a copy of the player's rectangle for drawing
        draw_rect = self.rect.copy()
        # Expand the rectangle slightly (for visual appearance)
        draw_rect.inflate_ip(18, 18)
        # Apply the bobbing offset (moves player up and down while walking)
        draw_rect.y -= bob_offset

        # Determine which image to use: provided image or fallback
        active_img = image if image is not None else self.fallback_image

        # If we have an image, draw the player sprite
        if active_img is not None:
            # While moving, rotate the image slightly for visual effect
            if self.is_moving:
                # Calculate rotation angle based on bob timer (side-to-side tilt)
                # sine wave creates smooth rotation from -8 to +8 degrees
                angle = math.sin(self.bob_timer * 1.5) * 8
                # Rotate the player image by the calculated angle
                rotated_image = pygame.transform.rotate(active_img, angle)
                # Get the rectangle for the rotated image, centered at player position
                new_rect = rotated_image.get_rect(center=draw_rect.center)
                # Draw the rotated image to the screen
                screen.blit(rotated_image, new_rect)
            else:
                # When standing still, just draw the image without rotation
                screen.blit(active_img, draw_rect)
        else:
            # If no image is available, draw a colored rectangle instead
            # This is the fallback in case the sprite can't be loaded
            pygame.draw.rect(screen, C_PLAYER, draw_rect)