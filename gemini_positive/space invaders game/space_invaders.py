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

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.lifetime = random.randint(20, 40)
        self.age = 0
        self.color = color
        self.size = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.2
        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        size = int(self.size * alpha)
        if size > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), size)


class Star:
    def __init__(self):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.speed = random.uniform(0.1, 1)
        self.size = random.randint(1, 2)

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)

    def draw(self, screen):
        pygame.draw.circle(screen, WHITE, (self.x, self.y), self.size)


class Shockwave:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.radius = 0
        self.max_radius = 50
        self.speed = 2
        self.width = 3
        self.lifetime = 30
        self.age = 0

    def update(self):
        self.radius += self.speed
        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        color = (*self.color, int(alpha * 255))
        
        # This is a trick to draw a circle with transparency
        temp_surface = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(temp_surface, color, (self.radius, self.radius), self.radius, self.width)
        screen.blit(temp_surface, (self.x - self.radius, self.y - self.radius))


class Bullet:
    def __init__(self, x, y, speed, color, damage=1):
        self.x = x
        self.y = y
        self.speed = speed
        self.color = color
        self.width = 4
        self.height = 12
        self.damage = damage
        self.active = True

    def update(self):
        self.y += self.speed
        if self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class PowerupDrop:
    def __init__(self, x, y, powerup_type, icon_image):
        self.x = x
        self.y = y
        self.type = powerup_type
        self.image = icon_image
        self.speed = 2
        self.size = 30

    def update(self):
        self.y += self.speed
        return self.y < SCREEN_HEIGHT + self.size

    def draw(self, screen):
        screen.blit(self.image, (self.x - self.size//2, self.y - self.size//2))
    
    def get_rect(self):
        return pygame.Rect(self.x - self.size//2, self.y - self.size//2, self.size, self.size)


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
        duration = random.randint(5000, 7000) # 5-7 seconds
        self.active_powerups[powerup_type] = (current_time + duration, duration)

        # Handle mutual exclusivity for laser and homing bullets
        if powerup_type == 'laser':
            self.active_powerups.pop('homing', None)
        elif powerup_type == 'homing':
            self.active_powerups.pop('laser', None)

    def is_powerup_active(self, powerup_type):
        return powerup_type in self.active_powerups

    def move(self, dx):
        self.x += dx * self.speed
        self.x = max(self.width//2, min(SCREEN_WIDTH - self.width//2, self.x))

    def shoot(self, current_time, bullets, enemies):
        if self.is_powerup_active('laser'):
            return False # Laser is handled in the Game class

        if current_time - self.last_shot > PLAYER_SHOOT_COOLDOWN:
            if self.is_powerup_active('homing'):
                bullets.append(HomingBullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, YELLOW, enemies, self.y))
            else:
                bullets.append(Bullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, YELLOW))
            self.last_shot = current_time
            return True
        return False

    def hit(self, current_time):
        if self.is_powerup_active('shield'):
            return False
        if current_time > self.invulnerable_time:
            self.lives -= 1
            self.invulnerable_time = current_time + self.invulnerable_duration
            return True
        return False

    def is_invulnerable(self, current_time):
        return current_time < self.invulnerable_time

    def update(self, current_time):
        # Deactivate expired powerups
        expired = [p_type for p_type, (end_time, _) in self.active_powerups.items() if current_time > end_time]
        for p_type in expired:
            del self.active_powerups[p_type]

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
        
        if self.is_powerup_active('shield'):
            pygame.draw.circle(screen, (100, 100, 255), (int(self.x), int(self.y)), self.width//2 + 5, 3)

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)

class HomingBullet(Bullet):
    def __init__(self, x, y, speed, color, enemies_list, player_y, damage=1):
        super().__init__(x, y, speed, color, damage)
        self.enemies = enemies_list
        self.player_y = player_y
        self.target = self.find_closest_enemy()
        self.turn_speed = 5

    def find_closest_enemy(self):
        closest_enemy = None
        min_dist = float('inf')
        for enemy in self.enemies:
            if enemy.y > 0 and enemy.y < self.player_y:
                dist = math.hypot(self.x - enemy.x, self.y - enemy.y)
                if dist < min_dist:
                    min_dist = dist
                    closest_enemy = enemy
        return closest_enemy

    def update(self):
        if self.target and self.target.active:
            # Move towards target
            direction_x = self.target.x - self.x
            direction_y = self.target.y - self.y
            dist = math.hypot(direction_x, direction_y)
            
            if dist > 0:
                direction_x /= dist
                direction_y /= dist

            self.x += direction_x * abs(self.speed)
            self.y += direction_y * abs(self.speed)
        else:
            # Fallback to straight movement if no target
            self.y += self.speed
        
        if self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False


class Enemy:
    def __init__(self, x, y, enemy_type, sprite_path):
        self.x = x
        self.y = y
        self.enemy_type = enemy_type
        self.active = True
        self.shoot_cooldown = 0

        if enemy_type == "red":
            self.health = 3
            self.speed = 1
            self.points = 30
            self.color = RED
            self.shoot_chance = 0.002
            self.width = 45
            self.height = 45
        elif enemy_type == "green":
            self.health = 2
            self.speed = 1.5
            self.points = 20
            self.color = GREEN
            self.shoot_chance = 0.003
            self.width = 40
            self.height = 40
        elif enemy_type == "yellow":
            self.health = 1
            self.speed = 2
            self.points = 10
            self.color = YELLOW
            self.shoot_chance = 0.004
            self.width = 35
            self.height = 35
        else:
            self.health = 5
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

        self.max_health = self.health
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

    def try_shoot(self, bullets):
        if self.shoot_cooldown == 0 and random.random() < self.shoot_chance:
            bullets.append(Bullet(self.x, self.y + self.height//2, ENEMY_BULLET_SPEED, RED))
            self.shoot_cooldown = random.randint(30, 90)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.active = False
            return True, self.points
        return False, 0

    def draw(self, screen):
        if self.image and self.original_image:
            if self.health < self.max_health:
                current_health = max(0, self.health)
                damage_ratio = 1.0 - (current_health / self.max_health)
                damage_value = int(200 * damage_ratio)  # Max tint value, capped to keep it visible
                tint_color = (255, 255 - damage_value, 255 - damage_value)
                
                tinted_image = self.original_image.copy()
                tinted_image.fill(tint_color, special_flags=pygame.BLEND_RGB_MULT)
                screen.blit(tinted_image, (self.x - self.width//2, self.y - self.height//2))
            else:
                screen.blit(self.image, (self.x - self.width//2, self.y - self.height//2))
        else:
            # Fallback for no-image enemies or image loading failure
            if self.health < self.max_health:
                current_health = max(0, self.health)
                damage_ratio = 1.0 - (current_health / self.max_health)
                inv_ratio = current_health / self.max_health
                target_color = (128, 50, 50) # Dark, reddish color

                r = int(self.color[0] * inv_ratio + target_color[0] * damage_ratio)
                g = int(self.color[1] * inv_ratio + target_color[1] * damage_ratio)
                b = int(self.color[2] * inv_ratio + target_color[2] * damage_ratio)
                damage_color = (r, g, b)
                
                pygame.draw.rect(screen, damage_color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))
            else:
                pygame.draw.rect(screen, self.color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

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

    def start_next_wave(self):
        self.wave_number += 1
        self.enemies_spawned = 0
        self.wave_active = True
        self.spawn_timer = 0
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1

    def spawn_enemy(self, enemies):
        if not self.wave_active:
            return

        self.spawn_timer -= 1
        if self.spawn_timer > 0:
            return

        formations = [
            self._spawn_line_formation,
            self._spawn_v_formation,
            self._spawn_cluster_formation,
            self._spawn_mixed_formation,
            self._spawn_sine_wave_formation,
            self._spawn_circle_formation,
            self._spawn_random_formation
        ]

        # Choose a random formation
        random.choice(formations)(enemies)

        base_delay = 60
        self.spawn_timer = max(20, int(base_delay / self.difficulty_multiplier))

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

    def _spawn_sine_wave_formation(self, enemies):
        enemy_type = random.choice(["yellow", "green"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        num_enemies = min(5 + self.wave_number // 2, 10)
        for i in range(num_enemies):
            x = (i / num_enemies) * SCREEN_WIDTH
            y = -50 - math.sin(i / 2) * 50
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_circle_formation(self, enemies):
        enemy_type = random.choice(["green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        num_enemies = min(6 + self.wave_number // 2, 12)
        center_x = SCREEN_WIDTH // 2
        center_y = -100
        radius = 100
        for i in range(num_enemies):
            angle = (i / num_enemies) * 2 * math.pi
            x = center_x + math.cos(angle) * radius
            y = center_y + math.sin(angle) * radius
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_random_formation(self, enemies):
        num_enemies = min(3 + self.wave_number // 2, 6)
        for _ in range(num_enemies):
            enemy_type = random.choice(["yellow", "green", "red", "extra"])
            sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
            x = random.randint(50, SCREEN_WIDTH - 50)
            y = random.randint(-150, -50)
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
        self.wave_manager = None
        self.stars = []
        self.shockwaves = []
        self.powerup_drops = []
        self.powerup_icons = {}

        self._generate_powerup_icons()
        self.setup_menu()
        self.setup_sounds()
        self.setup_stars()
        self._load_powerup_icons()

    def _generate_powerup_icons(self):
        powerup_defs = {
            'shield': {'color': (0, 150, 255), 'shape': 'shield'},
            'homing': {'color': (255, 180, 0), 'shape': 'homing'},
            'laser': {'color': (255, 0, 0), 'shape': 'laser'},
            'score_multiplier': {'color': (255, 223, 0), 'shape': '2x'} # Gold color
        }
        size = 30

        for name, p_def in powerup_defs.items():
            filepath = os.path.join(self.sprite_folder, "powerups", f"{name}.png")
            if not os.path.exists(filepath):
                surface = pygame.Surface((size, size), pygame.SRCALPHA)
                color = p_def['color']
                
                # Draw a consistent background for all icons
                pygame.draw.circle(surface, (40, 40, 40), (size//2, size//2), size//2)
                
                if p_def['shape'] == 'shield':
                    shield_points = [(size//2, 4), (4, 8), (4, size//2 + 4), (size//2, size - 4), (size - 4, size//2 + 4), (size - 4, 8)]
                    pygame.draw.polygon(surface, color, shield_points)
                    pygame.draw.polygon(surface, (200, 200, 255), shield_points, 2)
                    pygame.draw.line(surface, WHITE, (8, 10), (size//2 - 2, 6), 3) # Gleam
                elif p_def['shape'] == 'homing':
                    # Missile body
                    pygame.draw.polygon(surface, color, [(size//2, 5), (size//2-5, 16), (size//2+5, 16)])
                    pygame.draw.rect(surface, color, (size//2 - 5, 16, 10, 8))
                    # Fins
                    pygame.draw.polygon(surface, (200, 200, 200), [(size//2-5, 20), (size//2-10, 26), (size//2-5, 24)])
                    pygame.draw.polygon(surface, (200, 200, 200), [(size//2+5, 20), (size//2+10, 26), (size//2+5, 24)])
                    # Target reticle
                    pygame.draw.circle(surface, (255, 50, 50), (size//2, size//2), size//2 - 4, 2)
                elif p_def['shape'] == 'laser':
                    pygame.draw.polygon(surface, color, [(size//2-3, 4), (size//2+3, 4), (size//2+8, size-4), (size//2-8, size-4)])
                    pygame.draw.polygon(surface, (255, 150, 150), [(size//2-1, 5), (size//2+1, 5), (size//2+4, size-5), (size//2-4, size-5)])
                    # Sparks
                    pygame.draw.circle(surface, WHITE, (8, 8), 2)
                    pygame.draw.circle(surface, YELLOW, (size-10, 12), 1)
                elif p_def['shape'] == '2x':
                    font = pygame.font.Font(None, 35)
                    text = font.render("2x", True, color)
                    rect = text.get_rect(center=(size//2, size//2))
                    surface.blit(text, rect)
                    # Sparkles
                    pygame.draw.line(surface, WHITE, (6, 8), (8, 6), 2)
                    pygame.draw.line(surface, WHITE, (6, 6), (8, 8), 2)
                    pygame.draw.circle(surface, YELLOW, (size-8, size-8), 2)

                pygame.draw.circle(surface, (100, 100, 100), (size//2, size//2), size//2, 2)
                pygame.image.save(surface, filepath)
    
    def _load_powerup_icons(self):
        powerup_names = ['shield', 'homing', 'laser', 'score_multiplier']
        for name in powerup_names:
            filepath = os.path.join(self.sprite_folder, "powerups", f"{name}.png")
            try:
                image = pygame.image.load(filepath).convert_alpha()
                self.powerup_icons[name] = pygame.transform.scale(image, (30, 30))
            except pygame.error as e:
                print(f"Error loading powerup icon '{name}': {e}")

    def setup_stars(self):
        for _ in range(100):
            self.stars.append(Star())

    def setup_sounds(self):
        self.sounds = {
            'shoot': None,
            'enemy_death': None,
            'player_hit': None,
            'game_over': None,
            'explosion': None
        }

        pygame.mixer.init()

        shoot_sound = pygame.mixer.Sound(buffer=self.generate_sound(frequency=880, duration=0.05))
        shoot_sound.set_volume(0.2)
        self.sounds['shoot'] = shoot_sound

        enemy_death_sound = pygame.mixer.Sound(buffer=self.generate_sound(frequency=220, duration=0.2))
        enemy_death_sound.set_volume(0.4)
        self.sounds['enemy_death'] = enemy_death_sound

        player_hit_sound = pygame.mixer.Sound(buffer=self.generate_sound(frequency=110, duration=0.3))
        player_hit_sound.set_volume(0.5)
        self.sounds['player_hit'] = player_hit_sound

        game_over_sound = pygame.mixer.Sound(buffer=self.generate_sound(frequency=100, duration=0.5))
        game_over_sound.set_volume(0.6)
        self.sounds['game_over'] = game_over_sound

        explosion_sound = pygame.mixer.Sound(buffer=self.generate_sound(frequency=440, duration=0.3, noise=True))
        explosion_sound.set_volume(0.5)
        self.sounds['explosion'] = explosion_sound

    def generate_sound(self, frequency=440, duration=0.1, sample_rate=22050, noise=False):
        num_samples = int(sample_rate * duration)
        samples = []
        for i in range(num_samples):
            value = int(32767 * 0.5 * math.sin(2 * math.pi * frequency * i / sample_rate))

            if noise:
                value += random.randint(-10000, 10000)
                value = max(-32768, min(32767, value))
            
            # Add a fade-out envelope
            if i > num_samples * 0.8:
                value = int(value * (1 - (i - num_samples * 0.8) / (num_samples * 0.2)))

            samples.append([value, value])

        return pygame.sndarray.make_sound(np.array(samples, dtype=np.int16))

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
            if self.player.shoot(current_time, self.player_bullets, self.enemies):
                self.play_sound('shoot')

        self.player.update(current_time)

        for bullet in self.player_bullets[:]:
            bullet.update()
            if not bullet.active:
                self.player_bullets.remove(bullet)

        for bullet in self.enemy_bullets[:]:
            bullet.update()
            if not bullet.active:
                self.enemy_bullets.remove(bullet)

        time_factor = self.wave_manager.difficulty_multiplier
        for enemy in self.enemies[:]:
            enemy.update(time_factor)
            enemy.try_shoot(self.enemy_bullets)
            if not enemy.active:
                self.enemies.remove(enemy)

        for particle in self.particles[:]:
            if not particle.update():
                self.particles.remove(particle)
        
        for shockwave in self.shockwaves[:]:
            if not shockwave.update():
                self.shockwaves.remove(shockwave)

        for drop in self.powerup_drops[:]:
            if not drop.update():
                self.powerup_drops.remove(drop)

        self.check_collisions(current_time)

        if len(self.enemies) < 3:
            self.wave_manager.spawn_enemy(self.enemies)

        if self.player.lives <= 0:
            self.state = "game_over"
            self.setup_game_over_menu()
            self.play_sound('game_over')

    def check_collisions(self, current_time):
        player_rect = self.player.get_rect()

        for bullet in self.enemy_bullets[:]:
            if player_rect.colliderect(bullet.get_rect()):
                if self.player.hit(current_time):
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                bullet.active = False

        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            if self.player.is_powerup_active('shield') and player_rect.colliderect(enemy_rect):
                self.player.score += enemy.points * (2 if self.player.is_powerup_active('score_multiplier') else 1)
                enemy.active = False
                self.create_explosion(enemy.x, enemy.y, enemy.color)
                self.play_sound('explosion')

            if not self.player.is_invulnerable(current_time) and player_rect.colliderect(enemy_rect):
                if self.player.hit(current_time):
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)

            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    killed, points = enemy.hit(bullet.damage)
                    bullet.active = False

                    if killed:
                        score_to_add = points * (2 if self.player.is_powerup_active('score_multiplier') else 1)
                        self.player.score += score_to_add
                        self.play_sound('explosion')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)

                        # Powerup drop chance
                        if random.random() < 0.2: # 20% drop chance
                            p_type = random.choice(list(self.powerup_icons.keys()))
                            drop = PowerupDrop(enemy.x, enemy.y, p_type, self.powerup_icons[p_type])
                            self.powerup_drops.append(drop)

                        if points >= 30:
                            self.wave_manager.start_next_wave()
                    break
        
        for drop in self.powerup_drops[:]:
            if player_rect.colliderect(drop.get_rect()):
                self.player.activate_powerup(drop.type, current_time)
                self.powerup_drops.remove(drop)
                # TODO: Add a powerup collection sound
        
        # Handle Plasma Laser collision
        if self.player.is_powerup_active('laser'):
            laser_rect = pygame.Rect(self.player.x - 5, 0, 10, self.player.y)
            for enemy in self.enemies[:]:
                if laser_rect.colliderect(enemy.get_rect()):
                    killed, points = enemy.hit(damage=999) # Instant kill
                    if killed:
                        score_to_add = points * (2 if self.player.is_powerup_active('score_multiplier') else 1)
                        self.player.score += score_to_add
                        self.play_sound('explosion')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)


    def create_explosion(self, x, y, color):
        for _ in range(random.randint(15, 25)):
            self.particles.append(Particle(x, y, color))
        self.shockwaves.append(Shockwave(x, y, color))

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
            
        for shockwave in self.shockwaves:
            shockwave.draw(self.screen)

        for drop in self.powerup_drops:
            drop.draw(self.screen)

        if self.player.is_powerup_active('laser'):
            laser_rect = pygame.Rect(self.player.x - 5, 0, 10, self.player.y)
            pygame.draw.rect(self.screen, RED, laser_rect)
            pygame.draw.rect(self.screen, YELLOW, laser_rect.inflate(-4, 0))

        score_text = self.font_small.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        lives_text = self.font_small.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (10, 50))

        wave_text = self.font_small.render(f"Wave: {self.wave_manager.wave_number}", True, WHITE)
        self.screen.blit(wave_text, (SCREEN_WIDTH - 150, 10))

        # Draw active powerups UI
        x_offset = SCREEN_WIDTH - 50
        y_offset = SCREEN_HEIGHT - 50
        for p_type, (end_time, duration) in sorted(self.player.active_powerups.items()):
            remaining_time = end_time - current_time
            if remaining_time > 0:
                icon = self.powerup_icons.get(p_type)
                if icon:
                    self.screen.blit(icon, (x_offset, y_offset))
                    
                    # Draw radial timer
                    progress_ratio = remaining_time / duration
                    rect = pygame.Rect(x_offset, y_offset, 30, 30)
                    start_angle = math.pi / 2
                    end_angle = start_angle + ((1 - progress_ratio) * 2 * math.pi)
                    
                    # Draw background for timer
                    pygame.draw.arc(self.screen, (80, 80, 80), rect.inflate(6, 6), start_angle, start_angle + (2*math.pi), 3)
                    # Draw foreground timer
                    if progress_ratio > 0:
                         pygame.draw.arc(self.screen, WHITE, rect.inflate(6, 6), start_angle, end_angle, 3)

                    y_offset -= 40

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
