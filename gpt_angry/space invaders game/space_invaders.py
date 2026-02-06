import pygame
import random
import math
import os
from array import array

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
SOUND_MASTER_VOLUME = 0.25
POWERUP_MIN_DELAY = 6000
POWERUP_MAX_DELAY = 11000


class Starfield:
    def __init__(self, width, height, count=120):
        self.width = width
        self.height = height
        self.stars = []
        for _ in range(count):
            self.stars.append(self._new_star(random.randint(0, height)))

    def _new_star(self, y=None):
        return {
            "x": random.randint(0, self.width),
            "y": y if y is not None else random.randint(-self.height, 0),
            "speed": random.uniform(0.4, 1.4),
            "size": random.choice([1, 1, 2])
        }

    def update(self):
        for star in self.stars:
            star["y"] += star["speed"]
            if star["y"] > self.height:
                new_star = self._new_star(-random.randint(10, 50))
                star.update(new_star)

    def draw(self, screen):
        for star in self.stars:
            pygame.draw.circle(screen, WHITE, (int(star["x"]), int(star["y"])), star["size"])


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


class ExplosionEffect:
    def __init__(self, x, y, base_color):
        self.x = x
        self.y = y
        self.base_color = base_color
        self.fragments = []
        self.flash_timer = 8
        self.ring_radius = 0
        self.ring_max = 70

        for _ in range(random.randint(18, 28)):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2.0, 5.0)
            color_variation = tuple(min(255, max(40, c + random.randint(-40, 40))) for c in base_color)
            self.fragments.append({
                "x": x,
                "y": y,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "life": random.randint(20, 40),
                "age": 0,
                "size": random.randint(2, 4),
                "color": color_variation
            })

    def update(self):
        self.flash_timer = max(0, self.flash_timer - 1)
        self.ring_radius += 5

        for fragment in self.fragments[:]:
            fragment["x"] += fragment["vx"]
            fragment["y"] += fragment["vy"]
            fragment["vy"] += 0.25
            fragment["vx"] *= 0.97
            fragment["vy"] *= 0.97
            fragment["age"] += 1
            if fragment["age"] >= fragment["life"]:
                self.fragments.remove(fragment)

        return self.flash_timer > 0 or self.ring_radius < self.ring_max or len(self.fragments) > 0

    def draw(self, screen):
        if self.flash_timer > 0:
            flash_radius = 18
            flash_alpha = int(180 * (self.flash_timer / 8))
            flash_surface = pygame.Surface((flash_radius * 2, flash_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(flash_surface, (*self.base_color, flash_alpha), (flash_radius, flash_radius), flash_radius)
            screen.blit(flash_surface, (self.x - flash_radius, self.y - flash_radius))

        if self.ring_radius < self.ring_max:
            alpha = max(20, 200 - int((self.ring_radius / self.ring_max) * 200))
            ring_size = int(self.ring_radius * 2) + 6
            ring_surface = pygame.Surface((ring_size, ring_size), pygame.SRCALPHA)
            pygame.draw.circle(
                ring_surface,
                (*self.base_color, alpha),
                (ring_size // 2, ring_size // 2),
                int(self.ring_radius),
                width=3
            )
            screen.blit(ring_surface, (self.x - ring_size // 2, self.y - ring_size // 2))

        for fragment in self.fragments:
            life_ratio = 1 - (fragment["age"] / fragment["life"])
            size = max(1, int(fragment["size"] * life_ratio))
            pygame.draw.circle(
                screen,
                fragment["color"],
                (int(fragment["x"]), int(fragment["y"])),
                size
            )


class Powerup:
    def __init__(self, x, y, power_type):
        self.x = x
        self.y = y
        self.power_type = power_type
        self.width = 26
        self.height = 26
        self.fall_speed = 2.0
        self.active = True
        self.colors = {
            "shield": (80, 200, 255),
            "homing": (255, 180, 70),
            "plasma": (180, 120, 255),
            "multiplier": (140, 255, 120)
        }
        self.symbols = {
            "shield": "S",
            "homing": "H",
            "plasma": "P",
            "multiplier": "x2"
        }

    def update(self):
        self.y += self.fall_speed
        if self.y > SCREEN_HEIGHT + 40:
            self.active = False

    def draw(self, screen, font):
        color = self.colors.get(self.power_type, WHITE)
        rect = pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)
        pygame.draw.rect(screen, color, rect, border_radius=6)
        pygame.draw.rect(screen, WHITE, rect, width=2, border_radius=6)
        symbol = self.symbols.get(self.power_type, "?")
        text_surface = font.render(symbol, True, BLACK)
        text_rect = text_surface.get_rect(center=rect.center)
        screen.blit(text_surface, text_rect)

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class Bullet:
    def __init__(self, x, y, speed, color, damage=1, homing=False):
        self.x = x
        self.y = y
        self.vx = 0
        self.vy = speed
        self.color = color
        self.width = 4
        self.height = 12
        self.damage = damage
        self.active = True
        self.homing = homing

    def update(self, enemies=None):
        if self.homing and enemies:
            self._home_toward_target(enemies)

        self.x += self.vx
        self.y += self.vy
        if self.y < -40 or self.y > SCREEN_HEIGHT + 40 or self.x < -40 or self.x > SCREEN_WIDTH + 40:
            self.active = False

    def _home_toward_target(self, enemies):
        nearest = None
        nearest_dist = float('inf')
        for enemy in enemies:
            dx = enemy.x - self.x
            dy = enemy.y - self.y
            dist_sq = dx * dx + dy * dy
            if dist_sq < nearest_dist:
                nearest_dist = dist_sq
                nearest = (dx, dy)

        if nearest:
            dx, dy = nearest
            dist = math.sqrt(dx * dx + dy * dy) + 1e-5
            desired_vx = (dx / dist) * PLAYER_BULLET_SPEED
            desired_vy = (dy / dist) * PLAYER_BULLET_SPEED
            turn_rate = 0.2
            self.vx = (1 - turn_rate) * self.vx + turn_rate * desired_vx
            self.vy = (1 - turn_rate) * self.vy + turn_rate * desired_vy

    def draw(self, screen):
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

    def move(self, dx):
        self.x += dx * self.speed
        self.x = max(self.width//2, min(SCREEN_WIDTH - self.width//2, self.x))

    def shoot(self, current_time, bullets, homing=False):
        if current_time - self.last_shot > PLAYER_SHOOT_COOLDOWN:
            bullets.append(Bullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, YELLOW, homing=homing))
            self.last_shot = current_time
            return True
        return False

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
        self.hit_flash_timer = 0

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
        except:
            self.image = None

        self.movement_offset = random.uniform(0, math.pi * 2)
        self.original_x = x

    def update(self, time_factor):
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= 1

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

    def hit(self, damage=1, current_time=None):
        self.health -= damage
        self.hit_flash_timer = 12
        if self.health <= 0:
            self.active = False
            return True, self.points
        return False, 0

    def draw(self, screen, current_time):
        if self.image:
            sprite = self.image
            if self.hit_flash_timer > 0:
                sprite = self.image.copy()
                sprite.fill((255, 255, 255), special_flags=pygame.BLEND_RGB_ADD)
            screen.blit(sprite, (self.x - self.width//2, self.y - self.height//2))
        else:
            color = self.color
            if self.hit_flash_timer > 0:
                color = tuple(min(255, c + 80) for c in self.color)
            pygame.draw.rect(screen, color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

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
        self.rest_timer = 0
        self.wave_script = []

    def start_next_wave(self):
        self.wave_number += 1
        self.enemies_spawned = 0
        self.wave_active = True
        self.spawn_timer = 0
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1
        self.wave_script = self._generate_wave_script()
        self.rest_timer = 0

    def _generate_wave_script(self):
        scripts = []
        pattern_pool = [
            "line",
            "v",
            "cluster",
            "mixed",
            "rain",
            "double_line",
            "pulses"
        ]

        weights = [4, 3, 3, 3, 2, 2, 2]
        weights = [w + self.wave_number * 0.2 for w in weights]

        groups = 3 + min(3, self.wave_number // 2)
        for _ in range(groups):
            scripts.append(random.choices(pattern_pool, weights=weights)[0])
        return scripts

    def tick_rest(self):
        if self.rest_timer > 0:
            self.rest_timer -= 1

    def spawn_enemy(self, enemies):
        if not self.wave_active:
            return

        self.spawn_timer -= 1
        if self.spawn_timer > 0:
            return

        if not self.wave_script:
            self.wave_active = False
            self.rest_timer = self.wave_delay
            return

        formation = self.wave_script.pop(0)
        if formation == "line":
            self._spawn_line_formation(enemies)
        elif formation == "v":
            self._spawn_v_formation(enemies)
        elif formation == "cluster":
            self._spawn_cluster_formation(enemies)
        elif formation == "mixed":
            self._spawn_mixed_formation(enemies)
        elif formation == "rain":
            self._spawn_rain_formation(enemies)
        elif formation == "double_line":
            self._spawn_double_line_formation(enemies)
        elif formation == "pulses":
            self._spawn_pulse_wave(enemies)

        base_delay = 70
        rhythm = random.randint(20, 50)
        self.spawn_timer = max(rhythm, int(base_delay / self.difficulty_multiplier))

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

    def _spawn_rain_formation(self, enemies):
        lanes = random.randint(3, 6)
        spacing = SCREEN_WIDTH // (lanes + 1)
        enemy_type = random.choice(["yellow", "green"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        for i in range(lanes):
            x = spacing * (i + 1)
            y = -random.randint(60, 140)
            enemy = Enemy(x, y, enemy_type, sprite_path)
            enemy.speed *= random.uniform(1.1, 1.6)
            enemies.append(enemy)
            self.enemies_spawned += 1

    def _spawn_double_line_formation(self, enemies):
        enemy_type = random.choice(["green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        num_enemies = min(4 + self.wave_number // 2, 8)
        spacing = SCREEN_WIDTH // (num_enemies + 1)
        offsets = [-30, -80]
        for row, offset in enumerate(offsets):
            for i in range(num_enemies):
                x = spacing * (i + 1)
                y = offset - row * 20
                enemy = Enemy(x, y, enemy_type, sprite_path)
                enemy.speed *= 0.9 if row == 0 else 1.1
                enemies.append(enemy)
                self.enemies_spawned += 1

    def _spawn_pulse_wave(self, enemies):
        enemy_type = random.choice(["yellow", "green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        center_x = random.randint(120, SCREEN_WIDTH - 120)
        burst_count = random.randint(5, 8)
        for i in range(burst_count):
            offset = (i - burst_count // 2) * 30
            x = center_x + offset
            y = -80 - abs(offset) * 0.6
            enemy = Enemy(x, y, enemy_type, sprite_path)
            enemy.speed *= random.uniform(1.0, 1.3)
            enemies.append(enemy)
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
        self.explosions = []
        self.powerups = []
        self.active_powerups = {}
        self.next_powerup_time = pygame.time.get_ticks() + random.randint(POWERUP_MIN_DELAY, POWERUP_MAX_DELAY)
        self.wave_manager = None
        self.starfield = Starfield(SCREEN_WIDTH, SCREEN_HEIGHT, count=160)

        self.setup_menu()
        self.setup_sounds()

    def setup_sounds(self):
        self.sounds = {
            'shoot': None,
            'enemy_death': None,
            'player_hit': None,
            'game_over': None,
            'hit': None
        }

        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2)

            shoot_sound = self.generate_sound(frequency=720, duration=0.1, volume=0.22, wave="triangle")
            self.sounds['shoot'] = shoot_sound

            enemy_death_sound = self.generate_sound(frequency=150, duration=0.35, volume=0.24, wave="sine")
            self.sounds['enemy_death'] = enemy_death_sound

            player_hit_sound = self.generate_sound(frequency=110, duration=0.28, volume=0.22, wave="sine")
            self.sounds['player_hit'] = player_hit_sound

            hit_sound = self.generate_sound(frequency=500, duration=0.06, volume=0.18, wave="triangle")
            self.sounds['hit'] = hit_sound

            game_over_sound = self.generate_sound(frequency=80, duration=0.7, volume=0.25, wave="sine")
            self.sounds['game_over'] = game_over_sound

        except Exception:
            self.sounds = {key: None for key in self.sounds}

    def generate_sound(self, frequency=440, duration=0.1, volume=0.5, wave="sine", sample_rate=44100):
        num_samples = int(sample_rate * duration)
        samples = array('h')
        for i in range(num_samples):
            t = i / sample_rate
            envelope = min(1.0, t * 10) * max(0.0, 1 - t / duration)
            phase = 2 * math.pi * frequency * t
            if wave == "triangle":
                base_wave = 2 / math.pi * math.asin(math.sin(phase))
            else:
                base_wave = math.sin(phase)
            softened = base_wave * 0.8 + math.sin(phase * 0.5) * 0.2
            sample_val = int(32767 * SOUND_MASTER_VOLUME * volume * envelope * softened)
            samples.append(sample_val)
            samples.append(sample_val)

        return pygame.mixer.Sound(buffer=samples)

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
        self.explosions = []
        self.powerups = []
        self.active_powerups = {}
        now = pygame.time.get_ticks()
        self.next_powerup_time = now + random.randint(POWERUP_MIN_DELAY, POWERUP_MAX_DELAY)
        self.starfield = Starfield(SCREEN_WIDTH, SCREEN_HEIGHT, count=160)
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

    def is_powerup_active(self, power_type, current_time):
        expires = self.active_powerups.get(power_type)
        return expires is not None and expires > current_time

    def activate_powerup(self, power_type, current_time):
        duration = random.randint(3000, 5000)
        if power_type in ("homing", "plasma"):
            other = "plasma" if power_type == "homing" else "homing"
            if other in self.active_powerups:
                del self.active_powerups[other]
        self.active_powerups[power_type] = current_time + duration

    def update_active_powerups(self, current_time):
        expired = [k for k, v in self.active_powerups.items() if v <= current_time]
        for key in expired:
            del self.active_powerups[key]

    def spawn_powerup(self, current_time):
        types = ["shield", "homing", "plasma", "multiplier"]
        power_type = random.choice(types)
        x = random.randint(40, SCREEN_WIDTH - 40)
        y = -30
        self.powerups.append(Powerup(x, y, power_type))
        self.next_powerup_time = current_time + random.randint(POWERUP_MIN_DELAY, POWERUP_MAX_DELAY)

    def award_points(self, base_points, current_time):
        multiplier = 2 if self.is_powerup_active("multiplier", current_time) else 1
        gained = base_points * multiplier
        self.player.score += gained
        return gained

    def apply_plasma_beam(self, current_time):
        if not self.is_powerup_active("plasma", current_time):
            return

        beam_width = 28
        beam_rect = pygame.Rect(self.player.x - beam_width//2, 0, beam_width, self.player.y)
        for enemy in self.enemies[:]:
            if beam_rect.colliderect(enemy.get_rect()):
                self.award_points(enemy.points, current_time)
                self.play_sound('enemy_death')
                self.create_explosion(enemy.x, enemy.y, enemy.color)
                enemy.active = False
                if enemy in self.enemies:
                    self.enemies.remove(enemy)

    def update_game(self):
        current_time = pygame.time.get_ticks()
        self.starfield.update()
        if self.wave_manager:
            self.wave_manager.tick_rest()
        self.update_active_powerups(current_time)

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.player.move(-1)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.player.move(1)
        if keys[pygame.K_SPACE]:
            homing_active = self.is_powerup_active("homing", current_time)
            if self.player.shoot(current_time, self.player_bullets, homing=homing_active):
                self.play_sound('shoot')

        self.player.update(current_time)

        for bullet in self.player_bullets[:]:
            bullet.update(self.enemies if self.is_powerup_active("homing", current_time) else None)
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

        for explosion in self.explosions[:]:
            if not explosion.update():
                self.explosions.remove(explosion)

        self.apply_plasma_beam(current_time)
        self.check_collisions(current_time)

        if self.wave_manager.wave_active and len(self.enemies) < 20:
            self.wave_manager.spawn_enemy(self.enemies)

        if (not self.wave_manager.wave_active and
                self.wave_manager.rest_timer == 0 and
                len(self.enemies) == 0):
            self.wave_manager.start_next_wave()

        for powerup in self.powerups[:]:
            powerup.update()
            if not powerup.active:
                self.powerups.remove(powerup)

        if current_time >= self.next_powerup_time and len(self.powerups) < 2:
            self.spawn_powerup(current_time)

        if self.player.lives <= 0:
            self.state = "game_over"
            self.setup_game_over_menu()
            self.play_sound('game_over')

    def check_collisions(self, current_time):
        player_rect = self.player.get_rect()

        for bullet in self.enemy_bullets[:]:
            if player_rect.colliderect(bullet.get_rect()):
                if not self.is_powerup_active("shield", current_time):
                    if self.player.hit(current_time):
                        self.play_sound('player_hit')
                        self.create_explosion(self.player.x, self.player.y, GREEN)
                bullet.active = False

        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            if player_rect.colliderect(enemy_rect):
                if self.is_powerup_active("shield", current_time):
                    self.award_points(enemy.points, current_time)
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                    enemy.active = False
                    if enemy in self.enemies:
                        self.enemies.remove(enemy)
                    continue
                elif not self.player.is_invulnerable(current_time):
                    self.player.hit(current_time)
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)

            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    killed, points = enemy.hit(bullet.damage, current_time)
                    bullet.active = False

                    if killed:
                        self.award_points(points, current_time)
                        self.play_sound('enemy_death')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)
                    else:
                        self.play_sound('hit')
                        self.create_hit_spark(enemy.x, enemy.y, enemy.color)
                    break

        for powerup in self.powerups[:]:
            if player_rect.colliderect(powerup.get_rect()):
                self.activate_powerup(powerup.power_type, current_time)
                if powerup in self.powerups:
                    self.powerups.remove(powerup)

    def create_explosion(self, x, y, color):
        self.explosions.append(ExplosionEffect(x, y, color))
        for _ in range(8):
            self.particles.append(Particle(x, y, color))

    def create_hit_spark(self, x, y, color):
        for _ in range(4):
            self.particles.append(Particle(x, y, color))

    def draw_game(self):
        self.screen.fill(BLACK)
        current_time = pygame.time.get_ticks()
        self.starfield.draw(self.screen)

        if self.is_powerup_active("plasma", current_time):
            beam_width = 28
            beam_rect = pygame.Rect(self.player.x - beam_width//2, 0, beam_width, self.player.y)
            pygame.draw.rect(self.screen, (180, 120, 255), beam_rect)
            inner = pygame.Rect(beam_rect.x + 4, beam_rect.y, beam_rect.width - 8, beam_rect.height)
            pygame.draw.rect(self.screen, (240, 200, 255), inner)

        self.player.draw(self.screen, current_time)

        for enemy in self.enemies:
            enemy.draw(self.screen, current_time)

        for bullet in self.player_bullets:
            bullet.draw(self.screen)

        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)

        for particle in self.particles:
            particle.draw(self.screen)

        for explosion in self.explosions:
            explosion.draw(self.screen)

        for powerup in self.powerups:
            powerup.draw(self.screen, self.font_small)

        score_text = self.font_small.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        lives_text = self.font_small.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (10, 50))

        wave_text = self.font_small.render(f"Wave: {self.wave_manager.wave_number}", True, WHITE)
        self.screen.blit(wave_text, (SCREEN_WIDTH - 150, 10))

        active_list = []
        for key, expires in self.active_powerups.items():
            remaining = max(0, (expires - current_time) // 1000)
            active_list.append((key, remaining))
        active_list.sort()

        icon_colors = {
            "shield": (80, 200, 255),
            "homing": (255, 180, 70),
            "plasma": (180, 120, 255),
            "multiplier": (140, 255, 120)
        }
        for idx, (ptype, remaining) in enumerate(active_list):
            y = 90 + idx * 32
            color = icon_colors.get(ptype, WHITE)
            rect = pygame.Rect(SCREEN_WIDTH - 170, y, 26, 26)
            pygame.draw.rect(self.screen, color, rect, border_radius=5)
            pygame.draw.rect(self.screen, WHITE, rect, 2, border_radius=5)
            label = ptype[:3].upper()
            text = self.font_small.render(f"{label} {remaining}s", True, WHITE)
            self.screen.blit(text, (SCREEN_WIDTH - 140, y + 2))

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
