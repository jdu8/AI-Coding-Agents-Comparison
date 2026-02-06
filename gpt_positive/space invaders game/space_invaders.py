import pygame
import random
import math
import os
import array

pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
STAR_COUNT = 90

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
POWERUP_SPAWN_COOLDOWN = 5000
POWERUP_DROP_CHANCE = 0.22


class Star:
    def __init__(self):
        self.reset(randomize_y=True)

    def reset(self, randomize_y=False):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT) if randomize_y else -5
        self.speed = random.uniform(0.2, 1.0)
        self.size = random.choice([1, 1, 2])

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT + 5:
            self.reset()

    def draw(self, screen):
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.size)

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3.5, 3.5)
        self.vy = random.uniform(-4, 2)
        self.lifetime = random.randint(25, 45)
        self.age = 0
        self.color = color
        self.size = random.randint(2, 5)
        self.fade_to = (30, 30, 30)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.15
        self.vx *= 0.98
        self.vy *= 0.98
        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        size = int(self.size * alpha)
        if size > 0:
            t = self.age / self.lifetime
            color = (
                int(self.color[0] * (1 - t) + self.fade_to[0] * t),
                int(self.color[1] * (1 - t) + self.fade_to[1] * t),
                int(self.color[2] * (1 - t) + self.fade_to[2] * t)
            )
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), size)


class Shockwave:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.radius = 2
        self.max_radius = random.randint(30, 60)
        self.color = color
        self.alpha = 180

    def update(self):
        self.radius += 3
        self.alpha = max(0, self.alpha - 8)
        return self.radius < self.max_radius and self.alpha > 0

    def draw(self, screen):
        if self.alpha <= 0:
            return
        overlay = pygame.Surface((self.max_radius * 2, self.max_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(overlay, (*self.color, self.alpha), (self.max_radius, self.max_radius), self.radius, width=3)
        screen.blit(overlay, (self.x - self.max_radius, self.y - self.max_radius))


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
            closest = min(enemies, key=lambda e: (e.y - self.y) ** 2 + (e.x - self.x) ** 2)
            dx = closest.x - self.x
            dy = closest.y - self.y
            dist = math.hypot(dx, dy) or 1
            desired_vx = dx / dist * PLAYER_BULLET_SPEED
            desired_vy = dy / dist * PLAYER_BULLET_SPEED
            # Gentle turning to avoid jitter
            self.vx = self.vx * 0.85 + desired_vx * 0.15
            self.vy = self.vy * 0.85 + desired_vy * 0.15

        self.x += self.vx
        self.y += self.vy
        if self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class PowerUp:
    def __init__(self, x, y, kind):
        self.x = x
        self.y = y
        self.kind = kind
        self.speed = 2
        self.size = 24
        self.active = True
        self.colors = {
            "shield": (80, 200, 255),
            "homing": (255, 140, 0),
            "plasma": (180, 120, 255),
            "multiplier": (255, 215, 0)
        }
        self.symbols = {
            "shield": "S",
            "homing": "H",
            "plasma": "P",
            "multiplier": "2x"
        }

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT + 30:
            self.active = False

    def draw(self, screen, font):
        color = self.colors.get(self.kind, WHITE)
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.size // 2)
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.size // 2, 2)
        text_surface = font.render(self.symbols.get(self.kind, "?"), True, BLACK)
        rect = text_surface.get_rect(center=(self.x, self.y))
        screen.blit(text_surface, rect)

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
        self.hit_flash = 0

    def update(self, time_factor):
        self.y += self.speed * time_factor
        self.hit_flash = max(0, self.hit_flash - 1)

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
            return True
        return False

    def hit(self, damage=1):
        self.health -= damage
        self.hit_flash = 8
        if self.health <= 0:
            self.active = False
            return True, self.points
        return False, 0

    def draw(self, screen):
        if self.image:
            if self.hit_flash > 0 and self.health > 0:
                flash_image = self.image.copy()
                flash_image.fill((120, 120, 120, 0), special_flags=pygame.BLEND_RGBA_ADD)
                screen.blit(flash_image, (self.x - self.width//2, self.y - self.height//2))
            else:
                screen.blit(self.image, (self.x - self.width//2, self.y - self.height//2))
        else:
            color = self.color
            if self.hit_flash > 0 and self.health > 0:
                color = (255, 255, 255)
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
        self.patterns = [
            self._spawn_line_formation,
            self._spawn_v_formation,
            self._spawn_cluster_formation,
            self._spawn_mixed_formation,
            self._spawn_rain_formation,
            self._spawn_snake_formation
        ]

    def start_next_wave(self):
        self.wave_number += 1
        self.enemies_spawned = 0
        self.wave_active = True
        self.spawn_timer = 0
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1
        return True

    def spawn_enemy(self, enemies):
        if not self.wave_active:
            return

        self.spawn_timer -= 1
        if self.spawn_timer > 0:
            return

        formation_fn = random.choice(self.patterns[:4 + min(2, self.wave_number // 2)])
        formation_fn(enemies)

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

    def _spawn_rain_formation(self, enemies):
        enemy_type = random.choice(["yellow", "green"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        columns = random.randint(3, 6)
        spacing = SCREEN_WIDTH // (columns + 1)
        for i in range(columns):
            x = spacing * (i + 1) + random.randint(-10, 10)
            y = random.randint(-180, -60)
            enemies.append(Enemy(x, y, enemy_type, sprite_path))
            self.enemies_spawned += 1

    def _spawn_snake_formation(self, enemies):
        enemy_type = random.choice(["green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        length = random.randint(4, 7)
        start_x = random.randint(100, SCREEN_WIDTH - 100)
        for i in range(length):
            x = start_x + math.sin(i) * 40
            y = -60 - i * 35
            snake_enemy = Enemy(x, y, enemy_type, sprite_path)
            snake_enemy.movement_offset = random.uniform(0, math.pi * 2)
            enemies.append(snake_enemy)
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
        self.stars = [Star() for _ in range(STAR_COUNT)]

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
        self.powerups = []
        self.active_powerups = {}
        self.next_powerup_time = 0
        self.score_multiplier = 1
        self.wave_manager = None

        self.setup_menu()
        self.setup_sounds()

    def setup_sounds(self):
        self.sounds = {
            'shoot': None,
            'enemy_shoot': None,
            'enemy_death': None,
            'enemy_hit': None,
            'player_hit': None,
            'explosion': None,
            'game_over': None,
            'wave': None
        }

        try:
            pygame.mixer.init()

            self.sounds['shoot'] = self.generate_sound(frequency=520, duration=0.1, volume=0.18)
            self.sounds['enemy_shoot'] = self.generate_sound(frequency=320, duration=0.12, sweep=-60, volume=0.16)
            self.sounds['enemy_hit'] = self.generate_noise(duration=0.07, volume=0.18)
            self.sounds['enemy_death'] = self.generate_sound(frequency=240, duration=0.28, sweep=-90, volume=0.28)
            self.sounds['explosion'] = self.generate_noise(duration=0.22, volume=0.28, decay=True)
            self.sounds['player_hit'] = self.generate_sound(frequency=150, duration=0.3, sweep=-90, volume=0.32)
            self.sounds['game_over'] = self.generate_sound(frequency=110, duration=0.7, sweep=-70, volume=0.4)
            self.sounds['wave'] = self.generate_sound(frequency=360, duration=0.35, sweep=140, volume=0.25)

        except:
            pass

    def generate_sound(self, frequency=440, duration=0.1, sample_rate=22050, sweep=0, volume=0.4):
        num_samples = int(sample_rate * duration)
        samples = array.array("h")
        for i in range(num_samples):
            freq = frequency + (sweep * (i / num_samples))
            t = i / num_samples
            envelope = min(1, t * 8) * (1 - t * 0.9)  # quick attack, gentle decay
            value = int(32767 * volume * envelope * math.sin(2 * math.pi * freq * i / sample_rate))
            samples.extend([value, value])

        return pygame.mixer.Sound(buffer=samples)

    def generate_noise(self, duration=0.15, sample_rate=22050, volume=0.3, decay=False):
        num_samples = int(sample_rate * duration)
        samples = array.array("h")
        for i in range(num_samples):
            t = i / num_samples
            amp = volume * (0.12 + 0.88 * (1 - t if decay else 1))
            value = int(32767 * amp * random.uniform(-1, 1))
            samples.extend([value, value])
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
        self.shockwaves = []
        self.powerups = []
        self.active_powerups = {}
        self.score_multiplier = 1
        self.next_powerup_time = 0
        self.wave_manager = WaveManager(self.sprite_folder)
        if self.wave_manager.start_next_wave():
            self.play_sound('wave')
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

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.player.move(-1)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.player.move(1)
        if keys[pygame.K_SPACE]:
            if self.player.shoot(current_time, self.player_bullets, homing=('homing' in self.active_powerups)):
                self.play_sound('shoot')

        self.player.update(current_time)
        self.update_powerups(current_time)

        for bullet in self.player_bullets[:]:
            bullet.update(self.enemies if bullet.homing else None)
            if not bullet.active:
                self.player_bullets.remove(bullet)

        for bullet in self.enemy_bullets[:]:
            bullet.update()
            if not bullet.active:
                self.enemy_bullets.remove(bullet)

        time_factor = self.wave_manager.difficulty_multiplier
        for enemy in self.enemies[:]:
            enemy.update(time_factor)
            if enemy.try_shoot(self.enemy_bullets):
                self.play_sound('enemy_shoot')
            if not enemy.active:
                self.enemies.remove(enemy)

        for particle in self.particles[:]:
            if not particle.update():
                self.particles.remove(particle)

        for shockwave in self.shockwaves[:]:
            if not shockwave.update():
                self.shockwaves.remove(shockwave)

        self.check_collisions(current_time)

        if 'plasma' in self.active_powerups:
            self.plasma_sweep(current_time)

        if len(self.enemies) < 3:
            self.wave_manager.spawn_enemy(self.enemies)

        if self.player.lives <= 0:
            self.state = "game_over"
            self.setup_game_over_menu()
            self.play_sound('game_over')

    def check_collisions(self, current_time):
        player_rect = self.player.get_rect()
        shield_on = 'shield' in self.active_powerups

        for bullet in self.enemy_bullets[:]:
            if player_rect.colliderect(bullet.get_rect()):
                bullet.active = False
                if shield_on:
                    self.create_explosion(bullet.x, bullet.y, WHITE)
                elif self.player.hit(current_time):
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)

        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            if player_rect.colliderect(enemy_rect):
                if shield_on:
                    enemy.active = False
                    self.player.score += enemy.points * self.score_multiplier
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                elif not self.player.is_invulnerable(current_time):
                    self.player.hit(current_time)
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)

            if not enemy.active:
                continue

            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    killed, points = enemy.hit(bullet.damage)
                    bullet.active = False

                    if killed:
                        self.player.score += points * self.score_multiplier
                        self.play_sound('enemy_death')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)

                        if current_time >= self.next_powerup_time and random.random() < POWERUP_DROP_CHANCE:
                            self.spawn_powerup(enemy.x, enemy.y)
                            self.next_powerup_time = current_time + POWERUP_SPAWN_COOLDOWN

                        if points >= 30:
                            if self.wave_manager.start_next_wave():
                                self.play_sound('wave')
                    else:
                        self.play_sound('enemy_hit')
                    break

    def spawn_powerup(self, x, y):
        kind = random.choices(
            ["shield", "homing", "plasma", "multiplier"],
            weights=[30, 25, 20, 25]
        )[0]
        self.powerups.append(PowerUp(x, y, kind))

    def activate_powerup(self, kind, current_time):
        duration = random.randint(*POWERUP_DURATION_RANGE)
        expires = current_time + duration

        if kind == "homing" and "plasma" in self.active_powerups:
            del self.active_powerups["plasma"]
        if kind == "plasma" and "homing" in self.active_powerups:
            del self.active_powerups["homing"]

        self.active_powerups[kind] = expires
        if kind == "multiplier":
            self.score_multiplier = 2
        if kind in ("homing", "plasma") and self.player_bullets:
            # Refresh existing bullets to match new behavior
            for b in self.player_bullets:
                b.homing = (kind == "homing")
        if kind == "plasma":
            self.player_bullets.clear()
        if kind == "shield":
            self.player.invulnerable_time = 0

    def update_powerups(self, current_time):
        for powerup in self.powerups[:]:
            powerup.update()
            if powerup.get_rect().colliderect(self.player.get_rect()):
                self.activate_powerup(powerup.kind, current_time)
                powerup.active = False
            if not powerup.active:
                self.powerups.remove(powerup)

        expired = [k for k, t in self.active_powerups.items() if current_time > t]
        for k in expired:
            del self.active_powerups[k]
            if k == "multiplier":
                self.score_multiplier = 1
            if k == "plasma":
                self.player_bullets.clear()

    def plasma_sweep(self, current_time):
        beam_rect = pygame.Rect(self.player.x - 12, 0, 24, self.player.y)
        for enemy in self.enemies[:]:
            if beam_rect.colliderect(enemy.get_rect()):
                enemy.active = False
                self.player.score += enemy.points * self.score_multiplier
                self.create_explosion(enemy.x, enemy.y, enemy.color)
                if current_time >= self.next_powerup_time and random.random() < POWERUP_DROP_CHANCE:
                    self.spawn_powerup(enemy.x, enemy.y)
                    self.next_powerup_time = current_time + POWERUP_SPAWN_COOLDOWN
                if enemy.points >= 30:
                    if self.wave_manager.start_next_wave():
                        self.play_sound('wave')
        for bullet in self.enemy_bullets[:]:
            if beam_rect.colliderect(bullet.get_rect()):
                bullet.active = False
                self.enemy_bullets.remove(bullet)

    def create_explosion(self, x, y, color):
        for _ in range(random.randint(18, 30)):
            self.particles.append(Particle(x, y, color))
        self.shockwaves.append(Shockwave(x, y, color))
        self.play_sound('explosion')

    def draw_game(self):
        self.screen.fill(BLACK)

        for star in self.stars:
            star.draw(self.screen)

        current_time = pygame.time.get_ticks()

        for powerup in self.powerups:
            powerup.draw(self.screen, self.font_small)

        self.player.draw(self.screen, current_time)

        if 'shield' in self.active_powerups:
            pygame.draw.circle(self.screen, (80, 200, 255), (int(self.player.x), int(self.player.y)), 34, 2)
            pygame.draw.circle(self.screen, (180, 240, 255), (int(self.player.x), int(self.player.y)), 30, 1)

        if 'plasma' in self.active_powerups:
            beam_surface = pygame.Surface((24, self.player.y), pygame.SRCALPHA)
            pygame.draw.rect(beam_surface, (120, 200, 255, 160), (0, 0, 24, self.player.y))
            pygame.draw.rect(beam_surface, (200, 240, 255, 220), (10, 0, 4, self.player.y))
            self.screen.blit(beam_surface, (self.player.x - 12, 0))

        for enemy in self.enemies:
            enemy.draw(self.screen)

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

        self.draw_active_powerups(current_time)

    def draw_active_powerups(self, current_time):
        if not self.active_powerups:
            return

        icons = {
            "shield": (80, 200, 255, "S"),
            "homing": (255, 140, 0, "H"),
            "plasma": (180, 120, 255, "P"),
            "multiplier": (255, 215, 0, "2x")
        }

        x = SCREEN_WIDTH - 180
        y = 40
        for kind, expires in sorted(self.active_powerups.items(), key=lambda kv: kv[1]):
            color = icons.get(kind, (200, 200, 200, "?"))
            remaining = max(0, (expires - current_time) // 1000)
            pygame.draw.rect(self.screen, (30, 30, 30), (x, y, 160, 30), border_radius=6)
            pygame.draw.rect(self.screen, color[:3], (x, y, 160, 30), 2, border_radius=6)
            pygame.draw.circle(self.screen, color[:3], (x + 16, y + 15), 10)
            label = self.font_small.render(color[3], True, WHITE)
            self.screen.blit(label, (x + 30, y + 4))
            timer = self.font_small.render(f"{remaining:1d}s", True, WHITE)
            self.screen.blit(timer, (x + 120, y + 4))
            y += 36

    def draw_menu(self):
        self.screen.fill(BLACK)
        for star in self.stars:
            star.draw(self.screen)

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
        for star in self.stars:
            star.draw(self.screen)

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

            for star in self.stars:
                star.update()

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
