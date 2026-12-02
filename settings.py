"""General settings: constants, key bindings, scores and level configuration.

Everything you may want to tweak (speeds, points, level difficulty) lives here,
so the rest of the code does not contain "magic numbers".
"""
import os

import pygame

# --- Paths ---
# Folder where this file lives; every other path is built from it so the game
# works no matter which directory it is launched from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
# Saved progress (completed levels + high score). Created automatically.
PROGRESS_FILE = os.path.join(BASE_DIR, "progress.json")

# --- Screen ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60  # frames per second cap

# --- Colors (R, G, B) ---
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
YELLOW = (255, 220, 60)
GRAY = (130, 130, 140)
COLOR_J1 = (70, 130, 255)    # Player 1 (blue)
COLOR_J2 = (70, 220, 100)    # Player 2 (green)
COLOR_BALA_J = (120, 255, 255)      # player bullets (cyan)
COLOR_BALA_ENEMIGA = (255, 90, 60)  # enemy bullets (red-orange)

# --- Players ---
PLAYER_LIVES = 3              # lives per player
PLAYER_COOLDOWN = 0.28        # seconds between two shots
PLAYER_INVULNERABLE = 1.5     # seconds of invulnerability after taking damage
BULLET_SPEED = 620            # player bullet speed, in pixels per second
MIN_SPEED, MAX_SPEED = 2, 12  # speed limits for Player 1 (keys M / N)

# Player 1: ARROW KEYS + right Ctrl or right Shift.  Player 2: WASD + SPACE.
# "disparo" is a tuple because a player may have several shoot keys.
TECLAS_J1 = {
    "arriba": pygame.K_UP, "abajo": pygame.K_DOWN,
    "izquierda": pygame.K_LEFT, "derecha": pygame.K_RIGHT,
    "disparo": (pygame.K_RCTRL, pygame.K_RSHIFT),
}
TECLAS_J2 = {
    "arriba": pygame.K_w, "abajo": pygame.K_s,
    "izquierda": pygame.K_a, "derecha": pygame.K_d,
    "disparo": (pygame.K_SPACE,),
}

# --- Meteors ---
# Size tier 3 = large, 2 = medium, 1 = small. Each meteor gets a random
# diameter inside the range of its tier.
TAMANOS_METEORITO = {3: (56, 72), 2: (36, 48), 1: (20, 28)}
PUNTOS_METEORITO = {3: 10, 2: 20, 1: 30}   # extra points for shooting one (small = harder = more)
PUNTOS_ESQUIVAR = 1                        # points for letting a meteor pass without being hit
INTERVALO_BAJADA = 0.05                    # every 10 meteors the spawn interval drops by 50 ms

# --- Enemy ships ---
ENEMIGO_VIDA = 3              # hits needed to destroy one
ENEMIGO_MAX = 2               # maximum enemy ships on screen at once
ENEMIGO_VEL_X = 110           # sideways patrol speed (px/s)
ENEMIGO_VEL_ENTRADA = 120     # speed when entering/leaving the screen (px/s)
ENEMIGO_PERMANENCIA = 14      # seconds on screen before it flies away
PUNTOS_ENEMIGO = 50           # points for destroying one

# --- Levels ---
LEVEL_DURATION = 90           # seconds to survive to beat a level (1 min 30 s)

# Per-level configuration:
#   fondo                    -> background image file
#   meteorito_intervalo      -> seconds between meteors at the start of the level
#   meteorito_intervalo_min  -> the interval can never go below this
#   meteorito_vel            -> (min, max) falling speed in px/s
#   enemigo_cada             -> seconds between enemy ship spawns
#   enemigo_cadencia         -> seconds between shots of an enemy ship
#   enemigo_apunta           -> True: enemy aims at the player, False: shoots straight down
#   enemigo_vel_bala         -> enemy bullet speed in px/s
LEVELS = {
    1: {"nombre": "Cinturón tranquilo", "fondo": "fondo_1.png",
        "meteorito_intervalo": 1.2, "meteorito_intervalo_min": 0.60, "meteorito_vel": (130, 260),
        "enemigo_cada": 20, "enemigo_cadencia": 2.2, "enemigo_apunta": False, "enemigo_vel_bala": 240},
    2: {"nombre": "Lluvia de rocas", "fondo": "fondo_2.png",
        "meteorito_intervalo": 1.0, "meteorito_intervalo_min": 0.50, "meteorito_vel": (160, 320),
        "enemigo_cada": 14, "enemigo_cadencia": 1.8, "enemigo_apunta": False, "enemigo_vel_bala": 280},
    3: {"nombre": "Zona enemiga", "fondo": "fondo_3.png",
        "meteorito_intervalo": 0.85, "meteorito_intervalo_min": 0.40, "meteorito_vel": (190, 370),
        "enemigo_cada": 10, "enemigo_cadencia": 1.5, "enemigo_apunta": True, "enemigo_vel_bala": 320},
    4: {"nombre": "Tormenta final", "fondo": "fondo_4.png",
        "meteorito_intervalo": 0.70, "meteorito_intervalo_min": 0.30, "meteorito_vel": (230, 430),
        "enemigo_cada": 7, "enemigo_cadencia": 1.2, "enemigo_apunta": True, "enemigo_vel_bala": 360},
}
