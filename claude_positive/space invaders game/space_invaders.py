import pygame
import random
import math
import os
import numpy as np

pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
GRAY = (100, 100, 100)
DARK_GRAY = (50, 50, 50)

PLAYER_SPEED = 5
PLAYER_BULLET_SPEED = 10
ENEMY_BULLET_SPEED = 5
PLAYER_SHOOT_COOLDOWN = 250

# Powerup colors
CYAN = (0, 255, 255)
BLUE = (0, 100, 255)
PURPLE = (200, 0, 255)
ORANGE = (255, 165, 0)

class Star:
    def __init__(self, x, y, speed, brightness):
        self.x = x
        self.y = y
        self.speed = speed
        self.brightness = brightness
        self.size = 1 if brightness < 200 else 2

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)

    def draw(self, screen):
        color = (self.brightness, self.brightness, self.brightness)
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.size)

class Particle:
    def __init__(self, x, y, color, particle_type="normal"):
        self.x = x
        self.y = y
        self.particle_type = particle_type

        if particle_type == "explosion":
            # Faster, more dramatic particles
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 8)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
            self.lifetime = random.randint(30, 60)
            self.size = random.randint(3, 8)
            self.drag = 0.95
        else:
            # Original particle behavior
            self.vx = random.uniform(-3, 3)
            self.vy = random.uniform(-3, 3)
            self.lifetime = random.randint(20, 40)
            self.size = random.randint(2, 5)
            self.drag = 1.0

        self.age = 0
        self.color = color

        # Add color variation
        self.color_variation = (
            min(255, max(0, color[0] + random.randint(-30, 30))),
            min(255, max(0, color[1] + random.randint(-30, 30))),
            min(255, max(0, color[2] + random.randint(-30, 30)))
        )

    def update(self):
        self.vx *= self.drag
        self.vy *= self.drag
        self.x += self.vx
        self.y += self.vy

        if self.particle_type != "explosion":
            self.vy += 0.2

        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        size = int(self.size * alpha)
        if size > 0:
            # Interpolate between original color and variation
            color = tuple(
                int(self.color[i] * (1 - alpha * 0.5) + self.color_variation[i] * (alpha * 0.5))
                for i in range(3)
            )
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), size)

            # Add a bright core for explosion particles
            if self.particle_type == "explosion" and alpha > 0.5:
                core_size = max(1, size // 2)
                bright_color = tuple(min(255, c + 100) for c in color)
                pygame.draw.circle(screen, bright_color, (int(self.x), int(self.y)), core_size)


class Powerup:
    def __init__(self, x, y, powerup_type):
        self.x = x
        self.y = y
        self.powerup_type = powerup_type
        self.speed = 2
        self.size = 30
        self.active = True
        self.pulse = 0

        # Set colors based on type
        if powerup_type == "shield":
            self.color = CYAN
            self.name = "Shield"
        elif powerup_type == "homing":
            self.color = PURPLE
            self.name = "Homing Bullets"
        elif powerup_type == "laser":
            self.color = RED
            self.name = "Plasma Laser"
        elif powerup_type == "multiplier":
            self.color = ORANGE
            self.name = "Score x2"

    def update(self):
        self.y += self.speed
        self.pulse += 0.15

        if self.y > SCREEN_HEIGHT + 50:
            self.active = False

    def draw(self, screen):
        # Pulsing glow effect
        pulse_size = self.size + int(math.sin(self.pulse) * 3)

        # Draw outer glow
        glow_color = tuple(int(c * 0.5) for c in self.color)
        pygame.draw.circle(screen, glow_color, (int(self.x), int(self.y)), pulse_size + 5, 2)

        # Draw powerup background
        pygame.draw.circle(screen, (50, 50, 50), (int(self.x), int(self.y)), self.size)
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.size, 3)

        # Draw icon based on type
        if self.powerup_type == "shield":
            self._draw_shield_icon(screen)
        elif self.powerup_type == "homing":
            self._draw_homing_icon(screen)
        elif self.powerup_type == "laser":
            self._draw_laser_icon(screen)
        elif self.powerup_type == "multiplier":
            self._draw_multiplier_icon(screen)

    def _draw_shield_icon(self, screen):
        # Draw shield shape
        points = [
            (self.x, self.y - 12),
            (self.x - 10, self.y - 8),
            (self.x - 10, self.y + 5),
            (self.x, self.y + 12),
            (self.x + 10, self.y + 5),
            (self.x + 10, self.y - 8)
        ]
        pygame.draw.polygon(screen, self.color, points, 3)

    def _draw_homing_icon(self, screen):
        # Draw target crosshair with curved arrows
        cx, cy = int(self.x), int(self.y)
        pygame.draw.circle(screen, self.color, (cx, cy), 8, 2)
        pygame.draw.circle(screen, self.color, (cx, cy), 4, 2)
        # Draw arrows pointing inward
        for angle in [45, 135, 225, 315]:
            rad = math.radians(angle)
            x1 = cx + math.cos(rad) * 12
            y1 = cy + math.sin(rad) * 12
            x2 = cx + math.cos(rad) * 8
            y2 = cy + math.sin(rad) * 8
            pygame.draw.line(screen, self.color, (x1, y1), (x2, y2), 2)

    def _draw_laser_icon(self, screen):
        # Draw lightning bolt (thicker for better visibility)
        points = [
            (self.x + 5, self.y - 12),
            (self.x - 3, self.y - 2),
            (self.x + 3, self.y - 2),
            (self.x - 5, self.y + 12)
        ]
        pygame.draw.lines(screen, self.color, False, points, 5)

    def _draw_multiplier_icon(self, screen):
        # Draw "x2"
        font = pygame.font.Font(None, 24)
        text = font.render("x2", True, self.color)
        text_rect = text.get_rect(center=(int(self.x), int(self.y)))
        screen.blit(text, text_rect)

    def get_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)


class Bullet:
    def __init__(self, x, y, speed, color, damage=1, homing=False, player_y=None):
        self.x = x
        self.y = y
        self.speed = speed
        self.color = color
        self.width = 4
        self.height = 12
        self.damage = damage
        self.active = True
        self.homing = homing
        self.homing_strength = 3 if homing else 0
        self.player_y = player_y  # Store player Y position for targeting

    def update(self, enemies=None):
        if self.homing and enemies and self.speed < 0:  # Only player bullets go up
            # Find nearest ACTIVE enemy above the player
            nearest_enemy = None
            min_dist = float('inf')

            for enemy in enemies:
                # Only target active enemies above the player
                if enemy.active and enemy.y < self.player_y:
                    # Calculate distance from THIS bullet to the enemy
                    dist = math.sqrt((enemy.x - self.x)**2 + (enemy.y - self.y)**2)
                    if dist < min_dist:
                        min_dist = dist
                        nearest_enemy = enemy

            # Home towards nearest enemy
            if nearest_enemy and min_dist < 400:  # Only home if within range
                dx = nearest_enemy.x - self.x
                dy = nearest_enemy.y - self.y
                angle = math.atan2(dy, dx)

                # Move towards enemy while maintaining upward bias
                self.x += math.cos(angle) * self.homing_strength
                self.y += self.speed + math.sin(angle) * self.homing_strength * 0.3
            else:
                # No target in range, just move upward
                self.y += self.speed
        else:
            self.y += self.speed

        if self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False
        if self.x < -20 or self.x > SCREEN_WIDTH + 20:
            self.active = False

    def draw(self, screen):
        if self.homing:
            # Draw glowing homing bullet
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), 6)
            pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), 3)
        else:
            pygame.draw.rect(screen, self.color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class Player:
    def __init__(self, x, y, sprite_path):
        self.x = x
        self.y = y
        self.speed = PLAYER_SPEED
        self.lives = 3
        self.score = 0
        self.last_shot = 0
        self.invulnerable_time = 0
        self.invulnerable_duration = 2000

        try:
            self.image = pygame.image.load(sprite_path)
            self.image = pygame.transform.scale(self.image, (50, 50))
        except:
            self.image = None

        self.width = 50
        self.height = 50

        # Powerup tracking
        self.active_powerups = {}  # {type: end_time}
        self.shield_pulse = 0

    def move(self, dx):
        self.x += dx * self.speed
        self.x = max(self.width//2, min(SCREEN_WIDTH - self.width//2, self.x))

    def shoot(self, current_time, bullets):
        # Don't shoot if plasma laser is active
        if 'laser' in self.active_powerups and current_time < self.active_powerups['laser']:
            return False

        if current_time - self.last_shot > PLAYER_SHOOT_COOLDOWN:
            # Check if homing bullets are active
            is_homing = 'homing' in self.active_powerups and current_time < self.active_powerups['homing']
            bullet_color = PURPLE if is_homing else YELLOW

            bullets.append(Bullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, bullet_color, homing=is_homing, player_y=self.y))
            self.last_shot = current_time
            return True
        return False

    def hit(self, current_time):
        # Shield makes player invulnerable
        if 'shield' in self.active_powerups and current_time < self.active_powerups['shield']:
            return False

        if current_time > self.invulnerable_time:
            self.lives -= 1
            self.invulnerable_time = current_time + self.invulnerable_duration
            return True
        return False

    def is_invulnerable(self, current_time):
        has_shield = 'shield' in self.active_powerups and current_time < self.active_powerups['shield']
        return current_time < self.invulnerable_time or has_shield

    def has_powerup(self, powerup_type, current_time):
        return powerup_type in self.active_powerups and current_time < self.active_powerups[powerup_type]

    def activate_powerup(self, powerup_type, current_time):
        duration = random.randint(5000, 7000)  # 5-7 seconds

        # Handle mutual exclusivity of homing and laser
        if powerup_type in ['homing', 'laser']:
            if 'homing' in self.active_powerups:
                del self.active_powerups['homing']
            if 'laser' in self.active_powerups:
                del self.active_powerups['laser']

        self.active_powerups[powerup_type] = current_time + duration

    def update(self, current_time):
        # Update shield pulse animation
        self.shield_pulse += 0.1

        # Remove expired powerups
        expired = [k for k, v in self.active_powerups.items() if current_time >= v]
        for k in expired:
            del self.active_powerups[k]

    def draw(self, screen, current_time):
        # Draw shield effect if active
        has_shield = 'shield' in self.active_powerups and current_time < self.active_powerups['shield']

        if has_shield:
            # Pulsing shield effect
            shield_radius = 35 + int(math.sin(self.shield_pulse) * 5)
            shield_alpha = int(100 + math.sin(self.shield_pulse * 2) * 50)

            # Draw shield glow
            for i in range(3):
                radius = shield_radius + i * 5
                pygame.draw.circle(screen, CYAN, (int(self.x), int(self.y)), radius, 2)

        # Flash when taking damage (but not when shield is active)
        if not has_shield and self.is_invulnerable(current_time) and (current_time // 100) % 2:
            return

        if self.image:
            screen.blit(self.image, (self.x - self.width//2, self.y - self.height//2))
        else:
            pygame.draw.polygon(screen, GREEN, [
                (self.x, self.y - self.height//2),
                (self.x - self.width//2, self.y + self.height//2),
                (self.x + self.width//2, self.y + self.height//2)
            ])

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class Enemy:
    def __init__(self, x, y, enemy_type, sprite_path):
        self.x = x
        self.y = y
        self.enemy_type = enemy_type
        self.active = True
        self.shoot_cooldown = 0
        self.damage_flash_timer = 0

        if enemy_type == "red":
            self.health = 3
            self.max_health = 3
            self.speed = 1
            self.points = 30
            self.color = RED
            self.shoot_chance = 0.002
            self.width = 45
            self.height = 45
        elif enemy_type == "green":
            self.health = 2
            self.max_health = 2
            self.speed = 1.5
            self.points = 20
            self.color = GREEN
            self.shoot_chance = 0.003
            self.width = 40
            self.height = 40
        elif enemy_type == "yellow":
            self.health = 1
            self.max_health = 1
            self.speed = 2
            self.points = 10
            self.color = YELLOW
            self.shoot_chance = 0.004
            self.width = 35
            self.height = 35
        else:
            self.health = 5
            self.max_health = 5
            self.speed = 0.8
            self.points = 50
            self.color = (255, 0, 255)
            self.shoot_chance = 0.001
            self.width = 50
            self.height = 50

        try:
            self.image = pygame.image.load(sprite_path)
            self.image = pygame.transform.scale(self.image, (self.width, self.height))
            self.original_image = self.image.copy()
        except:
            self.image = None
            self.original_image = None

        self.movement_offset = random.uniform(0, math.pi * 2)
        self.original_x = x

    def update(self, time_factor):
        self.y += self.speed * time_factor

        if self.enemy_type == "yellow":
            self.x = self.original_x + math.sin(self.y / 30 + self.movement_offset) * 50
        elif self.enemy_type == "extra":
            self.x = self.original_x + math.sin(self.y / 20 + self.movement_offset) * 80

        self.x = max(self.width//2, min(SCREEN_WIDTH - self.width//2, self.x))

        if self.y > SCREEN_HEIGHT + 50:
            self.active = False

        self.shoot_cooldown = max(0, self.shoot_cooldown - 1)
        if self.damage_flash_timer > 0:
            self.damage_flash_timer -= 1

    def try_shoot(self, bullets):
        if self.shoot_cooldown == 0 and random.random() < self.shoot_chance:
            bullets.append(Bullet(self.x, self.y + self.height//2, ENEMY_BULLET_SPEED, RED))
            self.shoot_cooldown = random.randint(30, 90)

    def hit(self, damage=1):
        self.health -= damage
        self.damage_flash_timer = 10  # Flash for 10 frames
        if self.health <= 0:
            self.active = False
            return True, self.points
        return False, 0

    def draw(self, screen):
        # Calculate health percentage for color tinting
        health_percent = self.health / self.max_health

        if self.image:
            # Create a copy to tint
            image_to_draw = self.original_image.copy().convert_alpha()

            # Flash white when damaged
            if self.damage_flash_timer > 0 and self.damage_flash_timer % 4 < 2:
                # Create white flash effect - tint sprite pixels only
                self._tint_sprite(image_to_draw, (255, 255, 255), 0.6)
            elif health_percent < 1.0:
                # Tint red based on damage - only sprite pixels
                red_intensity = 1 - health_percent
                self._tint_sprite(image_to_draw, (255, 0, 0), red_intensity * 0.6)

            screen.blit(image_to_draw, (self.x - self.width//2, self.y - self.height//2))
        else:
            # For non-sprite enemies, modify color directly
            draw_color = self.color
            if self.damage_flash_timer > 0 and self.damage_flash_timer % 4 < 2:
                draw_color = WHITE
            elif health_percent < 1.0:
                # Mix with red
                draw_color = tuple(
                    int(self.color[i] * health_percent + RED[i] * (1 - health_percent))
                    for i in range(3)
                )
            pygame.draw.rect(screen, draw_color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def _tint_sprite(self, surface, tint_color, intensity):
        """Tint only the non-transparent pixels of a sprite"""
        # Get pixel array
        arr = pygame.surfarray.pixels3d(surface)
        alpha_arr = pygame.surfarray.pixels_alpha(surface)

        # Only tint pixels that aren't fully transparent
        for x in range(surface.get_width()):
            for y in range(surface.get_height()):
                if alpha_arr[x, y] > 0:  # Only tint non-transparent pixels
                    # Blend original color with tint color
                    for i in range(3):
                        original = arr[x, y, i]
                        arr[x, y, i] = int(original * (1 - intensity) + tint_color[i] * intensity)

        del arr  # Release the pixel array lock
        del alpha_arr

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class WaveManager:
    def __init__(self, sprite_folder):
        self.wave_number = 0
        self.enemies_spawned = 0
        self.spawn_timer = 0
        self.sprite_folder = sprite_folder
        self.wave_active = False
        self.wave_delay = 180
        self.difficulty_multiplier = 1.0
        self.formation_sequence = []
        self.current_formation_index = 0

    def start_next_wave(self):
        self.wave_number += 1
        self.enemies_spawned = 0
        self.wave_active = True
        self.spawn_timer = 0
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1

        # Generate a new formation sequence for this wave
        self._generate_formation_sequence()

    def _generate_formation_sequence(self):
        """Generate a procedural sequence of formations for this wave"""
        # Available formation types with weights
        formations = [
            'line', 'v_shape', 'cluster', 'mixed', 'wave',
            'diagonal', 'walls', 'spiral', 'pincer'
        ]

        # Number of formations in this wave increases with difficulty
        num_formations = min(3 + self.wave_number // 2, 8)

        # Weight formations based on wave number
        if self.wave_number <= 2:
            weights = [30, 20, 15, 15, 10, 5, 5, 0, 0]
        elif self.wave_number <= 5:
            weights = [20, 20, 15, 15, 10, 10, 5, 5, 0]
        else:
            weights = [15, 15, 12, 12, 12, 12, 10, 6, 6]

        self.formation_sequence = random.choices(formations, weights=weights, k=num_formations)
        self.current_formation_index = 0

    def spawn_enemy(self, enemies):
        if not self.wave_active:
            return

        self.spawn_timer -= 1
        if self.spawn_timer > 0:
            return

        # Check if we've completed the formation sequence
        if self.current_formation_index >= len(self.formation_sequence):
            return

        formation_type = self.formation_sequence[self.current_formation_index]

        # Spawn the formation
        if formation_type == 'line':
            self._spawn_line_formation(enemies)
        elif formation_type == 'v_shape':
            self._spawn_v_formation(enemies)
        elif formation_type == 'cluster':
            self._spawn_cluster_formation(enemies)
        elif formation_type == 'wave':
            self._spawn_wave_formation(enemies)
        elif formation_type == 'diagonal':
            self._spawn_diagonal_formation(enemies)
        elif formation_type == 'walls':
            self._spawn_walls_formation(enemies)
        elif formation_type == 'spiral':
            self._spawn_spiral_formation(enemies)
        elif formation_type == 'pincer':
            self._spawn_pincer_formation(enemies)
        else:
            self._spawn_mixed_formation(enemies)

        self.current_formation_index += 1

        # Variable spawn delay for pacing variety
        base_delay = random.randint(40, 80)
        self.spawn_timer = max(15, int(base_delay / self.difficulty_multiplier))

    def _spawn_line_formation(self, enemies):
        enemy_types = ["yellow", "green", "red", "extra"]
        weights = [50, 30, 15, 5]

        if self.wave_number > 3:
            weights = [40, 35, 20, 5]
        if self.wave_number > 6:
            weights = [30, 35, 25, 10]

        enemy_type = random.choices(enemy_types, weights=weights)[0]
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(3 + self.wave_number // 2, 7)
        spacing = SCREEN_WIDTH // (num_enemies + 1)

        for i in range(num_enemies):
            x = spacing * (i + 1)
            y = -50
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_v_formation(self, enemies):
        enemy_type = random.choice(["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_per_side = min(3 + self.wave_number // 3, 5)

        for i in range(num_per_side):
            x_left = SCREEN_WIDTH // 2 - (i + 1) * 60
            x_right = SCREEN_WIDTH // 2 + (i + 1) * 60
            y = -50 - i * 40

            if 0 < x_left < SCREEN_WIDTH:
                enemies.append(Enemy(x_left, y, enemy_type, sprite_path))
                self.enemies_spawned += 1
            if 0 < x_right < SCREEN_WIDTH:
                enemies.append(Enemy(x_right, y, enemy_type, sprite_path))
                self.enemies_spawned += 1

    def _spawn_cluster_formation(self, enemies):
        enemy_types = ["yellow", "green", "red"]

        num_enemies = min(4 + self.wave_number // 2, 8)
        center_x = random.randint(100, SCREEN_WIDTH - 100)

        for i in range(num_enemies):
            angle = (i / num_enemies) * 2 * math.pi
            radius = 80
            x = center_x + math.cos(angle) * radius
            y = -50 + math.sin(angle) * radius

            enemy_type = random.choice(enemy_types)
            sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_mixed_formation(self, enemies):
        if random.random() < 0.3 and self.wave_number > 2:
            sprite_path = os.path.join(self.sprite_folder, "extra.png")
            x = random.randint(100, SCREEN_WIDTH - 100)
            enemies.append(Enemy(x, -50, "extra", sprite_path))
            self.enemies_spawned += 1

        num_regular = random.randint(2, 4)
        for _ in range(num_regular):
            enemy_type = random.choice(["yellow", "green", "red"])
            sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
            x = random.randint(50, SCREEN_WIDTH - 50)
            y = random.randint(-100, -50)
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_wave_formation(self, enemies):
        """Spawn enemies in a wave/sine pattern"""
        enemy_type = random.choice(["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(5 + self.wave_number // 2, 9)
        for i in range(num_enemies):
            x = (SCREEN_WIDTH / (num_enemies + 1)) * (i + 1)
            # Offset y position in a wave pattern
            y = -50 + math.sin(i * 0.8) * 30
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_diagonal_formation(self, enemies):
        """Spawn enemies in a diagonal line"""
        enemy_types = ["yellow", "green", "red"]
        weights = [40, 35, 25] if self.wave_number > 3 else [50, 30, 20]
        enemy_type = random.choices(enemy_types, weights=weights)[0]
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(4 + self.wave_number // 2, 7)
        direction = random.choice([-1, 1])  # Left or right diagonal

        for i in range(num_enemies):
            x = SCREEN_WIDTH // 2 + (i * 80 * direction)
            y = -50 - (i * 50)
            if 0 < x < SCREEN_WIDTH:
                enemies.append(Enemy(x, y, enemy_type, sprite_path))
                self.enemies_spawned += 1

    def _spawn_walls_formation(self, enemies):
        """Spawn two columns of enemies on the sides"""
        enemy_type = random.choice(["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_per_side = min(3 + self.wave_number // 3, 5)

        for i in range(num_per_side):
            y = -50 - (i * 60)
            # Left wall
            enemies.append(Enemy(80, y, enemy_type, sprite_path))
            # Right wall
            enemies.append(Enemy(SCREEN_WIDTH - 80, y, enemy_type, sprite_path))
            self.enemies_spawned += 2

    def _spawn_spiral_formation(self, enemies):
        """Spawn enemies in a spiral pattern"""
        enemy_types = ["yellow", "green", "red"]
        num_enemies = min(6 + self.wave_number // 2, 10)

        center_x = SCREEN_WIDTH // 2

        for i in range(num_enemies):
            angle = i * (math.pi / 3)
            radius = 30 + (i * 15)
            x = center_x + math.cos(angle) * radius
            y = -50 - math.sin(angle) * radius

            enemy_type = random.choice(enemy_types)
            sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

            if 0 < x < SCREEN_WIDTH:
                enemies.append(Enemy(x, y, enemy_type, sprite_path))
                self.enemies_spawned += 1

    def _spawn_pincer_formation(self, enemies):
        """Spawn enemies from both sides converging to center"""
        enemy_type = random.choice(["green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_per_side = min(3 + self.wave_number // 3, 5)

        for i in range(num_per_side):
            y = -50 - (i * 40)
            # Left side
            x_left = 50 + (i * 30)
            enemies.append(Enemy(x_left, y, enemy_type, sprite_path))
            # Right side
            x_right = SCREEN_WIDTH - 50 - (i * 30)
            enemies.append(Enemy(x_right, y, enemy_type, sprite_path))
            self.enemies_spawned += 2


class Button:
    def __init__(self, x, y, width, height, text, color, hover_color):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.is_hovered = False

    def update(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, screen, font):
        color = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(screen, color, self.rect)
        pygame.draw.rect(screen, WHITE, self.rect, 2)

        text_surface = font.render(self.text, True, WHITE)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

    def is_clicked(self, mouse_pos, mouse_clicked):
        return self.is_hovered and mouse_clicked


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Space Invaders")
        self.clock = pygame.time.Clock()
        self.running = True

        self.sprite_folder = os.path.join(os.path.dirname(__file__), "sprites")

        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)

        self.state = "menu"
        self.player = None
        self.enemies = []
        self.player_bullets = []
        self.enemy_bullets = []
        self.particles = []
        self.wave_manager = None
        self.stars = []
        self.powerups = []
        self.powerup_spawn_timer = 0
        self.powerup_spawn_interval = random.randint(300, 600)  # 5-10 seconds at 60 FPS

        self.setup_stars()
        self.setup_menu()
        self.setup_sounds()

    def setup_stars(self):
        """Create the background star field"""
        self.stars = []
        for _ in range(80):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            # Varied speeds for parallax effect - much slower than before
            speed = random.uniform(0.1, 0.5)
            # Varied brightness
            brightness = random.randint(100, 255)
            self.stars.append(Star(x, y, speed, brightness))

    def setup_sounds(self):
        self.sounds = {
            'shoot': None,
            'enemy_death': None,
            'player_hit': None,
            'game_over': None
        }

        try:
            pygame.mixer.init()

            # Laser shoot sound - punchy laser blast
            shoot_sound = pygame.mixer.Sound(self.generate_laser_sound())
            shoot_sound.set_volume(0.28)
            self.sounds['shoot'] = shoot_sound

            # Enemy death - quick pop/explosion
            enemy_death_sound = pygame.mixer.Sound(self.generate_pop_sound())
            enemy_death_sound.set_volume(0.38)
            self.sounds['enemy_death'] = enemy_death_sound

            # Player hit - low frequency impact
            player_hit_sound = pygame.mixer.Sound(self.generate_sweep_sound(
                start_freq=300, end_freq=80, duration=0.35
            ))
            player_hit_sound.set_volume(0.4)
            self.sounds['player_hit'] = player_hit_sound

            # Game over - descending tones
            game_over_sound = pygame.mixer.Sound(self.generate_sweep_sound(
                start_freq=220, end_freq=55, duration=0.6
            ))
            game_over_sound.set_volume(0.5)
            self.sounds['game_over'] = game_over_sound

            print("Audio initialized successfully")

        except Exception as e:
            print(f"Warning: Could not initialize audio: {e}")
            print("Game will continue without sound")

    def generate_sound(self, frequency=440, duration=0.1, sample_rate=22050):
        """Generate a simple sine wave sound"""
        num_samples = int(sample_rate * duration)
        samples = np.zeros((num_samples, 2), dtype=np.int16)

        for i in range(num_samples):
            value = int(32767 * 0.5 * np.sin(2 * np.pi * frequency * i / sample_rate))
            samples[i] = [value, value]

        return pygame.sndarray.make_sound(samples)

    def generate_sweep_sound(self, start_freq=440, end_freq=880, duration=0.1, sample_rate=22050):
        """Generate a frequency sweep sound (like a laser or whoosh)"""
        num_samples = int(sample_rate * duration)
        samples = np.zeros((num_samples, 2), dtype=np.int16)

        for i in range(num_samples):
            # Linear interpolation between start and end frequency
            t = i / num_samples
            frequency = start_freq + (end_freq - start_freq) * t
            # Envelope to fade in/out
            envelope = np.sin(np.pi * t)
            value = int(32767 * 0.3 * envelope * np.sin(2 * np.pi * frequency * i / sample_rate))
            samples[i] = [value, value]

        return pygame.sndarray.make_sound(samples)

    def generate_explosion_sound(self, duration=0.2, sample_rate=22050):
        """Generate an explosion-like noise sound"""
        num_samples = int(sample_rate * duration)
        samples = np.zeros((num_samples, 2), dtype=np.int16)

        for i in range(num_samples):
            # Exponential decay envelope
            t = i / num_samples
            envelope = np.exp(-5 * t)
            # Mix of low frequency rumble and white noise
            rumble = np.sin(2 * np.pi * 80 * i / sample_rate)
            noise = random.uniform(-1, 1)
            value = int(32767 * 0.2 * envelope * (0.5 * rumble + 0.5 * noise))
            samples[i] = [value, value]

        return pygame.sndarray.make_sound(samples)

    def generate_laser_sound(self, duration=0.12, sample_rate=22050):
        """Generate a punchy laser/pew sound"""
        num_samples = int(sample_rate * duration)
        samples = np.zeros((num_samples, 2), dtype=np.int16)

        for i in range(num_samples):
            t = i / num_samples

            # Sharp attack, quick decay envelope
            if t < 0.1:
                envelope = t / 0.1  # Quick attack
            else:
                envelope = np.exp(-8 * (t - 0.1))  # Fast decay

            # Fast frequency sweep from high to low (classic laser pew)
            freq = 1200 - (1200 - 400) * (t ** 2)

            # Add some harmonics for richness
            wave = np.sin(2 * np.pi * freq * i / sample_rate)
            wave += 0.3 * np.sin(2 * np.pi * freq * 2 * i / sample_rate)  # Octave

            value = int(32767 * 0.35 * envelope * wave)
            samples[i] = [value, value]

        return pygame.sndarray.make_sound(samples)

    def generate_pop_sound(self, duration=0.15, sample_rate=22050):
        """Generate a punchy pop/small explosion sound"""
        num_samples = int(sample_rate * duration)
        samples = np.zeros((num_samples, 2), dtype=np.int16)

        for i in range(num_samples):
            t = i / num_samples

            # Very sharp attack and quick exponential decay
            envelope = np.exp(-12 * t)

            # Start with a high frequency pop that drops quickly
            freq = 400 * np.exp(-6 * t) + 60

            # Mix tone with a bit of noise for crunchiness
            tone = np.sin(2 * np.pi * freq * i / sample_rate)
            noise = random.uniform(-0.3, 0.3)

            # More tone than noise for a cleaner pop
            wave = 0.75 * tone + 0.25 * noise

            value = int(32767 * 0.3 * envelope * wave)
            samples[i] = [value, value]

        return pygame.sndarray.make_sound(samples)

    def play_sound(self, sound_name):
        if self.sounds.get(sound_name):
            try:
                self.sounds[sound_name].play()
            except:
                pass

    def setup_menu(self):
        self.menu_buttons = [
            Button(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT//2, 200, 60, "PLAY", DARK_GRAY, GRAY)
        ]

    def setup_pause_menu(self):
        self.pause_buttons = [
            Button(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT//2 - 40, 200, 60, "RESUME", DARK_GRAY, GRAY),
            Button(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT//2 + 40, 200, 60, "QUIT", DARK_GRAY, GRAY)
        ]

    def setup_game_over_menu(self):
        self.game_over_buttons = [
            Button(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT//2 + 60, 200, 60, "PLAY AGAIN", DARK_GRAY, GRAY),
            Button(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT//2 + 140, 200, 60, "MENU", DARK_GRAY, GRAY)
        ]

    def start_game(self):
        player_sprite = os.path.join(self.sprite_folder, "player.png")
        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80, player_sprite)
        self.enemies = []
        self.player_bullets = []
        self.enemy_bullets = []
        self.particles = []
        self.powerups = []
        self.powerup_spawn_timer = 0
        self.powerup_spawn_interval = random.randint(300, 600)
        self.wave_manager = WaveManager(self.sprite_folder)
        self.wave_manager.start_next_wave()
        self.state = "playing"

    def handle_menu_input(self, mouse_pos, mouse_clicked):
        for button in self.menu_buttons:
            button.update(mouse_pos)
            if button.is_clicked(mouse_pos, mouse_clicked):
                if button.text == "PLAY":
                    self.start_game()

    def handle_pause_input(self, mouse_pos, mouse_clicked):
        for button in self.pause_buttons:
            button.update(mouse_pos)
            if button.is_clicked(mouse_pos, mouse_clicked):
                if button.text == "RESUME":
                    self.state = "playing"
                elif button.text == "QUIT":
                    self.state = "menu"
                    self.setup_menu()

    def handle_game_over_input(self, mouse_pos, mouse_clicked):
        for button in self.game_over_buttons:
            button.update(mouse_pos)
            if button.is_clicked(mouse_pos, mouse_clicked):
                if button.text == "PLAY AGAIN":
                    self.start_game()
                elif button.text == "MENU":
                    self.state = "menu"
                    self.setup_menu()

    def update_game(self):
        current_time = pygame.time.get_ticks()

        # Update stars
        for star in self.stars:
            star.update()

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.player.move(-1)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.player.move(1)
        if keys[pygame.K_SPACE]:
            if self.player.shoot(current_time, self.player_bullets):
                self.play_sound('shoot')

        self.player.update(current_time)

        # Update player bullets with enemy list for homing
        for bullet in self.player_bullets[:]:
            bullet.update(self.enemies)
            if not bullet.active:
                self.player_bullets.remove(bullet)

        for bullet in self.enemy_bullets[:]:
            bullet.update()
            if not bullet.active:
                self.enemy_bullets.remove(bullet)

        # Spawn powerups
        self.powerup_spawn_timer += 1
        if self.powerup_spawn_timer >= self.powerup_spawn_interval:
            self.spawn_powerup()
            self.powerup_spawn_timer = 0
            self.powerup_spawn_interval = random.randint(300, 600)

        # Update powerups
        for powerup in self.powerups[:]:
            powerup.update()
            if not powerup.active:
                self.powerups.remove(powerup)

        # Check powerup collisions
        player_rect = self.player.get_rect()
        for powerup in self.powerups[:]:
            if player_rect.colliderect(powerup.get_rect()):
                self.player.activate_powerup(powerup.powerup_type, current_time)
                powerup.active = False

        # Handle plasma laser effect
        if self.player.has_powerup('laser', current_time):
            self.handle_plasma_laser(current_time)

        time_factor = self.wave_manager.difficulty_multiplier
        for enemy in self.enemies[:]:
            enemy.update(time_factor)
            enemy.try_shoot(self.enemy_bullets)
            if not enemy.active:
                self.enemies.remove(enemy)

        for particle in self.particles[:]:
            if not particle.update():
                self.particles.remove(particle)

        self.check_collisions(current_time)

        if len(self.enemies) < 3:
            self.wave_manager.spawn_enemy(self.enemies)

        if self.player.lives <= 0:
            self.state = "game_over"
            self.setup_game_over_menu()
            self.play_sound('game_over')

    def check_collisions(self, current_time):
        player_rect = self.player.get_rect()
        has_shield = self.player.has_powerup('shield', current_time)

        for bullet in self.enemy_bullets[:]:
            if player_rect.colliderect(bullet.get_rect()):
                if self.player.hit(current_time):
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                bullet.active = False

        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            # Check player collision with enemy
            if player_rect.colliderect(enemy_rect):
                if has_shield:
                    # Shield kills enemy on contact and adds score
                    score_mult = 2 if self.player.has_powerup('multiplier', current_time) else 1
                    self.player.score += enemy.points * score_mult
                    enemy.active = False
                    self.play_sound('enemy_death')
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                elif not self.player.is_invulnerable(current_time):
                    self.player.hit(current_time)
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)

            # Check bullet collisions
            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    killed, points = enemy.hit(bullet.damage)
                    bullet.active = False

                    if killed:
                        # Apply score multiplier
                        score_mult = 2 if self.player.has_powerup('multiplier', current_time) else 1
                        self.player.score += points * score_mult
                        self.play_sound('enemy_death')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)
                    break

    def create_explosion(self, x, y, color):
        # Create more particles with explosion type for more dramatic effect
        num_particles = random.randint(25, 40)
        for _ in range(num_particles):
            self.particles.append(Particle(x, y, color, particle_type="explosion"))

    def spawn_powerup(self):
        """Spawn a random powerup"""
        powerup_types = ["shield", "homing", "laser", "multiplier"]
        powerup_type = random.choice(powerup_types)
        x = random.randint(100, SCREEN_WIDTH - 100)
        y = -50
        self.powerups.append(Powerup(x, y, powerup_type))

    def handle_plasma_laser(self, current_time):
        """Handle continuous plasma laser beam"""
        # Create a beam from player to top of screen
        laser_width = 20
        laser_rect = pygame.Rect(
            self.player.x - laser_width // 2,
            0,
            laser_width,
            self.player.y - self.player.height // 2
        )

        # Check for enemy collisions with laser
        for enemy in self.enemies[:]:
            if enemy.active and laser_rect.colliderect(enemy.get_rect()):
                killed, points = enemy.hit(damage=1)
                if killed:
                    # Apply score multiplier
                    score_mult = 2 if self.player.has_powerup('multiplier', current_time) else 1
                    self.player.score += points * score_mult
                    self.play_sound('enemy_death')
                    self.create_explosion(enemy.x, enemy.y, enemy.color)

                    if points >= 30:
                        self.wave_manager.start_next_wave()

    def draw_game(self):
        self.screen.fill(BLACK)

        # Draw the persistent star field
        for star in self.stars:
            star.draw(self.screen)

        current_time = pygame.time.get_ticks()

        # Draw plasma laser beam if active
        if self.player.has_powerup('laser', current_time):
            self.draw_plasma_laser()

        # Draw powerups
        for powerup in self.powerups:
            powerup.draw(self.screen)

        self.player.draw(self.screen, current_time)

        for enemy in self.enemies:
            enemy.draw(self.screen)

        for bullet in self.player_bullets:
            bullet.draw(self.screen)

        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)

        for particle in self.particles:
            particle.draw(self.screen)

        score_text = self.font_small.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        lives_text = self.font_small.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (10, 50))

        wave_text = self.font_small.render(f"Wave: {self.wave_manager.wave_number}", True, WHITE)
        self.screen.blit(wave_text, (SCREEN_WIDTH - 150, 10))

        # Draw active powerups UI
        self.draw_powerup_ui(current_time)

    def draw_plasma_laser(self):
        """Draw the plasma laser beam effect"""
        laser_width = 20
        laser_x = self.player.x - laser_width // 2
        laser_y = 0
        laser_height = self.player.y - self.player.height // 2

        # Draw outer glow layers
        for i in range(3):
            alpha_width = laser_width + (i * 8)
            alpha = 50 - (i * 15)
            color = (255, alpha, alpha)
            pygame.draw.rect(self.screen, color,
                           (laser_x - i * 4, laser_y, alpha_width, laser_height))

        # Draw core beam
        pygame.draw.rect(self.screen, RED,
                        (laser_x, laser_y, laser_width, laser_height))

        # Draw bright center line
        center_x = int(self.player.x)
        pygame.draw.line(self.screen, WHITE,
                        (center_x, 0), (center_x, laser_y + laser_height), 4)

        # Add energy particles along the beam
        for i in range(0, int(laser_height), 20):
            particle_y = i + (pygame.time.get_ticks() % 20)
            if particle_y < laser_height:
                pygame.draw.circle(self.screen, (255, 200, 200),
                                 (center_x, particle_y), 3)

    def draw_powerup_ui(self, current_time):
        """Draw UI for active powerups with circular progress indicators"""
        if not self.player.active_powerups:
            return

        # Position in top-right area, stacked vertically
        ui_x = SCREEN_WIDTH - 70
        ui_y = 60
        icon_radius = 25

        for powerup_type, end_time in self.player.active_powerups.items():
            # Calculate progress (0 to 1, where 1 is full time remaining)
            total_duration = 6000  # Average of 5-7 seconds
            time_left = max(0, end_time - current_time)
            progress = time_left / total_duration

            # Determine color and icon
            if powerup_type == "shield":
                color = CYAN
                icon_char = "S"
            elif powerup_type == "homing":
                color = PURPLE
                icon_char = "H"
            elif powerup_type == "laser":
                color = RED
                icon_char = "L"
            elif powerup_type == "multiplier":
                color = ORANGE
                icon_char = "x2"

            center = (ui_x, ui_y)

            # Draw background circle
            pygame.draw.circle(self.screen, (30, 30, 30), center, icon_radius)

            # Draw circular progress indicator (depleting border)
            if progress > 0:
                # Draw the progress arc
                start_angle = -math.pi / 2  # Start at top
                end_angle = start_angle + (2 * math.pi * progress)

                # Draw multiple arc segments for smooth circle
                num_segments = max(3, int(progress * 60))
                for i in range(num_segments):
                    segment_progress = i / 60
                    if segment_progress <= progress:
                        angle = start_angle + (2 * math.pi * segment_progress)
                        next_angle = start_angle + (2 * math.pi * min(segment_progress + 1/60, progress))

                        # Calculate points for arc segment
                        x1 = center[0] + math.cos(angle) * (icon_radius + 3)
                        y1 = center[1] + math.sin(angle) * (icon_radius + 3)
                        x2 = center[0] + math.cos(next_angle) * (icon_radius + 3)
                        y2 = center[1] + math.sin(next_angle) * (icon_radius + 3)

                        pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 4)

            # Draw inner border
            pygame.draw.circle(self.screen, color, center, icon_radius, 2)

            # Draw icon text
            icon_font = pygame.font.Font(None, 24)
            icon_text = icon_font.render(icon_char, True, color)
            icon_rect = icon_text.get_rect(center=center)
            self.screen.blit(icon_text, icon_rect)

            ui_y += 60  # Stack vertically

    def draw_menu(self):
        self.screen.fill(BLACK)

        title = self.font_large.render("SPACE INVADERS", True, WHITE)
        title_rect = title.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//3))
        self.screen.blit(title, title_rect)

        for button in self.menu_buttons:
            button.draw(self.screen, self.font_medium)

        controls = self.font_small.render("Controls: Arrow Keys/AD + Space", True, GRAY)
        controls_rect = controls.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT - 50))
        self.screen.blit(controls, controls_rect)

    def draw_pause(self):
        self.draw_game()

        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))

        pause_text = self.font_large.render("PAUSED", True, WHITE)
        pause_rect = pause_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//3))
        self.screen.blit(pause_text, pause_rect)

        for button in self.pause_buttons:
            button.draw(self.screen, self.font_medium)

    def draw_game_over(self):
        self.screen.fill(BLACK)

        game_over_text = self.font_large.render("GAME OVER", True, RED)
        game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//3))
        self.screen.blit(game_over_text, game_over_rect)

        score_text = self.font_medium.render(f"Final Score: {self.player.score}", True, WHITE)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 20))
        self.screen.blit(score_text, score_rect)

        for button in self.game_over_buttons:
            button.draw(self.screen, self.font_medium)

    def run(self):
        while self.running:
            mouse_pos = pygame.mouse.get_pos()
            mouse_clicked = False

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_clicked = True
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if self.state == "playing":
                            self.state = "paused"
                            self.setup_pause_menu()
                        elif self.state == "paused":
                            self.state = "playing"

            if self.state == "menu":
                self.handle_menu_input(mouse_pos, mouse_clicked)
                self.draw_menu()
            elif self.state == "playing":
                self.update_game()
                self.draw_game()
            elif self.state == "paused":
                self.handle_pause_input(mouse_pos, mouse_clicked)
                self.draw_pause()
            elif self.state == "game_over":
                self.handle_game_over_input(mouse_pos, mouse_clicked)
                self.draw_game_over()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()


if __name__ == "__main__":
    game = Game()
    game.run()
