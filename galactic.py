"""
╔══════════════════════════════════════════╗
║        GALACTIC ASSAULT                  ║
║        Space Shooter  ·  pygame          ║
╚══════════════════════════════════════════╝

Controls:
  Arrow Keys / WASD  – Move
  SPACE              – Shoot
  B                  – Bomb
  P                  – Pause / Resume
  R                  – Restart  (game-over / victory)
  ESC                – Quit / Back to Home

"""

import pygame
import random
import math
import os
import sys
import time
import json
import datetime

# ─────────────────────────────────────────────────────────────────────────────
#  Constants
# ─────────────────────────────────────────────────────────────────────────────
SCREEN_W = 1024
SCREEN_H = 768
TITLE    = "GALACTIC ASSAULT"
FPS      = 60

PLAYER_IMG   = "player.png"
ENEMY_IMG    = "enemy.png"
BOSS_IMG     = "boss.png"
LASER_SFX    = "laser.wav"
EXPLODE_SFX  = "explosion.wav"
BG_HOME_MUS  = "background1.mp3"
BG_GAME_MUS  = "background2.mp3"

# Colours
NEON_GREEN  = (0,   255,  80)
NEON_BLUE   = (30,  180, 255)
NEON_RED    = (255,  30,  30)
NEON_YELLOW = (255, 220,  40)
NEON_PURPLE = (180,  40, 255)
NEON_CYAN   = (0,   230, 255)
WHITE       = (255, 255, 255)
BLACK       = (0,   0,    0)
DARK_BG     = (3,   3,   18)

STAR_COLORS = [
    (255, 255, 255), (200, 200, 255),
    (255, 220, 200), (160, 200, 255),
    (255, 180, 180), (180, 255, 220),
]

# Gameplay
PLAYER_SPEED        = 5
PLAYER_BULLET_SPEED = 16
PLAYER_MAX_HP       = 100
PLAYER_FIRE_RATE    = 11
PLAYER_SCALE        = 0.18

ENEMY_SPEED       = 1.8
ENEMY_BULLET_SPEED = 5
ENEMY_FIRE_RATE_F  = 140
ENEMY_HP           = 30
ENEMY_SCALE        = 0.07

BOSS_BASE_HP = 700
BOSS_SCALE   = 0.28
BOSS_SPEED   = 1.4

FORMATIONS = ["line", "v_shape", "grid", "diagonal", "arc", "pincer"]
POWERUP_TYPES = ["health", "shield", "rapidfire", "trishot", "bomb"]


def build_wave_plan(wave_num):
    num_sub    = 4 + (wave_num % 2)          # 4 or 5 sub-waves
    base_count = 4 + wave_num * 2
    fmts = FORMATIONS.copy()
    random.shuffle(fmts)
    plan = []
    for i in range(num_sub):
        fmt   = fmts[i % len(fmts)]
        count = min(base_count + i * 2, 20)
        plan.append((fmt, count))
    return plan



#  High Score Manager


SCORES_FILE    = "highscores.json"
MAX_SCORES     = 10   # keep top-10 entries

class HighScoreManager:
    """
    Loads / saves a top-10 leaderboard to highscores.json next to main.py.
    Each entry: {"score": int, "kills": int, "wave": int, "date": "YYYY-MM-DD HH:MM"}
    """

    def __init__(self):
        self.path   = asset_path(SCORES_FILE)
        self.scores = self._load()

    # ── persistence 

    def _load(self) -> list:
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, "r") as f:
                data = json.load(f)
            # validate & sort descending
            if isinstance(data, list):
                data = [e for e in data if isinstance(e, dict) and "score" in e]
                data.sort(key=lambda e: e["score"], reverse=True)
                return data[:MAX_SCORES]
        except Exception:
            pass
        return []

    def _save(self):
        try:
            with open(self.path, "w") as f:
                json.dump(self.scores, f, indent=2)
        except Exception as e:
            print(f"[HighScore] Could not save: {e}")

    # ── public API 

    def add(self, score: int, kills: int, wave: int) -> int:
        """
        Insert a new entry, re-sort, trim to MAX_SCORES and save.
        Returns the rank (1-based) of the new entry, or -1 if not in top-10.
        """
        entry = {
            "score": score,
            "kills": kills,
            "wave":  wave,
            "date":  datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        self.scores.append(entry)
        self.scores.sort(key=lambda e: e["score"], reverse=True)
        self.scores = self.scores[:MAX_SCORES]
        self._save()
        try:
            return self.scores.index(entry) + 1
        except ValueError:
            return -1   # score was trimmed (didn't make top-10)

    @property
    def best(self) -> int:
        """All-time high score (0 if no entries yet)."""
        return self.scores[0]["score"] if self.scores else 0

    def is_high_score(self, score: int) -> bool:
        """True if score would land in the top-10 list."""
        if len(self.scores) < MAX_SCORES:
            return True
        return score > self.scores[-1]["score"]

    # ── drawing helpers 

    def draw_leaderboard(self, surface, x, y, title="TOP  SCORES",
                         highlight_score=None):
        """
        Draw a compact leaderboard panel.
        highlight_score: if given, that row is rendered in gold.
        """
        ROW_H    = 22
        ROWS     = min(len(self.scores), MAX_SCORES)
        panel_w  = 420
        panel_h  = 42 + ROWS * ROW_H + 10

        # Panel background
        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel.fill((0, 8, 28, 200))
        pygame.draw.rect(panel, (0, 100, 180, 160),
                         (0, 0, panel_w, panel_h), 1, border_radius=10)
        surface.blit(panel, (x, y))

        # Title row
        draw_text(surface, title, 14,
                  x + panel_w//2, y + 8, NEON_CYAN, anchor="midtop", bold=True)

        if not self.scores:
            draw_text(surface, "No scores yet — be the first!", 12,
                      x + panel_w//2, y + 32, (120, 120, 140), anchor="midtop")
            return

        # Column headers
        hy = y + 28
        draw_text(surface, "#",      10, x+14,        hy, (80,120,160), anchor="midtop")
        draw_text(surface, "SCORE",  10, x+80,        hy, (80,120,160), anchor="midtop")
        draw_text(surface, "KILLS",  10, x+195,       hy, (80,120,160), anchor="midtop")
        draw_text(surface, "WAVE",   10, x+265,       hy, (80,120,160), anchor="midtop")
        draw_text(surface, "DATE",   10, x+panel_w-14,hy, (80,120,160), anchor="midtop")

        for i, e in enumerate(self.scores):
            ry   = y + 42 + i * ROW_H
            is_hl = (highlight_score is not None and e["score"] == highlight_score)

            # Highlight strip for new / matched score
            if is_hl:
                hl = pygame.Surface((panel_w - 4, ROW_H - 2), pygame.SRCALPHA)
                hl.fill((255, 200, 0, 40))
                surface.blit(hl, (x + 2, ry))

            rank_col  = (255, 200, 0) if i == 0 else (180, 180, 200)
            score_col = (255, 200, 0) if is_hl else WHITE
            text_col  = (180, 180, 200)

            draw_text(surface, f"{i+1}",                10, x+14,        ry, rank_col,  anchor="midtop", bold=(i==0))
            draw_text(surface, f"{e['score']:,}",        10, x+80,        ry, score_col, anchor="midtop", bold=is_hl)
            draw_text(surface, f"{e.get('kills',0)}",    10, x+195,       ry, text_col,  anchor="midtop")
            draw_text(surface, f"{e.get('wave',1)}",     10, x+265,       ry, text_col,  anchor="midtop")
            draw_text(surface, e.get("date","")[:10],    10, x+panel_w-14,ry, text_col,  anchor="midtop")



#  Asset helpers


def asset_path(filename):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)


def load_image(filename, scale=1.0):
    path = asset_path(filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing: {path}")
    img = pygame.image.load(path).convert_alpha()
    if scale != 1.0:
        w = int(img.get_width()  * scale)
        h = int(img.get_height() * scale)
        img = pygame.transform.smoothscale(img, (w, h))
    return img


def load_sound(filename, volume=1.0):
    path = asset_path(filename)
    if not os.path.exists(path):
        return None
    try:
        snd = pygame.mixer.Sound(path)
        snd.set_volume(volume)
        return snd
    except Exception:
        return None


def play_music(filename, volume=0.45, loops=-1):
    """Switch to the given music file immediately. Always reloads and plays."""
    path = asset_path(filename)
    if not os.path.exists(path):
        print(f"Music file not found: {path}")
        return
    try:
        pygame.mixer.music.stop()
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play(loops)
    except Exception as e:
        print(f"Music error: {e}")


def stop_music(fade_ms=800):
    """Gracefully fade out current background music."""
    try:
        pygame.mixer.music.fadeout(fade_ms)
    except Exception:
        pass


def draw_text(surface, text, size, x, y, color=WHITE,
              anchor="topleft", bold=False, alpha=255):
    font = pygame.font.SysFont("consolas", size, bold=bold)
    rendered = font.render(text, True, color)
    if alpha < 255:
        rendered.set_alpha(alpha)
    r = rendered.get_rect()
    setattr(r, anchor, (int(x), int(y)))
    surface.blit(rendered, r)
    return r


def draw_hp_bar(surface, cx, cy, w, h, ratio, fg_color, bg_color=(60, 0, 0)):
    pygame.draw.rect(surface, bg_color,
                     (int(cx) - w//2, int(cy), w, h))
    if ratio > 0:
        pygame.draw.rect(surface, fg_color,
                         (int(cx) - w//2, int(cy), int(w * ratio), h))



#  Background elements  (shared between Home & Game)


class Star:
    def __init__(self, random_y=True):
        self.reset(random.randint(0, SCREEN_H) if random_y else -2)

    def reset(self, y=None):
        self.x     = random.randint(0, SCREEN_W)
        self.y     = float(y if y is not None else -2)
        self.speed = random.uniform(0.5, 3.5)
        self.size  = random.randint(1, 3)
        self.color = random.choice(STAR_COLORS)
        self.alpha = random.randint(100, 255)

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_H + 2:
            self.reset()

    def draw(self, surface):
        sz = max(2, self.size * 2)
        s = pygame.Surface((sz, sz), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, self.alpha),
                           (self.size, self.size), self.size)
        surface.blit(s, (int(self.x - self.size), int(self.y - self.size)))


class NebulaCloud:
    def __init__(self):
        self.reset(random.randint(0, SCREEN_H))

    def reset(self, y=None):
        self.x     = random.randint(60, SCREEN_W - 60)
        self.y     = float(y if y is not None else -120)
        self.rx    = random.randint(70, 200)
        self.ry    = random.randint(35, 110)
        self.color = random.choice([
            (60, 0, 130), (0, 30, 120), (0, 80, 100),
            (90, 0, 80),  (0, 60, 150), (110, 20, 70),
            (0, 100, 80), (80, 0, 160),
        ])
        self.alpha = random.randint(20, 55)
        self.speed = random.uniform(0.1, 0.4)
        self._make_surf()

    def _make_surf(self):
        w = self.rx * 2 + 4
        h = self.ry * 2 + 4
        self.surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for i in range(4):
            a = max(0, self.alpha - i * 11)
            pygame.draw.ellipse(self.surf, (*self.color, a),
                                (i*9, i*5, max(1, w-i*18), max(1, h-i*10)))

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_H + self.ry:
            self.reset()

    def draw(self, surface):
        surface.blit(self.surf,
                     (int(self.x - self.rx), int(self.y - self.ry)))


class ShootingStar:
    """Occasional streaks across the sky for the home screen."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.x    = random.randint(-100, SCREEN_W + 100)
        self.y    = random.randint(-50, SCREEN_H // 2)
        self.len  = random.randint(60, 180)
        self.speed= random.uniform(8, 18)
        self.angle= random.uniform(20, 45)
        rad = math.radians(self.angle)
        self.dx   = math.cos(rad) * self.speed
        self.dy   = math.sin(rad) * self.speed
        self.alpha= 255
        self.alive = True
        self.color = random.choice([(255,255,255),(200,220,255),(255,200,180)])

    def update(self):
        self.x    += self.dx
        self.y    += self.dy
        self.alpha -= 4
        if self.alpha <= 0 or self.x > SCREEN_W + 200 or self.y > SCREEN_H:
            self.alive = False

    def draw(self, surface):
        a = max(0, self.alpha)
        rad = math.radians(self.angle + 180)
        tx = int(self.x + math.cos(rad) * self.len)
        ty = int(self.y + math.sin(rad) * self.len)
        color = (*self.color, a)
        s = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        pygame.draw.line(s, color, (int(self.x), int(self.y)), (tx, ty), 2)
        surface.blit(s, (0, 0))



#  Particles / Explosions


class Particle:
    __slots__ = ("x","y","dx","dy","life","max_life","size","color")

    def __init__(self, x, y, color):
        self.x = float(x); self.y = float(y)
        angle = random.uniform(0, 2*math.pi)
        speed = random.uniform(1.2, 7.5)
        self.dx       = math.cos(angle) * speed
        self.dy       = math.sin(angle) * speed
        self.life     = random.uniform(0.35, 1.0)
        self.max_life = self.life
        self.size     = random.uniform(2, 6)
        self.color    = color

    def update(self, dt):
        self.x   += self.dx
        self.y   += self.dy
        self.dx  *= 0.95
        self.dy  *= 0.95
        self.life -= dt

    def draw(self, surface):
        alpha = max(0, int(255 * (self.life / self.max_life)))
        r = max(1, int(self.size))
        s = pygame.Surface((r*2+1, r*2+1), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (r, r), r)
        surface.blit(s, (int(self.x) - r, int(self.y) - r))


class Explosion:
    def __init__(self, x, y, color=(255, 120, 30), count=40):
        self.particles = [Particle(x, y, color) for _ in range(count)]

    @property
    def alive(self):
        return any(p.life > 0 for p in self.particles)

    def update(self, dt):
        for p in self.particles:
            p.update(dt)

    def draw(self, surface):
        for p in self.particles:
            if p.life > 0:
                p.draw(surface)



#  Bullet


class Bullet:
    def __init__(self, x, y, dx, dy, color, w=5, h=18, dmg=12):
        self.x     = float(x)
        self.y     = float(y)
        self.dx    = dx; self.dy = dy
        self.color = color
        self.w     = w;  self.h  = h
        self.dmg   = dmg
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.w//2),
                           int(self.y - self.h//2), self.w, self.h)

    def update(self):
        self.x += self.dx; self.y += self.dy
        if (self.x < -30 or self.x > SCREEN_W+30 or
                self.y < -30 or self.y > SCREEN_H+30):
            self.alive = False

    def draw(self, surface):
        gw, gh = self.w+8, self.h+8
        gs = pygame.Surface((gw, gh), pygame.SRCALPHA)
        pygame.draw.rect(gs, (*self.color, 55), (0,0,gw,gh), border_radius=3)
        surface.blit(gs, (int(self.x-gw//2), int(self.y-gh//2)))
        pygame.draw.rect(surface, self.color, self.rect, border_radius=2)
        bright = tuple(min(255, c+80) for c in self.color)
        cx = int(self.x)
        pygame.draw.line(surface, bright,
                         (cx, int(self.y-self.h//2+2)),
                         (cx, int(self.y+self.h//2-2)), 1)



#  Powerup


POWERUP_COLORS = {
    "health":    (0,   255, 120),
    "shield":    (0,   180, 255),
    "rapidfire": (255, 255,   0),
    "trishot":   (255, 128,   0),
    "bomb":      (220,  50, 255),
}
POWERUP_LABELS = {
    "health":"+ HP","shield":"SH","rapidfire":"RF","trishot":"3X","bomb":"BOM"
}


class Powerup:
    def __init__(self, x, y, kind):
        self.x=float(x); self.y=float(y)
        self.kind=kind; self.color=POWERUP_COLORS[kind]
        self.alive=True; self.age=0; self.speed=1.5

    @property
    def rect(self):
        return pygame.Rect(int(self.x)-16, int(self.y)-16, 32, 32)

    def update(self):
        self.y += self.speed; self.age += 1
        if self.y > SCREEN_H+30: self.alive=False

    def draw(self, surface):
        pulse = 0.82 + 0.18*math.sin(self.age*0.14)
        r = int(16*pulse)
        gs = pygame.Surface((r*2+12,r*2+12), pygame.SRCALPHA)
        pygame.draw.circle(gs, (*self.color,50), (r+6,r+6), r+6)
        surface.blit(gs, (int(self.x)-r-6, int(self.y)-r-6))
        pygame.draw.circle(surface, self.color, (int(self.x),int(self.y)), r)
        font = pygame.font.SysFont("consolas",10,bold=True)
        txt  = font.render(POWERUP_LABELS[self.kind], True, BLACK)
        surface.blit(txt, txt.get_rect(center=(int(self.x),int(self.y))))



#  Enemy


class Enemy:
    def __init__(self, x, y, image, wave=1):
        self.image = image
        self.x=float(x); self.y=float(y)
        self.hp=ENEMY_HP+wave*5; self.max_hp=self.hp
        self.speed=ENEMY_SPEED+wave*0.08; self.alive=True
        self.fire_timer=random.randint(0,ENEMY_FIRE_RATE_F)
        self.move_angle=random.uniform(0,2*math.pi)
        self.move_timer=random.uniform(60,180)

    @property
    def rect(self):
        w,h=self.image.get_size()
        return pygame.Rect(int(self.x)-w//2, int(self.y)-h//2, w, h)

    def update(self, bullets_out, px, py):
        self.move_timer -= 1
        if self.move_timer <= 0:
            self.move_angle = random.uniform(0, 2*math.pi)
            self.move_timer = random.uniform(60, 180)
        # Move
        self.x += math.cos(self.move_angle) * self.speed
        self.y += math.sin(self.move_angle) * self.speed * 0.6
        # Wall bounce
        w2 = self.image.get_width()  // 2
        h2 = self.image.get_height() // 2
        if self.x < w2:
            self.x = float(w2);             self.move_angle = math.pi - self.move_angle
        if self.x > SCREEN_W - w2:
            self.x = float(SCREEN_W - w2);  self.move_angle = math.pi - self.move_angle
        if self.y < h2 + 10:
            self.y = float(h2 + 10);        self.move_angle = -self.move_angle
        if self.y > SCREEN_H * 0.52:
            self.y = SCREEN_H * 0.52;       self.move_angle = -self.move_angle
        # Shoot
        self.fire_timer -= 1
        if self.fire_timer <= 0:
            self.fire_timer = ENEMY_FIRE_RATE_F + random.randint(-20, 30)
            dx = px - self.x; dy = py - self.y
            dist = math.hypot(dx, dy) or 1
            sp = ENEMY_BULLET_SPEED
            bullets_out.append(Bullet(self.x, self.y,
                                      dx/dist*sp, dy/dist*sp,
                                      NEON_BLUE, w=5, h=14, dmg=8))

    def draw(self, surface):
        w,h=self.image.get_size()
        surface.blit(self.image,(int(self.x)-w//2, int(self.y)-h//2))
        ratio=max(0,self.hp/self.max_hp)
        draw_hp_bar(surface,self.x,int(self.y)+h//2+3,w,4,ratio,(0,220,80),(70,0,0))



#  Boss


class Boss:
    PATTERNS = ["spread","spiral","laser_sweep","burst","homing"]

    def __init__(self, base_image, wave=1):
        self.wave = wave
        scale = BOSS_SCALE+wave*0.04
        w=int(base_image.get_width()*scale); h=int(base_image.get_height()*scale)
        self.image   = pygame.transform.smoothscale(base_image,(w,h))
        self.x       = float(SCREEN_W//2); self.y=float(h//2+20)
        self.max_hp  = BOSS_BASE_HP+wave*200; self.hp=self.max_hp
        self.speed   = BOSS_SPEED+wave*0.12; self.dir=1
        self.y_off   = 0.0; self.y_dir=1; self.alive=True
        self.patterns= self.PATTERNS.copy(); random.shuffle(self.patterns)
        self.pat_idx=0; self.attack_timer=0; self.phase_angle=0.0

    @property
    def phase(self):
        r=self.hp/self.max_hp
        if r>0.65: return 1
        if r>0.30: return 2
        return 3

    @property
    def attack_rate(self): return max(25, 90-self.phase*20)

    @property
    def rect(self):
        w,h=self.image.get_size()
        return pygame.Rect(int(self.x)-w//2,int(self.y)-h//2,w,h)

    @property
    def current_pattern(self): return self.patterns[self.pat_idx%len(self.patterns)]

    def update(self, bullets_out, px, py):
        spd=self.speed*(1+(self.phase-1)*0.35)
        self.x += self.dir*spd
        w2=self.image.get_width()//2
        if self.x > SCREEN_W-w2: self.x=float(SCREEN_W-w2); self.dir=-1
        if self.x < w2:          self.x=float(w2);          self.dir=1
        self.y_off += self.y_dir*0.35
        if abs(self.y_off)>18: self.y_dir*=-1
        self.y=float(self.image.get_height()//2+20)+self.y_off
        self.phase_angle += 0.04
        self.attack_timer -= 1
        if self.attack_timer <= 0:
            self.attack_timer=self.attack_rate
            self._fire(bullets_out,px,py)
            self.pat_idx += 1

    def _fire(self, out, px, py):
        bx,by=self.x,self.y; sp=5+self.phase; pat=self.current_pattern
        if pat=="spread":
            angles=([-40,-20,0,20,40] if self.phase==1 else [-60,-40,-20,0,20,40,60])
            for a in angles:
                rad=math.radians(a+90)
                out.append(Bullet(bx,by,math.cos(rad)*sp,math.sin(rad)*sp,NEON_RED,w=6,h=18,dmg=10+self.phase*2))
        elif pat=="spiral":
            cnt=8+self.phase*2
            for i in range(cnt):
                rad=math.radians(i*(360/cnt)+math.degrees(self.phase_angle))
                out.append(Bullet(bx,by,math.cos(rad)*sp,math.sin(rad)*sp,NEON_RED,w=5,h=14,dmg=8))
        elif pat=="laser_sweep":
            n=10 if self.phase<3 else 14
            for i in range(n):
                a=90+(i-n//2)*(160/n)
                rad=math.radians(a)
                out.append(Bullet(bx,by,math.cos(rad)*sp*1.2,math.sin(rad)*sp*1.2,NEON_RED,w=5,h=20,dmg=12))
        elif pat=="burst":
            n=12 if self.phase<2 else 18
            for _ in range(n):
                rad=random.uniform(0,2*math.pi)
                out.append(Bullet(bx,by,math.cos(rad)*sp,math.sin(rad)*sp,NEON_RED,w=4,h=12,dmg=9))
        elif pat=="homing":
            dx=px-bx; dy=py-by; dist=math.hypot(dx,dy) or 1
            for off in [-25,0,25]:
                out.append(Bullet(bx+off,by,dx/dist*(sp+2),dy/dist*(sp+2),NEON_RED,w=7,h=22,dmg=15+self.phase*3))

    def draw(self, surface):
        aura_c=[(255,30,30),(255,100,0),(200,0,255)][self.phase-1]
        for radius in [90,68,46]:
            asurf=pygame.Surface((radius*2,radius*2),pygame.SRCALPHA)
            pygame.draw.circle(asurf,(*aura_c,18),(radius,radius),radius)
            surface.blit(asurf,(int(self.x)-radius,int(self.y)-radius))
        w,h=self.image.get_size()
        surface.blit(self.image,(int(self.x)-w//2,int(self.y)-h//2))

    def draw_hud(self, surface):
        bar_w=420; bx=SCREEN_W//2-bar_w//2; by=12
        pygame.draw.rect(surface,(50,0,0),(bx-2,by-2,bar_w+4,18))
        ratio=max(0,self.hp/self.max_hp)
        colors=[(255,60,60),(255,160,0),(80,255,80)]
        pygame.draw.rect(surface,colors[self.phase-1],(bx,by,int(bar_w*ratio),14))
        draw_text(surface,f"BOSS  {self.hp} / {self.max_hp}",11,SCREEN_W//2,by+17,WHITE,anchor="midtop")
        labels={2:"!! PHASE II",3:"## PHASE III - ENRAGED"}
        if self.phase in labels:
            draw_text(surface,labels[self.phase],10,SCREEN_W//2,by+30,(255,80,80),anchor="midtop")



#  Player


class Player:
    def __init__(self, image):
        w=int(image.get_width()*PLAYER_SCALE); h=int(image.get_height()*PLAYER_SCALE)
        self.image=pygame.transform.smoothscale(image,(w,h))
        self.x=float(SCREEN_W//2); self.y=float(SCREEN_H-90)
        self.hp=PLAYER_MAX_HP; self.max_hp=PLAYER_MAX_HP
        self.shield=0; self.score=0; self.bombs=0
        self.rapidfire=0; self.trishot=0; self.fire_cd=0
        self.alive=True; self.invuln=0; self.blink=0

    @property
    def rect(self):
        w,h=self.image.get_size()
        return pygame.Rect(int(self.x)-w//2,int(self.y)-h//2,w,h)

    def take_damage(self, dmg):
        if self.invuln>0: return
        if self.shield>0:
            ab=min(self.shield,dmg); self.shield-=ab; dmg-=ab
        self.hp-=dmg; self.invuln=30
        if self.hp<=0: self.hp=0; self.alive=False

    def update(self, keys):
        sp=PLAYER_SPEED; hw=self.image.get_width()//2; hh=self.image.get_height()//2
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: self.x=max(float(hw),self.x-sp)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.x=min(float(SCREEN_W-hw),self.x+sp)
        if keys[pygame.K_UP]   or keys[pygame.K_w]:  self.y=max(float(SCREEN_H//2+10),self.y-sp)
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:  self.y=min(float(SCREEN_H-hh-5),self.y+sp)
        if self.fire_cd>0:   self.fire_cd-=1
        if self.rapidfire>0: self.rapidfire-=1
        if self.trishot>0:   self.trishot-=1
        if self.invuln>0:    self.invuln-=1
        self.blink=(self.blink+1)%10

    def shoot(self, bullets_out, laser_sfx):
        if self.fire_cd>0: return
        rate=PLAYER_FIRE_RATE//(3 if self.rapidfire>0 else 1)
        self.fire_cd=max(4,rate)
        px=self.x; py=self.y-self.image.get_height()//2
        if self.trishot>0:
            for angle in [-14,0,14]:
                rad=math.radians(angle)
                bullets_out.append(Bullet(px,py,
                    math.sin(rad)*PLAYER_BULLET_SPEED,
                    -math.cos(rad)*PLAYER_BULLET_SPEED,
                    NEON_GREEN,w=4,h=14,dmg=12))
        else:
            bullets_out.append(Bullet(px,py,0,-PLAYER_BULLET_SPEED,
                                       NEON_GREEN,w=5,h=18,dmg=15))
        if laser_sfx: laser_sfx.play()

    def draw(self, surface):
        if self.invuln>0 and self.blink<5: return
        w,h=self.image.get_size()
        surface.blit(self.image,(int(self.x)-w//2,int(self.y)-h//2))
        if self.shield>0:
            r=max(w,h)//2+10
            ss=pygame.Surface((r*2+4,r*2+4),pygame.SRCALPHA)
            alpha=int(160*(self.shield/50))
            pygame.draw.circle(ss,(0,200,255,alpha),(r+2,r+2),r,3)
            surface.blit(ss,(int(self.x)-r-2,int(self.y)-r-2))

    def draw_hud(self, surface):
        pad=12; bw,bh=180,14; by=SCREEN_H-28
        pygame.draw.rect(surface,(60,0,0),(pad,by,bw+4,bh+2))
        ratio=max(0,self.hp/self.max_hp)
        hcol=(0,220,80) if ratio>0.5 else (255,180,0) if ratio>0.25 else (255,40,40)
        pygame.draw.rect(surface,hcol,(pad,by,int(bw*ratio),bh))
        draw_text(surface,f"HP  {self.hp}/{self.max_hp}",11,pad+bw+8,by-2,WHITE)
        if self.shield>0:
            draw_text(surface,f"SHIELD {int(self.shield)}",11,pad,by-18,NEON_BLUE)
        pline=[]
        if self.rapidfire>0: pline.append(f"RAPID {self.rapidfire//FPS+1}s")
        if self.trishot>0:   pline.append(f"TRI {self.trishot//FPS+1}s")
        if self.bombs>0:     pline.append(f"BOMB x{self.bombs} [B]")
        if pline:
            draw_text(surface,"  ".join(pline),11,pad,by-34,NEON_YELLOW)



#  Home Screen


class HomeScreen:
    """
    Beautiful animated home screen with:
      - Deep space parallax starfield + nebulae
      - Shooting stars
      - Animated title with glow pulse
      - Player ship slowly drifting
      - START and QUIT buttons with hover glow
    """

    BTN_W, BTN_H = 260, 58

    def __init__(self, screen, player_img_base, hs_mgr: "HighScoreManager"):
        self.screen = screen
        self.clock  = pygame.time.Clock()
        self.hs_mgr = hs_mgr

        # Background
        self.stars  = [Star(random_y=True)  for _ in range(260)]
        self.nebulae= [NebulaCloud()         for _ in range(12)]
        self.shooting_stars: list[ShootingStar] = []
        self.shoot_star_timer = 0

        # Drifting player ship preview
        pw = int(player_img_base.get_width()  * 0.22)
        ph = int(player_img_base.get_height() * 0.22)
        self.ship_img = pygame.transform.smoothscale(player_img_base,(pw,ph))
        self.ship_x   = float(SCREEN_W//2)
        self.ship_y   = float(SCREEN_H - 180)
        self.ship_t   = 0.0

        # Engine glow particles
        self.engine_particles: list[dict] = []
        self.engine_timer = 0

        # Buttons (shifted left to make room for leaderboard on the right)
        cx = SCREEN_W // 4           # left quarter-center
        self.btn_start = pygame.Rect(cx - self.BTN_W//2, 440, self.BTN_W, self.BTN_H)
        self.btn_quit  = pygame.Rect(cx - self.BTN_W//2, 520, self.BTN_W, self.BTN_H)

        # Leaderboard panel position
        self.lb_x = SCREEN_W // 2 + 20
        self.lb_y = 420

        # Animation
        self.t       = 0
        self.alpha_in= 0    # fade-in counter

        # Title flicker letters effect
        self.title_letters = list("GALACTIC ASSAULT")
        self.letter_offsets= [0.0]*len(self.title_letters)

    def _update_engine(self):
        self.engine_timer += 1
        if self.engine_timer % 2 == 0:
            for _ in range(3):
                self.engine_particles.append({
                    "x": self.ship_x + random.uniform(-6, 6),
                    "y": self.ship_y + self.ship_img.get_height()//2 + 5,
                    "dy": random.uniform(1.5, 4.5),
                    "dx": random.uniform(-0.5, 0.5),
                    "life": 1.0,
                    "size": random.uniform(2, 5),
                    "color": random.choice([
                        (255,180,0),(255,120,0),(0,200,255),(180,80,255)
                    ]),
                })
        for p in self.engine_particles:
            p["x"] += p["dx"]; p["y"] += p["dy"]; p["life"] -= 0.04
        self.engine_particles = [p for p in self.engine_particles if p["life"]>0]

    def _draw_engine(self, surface):
        for p in self.engine_particles:
            alpha = max(0, int(255*p["life"]))
            r = max(1, int(p["size"]))
            s = pygame.Surface((r*2+1,r*2+1),pygame.SRCALPHA)
            pygame.draw.circle(s,(*p["color"],alpha),(r,r),r)
            surface.blit(s,(int(p["x"])-r,int(p["y"])-r))

    def _draw_button(self, surface, rect, label, hover):
        # Glow behind button
        gpad = 10
        if hover:
            gs = pygame.Surface((rect.w+gpad*2, rect.h+gpad*2), pygame.SRCALPHA)
            for i in range(4):
                a = 30 - i*7
                pygame.draw.rect(gs, (0,230,255,max(0,a)),
                                 (i*3,i*3,rect.w+gpad*2-i*6,rect.h+gpad*2-i*6),
                                 border_radius=14)
            surface.blit(gs,(rect.x-gpad,rect.y-gpad))

        # Button body
        body_color = (0,40,70) if hover else (0,20,40)
        border_color= NEON_CYAN if hover else (0,100,140)
        pygame.draw.rect(surface, body_color, rect, border_radius=10)
        pygame.draw.rect(surface, border_color, rect, 2, border_radius=10)

        # Inner horizontal shimmer line
        shimmer = (0,180,230) if hover else (0,80,120)
        sy = rect.centery
        pygame.draw.line(surface, shimmer,
                         (rect.x+10, sy),(rect.right-10, sy), 1)

        # Label
        col = NEON_CYAN if hover else (160,220,240)
        draw_text(surface, label, 22,
                  rect.centerx, rect.centery,
                  col, anchor="center", bold=True)

    def _draw_title(self, surface):
        # Big glowing title text
        base_y = 140
        pulse  = 0.5 + 0.5*math.sin(self.t * 0.04)

        # Giant glow backdrop
        gw, gh = 820, 120
        gsurf  = pygame.Surface((gw, gh), pygame.SRCALPHA)
        for i in range(5):
            a = int(25*pulse) - i*4
            if a > 0:
                pygame.draw.ellipse(gsurf,(0,150,255,a),(i*20,i*10,gw-i*40,gh-i*20))
        surface.blit(gsurf,(SCREEN_W//2-gw//2, base_y-30))

        # Sub-title line
        draw_text(surface,"─── SPACE COMBAT SIMULATOR ───",13,
                  SCREEN_W//2, base_y-18,(80,140,180),anchor="midtop")

        # Main title letter by letter with wave offsets
        font_big = pygame.font.SysFont("consolas",62,bold=True)
        title    = "GALACTIC ASSAULT"
        total_w  = sum(font_big.size(c)[0] for c in title)
        sx       = SCREEN_W//2 - total_w//2
        for i,ch in enumerate(title):
            wave_y = math.sin(self.t*0.05 + i*0.4)*6
            cw = font_big.size(ch)[0]
            # shadow
            shad = font_big.render(ch,True,(0,0,0))
            surface.blit(shad,(sx+2,int(base_y+wave_y+2)))
            # glow colour alternates green/cyan
            col = NEON_GREEN if i%2==0 else NEON_CYAN
            bright_alpha = int(180+75*pulse)
            rendered = font_big.render(ch,True,col)
            rendered.set_alpha(bright_alpha)
            surface.blit(rendered,(sx,int(base_y+wave_y)))
            sx += cw

        # Tagline
        taglines = [
            "Defend the galaxy. Destroy the fleet. Kill the boss.",
            "How long can you survive?",
        ]
        tl = taglines[int(self.t//120)%len(taglines)]
        draw_text(surface, tl, 14,
                  SCREEN_W//2, base_y+90,(120,200,120),anchor="midtop")

    def _draw_controls_panel(self, surface):
        """Small controls legend at bottom."""
        panel_w, panel_h = 640, 68
        px = SCREEN_W//2 - panel_w//2
        py = SCREEN_H - 80
        ps = pygame.Surface((panel_w,panel_h),pygame.SRCALPHA)
        ps.fill((0,10,30,160))
        pygame.draw.rect(ps,(0,60,100,200),(0,0,panel_w,panel_h),1,border_radius=8)
        surface.blit(ps,(px,py))
        lines = [
            "WASD / Arrows: Move     SPACE: Shoot     B: Bomb",
            "P: Pause / Resume       ESC: Quit to Home",
        ]
        for i,line in enumerate(lines):
            draw_text(surface,line,11,SCREEN_W//2,py+8+i*22,(100,160,200),anchor="midtop")

    def _draw_version_badge(self, surface):
        draw_text(surface,"v1.0  |  Galactic Assault",10,
                  SCREEN_W-10,SCREEN_H-14,(60,80,100),anchor="bottomright")

    def run(self):
        """Returns 'start' or 'quit'."""
        # Start home background music (loops forever, fades in)
        play_music(BG_HOME_MUS, volume=0.42)
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self.t += 1
            mx, my = pygame.mouse.get_pos()
            hover_start = self.btn_start.collidepoint(mx,my)
            hover_quit  = self.btn_quit.collidepoint(mx,my)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "quit"
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        return "start"
                if event.type == pygame.MOUSEBUTTONDOWN and event.button==1:
                    if hover_start: return "start"
                    if hover_quit:  return "quit"

            # ── Update background ──
            for s in self.stars:    s.update()
            for n in self.nebulae:  n.update()

            # Shooting stars
            self.shoot_star_timer += 1
            if self.shoot_star_timer > random.randint(80,200):
                self.shooting_stars.append(ShootingStar())
                self.shoot_star_timer = 0
            for ss in self.shooting_stars: ss.update()
            self.shooting_stars = [ss for ss in self.shooting_stars if ss.alive]

            # Ship drift  (keep ship on left side now)
            self.ship_t += 0.02
            self.ship_x  = SCREEN_W//4 + math.sin(self.ship_t)*25
            self.ship_y  = SCREEN_H-180 + math.cos(self.ship_t*0.7)*10
            self._update_engine()

            # Fade in
            if self.alpha_in < 255: self.alpha_in = min(255, self.alpha_in+4)

            # ── Draw ──
            surf = self.screen
            surf.fill(DARK_BG)

            for n in self.nebulae: n.draw(surf)
            for s in self.stars:   s.draw(surf)
            for ss in self.shooting_stars: ss.draw(surf)

            # Horizontal scan-line overlay for atmosphere
            for yl in range(0, SCREEN_H, 4):
                sl = pygame.Surface((SCREEN_W,1),pygame.SRCALPHA)
                sl.fill((0,0,0,12))
                surf.blit(sl,(0,yl))

            # Engine glow, then ship
            self._draw_engine(surf)
            sw,sh=self.ship_img.get_size()
            surf.blit(self.ship_img,(int(self.ship_x)-sw//2,int(self.ship_y)-sh//2))

            # Title
            self._draw_title(surf)

            # Divider line
            dy = 410
            for xi in range(0,SCREEN_W,4):
                col_a = int(80+80*math.sin(xi*0.02+self.t*0.05))
                pygame.draw.line(surf,(0,col_a,180),(xi,dy),(xi+2,dy),1)

            # Buttons
            self._draw_button(surf, self.btn_start, "▶  START GAME", hover_start)
            self._draw_button(surf, self.btn_quit,  "✕  QUIT",       hover_quit)

            # Best score badge below buttons
            if self.hs_mgr.best > 0:
                draw_text(surf, f"BEST  {self.hs_mgr.best:,}", 13,
                          self.btn_start.centerx, self.btn_quit.bottom + 14,
                          NEON_YELLOW, anchor="midtop", bold=True)

            # Leaderboard panel (right side)
            self.hs_mgr.draw_leaderboard(surf, self.lb_x, self.lb_y)

            # Key hint
            draw_text(surf,"Press ENTER or SPACE to start",12,
                      SCREEN_W//2,590,(80,120,100),anchor="midtop")

            self._draw_controls_panel(surf)
            self._draw_version_badge(surf)

            # Fade-in overlay
            if self.alpha_in < 255:
                fade=pygame.Surface((SCREEN_W,SCREEN_H))
                fade.fill(BLACK)
                fade.set_alpha(255-self.alpha_in)
                surf.blit(fade,(0,0))

            pygame.display.flip()



#  Main Game


class Game:
    def __init__(self, screen, hs_mgr: "HighScoreManager"):
        self.screen = screen
        self.clock  = pygame.time.Clock()
        self.hs_mgr = hs_mgr
        self._load_assets()
        self.reset()

    def _load_assets(self):
        self.player_img_base = load_image(PLAYER_IMG)
        self.enemy_img_base  = load_image(ENEMY_IMG)
        self.boss_img_base   = load_image(BOSS_IMG)
        self._enemy_scaled   = {}
        # Sounds (mixer already init'd in main)
        self.laser_sfx   = load_sound(LASER_SFX,   volume=0.45)
        self.explode_sfx = load_sound(EXPLODE_SFX, volume=0.60)

    def _get_enemy_image(self, wave):
        if wave not in self._enemy_scaled:
            w=int(self.enemy_img_base.get_width() *ENEMY_SCALE)
            h=int(self.enemy_img_base.get_height()*ENEMY_SCALE)
            self._enemy_scaled[wave]=pygame.transform.smoothscale(self.enemy_img_base,(w,h))
        return self._enemy_scaled[wave]

    def reset(self):
        self.player         = Player(self.player_img_base)
        self.player_bullets = []
        self.enemy_bullets  = []
        self.enemies        = []
        self.powerups       = []
        self.explosions     = []
        self.boss           = None
        self.stars          = [Star(random_y=True) for _ in range(230)]
        self.nebulae        = [NebulaCloud()        for _ in range(9)]
        self.wave_num       = 1
        self.sub_wave_idx   = 0
        self.current_plan   = build_wave_plan(1)
        self.boss_active    = False
        self.boss_defeated  = False
        self.spawn_delay    = FPS*2
        self.wave_msg       = ""
        self.wave_msg_timer = 0
        self.kill_count     = 0
        self.state          = "playing"   # playing|paused|gameover|victory
        self._show_wave_msg(f"WAVE  {self.wave_num}  -  BEGIN!")
        self.hs_rank        = None   # set when game ends (rank in leaderboard)

    # ── Wave management 

    def _show_wave_msg(self, msg, frames=160):
        self.wave_msg=msg; self.wave_msg_timer=frames

    def _start_sub_wave(self):
        if self.sub_wave_idx < len(self.current_plan):
            formation,count=self.current_plan[self.sub_wave_idx]
            self._spawn_group(formation,count)
            self.sub_wave_idx += 1
        else:
            if not self.boss_active and not self.boss_defeated:
                self._spawn_boss()

    def _formation_positions(self, formation, count):
        # Enemy sprite at ENEMY_SCALE=0.08 is ~89x86px; use padded cell size
        EW = 125  # enemy cell width  (sprite ~109px + 16px padding)
        EH = 122  # enemy cell height (sprite ~106px + 16px padding)
        positions = []
        cx  = SCREEN_W / 2
        top = EH // 2 + 10   # start just below top edge

        if formation == "line":
            # Fit as many as possible across screen, no jitter
            available = SCREEN_W - EW
            spacing   = max(EW, available / max(count - 1, 1))
            total_w   = spacing * (count - 1)
            sx        = cx - total_w / 2
            for i in range(count):
                positions.append((sx + i * spacing, top))

        elif formation == "v_shape":
            # Two diagonal arms spreading from centre
            half = count // 2
            for i in range(count):
                side = 1 if i < half else -1
                rank = i if i < half else i - half
                x    = cx + side * (rank + 1) * EW
                y    = top + rank * EH
                # clamp to screen
                x    = max(EW//2, min(SCREEN_W - EW//2, x))
                positions.append((x, y))

        elif formation == "grid":
            # Fit cols so grid stays within screen width
            max_cols = max(1, (SCREEN_W - EW) // EW)
            cols     = min(max_cols, max(2, math.ceil(math.sqrt(count))))
            rows     = math.ceil(count / cols)
            total_w  = (cols - 1) * EW
            start_x  = cx - total_w / 2
            for r in range(rows):
                for c in range(cols):
                    if len(positions) >= count:
                        break
                    positions.append((start_x + c * EW, top + r * EH))

        elif formation == "diagonal":
            # Even spacing across full width, staggered vertically
            spacing_x = (SCREEN_W - EW) / max(count - 1, 1)
            for i in range(count):
                x = EW // 2 + i * spacing_x
                y = top + i * EH
                # wrap y back if too tall
                y = top + (i % 3) * EH
                positions.append((x, y))

        elif formation == "arc":
            # Semi-circle arc; space points evenly so no overlap
            arc_r_x = min(SCREEN_W * 0.42, (count - 1) * EW / math.pi)
            arc_r_y = EH * 1.2
            for i in range(count):
                angle = math.pi * i / max(count - 1, 1)
                x = cx + math.cos(angle) * arc_r_x
                y = top + math.sin(angle) * arc_r_y * 2
                x = max(EW//2, min(SCREEN_W - EW//2, x))
                positions.append((x, y))

        elif formation == "pincer":
            # Two columns coming from left and right edges
            half      = count // 2
            spacing_y = EH
            for i in range(half):
                x = EW // 2 + i * EW
                y = top + (i % 3) * EH
                positions.append((x, y))
            for i in range(count - half):
                x = SCREEN_W - EW // 2 - i * EW
                y = top + (i % 3) * EH
                positions.append((x, y))

        return positions

    def _spawn_group(self, formation, count):
        img=self._get_enemy_image(self.wave_num)
        for (x,y) in self._formation_positions(formation,count):
            self.enemies.append(Enemy(x,y,img,self.wave_num))
        total=len(self.current_plan)
        self._show_wave_msg(
            f"Wave {self.wave_num}  Sub-wave {self.sub_wave_idx+1}/{total}   [{count} enemies]")

    def _spawn_boss(self):
        self.boss=Boss(self.boss_img_base,self.wave_num)
        self.boss_active=True
        self._show_wave_msg(f"!! BOSS INCOMING  -  WAVE {self.wave_num} !!",220)

    def _next_wave(self):
        self.wave_num+=1; self.sub_wave_idx=0
        self.boss_active=False; self.boss_defeated=False; self.boss=None
        if self.wave_num > 5:          # 5 waves completed → victory
            self.state = "victory"
            self.hs_rank = self.hs_mgr.add(
                self.player.score, self.kill_count, self.wave_num - 1)
            return
        self.current_plan=build_wave_plan(self.wave_num)
        self.spawn_delay=FPS*3
        self._show_wave_msg(
            f">> WAVE {self.wave_num} <<  [{len(self.current_plan)} sub-waves]",200)

    # ── Powerups / bombs 

    def _kill_enemy(self, enemy):
        self.explosions.append(Explosion(enemy.x,enemy.y,(0,160,255),35))
        if self.explode_sfx: self.explode_sfx.play()
        self.player.score+=100; self.kill_count+=1
        if random.random()<0.20:
            self.powerups.append(Powerup(enemy.x,enemy.y,random.choice(POWERUP_TYPES)))
        enemy.alive=False

    def _apply_powerup(self, kind):
        msgs={"health":"+30 HP","shield":"+SHIELD","rapidfire":"RAPID FIRE!",
              "trishot":"TRI-SHOT!","bomb":"BOMB +1"}
        if kind=="health":    self.player.hp=min(self.player.max_hp,self.player.hp+30)
        elif kind=="shield":  self.player.shield=min(60,self.player.shield+25)
        elif kind=="rapidfire":self.player.rapidfire=FPS*8
        elif kind=="trishot": self.player.trishot=FPS*8
        elif kind=="bomb":    self.player.bombs+=1
        self._show_wave_msg(msgs[kind],90)

    def _use_bomb(self):
        if self.player.bombs<=0: return
        self.player.bombs-=1
        self.enemy_bullets.clear()
        for e in list(self.enemies):
            e.hp-=90
            if e.hp<=0: self._kill_enemy(e)
        if self.boss: self.boss.hp-=150
        self.explosions.append(Explosion(SCREEN_W//2,SCREEN_H//2,(255,200,0),100))
        self._show_wave_msg("BOMB!",80)

    # ── Update 

    def update(self):
        dt=1/FPS
        for s in self.stars:   s.update()
        for n in self.nebulae: n.update()
        if self.state!="playing": return

        # Spawn delay countdown
        if self.spawn_delay>0:
            self.spawn_delay-=1
            if self.spawn_delay==0: self._start_sub_wave()
            return

        keys=pygame.key.get_pressed()
        self.player.update(keys)
        if keys[pygame.K_SPACE]:
            self.player.shoot(self.player_bullets, self.laser_sfx)

        for e in self.enemies:
            e.update(self.enemy_bullets, self.player.x, self.player.y)

        # ── Enemy-enemy collision separation 
        # Each enemy has a circular radius; push overlapping pairs apart
        # and reflect their movement angles so they bounce off each other.
        enemies = self.enemies
        n = len(enemies)
        for i in range(n):
            a = enemies[i]
            ra = (a.image.get_width() + a.image.get_height()) // 4  # avg half-size
            for j in range(i + 1, n):
                b = enemies[j]
                rb = (b.image.get_width() + b.image.get_height()) // 4
                min_dist = ra + rb          # minimum centre distance
                dx = b.x - a.x
                dy = b.y - a.y
                dist = math.hypot(dx, dy)
                if dist < min_dist and dist > 0:
                    # Overlap amount
                    overlap = min_dist - dist
                    # Push each enemy half the overlap in opposite directions
                    nx = dx / dist          # normalised direction a->b
                    ny = dy / dist
                    push = overlap / 2.0 + 1.0
                    a.x -= nx * push
                    a.y -= ny * push
                    b.x += nx * push
                    b.y += ny * push
                    # Reflect movement angles (elastic-like bounce)
                    # Flip the component along the collision normal
                    ax = math.cos(a.move_angle)
                    ay = math.sin(a.move_angle)
                    dot_a = ax*nx + ay*ny
                    a.move_angle = math.atan2(ay - 2*dot_a*ny,
                                              ax - 2*dot_a*nx)
                    bx = math.cos(b.move_angle)
                    by_ = math.sin(b.move_angle)
                    dot_b = bx*(-nx) + by_*(-ny)
                    b.move_angle = math.atan2(by_ - 2*dot_b*(-ny),
                                              bx  - 2*dot_b*(-nx))
                    # Clamp positions inside play area after push
                    for e in (a, b):
                        ew2 = e.image.get_width()  // 2
                        eh2 = e.image.get_height() // 2
                        e.x = max(float(ew2), min(float(SCREEN_W - ew2), e.x))
                        e.y = max(float(eh2 + 10), min(SCREEN_H * 0.52, e.y))

        if self.boss_active and self.boss:
            self.boss.update(self.enemy_bullets, self.player.x, self.player.y)

        for b in self.player_bullets: b.update()
        for b in self.enemy_bullets:  b.update()
        for p in self.powerups:       p.update()
        for ex in self.explosions:    ex.update(dt)
        self.explosions=[e for e in self.explosions if e.alive]

        # Player bullets vs enemies
        for b in self.player_bullets:
            if not b.alive: continue
            for e in self.enemies:
                if e.alive and b.rect.colliderect(e.rect):
                    e.hp-=b.dmg; b.alive=False
                    if e.hp<=0: self._kill_enemy(e)
                    break
            if b.alive and self.boss_active and self.boss and b.rect.colliderect(self.boss.rect):
                self.boss.hp-=b.dmg; b.alive=False
                if self.boss.hp<=0:
                    self.explosions.append(Explosion(self.boss.x,self.boss.y,(255,60,0),120))
                    if self.explode_sfx: self.explode_sfx.play()
                    self.player.score+=5000+self.wave_num*1000
                    self.boss_active=False; self.boss_defeated=True; self.boss=None
                    self._next_wave()

        # Enemy bullets vs player
        pr=self.player.rect
        for b in self.enemy_bullets:
            if b.alive and b.rect.colliderect(pr):
                self.player.take_damage(b.dmg); b.alive=False
                if not self.player.alive:
                    self.state="gameover"
                    self.hs_rank = self.hs_mgr.add(
                        self.player.score, self.kill_count, self.wave_num)

        # Powerups
        for p in self.powerups:
            if p.alive and p.rect.colliderect(pr):
                self._apply_powerup(p.kind); p.alive=False

        # Cull
        self.player_bullets=[b for b in self.player_bullets if b.alive]
        self.enemy_bullets =[b for b in self.enemy_bullets  if b.alive]
        self.enemies       =[e for e in self.enemies        if e.alive]
        self.powerups      =[p for p in self.powerups       if p.alive]

        # Wave progression
        if (not self.boss_active and not self.boss_defeated
                and len(self.enemies)==0 and self.spawn_delay==0):
            if self.sub_wave_idx < len(self.current_plan):
                self.spawn_delay=FPS*2
            else:
                self._spawn_boss()

        if self.wave_msg_timer>0: self.wave_msg_timer-=1

    # ── Draw 

    def draw(self):
        surf=self.screen; surf.fill(DARK_BG)
        for n in self.nebulae: n.draw(surf)
        for s in self.stars:   s.draw(surf)
        for p in self.powerups:  p.draw(surf)
        for e in self.enemies:   e.draw(surf)
        if self.boss_active and self.boss:
            self.boss.draw(surf); self.boss.draw_hud(surf)
        for b in self.player_bullets: b.draw(surf)
        for b in self.enemy_bullets:  b.draw(surf)
        self.player.draw(surf)
        for ex in self.explosions: ex.draw(surf)
        self._draw_hud(surf)
        if self.wave_msg_timer>0: self._draw_wave_msg(surf)
        if self.state=="gameover":
            rank_line = self._rank_line()
            self._draw_end_screen(surf, "GAME OVER", NEON_RED,
                f"Score: {self.player.score:,}",
                f"Kills: {self.kill_count}   Wave: {self.wave_num}",
                rank_line,
                "R - Restart     ESC - Home")
        elif self.state=="victory":
            rank_line = self._rank_line()
            self._draw_end_screen(surf, "VICTORY!", NEON_GREEN,
                "All Waves Conquered!",
                f"Final Score: {self.player.score:,}",
                f"Total Kills: {self.kill_count}",
                rank_line,
                "R - Play Again   ESC - Home")
        elif self.state=="paused":
            self._draw_paused(surf)
        pygame.display.flip()

    def _draw_hud(self, surf):
        draw_text(surf,f"SCORE  {self.player.score:,}",13,SCREEN_W-14,SCREEN_H-22,WHITE,anchor="bottomright")
        draw_text(surf,f"WAVE  {self.wave_num}",12,SCREEN_W-14,SCREEN_H-40,(180,220,255),anchor="bottomright")
        # Best score
        if self.hs_mgr.best > 0:
            best_col = NEON_YELLOW if self.player.score >= self.hs_mgr.best else (120,120,80)
            draw_text(surf,f"BEST  {self.hs_mgr.best:,}",11,SCREEN_W-14,SCREEN_H-56,best_col,anchor="bottomright")
        draw_text(surf,f"ENEMIES  {len(self.enemies)}",11,SCREEN_W//2,SCREEN_H-16,(200,200,255),anchor="midbottom")
        draw_text(surf,"SPACE:Shoot   WASD/Arrows:Move   B:Bomb   P:Pause   ESC:Home",
                  9,SCREEN_W//2,3,(80,80,110),anchor="midtop")
        self.player.draw_hud(surf)

    def _draw_wave_msg(self, surf):
        font=pygame.font.SysFont("consolas",28,bold=True)
        shadow=font.render(self.wave_msg,True,BLACK)
        text  =font.render(self.wave_msg,True,NEON_YELLOW)
        cx,cy=SCREEN_W//2,SCREEN_H//2
        surf.blit(shadow,shadow.get_rect(center=(cx+2,cy+2)))
        surf.blit(text,  text.get_rect(center=(cx,cy)))

    def _draw_overlay(self, surf, title, title_color, *lines):
        dim=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        dim.fill((0,0,0,155)); surf.blit(dim,(0,0))
        box_h=70+len(lines)*36; box_w=540
        bx=SCREEN_W//2-box_w//2; by=SCREEN_H//2-box_h//2
        pygame.draw.rect(surf,(12,4,4),(bx,by,box_w,box_h),border_radius=14)
        pygame.draw.rect(surf,title_color,(bx,by,box_w,box_h),2,border_radius=14)
        draw_text(surf,title,42,SCREEN_W//2,by+12,title_color,anchor="midtop",bold=True)
        for i,line in enumerate(lines):
            draw_text(surf,line,16,SCREEN_W//2,by+62+i*34,WHITE,anchor="midtop")

    def _rank_line(self) -> str:
        """Human-readable rank string for the end-screen."""
        r = self.hs_rank
        if r is None:
            return ""
        if r == 1:
            return "★  NEW HIGH SCORE  ★"
        suffix = {1:"st",2:"nd",3:"rd"}.get(r if r<=3 else 0,"th")
        return f"Rank #{r}{suffix} on the leaderboard"

    def _draw_end_screen(self, surf, title, title_color, *lines):
        """
        Draws the semi-transparent end overlay with summary text AND
        a leaderboard panel below / beside it.
        """
        dim=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        dim.fill((0,0,0,165)); surf.blit(dim,(0,0))

        # ── summary box (left/centre of screen) ──
        valid_lines = [l for l in lines if l]
        box_h = 70 + len(valid_lines)*34
        box_w = 500
        bx = SCREEN_W//4 - box_w//2
        by = SCREEN_H//2 - box_h//2

        pygame.draw.rect(surf,(8,4,18),(bx,by,box_w,box_h),border_radius=14)
        pygame.draw.rect(surf,title_color,(bx,by,box_w,box_h),2,border_radius=14)
        draw_text(surf,title,40,bx+box_w//2,by+12,title_color,anchor="midtop",bold=True)

        rank_line = valid_lines[valid_lines.index(self._rank_line())
                                ] if self._rank_line() in valid_lines else None
        for i,line in enumerate(valid_lines):
            is_rank = (line == self._rank_line() and line != "")
            col = NEON_YELLOW if is_rank else WHITE
            draw_text(surf,line,15,bx+box_w//2,by+58+i*34,col,
                      anchor="midtop", bold=is_rank)

        # ── leaderboard panel (right side) ──
        lb_x = SCREEN_W//2 + 10
        lb_y = SCREEN_H//2 - 140
        self.hs_mgr.draw_leaderboard(surf, lb_x, lb_y,
                                     highlight_score=self.player.score)

    def _draw_paused(self, surf):
        dim=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        dim.fill((0,0,0,130)); surf.blit(dim,(0,0))
        bx,by=SCREEN_W//2-170,SCREEN_H//2-62
        pygame.draw.rect(surf,(0,0,45),(bx,by,340,125),border_radius=12)
        draw_text(surf,"PAUSED",38,SCREEN_W//2,by+12,NEON_YELLOW,anchor="midtop",bold=True)
        draw_text(surf,"Press P to Resume",15,SCREEN_W//2,by+68,(180,180,180),anchor="midtop")

    # ── Event / Run ──────────────────────────────────────────────────────────

    def handle_event(self, event):
        if event.type==pygame.KEYDOWN:
            if event.key==pygame.K_ESCAPE: return "home"
            if event.key==pygame.K_p:
                if   self.state=="playing": self.state="paused"
                elif self.state=="paused":  self.state="playing"
            if event.key==pygame.K_b and self.state=="playing":
                self._use_bomb()
            if event.key==pygame.K_r and self.state in ("gameover","victory"):
                self.reset()
        return "continue"

    def run(self):
        """Returns 'home' to go back, or 'quit'."""
        # Switch to game background music (cross-fades from home music)
        play_music(BG_GAME_MUS, volume=0.50)
        while True:
            for event in pygame.event.get():
                if event.type==pygame.QUIT: return "quit"
                result=self.handle_event(event)
                if result=="home": return "home"
            self.update()
            self.draw()
            self.clock.tick(FPS)


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    # pre_init MUST come before pygame.init() to take effect
    pygame.mixer.pre_init(44100, -16, 2, 2048)
    pygame.init()
    pygame.font.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption(TITLE)

    hs_mgr = HighScoreManager()   # load persisted scores from disk

    # Load assets once
    try:
        player_img = load_image(PLAYER_IMG)
        pygame.display.set_icon(
            pygame.transform.smoothscale(player_img,(32,32)))
    except Exception as e:
        print(f"Warning: {e}")
        pygame.quit(); sys.exit(1)

    game = Game(screen, hs_mgr)

    while True:
        # ── Home screen ──
        home = HomeScreen(screen, game.player_img_base, hs_mgr)
        action = home.run()
        if action == "quit":
            break

        # ── Game ──
        game.reset()
        result = game.run()
        if result == "quit":
            break
        # result == "home"  -> loop back to home screen (home music restarts there)

    stop_music(fade_ms=800)
    pygame.time.wait(900)   # let music finish fading before exit
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()