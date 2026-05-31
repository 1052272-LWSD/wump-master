"""This mixin class handles all player input related to movement, shooting, and interactions with the environment.
    It processes keyboard input to move the player, shoot weapons, collect gold, and transition between rooms.
    The mixin also includes collision detection logic to prevent the player from walking through walls and to handle room transitions when the player interacts with doors.
    Additionally, it manages the logic for collecting gold drops and triggering special events like the Pit Trivia when entering certain rooms. 
    """
import pygame
import math

from config import *


class InputMixin:
    # This method is the main entry point for handling all player input. It checks the current game state and processes keyboard input for movement, shooting, and interactions accordingly. 
    # It also handles collision detection and room transitions based on player movement.
    def handle_input(self):
        if self.state == "MENU":
            return
        if self.state in ["GAMEOVER", "VICTORY", "TRIVIA", "SHOP", "PIT_TRIVIA", "INFO", "WUMPUS_PROMPT", "PAUSED", "TELEPORT_SELECT"]:
            return

        keys = pygame.key.get_pressed()
        if self.combat_manager.handle_shooting_input(keys):
            return

        dx, dy = self.player.handle_movement(keys)

        if (dx != 0 or dy != 0) and self.footstep_cooldown <= 0:
            self.sound_manager.play_footstep()
            self.footstep_cooldown = 20

        self.player.rect.x += dx
        if self.check_collisions(dx, 0):
            return
        self.player.rect.y += dy
        if self.check_collisions(0, dy):
            return
        # After moving the player, check for gold collection in the current room. If the player is close enough to a gold drop and collides with it, mark it as collected, 
        # increase the player's coin count, play a sound effect, and show floating text indicating the amount of gold collected.
        room = self.cave[self.current_room_id]
        for drop in room.gold_drops:
            if not drop['collected']:
                dist = math.hypot(drop['rect'].centerx - self.player.rect.centerx, drop['rect'].centery - self.player.rect.centery)
                if dist < self.light_radius and self.player.rect.colliderect(drop['rect']):
                    drop['collected'] = True
                    self.coins += drop['amount']
                    self.sound_manager.play("coin collect")
                    self.player.particles.emit_sparkle(self.player.rect.centerx, self.player.rect.centery)
                    self.spawn_floating_text(f"+{drop['amount']} Gold", self.player.rect.centerx, drop['rect'].top, (255, 215, 0))
                    self.log(f"Collected {drop['amount']} gold!")
    # The check_collisions method checks for collisions between the player and the room's walls and doors. 
    # If the player collides with a wall, it prevents movement in that direction.
    def check_collisions(self, dx, dy):
        room = self.cave[self.current_room_id]
        
        # Check active diagonal portal touches!
        if self.lockdown_timer <= 0:
            player_center = self.player.rect.center
            for diag_dir, target_room in getattr(room, 'diag_doors', {}).items():
                portal_center = self.get_diag_portal_center(diag_dir)
                dist = math.hypot(player_center[0] - portal_center[0], player_center[1] - portal_center[1])
                if dist < 28: # Step into portal!
                    self.transition_room_diagonal(diag_dir, target_room)
                    return True

        for y in range(ROWS):
            for x in range(COLS):
                tile_val = room.grid[y][x]
                if tile_val == 0:
                    continue

                tile_rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                if self.player.rect.colliderect(tile_rect):
                    if tile_val == 1 or (tile_val == 2 and self.lockdown_timer > 0):
                        if dx > 0:
                            self.player.rect.right = tile_rect.left
                        if dx < 0:
                            self.player.rect.left = tile_rect.right
                        if dy > 0:
                            self.player.rect.bottom = tile_rect.top
                        if dy < 0:
                            self.player.rect.top = tile_rect.bottom
                    elif tile_val == 2 and self.lockdown_timer <= 0:
                        if x == 0 or x == COLS - 1 or y == 0 or y == ROWS - 1:
                            self.transition_room(x, y, room)
                            return True
        return False

    def get_diag_portal_center(self, diag_dir):
        return self.get_diag_portal_center_in_room(diag_dir, self.current_room_id)

    def get_diag_portal_center_in_room(self, diag_dir, room_id):
        room = self.cave[room_id]
        pt = room.get_diag_portal_tile(diag_dir)
        if pt:
            return (pt[0] * TILE_SIZE + TILE_SIZE // 2, pt[1] * TILE_SIZE + TILE_SIZE // 2)
        return (0, 0)

    def transition_room_diagonal(self, diag_dir, target_room):
        source_room_id = self.current_room_id
        self.last_safe_room = source_room_id
        self.turns += 1
        self.current_room_id = target_room

        # Spawn at the OPPOSITE corner in the new room, dynamically shifted safely in front of the target portal!
        opp_dir = {'NW': 'SE', 'SE': 'NW', 'NE': 'SW', 'SW': 'NE'}[diag_dir]
        target_center = self.get_diag_portal_center_in_room(opp_dir, target_room)
        
        if opp_dir == 'NW':
            self.player.rect.center = (target_center[0] + 45, target_center[1] + 45)
        elif opp_dir == 'NE':
            self.player.rect.center = (target_center[0] - 45, target_center[1] + 45)
        elif opp_dir == 'SW':
            self.player.rect.center = (target_center[0] + 45, target_center[1] - 45)
        elif opp_dir == 'SE':
            self.player.rect.center = (target_center[0] - 45, target_center[1] - 45)

        # Super Bat follows you through portals!
        if source_room_id in self.super_bat_rooms:
            self.super_bat_rooms.remove(source_room_id)
            self.super_bat_rooms.add(target_room)
            self.log("The majestic Super Bat followed you diagonally through the portal!")

        # Determine if target is a pit room
        is_pit = False
        if target_room != self.wumpus_grid_pos:
            if len(self.visited_rooms) >= 3 and target_room in self.pit_rooms and target_room != (0, 0):
                is_pit = True

        if is_pit:
            self.transition.start(mode='PIT')
        else:
            self.transition.start(mode='PORTAL')
        self.sound_manager.play("portal woosh")

        if is_pit:
            if self.coins >= 5:
                self.coins -= 5
                self.log("A portal malfunctioned! 5 Gold was consumed to activate the Pit Trivia!")
            else:
                self.trigger_game_over("You fell into a pit and couldn't pay the 5 Gold toll!")
                self.log("You fell into a pit and couldn't pay the 5 Gold toll!")
                return

            self.intended_room_id = target_room
            self.intended_direction = diag_dir
            self.current_room_id = source_room_id
            self.player.rect.center = (WIDTH // 2, HEIGHT // 2)

            self.state = "PIT_TRIVIA"
            self.trivia_current_streak = 0
            self.trivia_target_streak = 2
            self.trivia_item_buying = "PIT_SURVIVE"
            self.next_question()
            self.resolve_room_entry()
            return

        self.resolve_room_entry()
    
    # This method handles events that occur in different game states, such as the pause menu and teleportation selection. 
    # It checks for specific key presses and mouse clicks to navigate menus, select options, and interact with the teleportation interface.
    def transition_room(self, door_x, door_y, current_room):
        direction = None
        if door_y == 0:
            direction = 'N'
        elif door_y == ROWS - 1:
            direction = 'S'
        elif door_x == 0:
            direction = 'W'
        elif door_x == COLS - 1:
            direction = 'E'
        # If the player interacts with a door tile, this method determines the direction of the door and checks if it leads to a valid room.
        if direction and direction in current_room.doors:
            target_room = current_room.doors[direction]
            source_room_id = self.current_room_id
            self.last_safe_room = source_room_id
            self.turns += 1
            self.current_room_id = target_room

            # Super Bat follows you through portals!
            if source_room_id in self.super_bat_rooms:
                self.super_bat_rooms.remove(source_room_id)
                self.super_bat_rooms.add(target_room)
                self.log("The majestic Super Bat followed you through the portal!")
            
            # When transitioning to a new room, the player's position is set based on the direction they entered from. 
            # The transition effect is triggered, and a sound effect is played.
            if direction == 'N':
                self.player.rect.centerx = (COLS // 2) * TILE_SIZE + TILE_SIZE // 2
                self.player.rect.y = (ROWS - 2) * TILE_SIZE
            elif direction == 'S':
                self.player.rect.centerx = (COLS // 2) * TILE_SIZE + TILE_SIZE // 2
                self.player.rect.y = 1 * TILE_SIZE
            elif direction == 'W':
                self.player.rect.x = (COLS - 2) * TILE_SIZE
                self.player.rect.centery = (ROWS // 2) * TILE_SIZE + TILE_SIZE // 2
            elif direction == 'E':
                self.player.rect.x = 1 * TILE_SIZE
                self.player.rect.centery = (ROWS // 2) * TILE_SIZE + TILE_SIZE // 2

            # Determine if target is a pit room
            is_pit = False
            # After transitioning to the new room, check if the target room is a pit room that requires triggering the Pit Trivia event. 
            # If the player has visited at least 3 rooms and is entering a pit room that is not the starting room, check if they have enough coins to pay the toll. 
            # If they do, deduct the coins and start the Pit Trivia event. If they don't have enough coins, trigger a game over.
            if target_room != self.wumpus_grid_pos:
                if len(self.visited_rooms) >= 3 and target_room in self.pit_rooms and target_room != (0, 0):
                    is_pit = True

            if is_pit:
                self.transition.start(mode='PIT')
            else:
                self.transition.start(mode='PORTAL')
            self.sound_manager.play("portal woosh")

            if is_pit:
                if self.coins >= 5:
                    self.coins -= 5
                    self.log("A portal malfunctioned! 5 Gold was consumed to activate the Pit Trivia!")
                else:
                    self.trigger_game_over("You fell into a pit and couldn't pay the 5 Gold toll!")
                    self.log("You fell into a pit and couldn't pay the 5 Gold toll!")
                    return

                self.intended_room_id = target_room
                self.intended_direction = direction
                self.current_room_id = source_room_id
                self.player.rect.center = (WIDTH // 2, HEIGHT // 2)

                self.state = "PIT_TRIVIA"
                self.trivia_current_streak = 0
                self.trivia_target_streak = 2
                self.trivia_item_buying = "PIT_SURVIVE"
                self.next_question()
                self.resolve_room_entry()
                return

            self.resolve_room_entry()
