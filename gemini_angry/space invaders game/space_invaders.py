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


class Powerup:
    def __init__(self, x, y, powerup_type):
        self.x = x
        self.y = y
        self.type = powerup_type
        self.speed = 2
        self.size = 25 # Increased size for better visibility
        self.active = True
        self.image = self._create_icon()
        self.collectible_delay = 30 # Grace period in frames (0.5s)

    def _create_icon(self):
        size = self.size * 2
        icon_surface = pygame.Surface((size, size), pygame.SRCALPHA)
        
        if self.type == "shield":
            # Glossy, bubble-like shield
            center = (self.size, self.size)
            # Base color
            pygame.draw.circle(icon_surface, (0, 100, 255, 100), center, self.size)
            # Outer ring
            pygame.draw.circle(icon_surface, (150, 200, 255, 200), center, self.size, 3)
            # Inner highlight
            pygame.draw.circle(icon_surface, (200, 220, 255, 150), (center[0] - 5, center[1] - 5), self.size - 12)
            # Small glare spot
            pygame.draw.circle(icon_surface, WHITE, (center[0] + 8, center[1] - 8), 4)

        elif self.type == "homing":
            # Stylized seeking missile/arrowhead
            pts = [(self.size, 5), (10, self.size + 10), (self.size, self.size - 5), (size - 10, self.size + 10)]
            pygame.draw.polygon(icon_surface, (0, 255, 100), pts)
            pygame.draw.polygon(icon_surface, WHITE, pts, 2)
            # "Exhaust" trails
            pygame.draw.line(icon_surface, (150, 255, 200, 150), (10, size - 5), (self.size - 5, self.size + 5), 3)
            pygame.draw.line(icon_surface, (150, 255, 200, 150), (size - 10, size - 5), (self.size + 5, self.size + 5), 3)

        elif self.type == "laser":
            # Energy beam icon
            beam_rect = pygame.Rect(self.size - 5, 5, 10, size - 10)
            pygame.draw.rect(icon_surface, (255, 0, 150), beam_rect)
            pygame.draw.rect(icon_surface, WHITE, beam_rect, 2)
            # Energy crackle effect
            pygame.draw.circle(icon_surface, (255, 150, 255), (self.size, self.size), self.size - 5, 2)
            pygame.draw.line(icon_surface, WHITE, (self.size - 10, 10), (self.size + 10, size - 10), 2)
        
        elif self.type == "score_x2":
            # Bold "2X" with a starburst background
            center = (self.size, self.size)
            font = pygame.font.Font(None, 40)
            font.set_bold(True)
            text = font.render("2X", True, WHITE)
            # Background star
            for i in range(8):
                angle = i * (math.pi / 4)
                x1 = center[0] + math.cos(angle) * (self.size - 2)
                y1 = center[1] + math.sin(angle) * (self.size - 2)
                x2 = center[0] + math.cos(angle) * (self.size - 10)
                y2 = center[1] + math.sin(angle) * (self.size - 10)
                pygame.draw.line(icon_surface, (255, 255, 0), (x1,y1), (x2,y2), 4)
            pygame.draw.circle(icon_surface, (255, 200, 0), center, self.size - 8)
            text_rect = text.get_rect(center=center)
            icon_surface.blit(text, text_rect)

        return icon_surface

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT + self.size:
            self.active = False
        if self.collectible_delay > 0:
            self.collectible_delay -= 1

    def draw(self, screen):
        screen.blit(self.image, (self.x - self.size, self.y - self.size))
    
    def get_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)



class Star:
    def __init__(self, x, y, speed):
        self.x = x
        self.y = y
        self.speed = speed

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)

    def draw(self, screen):
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), 1)


class Explosion(pygame.sprite.Sprite):
    def __init__(self, x, y, sprite_sheet, frame_width, frame_height):
        super().__init__()
        self.frames = []
        for i in range(sprite_sheet.get_width() // frame_width):
            frame = sprite_sheet.subsurface(pygame.Rect(i * frame_width, 0, frame_width, frame_height))
            self.frames.append(frame)
        
        self.frame_index = 0
        self.image = self.frames[self.frame_index]
        self.rect = self.image.get_rect(center=(x, y))
        self.animation_speed = 4
        self.frame_timer = 0
        self.active = True

    def update(self):
        self.frame_timer += 1
        if self.frame_timer >= self.animation_speed:
            self.frame_timer = 0
            self.frame_index += 1
            if self.frame_index >= len(self.frames):
                self.active = False
            else:
                self.image = self.frames[self.frame_index]

    def draw(self, screen):
        screen.blit(self.image, self.rect)


class Particle:
    def __init__(self, x, y, color, angle, speed):
        self.x = x
        self.y = y
        self.color = color
        self.angle = angle
        self.speed = speed
        self.lifetime = random.randint(30, 60)
        self.age = 0
        self.size = random.randint(3, 6)

    def update(self):
        self.x += math.cos(self.angle) * self.speed
        self.y += math.sin(self.angle) * self.speed
        self.speed *= 0.96 # Decelerate
        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        alpha = 1 - (self.age / self.lifetime)
        size = int(self.size * alpha)
        if size > 0:
            # Create a temporary surface to handle alpha transparency
            temp_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
            pygame.draw.circle(temp_surface, (*self.color, int(alpha * 255)), (size, size), size)
            screen.blit(temp_surface, (int(self.x) - size, int(self.y) - size))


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


class HomingBullet(Bullet):
    def __init__(self, x, y, speed, color, enemies, damage=1):
        super().__init__(x, y, speed, color, damage)
        self.enemies = enemies
        self.target = None
        self.turn_speed = 5

    def find_target(self):
        if not self.target or not self.target.active:
            self.target = None
            closest_dist = float('inf')
            for enemy in self.enemies:
                dist = math.hypot(self.x - enemy.x, self.y - enemy.y)
                if dist < closest_dist:
                    closest_dist = dist
                    self.target = enemy

    def update(self):
        self.find_target()
        if self.target:
            target_angle = math.atan2(self.target.y - self.y, self.target.x - self.x)
            # Move towards the target. The speed is maintained.
            self.x += math.cos(target_angle) * abs(self.speed)
            self.y += math.sin(target_angle) * abs(self.speed)
        else:
            # If no target, move straight up.
            self.y += self.speed
        
        if self.y < -20 or self.y > SCREEN_HEIGHT + 20:
            self.active = False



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
        self.powerup_active = {
            "shield": False,
            "homing": False,
            "laser": False,
            "score_x2": False
        }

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

    def shoot(self, current_time, bullets, game):
        if current_time - self.last_shot > PLAYER_SHOOT_COOLDOWN and not self.powerup_active["laser"]:
            if self.powerup_active["homing"]:
                bullets.append(HomingBullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, (0, 255, 100), game.enemies))
            else:
                bullets.append(Bullet(self.x, self.y - self.height//2, -PLAYER_BULLET_SPEED, YELLOW))
            self.last_shot = current_time
            return True
        return False

    def hit(self, current_time):
        if current_time > self.invulnerable_time and not self.powerup_active["shield"]:
            self.lives -= 1
            self.invulnerable_time = current_time + self.invulnerable_duration
            return True
        return False

    def is_invulnerable(self, current_time):
        return current_time < self.invulnerable_time

    def update(self, current_time):
        pass

    def draw(self, screen, current_time):
        if self.powerup_active["shield"]:
            # Create a temporary surface for the shield to handle alpha transparency correctly
            shield_surf = pygame.Surface((self.width + 20, self.height + 20), pygame.SRCALPHA)
            pygame.draw.circle(shield_surf, (0, 150, 255, 100), (self.width // 2 + 10, self.height // 2 + 10), self.width // 2 + 10)
            pygame.draw.circle(shield_surf, WHITE, (self.width // 2 + 10, self.height // 2 + 10), self.width // 2 + 10, 2)
            screen.blit(shield_surf, (self.x - self.width//2 - 10, self.y - self.height//2 - 10))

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
        self.max_health = 1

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
        else: # Extra
            self.health = 5
            self.speed = 0.8
            self.points = 50
            self.color = (255, 0, 255)
            self.shoot_chance = 0.001
            self.width = 50
            self.height = 50
        
        self.max_health = self.health

        try:
            self.original_image = pygame.image.load(sprite_path).convert_alpha()
            self.original_image = pygame.transform.scale(self.original_image, (self.width, self.height))
            self.image = self.original_image.copy()
        except:
            self.original_image = None
            self.image = None

        self.movement_offset = random.uniform(0, math.pi * 2)
        self.original_x = x
        
        # Determine initial direction for side-entry waves
        if self.x < 0:
            self.vx = self.speed
        elif self.x > SCREEN_WIDTH:
            self.vx = -self.speed
        else:
            self.vx = 0
        self.vy = self.speed

    def update(self, time_factor):
        # Handle side-entry movement
        if self.vx != 0:
            self.x += self.vx * time_factor
            # Stop horizontal movement once on screen
            if 0 < self.x < SCREEN_WIDTH:
                self.vx = 0
                self.original_x = self.x # Lock in the new original_x for patterns
        
        self.y += self.vy * time_factor

        if self.enemy_type == "yellow":
            self.x = self.original_x + math.sin(self.y / 30 + self.movement_offset) * 50
        elif self.enemy_type == "extra":
            self.x = self.original_x + math.sin(self.y / 20 + self.movement_offset) * 80

        # Clamp to screen bounds horizontally after pattern movement
        if self.vx == 0:
             self.x = max(self.width//2, min(SCREEN_WIDTH - self.width//2, self.x))

        if self.y > SCREEN_HEIGHT + self.height:
            self.active = False

        self.shoot_cooldown = max(0, self.shoot_cooldown - 1)
        self.hit_timer = max(0, self.hit_timer - 1)

    def try_shoot(self, bullets):
        if self.shoot_cooldown == 0 and random.random() < self.shoot_chance:
            bullets.append(Bullet(self.x, self.y + self.height//2, ENEMY_BULLET_SPEED, RED))
            self.shoot_cooldown = random.randint(30, 90)

    def hit(self, damage=1):
        self.health -= damage
        if self.health <= 0:
            self.active = False
            return True, self.points
        
        # Apply a high-contrast, permanent damage visualization
        if self.original_image:
            self.image = self.original_image.copy()
            hits_taken = self.max_health - self.health
            
            # 1. Darken the sprite significantly with each hit.
            # The more hits, the darker it gets.
            darken_level = max(50, 255 - hits_taken * 85)
            self.image.fill((darken_level, darken_level, darken_level), special_flags=pygame.BLEND_RGB_MULT)
            
            # 2. Add a color tint that's not red (e.g., a cool blue/purple) to show "unnatural" damage.
            # This will be more visible on red enemies.
            tint_strength = hits_taken * 60
            self.image.fill((tint_strength, 0, tint_strength), special_flags=pygame.BLEND_RGB_ADD)

        return False, 0

    def draw(self, screen):
        if self.image:
            screen.blit(self.image, (self.x - self.width//2, self.y - self.height//2))
        else:
            # Fallback for non-sprite enemies - darken based on health
            health_percent = self.health / self.max_health
            # Clamp health_percent to prevent color from becoming black until last hit
            health_percent = max(0.2, health_percent) 
            r = int(self.color[0] * health_percent)
            g = int(self.color[1] * health_percent)
            b = int(self.color[2] * health_percent)
            current_color = (r, g, b)
            pygame.draw.rect(screen, current_color, (self.x - self.width//2, self.y - self.height//2, self.width, self.height))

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
        self.wave_patterns = self._generate_wave_patterns()
        self.current_wave_pattern = []

    def _generate_wave_patterns(self):
        patterns = []
        
        # 1. Simple horizontal line
        patterns.append([("yellow", x, -50) for x in range(100, SCREEN_WIDTH - 100, 60)])

        # 2. V-formation of green enemies
        patterns.append([("green", SCREEN_WIDTH // 2 - i * 50, -50 - i * 40) for i in range(5)] +
                        [("green", SCREEN_WIDTH // 2 + i * 50, -50 - i * 40) for i in range(1, 5)])

        # 3. Dense cluster of reds
        patterns.append([("red", SCREEN_WIDTH // 2 + random.randint(-150, 150), -50 + random.randint(-50, 50)) for _ in range(5)])

        # 4. Mixed fast wave
        patterns.append([("yellow", random.randint(50, SCREEN_WIDTH - 50), random.randint(-150, -50)) for _ in range(4)] +
                        [("green", random.randint(100, SCREEN_WIDTH - 100), random.randint(-100, -50)) for _ in range(3)])
        
        # 5. Extra enemy with escort
        patterns.append([("extra", SCREEN_WIDTH // 2, -100)] +
                        [("green", SCREEN_WIDTH // 2 - 100, -60), ("green", SCREEN_WIDTH // 2 + 100, -60)])
        
        # 6. Columns from the top
        patterns.append([("yellow", 100, -50 - i * 50) for i in range(4)] +
                        [("yellow", SCREEN_WIDTH - 100, -50 - i * 50) for i in range(4)])

        # 7. Diagonal entry from left
        patterns.append([("green", 50 + i * 60, -50 - i * 30) for i in range(6)])

        # 8. Diagonal entry from right
        patterns.append([("green", SCREEN_WIDTH - 50 - i * 60, -50 - i * 30) for i in range(6)])

        # 9. Criss-cross pattern
        patterns.append([("yellow", 100 + i * 80, -50 - i * 40) for i in range(4)] +
                        [("yellow", SCREEN_WIDTH - 100 - i * 80, -50 - i * 40) for i in range(4)])

        # 10. Slow but tough wall of reds
        patterns.append([("red", x, -60) for x in range(150, SCREEN_WIDTH - 150, 80)])

        # 11. Fast swarm of yellows
        patterns.append([("yellow", random.randint(50, SCREEN_WIDTH-50), -50 - i * 20) for i in range(10)])

        # 12. Mixed side-entry wave
        patterns.append([("green", -50, 100 + i * 50) for i in range(3)] +
                        [("green", SCREEN_WIDTH + 50, 100 + i * 50) for i in range(3)])

        # 13. A single, powerful 'extra' enemy
        patterns.append([("extra", SCREEN_WIDTH // 2, -100)])

        return patterns

    def start_next_wave(self):
        self.wave_number += 1
        self.wave_active = True
        self.spawn_timer = 0
        self.difficulty_multiplier = 1 + (self.wave_number - 1) * 0.1
        self.current_wave_pattern = random.choice(self.wave_patterns).copy()

    def spawn_enemy(self, enemies):
        if not self.wave_active or not self.current_wave_pattern:
            self.wave_active = False
            return

        self.spawn_timer -= 1
        if self.spawn_timer > 0:
            return
        
        enemy_type, x, y = self.current_wave_pattern.pop(0)
        sprite_path = os.path.join(self.sprite_folder, f"{enemy_type}.png")
        enemies.append(Enemy(x, y, enemy_type, sprite_path))
        self.enemies_spawned += 1

        if not self.current_wave_pattern:
            self.wave_active = False
        
        base_delay = 40
        self.spawn_timer = max(15, int(base_delay / self.difficulty_multiplier))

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
        self.explosions = pygame.sprite.Group()
        self.stars = []
        self.powerups = []
        self.active_powerups = {} # Tracks active powerup type and end time
        self.active_powerups_total_duration = {}

        self.setup_menu()
        self.setup_sounds()
        self.setup_stars()

    def setup_stars(self):
        for _ in range(100):
            self.stars.append(Star(
                random.randint(0, SCREEN_WIDTH),
                random.randint(0, SCREEN_HEIGHT),
                random.uniform(0.1, 0.5)
            ))

    def setup_sounds(self):
        self.sounds = {
            'shoot': None,
            'enemy_death': None,
            'player_hit': None,
            'game_over': None
        }

        pygame.mixer.init(frequency=22050, size=-16, channels=8, buffer=512)

        # Laser Shot: Punchy, high-freq square wave with fast pitch and volume decay
        shoot_sound = self.generate_sound(880, 440, duration=0.12, waveform='square', volume_start=0.2)
        self.sounds['shoot'] = shoot_sound

        # Explosion: White noise with a sharp attack and decay
        expl_sound = self.generate_sound(1, 1, duration=0.5, waveform='noise', volume_start=0.4)
        self.sounds['enemy_death'] = expl_sound

        # Player Hit: Jarring, fast downward slide with a sawtooth wave
        hit_sound = self.generate_sound(500, 100, duration=0.3, waveform='sawtooth', volume_start=0.5)
        self.sounds['player_hit'] = hit_sound

        # Game Over: Slow, low-pitched sine wave slide
        game_over_sound = self.generate_sound(200, 50, duration=1.0, waveform='sine', volume_start=0.4)
        self.sounds['game_over'] = game_over_sound

    def generate_sound(self,
                     freq_start,
                     freq_end=None,
                     duration=0.1,
                     waveform='sine',
                     volume_start=0.3,
                     volume_end=0.0,
                     sample_rate=22050):
        if freq_end is None:
            freq_end = freq_start
        
        num_samples = int(sample_rate * duration)
        samples = bytearray(num_samples * 2)
        
        phase = 0.0
        for i in range(num_samples):
            time_percent = float(i) / num_samples
            
            current_freq = freq_start + (freq_end - freq_start) * time_percent
            volume = volume_start + (volume_end - volume_start) * time_percent
            
            value = 0
            if waveform == 'noise':
                value = random.uniform(-1, 1)
            else:
                if waveform == 'square':
                    value = 1 if math.sin(phase) > 0 else -1
                elif waveform == 'sawtooth':
                    value = (phase / math.pi) - 1.0 # Creates a ramp from -1 to 1
                else: # Default to sine
                    value = math.sin(phase)

                phase += 2 * math.pi * current_freq / sample_rate
                if phase >= 2 * math.pi:
                    phase -= 2 * math.pi
                
            amplitude = int(value * 32767 * volume)
            amplitude = max(-32768, min(32767, amplitude))

            # Pack as 16-bit signed little-endian
            samples[i*2] = amplitude & 0xFF
            samples[i*2+1] = (amplitude >> 8) & 0xFF
                
        return pygame.mixer.Sound(buffer=samples)

    def play_sound(self, sound_name):
        if self.sounds.get(sound_name):
            self.sounds[sound_name].play()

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
            if self.player.shoot(current_time, self.player_bullets, self):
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

        # Laser Beam Logic
        if self.player.powerup_active["laser"]:
            laser_rect = pygame.Rect(self.player.x - 10, 0, 20, self.player.y)
            for enemy in self.enemies[:]:
                if enemy.get_rect().colliderect(laser_rect):
                    # Laser deals continuous damage, so we call hit() repeatedly.
                    # To make it effective, we'll just kill the enemy.
                    score_earned = enemy.points
                    if self.player.powerup_active["score_x2"]:
                        score_earned *= 2
                    self.player.score += score_earned
                    enemy.active = False
                    self.play_sound("enemy_death")
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
        
        # Update and check powerups
        for powerup in self.powerups[:]:
            powerup.update()
            if not powerup.active:
                self.powerups.remove(powerup)
        
        # Update active powerup timers
        for powerup_type, end_time in list(self.active_powerups.items()):
            if current_time > end_time:
                self.deactivate_powerup(powerup_type)
                del self.active_powerups[powerup_type]

        self.check_collisions(current_time)

        if self.wave_manager.wave_active:
            self.wave_manager.spawn_enemy(self.enemies)
        elif len(self.enemies) == 0:
            self.wave_manager.start_next_wave()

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

        for powerup in self.powerups[:]:
            if powerup.collectible_delay == 0 and player_rect.colliderect(powerup.get_rect()):
                self.activate_powerup(powerup.type)
                powerup.active = False # Will be removed in the main loop update

        for enemy in self.enemies[:]:
            enemy_rect = enemy.get_rect()

            if not self.player.is_invulnerable(current_time) and player_rect.colliderect(enemy_rect):
                if self.player.hit(current_time):
                    self.play_sound('player_hit')
                    self.create_explosion(self.player.x, self.player.y, GREEN)
                    enemy.active = False
                    self.create_explosion(enemy.x, enemy.y, enemy.color)
            
            # Shield collision with enemy
            if self.player.powerup_active["shield"] and player_rect.colliderect(enemy_rect):
                score_earned = enemy.points
                if self.player.powerup_active["score_x2"]:
                    score_earned *= 2
                self.player.score += score_earned
                self.play_sound("enemy_death")
                self.create_explosion(enemy.x, enemy.y, enemy.color)
                enemy.active = False
            
            for bullet in self.player_bullets[:]:
                if enemy_rect.colliderect(bullet.get_rect()):
                    killed, points = enemy.hit(bullet.damage)
                    bullet.active = False
            
                    if killed:
                        score_earned = points
                        if self.player.powerup_active["score_x2"]:
                            score_earned *= 2
                        self.player.score += score_earned
                        self.play_sound('enemy_death')
                        self.create_explosion(enemy.x, enemy.y, enemy.color)
                        self.spawn_powerup(enemy.x, enemy.y)
                        break
        
    def deactivate_powerup(self, powerup_type):
        if powerup_type in self.player.powerup_active:
            self.player.powerup_active[powerup_type] = False

    def activate_powerup(self, powerup_type):
        duration = random.randint(5000, 7000) # 5-7 seconds in milliseconds
        current_time = pygame.time.get_ticks()
        self.active_powerups[powerup_type] = current_time + duration
        self.active_powerups_total_duration[powerup_type] = duration
        self.player.powerup_active[powerup_type] = True

        # Handle mutually exclusive powerups
        if powerup_type == "homing":
            if "laser" in self.active_powerups:
                self.deactivate_powerup("laser")
                del self.active_powerups["laser"]
        elif powerup_type == "laser":
            if "homing" in self.active_powerups:
                self.deactivate_powerup("homing")
                del self.active_powerups["homing"]

    def spawn_powerup(self, x, y):
        if random.random() < 0.60: # 60% chance to spawn a powerup
            powerup_type = random.choice(["shield", "homing", "laser", "score_x2"])
            self.powerups.append(Powerup(x, y, powerup_type))

    def create_explosion(self, x, y, color):
        num_particles = 30
        for i in range(num_particles):
            angle = (i / num_particles) * 2 * math.pi
            speed = random.uniform(2, 5)
            self.particles.append(Particle(x, y, color, angle, speed))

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

        # Draw Laser
        if self.player.powerup_active["laser"]:
            laser_surf = pygame.Surface((24, self.player.y), pygame.SRCALPHA)
            pygame.draw.rect(laser_surf, (255, 0, 150, 150), (2, 0, 20, self.player.y))
            pygame.draw.rect(laser_surf, WHITE, (0, 0, 24, self.player.y), 2, border_radius=4)
            self.screen.blit(laser_surf, (self.player.x - 12, 0))

        score_text = self.font_small.render(f"Score: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))

        lives_text = self.font_small.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(lives_text, (10, 50))

        wave_text = self.font_small.render(f"Wave: {self.wave_manager.wave_number}", True, WHITE)
        self.screen.blit(wave_text, (SCREEN_WIDTH - 150, 10))

        # Draw Active Powerups UI
        x_offset = 10
        y_offset = 90 # Positioned below lives
        current_time = pygame.time.get_ticks()

        for powerup_type, end_time in self.active_powerups.items():
            remaining_duration = end_time - current_time
            if remaining_duration <= 0:
                continue

            total_duration = self.active_powerups_total_duration[powerup_type]
            time_percent = remaining_duration / total_duration

            # Create a base surface for the icon and timer
            ui_surface = pygame.Surface((50, 50), pygame.SRCALPHA)
            
            # Get the icon
            icon_surf = Powerup(0, 0, powerup_type).image
            icon_surf = pygame.transform.scale(icon_surf, (40, 40))
            ui_surface.blit(icon_surf, (5, 5))

            # Draw the circular timer
            timer_rect = pygame.Rect(0, 0, 50, 50)
            # The angle needs to go from 0 to 2*PI. It starts at the 3 o'clock position and goes clockwise.
            # We add PI/2 to start it at 12 o'clock.
            start_angle = math.pi / 2
            end_angle = start_angle + (time_percent * 2 * math.pi)
            pygame.draw.arc(ui_surface, WHITE, timer_rect, start_angle, end_angle, 3)

            self.screen.blit(ui_surface, (x_offset, y_offset))
            y_offset += 60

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
