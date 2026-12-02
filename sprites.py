"""All game objects (sprites) and the scrolling background.

Ships, meteors, bullets and explosions are drawn from code, so the game does
not depend on external images except for the background and the star layers.

Movement convention: every moving object keeps a float position (`pos`) and a
velocity in pixels per second, and is advanced with `dt` (seconds since the
last frame). The integer `rect` is only updated from `pos` for drawing and
collisions, so slow speeds do not get lost to rounding.
"""
import math
import random

import pygame

from settings import *

# Rectangle covering the whole screen; used to detect objects that left it.
PANTALLA_RECT = pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)


# ====================================================================
#  SURFACE DRAWING (all graphics are generated here)
# ====================================================================
def crear_nave(color, size=(40, 40)):
    """Player ship: triangular body, cockpit and engine flame."""
    w, h = size
    # SRCALPHA gives the surface a transparent background (per-pixel alpha).
    surf = pygame.Surface(size, pygame.SRCALPHA)
    # Four points: nose, right wing, tail notch, left wing.
    cuerpo = [(w // 2, 0), (w - 2, h - 6), (w // 2, h - 14), (2, h - 6)]
    # Outline color = the same color but darker.
    oscuro = tuple(max(0, c - 90) for c in color)
    pygame.draw.polygon(surf, color, cuerpo)
    pygame.draw.polygon(surf, oscuro, cuerpo, 2)
    # Cockpit (light blue oval) and engine flame (orange triangle).
    pygame.draw.ellipse(surf, (200, 230, 255), pygame.Rect(w // 2 - 5, h // 2 - 10, 10, 16))
    pygame.draw.polygon(surf, (255, 160, 0), [(w // 2 - 6, h - 12), (w // 2 + 6, h - 12), (w // 2, h)])
    return surf


def crear_nave_enemiga(size=(58, 38)):
    """Enemy ship: oval hull, glass dome and a row of lights (a flying saucer)."""
    w, h = size
    surf = pygame.Surface(size, pygame.SRCALPHA)
    # Hull (purple) with a darker outline.
    pygame.draw.ellipse(surf, (150, 60, 170), pygame.Rect(0, h // 3, w, h * 2 // 3))
    pygame.draw.ellipse(surf, (90, 30, 110), pygame.Rect(0, h // 3, w, h * 2 // 3), 2)
    # Dome (light blue) with outline.
    pygame.draw.ellipse(surf, (120, 220, 255), pygame.Rect(w // 2 - 13, 1, 26, h // 2 + 4))
    pygame.draw.ellipse(surf, (60, 120, 160), pygame.Rect(w // 2 - 13, 1, 26, h // 2 + 4), 2)
    # Five yellow lights spread evenly along the hull.
    for i in range(5):
        pygame.draw.circle(surf, (255, 230, 90), (10 + i * (w - 20) // 4, h * 2 // 3 + 2), 3)
    return surf


def crear_roca(diametro):
    """Irregular rock: a polygon with random radii plus craters, on a transparent background."""
    surf = pygame.Surface((diametro, diametro), pygame.SRCALPHA)
    c = diametro / 2  # center of the surface
    n = random.randint(9, 13)  # number of vertices of the rock outline
    puntos = []
    for i in range(n):
        # Vertices are spread around a circle with a small random angle jitter...
        ang = 2 * math.pi * i / n + random.uniform(-0.15, 0.15)
        # ...and a random radius, which makes the outline lumpy.
        r = c * random.uniform(0.72, 1.0)
        puntos.append((c + r * math.cos(ang), c + r * math.sin(ang)))
    # Brownish-gray body; `base` is random so no two rocks look the same.
    base = random.randint(105, 140)
    pygame.draw.polygon(surf, (base, base - 15, base - 35), puntos)
    # 2-4 darker craters, kept near the center so they stay inside the polygon.
    for _ in range(random.randint(2, 4)):
        radio = max(2, int(random.uniform(0.08, 0.18) * diametro))
        dist = random.uniform(0, 0.35) * diametro
        ang = random.uniform(0, 2 * math.pi)
        centro = (int(c + dist * math.cos(ang)), int(c + dist * math.sin(ang)))
        pygame.draw.circle(surf, (base - 40, base - 50, base - 60), centro, radio)
    # Dark outline on top.
    pygame.draw.polygon(surf, (base - 60, base - 70, base - 80), puntos, 2)
    return surf


# ====================================================================
#  PLAYER
# ====================================================================
class Player(pygame.sprite.Sprite):
    def __init__(self, x, y, color, teclas, nombre):
        super().__init__()
        self.nombre = nombre    # label shown in the HUD ("J1" / "J2")
        self.color = color
        self.teclas = teclas    # key bindings (see settings.TECLAS_J1 / J2)
        self.imagen_normal = crear_nave(color)
        # Fully transparent image, swapped in and out to make the ship blink.
        self.imagen_vacia = pygame.Surface(self.imagen_normal.get_size(), pygame.SRCALPHA)
        self.image = self.imagen_normal
        self.rect = self.image.get_rect(topleft=(x, y))
        # Pixel mask of the ship: used for precise collisions.
        self.mask = pygame.mask.from_surface(self.imagen_normal)
        # Tiny version of the ship, used to draw the remaining lives in the HUD.
        self.icono = pygame.transform.scale(self.imagen_normal, (18, 18))
        self.pos = pygame.Vector2(self.rect.center)  # float position (center of the ship)
        self.speed = 5           # initial speed (pixels per frame at 60 FPS)
        self.vidas = PLAYER_LIVES
        self.invulnerable = 0.0  # seconds of invulnerability left
        self.enfriamiento = 0.0  # seconds until the next shot is allowed

    def update(self, dt, keys):
        t = self.teclas
        # `speed` is expressed in pixels per frame at 60 FPS; multiplying by
        # 60 * dt keeps the same feel at any frame rate.
        paso = self.speed * 60 * dt
        if keys[t["izquierda"]]:
            self.pos.x -= paso
        if keys[t["derecha"]]:
            self.pos.x += paso
        if keys[t["arriba"]]:
            self.pos.y -= paso
        if keys[t["abajo"]]:
            self.pos.y += paso

        # CHALLENGE 1: keep the ship inside the screen. `pos` is the center,
        # so the limits are the screen edges minus half the ship size.
        mx, my = self.rect.width / 2, self.rect.height / 2
        self.pos.x = max(mx, min(SCREEN_WIDTH - mx, self.pos.x))
        self.pos.y = max(my, min(SCREEN_HEIGHT - my, self.pos.y))
        self.rect.center = (round(self.pos.x), round(self.pos.y))

        # Timers: shot cooldown and blinking while invulnerable.
        if self.enfriamiento > 0:
            self.enfriamiento -= dt
        if self.invulnerable > 0:
            self.invulnerable -= dt
            # Alternate visible/invisible every 0.1 s.
            self.image = self.imagen_vacia if int(self.invulnerable * 10) % 2 == 0 else self.imagen_normal
        else:
            self.image = self.imagen_normal

    def disparar(self, keys):
        """Return a new Bullet if a shoot key is held and the cooldown is over, else None."""
        if self.enfriamiento > 0 or not any(keys[k] for k in self.teclas["disparo"]):
            return None
        self.enfriamiento = PLAYER_COOLDOWN
        # The bullet starts at the nose of the ship and flies upwards (negative y).
        return Bullet((self.rect.centerx, self.rect.top), (0, -BULLET_SPEED), COLOR_BALA_J)

    def recibir_dano(self):
        """Remove one life. Returns False if the hit did not count (invulnerable or dead)."""
        if self.invulnerable > 0 or self.vidas <= 0:
            return False
        self.vidas -= 1
        self.invulnerable = PLAYER_INVULNERABLE  # grace period so one crash is not several hits
        return True


# ====================================================================
#  BULLETS
# ====================================================================
class Bullet(pygame.sprite.Sprite):
    def __init__(self, centro, velocidad, color, enemiga=False):
        super().__init__()
        if enemiga:   # enemy bullet: round orb (it can travel diagonally)
            self.image = pygame.Surface((12, 12), pygame.SRCALPHA)
            pygame.draw.circle(self.image, color, (6, 6), 6)
            pygame.draw.circle(self.image, WHITE, (6, 6), 2)  # bright core
        else:         # player bullet: vertical laser
            self.image = pygame.Surface((6, 18), pygame.SRCALPHA)
            pygame.draw.ellipse(self.image, color, self.image.get_rect())
            pygame.draw.ellipse(self.image, WHITE, pygame.Rect(2, 3, 2, 10))  # bright core
        self.rect = self.image.get_rect(center=(round(centro[0]), round(centro[1])))
        self.mask = pygame.mask.from_surface(self.image)
        self.pos = pygame.Vector2(centro)
        self.vel = pygame.Vector2(velocidad)  # pixels per second

    def update(self, dt):
        self.pos += self.vel * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        # Remove the bullet once it has completely left the screen.
        if not PANTALLA_RECT.colliderect(self.rect):
            self.kill()


# ====================================================================
#  METEORS
# ====================================================================
class Meteor(pygame.sprite.Sprite):
    """A spinning meteor.

    Every frame the ORIGINAL image is rotated and its mask is rebuilt, so the
    collision follows the real shape of the rock as it turns.
    """

    def __init__(self, tam, centro, velocidad, es_fragmento=False):
        super().__init__()
        self.tam = tam                       # size tier: 3 large, 2 medium, 1 small
        self.es_fragmento = es_fragmento     # True if it came from a bigger meteor splitting
        diametro = random.randint(*TAMANOS_METEORITO[tam])  # CHALLENGE 2: random size
        # Keep the unrotated image: rotating an already-rotated image would
        # slowly distort it and make it grow.
        self.original = crear_roca(diametro)
        self.angulo = random.uniform(0, 360)
        # Random spin direction and speed, in degrees per second.
        self.giro = random.choice((-1, 1)) * random.uniform(40, 160)
        self.pos = pygame.Vector2(centro)
        self.vel = pygame.Vector2(velocidad)
        self._actualizar_imagen()

    def _actualizar_imagen(self):
        """Rotate the original, re-center the rect and rebuild the collision mask."""
        self.image = pygame.transform.rotate(self.original, self.angulo)
        # The rotated image is bigger than the original, so we re-center the rect.
        self.rect = self.image.get_rect(center=(round(self.pos.x), round(self.pos.y)))
        # The mask marks which pixels are solid -> pixel-perfect collisions.
        self.mask = pygame.mask.from_surface(self.image)

    def update(self, dt):
        self.angulo = (self.angulo + self.giro * dt) % 360
        self.pos += self.vel * dt
        self._actualizar_imagen()

    def partir(self):
        """Return 2 smaller fragments that fly out diagonally (none if already the smallest)."""
        if self.tam <= 1:
            return []
        hijos = []
        for signo in (-1, 1):  # -1 = left fragment, +1 = right fragment
            # Parent velocity turned 25-45 degrees to one side, slightly faster.
            vel = self.vel.rotate(signo * random.uniform(25, 45)) * random.uniform(1.0, 1.25)
            # Start each piece a bit to the side so they do not overlap.
            desplazamiento = pygame.Vector2(signo * self.rect.width * 0.25, 0)
            hijos.append(Meteor(self.tam - 1, self.pos + desplazamiento, vel, es_fragmento=True))
        return hijos


# ====================================================================
#  ENEMY SHIP
# ====================================================================
class EnemyShip(pygame.sprite.Sprite):
    def __init__(self, x, y_objetivo, cadencia, apunta, vel_bala):
        super().__init__()
        self.imagen_normal = crear_nave_enemiga()
        # White-ish copy shown for a moment when the ship is hit: adding gray to
        # the RGB channels (BLEND_RGB_ADD) lightens it without touching alpha.
        self.imagen_golpe = self.imagen_normal.copy()
        self.imagen_golpe.fill((90, 90, 90, 0), special_flags=pygame.BLEND_RGB_ADD)
        self.image = self.imagen_normal
        self.pos = pygame.Vector2(x, -40)  # starts just above the screen
        self.rect = self.image.get_rect(center=(round(x), -40))
        self.mask = pygame.mask.from_surface(self.imagen_normal)
        self.y_objetivo = y_objetivo       # height where it stops descending and starts patrolling
        self.direccion = random.choice((-1, 1))  # patrol direction: -1 left, +1 right
        self.cadencia = cadencia           # seconds between shots
        self.espera_disparo = random.uniform(0.8, cadencia)  # time until its first shot
        self.apunta = apunta               # aim at the player or shoot straight down
        self.vel_bala = vel_bala
        self.vida = ENEMIGO_VIDA
        self.destello = 0.0                # seconds of hit-flash left
        self.tiempo = 0.0                  # seconds since it appeared

    def recibir_golpe(self, cantidad=1):
        """Take damage and flash. Returns True if the ship is now destroyed."""
        self.vida -= cantidad
        self.destello = 0.1
        return self.vida <= 0

    def update(self, dt, objetivos):
        """Move the ship. Returns a Bullet if it fires during this frame, else None."""
        self.tiempo += dt
        if self.destello > 0:
            self.destello -= dt
        self.image = self.imagen_golpe if self.destello > 0 else self.imagen_normal

        # Stayed too long: fly away through the top of the screen.
        if self.tiempo > ENEMIGO_PERMANENCIA:
            self.pos.y -= ENEMIGO_VEL_ENTRADA * dt
            self.rect.center = (round(self.pos.x), round(self.pos.y))
            if self.rect.bottom < 0:
                self.kill()
            return None

        if self.pos.y < self.y_objetivo:
            # Phase 1: enter the screen moving down.
            self.pos.y += ENEMIGO_VEL_ENTRADA * dt
        else:
            # Phase 2: patrol from side to side, bouncing at the margins.
            self.pos.x += self.direccion * ENEMIGO_VEL_X * dt
            if self.pos.x < 50:
                self.pos.x, self.direccion = 50, 1
            elif self.pos.x > SCREEN_WIDTH - 50:
                self.pos.x, self.direccion = SCREEN_WIDTH - 50, -1
        self.rect.center = (round(self.pos.x), round(self.pos.y))

        # Shooting timer. Only shoots once the ship is visible on screen.
        self.espera_disparo -= dt
        if self.espera_disparo <= 0 and self.rect.bottom > 0:
            self.espera_disparo = self.cadencia
            return self._disparar(objetivos)
        return None

    def _disparar(self, objetivos):
        """Create an enemy bullet, aimed at the nearest player if `apunta` is set."""
        origen = pygame.Vector2(self.rect.midbottom)
        direccion = pygame.Vector2(0, 1)  # default: straight down
        if self.apunta and objetivos:
            # Pick the nearest living player and point the shot at him.
            objetivo = min(objetivos, key=lambda p: origen.distance_to(p.pos))
            d = objetivo.pos - origen
            if d.length() > 1:
                direccion = d.normalize()  # unit vector: only the direction, not the length
        return Bullet(origen, direccion * self.vel_bala, COLOR_BALA_ENEMIGA, enemiga=True)


# ====================================================================
#  EXPLOSION
# ====================================================================
class Explosion(pygame.sprite.Sprite):
    """Fireball that grows and fades out, with a few flying sparks (purely visual)."""
    DURACION = 0.45  # seconds the explosion lasts

    def __init__(self, centro, radio=30):
        super().__init__()
        self.R = int(radio)  # maximum radius
        self.t = 0.0         # time elapsed
        # 8 sparks, each with a random direction (angle) and maximum distance.
        self.chispas = [(random.uniform(0, 2 * math.pi), random.uniform(0.5, 0.95) * self.R) for _ in range(8)]
        self.image = pygame.Surface((self.R * 2, self.R * 2), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(round(centro[0]), round(centro[1])))

    def update(self, dt):
        self.t += dt
        if self.t >= self.DURACION:
            self.kill()
            return
        p = self.t / self.DURACION  # progress from 0 (start) to 1 (end)
        alpha = int(255 * (1 - p))  # fades out as it progresses
        surf = pygame.Surface((self.R * 2, self.R * 2), pygame.SRCALPHA)
        radio = max(2, int(self.R * (0.3 + 0.7 * p)))  # the fireball grows
        # Orange outer ball and a yellow core that shrinks as time goes by.
        pygame.draw.circle(surf, (255, 120, 20, alpha), (self.R, self.R), radio)
        pygame.draw.circle(surf, (255, 220, 80, alpha), (self.R, self.R), max(1, int(radio * 0.6 * (1 - p))))
        # Sparks move away from the center as the explosion progresses.
        for ang, vel in self.chispas:
            d = vel * p
            pos = (int(self.R + math.cos(ang) * d), int(self.R + math.sin(ang) * d))
            pygame.draw.circle(surf, (255, 200, 100, alpha), pos, 2)
        self.image = surf


# ====================================================================
#  SCROLLING BACKGROUND
# ====================================================================
class FondoMovil:
    """Several layers that fall at different speeds (parallax effect).

    Each layer is (image, speed in px/s). The image has the same height as the
    screen and tiles seamlessly in vertical, so drawing it twice is enough.
    """

    def __init__(self, capas):
        # `offset` is how far the layer has scrolled down so far.
        self.capas = [{"imagen": img, "vel": vel, "offset": 0.0} for img, vel in capas]

    def update(self, dt):
        for capa in self.capas:
            # Modulo wraps the offset back to 0 after one image height -> infinite loop.
            capa["offset"] = (capa["offset"] + capa["vel"] * dt) % capa["imagen"].get_height()

    def dibujar(self, pantalla):
        for capa in self.capas:
            alto = capa["imagen"].get_height()
            y = int(capa["offset"])
            # One copy above the scroll line and one below it: together they
            # always cover the whole screen, whatever the offset is.
            pantalla.blit(capa["imagen"], (0, y - alto))
            pantalla.blit(capa["imagen"], (0, y))
