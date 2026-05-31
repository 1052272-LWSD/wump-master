import pygame
import math

from config import *
from core.enemy import SuperBat


class GameRenderer:
    """
    GameRenderer is responsible for drawing all aspects of Hunt the Wumpus:
    - Main menu and top scores.
    - Grid walls with tapered/alternating glows.
    - Walkable side and visual nestled diagonal portals.
    - Entities (Player, Spiders, Super Bats, Wumpus).
    - Arsenal weapons (Magnified rotated arrow sprites, active TNT).
    - Lighting masks, HUD UI panels, message log word wrapping.
    - High-fidelity bilinear background blurs for modal panels.
    - Interactive Weapons Dealer shop, Trivia prompts, Pause overlays, and Handbook pages.
    """
    def __init__(self, engine):
        self.engine = engine

    def apply_background_blur(self):
        """
        Applies a high-fidelity bilinear downscale/upscale blur on the current screen.
        Captures the entire active screen state and smears it into a dream-like color backdrop.
        """
        try:
            temp_surf = self.engine.screen.copy()
            small_surf = pygame.transform.smoothscale(temp_surf, (10, 10))
            blurred_surf = pygame.transform.smoothscale(small_surf, (WIDTH, HEIGHT))
            self.engine.screen.blit(blurred_surf, (0, 0))
        except pygame.error as e:
            print(f"[ERROR] Failed to apply background blur: {e}")

    def wrap_text(self, text, font, max_width):
        """
        Wraps a given text string into multiple lines fitting the max width constraints.
        Respects manual newline break characters and trims spacing dynamically.
        """
        words = text.split(' ')
        lines = []
        current_line = []
        for word in words:
            if '\n' in word:
                parts = word.split('\n')
                for idx, part in enumerate(parts):
                    test_line = ' '.join(current_line + [part])
                    w, _ = font.size(test_line)
                    if w > max_width and current_line:
                        lines.append(' '.join(current_line))
                        current_line = [part]
                    else:
                        current_line.append(part)
                    if idx < len(parts) - 1:
                        lines.append(' '.join(current_line))
                        current_line = []
            else:
                test_line = ' '.join(current_line + [word])
                w, _ = font.size(test_line)
                if w > max_width:
                    if current_line:
                        lines.append(' '.join(current_line))
                        current_line = [word]
                    else:
                        lines.append(word)
                        current_line = []
                else:
                    current_line.append(word)
        if current_line:
            lines.append(' '.join(current_line))
        return lines

    def draw(self):
        """
        Main entry point for screen rendering. Re-routes execution based on the engine state.
        Ensures strict depth sorting (Z-ordering) and state overlays are maintained.
        """
        engine = self.engine
        
        # 1. Main Menu State
        if engine.state == "MENU":
            self.draw_menu()
            return

        # 2. Main Gameplay and Room Overlay States
        room = engine.cave.get(engine.current_room_id)
        if room:
            # Step A: Increment portal rotation animation ticks
            room.portal_angle = (room.portal_angle + 3) % 360
            
            # Step B: Render core physical room layout & entities
            self.draw_gameplay_room(room)
            
            # Step C: Render active HUD panels, Warnings, and Minimap
            self.draw_hud_panel(room)
            
            # Step D: Render modal dialog screens and game overlay states
            self.draw_overlay_screens(room)

        # 3. Render screen state fade transition animations topmost
        engine.transition.draw(engine.screen)

        # 4. Present updated frame to display
        pygame.display.flip()

    def draw_menu(self):
        """
        Renders the retro high-scores leaderboard, controls manual, and difficulty select menu.
        """
        engine = self.engine
        engine.screen.fill(C_BG)

        # Draw main Title Banner
        title = engine.big_font.render("HUNT THE WUMPUS", True, C_GOLD)
        engine.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 80))

        # Draw Difficulty Select Options
        t1 = engine.font.render("Press 1 for EASY (Less mobs)", True, C_TEXT)
        t2 = engine.font.render("Press 2 for MEDIUM (Normal)", True, C_TEXT)
        t3 = engine.font.render("Press 3 for HARD (More mobs)", True, C_TEXT)
        engine.screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, 160))
        engine.screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, 200))
        engine.screen.blit(t3, (WIDTH // 2 - t3.get_width() // 2, 240))

        # Left Column: Keyboard Controls Manual
        ctrls = [
            "CONTROLS:",
            "WASD - Move",
            "SHIFT - Shoot Normal",
            "CTRL - Shoot Explosive",
            "Q - Shoot TNT",
            "E - Open Shop"
        ]
        for i, c in enumerate(ctrls):
            if c == "CONTROLS:":
                ct = engine.font.render(c, True, (255, 200, 50))
                engine.screen.blit(ct, (40, 310 + i * 30))
            else:
                ct = engine.sub_font.render(c, True, (150, 150, 150))
                engine.screen.blit(ct, (40, 310 + i * 30))

        # Middle Column: Scoring Rules
        scores = [
            "SCORING:",
            "Number of Turns = +1",
            "Gold Coins = +1",
            "Number of Arrows = +5",
            "Kill Wumpus = +50"
        ]
        for i, s in enumerate(scores):
            if s == "SCORING:":
                st = engine.font.render(s, True, (255, 200, 50))
                engine.screen.blit(st, (300, 310 + i * 30))
            else:
                st = engine.sub_font.render(s, True, (150, 200, 150))
                engine.screen.blit(st, (300, 310 + i * 30))

        # Right Column: Leaderboard Scores
        hs_title = engine.font.render("TOP SCORES:", True, (255, 200, 50))
        engine.screen.blit(hs_title, (550, 310))
        if not getattr(engine, 'high_scores', []):
            hst = engine.sub_font.render("No scores yet!", True, (150, 150, 150))
            engine.screen.blit(hst, (550, 340))
        else:
            for i, hs in enumerate(engine.high_scores):
                name = hs.get("name", "Unknown")
                score = hs.get("score", 0)
                cave = hs.get("cave", "MEDIUM")
                hst = engine.sub_font.render(f"{i+1}. {name} - {score} pts ({cave})", True, (255, 255, 200))
                engine.screen.blit(hst, (550, 340 + i * 28))

        pygame.display.flip()

    def draw_gameplay_room(self, room):
        """
        Modular rendering of active dungeon cells, entities, projectiles, and lighting.
        """
        engine = self.engine
        
        # A. Background & Room Backdrops
        engine.screen.blit(engine.bg_image, (0, 0))
        overlay_bg = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay_bg.fill((0, 0, 0, 100))
        engine.screen.blit(overlay_bg, (0, 0))

        # B. Calculate regular side portals to source wall gradients
        portal_tiles = []
        for y in range(ROWS):
            for x in range(COLS):
                if room.grid[y][x] == 2:
                    is_diag = False
                    for diag_dir in room.diag_doors.keys():
                        if room.get_diag_portal_tile(diag_dir) == (x, y):
                            is_diag = True
                            break
                    if not is_diag:
                        portal_tiles.append((x, y))

        # C. Loop 1: Solid Walls Rendering with Tapered Glows
        self.draw_walls(room, portal_tiles)

        # D. Loop 2: Portals Rendering (Regular and Shifted visual nestled diagonal portals)
        self.draw_portals(room)

        # E. Gold Drops Rendering
        for drop in room.gold_drops:
            if not drop['collected']:
                dist = math.hypot(drop['rect'].centerx - engine.player.rect.centerx, drop['rect'].centery - engine.player.rect.centery)
                if dist <= engine.light_radius + 20:
                    for i in range(min(5, drop['amount'])):
                        cx = drop['rect'].x + i * 5 + 5
                        cy = drop['rect'].y + i * 5 + 5
                        pygame.draw.circle(engine.screen, (255, 215, 0), (cx, cy), 8)
                        pygame.draw.circle(engine.screen, (200, 150, 0), (cx, cy), 4)

        # F. Wumpus rendering if in same room
        if engine.current_room_id == engine.wumpus_grid_pos and engine.wumpus.hp > 0:
            engine.wumpus.draw(engine.screen, engine.wumpus_img)

        # G. Player character animation rendering
        if engine.player_invincible_timer == 0 or (engine.player_invincible_timer // 4) % 2 == 0:
            engine.player.draw(engine.screen, engine.player_img)

        # H. Enemies (Spiders and glowing golden Super Bats)
        for enemy in engine.enemies:
            dist = math.hypot(enemy.rect.centerx - engine.player.rect.centerx, enemy.rect.centery - engine.player.rect.centery)
            if dist <= engine.light_radius + 20 or isinstance(enemy, SuperBat):
                enemy.draw(engine.screen)

        # I. Arsenal Weapon Projectiles (projectiles scale rotations in draw)
        for w in engine.combat_manager.active_weapons:
            w.draw(engine.screen, engine.arrow_img if not w.is_tnt else None)

        # J. Blinking Floating damage texts
        engine.floating_text_manager.draw(engine.screen, engine.font)

        # K. Radial dynamic lighting mask
        self.draw_lighting_mask()

    def draw_walls(self, room, portal_tiles):
        """
        Renders solid walls with tapered side glows and sleeve diagonal portal gradients.
        """
        engine = self.engine
        for y in range(ROWS):
            for x in range(COLS):
                rect = (x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                if room.grid[y][x] == 1:
                    wall_color = C_WALL
                    
                    # 1. Straight Side Portals: Glow row/column adjacent walls
                    for px, py in portal_tiles:
                        dist = abs(px - x) + abs(py - y)
                        if dist <= 2 and (x == px or y == py):
                            factor = 0.8 if dist == 1 else 0.35
                            wall_color = (
                                min(255, int(C_WALL[0] * (1-factor) + 180 * factor)),
                                min(255, int(C_WALL[1] * (1-factor) + 50 * factor)),
                                min(255, int(C_WALL[2] * (1-factor) + 200 * factor))
                            )
                    
                    # 2. Diagonal Portals: Apply glowing gradients strictly to adjacent/sleeve framing blocks
                    for diag_dir in room.diag_doors.keys():
                        pt = room.get_diag_portal_tile(diag_dir)
                        if pt:
                            shift = room.get_diag_visual_shift(diag_dir)
                            vx, vy = pt[0] + shift[0], pt[1] + shift[1]
                            
                            # Identify the strong front-facing and the L-shaped sleeve weak tiles
                            if diag_dir == 'NW':
                                strong_tiles = [(vx + 1, vy), (vx, vy + 1)]
                                weak_tiles = [
                                    (vx - 1, vy), (vx, vy - 1), (vx - 1, vy - 1),
                                    (vx - 1, vy + 1), (vx - 1, vy + 2),
                                    (vx + 1, vy - 1), (vx + 2, vy - 1)
                                ]
                            elif diag_dir == 'NE':
                                strong_tiles = [(vx - 1, vy), (vx, vy + 1)]
                                weak_tiles = [
                                    (vx + 1, vy), (vx, vy - 1), (vx + 1, vy - 1),
                                    (vx + 1, vy + 1), (vx + 1, vy + 2),
                                    (vx - 1, vy - 1), (vx - 2, vy - 1)
                                ]
                            elif diag_dir == 'SW':
                                strong_tiles = [(vx + 1, vy), (vx, vy - 1)]
                                weak_tiles = [
                                    (vx - 1, vy), (vx, vy + 1), (vx - 1, vy + 1),
                                    (vx - 1, vy - 1), (vx - 1, vy - 2),
                                    (vx + 1, vy + 1), (vx + 2, vy + 1)
                                ]
                            elif diag_dir == 'SE':
                                strong_tiles = [(vx - 1, vy), (vx, vy - 1)]
                                weak_tiles = [
                                    (vx + 1, vy), (vx, vy + 1), (vx + 1, vy + 1),
                                    (vx + 1, vy - 1), (vx + 1, vy - 2),
                                    (vx - 1, vy + 1), (vx - 2, vy + 1)
                                ]
                            else:
                                strong_tiles, weak_tiles = [], []
                            
                            if (x, y) in strong_tiles or (x, y) in weak_tiles:
                                # Premium global retro checkerboard: no two pink tiles can ever be directly adjacent!
                                factor = 0.8 if (x + y) % 2 == 0 else 0.35
                                wall_color = (
                                    min(255, int(C_WALL[0] * (1-factor) + 180 * factor)),
                                    min(255, int(C_WALL[1] * (1-factor) + 50 * factor)),
                                    min(255, int(C_WALL[2] * (1-factor) + 200 * factor))
                                )
                    
                    pygame.draw.rect(engine.screen, wall_color, rect)

    def draw_portals(self, room):
        """
        Renders regular doors and visually shifted nestled diagonal portals with swirl animations.
        """
        engine = self.engine
        for y in range(ROWS):
            for x in range(COLS):
                rect = (x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                if room.grid[y][x] == 2:
                    is_diag = False
                    diag_dir_found = None
                    for diag_dir in room.diag_doors.keys():
                        if room.get_diag_portal_tile(diag_dir) == (x, y):
                            is_diag = True
                            diag_dir_found = diag_dir
                            break
                    
                    if is_diag:
                        # Draw visual portal nestled inward into the staircase corner wall
                        shift = room.get_diag_visual_shift(diag_dir_found)
                        vx, vy = x + shift[0], y + shift[1]
                        v_rect = (vx * TILE_SIZE, vy * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                        
                        color = C_PORTAL if engine.lockdown_timer <= 0 else (50, 20, 50)
                        pygame.draw.rect(engine.screen, color, v_rect)
                        
                        if engine.lockdown_timer <= 0:
                            center = (vx * TILE_SIZE + TILE_SIZE // 2, vy * TILE_SIZE + TILE_SIZE // 2)
                            r1 = 30 + math.sin(math.radians(room.portal_angle)) * 10
                            r2 = 20 + math.cos(math.radians(room.portal_angle * 1.5)) * 8
                            r3 = 10 + math.sin(math.radians(room.portal_angle * 2.5)) * 5
                            pygame.draw.circle(engine.screen, (180, 100, 255), center, int(r1), 2)
                            pygame.draw.circle(engine.screen, (220, 150, 255), center, int(r2), 2)
                            pygame.draw.circle(engine.screen, (255, 200, 255), center, int(r3), 0)
                    else:
                        # Draw standard edge doors
                        color = C_PORTAL if engine.lockdown_timer <= 0 else (50, 20, 50)
                        pygame.draw.rect(engine.screen, color, rect)
                        if engine.lockdown_timer <= 0:
                            center = (x * TILE_SIZE + TILE_SIZE // 2, y * TILE_SIZE + TILE_SIZE // 2)
                            r1 = 30 + math.sin(math.radians(room.portal_angle)) * 10
                            r2 = 20 + math.cos(math.radians(room.portal_angle * 1.5)) * 8
                            r3 = 10 + math.sin(math.radians(room.portal_angle * 2.5)) * 5
                            pygame.draw.circle(engine.screen, (180, 100, 255), center, int(r1), 2)
                            pygame.draw.circle(engine.screen, (220, 150, 255), center, int(r2), 2)
                            pygame.draw.circle(engine.screen, (255, 200, 255), center, int(r3), 0)

    def draw_lighting_mask(self):
        """
        Creates a dark vignetted screen mask radiating outwards from the player's core coordinates.
        """
        try:
            light_mask = pygame.Surface((WIDTH, HEIGHT))
            light_mask.fill((70, 70, 70))
            for r in range(self.engine.light_radius, 0, -4):
                val = min(255, 70 + int(185 * (1 - r / self.engine.light_radius) ** 1.2))
                pygame.draw.circle(light_mask, (val, val, val), self.engine.player.rect.center, r)
            self.engine.screen.blit(light_mask, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        except pygame.error as e:
            print(f"[ERROR] Failed to draw lighting mask: {e}")

    def draw_hud_panel(self, room):
        """
        Draws the bottom UI panels including player inventories, time, message wrap logs, and maps.
        """
        engine = self.engine
        ui_top_y = HEIGHT - UI_HEIGHT
        
        # 1. Base UI background board
        pygame.draw.rect(engine.screen, (15, 15, 20), (0, ui_top_y, WIDTH, UI_HEIGHT))
        pygame.draw.line(engine.screen, (120, 50, 180), (0, ui_top_y), (WIDTH, ui_top_y), 4)

        # 2. Player vital stats
        info_text = f"Health: {engine.player.health}/{engine.player.max_health}   |   Gold: {engine.coins}   |   Score: {engine.score}"
        info_surf = engine.font.render(info_text, True, C_TEXT)
        engine.screen.blit(info_surf, (25, ui_top_y + 15))

        # 3. Countdown timer
        if hasattr(engine, 'game_timer'):
            mins = int(engine.game_timer // 60)
            secs = int(engine.game_timer % 60)
            timer_text = f"Time: {mins:02d}:{secs:02d}"
            timer_surf = engine.font.render(timer_text, True, (255, 200, 100))
            engine.screen.blit(timer_surf, (25, ui_top_y + 68))

        # 4. Ammunition metrics
        ui_txt2 = engine.font.render(
            f"Arrows: {engine.arrows}   |   Explosive: {engine.explosive_arrows}   |   TNT: {engine.tnt}",
            True, (200, 180, 220)
        )
        engine.screen.blit(ui_txt2, (25, ui_top_y + 45))

        # 5. Adventurer Handbook instruction button
        info_btn_txt = engine.font.render("[I] Game Info", True, (100, 255, 100))
        btn_rect = pygame.Rect(WIDTH - 350, ui_top_y + 45, 120, 30)
        pygame.draw.rect(engine.screen, (20, 50, 20), btn_rect)
        pygame.draw.rect(engine.screen, (100, 255, 100), btn_rect, 2)
        engine.screen.blit(info_btn_txt, (btn_rect.centerx - info_btn_txt.get_width() // 2, btn_rect.centery - info_btn_txt.get_height() // 2))

        # 6. Scrolling log system with 7-word wrap partitioners and hyphenation
        self.draw_scrolling_logs(ui_top_y)

        # 7. Mini Map and Collapse vectors
        self.draw_minimap(ui_top_y)

        # 8. Render active alerts (Lockdowns, chases)
        self.draw_status_alerts(ui_top_y)

        # 9. Warnings prompts
        self.draw_warnings()

    def draw_scrolling_logs(self, ui_top_y):
        """
        Renders HUD message logs wrapping strings and containing hyphenated continuations.
        """
        engine = self.engine
        def wrap_log_lines(messages, font, max_width):
            wrapped = []
            for msg in messages:
                is_warning = msg.startswith(">>>")
                clean_msg = msg.lstrip('>').strip() if is_warning else msg
                for line in clean_msg.split('\n'):
                    for wrapped_line in self.wrap_text(line, font, max_width):
                        wrapped.append((wrapped_line, msg))
            return wrapped

        log_font = engine.sub_font
        text_box_width = 240
        message_box = pygame.Rect(20, ui_top_y + 90, text_box_width, 110)

        pygame.draw.rect(engine.screen, (20, 20, 30), message_box)
        pygame.draw.rect(engine.screen, (100, 100, 120), message_box, 2)

        msg_title = engine.font.render("Messages", True, (180, 180, 180))
        engine.screen.blit(msg_title, (message_box.left + 8, message_box.top + 4))

        normal_lines = wrap_log_lines(engine.message_log, log_font, text_box_width - 16)[-5:]
        msg_start_y = message_box.top + 28
        line_height = log_font.get_height() + 2
        for i, (text, orig_msg) in enumerate(normal_lines):
            color = (255, 230, 100) if orig_msg.startswith(">>>") else (150, 150, 160)
            msg_txt = log_font.render(text, True, color)
            engine.screen.blit(msg_txt, (message_box.left + 8, msg_start_y + (i * line_height)))

    def draw_minimap(self, ui_top_y):
        """
        Renders the active minimap representing room hex grids, collapsing warnings, and alerts.
        """
        engine = self.engine
        mm_x_start = WIDTH - 200
        mm_y_start = ui_top_y + 40
        cell_w, cell_h = 25, 25
        gap = 5

        for gx in range(MAP_COLS):
            for gy in range(MAP_ROWS):
                if not hasattr(engine, 'cave') or (gx, gy) not in getattr(engine, 'cave', {}):
                    continue
                cx = mm_x_start + gx * (cell_w + gap)
                cy = mm_y_start + gy * (cell_h + gap)

                center_x = cx + cell_w // 2
                center_y = cy + cell_h // 2
                r = cell_w // 2 + 1

                # Construct Hexagonal cell border
                hex_points = []
                for i in range(6):
                    angle_rad = math.radians(60 * i + 30)
                    px = center_x + r * math.cos(angle_rad)
                    py = center_y + r * math.sin(angle_rad)
                    hex_points.append((px, py))
                hex_color = (50, 255, 50) if (gx, gy) == engine.wumpus_seen_room else (120, 100, 180)
                pygame.draw.polygon(engine.screen, hex_color, hex_points, 2)

                # Render active player locator
                if (gx, gy) == engine.current_room_id:
                    pygame.draw.circle(engine.screen, (255, 230, 100), (center_x, center_y), 5)

                # Render spotted wumpus checkmark
                if (gx, gy) == engine.wumpus_seen_room:
                    tx = center_x + 5
                    ty = center_y + 4
                    pygame.draw.line(engine.screen, (50, 255, 50), (tx - 3, ty), (tx, ty + 3), 2)
                    pygame.draw.line(engine.screen, (50, 255, 50), (tx, ty + 3), (tx + 4, ty - 4), 2)

        # Proximity alert margin pointers
        if hasattr(engine, 'secrets'):
            for sec in engine.secrets:
                if sec['type'] == 'row':
                    sy = mm_y_start + sec['index'] * (cell_h + gap) + cell_h // 2
                    sx = mm_x_start - 20
                    pygame.draw.polygon(engine.screen, (150, 50, 255), [(sx, sy - 5), (sx + 10, sy), (sx, sy + 5)])
                else:
                    sx = mm_x_start + sec['index'] * (cell_w + gap) + cell_w // 2
                    sy = mm_y_start - 20
                    pygame.draw.polygon(engine.screen, (150, 50, 255), [(sx - 5, sy), (sx + 5, sy), (sx, sy + 10)])

        # Collapse indicator pointers
        if getattr(engine, 'wumpus', None) and engine.wumpus.awake and getattr(engine, 'collapse_stage', 9) < 9:
            if engine.state in ["PLAYING", "TELEPORT_SELECT", "GAMEOVER"]:
                warn_txt = engine.font.render(f"CAVE COLLAPSE IN: {engine.collapse_timer // FPS}s", True, (255, 255, 0))
                engine.screen.blit(warn_txt, (WIDTH // 2 - warn_txt.get_width() // 2, 50))

            if engine.collapse_stage < 4:
                sy = mm_y_start + engine.collapse_stage * (cell_h + gap) + cell_h // 2
                sx = mm_x_start - 20
                pygame.draw.polygon(engine.screen, (255, 255, 0), [(sx, sy - 5), (sx + 10, sy), (sx, sy + 5)])
            else:
                target_x = engine.collapse_stage - 4
                sx = mm_x_start + target_x * (cell_w + gap) + cell_w // 2
                sy = mm_y_start + 4 * (cell_h + gap) + cell_h + 10
                pygame.draw.polygon(engine.screen, (255, 255, 0), [(sx - 5, sy), (sx + 5, sy), (sx, sy - 10)])

    def draw_status_alerts(self, ui_top_y):
        """
        Renders Wumpus lockdown and chase alert indicators.
        """
        engine = self.engine
        if engine.lockdown_timer > 0:
            fight_txt = engine.font.render(f"LOCKDOWN: {engine.lockdown_timer // FPS}s | WUMPUS HP: {engine.wumpus.hp}", True, (255, 60, 60))
            engine.screen.blit(fight_txt, (WIDTH - 20 - fight_txt.get_width(), ui_top_y + 15))
        elif engine.wumpus.awake:
            dist_x = abs(engine.wumpus_grid_pos[0] - engine.current_room_id[0])
            dist_y = abs(engine.wumpus_grid_pos[1] - engine.current_room_id[1])
            dist = dist_x + dist_y
            status_txt = engine.font.render(f"WUMPUS HP: {engine.wumpus.hp} | CHASING (Dist: {dist})", True, (255, 100, 100))
            engine.screen.blit(status_txt, (WIDTH - 20 - status_txt.get_width(), ui_top_y + 15))

    def draw_warnings(self):
        """
        Renders overlapping warning logs (TNT, arrows, shop, alerts).
        """
        engine = self.engine
        if getattr(engine, 'warning_timer', 0) > 0 and engine.warning_messages:
            warning_lines = engine.warning_messages[-4:]
            warning_font = engine.warning_font
            warning_height = 18 + len(warning_lines) * (warning_font.get_height() + 6)
            warning_width = min(WIDTH - 120, max(warning_font.size(line)[0] for line in warning_lines) + 32)
            warning_surf = pygame.Surface((warning_width, warning_height), pygame.SRCALPHA)
            warning_surf.fill((20, 20, 30, 220))
            pygame.draw.rect(warning_surf, (255, 180, 100), warning_surf.get_rect(), 2)
            for i, line in enumerate(warning_lines):
                warn_txt = warning_font.render(line, True, (255, 230, 160))
                warning_surf.blit(warn_txt, (16, 10 + i * (warning_font.get_height() + 6)))
            engine.screen.blit(warning_surf, ((WIDTH - warning_width) // 2, 80))

    def draw_overlay_screens(self, room):
        """
        Dispatches rendering to active modal screens and overlay panels.
        """
        engine = self.engine
        
        # 1. Weapon Shop
        if engine.state == "SHOP":
            self.draw_shop_screen()

        # 2. Trivia Prompt Challenges
        elif engine.state in ["TRIVIA", "PIT_TRIVIA"]:
            self.draw_trivia_screen()

        # 3. Wumpus Prompt Modal
        elif engine.state == "WUMPUS_PROMPT":
            self.draw_wumpus_prompt_screen()

        # 4. GameOver & Victory Panels
        elif engine.state in ["GAMEOVER", "VICTORY"]:
            self.draw_game_over_screen()

        # 5. Minimap Teleport Overlay
        elif engine.state == "TELEPORT_SELECT":
            self.draw_teleport_select_screen()

        # 6. Handbook Rules Pages
        elif engine.state == "INFO":
            self.draw_handbook_screen()

        # 7. Pause overlay
        elif engine.state == "PAUSED":
            self.draw_pause_screen()

    def draw_shop_screen(self):
        """
        Blurs backdrop and draws Weapons Dealer shop panels.
        """
        self.apply_background_blur()
        self.engine.shop.draw(self.engine.screen, self.engine)

    def draw_trivia_screen(self):
        """
        Draws online/offline trivia puzzles, hints, character reveals, and answers options.
        """
        engine = self.engine
        self.apply_background_blur()
        overlay = pygame.Surface((WIDTH, HEIGHT))
        
        if engine.state == "PIT_TRIVIA":
            overlay.set_alpha(180)
            overlay.fill((20, 10, 30))
        else:
            overlay.set_alpha(200)
            overlay.fill((15, 10, 20))
        engine.screen.blit(overlay, (0, 0))

        if engine.state == "PIT_TRIVIA":
            warning_txt = engine.big_font.render("PORTAL MALFUNCTION! YOU FELL INTO A PIT!", True, (255, 60, 60))
            engine.screen.blit(warning_txt, (WIDTH // 2 - warning_txt.get_width() // 2, HEIGHT // 3 - 100))
            t_esc = engine.font.render("Failing this challenge will result in Game Over!", True, (255, 120, 120))
        else:
            t_esc = engine.font.render("Press ESC to exit trivia", True, (150, 150, 150))

        if engine.trivia_item_buying in ["Normal Arrow Pack (30)", "Small Arrow Pack (5)"]:
            q_asked = getattr(engine, 'trivia_questions_asked', 0)
            max_str = getattr(engine, 'trivia_max_consecutive_correct', 0)
            t_title = engine.big_font.render(f"ARROW CHALLENGE: Q: {q_asked}/3 | Streak: {max_str}/2", True, (100, 255, 100))
        else:
            t_title = engine.big_font.render(f"TRIVIA CHALLENGE: {engine.trivia_current_streak}/{engine.trivia_target_streak}", True, (255, 100, 100))

        q_text = f"QUESTION: {engine.current_q['q']}"
        lines = self.wrap_text(q_text, engine.font, WIDTH - 80)
        engine.screen.blit(t_title, (WIDTH // 2 - t_title.get_width() // 2, HEIGHT // 3 - 50))

        y_offset = HEIGHT // 3 + 40
        line_height = engine.font.get_height() + 5
        for line in lines:
            t_line = engine.font.render(line, True, (180, 200, 255))
            engine.screen.blit(t_line, (WIDTH // 2 - t_line.get_width() // 2, y_offset))
            y_offset += line_height

        engine.screen.blit(t_esc, (WIDTH // 2 - t_esc.get_width() // 2, y_offset + 10))
        y_offset += line_height + 25

        # Hint purchases and text typewriter tick revealers
        hint_instr = engine.font.render("Press H for a hint (Cost: 1 Gold)", True, (200, 180, 100))
        engine.screen.blit(hint_instr, (WIDTH // 2 - hint_instr.get_width() // 2, y_offset))
        y_offset += line_height + 8

        if getattr(engine, 'current_hint', None):
            full_hint = engine.current_hint or ''
            engine.hint_reveal_tick = getattr(engine, 'hint_reveal_tick', 0) + 1
            REVEAL_SPEED = 2
            if engine.hint_reveal_tick % REVEAL_SPEED == 0 and getattr(engine, 'hint_reveal_index', 0) < len(full_hint):
                engine.hint_reveal_index = getattr(engine, 'hint_reveal_index', 0) + 1

            visible_text = full_hint[:getattr(engine, 'hint_reveal_index', 0)]
            hint_lines = self.wrap_text(visible_text, engine.font, WIDTH - 240)
            for hline in hint_lines:
                hint_surf = engine.font.render(hline, True, (200, 220, 180))
                engine.screen.blit(hint_surf, (WIDTH // 2 - hint_surf.get_width() // 2, y_offset))
                y_offset += engine.font.get_height() + 4
            y_offset += 6

        # Answer Option lists
        for i, opt in enumerate(engine.current_q['opts']):
            opt_str = f"[{i+1}] {opt}"
            o_lines = self.wrap_text(opt_str, engine.font, WIDTH - 240)
            for o_line in o_lines:
                o_txt = engine.font.render(o_line, True, (220, 220, 220))
                engine.screen.blit(o_txt, (120, y_offset))
                y_offset += line_height
            y_offset += 5

    def draw_wumpus_prompt_screen(self):
        """
        Displays prompt overlay warning that player is entering Wumpus room.
        """
        engine = self.engine
        self.apply_background_blur()
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(180)
        overlay.fill((30, 0, 0))
        engine.screen.blit(overlay, (0, 0))
        p_title = engine.big_font.render("WUMPUS ENCOUNTERED!", True, (255, 50, 50))
        p_sub = engine.font.render("[1] Retreat (Requires 5 Gold & Trivia)   |   [2] Stay and fight (Wakes up in 3s)", True, (200, 200, 200))
        engine.screen.blit(p_title, (WIDTH // 2 - p_title.get_width() // 2, HEIGHT // 2 - 50))
        engine.screen.blit(p_sub, (WIDTH // 2 - p_sub.get_width() // 2, HEIGHT // 2 + 20))

    def draw_game_over_screen(self):
        """
        Renders game over stats cards, performance formulas, and interactive leaderboards.
        """
        engine = self.engine
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(235)
        overlay.fill((10, 8, 15))
        engine.screen.blit(overlay, (0, 0))

        end_color = (255, 60, 60) if engine.state == "GAMEOVER" else (100, 255, 100)
        end_title = "DEFEAT - YOU DIED" if engine.state == "GAMEOVER" else "VICTORY - WUMPUS SLAIN!"
        end_txt = engine.big_font.render(end_title, True, end_color)
        engine.screen.blit(end_txt, (WIDTH // 2 - end_txt.get_width() // 2, 30))

        if engine.state == "GAMEOVER" and getattr(engine, 'death_reason', ''):
            reason_txt = engine.font.render(engine.death_reason, True, (255, 150, 150))
            engine.screen.blit(reason_txt, (WIDTH // 2 - reason_txt.get_width() // 2, 65))

        # 1. Performance breakdown scorecard
        if not getattr(engine, 'score_saved', False):
            n_turns = engine.turns
            g_coins = engine.coins
            a_arrows = engine.arrows + engine.explosive_arrows
            w_bonus = 50 if engine.state == "VICTORY" else 0
            final_score = 100 - n_turns + g_coins + 5 * a_arrows + w_bonus

            card_rect = pygame.Rect(WIDTH // 2 - 250, 90, 500, 420)
            pygame.draw.rect(engine.screen, (20, 15, 30), card_rect)
            pygame.draw.rect(engine.screen, (150, 80, 255), card_rect, 2)

            breakdown_title = engine.font.render("--- GAME OVERALL SCORE ---", True, (255, 200, 50))
            engine.screen.blit(breakdown_title, (WIDTH // 2 - breakdown_title.get_width() // 2, 105))

            stats = [
                f"• Turns Taken (N)       :  {n_turns}  (-{n_turns} pts)",
                f"• Gold Coins Left (G)   :  {g_coins}  (+{g_coins} pts)",
                f"• Arrows Left (A)       :  {a_arrows}  (+{5 * a_arrows} pts)",
                f"• Wumpus Killed (W)     :  {w_bonus} pts",
                "",
                "Equation: 100 - N + G + (5 * A) + W",
                f"FINAL SCORE             :  {final_score} PTS"
            ]

            for i, st in enumerate(stats):
                color = (100, 255, 100) if "FINAL SCORE" in st else ((200, 200, 220) if st else (150, 150, 150))
                bold_font = engine.big_font if "FINAL SCORE" in st else engine.font
                st_surf = bold_font.render(st, True, color)
                engine.screen.blit(st_surf, (WIDTH // 2 - st_surf.get_width() // 2, 140 + i * 24))

            pygame.draw.line(engine.screen, (100, 80, 150), (WIDTH // 2 - 200, 325), (WIDTH // 2 + 200, 325), 1)

            prompt_txt = engine.font.render("ENTER YOUR NAME FOR LEADERBOARD:", True, (200, 180, 255))
            engine.screen.blit(prompt_txt, (WIDTH // 2 - prompt_txt.get_width() // 2, 345))

            input_rect = pygame.Rect(WIDTH // 2 - 160, 375, 320, 36)
            pygame.draw.rect(engine.screen, (30, 25, 45), input_rect)
            pygame.draw.rect(engine.screen, (150, 100, 255), input_rect, 2)

            cursor = "_" if (pygame.time.get_ticks() // 400) % 2 == 0 else ""
            typed_name = engine.player_name_input + cursor
            name_surf = engine.font.render(typed_name, True, (255, 255, 255))
            engine.screen.blit(name_surf, (input_rect.centerx - name_surf.get_width() // 2, input_rect.centery - name_surf.get_height() // 2))

            sub_txt = engine.font.render("Press ENTER to submit and view high scores", True, (150, 150, 150))
            engine.screen.blit(sub_txt, (WIDTH // 2 - sub_txt.get_width() // 2, 430))
        
        # 2. Leaderboard Scoreboard Table
        else:
            lb_title = engine.big_font.render("--- TOP 10 LEADERBOARD ---", True, (255, 215, 0))
            engine.screen.blit(lb_title, (WIDTH // 2 - lb_title.get_width() // 2, 75))

            box_rect = pygame.Rect(50, 115, WIDTH - 100, 360)
            pygame.draw.rect(engine.screen, (25, 20, 35), box_rect)
            pygame.draw.rect(engine.screen, (255, 215, 0), box_rect, 2)

            headers = ["Rank", "Player Name", "Score", "Turns (N)", "Gold (G)", "Arrows (A)", "Wumpus (W)", "Cave"]
            x_positions = [70, 130, 270, 360, 450, 530, 610, 680]

            for h, x in zip(headers, x_positions):
                h_surf = engine.font.render(h, True, (255, 180, 100))
                engine.screen.blit(h_surf, (x, 125))

            pygame.draw.line(engine.screen, (150, 120, 255), (60, 150), (WIDTH - 60, 150), 2)

            hs_list = getattr(engine, 'high_scores', [])
            for i in range(10):
                y_pos = 160 + i * 26
                if i % 2 == 0:
                    row_bg = pygame.Surface((WIDTH - 120, 22))
                    row_bg.set_alpha(30)
                    row_bg.fill((150, 100, 255))
                    engine.screen.blit(row_bg, (60, y_pos - 2))

                if i < len(hs_list):
                    item = hs_list[i]
                    row_data = [
                        f"#{i+1}",
                        str(item["name"]),
                        str(item["score"]),
                        str(item["turns"]),
                        str(item["gold"]),
                        str(item["arrows"]),
                        str(item["wumpus_killed"]),
                        str(item["cave"])
                    ]
                else:
                    row_data = [f"#{i+1}", "---", "---", "---", "---", "---", "---", "---"]

                for val, x in zip(row_data, x_positions):
                    color = (100, 255, 100) if i == 0 and len(hs_list) > 0 else (240, 240, 240)
                    val_surf = engine.font.render(val, True, color)
                    engine.screen.blit(val_surf, (x, y_pos))

            rst_txt = engine.big_font.render("Press 'R' to Return to Menu", True, (255, 255, 255))
            engine.screen.blit(rst_txt, (WIDTH // 2 - rst_txt.get_width() // 2, 500))

    def draw_teleport_select_screen(self):
        """
        Renders teleport directions panel overlay.
        """
        engine = self.engine
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(150)
        overlay.fill((0, 0, 50))
        engine.screen.blit(overlay, (0, 0))
        prompt_txt = engine.big_font.render("CLICK A CAVE ON MINIMAP TO TELEPORT!", True, (100, 255, 100))
        engine.screen.blit(prompt_txt, (WIDTH // 2 - prompt_txt.get_width() // 2, HEIGHT // 3))

    def draw_handbook_screen(self):
        """
        Renders Adventurer handbook tabbed layout rules pages.
        """
        engine = self.engine
        self.apply_background_blur()
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(240)
        overlay.fill((15, 10, 25))
        engine.screen.blit(overlay, (0, 0))

        title_txt = engine.big_font.render("--- ADVENTURER'S HANDBOOK ---", True, (240, 200, 100))
        engine.screen.blit(title_txt, (WIDTH // 2 - title_txt.get_width() // 2, 40))

        tab1_rect = pygame.Rect(60, 110, 210, 40)
        tab2_rect = pygame.Rect(295, 110, 210, 40)
        tab3_rect = pygame.Rect(530, 110, 210, 40)

        t1_bg = (50, 40, 80) if engine.info_tab == "INSTRUCTIONS" else (30, 25, 45)
        t1_border = (180, 100, 255) if engine.info_tab == "INSTRUCTIONS" else (100, 80, 130)
        t1_text_color = (255, 255, 255) if engine.info_tab == "INSTRUCTIONS" else (180, 180, 180)

        t2_bg = (50, 40, 80) if engine.info_tab == "STATS" else (30, 25, 45)
        t2_border = (180, 100, 255) if engine.info_tab == "STATS" else (100, 80, 130)
        t2_text_color = (255, 255, 255) if engine.info_tab == "STATS" else (180, 180, 180)

        t3_bg = (50, 40, 80) if engine.info_tab == "KEYBINDS" else (30, 25, 45)
        t3_border = (180, 100, 255) if engine.info_tab == "KEYBINDS" else (100, 80, 130)
        t3_text_color = (255, 255, 255) if engine.info_tab == "KEYBINDS" else (180, 180, 180)

        pygame.draw.rect(engine.screen, t1_bg, tab1_rect)
        pygame.draw.rect(engine.screen, t1_border, tab1_rect, 2)
        t1_txt = engine.font.render("[1] GAMEPLAY RULES", True, t1_text_color)
        engine.screen.blit(t1_txt, (tab1_rect.centerx - t1_txt.get_width() // 2, tab1_rect.centery - t1_txt.get_height() // 2))

        pygame.draw.rect(engine.screen, t2_bg, tab2_rect)
        pygame.draw.rect(engine.screen, t2_border, tab2_rect, 2)
        t2_txt = engine.font.render("[2] STATS & SPECS", True, t2_text_color)
        engine.screen.blit(t2_txt, (tab2_rect.centerx - t2_txt.get_width() // 2, tab2_rect.centery - t2_txt.get_height() // 2))

        pygame.draw.rect(engine.screen, t3_bg, tab3_rect)
        pygame.draw.rect(engine.screen, t3_border, tab3_rect, 2)
        t3_txt = engine.font.render("[3] KEYBINDS & HELP", True, t3_text_color)
        engine.screen.blit(t3_txt, (tab3_rect.centerx - t3_txt.get_width() // 2, tab3_rect.centery - t3_txt.get_height() // 2))

        content_rect = pygame.Rect(60, 170, WIDTH - 120, HEIGHT - 280)
        pygame.draw.rect(engine.screen, (25, 20, 35), content_rect)
        pygame.draw.rect(engine.screen, (120, 50, 180), content_rect, 2)

        if engine.info_tab == "INSTRUCTIONS":
            lines = [
                "Welcome to Hunt the Wumpus! Your mission is to locate and defeat the beast.",
                "",
                "• Sleeping Beast: Wumpus starts asleep. Entering its room prompts Retreat/Stay.",
                "  - Retreat: Costs 5 Gold & Trivia. Safely sends you back to your previous room!",
                "  - Stay/Fail: Wumpus wakes up. You are locked in, and the Wumpus hunts you down!",
                "• Dynamic Pits: Pitch black pits are scattered throughout the cave system.",
                "  - Pit Chance: 5% on Easy | 8% on Medium | 11% on Hard.",
                "  - Falling in: Malfunctions portal, consumes 5 Gold & triggers a Trivia Escape.",
                "  - Safe Start: The first 3 rooms you visit are guaranteed to be 100% pit-free!",
                "• Cave Collapse: 40s after Wumpus wakes up, outer rooms collapse sequentially.",
                "  - Yellow Arrows: Show collapsing rooms on the minimap. Get out in time!",
                "• Weapons Dealer: Open the shop [E] in safe rooms to buy weapons and upgrades.",
                "  - Secrets Upgrade: Reveals proximity arrows showing if Wumpus/Bat/Pit is 1 room away.",
                "• Wumpus Secrets: Purchasing a Wumpus hint reveals its grid proximity.",
                "  - Map Arrows: A purple arrow appears on the top/left margins of your minimap.",
                "  - Interpretation: The Wumpus lies within 3 columns (for top arrows) or 3 rows",
                "    (for left arrows) of the indicated line. Multiple hints narrow down its exact room!",
                "  - Redundancy Block: If you already know the Wumpus's exact room (e.g. from retreat),",
                "    the shop will block you from buying secrets so you do not waste gold!"
            ]
        elif engine.info_tab == "STATS":
            lines = [
                "Dungeon Entity Stats, Weapon Specs, & Game Mechanics:",
                "",
                "• Wumpus: 30 HP (Easy) | 50 HP (Medium) | 75 HP (Hard). Deals 8 touch damage.",
                "  - Spawns gold drops every 6s, and spawns new swarms of enemies every 10s.",
                "• Super Bats: 2 majestic golden bats reside in the cave. Smoothly chase you.",
                "  - Has 5 HP. Defeating it awards 15 pts and permanently clears the hazard.",
                "  - If it touches you, it picks you up and teleports you to a random safe room.",
                "• Dungeon Spiders: Small spiders (1 HP, 1 touch dmg) | Big spiders (2 HP, 2 touch dmg).",
                "• Arsenal & Damage Specs:",
                "  - Normal Arrow: Deals 2 DMG to Wumpus, 1 DMG to Spiders/Bats. Direct shot.",
                "  - Explosive Arrow: 60px radius. Kills 4 big / 6 small spiders. Deals 3 DMG to Wumpus.",
                "  - TNT: 150px radius. Kills up to 15 spiders in room. Deals 8 DMG to Wumpus.",
                "• Scoring Formula: Score = 100 - Turns + Gold + 5 * Arrows + Wumpus Killed Bonus (50 pts)",
                "  - Speed Bonus: Complete under 2/5/10 min to get a multiplier on your final score!"
            ]
        else:
            lines = [
                "Master the keys to survive the cave hazards:",
                "",
                "• W, A, S, D / Arrow Keys  : Move Player around the room",
                "• SHIFT                    : Shoot Normal Arrow in Player's current facing direction",
                "• CTRL                     : Shoot Explosive Arrow in Player's current facing direction",
                "• Q                        : Throw TNT in Player's current facing direction",
                "• E                        : Open Weapons Dealer Shop in safe rooms",
                "• I                         : Open / Close this Adventurer's Handbook",
                "• 1, 2, 3, 4                : Select Trivia Answers in Trivia/Pit prompts",
                "• Click Minimap Cell        : Teleport to selected cave (when Teleport active)",
                "• ESC                       : Exit menus or close prompts",
                "• R                         : Restart game (on GameOver / Victory screens)"
            ]

        wrapped_lines_data = []
        for line in lines:
            sub_lines = self.wrap_text(line, engine.handbook_font, WIDTH - 200)
            for sub in sub_lines:
                wrapped_lines_data.append((sub, line))

        for idx, (sub_line, orig_line) in enumerate(wrapped_lines_data):
            bullet_color = (240, 240, 245) if "•" in orig_line or "  -" in orig_line else (200, 200, 210)
            if orig_line.startswith("•") or orig_line.startswith("  -"):
                x_pos = 100 if sub_line != orig_line and not sub_line.startswith("  -") else 80
                line_surf = engine.handbook_font.render(sub_line, True, (220, 200, 255))
            elif orig_line.startswith("Welcome") or orig_line.startswith("Master") or orig_line.startswith("Dungeon"):
                x_pos = 80
                line_surf = engine.handbook_font.render(sub_line, True, (100, 255, 100))
            else:
                x_pos = 80
                line_surf = engine.handbook_font.render(sub_line, True, bullet_color)

            y_pos = 190 + idx * 24
            if y_pos < HEIGHT - 120:
                engine.screen.blit(line_surf, (x_pos, y_pos))

        footer_txt = engine.font.render("Press 'I', ESC, or click outside to return to the game", True, (150, 150, 150))
        engine.screen.blit(footer_txt, (WIDTH // 2 - footer_txt.get_width() // 2, HEIGHT - 85))

    def draw_pause_screen(self):
        """
        Renders a heavily blurred pause screen overlay with elegant click/key interactive buttons.
        """
        engine = self.engine
        self.apply_background_blur()
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(200)
        overlay.fill((10, 10, 15))
        engine.screen.blit(overlay, (0, 0))

        title_text = engine.big_font.render("GAME PAUSED", True, C_GOLD)
        engine.screen.blit(title_text, (WIDTH // 2 - title_text.get_width() // 2, HEIGHT // 3 - 50))

        options = [
            "[1] Resume Game (or P / ESC)",
            "[2] Return to Main Menu",
            "[3] Restart Level"
        ]

        panel_width = 400
        panel_height = 50
        start_y = HEIGHT // 3 + 30
        spacing = 70

        mx, my = pygame.mouse.get_pos()

        for i, opt in enumerate(options):
            x = WIDTH // 2 - panel_width // 2
            y = start_y + i * spacing
            btn_rect = pygame.Rect(x, y, panel_width, panel_height)

            is_hovered = btn_rect.collidepoint(mx, my)
            bg_color = (25, 25, 35) if is_hovered else (20, 20, 25)
            border_color = (62, 203, 114) if is_hovered else (141, 74, 212)

            pygame.draw.rect(engine.screen, bg_color, btn_rect, border_radius=8)
            pygame.draw.rect(engine.screen, border_color, btn_rect, width=2, border_radius=8)

            text_color = (255, 255, 255) if is_hovered else (200, 200, 210)
            text_surf = engine.font.render(opt, True, text_color)
            engine.screen.blit(text_surf, (btn_rect.centerx - text_surf.get_width() // 2, btn_rect.centery - text_surf.get_height() // 2))
