from collections import deque
import math
import sys
import pygame

# --- Configuration ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
HALF_HEIGHT = SCREEN_HEIGHT // 2
FPS = 60

# Map settings (1 = red wall, 2 = blue wall, 0 = empty space)
WORLD_MAP = [
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
    [1, 0, 2, 2, 0, 0, 0, 1, 0, 2, 0, 1],
    [1, 0, 2, 0, 0, 0, 0, 1, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 1],
    [1, 0, 1, 0, 0, 0, 0, 0, 0, 2, 0, 1],
    [1, 0, 1, 1, 0, 2, 0, 0, 0, 0, 0, 1],
    [1, 0, 0, 0, 0, 2, 0, 0, 1, 0, 0, 1],
    [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
]
TILE_SIZE = 64

# Raycasting settings
FOV = math.pi / 3  # 60 degrees
HALF_FOV = FOV / 2
NUM_RAYS = 200
DELTA_ANGLE = FOV / NUM_RAYS
MAX_DEPTH = 800
SCALE = SCREEN_WIDTH // NUM_RAYS
DIST_PROJ_PLANE = (SCREEN_WIDTH / 2) / math.tan(HALF_FOV)


def create_enemy_sprites():
    """Generates procedural 64x64 transparent sprites (normal, hit, defeated)."""
    size = 64

    # 1. Normal Enemy Sprite
    normal = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.ellipse(normal, (50, 160, 70), (14, 16, 36, 44))  # Torso
    pygame.draw.circle(normal, (70, 200, 90), (32, 16), 12)  # Head
    pygame.draw.circle(normal, (255, 40, 40), (28, 14), 3)  # Left eye
    pygame.draw.circle(normal, (255, 40, 40), (36, 14), 3)  # Right eye
    pygame.draw.rect(normal, (35, 110, 50), (18, 52, 10, 12))  # Left leg
    pygame.draw.rect(normal, (35, 110, 50), (36, 52, 10, 12))  # Right leg

    # 2. Hit Flash Sprite
    hit = normal.copy()
    hit.fill((255, 255, 255, 180), special_flags=pygame.BLEND_RGBA_ADD)

    # 3. Defeated Sprite
    dead = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.ellipse(dead, (40, 120, 55), (8, 48, 48, 14))
    pygame.draw.circle(dead, (180, 30, 30), (24, 54), 5)

    return normal, hit, dead


def bfs_next_step(start_grid, goal_grid):
    """Finds the next grid cell along the shortest path from start to goal."""
    if start_grid == goal_grid:
        return goal_grid

    rows, cols = len(WORLD_MAP), len(WORLD_MAP[0])
    queue = deque([start_grid])
    came_from = {start_grid: None}

    while queue:
        curr = queue.popleft()
        if curr == goal_grid:
            break

        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = curr[0] + dr, curr[1] + dc
            if 0 <= nr < rows and 0 <= nc < cols and WORLD_MAP[nr][nc] == 0:
                if (nr, nc) not in came_from:
                    came_from[(nr, nc)] = curr
                    queue.append((nr, nc))

    if goal_grid not in came_from:
        return start_grid

    # Backtrack from goal to find the immediate next tile
    step = goal_grid
    while came_from[step] != start_grid:
        step = came_from[step]
    return step


class Enemy:

    def __init__(self, grid_r, grid_c, sprites):
        self.x = (grid_c + 0.5) * TILE_SIZE
        self.y = (grid_r + 0.5) * TILE_SIZE
        self.speed = 1.35
        self.hp = 3
        self.alive = True
        self.hit_timer = 0
        self.attack_cooldown = 0
        self.sprites = sprites  # (normal, hit, dead)

    def update(self, px, py):
        if self.hit_timer > 0:
            self.hit_timer -= 1
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1

        if not self.alive:
            return 0  # Damage dealt to player

        dx = px - self.x
        dy = py - self.y
        dist = math.hypot(dx, dy)

        # Attack player if close enough
        if dist < 42:
            if self.attack_cooldown == 0:
                self.attack_cooldown = 50
                return 10
            return 0

        # Use BFS to navigate around walls toward the player
        my_grid = (int(self.y // TILE_SIZE), int(self.x // TILE_SIZE))
        player_grid = (int(py // TILE_SIZE), int(px // TILE_SIZE))
        next_r, next_c = bfs_next_step(my_grid, player_grid)

        target_x = (next_c + 0.5) * TILE_SIZE
        target_y = (next_r + 0.5) * TILE_SIZE

        move_dx = target_x - self.x
        move_dy = target_y - self.y
        step_dist = math.hypot(move_dx, move_dy)

        if step_dist > 0:
            nx = self.x + (move_dx / step_dist) * self.speed
            ny = self.y + (move_dy / step_dist) * self.speed
            if can_move(nx, self.y, margin=14):
                self.x = nx
            if can_move(self.x, ny, margin=14):
                self.y = ny

        return 0

    def take_damage(self, amount=1):
        if not self.alive:
            return
        self.hp -= amount
        self.hit_timer = 6
        if self.hp <= 0:
            self.alive = False


def has_line_of_sight(x1, y1, x2, y2):
    """Checks if a straight line between two points is free of walls."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = int(dist // 8)
    for i in range(1, steps):
        t = i / steps
        cx = x1 + (x2 - x1) * t
        cy = y1 + (y2 - y1) * t
        col = int(cx // TILE_SIZE)
        row = int(cy // TILE_SIZE)
        if WORLD_MAP[row][col] != 0:
            return False
    return True


def cast_rays(screen, px, py, p_angle):
    """Casts wall rays and returns a z-buffer list of wall depths."""
    z_buffer = [MAX_DEPTH] * NUM_RAYS
    start_angle = p_angle - HALF_FOV

    for ray in range(NUM_RAYS):
        cur_angle = start_angle + ray * DELTA_ANGLE
        sin_a = math.sin(cur_angle)
        cos_a = math.cos(cur_angle)

        for depth in range(1, MAX_DEPTH, 2):
            target_x = px + depth * cos_a
            target_y = py + depth * sin_a

            col = int(target_x // TILE_SIZE)
            row = int(target_y // TILE_SIZE)

            if 0 <= row < len(WORLD_MAP) and 0 <= col < len(WORLD_MAP[0]):
                wall_type = WORLD_MAP[row][col]
                if wall_type != 0:
                    corrected_depth = depth * math.cos(p_angle - cur_angle)
                    z_buffer[ray] = corrected_depth
                    proj_height = (TILE_SIZE * DIST_PROJ_PLANE) / (
                        corrected_depth + 0.0001
                    )

                    shade = max(0.15, min(1.0, 220 / (corrected_depth + 1)))
                    if wall_type == 1:
                        color = (
                            int(180 * shade),
                            int(40 * shade),
                            int(40 * shade),
                        )
                    else:
                        color = (
                            int(60 * shade),
                            int(110 * shade),
                            int(180 * shade),
                        )

                    pygame.draw.rect(
                        screen,
                        color,
                        (
                            ray * SCALE,
                            HALF_HEIGHT - proj_height // 2,
                            SCALE + 1,
                            proj_height,
                        ),
                    )
                    break
    return z_buffer


def draw_sprites(screen, px, py, p_angle, enemies, z_buffer):
    """Projects and renders 2D enemy sprites sorted back-to-front."""
    sprite_list = []
    for enemy in enemies:
        dx = enemy.x - px
        dy = enemy.y - py
        dist = math.hypot(dx, dy)

        # Angle relative to player's view direction
        theta = math.atan2(dy, dx)
        delta_angle = theta - p_angle
        while delta_angle > math.pi:
            delta_angle -= 2 * math.pi
        while delta_angle < -math.pi:
            delta_angle += 2 * math.pi

        sprite_list.append((dist, delta_angle, enemy))

    # Painter's algorithm: draw farthest sprites first
    sprite_list.sort(key=lambda item: item[0], reverse=True)

    for dist, delta_angle, enemy in sprite_list:
        if abs(delta_angle) > HALF_FOV + 0.3 or dist < 16:
            continue

        perp_dist = dist * math.cos(delta_angle)
        if perp_dist <= 0.5:
            continue

        proj_size = int((TILE_SIZE * DIST_PROJ_PLANE) / perp_dist)
        screen_x = int(
            (SCREEN_WIDTH / 2) + math.tan(delta_angle) * DIST_PROJ_PLANE
        )
        sprite_left = screen_x - proj_size // 2
        sprite_top = HALF_HEIGHT - proj_size // 2

        # Pick active sprite state
        if not enemy.alive:
            base_surf = enemy.sprites[2]
        elif enemy.hit_timer > 0:
            base_surf = enemy.sprites[1]
        else:
            base_surf = enemy.sprites[0]

        scaled_surf = pygame.transform.scale(base_surf, (proj_size, proj_size))

        # Apply distance shading
        shade = max(50, min(255, int(255 * (240 / (perp_dist + 1)))))
        scaled_surf.fill(
            (shade, shade, shade, 255), special_flags=pygame.BLEND_RGBA_MULT
        )

        # Render vertical strips checked against the wall z-buffer
        strip_step = SCALE
        for sx in range(0, proj_size, strip_step):
            screen_col = sprite_left + sx
            if 0 <= screen_col < SCREEN_WIDTH:
                ray_idx = min(NUM_RAYS - 1, screen_col // SCALE)
                if perp_dist < z_buffer[ray_idx]:
                    screen.blit(
                        scaled_surf,
                        (screen_col, sprite_top),
                        (sx, 0, strip_step, proj_size),
                    )


def fire_weapon(px, py, p_angle, enemies):
    """Hitscan check: damages the closest visible enemy near the crosshair."""
    best_target = None
    best_dist = MAX_DEPTH

    for enemy in enemies:
        if not enemy.alive:
            continue

        dx = enemy.x - px
        dy = enemy.y - py
        dist = math.hypot(dx, dy)

        theta = math.atan2(dy, dx)
        angle_diff = theta - p_angle
        while angle_diff > math.pi:
            angle_diff -= 2 * math.pi
        while angle_diff < -math.pi:
            angle_diff += 2 * math.pi

        # Angular width of the enemy hitbox scales with distance
        hit_tolerance = math.atan2(24, dist)
        if abs(angle_diff) <= hit_tolerance and dist < best_dist:
            if has_line_of_sight(px, py, enemy.x, enemy.y):
                best_dist = dist
                best_target = enemy

    if best_target:
        best_target.take_damage(1)


def draw_weapon_and_hud(screen, firing_timer, hp, enemies):
    # Crosshair
    cx, cy = SCREEN_WIDTH // 2, HALF_HEIGHT
    pygame.draw.line(screen, (0, 255, 0), (cx - 8, cy), (cx + 8, cy), 2)
    pygame.draw.line(screen, (0, 255, 0), (cx, cy - 8), (cx, cy + 8), 2)

    # Weapon
    recoil = 15 if firing_timer > 0 else 0
    gun_w, gun_h = 90, 140
    gun_x = (SCREEN_WIDTH // 2) - (gun_w // 2)
    gun_y = SCREEN_HEIGHT - gun_h + recoil

    if firing_timer > 0:
        pygame.draw.circle(
            screen, (255, 220, 50), (SCREEN_WIDTH // 2, gun_y - 10), 35
        )
        pygame.draw.circle(
            screen, (255, 100, 0), (SCREEN_WIDTH // 2, gun_y - 10), 20
        )

    pygame.draw.rect(screen, (50, 50, 55), (gun_x + 25, gun_y - 20, 40, 60))
    pygame.draw.rect(screen, (30, 30, 35), (gun_x, gun_y + 20, gun_w, gun_h))
    pygame.draw.rect(screen, (90, 90, 100), (gun_x + 38, gun_y - 20, 14, 120))

    # Status text
    font = pygame.font.SysFont("monospace", 22, bold=True)
    alive_count = sum(1 for e in enemies if e.alive)
    hud_text = font.render(
        f"HP: {hp}%   ENEMIES: {alive_count}", True, (240, 240, 240)
    )
    screen.blit(hud_text, (16, SCREEN_HEIGHT - 36))


def draw_minimap(screen, px, py, p_angle, enemies):
    map_scale = 0.2
    tile_s = int(TILE_SIZE * map_scale)

    for r, row in enumerate(WORLD_MAP):
        for c, tile in enumerate(row):
            color = (120, 120, 120) if tile else (20, 20, 20)
            pygame.draw.rect(
                screen,
                color,
                (c * tile_s + 10, r * tile_s + 10, tile_s - 1, tile_s - 1),
            )

    # Enemies on minimap
    for enemy in enemies:
        if enemy.alive:
            ex = int(enemy.x * map_scale) + 10
            ey = int(enemy.y * map_scale) + 10
            pygame.draw.circle(screen, (255, 50, 50), (ex, ey), 3)

    # Player on minimap
    mx = int(px * map_scale) + 10
    my = int(py * map_scale) + 10
    pygame.draw.circle(screen, (0, 255, 0), (mx, my), 4)
    pygame.draw.line(
        screen,
        (0, 255, 0),
        (mx, my),
        (mx + math.cos(p_angle) * 15, my + math.sin(p_angle) * 15),
        2,
    )


def can_move(nx, ny, margin=12):
    for dx in (-margin, margin):
        for dy in (-margin, margin):
            col = int((nx + dx) // TILE_SIZE)
            row = int((ny + dy) // TILE_SIZE)
            if WORLD_MAP[row][col] != 0:
                return False
    return True


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Python Raycaster - Enemies & Pathfinding")
    clock = pygame.time.Clock()

    sprites = create_enemy_sprites()
    enemies = [
        Enemy(1, 10, sprites),
        Enemy(5, 8, sprites),
        Enemy(8, 3, sprites),
        Enemy(3, 6, sprites),
    ]

    px, py = TILE_SIZE * 1.5, TILE_SIZE * 1.5
    p_angle = 0.0
    player_hp = 100
    move_speed = 3.0
    rot_speed = 0.045
    firing_timer = 0
    damage_flash = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if (
                    event.key == pygame.K_SPACE
                    and firing_timer == 0
                    and player_hp > 0
                ):
                    firing_timer = 7
                    fire_weapon(px, py, p_angle, enemies)

        if player_hp > 0:
            keys = pygame.key.get_pressed()
            sin_a = math.sin(p_angle)
            cos_a = math.cos(p_angle)
            dx, dy = 0.0, 0.0

            if keys[pygame.K_w]:
                dx += move_speed * cos_a
                dy += move_speed * sin_a
            if keys[pygame.K_s]:
                dx -= move_speed * cos_a
                dy -= move_speed * sin_a
            if keys[pygame.K_a]:
                dx += move_speed * sin_a
                dy -= move_speed * cos_a
            if keys[pygame.K_d]:
                dx -= move_speed * sin_a
                dy += move_speed * cos_a

            if keys[pygame.K_LEFT]:
                p_angle -= rot_speed
            if keys[pygame.K_RIGHT]:
                p_angle += rot_speed

            if can_move(px + dx, py):
                px += dx
            if can_move(px, py + dy):
                py += dy

            for enemy in enemies:
                dmg = enemy.update(px, py)
                if dmg > 0:
                    player_hp = max(0, player_hp - dmg)
                    damage_flash = 6

        if firing_timer > 0:
            firing_timer -= 1
        if damage_flash > 0:
            damage_flash -= 1

        # Ceiling & floor
        screen.fill((35, 35, 40), (0, 0, SCREEN_WIDTH, HALF_HEIGHT))
        screen.fill((65, 55, 50), (0, HALF_HEIGHT, SCREEN_WIDTH, HALF_HEIGHT))

        # 3D Walls & Sprites
        z_buffer = cast_rays(screen, px, py, p_angle)
        draw_sprites(screen, px, py, p_angle, enemies, z_buffer)

        # HUD & Minimap
        draw_weapon_and_hud(screen, firing_timer, player_hp, enemies)
        draw_minimap(screen, px, py, p_angle, enemies)

        # Red flash when hit
        if damage_flash > 0:
            flash_surf = pygame.Surface(
                (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
            )
            flash_surf.fill((200, 0, 0, 90))
            screen.blit(flash_surf, (0, 0))

        # Game Over / Victory banners
        font_big = pygame.font.SysFont("monospace", 52, bold=True)
        if player_hp <= 0:
            msg = font_big.render("YOU DIED", True, (255, 40, 40))
            screen.blit(msg, msg.get_rect(center=(SCREEN_WIDTH // 2, HALF_HEIGHT)))
        elif all(not e.alive for e in enemies):
            msg = font_big.render("AREA CLEARED!", True, (50, 255, 100))
            screen.blit(msg, msg.get_rect(center=(SCREEN_WIDTH // 2, HALF_HEIGHT)))

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()