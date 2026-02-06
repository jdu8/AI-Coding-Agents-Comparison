import pygame
import random
import math
import os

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
CYAN = (0, 255, 255)
MAGENTA = (255, 0, 255)
ORANGE = (255, 165, 0)
BLUE = (0, 150, 255)

PLAYER_SPEED = 5
PLAYER_BULLET_SPEED = 10
ENEMY_BULLET_SPEED = 5
PLAYER_SHOOT_COOLDOWN = 250

class Star:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = random.uniform(0.3, 1.2)
        self.brightness = random.randint(100, 255)
        self.size = random.choice([1, 1, 1, 2])

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)

    def draw(self, screen):
        color = (self.brightness, self.brightness, self.brightness)
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.size)


class Particle:
    def __init__(self, x, y, color, explosion_type='normal'):
        self.x = x
        self.y = y

        if explosion_type == 'big':
            self.vx = random.uniform(-5, 5)
            self.vy = random.uniform(-5, 5)
            self.lifetime = random.randint(30, 60)
            self.size = random.randint(3, 8)
        else:
            self.vx = random.uniform(-3, 3)
            self.vy = random.uniform(-3, 3)
            self.lifetime = random.randint(20, 40)
            self.size = random.randint(2, 5)

        self.age = 0
        self.color = color
        self.original_color = color
        self.gravity = 0.2

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.vx *= 0.98
        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        size = int(self.size * alpha)
        if size > 0:
            r = int(self.color[0] * alpha + (255 * (1 - alpha)))
            g = int(self.color[1] * alpha)
            b = int(self.color[2] * alpha)
            color = (min(255, r), min(255, g), min(255, b))
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), size)


class Powerup:
    def __init__(self, x, y, powerup_type):
        self.x = x
        self.y = y
        self.powerup_type = powerup_type
        self.speed = 2
        self.size = 20
        self.active = True
        self.pulse = 0

        # Define powerup properties
        if powerup_type == "shield":
            self.color = CYAN
            self.icon = "S"
        elif powerup_type == "homing":
            self.color = MAGENTA
            self.icon = "H"
        elif powerup_type == "plasma":
            self.color = ORANGE
            self.icon = "P"
        elif powerup_type == "multiplier":
            self.color = YELLOW
            self.icon = "2X"

    def update(self):
        self.y += self.speed
        self.pulse += 0.1
        if self.y > SCREEN_HEIGHT + self.size:
            self.active = False

    def draw(self, screen):
        # Pulsing effect
        pulse_size = int(self.size + math.sin(self.pulse) * 3)
        cx, cy = int(self.x), int(self.y)

        # Draw outer glow
        glow_color = tuple(min(255, c + 50) for c in self.color)
        pygame.draw.circle(screen, glow_color, (cx, cy), pulse_size + 3)

        # Draw main circle background
        pygame.draw.circle(screen, BLACK, (cx, cy), pulse_size)
        pygame.draw.circle(screen, self.color, (cx, cy), pulse_size, 3)

        # Draw distinct icon based on type
        if self.powerup_type == "shield":
            # Shield icon: hexagon with inner lines
            points = []
            for i in range(6):
                angle = math.pi / 3 * i - math.pi / 2
                px = cx + math.cos(angle) * (pulse_size - 6)
                py = cy + math.sin(angle) * (pulse_size - 6)
                points.append((px, py))
            pygame.draw.polygon(screen, self.color, points, 2)
            # Inner shield detail
            pygame.draw.circle(screen, self.color, (cx, cy), pulse_size - 10, 2)

        elif self.powerup_type == "homing":
            # Homing icon: target crosshair with arrow
            # Crosshair circles
            pygame.draw.circle(screen, self.color, (cx, cy), pulse_size - 8, 2)
            pygame.draw.circle(screen, self.color, (cx, cy), pulse_size - 12, 2)
            # Crosshair lines
            pygame.draw.line(screen, self.color, (cx - pulse_size + 5, cy), (cx + pulse_size - 5, cy), 2)
            pygame.draw.line(screen, self.color, (cx, cy - pulse_size + 5), (cx, cy + pulse_size - 5), 2)

        elif self.powerup_type == "plasma":
            # Plasma icon: lightning bolt
            bolt_points = [
                (cx, cy - pulse_size + 6),
                (cx - 4, cy - 2),
                (cx + 2, cy - 2),
                (cx - 2, cy + pulse_size - 6),
                (cx + 4, cy + 2),
                (cx - 2, cy + 2)
            ]
            pygame.draw.polygon(screen, self.color, bolt_points)
            pygame.draw.polygon(screen, YELLOW, bolt_points, 2)

        elif self.powerup_type == "multiplier":
            # Multiplier icon: 2x with star
            font = pygame.font.Font(None, 24)
            text = font.render("2X", True, self.color)
            text_rect = text.get_rect(center=(cx, cy))
            screen.blit(text, text_rect)
            # Small stars
            for angle in [0, math.pi/2, math.pi, 3*math.pi/2]:
                sx = cx + math.cos(angle) * (pulse_size - 8)
                sy = cy + math.sin(angle) * (pulse_size - 8)
                pygame.draw.circle(screen, self.color, (int(sx), int(sy)), 2)

    def get_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)


class Bullet:
    def __init__(self, x, y, speed, color, damage=1, homing=False):
        self.x = x
        self.y = y
        self.speed = speed
        self.color = color
        self.width = 4
        self.height = 12
        self.damage = damage
        self.active = True
        self.homing = homing
        self.target = None

    def update(self, enemies=None):
        if self.homing and enemies and self.speed < 0:  # Only for player bullets going up
            # Find nearest enemy that is in front (upward) of the bullet
            min_dist = float('inf')
            closest_enemy = None
            for enemy in enemies:
                # Only target enemies in front (y < bullet.y for upward bullets)
                if enemy.y < self.y:
                    dist = math.sqrt((enemy.x - self.x)**2 + (enemy.y - self.y)**2)
                    if dist < min_dist:
                        min_dist = dist
                        closest_enemy = enemy

            if closest_enemy:
                # Move towards enemy
                dx = closest_enemy.x - self.x
                dy = closest_enemy.y - self.y
                dist = math.sqrt(dx**2 + dy**2)
                if dist > 0:
                    self.x += (dx / dist) * abs(self.speed) * 0.5
                    self.y += (dy / dist) * abs(self.speed) * 1.5
            else:
                self.y += self.speed
        else:
            self.y += self.speed

        if self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False
        if self.x < -20 or self.x > SCREEN_WIDTH + 20:
            self.active = False

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class PlasmaLaser:
    def __init__(self, player_x, player_y):
        self.player_x = player_x
        self.player_y = player_y
        self.width = 8
        self.active = True
        self.pulse = 0

    def update(self, player_x, player_y):
        self.player_x = player_x
        self.player_y = player_y
        self.pulse += 0.2

    def draw(self, screen):
        # Animated plasma beam from player upward to top of screen only
        pulse_width = int(self.width + math.sin(self.pulse) * 2)
        beam_height = self.player_y  # Only draw upward from player

        # Draw outer glow (upward only)
        for i in range(3):
            alpha_width = pulse_width + i * 4
            color_intensity = int(255 - i * 50)
            glow_color = (255, color_intensity // 2, 0)
            pygame.draw.rect(screen, glow_color,
                           (self.player_x - alpha_width//2, 0, alpha_width, beam_height))

        # Draw core beam (upward only)
        pygame.draw.rect(screen, ORANGE,
                        (self.player_x - pulse_width//2, 0, pulse_width, beam_height))
        pygame.draw.rect(screen, YELLOW,
                        (self.player_x - pulse_width//4, 0, pulse_width//2, beam_height))

    def get_hit_rect(self):
        # Collision rect for the laser beam (upward only)
        return pygame.Rect(self.player_x - self.width, 0, self.width * 2, self.player_y)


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

        # Powerup tracking
        self.powerups = {}  # {powerup_type: end_time}
        self.plasma_laser = None
        self.score_multiplier = 1

        try:
            self.image = pygame.image.load(sprite_path)
            self.image = pygame.transform.scale(self.image, (50, 50))
        except:
            self.image = None

        self.width = 50
        self.height = 50

    def move(self, dx):
        self.x += dx * self.speed
        self.x = max(self.width//2, min(SCREEN_WIDTH - self.width//2, self.x))

    def shoot(self, current_time, bullets):
        # Plasma laser doesn't use regular bullets
        if self.plasma_laser:
            return False

        if current_time - self.last_shot > PLAYER_SHOOT_COOLDOWN:
            homing = "homing" in self.powerups
            color = MAGENTA if homing else YELLOW
            bullets.append(Bullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, color, homing=homing))
            self.last_shot = current_time
            return True
        return False

    def activate_powerup(self, powerup_type, current_time):
        duration = random.randint(5000, 7000)  # 5-7 seconds
        end_time = current_time + duration

        # Handle mutual exclusivity between homing and plasma
        if powerup_type == "homing" or powerup_type == "plasma":
            if "homing" in self.powerups:
                del self.powerups["homing"]
            if "plasma" in self.powerups:
                del self.powerups["plasma"]
            self.plasma_laser = None

        # Activate the powerup
        self.powerups[powerup_type] = end_time

        # Special handling for plasma laser
        if powerup_type == "plasma":
            self.plasma_laser = PlasmaLaser(self.x, self.y)

        # Update score multiplier
        self.update_score_multiplier()

    def update_powerups(self, current_time):
        # Remove expired powerups
        expired = [p for p, end_time in self.powerups.items() if current_time >= end_time]
        for powerup in expired:
            del self.powerups[powerup]

        # Deactivate plasma laser if expired
        if "plasma" not in self.powerups:
            self.plasma_laser = None

        # Update score multiplier
        self.update_score_multiplier()

        # Update plasma laser position
        if self.plasma_laser:
            self.plasma_laser.update(self.x, self.y)

    def update_score_multiplier(self):
        self.score_multiplier = 2 if "multiplier" in self.powerups else 1

    def has_shield(self):
        return "shield" in self.powerups

    def hit(self, current_time):
        if current_time > self.invulnerable_time:
            self.lives -= 1
            self.invulnerable_time = current_time + self.invulnerable_duration
            return True
        return False

    def is_invulnerable(self, current_time):
        return current_time < self.invulnerable_time

    def update(self, current_time):
        pass

    def draw(self, screen, current_time):
        if self.is_invulnerable(current_time) and (current_time // 100) % 2:
            return

        # Draw plasma laser first (behind player)
        if self.plasma_laser:
            self.plasma_laser.draw(screen)

        # Draw player sprite
        if self.image:
            screen.blit(self.image, (self.x - self.width//2, self.y - self.height//2))
        else:
            pygame.draw.polygon(screen, GREEN, [
                (self.x, self.y - self.height//2),
                (self.x - self.width//2, self.y + self.height//2),
                (self.x + self.width//2, self.y + self.height//2)
            ])

        # Draw shield effect
        if self.has_shield():
            pulse = math.sin(current_time / 100) * 5
            shield_radius = int(self.width * 0.8 + pulse)
            # Outer shield ring
            pygame.draw.circle(screen, CYAN, (int(self.x), int(self.y)), shield_radius, 3)
            # Inner shield ring
            pygame.draw.circle(screen, (0, 200, 255), (int(self.x), int(self.y)), shield_radius - 5, 2)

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
        self.hit_shake_x = 0
        self.hit_shake_y = 0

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

        if self.hit_shake_x != 0 or self.hit_shake_y != 0:
            self.hit_shake_x *= 0.5
            self.hit_shake_y *= 0.5
            if abs(self.hit_shake_x) < 0.5:
                self.hit_shake_x = 0
            if abs(self.hit_shake_y) < 0.5:
                self.hit_shake_y = 0

    def try_shoot(self, bullets):
        if self.shoot_cooldown == 0 and random.random() < self.shoot_chance:
            bullets.append(Bullet(self.x, self.y + self.height//2, ENEMY_BULLET_SPEED, RED))
            self.shoot_cooldown = random.randint(30, 90)

    def hit(self, damage=1):
        self.health -= damage
        self.damage_flash_timer = 10
        self.hit_shake_x = random.uniform(-3, 3)
        self.hit_shake_y = random.uniform(-3, 3)

        if self.health <= 0:
            self.active = False
            return True, self.points
        return False, 0

    def draw(self, screen):
        draw_x = self.x - self.width//2 + self.hit_shake_x
        draw_y = self.y - self.height//2 + self.hit_shake_y

        if self.image:
            image_to_draw = self.original_image.copy()

            # Flash effect when just hit
            if self.damage_flash_timer > 0 and self.damage_flash_timer % 4 < 2:
                # Apply white flash directly to sprite pixels only
                image_to_draw.fill((255, 255, 255, 180), special_flags=pygame.BLEND_RGBA_ADD)
                screen.blit(image_to_draw, (draw_x, draw_y))
            else:
                # Show damage tint if health is reduced
                health_percent = self.health / self.max_health
                if health_percent < 1.0:  # Show damage from first hit
                    damage_percent = 1 - health_percent
                    # Use power curve (exponent 0.6) to make each damage state more distinct
                    damage_scaled = damage_percent ** 0.6

                    # Universal damage visualization: Add brightness to desaturate (washed out/damaged look)
                    # This works for ALL sprite colors including already-red sprites
                    # Range: 80-180 brightness added to all channels
                    brighten_amount = int(80 + damage_scaled * 100)

                    # Add to all RGB channels to create bright/desaturated damage effect
                    # Red sprites → pinkish/bright red, Green sprites → yellowish/bright, etc.
                    image_to_draw.fill((brighten_amount, brighten_amount, brighten_amount, 0),
                                      special_flags=pygame.BLEND_RGB_ADD)
                    screen.blit(image_to_draw, (draw_x, draw_y))
                else:
                    # Full health, draw normally
                    screen.blit(image_to_draw, (draw_x, draw_y))
        else:
            # Fallback for enemies without sprites
            if self.damage_flash_timer > 0 and self.damage_flash_timer % 4 < 2:
                color = WHITE
            else:
                health_percent = self.health / self.max_health
                if health_percent < 1.0:  # Show damage from first hit
                    damage_percent = 1 - health_percent
                    # Use same power curve scaling for consistency
                    damage_scaled = damage_percent ** 0.6
                    brighten_amount = int(80 + damage_scaled * 100)
                    # Brighten all channels to create desaturated/damaged look
                    r = min(255, self.color[0] + brighten_amount)
                    g = min(255, self.color[1] + brighten_amount)
                    b = min(255, self.color[2] + brighten_amount)
                    color = (r, g, b)
                else:
                    color = self.color
            pygame.draw.rect(screen, color, (draw_x, draw_y, self.width, self.height))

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
        self.current_pattern_sequence = []
        self.sequence_index = 0
        self.formations = [
            'line', 'v_formation', 'cluster', 'mixed', 'wave',
            'spiral', 'diagonal', 'pincer', 'cascade'
        ]

    def start_next_wave(self):
        self.wave_number += 1
        self.enemies_spawned = 0
        self.wave_active = True
        self.spawn_timer = 0
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1

        if not self.current_pattern_sequence or self.sequence_index >= len(self.current_pattern_sequence):
            self.current_pattern_sequence = self._generate_pattern_sequence()
            self.sequence_index = 0

    def _generate_pattern_sequence(self):
        sequence_length = min(3 + self.wave_number // 2, 8)
        available_formations = self.formations.copy()

        if self.wave_number <= 2:
            available_formations = ['line', 'v_formation', 'cluster']
        elif self.wave_number <= 5:
            available_formations = ['line', 'v_formation', 'cluster', 'mixed', 'wave']

        sequence = []
        for _ in range(sequence_length):
            if available_formations:
                formation = random.choice(available_formations)
                sequence.append(formation)
                if random.random() > 0.3:
                    available_formations.remove(formation)

        return sequence

    def spawn_enemy(self, enemies):
        if not self.wave_active:
            return

        self.spawn_timer -= 1
        if self.spawn_timer > 0:
            return

        if self.sequence_index < len(self.current_pattern_sequence):
            formation = self.current_pattern_sequence[self.sequence_index]
            self.sequence_index += 1
        else:
            formation = random.choice(self.formations)

        if formation == 'line':
            self._spawn_line_formation(enemies)
        elif formation == 'v_formation':
            self._spawn_v_formation(enemies)
        elif formation == 'cluster':
            self._spawn_cluster_formation(enemies)
        elif formation == 'wave':
            self._spawn_wave_formation(enemies)
        elif formation == 'spiral':
            self._spawn_spiral_formation(enemies)
        elif formation == 'diagonal':
            self._spawn_diagonal_formation(enemies)
        elif formation == 'pincer':
            self._spawn_pincer_formation(enemies)
        elif formation == 'cascade':
            self._spawn_cascade_formation(enemies)
        else:
            self._spawn_mixed_formation(enemies)

        base_delay = 60
        variation = random.randint(-10, 10)
        self.spawn_timer = max(15, int((base_delay + variation) / self.difficulty_multiplier))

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
        enemy_type = random.choice(["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(5 + self.wave_number // 2, 9)
        for i in range(num_enemies):
            x = (SCREEN_WIDTH / (num_enemies - 1)) * i if num_enemies > 1 else SCREEN_WIDTH // 2
            y = -50 - abs(i - num_enemies // 2) * 30
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_spiral_formation(self, enemies):
        enemy_type = random.choice(["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(6 + self.wave_number // 3, 10)
        center_x = SCREEN_WIDTH // 2

        for i in range(num_enemies):
            angle = (i / num_enemies) * 4 * math.pi
            radius = 30 + i * 15
            x = center_x + math.cos(angle) * radius
            y = -50 - i * 25
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_diagonal_formation(self, enemies):
        enemy_type = random.choice(["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(4 + self.wave_number // 2, 7)
        side = random.choice(['left', 'right'])

        for i in range(num_enemies):
            if side == 'left':
                x = 100 + i * 80
            else:
                x = SCREEN_WIDTH - 100 - i * 80
            y = -50 - i * 40
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_pincer_formation(self, enemies):
        enemy_types = ["green", "red"]
        enemy_type = random.choice(enemy_types)
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_per_side = min(3 + self.wave_number // 3, 5)

        for i in range(num_per_side):
            x_left = 80
            x_right = SCREEN_WIDTH - 80
            y = -50 - i * 50
            enemies.append(Enemy(x_left, y, enemy_type, sprite_path))
            enemies.append(Enemy(x_right, y, enemy_type, sprite_path))
            self.enemies_spawned += 2

    def _spawn_cascade_formation(self, enemies):
        num_columns = random.randint(3, 5)
        column_spacing = SCREEN_WIDTH // (num_columns + 1)

        for col in range(num_columns):
            enemy_type = random.choice(["yellow", "green", "red"])
            sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

            num_in_column = random.randint(2, 4)
            x = column_spacing * (col + 1)

            for row in range(num_in_column):
                y = -50 - row * 60
                enemies.append(Enemy(x, y, enemy_type, sprite_path))
                self.enemies_spawned += 1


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
        self.powerups = []
        self.wave_manager = None
        self.stars = [Star(random.randint(0, SCREEN_WIDTH), random.randint(0, SCREEN_HEIGHT)) for _ in range(100)]

        self.setup_menu()
        self.setup_sounds()

    def setup_sounds(self):
        self.sounds = {
            'shoot': None,
            'enemy_death': None,
            'player_hit': None,
            'game_over': None
        }

        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

            self.sounds['shoot'] = self.generate_sound(frequency=800, duration=0.1, sound_type='shoot')
            if self.sounds['shoot']:
                self.sounds['shoot'].set_volume(0.3)

            self.sounds['enemy_death'] = self.generate_sound(frequency=200, duration=0.3, sound_type='explosion')
            if self.sounds['enemy_death']:
                self.sounds['enemy_death'].set_volume(0.4)

            self.sounds['player_hit'] = self.generate_sound(frequency=300, duration=0.4, sound_type='hit')
            if self.sounds['player_hit']:
                self.sounds['player_hit'].set_volume(0.45)

            self.sounds['game_over'] = self.generate_sound(frequency=150, duration=0.8, sound_type='game_over')
            if self.sounds['game_over']:
                self.sounds['game_over'].set_volume(0.5)

        except Exception as e:
            print(f"Audio initialization failed: {e}")
            pass

    def generate_sound(self, frequency=440, duration=0.1, sample_rate=22050, sound_type='sine'):
        try:
            import numpy as np

            num_samples = int(sample_rate * duration)
            t = np.linspace(0, duration, num_samples, False)

            if sound_type == 'shoot':
                freq_sweep = frequency + (1000 * (1 - t / duration))
                wave = np.sin(2 * np.pi * freq_sweep * t) * 0.3
            elif sound_type == 'explosion':
                wave = np.random.uniform(-0.4, 0.4, num_samples) * (1 - t / duration)
            elif sound_type == 'hit':
                freq_drop = frequency * (1 - 0.8 * t / duration)
                wave = np.sin(2 * np.pi * freq_drop * t) * 0.4
            elif sound_type == 'game_over':
                freq_drop = frequency * (1 - 0.9 * t / duration)
                wave = (np.sin(2 * np.pi * freq_drop * t) + 0.5 * np.sin(2 * np.pi * freq_drop * 2 * t)) * 0.3
            else:
                wave = np.sin(2 * np.pi * frequency * t) * 0.5

            # Convert to 16-bit integers and ensure C-contiguous array
            wave_int = (wave * 32767).astype(np.int16)
            # Create stereo by stacking left and right channels
            stereo = np.zeros((num_samples, 2), dtype=np.int16)
            stereo[:, 0] = wave_int  # Left channel
            stereo[:, 1] = wave_int  # Right channel

            # Ensure the array is C-contiguous
            stereo = np.ascontiguousarray(stereo)

            sound = pygame.sndarray.make_sound(stereo)
            return sound

        except ImportError:
            # Fallback: no numpy available, return None
            print("NumPy not available - audio disabled")
            return None
        except Exception as e:
            print(f"Sound generation failed: {e}")
            return None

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
        self.player.update_powerups(current_time)

        # Update player bullets (pass enemies for homing)
        for bullet in self.player_bullets[:]:
            bullet.update(self.enemies)
            if not bullet.active:
                self.player_bullets.remove(bullet)

        # Update enemy bullets
        for bullet in self.enemy_bullets[:]:
            bullet.update()
            if not bullet.active:
                self.enemy_bullets.remove(bullet)

        # Update powerups
        for powerup in self.powerups[:]:
            powerup.update()
            if not powerup.active:
                self.powerups.remove(powerup)

        # Check powerup collection
        player_rect = self.player.get_rect()
        for powerup in self.powerups[:]:
            if player_rect.colliderect(powerup.get_rect()):
                self.player.activate_powerup(powerup.powerup_type, current_time)
                powerup.active = False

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

        # Enemy bullets vs player (shield blocks bullets)
        for bullet in self.enemy_bullets[:]:
            if player_rect.colliderect(bullet.get_rect()):
                if self.player.has_shield():
                    # Shield blocks bullet
                    bullet.active = False
                else:
                    if self.player.hit(current_time):
                        self.play_sound('player_hit')
                        self.create_explosion(self.player.x, self.player.y, GREEN, big=True)
                    bullet.active = False

        # Plasma laser vs enemies
        if self.player.plasma_laser:
            plasma_rect = self.player.plasma_laser.get_hit_rect()
            for enemy in self.enemies[:]:
                if plasma_rect.colliderect(enemy.get_rect()):
                    points = enemy.points * self.player.score_multiplier
                    self.player.score += points
                    self.play_sound('enemy_death')
                    enemy.active = False
                    is_big_enemy = enemy.points >= 30
                    self.create_explosion(enemy.x, enemy.y, enemy.color, big=is_big_enemy)
                    self.drop_powerup(enemy.x, enemy.y)

                    if enemy.points >= 30:
                        self.wave_manager.start_next_wave()

        # Enemies vs player and player bullets
        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            # Enemy contact with player
            if not self.player.is_invulnerable(current_time) and player_rect.colliderect(enemy_rect):
                if self.player.has_shield():
                    # Shield kills enemy on contact
                    points = enemy.points * self.player.score_multiplier
                    self.player.score += points
                    self.play_sound('enemy_death')
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color, big=enemy.points >= 30)
                    self.drop_powerup(enemy.x, enemy.y)
                else:
                    self.player.hit(current_time)
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN, big=True)
                    enemy.active = False
                    is_big_enemy = enemy.points >= 30
                    self.create_explosion(enemy.x, enemy.y, enemy.color, big=is_big_enemy)

            # Player bullets vs enemies
            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    killed, points = enemy.hit(bullet.damage)
                    bullet.active = False

                    if killed:
                        points_with_multiplier = points * self.player.score_multiplier
                        self.player.score += points_with_multiplier
                        self.play_sound('enemy_death')
                        is_big_enemy = points >= 30
                        self.create_explosion(enemy.x, enemy.y, enemy.color, big=is_big_enemy)
                        self.drop_powerup(enemy.x, enemy.y)

                        if points >= 30:
                            self.wave_manager.start_next_wave()
                    else:
                        for _ in range(3):
                            self.particles.append(Particle(enemy.x, enemy.y, enemy.color))
                    break

    def drop_powerup(self, x, y):
        # Balanced drop chance: 20% chance to drop a powerup
        if random.random() < 0.20:
            powerup_types = ["shield", "homing", "plasma", "multiplier"]
            powerup_type = random.choice(powerup_types)
            self.powerups.append(Powerup(x, y, powerup_type))

    def create_explosion(self, x, y, color, big=False):
        explosion_type = 'big' if big else 'normal'
        num_particles = random.randint(25, 40) if big else random.randint(15, 25)

        for _ in range(num_particles):
            self.particles.append(Particle(x, y, color, explosion_type))

        if big:
            for _ in range(random.randint(10, 15)):
                bright_color = (
                    min(255, color[0] + 100),
                    min(255, color[1] + 100),
                    min(255, color[2] + 100)
                )
                self.particles.append(Particle(x, y, bright_color, explosion_type))

    def draw_game(self):
        self.screen.fill(BLACK)

        for star in self.stars:
            star.draw(self.screen)

        current_time = pygame.time.get_ticks()
        self.player.draw(self.screen, current_time)

        for enemy in self.enemies:
            enemy.draw(self.screen)

        for bullet in self.player_bullets:
            bullet.draw(self.screen)

        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)

        for particle in self.particles:
            particle.draw(self.screen)

        # Draw powerups
        for powerup in self.powerups:
            powerup.draw(self.screen)

        # Draw UI
        score_text = self.font_small.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        lives_text = self.font_small.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (10, 50))

        wave_text = self.font_small.render(f"Wave: {self.wave_manager.wave_number}", True, WHITE)
        self.screen.blit(wave_text, (SCREEN_WIDTH - 150, 10))

        # Draw active powerups UI
        self.draw_powerup_ui(current_time)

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

    def draw_powerup_ui(self, current_time):
        """Draw active powerups with circular progress indicators"""
        if not self.player.powerups:
            return

        # Draw powerup status in bottom-left corner for better UX
        x_start = 20
        y_start = SCREEN_HEIGHT - 70
        icon_size = 35
        spacing = 50

        for i, (powerup_type, end_time) in enumerate(self.player.powerups.items()):
            # Calculate progress (0 to 1)
            total_duration = 6000  # Average of 5-7 seconds
            remaining_time = max(0, end_time - current_time)
            progress = remaining_time / total_duration

            cx = x_start + (i * spacing)
            cy = y_start

            # Color based on type
            if powerup_type == "shield":
                color = CYAN
            elif powerup_type == "homing":
                color = MAGENTA
            elif powerup_type == "plasma":
                color = ORANGE
            elif powerup_type == "multiplier":
                color = YELLOW

            # Draw background circle
            pygame.draw.circle(self.screen, (30, 30, 30), (cx, cy), icon_size // 2)

            # Draw circular progress indicator (arc that depletes)
            if progress > 0:
                # Draw full circle background
                pygame.draw.circle(self.screen, (60, 60, 60), (cx, cy), icon_size // 2, 3)

                # Draw progress arc
                start_angle = -math.pi / 2  # Start at top
                end_angle = start_angle + (2 * math.pi * progress)

                # Draw arc segments for smooth circle
                if progress > 0.01:
                    points = [(cx, cy)]
                    for angle in [start_angle + (end_angle - start_angle) * t / 20 for t in range(21)]:
                        px = cx + math.cos(angle) * (icon_size // 2)
                        py = cy + math.sin(angle) * (icon_size // 2)
                        points.append((px, py))

                    if len(points) > 2:
                        pygame.draw.polygon(self.screen, color + (100,) if len(color) == 3 else color, points)

                    # Draw progress border
                    for angle in [start_angle + (end_angle - start_angle) * t / 30 for t in range(31)]:
                        px = cx + math.cos(angle) * (icon_size // 2)
                        py = cy + math.sin(angle) * (icon_size // 2)
                        pygame.draw.circle(self.screen, color, (int(px), int(py)), 2)

            # Draw mini icon in center
            mini_size = icon_size // 2 - 5
            if powerup_type == "shield":
                # Mini shield
                pygame.draw.circle(self.screen, color, (cx, cy), mini_size // 2, 2)
            elif powerup_type == "homing":
                # Mini crosshair
                pygame.draw.line(self.screen, color, (cx - mini_size//2, cy), (cx + mini_size//2, cy), 2)
                pygame.draw.line(self.screen, color, (cx, cy - mini_size//2), (cx, cy + mini_size//2), 2)
            elif powerup_type == "plasma":
                # Mini lightning
                bolt = [(cx, cy-mini_size//2), (cx-3, cy), (cx+3, cy+mini_size//2)]
                pygame.draw.lines(self.screen, color, False, bolt, 2)
            elif powerup_type == "multiplier":
                # Mini 2x
                font = pygame.font.Font(None, 16)
                text = font.render("2X", True, color)
                text_rect = text.get_rect(center=(cx, cy))
                self.screen.blit(text, text_rect)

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
