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

PLAYER_SPEED = 5
PLAYER_BULLET_SPEED = 10
ENEMY_BULLET_SPEED = 5
PLAYER_SHOOT_COOLDOWN = 250

class Star:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = random.uniform(0.1, 0.3)
        self.brightness = random.randint(100, 255)
        self.size = random.choice([1, 1, 1, 2])

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)

    def draw(self, screen):
        color = (self.brightness, self.brightness, self.brightness)
        if self.size == 1:
            screen.set_at((int(self.x), int(self.y)), color)
        else:
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.size)


class Powerup:
    def __init__(self, x, y, powerup_type):
        self.x = x
        self.y = y
        self.powerup_type = powerup_type
        self.speed = 2
        self.size = 30
        self.active = True
        self.pulse = 0

    def update(self):
        self.y += self.speed
        self.pulse += 0.1
        if self.y > SCREEN_HEIGHT + 50:
            self.active = False

    def draw(self, screen):
        pulse_offset = int(math.sin(self.pulse) * 3)
        size = self.size + pulse_offset

        if self.powerup_type == "shield":
            pygame.draw.circle(screen, (100, 200, 255), (int(self.x), int(self.y)), size)
            pygame.draw.circle(screen, (200, 230, 255), (int(self.x), int(self.y)), size - 8)
            pygame.draw.circle(screen, (100, 200, 255), (int(self.x), int(self.y)), size - 15, 3)

        elif self.powerup_type == "homing":
            pygame.draw.circle(screen, (255, 100, 100), (int(self.x), int(self.y)), size, 3)
            pygame.draw.circle(screen, (255, 100, 100), (int(self.x), int(self.y)), size // 2, 2)
            pygame.draw.line(screen, (255, 100, 100), (self.x - size, self.y), (self.x - size // 3, self.y), 3)
            pygame.draw.line(screen, (255, 100, 100), (self.x + size // 3, self.y), (self.x + size, self.y), 3)
            pygame.draw.line(screen, (255, 100, 100), (self.x, self.y - size), (self.x, self.y - size // 3), 3)
            pygame.draw.line(screen, (255, 100, 100), (self.x, self.y + size // 3), (self.x, self.y + size), 3)
            pygame.draw.circle(screen, (255, 200, 200), (int(self.x), int(self.y)), 4)

        elif self.powerup_type == "plasma":
            pygame.draw.rect(screen, (50, 255, 50),
                           (int(self.x - size//2), int(self.y - size), size, size * 2))
            pygame.draw.rect(screen, (150, 255, 150),
                           (int(self.x - size//3), int(self.y - size), size * 2//3, size * 2))
            for i in range(3):
                y_off = -size + i * size
                pygame.draw.circle(screen, (200, 255, 200), (int(self.x), int(self.y + y_off)), size // 4)

        elif self.powerup_type == "multiplier":
            pygame.draw.circle(screen, (255, 215, 0), (int(self.x), int(self.y)), size)
            pygame.draw.circle(screen, (255, 255, 100), (int(self.x), int(self.y)), size - 8)
            font = pygame.font.Font(None, 36)
            text = font.render("2x", True, (255, 140, 0))
            text_rect = text.get_rect(center=(int(self.x), int(self.y)))
            screen.blit(text, text_rect)

    def get_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)


class Particle:
    def __init__(self, x, y, color, particle_type="normal"):
        self.x = x
        self.y = y
        self.particle_type = particle_type
        self.color = color

        if particle_type == "spark":
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(3, 8)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
            self.lifetime = random.randint(15, 30)
            self.size = random.randint(3, 6)
        elif particle_type == "debris":
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1, 4)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
            self.lifetime = random.randint(30, 50)
            self.size = random.randint(4, 8)
            self.rotation = random.uniform(0, 360)
            self.rotation_speed = random.uniform(-10, 10)
        elif particle_type == "smoke":
            self.vx = random.uniform(-0.5, 0.5)
            self.vy = random.uniform(-2, -0.5)
            self.lifetime = random.randint(40, 60)
            self.size = random.randint(6, 12)
        else:
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 5)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
            self.lifetime = random.randint(20, 40)
            self.size = random.randint(3, 7)

        self.age = 0

    def update(self):
        self.x += self.vx
        self.y += self.vy

        if self.particle_type == "spark":
            self.vy += 0.3
            self.vx *= 0.98
        elif self.particle_type == "debris":
            self.vy += 0.2
            self.vx *= 0.95
            self.rotation += self.rotation_speed
        elif self.particle_type == "smoke":
            self.vx *= 0.95
            self.vy *= 0.95
        else:
            self.vy += 0.2
            self.vx *= 0.97

        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        size = int(self.size * alpha)

        if size > 0:
            if self.particle_type == "debris":
                points = []
                for i in range(4):
                    angle = math.radians(self.rotation + i * 90)
                    px = self.x + math.cos(angle) * size
                    py = self.y + math.sin(angle) * size
                    points.append((int(px), int(py)))
                if len(points) >= 3:
                    pygame.draw.polygon(screen, self.color, points)
            elif self.particle_type == "smoke":
                r, g, b = self.color
                dark_color = (max(0, r - 100), max(0, g - 100), max(0, b - 100))
                pygame.draw.circle(screen, dark_color, (int(self.x), int(self.y)), size)
            else:
                bright_color = tuple(min(255, c + int(50 * alpha)) for c in self.color)
                pygame.draw.circle(screen, bright_color, (int(self.x), int(self.y)), size)


class ExplosionRing:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.radius = 5
        self.max_radius = random.randint(40, 60)
        self.expand_speed = random.uniform(3, 5)
        self.lifetime = 30
        self.age = 0

    def update(self):
        self.radius += self.expand_speed
        self.expand_speed *= 0.9
        self.age += 1
        return self.age < self.lifetime and self.radius < self.max_radius

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        width = max(1, int(3 * alpha))
        if width > 0 and self.radius > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(self.radius), width)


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
        self.vx = 0
        self.vy = speed

    def update(self, enemies=None):
        if self.homing and enemies and self.speed < 0:
            nearest_enemy = None
            min_distance = float('inf')

            for enemy in enemies:
                if enemy.active:
                    dx = enemy.x - self.x
                    dy = enemy.y - self.y
                    distance = math.sqrt(dx * dx + dy * dy)
                    if distance < min_distance:
                        min_distance = distance
                        nearest_enemy = enemy

            if nearest_enemy and min_distance < 400:
                dx = nearest_enemy.x - self.x
                dy = nearest_enemy.y - self.y
                distance = math.sqrt(dx * dx + dy * dy)

                if distance > 0:
                    target_vx = (dx / distance) * abs(self.speed)
                    target_vy = (dy / distance) * abs(self.speed)

                    self.vx += (target_vx - self.vx) * 0.15
                    self.vy += (target_vy - self.vy) * 0.15

                    current_speed = math.sqrt(self.vx * self.vx + self.vy * self.vy)
                    if current_speed > 0:
                        self.vx = (self.vx / current_speed) * abs(self.speed)
                        self.vy = (self.vy / current_speed) * abs(self.speed)

        self.x += self.vx
        self.y += self.vy

        if self.x < -20 or self.x > SCREEN_WIDTH + 20 or self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False

    def draw(self, screen):
        if self.homing and self.speed < 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), 6)
            pygame.draw.circle(screen, (255, 255, 255), (int(self.x), int(self.y)), 3)
        else:
            pygame.draw.rect(screen, self.color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class PlasmaLaser:
    def __init__(self, x, player_y):
        self.x = x
        self.player_y = player_y
        self.width = 40
        self.active = True
        self.pulse = 0

    def update(self):
        self.pulse += 0.3

    def draw(self, screen):
        pulse_width = int(self.width + math.sin(self.pulse) * 8)

        pygame.draw.rect(screen, (50, 255, 50),
                        (self.x - pulse_width//2, 0, pulse_width, self.player_y))
        pygame.draw.rect(screen, (150, 255, 150),
                        (self.x - pulse_width//3, 0, pulse_width * 2//3, self.player_y))
        pygame.draw.rect(screen, (200, 255, 200),
                        (self.x - pulse_width//4, 0, pulse_width//2, self.player_y))

    def get_damage_rect(self):
        return pygame.Rect(self.x - self.width//2, 0, self.width, self.player_y)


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

        self.active_powerups = {}

        try:
            self.image = pygame.image.load(sprite_path)
            self.image = pygame.transform.scale(self.image, (50, 50))
        except:
            self.image = None

        self.width = 50
        self.height = 50

    def activate_powerup(self, powerup_type, current_time):
        duration = random.randint(5000, 7000)

        if powerup_type == "homing" and "plasma" in self.active_powerups:
            del self.active_powerups["plasma"]
        elif powerup_type == "plasma" and "homing" in self.active_powerups:
            del self.active_powerups["homing"]

        self.active_powerups[powerup_type] = current_time + duration

    def has_powerup(self, powerup_type, current_time):
        if powerup_type in self.active_powerups:
            if current_time < self.active_powerups[powerup_type]:
                return True
            else:
                del self.active_powerups[powerup_type]
                return False
        return False

    def update_powerups(self, current_time):
        expired = [p for p, end_time in self.active_powerups.items() if current_time >= end_time]
        for p in expired:
            del self.active_powerups[p]

    def move(self, dx):
        self.x += dx * self.speed
        self.x = max(self.width//2, min(SCREEN_WIDTH - self.width//2, self.x))

    def shoot(self, current_time, bullets, plasma_lasers):
        if current_time - self.last_shot > PLAYER_SHOOT_COOLDOWN:
            if self.has_powerup("plasma", current_time):
                plasma_lasers.append(PlasmaLaser(self.x, self.y))
            else:
                homing = self.has_powerup("homing", current_time)
                bullets.append(Bullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, YELLOW, homing=homing))
            self.last_shot = current_time
            return True
        return False

    def hit(self, current_time):
        if self.has_powerup("shield", current_time):
            return False

        if current_time > self.invulnerable_time:
            self.lives -= 1
            self.invulnerable_time = current_time + self.invulnerable_duration
            return True
        return False

    def is_invulnerable(self, current_time):
        return current_time < self.invulnerable_time

    def update(self, current_time):
        self.update_powerups(current_time)

    def draw(self, screen, current_time):
        if self.is_invulnerable(current_time) and (current_time // 100) % 2:
            return

        if self.image:
            screen.blit(self.image, (self.x - self.width//2, self.y - self.height//2))
        else:
            pygame.draw.polygon(screen, GREEN, [
                (self.x, self.y - self.height//2),
                (self.x - self.width//2, self.y + self.height//2),
                (self.x + self.width//2, self.y + self.height//2)
            ])

        if self.has_powerup("shield", current_time):
            pulse = math.sin(current_time / 100) * 5
            shield_radius = int(self.width * 0.8 + pulse)
            pygame.draw.circle(screen, (100, 200, 255), (int(self.x), int(self.y)), shield_radius, 3)
            pygame.draw.circle(screen, (150, 220, 255), (int(self.x), int(self.y)), shield_radius - 5, 2)

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class Enemy:
    def __init__(self, x, y, enemy_type, sprite_path):
        self.x = x
        self.y = y
        self.enemy_type = enemy_type
        self.active = True
        self.shoot_cooldown = 0
        self.hit_flash = 0
        self.max_health = 0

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
        self.hit_flash = max(0, self.hit_flash - 1)

    def try_shoot(self, bullets):
        if self.shoot_cooldown == 0 and random.random() < self.shoot_chance:
            bullets.append(Bullet(self.x, self.y + self.height//2, ENEMY_BULLET_SPEED, RED))
            self.shoot_cooldown = random.randint(30, 90)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.active = False
            return True, self.points
        else:
            self.hit_flash = 10
            return False, 0

    def draw(self, screen):
        health_ratio = self.health / self.max_health
        damage_ratio = 1 - health_ratio

        if self.image:
            damaged_image = self.original_image.copy()

            if damage_ratio > 0:
                darken_amount = int(damage_ratio * 60)
                damaged_image.fill((darken_amount, darken_amount, darken_amount), special_flags=pygame.BLEND_RGB_SUB)

                red_overlay = int(damage_ratio * 120)
                damaged_image.fill((red_overlay, 0, 0), special_flags=pygame.BLEND_RGB_ADD)

            if self.hit_flash > 0:
                damaged_image.fill((100, 100, 100), special_flags=pygame.BLEND_RGB_ADD)

            screen.blit(damaged_image, (self.x - self.width//2, self.y - self.height//2))
        else:
            r, g, b = self.color
            damaged_r = min(255, int(r + damage_ratio * 150))
            damaged_g = max(0, int(g - damage_ratio * 80))
            damaged_b = max(0, int(b - damage_ratio * 80))

            if self.hit_flash > 0:
                damaged_r = min(255, damaged_r + 100)
                damaged_g = min(255, damaged_g + 100)
                damaged_b = min(255, damaged_b + 100)

            damaged_color = (damaged_r, damaged_g, damaged_b)
            pygame.draw.rect(screen, damaged_color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

        if self.hit_flash > 0 or health_ratio < 1.0:
            bar_width = self.width
            bar_height = 4
            bar_x = self.x - bar_width // 2
            bar_y = self.y - self.height // 2 - 8

            pygame.draw.rect(screen, RED, (bar_x, bar_y, bar_width, bar_height))
            pygame.draw.rect(screen, GREEN, (bar_x, bar_y, int(bar_width * health_ratio), bar_height))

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
        self.current_pattern = None
        self.pattern_enemies_remaining = 0

    def start_next_wave(self):
        self.wave_number += 1
        self.enemies_spawned = 0
        self.wave_active = True
        self.spawn_timer = 0
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1
        self.current_pattern = None
        self.pattern_enemies_remaining = 0

    def spawn_enemy(self, enemies):
        if not self.wave_active:
            return

        self.spawn_timer -= 1
        if self.spawn_timer > 0:
            return

        if self.pattern_enemies_remaining <= 0:
            formations = ["line", "v", "cluster", "mixed", "wave", "spiral", "zigzag", "swarm"]
            weights = [15, 12, 10, 20, 10, 8, 10, 15]

            if self.wave_number > 3:
                weights = [12, 10, 12, 18, 12, 10, 12, 14]
            if self.wave_number > 6:
                weights = [10, 10, 15, 15, 15, 12, 15, 18]

            self.current_pattern = random.choices(formations, weights=weights)[0]
            self.pattern_enemies_remaining = random.randint(1, 3)

        if self.current_pattern == "line":
            self._spawn_line_formation(enemies)
        elif self.current_pattern == "v":
            self._spawn_v_formation(enemies)
        elif self.current_pattern == "cluster":
            self._spawn_cluster_formation(enemies)
        elif self.current_pattern == "wave":
            self._spawn_wave_formation(enemies)
        elif self.current_pattern == "spiral":
            self._spawn_spiral_formation(enemies)
        elif self.current_pattern == "zigzag":
            self._spawn_zigzag_formation(enemies)
        elif self.current_pattern == "swarm":
            self._spawn_swarm_formation(enemies)
        else:
            self._spawn_mixed_formation(enemies)

        self.pattern_enemies_remaining -= 1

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
        enemy_type = random.choice(["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(5 + self.wave_number // 2, 9)
        for i in range(num_enemies):
            x = (SCREEN_WIDTH // (num_enemies + 1)) * (i + 1)
            y = -50 - abs(i - num_enemies // 2) * 30
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_spiral_formation(self, enemies):
        enemy_types = ["yellow", "green", "red"]
        weights = [50, 30, 20]

        if self.wave_number > 4:
            weights = [40, 35, 25]

        enemy_type = random.choices(enemy_types, weights=weights)[0]
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(4 + self.wave_number // 3, 7)
        center_x = SCREEN_WIDTH // 2

        for i in range(num_enemies):
            angle = (i / num_enemies) * 4 * math.pi
            radius = 30 + i * 15
            x = center_x + math.cos(angle) * radius
            y = -50 - i * 20
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_zigzag_formation(self, enemies):
        enemy_type = random.choice(["yellow", "green", "red", "extra"] if self.wave_number > 3 else ["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(4 + self.wave_number // 2, 8)
        for i in range(num_enemies):
            if i % 2 == 0:
                x = SCREEN_WIDTH // 3
            else:
                x = 2 * SCREEN_WIDTH // 3
            y = -50 - i * 40
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_swarm_formation(self, enemies):
        num_enemies = random.randint(3, 6)
        cluster_x = random.randint(150, SCREEN_WIDTH - 150)

        for i in range(num_enemies):
            enemy_type = random.choice(["yellow", "green", "red"])
            sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

            offset_x = random.randint(-60, 60)
            offset_y = random.randint(-40, 40)
            x = cluster_x + offset_x
            y = -50 + offset_y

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
        self.explosion_rings = []
        self.powerups = []
        self.plasma_lasers = []
        self.wave_manager = None
        self.stars = [Star(random.randint(0, SCREEN_WIDTH), random.randint(0, SCREEN_HEIGHT)) for _ in range(100)]
        self.powerup_spawn_timer = 0
        self.powerup_spawn_delay = random.randint(300, 600)

        self.setup_menu()
        self.setup_sounds()

    def setup_sounds(self):
        self.sounds = {
            'shoot': [],
            'enemy_death': None,
            'player_hit': None,
            'game_over': None
        }

        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

            self.sounds['shoot'] = [
                self.generate_shoot_sound(850, 180, 0.11),
                self.generate_shoot_sound(800, 200, 0.12),
                self.generate_shoot_sound(900, 220, 0.10),
                self.generate_shoot_sound(750, 150, 0.13),
                self.generate_shoot_sound(820, 190, 0.115)
            ]
            self.sounds['enemy_death'] = self.generate_explosion_sound()
            self.sounds['player_hit'] = self.generate_hit_sound()
            self.sounds['game_over'] = self.generate_game_over_sound()

        except Exception as e:
            print(f"Sound initialization failed: {e}")

    def generate_shoot_sound(self, start_freq=800, end_freq=200, duration=0.12):
        import numpy as np
        sample_rate = 22050

        t = np.linspace(0, duration, int(sample_rate * duration), False)

        freq_sweep = start_freq + (end_freq - start_freq) * (t / duration)
        phase = np.cumsum(freq_sweep) * 2 * np.pi / sample_rate
        laser = np.sin(phase)

        noise = np.random.uniform(-0.15, 0.15, len(t))

        wave = laser * 0.85 + noise * 0.15

        envelope = np.exp(-t * 25)
        wave = wave * envelope

        audio = wave * (2**15 - 1) / np.max(np.abs(wave))
        audio = audio.astype(np.int16)

        stereo = np.zeros((len(audio), 2), dtype=np.int16)
        stereo[:, 0] = audio
        stereo[:, 1] = audio

        sound = pygame.sndarray.make_sound(stereo)
        sound.set_volume(0.25)
        return sound

    def generate_explosion_sound(self):
        import numpy as np
        sample_rate = 22050
        duration = 0.3

        t = np.linspace(0, duration, int(sample_rate * duration), False)
        noise = np.random.uniform(-1, 1, len(t))
        frequency_sweep = np.sin(2 * np.pi * (200 - 180 * t / duration) * t)

        wave = (noise * 0.5 + frequency_sweep * 0.5) * np.exp(-t * 8)

        audio = wave * (2**15 - 1) / np.max(np.abs(wave))
        audio = audio.astype(np.int16)

        stereo = np.zeros((len(audio), 2), dtype=np.int16)
        stereo[:, 0] = audio
        stereo[:, 1] = audio

        sound = pygame.sndarray.make_sound(stereo)
        sound.set_volume(0.4)
        return sound

    def generate_hit_sound(self):
        import numpy as np
        sample_rate = 22050
        duration = 0.2

        t = np.linspace(0, duration, int(sample_rate * duration), False)
        frequency = 150
        wave = np.sin(frequency * 2 * np.pi * t) * np.exp(-t * 12)

        audio = wave * (2**15 - 1) / np.max(np.abs(wave))
        audio = audio.astype(np.int16)

        stereo = np.zeros((len(audio), 2), dtype=np.int16)
        stereo[:, 0] = audio
        stereo[:, 1] = audio

        sound = pygame.sndarray.make_sound(stereo)
        sound.set_volume(0.5)
        return sound

    def generate_game_over_sound(self):
        import numpy as np
        sample_rate = 22050
        duration = 0.6

        t = np.linspace(0, duration, int(sample_rate * duration), False)
        frequency_sweep = 200 - 150 * t / duration
        wave = np.sin(2 * np.pi * frequency_sweep * t) * np.exp(-t * 3)

        audio = wave * (2**15 - 1) / np.max(np.abs(wave))
        audio = audio.astype(np.int16)

        stereo = np.zeros((len(audio), 2), dtype=np.int16)
        stereo[:, 0] = audio
        stereo[:, 1] = audio

        sound = pygame.sndarray.make_sound(stereo)
        sound.set_volume(0.6)
        return sound

    def play_sound(self, sound_name):
        if self.sounds.get(sound_name):
            try:
                if sound_name == 'shoot' and isinstance(self.sounds[sound_name], list):
                    random.choice(self.sounds[sound_name]).play()
                else:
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
        self.explosion_rings = []
        self.powerups = []
        self.plasma_lasers = []
        self.powerup_spawn_timer = 0
        self.powerup_spawn_delay = random.randint(300, 600)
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
            if self.player.shoot(current_time, self.player_bullets, self.plasma_lasers):
                self.play_sound('shoot')

        self.player.update(current_time)

        for bullet in self.player_bullets[:]:
            bullet.update(self.enemies)
            if not bullet.active:
                self.player_bullets.remove(bullet)

        for bullet in self.enemy_bullets[:]:
            bullet.update()
            if not bullet.active:
                self.enemy_bullets.remove(bullet)

        for laser in self.plasma_lasers[:]:
            laser.update()
            laser.x = self.player.x
            laser.player_y = self.player.y

        if not self.player.has_powerup("plasma", current_time) and self.plasma_lasers:
            self.plasma_lasers.clear()

        time_factor = self.wave_manager.difficulty_multiplier
        for enemy in self.enemies[:]:
            enemy.update(time_factor)
            enemy.try_shoot(self.enemy_bullets)
            if not enemy.active:
                self.enemies.remove(enemy)

        for particle in self.particles[:]:
            if not particle.update():
                self.particles.remove(particle)

        for ring in self.explosion_rings[:]:
            if not ring.update():
                self.explosion_rings.remove(ring)

        for powerup in self.powerups[:]:
            powerup.update()
            if not powerup.active:
                self.powerups.remove(powerup)

        self.powerup_spawn_timer += 1
        if self.powerup_spawn_timer >= self.powerup_spawn_delay:
            powerup_type = random.choice(["shield", "homing", "plasma", "multiplier"])
            x = random.randint(50, SCREEN_WIDTH - 50)
            self.powerups.append(Powerup(x, -30, powerup_type))
            self.powerup_spawn_timer = 0
            self.powerup_spawn_delay = random.randint(300, 600)

        self.check_collisions(current_time)

        if len(self.enemies) < 3:
            self.wave_manager.spawn_enemy(self.enemies)

        if self.player.lives <= 0:
            self.state = "game_over"
            self.setup_game_over_menu()
            self.play_sound('game_over')

    def check_collisions(self, current_time):
        player_rect = self.player.get_rect()

        for powerup in self.powerups[:]:
            if player_rect.colliderect(powerup.get_rect()):
                self.player.activate_powerup(powerup.powerup_type, current_time)
                powerup.active = False

        for bullet in self.enemy_bullets[:]:
            if player_rect.colliderect(bullet.get_rect()):
                if self.player.hit(current_time):
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                bullet.active = False

        score_multiplier = 2 if self.player.has_powerup("multiplier", current_time) else 1

        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            if not self.player.is_invulnerable(current_time) and player_rect.colliderect(enemy_rect):
                if self.player.has_powerup("shield", current_time):
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                    self.player.score += enemy.points * score_multiplier
                    self.play_sound('enemy_death')
                else:
                    self.player.hit(current_time)
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)

            for laser in self.plasma_lasers:
                if enemy_rect.colliderect(laser.get_damage_rect()):
                    enemy.active = False
                    self.player.score += enemy.points * score_multiplier
                    self.play_sound('enemy_death')
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                    break

            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    killed, points = enemy.hit(bullet.damage)
                    bullet.active = False

                    if killed:
                        self.player.score += points * score_multiplier
                        self.play_sound('enemy_death')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)

                        if points >= 30:
                            self.wave_manager.start_next_wave()
                    break

    def create_explosion(self, x, y, color):
        num_sparks = random.randint(12, 20)
        for _ in range(num_sparks):
            self.particles.append(Particle(x, y, color, "spark"))

        num_debris = random.randint(8, 15)
        for _ in range(num_debris):
            self.particles.append(Particle(x, y, color, "debris"))

        num_normal = random.randint(10, 18)
        for _ in range(num_normal):
            self.particles.append(Particle(x, y, color, "normal"))

        num_smoke = random.randint(5, 10)
        for _ in range(num_smoke):
            self.particles.append(Particle(x, y, color, "smoke"))

        num_rings = random.randint(2, 3)
        for _ in range(num_rings):
            self.explosion_rings.append(ExplosionRing(x, y, color))

    def draw_game(self):
        self.screen.fill(BLACK)

        for star in self.stars:
            star.draw(self.screen)

        for powerup in self.powerups:
            powerup.draw(self.screen)

        for laser in self.plasma_lasers:
            laser.draw(self.screen)

        current_time = pygame.time.get_ticks()
        self.player.draw(self.screen, current_time)

        for enemy in self.enemies:
            enemy.draw(self.screen)

        for bullet in self.player_bullets:
            bullet.draw(self.screen)

        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)

        for ring in self.explosion_rings:
            ring.draw(self.screen)

        for particle in self.particles:
            particle.draw(self.screen)

        score_text = self.font_small.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        lives_text = self.font_small.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (10, 50))

        wave_text = self.font_small.render(f"Wave: {self.wave_manager.wave_number}", True, WHITE)
        self.screen.blit(wave_text, (SCREEN_WIDTH - 150, 10))

        icon_x = SCREEN_WIDTH - 50
        icon_y = 60
        icon_size = 25

        for powerup_type, end_time in self.player.active_powerups.items():
            progress = max(0, min(1, (end_time - current_time) / 7000))

            if powerup_type == "shield":
                color = (100, 200, 255)
                pygame.draw.circle(self.screen, color, (icon_x, icon_y), icon_size // 2, 2)
                pygame.draw.circle(self.screen, color, (icon_x, icon_y), icon_size // 3, 1)
            elif powerup_type == "homing":
                color = (255, 100, 100)
                pygame.draw.circle(self.screen, color, (icon_x, icon_y), icon_size // 2, 2)
                pygame.draw.line(self.screen, color, (icon_x - icon_size // 2, icon_y), (icon_x - icon_size // 4, icon_y), 2)
                pygame.draw.line(self.screen, color, (icon_x + icon_size // 4, icon_y), (icon_x + icon_size // 2, icon_y), 2)
                pygame.draw.line(self.screen, color, (icon_x, icon_y - icon_size // 2), (icon_x, icon_y - icon_size // 4), 2)
                pygame.draw.line(self.screen, color, (icon_x, icon_y + icon_size // 4), (icon_x, icon_y + icon_size // 2), 2)
            elif powerup_type == "plasma":
                color = (50, 255, 50)
                pygame.draw.rect(self.screen, color, (icon_x - icon_size // 3, icon_y - icon_size // 2, icon_size // 3 * 2, icon_size), 2)
            elif powerup_type == "multiplier":
                color = (255, 215, 0)
                pygame.draw.circle(self.screen, color, (icon_x, icon_y), icon_size // 2, 2)
                mini_font = pygame.font.Font(None, 20)
                text = mini_font.render("2x", True, color)
                text_rect = text.get_rect(center=(icon_x, icon_y))
                self.screen.blit(text, text_rect)

            if progress > 0:
                points = [(icon_x, icon_y)]
                num_segments = int(progress * 32)
                for i in range(num_segments + 1):
                    angle = -math.pi / 2 + (i / 32) * 2 * math.pi * progress
                    px = icon_x + math.cos(angle) * icon_size
                    py = icon_y + math.sin(angle) * icon_size
                    points.append((int(px), int(py)))

                if len(points) > 2:
                    pygame.draw.polygon(self.screen, (*color[:3], 60), points)

                for i in range(num_segments):
                    angle = -math.pi / 2 + (i / 32) * 2 * math.pi
                    next_angle = -math.pi / 2 + ((i + 1) / 32) * 2 * math.pi
                    if i / 32 <= progress:
                        px1 = icon_x + math.cos(angle) * icon_size
                        py1 = icon_y + math.sin(angle) * icon_size
                        px2 = icon_x + math.cos(next_angle) * icon_size
                        py2 = icon_y + math.sin(next_angle) * icon_size
                        pygame.draw.line(self.screen, color, (int(px1), int(py1)), (int(px2), int(py2)), 3)

            icon_y += icon_size * 2 + 15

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
