import pygame
import random
import math
import os
import array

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
POWERUP_DURATION_RANGE = (3000, 5000)

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(1.5, 4)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 1.5
        self.lifetime = random.randint(25, 55)
        self.age = 0
        self.base_color = color
        self.size = random.randint(2, 5)
        self.rotation = random.uniform(0, math.pi * 2)
        self.spin = random.uniform(-0.2, 0.2)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.18
        self.vx *= 0.99
        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        size = int(self.size * alpha)
        if size > 0:
            flicker = 30 if (self.age // 3) % 2 == 0 else 0
            color = (
                min(255, self.base_color[0] + flicker),
                min(255, self.base_color[1] + flicker),
                min(255, self.base_color[2] + flicker),
            )
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), size)


class Shockwave:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.radius = 2
        self.max_radius = random.randint(28, 40)
        self.thickness = 3
        self.color = color
        self.age = 0
        self.lifetime = 18

    def update(self):
        self.age += 1
        self.radius += (self.max_radius - self.radius) * 0.18
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = max(40, int(255 * (1 - self.age / self.lifetime)))
        surface = pygame.Surface((self.max_radius * 2, self.max_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*self.color, alpha), (self.max_radius, self.max_radius), int(self.radius), self.thickness)
        screen.blit(surface, (self.x - self.max_radius, self.y - self.max_radius))


class Bullet:
    def __init__(self, x, y, speed, color, damage=1, homing=False):
        self.x = x
        self.y = y
        self.speed = speed
        self.vx = 0
        self.vy = speed
        self.color = color
        self.width = 4
        self.height = 12
        self.damage = damage
        self.active = True
        self.homing = homing

    def update(self):
        self.x += self.vx
        self.y += self.vy
        if self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False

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
        self.multiplier_active = False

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
    def __init__(self, x, y, enemy_type, sprite_path, movement_pattern=None):
        self.x = x
        self.y = y
        self.enemy_type = enemy_type
        self.active = True
        self.shoot_cooldown = 0
        self.movement_pattern = movement_pattern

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
        self.hit_flash_timer = 0
        self.hit_flash_duration = 180
        self.sway_strength = random.randint(30, 70)

    def update(self, time_factor):
        self.y += self.speed * time_factor

        if self.movement_pattern == "sway":
            self.x = self.original_x + math.sin(self.y / 35 + self.movement_offset) * self.sway_strength
        elif self.movement_pattern == "drift_left":
            self.x -= 0.6 * time_factor
        elif self.movement_pattern == "drift_right":
            self.x += 0.6 * time_factor
        elif self.movement_pattern == "zigzag":
            self.x = self.original_x + math.sin(self.y / 20 + self.movement_offset) * (self.sway_strength * 0.6)
        elif self.enemy_type == "yellow":
            self.x = self.original_x + math.sin(self.y / 30 + self.movement_offset) * 50
        elif self.enemy_type == "extra":
            self.x = self.original_x + math.sin(self.y / 20 + self.movement_offset) * 80

        self.x = max(self.width//2, min(SCREEN_WIDTH - self.width//2, self.x))

        if self.y > SCREEN_HEIGHT + 50:
            self.active = False

        self.shoot_cooldown = max(0, self.shoot_cooldown - 1)
        if self.hit_flash_timer > 0:
            self.hit_flash_timer = max(0, self.hit_flash_timer - (time_factor * 16))

    def try_shoot(self, bullets):
        if self.shoot_cooldown == 0 and random.random() < self.shoot_chance:
            bullets.append(Bullet(self.x, self.y + self.height//2, ENEMY_BULLET_SPEED, RED))
            self.shoot_cooldown = random.randint(30, 90)

    def hit(self, damage=1):
        self.health -= damage
        if self.health > 0:
            self.hit_flash_timer = self.hit_flash_duration
        if self.health <= 0:
            self.active = False
            return True, self.points
        return False, 0

    def draw(self, screen):
        if self.image:
            if self.hit_flash_timer > 0:
                flash_image = self.image.copy()
                flash_image.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
                screen.blit(flash_image, (self.x - self.width//2, self.y - self.height//2))
            else:
                screen.blit(self.image, (self.x - self.width//2, self.y - self.height//2))
        else:
            color = (255, 255, 255) if self.hit_flash_timer > 0 and self.health > 0 else self.color
            pygame.draw.rect(screen, color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class WaveManager:
    def __init__(self, sprite_folder):
        self.wave_number = 0
        self.sprite_folder = sprite_folder
        self.wave_active = False
        self.wave_delay = 180
        self.difficulty_multiplier = 1.0
        self.pattern_chunks = []
        self.current_chunk = 0
        self.spawn_timer = 0
        self.cooldown_timer = self.wave_delay
        self.pattern_weights = [1, 1, 1, 1, 1]

    def start_next_wave(self):
        self.wave_number += 1
        self.wave_active = True
        self.pattern_chunks = self._build_wave_pattern()
        self.current_chunk = 0
        self.spawn_timer = 30
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1

    def update(self, enemies):
        if not self.wave_active:
            self.cooldown_timer = max(0, self.cooldown_timer - 1)
            if self.cooldown_timer == 0:
                self.start_next_wave()
            return

        self.spawn_timer -= 1
        if self.spawn_timer > 0:
            return

        if self.current_chunk < len(self.pattern_chunks):
            chunk = self.pattern_chunks[self.current_chunk]
            self._spawn_chunk(chunk, enemies)
            self.current_chunk += 1
            base_delay = chunk.get("delay", 60)
            self.spawn_timer = max(12, int(base_delay / self.difficulty_multiplier))
        elif not enemies:
            self.wave_active = False
            self.cooldown_timer = self.wave_delay

    def _build_wave_pattern(self):
        patterns = [
            self._pattern_line_push,
            self._pattern_v_charge,
            self._pattern_cluster_orbit,
            self._pattern_column_rain,
            self._pattern_sway_mix
        ]
        weights = [1 + self.wave_number * 0.05, 1, 1, 1, 1.2]
        pattern = random.choices(patterns, weights=weights)[0]
        return pattern()

    def _spawn_chunk(self, chunk, enemies):
        formation = chunk.get("formation")
        enemy_type = chunk.get("enemy_type", "yellow")
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        movement = chunk.get("movement")

        if formation == "line":
            num = chunk.get("count", 6)
            spacing = SCREEN_WIDTH // (num + 1)
            for i in range(num):
                x = spacing * (i + 1)
                y = chunk.get("y", -50)
                enemies.append(Enemy(x, y, enemy_type, sprite_path, movement_pattern=movement))
        elif formation == "v":
            depth = chunk.get("depth", 4)
            offset = chunk.get("offset", 60)
            for i in range(depth):
                left_x = SCREEN_WIDTH // 2 - (i + 1) * offset
                right_x = SCREEN_WIDTH // 2 + (i + 1) * offset
                y = -50 - i * 40
                if 0 < left_x < SCREEN_WIDTH:
                    enemies.append(Enemy(left_x, y, enemy_type, sprite_path, movement_pattern=movement))
                if 0 < right_x < SCREEN_WIDTH:
                    enemies.append(Enemy(right_x, y, enemy_type, sprite_path, movement_pattern=movement))
        elif formation == "cluster":
            num = chunk.get("count", 8)
            radius = chunk.get("radius", 90)
            center_x = chunk.get("center_x", random.randint(120, SCREEN_WIDTH - 120))
            for i in range(num):
                angle = (i / num) * 2 * math.pi
                x = center_x + math.cos(angle) * radius
                y = -50 + math.sin(angle) * radius
                t = enemy_type if isinstance(enemy_type, str) else random.choice(enemy_type)
                sprite_path = os.path.join(self.sprite_folder, f"{t}.png")
                enemies.append(Enemy(x, y, t, sprite_path, movement_pattern=movement))
        elif formation == "rain":
            num = chunk.get("count", 5)
            lane_spacing = SCREEN_WIDTH // num
            offset = chunk.get("offset", random.randint(0, lane_spacing))
            for i in range(num):
                x = i * lane_spacing + offset
                enemies.append(Enemy(x, -60, enemy_type, sprite_path, movement_pattern=movement))
        elif formation == "mixed":
            num = chunk.get("count", 5)
            for _ in range(num):
                t = random.choice(chunk.get("types", ["yellow", "green", "red"]))
                sprite = os.path.join(self.sprite_folder, f"{t}.png")
                x = random.randint(60, SCREEN_WIDTH - 60)
                y = random.randint(-120, -60)
                move = random.choice(["sway", "drift_left", "drift_right", None])
                enemies.append(Enemy(x, y, t, sprite, movement_pattern=move))

    def _pattern_line_push(self):
        enemy_type = random.choices(["yellow", "green", "red"], weights=[50, 35, 15])[0]
        return [
            {"formation": "line", "enemy_type": enemy_type, "count": random.randint(5, 7), "delay": 55},
            {"formation": "line", "enemy_type": enemy_type, "count": random.randint(4, 6), "delay": 45, "movement": "sway"},
        ]

    def _pattern_v_charge(self):
        enemy_type = random.choice(["green", "red"])
        return [
            {"formation": "v", "enemy_type": enemy_type, "depth": random.randint(3, 5), "delay": 60},
            {"formation": "v", "enemy_type": "yellow", "depth": random.randint(2, 3), "delay": 45, "movement": "zigzag"},
        ]

    def _pattern_cluster_orbit(self):
        return [
            {"formation": "cluster", "enemy_type": ["yellow", "green"], "count": random.randint(6, 9), "radius": random.randint(70, 110), "delay": 70, "movement": "sway"},
            {"formation": "mixed", "count": random.randint(3, 5), "delay": 40},
        ]

    def _pattern_column_rain(self):
        start_offset = random.randint(0, 50)
        return [
            {"formation": "rain", "enemy_type": "yellow", "count": 5, "delay": 35, "offset": start_offset, "movement": "drift_left"},
            {"formation": "rain", "enemy_type": "green", "count": 4, "delay": 35, "offset": start_offset + 25, "movement": "drift_right"},
        ]

    def _pattern_sway_mix(self):
        return [
            {"formation": "mixed", "count": random.randint(4, 6), "delay": 40},
            {"formation": "line", "enemy_type": "extra", "count": 1, "delay": 80, "movement": "sway"},
        ]


class PowerUpItem:
    def __init__(self, x, y, power_type, icon_surface):
        self.x = x
        self.y = y
        self.power_type = power_type
        self.vy = 1.2
        self.float_phase = random.uniform(0, math.pi * 2)
        self.icon = icon_surface
        self.width, self.height = self.icon.get_size()
        self.active = True

    def update(self):
        self.float_phase += 0.12
        self.y += self.vy + math.sin(self.float_phase) * 0.3
        if self.y > SCREEN_HEIGHT + 40:
            self.active = False

    def draw(self, screen):
        screen.blit(self.icon, (self.x - self.width // 2, self.y - self.height // 2))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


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
        self.shockwaves = []
        self.stars = []
        self.powerup_items = []
        self.active_powerups = {}
        self.powerup_icons = {}
        self.score_multiplier = 1
        self.powerup_drop_cooldown = 0
        self.wave_manager = None

        self.setup_menu()
        self.setup_sounds()
        self.create_starfield()
        self.create_powerup_icons()

    def setup_sounds(self):
        self.sounds = {
            'shoot': None,
            'enemy_death': None,
            'player_hit': None,
            'game_over': None,
            'explosion': None,
            'powerup': None
        }

        try:
            pygame.mixer.init()

            shoot_sound = self.generate_sound(frequency=620, duration=0.08)
            shoot_sound.set_volume(0.3)
            self.sounds['shoot'] = shoot_sound

            explosion_sound = self.generate_sound(frequency=200, duration=0.25, sweep=-160)
            explosion_sound.set_volume(0.45)
            self.sounds['explosion'] = explosion_sound

            enemy_death_sound = self.generate_sound(frequency=320, duration=0.18, sweep=-80)
            enemy_death_sound.set_volume(0.35)
            self.sounds['enemy_death'] = enemy_death_sound

            player_hit_sound = self.generate_sound(frequency=180, duration=0.25, sweep=-60)
            player_hit_sound.set_volume(0.5)
            self.sounds['player_hit'] = player_hit_sound

            game_over_sound = self.generate_sound(frequency=90, duration=0.55, sweep=-40)
            game_over_sound.set_volume(0.6)
            self.sounds['game_over'] = game_over_sound

            powerup_sound = self.generate_sound(frequency=500, duration=0.18, sweep=90)
            powerup_sound.set_volume(0.4)
            self.sounds['powerup'] = powerup_sound

        except:
            pass

    def add_score(self, points):
        self.player.score += int(points * self.score_multiplier)

    def generate_sound(self, frequency=440, duration=0.1, sample_rate=22050, sweep=0):
        num_samples = int(sample_rate * duration)
        buf = array.array("h")
        for i in range(num_samples):
            freq = frequency + (sweep * (i / num_samples))
            value = int(32767 * 0.5 * math.sin(2 * math.pi * freq * i / sample_rate))
            buf.append(value)
            buf.append(value)
        return pygame.mixer.Sound(buffer=buf)

    def play_sound(self, sound_name):
        if self.sounds.get(sound_name):
            try:
                self.sounds[sound_name].play()
            except:
                pass

    def create_starfield(self):
        self.stars = []
        for layer in range(2):
            for _ in range(60):
                self.stars.append({
                    "x": random.randint(0, SCREEN_WIDTH),
                    "y": random.randint(0, SCREEN_HEIGHT),
                    "speed": 0.35 + layer * 0.4,
                    "size": 1 + layer,
                    "twinkle": random.randint(30, 120),
                    "age": random.randint(0, 120)
                })

    def update_starfield(self):
        for star in self.stars:
            star["y"] += star["speed"]
            star["age"] = (star["age"] + 1) % star["twinkle"]
            if star["y"] > SCREEN_HEIGHT + 2:
                star["y"] = -2
                star["x"] = random.randint(0, SCREEN_WIDTH)

    def create_powerup_icons(self):
        def base_icon(color):
            surf = pygame.Surface((34, 34), pygame.SRCALPHA)
            pygame.draw.rect(surf, color, (2, 2, 30, 30), border_radius=6)
            pygame.draw.rect(surf, WHITE, (2, 2, 30, 30), 2, border_radius=6)
            return surf

        self.powerup_icons = {}

        shield = base_icon((80, 180, 255))
        pygame.draw.polygon(shield, WHITE, [(17, 6), (28, 14), (28, 22), (17, 28), (6, 22), (6, 14)], 2)
        self.powerup_icons["shield"] = shield

        homing = base_icon((140, 255, 140))
        pygame.draw.circle(homing, WHITE, (17, 17), 6, 2)
        pygame.draw.polygon(homing, WHITE, [(17, 4), (23, 12), (17, 9), (11, 12)], 0)
        self.powerup_icons["homing"] = homing

        plasma = base_icon((255, 120, 120))
        pygame.draw.rect(plasma, WHITE, (15, 6, 4, 22))
        pygame.draw.rect(plasma, (255, 200, 200), (12, 4, 10, 26), 1)
        self.powerup_icons["plasma"] = plasma

        multiplier = base_icon((255, 220, 100))
        font = pygame.font.Font(None, 32)
        text = font.render("2x", True, (60, 50, 0))
        text_rect = text.get_rect(center=(17, 17))
        multiplier.blit(text, text_rect)
        self.powerup_icons["multiplier"] = multiplier

    def find_nearest_enemy(self, x, y):
        closest = None
        closest_dist = 999999
        for enemy in self.enemies:
            d = (enemy.x - x) ** 2 + (enemy.y - y) ** 2
            if d < closest_dist:
                closest_dist = d
                closest = enemy
        return closest

    def maybe_spawn_powerup(self, x, y):
        if self.powerup_drop_cooldown > 0 or len(self.powerup_items) >= 2:
            return
        base_chance = 0.18
        if random.random() < base_chance:
            power_types = ["shield", "homing", "plasma", "multiplier"]
            weights = [30, 25, 20, 25]
            p_type = random.choices(power_types, weights=weights)[0]
            icon = self.powerup_icons.get(p_type)
            self.powerup_items.append(PowerUpItem(x, y, p_type, icon))
            self.powerup_drop_cooldown = int(FPS * 5)

    def handle_powerup_pickups(self, current_time):
        player_rect = self.player.get_rect()
        for item in self.powerup_items[:]:
            if player_rect.colliderect(item.get_rect()):
                self.activate_powerup(item.power_type, current_time)
                self.play_sound("powerup")
                self.powerup_items.remove(item)

    def activate_powerup(self, power_type, current_time):
        duration = random.randint(*POWERUP_DURATION_RANGE)
        expires = current_time + duration

        # Mutual exclusivity for homing vs plasma
        if power_type == "homing":
            if "plasma" in self.active_powerups:
                del self.active_powerups["plasma"]
            self.active_powerups["homing"] = {"expires": expires}
        elif power_type == "plasma":
            if "homing" in self.active_powerups:
                del self.active_powerups["homing"]
            self.active_powerups["plasma"] = {"expires": expires}
        else:
            self.active_powerups[power_type] = {"expires": expires}

        if power_type == "multiplier":
            self.score_multiplier = 2
        elif power_type == "shield":
            self.player.invulnerable_time = current_time  # reset flicker timer
        elif power_type == "plasma":
            # plasma uses beam each frame, no extra setup needed
            pass

    def update_active_powerups(self, current_time):
        expired = []
        for p_type, data in self.active_powerups.items():
            if current_time > data["expires"]:
                expired.append(p_type)
        for p in expired:
            del self.active_powerups[p]
        if "multiplier" not in self.active_powerups:
            self.score_multiplier = 1

    def handle_plasma_beam_collisions(self):
        if "plasma" not in self.active_powerups:
            return
        beam_width = 12
        beam_rect = pygame.Rect(self.player.x - beam_width // 2, 0, beam_width, self.player.y)
        for enemy in self.enemies[:]:
            if beam_rect.colliderect(enemy.get_rect()):
                killed, points = enemy.hit(999)
                if killed:
                    self.add_score(points)
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                    self.play_sound('enemy_death')
                    self.maybe_spawn_powerup(enemy.x, enemy.y)
                if not enemy.active:
                    self.enemies.remove(enemy)

    def draw_starfield(self):
        for star in self.stars:
            flicker = (star["age"] // max(1, star["twinkle"] // 4)) % 2
            color = (200, 200, 200) if flicker else WHITE
            pygame.draw.circle(self.screen, color, (int(star["x"]), int(star["y"])), star["size"])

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
        self.shockwaves = []
        self.powerup_items = []
        self.active_powerups = {}
        self.score_multiplier = 1
        self.powerup_drop_cooldown = 0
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
        self.update_starfield()
        if self.powerup_drop_cooldown > 0:
            self.powerup_drop_cooldown -= 1

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.player.move(-1)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.player.move(1)
        homing_active = "homing" in self.active_powerups
        if keys[pygame.K_SPACE]:
            if self.player.shoot(current_time, self.player_bullets, homing=homing_active):
                self.play_sound('shoot')

        self.player.update(current_time)

        for bullet in self.player_bullets[:]:
            if bullet.homing:
                target = self.find_nearest_enemy(bullet.x, bullet.y)
                if target:
                    dx = target.x - bullet.x
                    dy = target.y - bullet.y
                    dist = math.hypot(dx, dy) or 1
                    speed = abs(bullet.speed)
                    bullet.vx = (dx / dist) * speed
                    bullet.vy = (dy / dist) * speed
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

        for item in self.powerup_items[:]:
            item.update()
            if not item.active:
                self.powerup_items.remove(item)

        self.check_collisions(current_time)
        self.handle_powerup_pickups(current_time)
        self.update_active_powerups(current_time)
        self.handle_plasma_beam_collisions()

        self.wave_manager.update(self.enemies)

        if self.player.lives <= 0:
            self.state = "game_over"
            self.setup_game_over_menu()
            self.play_sound('game_over')

    def check_collisions(self, current_time):
        player_rect = self.player.get_rect()

        for bullet in self.enemy_bullets[:]:
            if player_rect.colliderect(bullet.get_rect()):
                if "shield" in self.active_powerups:
                    bullet.active = False
                    continue
                if self.player.hit(current_time):
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                bullet.active = False

        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            if player_rect.colliderect(enemy_rect):
                if "shield" in self.active_powerups:
                    enemy.active = False
                    self.add_score(enemy.points)
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                    self.maybe_spawn_powerup(enemy.x, enemy.y)
                    continue
                if not self.player.is_invulnerable(current_time):
                    self.player.hit(current_time)
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)

            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    killed, points = enemy.hit(bullet.damage)
                    bullet.active = False

                    if killed:
                        self.add_score(points)
                        self.play_sound('enemy_death')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)
                        self.maybe_spawn_powerup(enemy.x, enemy.y)
                    break

    def create_explosion(self, x, y, color):
        self.shockwaves.append(Shockwave(x, y, color))
        ember_color = (
            min(255, color[0] + 40),
            min(255, color[1] + 20),
            min(255, color[2] + 20),
        )
        for _ in range(random.randint(22, 36)):
            chosen_color = ember_color if random.random() < 0.7 else color
            self.particles.append(Particle(x, y, chosen_color))
        for _ in range(8):
            self.particles.append(Particle(x, y, ember_color))
        self.play_sound('explosion')

    def draw_game(self):
        self.screen.fill(BLACK)
        self.draw_starfield()

        current_time = pygame.time.get_ticks()
        self.player.draw(self.screen, current_time)

        if "plasma" in self.active_powerups:
            beam_width = 12
            beam_surface = pygame.Surface((beam_width, SCREEN_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(beam_surface, (120, 200, 255, 140), (0, 0, beam_width, SCREEN_HEIGHT))
            pygame.draw.rect(beam_surface, (200, 240, 255, 200), (2, 0, beam_width - 4, SCREEN_HEIGHT))
            self.screen.blit(beam_surface, (self.player.x - beam_width // 2, 0))

        for enemy in self.enemies:
            enemy.draw(self.screen)

        for item in self.powerup_items:
            item.draw(self.screen)

        for bullet in self.player_bullets:
            bullet.draw(self.screen)

        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)

        for shockwave in self.shockwaves:
            shockwave.draw(self.screen)

        for particle in self.particles:
            particle.draw(self.screen)

        score_text = self.font_small.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        lives_text = self.font_small.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (10, 50))

        wave_text = self.font_small.render(f"Wave: {self.wave_manager.wave_number}", True, WHITE)
        self.screen.blit(wave_text, (SCREEN_WIDTH - 150, 10))

        self.draw_powerup_hud(pygame.time.get_ticks())

    def draw_menu(self):
        self.screen.fill(BLACK)
        self.draw_starfield()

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
        self.draw_starfield()

        game_over_text = self.font_large.render("GAME OVER", True, RED)
        game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//3))
        self.screen.blit(game_over_text, game_over_rect)

        score_text = self.font_medium.render(f"Final Score: {self.player.score}", True, WHITE)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 20))
        self.screen.blit(score_text, score_rect)

        for button in self.game_over_buttons:
            button.draw(self.screen, self.font_medium)

    def draw_powerup_hud(self, current_time):
        if not self.active_powerups:
            return
        start_x = SCREEN_WIDTH // 2 - (len(self.active_powerups) * 50) // 2
        y = 10
        for idx, (p_type, data) in enumerate(self.active_powerups.items()):
            icon = self.powerup_icons.get(p_type)
            if icon:
                self.screen.blit(icon, (start_x + idx * 50, y))
            remaining = max(0, data["expires"] - current_time)
            frac = min(1, remaining / POWERUP_DURATION_RANGE[1])
            bar_rect = pygame.Rect(start_x + idx * 50, y + 36, 34, 6)
            pygame.draw.rect(self.screen, DARK_GRAY, bar_rect, border_radius=3)
            pygame.draw.rect(self.screen, WHITE, (bar_rect.x, bar_rect.y, int(34 * frac), 6), border_radius=3)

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
                self.update_starfield()
                self.handle_menu_input(mouse_pos, mouse_clicked)
                self.draw_menu()
            elif self.state == "playing":
                self.update_game()
                self.draw_game()
            elif self.state == "paused":
                self.update_starfield()
                self.handle_pause_input(mouse_pos, mouse_clicked)
                self.draw_pause()
            elif self.state == "game_over":
                self.update_starfield()
                self.handle_game_over_input(mouse_pos, mouse_clicked)
                self.draw_game_over()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()


if __name__ == "__main__":
    game = Game()
    game.run()
