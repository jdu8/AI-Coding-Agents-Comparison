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


class Shockwave:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.radius = 10
        self.max_radius = 60
        self.speed = 2
        self.color = color
        self.width = 3
        self.age = 0
        self.lifetime = 30

    def update(self):
        self.radius += self.speed
        self.age += 1

    def is_alive(self):
        return self.age < self.lifetime

    def draw(self, screen):
        if self.is_alive():
            alpha = max(0, 255 - (self.age * 255 // self.lifetime))
            color = self.color + (alpha,)
            surface = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(surface, color, (self.radius, self.radius), self.radius, self.width)
            screen.blit(surface, (self.x - self.radius, self.y - self.radius))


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
        self.target = None

    def update(self):
        self.y += self.speed
        if self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class Powerup:
    def __init__(self, x, y, powerup_type, icons):
        self.x = x
        self.y = y
        self.type = powerup_type
        self.image = icons[powerup_type]
        self.speed = 2
        self.active = True

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT:
            self.active = False

    def draw(self, screen):
        screen.blit(self.image, self.get_rect())

    def get_rect(self):
        return self.image.get_rect(center=(self.x, self.y))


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

    def shoot(self, current_time, bullets):
        if current_time - self.last_shot > PLAYER_SHOOT_COOLDOWN:
            bullets.append(Bullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, YELLOW))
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
        self.hit_timer = 0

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

        self.max_health = self.health

        try:
            self.image = pygame.image.load(sprite_path)
            self.image = pygame.transform.scale(self.image, (self.width, self.height))
        except:
            self.image = None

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
        if self.hit_timer > 0:
            self.hit_timer -= 1

    def try_shoot(self, bullets):
        if self.shoot_cooldown == 0 and random.random() < self.shoot_chance:
            bullets.append(Bullet(self.x, self.y + self.height//2, ENEMY_BULLET_SPEED, RED))
            self.shoot_cooldown = random.randint(30, 90)

    def hit(self, damage=1):
        self.health -= damage
        self.hit_timer = 10
        if self.health <= 0:
            self.active = False
            return True, self.points
        return False, 0

    def draw(self, screen):
        if self.image:
            image_to_draw = self.image.copy()

            # Apply persistent damage tint (darkening and reddening)
            damage_ratio = (self.max_health - self.health) / self.max_health
            if damage_ratio > 0:
                r_tint = 255
                g_tint = int(255 * (1 - damage_ratio)) # Reduce green
                b_tint = int(255 * (1 - damage_ratio)) # Reduce blue
                image_to_draw.fill((r_tint, g_tint, b_tint), special_flags=pygame.BLEND_RGBA_MULT)

            # Apply temporary hit flash (whitening) on top of the damage tint
            if self.hit_timer > 0:
                image_to_draw.fill((200, 200, 200), special_flags=pygame.BLEND_RGBA_ADD)

            screen.blit(image_to_draw, (self.x - self.width//2, self.y - self.height//2))
        else:
            # Fallback for non-sprite enemies
            damage_ratio = (self.max_health - self.health) / self.max_health
            color = self.color
            if damage_ratio > 0:
                r, g, b = self.color
                damage_r = int(r + (255 - r) * damage_ratio)
                color = (damage_r, g, b)

            if self.hit_timer > 0:
                color = WHITE

            pygame.draw.rect(screen, color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)


class WaveManager:
    def __init__(self, sprite_folder):
        self.wave_number = 0
        self.sprite_folder = sprite_folder
        self.difficulty_multiplier = 1.0

    def spawn_wave(self, enemies):
        self.wave_number += 1
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1

        formations = [
            self._spawn_line_formation,
            self._spawn_v_formation,
            self._spawn_cluster_formation,
            self._spawn_snake_formation,
            self._spawn_double_line_formation,
        ]

        if self.wave_number > 2:
            formations.append(self._spawn_mixed_formation)
        if self.wave_number > 4:
            formations.append(self._spawn_random_formation)

        chosen_formation = random.choice(formations)
        chosen_formation(enemies)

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
            if 0 < x_right < SCREEN_WIDTH:
                enemies.append(Enemy(x_right, y, enemy_type, sprite_path))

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

    def _spawn_mixed_formation(self, enemies):
        if random.random() < 0.3 and self.wave_number > 2:
            sprite_path = os.path.join(self.sprite_folder, "extra.png")
            x = random.randint(100, SCREEN_WIDTH - 100)
            enemies.append(Enemy(x, -50, "extra", sprite_path))

        num_regular = random.randint(2, 4)
        for _ in range(num_regular):
            enemy_type = random.choice(["yellow", "green", "red"])
            sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
            x = random.randint(50, SCREEN_WIDTH - 50)
            y = random.randint(-100, -50)
            enemies.append(Enemy(x, y, enemy_type, sprite_path))

    def _spawn_snake_formation(self, enemies):
        enemy_type = random.choice(["yellow", "green"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(10 + self.wave_number, 20)
        for i in range(num_enemies):
            x = SCREEN_WIDTH // 2 + math.sin(i * 0.5) * 200
            y = -50 - i * 30
            enemies.append(Enemy(x, y, enemy_type, sprite_path))

    def _spawn_double_line_formation(self, enemies):
        enemy_type = random.choice(["green", "red"])
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")

        num_enemies = min(4 + self.wave_number // 2, 8)
        spacing = SCREEN_WIDTH // (num_enemies + 1)

        for i in range(num_enemies):
            x = spacing * (i + 1)
            y1 = -50
            y2 = -100
            enemies.append(Enemy(x, y1, enemy_type, sprite_path))
            enemies.append(Enemy(x, y2, enemy_type, sprite_path))

    def _spawn_random_formation(self, enemies):
        num_enemies = random.randint(5, 10 + self.wave_number)
        for _ in range(num_enemies):
            enemy_type = random.choice(["yellow", "green", "red", "extra"])
            sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
            x = random.randint(50, SCREEN_WIDTH - 50)
            y = random.randint(-200, -50)
            enemies.append(Enemy(x, y, enemy_type, sprite_path))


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
        self.powerups = []
        self.active_powerups = {}
        self.wave_manager = None

        self.load_powerup_icons()
        self.setup_menu()
        self.setup_sounds()
        self.setup_stars()

    def load_powerup_icons(self):
        self.powerup_icons = {}
        powerup_folder = os.path.join(self.sprite_folder, "powerups")
        powerup_types = ["shield", "homing", "laser", "multiplier"]
        for p_type in powerup_types:
            path = os.path.join(powerup_folder, f"{p_type}.png")
            if os.path.exists(path):
                self.powerup_icons[p_type] = pygame.image.load(path).convert_alpha()

    def setup_stars(self):
        self.stars = []
        for _ in range(50):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            speed = random.uniform(0.1, 1)
            self.stars.append([x, y, speed])

    def setup_sounds(self):
        self.sounds = {}
        sound_folder = os.path.join(os.path.dirname(__file__), "sounds")
        
        try:
            pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
        except pygame.error as e:
            print(f"Cannot initialize mixer: {e}")
            return

        sound_files = {
            'shoot': 'shoot.ogg',
            'enemy_death': 'enemy_death.wav',
            'player_hit': 'player_hit.mp3',
            'game_over': 'game_over.ogg'
        }

        for name, filename in sound_files.items():
            path = os.path.join(sound_folder, filename)
            if not os.path.exists(path):
                continue

            try:
                sound = pygame.mixer.Sound(path)
                sound.set_volume(0.8)
                self.sounds[name] = sound
            except pygame.error as e:
                print(f"Error loading sound {name}: {e}")

    def play_sound(self, sound_name):
        if self.sounds.get(sound_name):
            try:
                self.sounds[sound_name].play()
            except pygame.error as e:
                print(f"Error playing sound {sound_name}: {e}")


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
        self.update_stars()
        current_time = pygame.time.get_ticks()

        # Powerup states
        is_homing = 'homing' in self.active_powerups
        is_laser = 'laser' in self.active_powerups

        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.player.move(-1)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.player.move(1)
        if keys[pygame.K_SPACE] and not is_laser: # Disable normal shooting for laser
            if self.player.shoot(current_time, self.player_bullets):
                self.play_sound('shoot')

        self.player.update(current_time)

        # Homing bullets logic
        if is_homing:
            for bullet in self.player_bullets:
                # 1. Check if current target is still valid
                if bullet.target and (not bullet.target.active or bullet.target.y > self.player.y):
                    bullet.target = None

                # 2. If no target, find a new one
                if bullet.target is None:
                    valid_targets = [e for e in self.enemies if e.y < self.player.y]
                    closest_enemy = None
                    min_dist = float('inf')
                    for enemy in valid_targets:
                        dist = math.hypot(bullet.x - enemy.x, bullet.y - enemy.y)
                        if dist < min_dist:
                            min_dist = dist
                            closest_enemy = enemy
                    bullet.target = closest_enemy
                
                # 3. Steer bullet towards the target
                if bullet.target:
                    angle = math.atan2(bullet.target.y - bullet.y, bullet.target.x - bullet.x)
                    bullet_speed = 8 # Homing bullets are slightly slower
                    bullet.x += math.cos(angle) * bullet_speed
                    bullet.y += math.sin(angle) * bullet_speed
                    # Normal update is skipped for homing bullets, we manually check bounds
                    if bullet.y < -20 or bullet.y > SCREEN_HEIGHT + 20:
                         bullet.active = False
                    continue # Skip normal update call

        # Laser beam logic
        if is_laser and keys[pygame.K_SPACE]:
            laser_rect = pygame.Rect(self.player.x - 4, 0, 8, self.player.y)
            for enemy in self.enemies[:]:
                if laser_rect.colliderect(enemy.get_rect()):
                    enemy.active = False
                    score_multiplier = 2 if 'multiplier' in self.active_powerups else 1
                    self.player.score += enemy.points * score_multiplier
                    self.play_sound('enemy_death')
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                    self.spawn_powerup(enemy.x, enemy.y)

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
            shockwave.update()
            if not shockwave.is_alive():
                self.shockwaves.remove(shockwave)
        
        self.update_powerups()
        self.check_collisions(current_time)

        # Wave progression logic
        if len(self.enemies) == 0:
            self.wave_manager.spawn_wave(self.enemies)

        if self.player.lives <= 0:
            self.state = "game_over"
            self.setup_game_over_menu()
            self.play_sound('game_over')

    def update_stars(self):
        for star in self.stars:
            star[1] += star[2]
            if star[1] > SCREEN_HEIGHT:
                star[1] = 0
                star[0] = random.randint(0, SCREEN_WIDTH)

    def update_powerups(self):
        current_time = pygame.time.get_ticks()
        player_rect = self.player.get_rect()

        # Update dropping powerups
        for powerup in self.powerups[:]:
            powerup.update()
            if not powerup.active:
                self.powerups.remove(powerup)
            elif player_rect.colliderect(powerup.get_rect()):
                self.activate_powerup(powerup.type, current_time)
                self.powerups.remove(powerup)

        # Update active powerups
        for p_type, end_time in list(self.active_powerups.items()):
            if current_time > end_time:
                del self.active_powerups[p_type]

    def activate_powerup(self, p_type, current_time):
        duration = random.randint(5000, 7000) # 5-7 seconds
        
        # Handle mutual exclusivity
        if p_type == 'homing':
            self.active_powerups.pop('laser', None)
        elif p_type == 'laser':
            self.active_powerups.pop('homing', None)
            
        self.active_powerups[p_type] = current_time + duration

    def check_collisions(self, current_time):
        player_rect = self.player.get_rect()

        # Shield invulnerability to bullets
        is_shielded = 'shield' in self.active_powerups

        for bullet in self.enemy_bullets[:]:
            if player_rect.colliderect(bullet.get_rect()):
                if not is_shielded and self.player.hit(current_time):
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                bullet.active = False # Bullet disappears even if shielded

        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            if player_rect.colliderect(enemy_rect):
                if is_shielded:
                    # Shield kills enemy on contact
                    enemy.active = False
                    self.player.score += enemy.points
                    self.play_sound('enemy_death')
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
                    self.spawn_powerup(enemy.x, enemy.y)
                elif not self.player.is_invulnerable(current_time):
                    # Normal collision
                    if self.player.hit(current_time):
                        self.play_sound('player_hit')
                        self.create_explosion(self.player.x, self.player.y, GREEN)
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)

            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    
                    # Score multiplier logic
                    score_multiplier = 2 if 'multiplier' in self.active_powerups else 1
                    
                    killed, points = enemy.hit(bullet.damage)
                    bullet.active = False

                    if killed:
                        self.player.score += points * score_multiplier
                        self.play_sound('enemy_death')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)
                        self.spawn_powerup(enemy.x, enemy.y)
                    break

    def create_explosion(self, x, y, color):
        for _ in range(random.randint(30, 50)):
            self.particles.append(Particle(x, y, color))
        self.shockwaves.append(Shockwave(x, y, color))

    def spawn_powerup(self, x, y):
        # 20% chance to drop a powerup
        if random.random() < 0.20:
            powerup_type = random.choice(["shield", "homing", "laser", "multiplier"])
            self.powerups.append(Powerup(x, y, powerup_type, self.powerup_icons))

    def draw_game(self):
        self.screen.fill(BLACK)

        for x, y, speed in self.stars:
            pygame.draw.circle(self.screen, WHITE, (int(x), int(y)), 1)

        current_time = pygame.time.get_ticks()
        self.player.draw(self.screen, current_time)

        # Draw shield effect
        if 'shield' in self.active_powerups:
            pulse = abs(math.sin(current_time / 200)) # Pulsing effect
            radius = self.player.width // 2 + 10 + pulse * 5
            shield_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(shield_surface, (100, 150, 255, 100), (radius, radius), radius)
            pygame.draw.circle(shield_surface, (200, 220, 255, 150), (radius, radius), radius, 3)
            self.screen.blit(shield_surface, self.player.get_rect().center - pygame.math.Vector2(radius, radius))

        # Draw laser beam
        if 'laser' in self.active_powerups and pygame.key.get_pressed()[pygame.K_SPACE]:
            start_pos = (self.player.x, self.player.y)
            end_pos = (self.player.x, 0)
            pygame.draw.line(self.screen, (255, 80, 80), start_pos, end_pos, 8)
            pygame.draw.line(self.screen, (255, 180, 180), start_pos, end_pos, 4)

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

        for powerup in self.powerups:
            powerup.draw(self.screen)
        
        self.draw_powerup_ui()

        score_text = self.font_small.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        lives_text = self.font_small.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (10, 50))

        wave_text = self.font_small.render(f"Wave: {self.wave_manager.wave_number}", True, WHITE)
        self.screen.blit(wave_text, (SCREEN_WIDTH - 150, 10))

    def draw_powerup_ui(self):
        current_time = pygame.time.get_ticks()
        x_offset = 10
        for p_type, end_time in self.active_powerups.items():
            icon = self.powerup_icons.get(p_type)
            if icon:
                # Draw icon
                icon_rect = icon.get_rect(bottomleft=(x_offset, SCREEN_HEIGHT - 10))
                self.screen.blit(icon, icon_rect)

                # Draw timer circle
                remaining_time = end_time - current_time
                duration = 7000 # Max duration
                if remaining_time > 0:
                    angle = (remaining_time / duration) * 2 * math.pi
                    pygame.draw.arc(self.screen, WHITE, icon_rect, math.pi / 2, math.pi / 2 + angle, 2)
                
                x_offset += icon.get_width() + 10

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
