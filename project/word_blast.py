import pygame
import random
import sys
import math
import os
import json

WIDTH, HEIGHT = 600, 750
FPS = 60
WORD_SPAWN_INTERVAL = 1850
WORDS_LIST = [
    "python","code","keyboard","blast","game","word","type","speed",
    "cannon","mania","ball","shoot","target","enemy","fire","score",
    "player","level","fast","hit","book","java"
]
BASE_SPEED = 1.0
SPEED_INCREMENT = 0.04
HIGHSCORE_FILE = "highscores.json"
MISSES_ALLOWED = 3

WHITE = (255,255,255)
BLACK = (0,0,0)
RED = (220,20,60)
YELLOW = (255,255,0)
GREEN = (34,139,34)
BLUE = (30,144,255)
GRAY = (100,100,100)
DARK_GRAY = (50,50,50)

# --- GAME STATES ---
STATE_MENU = 0
STATE_PLAYING = 1
STATE_PAUSED = 2
STATE_GAME_OVER = 3
STATE_HIGHSCORES = 4

pygame.init()
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Word Blast Mania")
clock = pygame.time.Clock()

FONT_SMALL = pygame.font.SysFont("Comic Sans MS", 25)
FONT_LARGE = pygame.font.SysFont("Comic Sans MS", 32, bold=True)
FONT_TITLE = pygame.font.SysFont("Comic Sans MS", 48, bold=True)

def load_scaled(path, size, fallback_color):
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.smoothscale(img, size)
    except:
        surf = pygame.Surface(size)
        surf.fill(fallback_color)
        return surf

BG_MENU = load_scaled("6960fc65b1a01c2af70c76acea9ae2d2.jpg", (WIDTH, HEIGHT), (30, 30, 80))
BG_GAME = load_scaled("background23.jpg", (WIDTH, HEIGHT), (20, 30, 50))
BG_EXIT = load_scaled("fd81ed20a855a5c42dbaddc74c5bafac.jpg", (WIDTH, HEIGHT), (60, 20, 30))

try:
    TANK_IMAGE = load_scaled("tank.png", (100, 100), DARK_GRAY)
except:
    TANK_IMAGE = pygame.Surface((105,105), pygame.SRCALPHA)
    

try:
    SHOOT_SOUND = pygame.mixer.Sound("shoot.wav")
    EXPLODE_SOUND = pygame.mixer.Sound("explode.wav")
    pygame.mixer.music.load("music.wav")
    pygame.mixer.music.set_volume(0.2)
except:
    SHOOT_SOUND = EXPLODE_SOUND = None

def draw_text_center(surface, text, font, color, y, scale=1.0, alpha=255,
                     outline_color=None, outline_width=2, x_offset=0,
                     highlight=False, highlight_color=(255, 255, 0, 120), padding=10):
    # Render text
    text_surf = font.render(text, True, color)
    if scale != 1.0:
        text_surf = pygame.transform.rotozoom(text_surf, 0, scale)
    if alpha < 255:
        text_surf.set_alpha(alpha)

    x = (WIDTH - text_surf.get_width()) // 2 + x_offset
    rect = text_surf.get_rect(topleft=(x, y))

    # Draw highlight
    if highlight:
        glow_surf = pygame.Surface((rect.width + padding*2, rect.height + padding*2), pygame.SRCALPHA)
        pygame.draw.rect(glow_surf, highlight_color, glow_surf.get_rect(), border_radius=15)
        surface.blit(glow_surf, (rect.x - padding, rect.y - padding))

    # Draw outline
    if outline_color:
        for dx in [-outline_width, 0, outline_width]:
            for dy in [-outline_width, 0, outline_width]:
                if dx != 0 or dy != 0:
                    outline = font.render(text, True, outline_color)
                    if scale != 1.0:
                        outline = pygame.transform.rotozoom(outline, 0, scale)
                    if alpha < 255:
                        outline.set_alpha(alpha)
                    surface.blit(outline, (x + dx, y + dy))

    # Draw actual text
    surface.blit(text_surf, (x, y))


def load_highscores():
    if os.path.exists(HIGHSCORE_FILE):
        with open(HIGHSCORE_FILE, "r") as f:
            return json.load(f)
    return []

def save_highscores(scores):
    with open(HIGHSCORE_FILE, "w") as f:
        json.dump(scores[:10], f)

def add_highscore(score):
    scores = load_highscores()
    scores.append({"name": "Player", "score": score})
    scores.sort(key=lambda x: x["score"], reverse=True)
    save_highscores(scores)

def distance_sq(a,b,c,d):
    return (a-c)**2 + (b-d)**2

def fade_transition(screen, from_surface, to_surface, duration=0.7):
    clock = pygame.time.Clock()
    steps = int(duration * FPS)
    for alpha in range(0, 256, max(1, 255 // steps)):
        screen.blit(from_surface, (0, 0))
        overlay = to_surface.copy()
        overlay.set_alpha(alpha)
        screen.blit(overlay, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)

def get_surface_for_state(state, bg_menu, bg_game, bg_exit):
    if state == STATE_MENU or state == STATE_HIGHSCORES:
        return bg_menu
    elif state == STATE_PLAYING or state == STATE_PAUSED:
        return bg_game
    elif state == STATE_GAME_OVER:
        return bg_exit
    return bg_menu

# --- PARTICLE EXPLOSION EFFECT ---
class Particle:
    def __init__(self, x, y):
        angle = random.uniform(0, 2*math.pi)
        speed = random.uniform(90, 220)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.x = x
        self.y = y
        self.radius = random.randint(4, 7)
        self.life = random.uniform(0.35, 0.55)
        self.elapsed = 0
        self.color = random.choice([(255,220,80), (255,180,40), (255,255,180), (255,120,0), (255,255,255)])

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.95
        self.vy *= 0.95
        self.elapsed += dt

    def draw(self, screen):
        fade = max(0, 1 - self.elapsed/self.life)
        color = (
            int(self.color[0] * fade + 40 * (1-fade)),
            int(self.color[1] * fade + 40 * (1-fade)),
            int(self.color[2] * fade + 40 * (1-fade))
        )
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), max(1, int(self.radius * fade)))

    def is_alive(self):
        return self.elapsed < self.life

class ExplosionEffect:
    def __init__(self, x, y, n=28):
        self.particles = [Particle(x, y) for _ in range(n)]
    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.is_alive()]
    def draw(self, screen):
        for p in self.particles:
            p.draw(screen)
    def is_finished(self):
        return len(self.particles) == 0

class Word:
    def __init__(self, text, x, y, speed, target_x, target_y, font=FONT_LARGE, color=WHITE, outline_color=BLACK, outline_width=3):
        self.text = text
        self.x = x
        self.y = y
        self.speed = speed
        self.color = color
        self.font = font
        self.outline_color = outline_color
        self.outline_width = outline_width
        self.surface = font.render(text, True, color)
        self.rect = self.surface.get_rect(topleft=(x, y))
        self.pop_anim = 0
        dx = target_x - x
        dy = target_y - y
        dist = math.hypot(dx, dy)
        self.dir_x = dx / dist
        self.dir_y = dy / dist

    def update(self, dt):
        if self.pop_anim > 0:
            self.pop_anim += dt*8
            if self.pop_anim > 1.5:
                self.pop_anim = 0
        else:
            self.x += self.dir_x * self.speed * dt * 60
            self.y += self.dir_y * self.speed * dt * 60
            self.rect.x = self.x
            self.rect.y = self.y

    def draw(self, screen, highlight=False):
        if self.pop_anim > 0:
            scale = 1 + 1.5*self.pop_anim
            alpha = max(0, 255-int(self.pop_anim*180))
            surf = self.font.render(self.text, True, YELLOW)
            surf.set_alpha(alpha)
            surf = pygame.transform.rotozoom(surf, 0, scale)
            screen.blit(surf, surf.get_rect(center=self.rect.center))
        else:
            if highlight:
                pad = 12
                glow = pygame.Surface((self.rect.width + 2*pad, self.rect.height + 2*pad), pygame.SRCALPHA)
                pygame.draw.ellipse(glow, (255,255,80,120), glow.get_rect())
                screen.blit(glow, (self.rect.x - pad, self.rect.y - pad))
            for dx in [-self.outline_width, 0, self.outline_width]:
                for dy in [-self.outline_width, 0, self.outline_width]:
                    if dx != 0 or dy != 0:
                        outline_surf = self.font.render(self.text, True, self.outline_color)
                        screen.blit(outline_surf, (self.x + dx, self.y + dy))
            screen.blit(self.surface, (self.x, self.y))

    def pop(self):
        self.pop_anim = 0.01

    def update(self, dt):
        if self.pop_anim > 0:
            self.pop_anim += dt*8
            if self.pop_anim > 1.5:
                self.pop_anim = 0
        else:
            self.x += self.dir_x * self.speed * dt * 60
            self.y += self.dir_y * self.speed * dt * 60
            self.rect.x = self.x
            self.rect.y = self.y

    def draw(self, screen, highlight=False):
        if self.pop_anim > 0:
            scale = 1 + 1.5*self.pop_anim
            alpha = max(0, 255-int(self.pop_anim*180))
            surf = FONT_LARGE.render(self.text, True, BLUE)
            surf.set_alpha(alpha)
            surf = pygame.transform.rotozoom(surf, 0, scale)
            screen.blit(surf, surf.get_rect(center=self.rect.center))
        else:
            if highlight:
                pad=12
                glow = pygame.Surface((self.rect.width+2*pad, self.rect.height+2*pad), pygame.SRCALPHA)
                pygame.draw.ellipse(glow, (30,144,255,120), glow.get_rect())
                screen.blit(glow, (self.rect.x-pad, self.rect.y-pad))
            screen.blit(self.surface, (self.x, self.y))

    def pop(self):
        self.pop_anim = 0.01

class Bullet:
    def __init__(self, x, y, angle):
        self.radius = 8
        self.vx = 2000 * math.cos(angle)
        self.vy = -2000 * math.sin(angle)
        self.x, self.y = x, y

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, screen):
        pygame.draw.circle(screen, YELLOW, (int(self.x), int(self.y)), self.radius)

    def is_off_screen(self):
        return (self.y < -self.radius or self.y > HEIGHT+self.radius or
                self.x < -self.radius or self.x > WIDTH+self.radius)

    def get_rect(self):
        return pygame.Rect(self.x-self.radius, self.y-self.radius, self.radius*2, self.radius*2)


class Tank:
    def __init__(self, pos):
        self.x, self.y = pos
        self.width, self.height = 105, 105

    def draw(self, screen):
        screen.blit(TANK_IMAGE, (self.x-self.width//2, self.y-self.height//2))

def animate_menu_text():
    t = 0
    duration = 0.8
    clock = pygame.time.Clock()
    while t < duration:
        dt = clock.tick(FPS) / 1000.0
        t += dt
        SCREEN.blit(BG_MENU, (0, 0))
        y_title = int(40 - 100 * (1 - min(t/duration,1))**2)
        draw_text_center(SCREEN, "Word Blast Mania", FONT_TITLE, (255, 255, 0), y_title, outline_color=BLACK, outline_width=2, highlight=True)
        y1 = int(260 - 40 * (1 - min(t/duration,1))**2)
        y2 = int(440 - 60 * (1 - min(t/duration,1))**2)
        y3 = int(350 - 40 * (1 - min(t/duration,1))**2)
        draw_text_center(SCREEN, "Press ENTER to Start", FONT_LARGE, (255, 255, 255), y1,  outline_color=BLACK, outline_width=2,
                 highlight=True, highlight_color=(50, 255, 50, 100))  # Green glow

        draw_text_center(SCREEN, "Press H for High Scores", FONT_LARGE, (200, 200, 200), y2,  outline_color=BLACK, outline_width=2,
                 highlight=True, highlight_color=(0, 200, 255, 100))  # Cyan glow

        draw_text_center(SCREEN, "Esc to Quit", FONT_LARGE, (167, 254, 0), y3,  outline_color=BLACK, outline_width=2,
                 highlight=True, highlight_color=(255, 100, 100, 80))  # Soft red
    pygame.display.flip()

def animate_gameover_text(score, missed_words):
    t = 0
    duration = 0.7
    clock = pygame.time.Clock()
    while t < duration:
        dt = clock.tick(FPS) / 1000.0
        t += dt
        SCREEN.blit(BG_EXIT, (0, 0))
        scale = min(1.0, t/duration*1.2)
        alpha = min(225, int(255 * (t/duration)))
        draw_text_center(SCREEN, "Game Over!", FONT_TITLE, BLUE, 260, scale=scale, alpha=alpha, outline_color=BLACK, outline_width=2,
                 highlight=True, highlight_color=(50, 255, 50, 100))  # Green glow)
        y1 = int(450 + 80 * (1 - min(t/duration,1))**2)
        y2 = int(530 + 60 * (1 - min(t/duration,1))**2)
        y3 = int(360 + 40 * (1 - min(t/duration,1))**2)
        draw_text_center(SCREEN, f"Score: {score}", FONT_LARGE, YELLOW, y1, alpha=alpha, outline_color=BLACK, outline_width=2,
                 highlight=True, highlight_color=(50, 255, 50, 100))  # Green glow)
        draw_text_center(SCREEN, f"Missed: {missed_words}/{MISSES_ALLOWED}", FONT_LARGE, RED, y2, alpha=alpha, outline_color=BLACK, outline_width=2,
                 highlight=True, highlight_color=(50, 255, 50, 100))  # Green glow)
        draw_text_center(SCREEN, "ENTER to Restart, Esc for Menu", FONT_SMALL, WHITE, y3, alpha=alpha, outline_color=BLACK, outline_width=2,
                 highlight=True, highlight_color=(50, 255, 50, 100))  # Green glow)
        pygame.display.flip()

def main():
    state = STATE_MENU
    running = True
    input_text = ""
    show_cursor = True
    cursor_timer = 0
    prev_state = None

    words = []
    bullets = []
    explosions = []
    tank = Tank((WIDTH//2, HEIGHT-105//2-10))
    score = 0
    missed_words = 0
    current_speed = BASE_SPEED
    spawn_event = pygame.USEREVENT+1
    pygame.time.set_timer(spawn_event, WORD_SPAWN_INTERVAL)
    current_target = None
    last_bullet = None
    last_angle = math.pi/2
    highscore_list = load_highscores()

    if pygame.mixer.get_init():
        try:
            pygame.mixer.music.play(-1)
        except:
            pass

    def reset_game():
        nonlocal words, bullets, explosions, tank, score, missed_words, current_speed, input_text, last_angle
        words = []
        bullets = []
        explosions = []
        tank = Tank((WIDTH//2, HEIGHT-105//2-10))
        score = 0
        missed_words = 0
        current_speed = BASE_SPEED
        input_text = ""
        last_angle = math.pi/2

    while running:
        dt = clock.tick(FPS)/1000.0

        # --- FADE TRANSITION ---
        if prev_state is not None and prev_state != state:
            from_surface = get_surface_for_state(prev_state, BG_MENU, BG_GAME, BG_EXIT)
            to_surface = get_surface_for_state(state, BG_MENU, BG_GAME, BG_EXIT)
            fade_transition(SCREEN, from_surface, to_surface, duration=0.6)
        prev_state = state

        # --- MENU ---
        if state == STATE_MENU:
            animate_menu_text()
            waiting = True
            while waiting:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                        waiting = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_RETURN:
                            reset_game()
                            state = STATE_PLAYING
                            waiting = False
                        elif event.key == pygame.K_h:
                            highscore_list = load_highscores()
                            state = STATE_HIGHSCORES
                            waiting = False
                        elif event.key == pygame.K_ESCAPE:
                            running = False
                            waiting = False

        # --- HIGHSCORES ---
        elif state == STATE_HIGHSCORES:
            SCREEN.blit(BG_MENU, (0, 0))
            draw_text_center(SCREEN, "High Scores", FONT_TITLE, YELLOW, 60, outline_color=BLACK, outline_width=2,
                 highlight=True, highlight_color=(50, 255, 50, 100))  # Green glow)
            for i, hs in enumerate(highscore_list[:10]):
                draw_text_center(SCREEN, f"{i+1}. {hs['name']} - {hs['score']}", FONT_LARGE, WHITE, 150 + i*38, outline_color=BLACK, outline_width=1)
            draw_text_center(SCREEN, "Press ESC to return", FONT_SMALL, BLUE, 600, outline_color=BLACK, outline_width=1,
                 highlight=True, highlight_color=(50, 255, 50, 100))  # Green glow)
            pygame.display.flip()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        state = STATE_MENU

        # --- PLAYING ---
        elif state == STATE_PLAYING:
            SCREEN.blit(BG_GAME, (0, 0))
            # (Dotted animation removed)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == spawn_event:
                    wrd = random.choice(WORDS_LIST)
                    spawn_x = random.randint(50, WIDTH-150)
                    spawn_y = 0
                    target_x = tank.x
                    target_y = tank.y
                    words.append(Word(wrd, spawn_x, spawn_y, current_speed, target_x, target_y))

                    current_speed += SPEED_INCREMENT
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        state = STATE_PAUSED
                    elif event.key == pygame.K_BACKSPACE:
                        input_text = input_text[:-1]
                    elif event.unicode.isalpha():
                        input_text += event.unicode.lower()
                        if current_target:
                            dx = current_target.rect.centerx - tank.x
                            dy = tank.y - current_target.rect.centery
                            last_angle = math.atan2(dy, dx)
                        else:
                            last_angle = math.pi/2
                        bx = tank.x
                        by = tank.y - 57
                        ang = last_angle
                        last_bullet = Bullet(bx, by, ang)
                        bullets.append(last_bullet)
                        if SHOOT_SOUND: SHOOT_SOUND.play()
                        for w in words[:]:
                            if w.text == input_text:
                                w.pop()
                                score += len(w.text)*10
                                input_text = ""
                                explosions.append(ExplosionEffect(w.rect.centerx, w.rect.centery))
                                if last_bullet in bullets: bullets.remove(last_bullet)
                                words.remove(w)
                                if EXPLODE_SOUND: EXPLODE_SOUND.play()
                                break

            current_target = min(words, key=lambda w: distance_sq(tank.x,tank.y,w.rect.centerx,w.rect.centery)) if words else None

            tank_top_y = tank.y - tank.height//2
            for w in words[:]:
                w.update(dt)
                if w.y + w.rect.height > tank_top_y:
                    missed_words += 1
                    words.remove(w)
                    if missed_words >= MISSES_ALLOWED:
                        state = STATE_GAME_OVER
                    break

            for b in bullets[:]:
                b.update(dt)
                if b.is_off_screen():
                    bullets.remove(b)
                    continue
                for w in words[:]:
                    if b.get_rect().colliderect(w.rect) and input_text == w.text[:len(input_text)]:
                        explosions.append(ExplosionEffect(w.rect.centerx, w.rect.centery))
                        if b in bullets: bullets.remove(b)
                        break

            for e in explosions[:]:
                e.update(dt)
            explosions[:] = [e for e in explosions if not e.is_finished()]

            for w in words:
                highlight = (w == current_target)
                w.draw(SCREEN, highlight=highlight)

            for b in bullets:
                b.draw(SCREEN)
            for e in explosions:
                e.draw(SCREEN)
            tank.draw(SCREEN)

            inp_color = GREEN if any(w.text.startswith(input_text) for w in words) else RED
            inp_surf = FONT_LARGE.render(input_text, True, inp_color)
            SCREEN.blit(inp_surf, (22, HEIGHT-80))
            cursor_timer += dt
            if cursor_timer > 0.4:
                show_cursor = not show_cursor
                cursor_timer = 0
            if show_cursor:
                cx = 22 + inp_surf.get_width() + 5
                cy = HEIGHT-80 + 5
                pygame.draw.line(SCREEN, WHITE, (cx, cy), (cx, cy+28), 2)

            SCREEN.blit(FONT_SMALL.render(f"Score: {score}", True, WHITE), (WIDTH-150, 20))
            SCREEN.blit(FONT_SMALL.render(f"Missed: {missed_words}/{MISSES_ALLOWED}", True, RED), (WIDTH-150, 50))
            pygame.display.flip()

        # --- PAUSED ---
        elif state == STATE_PAUSED:
            SCREEN.blit(BG_GAME, (0, 0))
            draw_text_center(SCREEN, "Paused", FONT_TITLE, YELLOW, 220)
            draw_text_center(SCREEN, "Press ESC to Resume", FONT_LARGE, WHITE, 320)
            pygame.display.flip()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        state = STATE_PLAYING

        # --- GAME OVER ---
        elif state == STATE_GAME_OVER:
            animate_gameover_text(score, missed_words)
            waiting = True
            while waiting:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                        waiting = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_RETURN:
                            reset_game()
                            state = STATE_PLAYING
                            waiting = False
                        elif event.key == pygame.K_ESCAPE:
                            add_highscore(score)
                            highscore_list = load_highscores()
                            state = STATE_MENU
                            waiting = False

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
      