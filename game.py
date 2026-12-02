"""Spaceship-and-meteors game made with Pygame.  Run it with:  python game.py

File overview:
  - Helper functions/classes: asset generation, sounds and saved progress.
  - class Game: states (menu, playing, pause...), events, update, collisions,
    drawing and the main loop.
"""
import json
import os
import random

import pygame

from settings import *
from sprites import Bullet, EnemyShip, Explosion, FondoMovil, Meteor, Player

# Game states. Only one is active at a time (Game.estado) and it decides
# which events are handled, what gets updated and what gets drawn.
MENU, JUGANDO, PAUSA, GAME_OVER, NIVEL_COMPLETADO = "menu", "jugando", "pausa", "game_over", "nivel_completado"
TOTAL_NIVELES = len(LEVELS)


# ====================================================================
#  HELPERS: assets, sounds and saved progress
# ====================================================================
def asegurar_assets():
    """If the assets/ folder is missing, regenerate it with tools/generar_assets.py."""
    # Checking one image and one sound is enough to know whether assets exist.
    necesarios = [os.path.join(ASSETS_DIR, "images", "fondo_1.png"),
                  os.path.join(ASSETS_DIR, "sounds", "disparo.wav")]
    if all(os.path.exists(ruta) for ruta in necesarios):
        return
    try:
        # Imported here (not at the top) because it needs numpy and pillow,
        # which are only required when the assets have to be rebuilt.
        from tools.generar_assets import generar_todo
        generar_todo(ASSETS_DIR)
    except ImportError:
        print("Aviso: faltan los assets y no se pudieron generar (instala numpy y pillow).")


class Sonidos:
    """Loads the .wav files. If there is no sound card the game keeps running silently."""
    # Volume of each sound (0.0 - 1.0). The shot is quiet because it plays all the time.
    VOLUMENES = {"disparo": 0.35, "disparo_enemigo": 0.30, "explosion": 0.70, "dano": 0.80, "victoria": 0.70}

    def __init__(self):
        self.sonidos = {}
        # mixer.get_init() returns None when the audio device could not start.
        if not pygame.mixer.get_init():
            return
        for nombre, volumen in self.VOLUMENES.items():
            try:
                sonido = pygame.mixer.Sound(os.path.join(ASSETS_DIR, "sounds", nombre + ".wav"))
                sonido.set_volume(volumen)
                self.sonidos[nombre] = sonido
            except (pygame.error, FileNotFoundError):
                pass  # a missing sound is skipped instead of crashing the game

    def play(self, nombre):
        sonido = self.sonidos.get(nombre)
        if sonido:  # None when the sound could not be loaded
            sonido.play()


def cargar_progreso():
    """Read progress.json -> {"completados": [levels beaten], "high_score": int}."""
    datos = {}
    try:
        with open(PROGRESS_FILE, encoding="utf-8") as f:
            leido = json.load(f)
        if isinstance(leido, dict):
            datos = leido
    except (OSError, ValueError):
        pass  # no file yet, or it is corrupted: start from scratch
    try:
        # Keep only valid level numbers, without duplicates, sorted.
        completados = sorted({int(n) for n in datos.get("completados", []) if 1 <= int(n) <= TOTAL_NIVELES})
        record = max(0, int(datos.get("high_score", 0)))
    except (TypeError, ValueError):
        completados, record = [], 0
    return {"completados": completados, "high_score": record}


def guardar_progreso(progreso):
    """Write the progress to disk. Failing to save must never crash the game."""
    try:
        with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
            json.dump(progreso, f)
    except OSError:
        pass


# ====================================================================
#  GAME
# ====================================================================
class Game:
    def __init__(self):
        asegurar_assets()
        # pre_init must run before pygame.init(): mono, 16-bit, small buffer = low sound latency.
        pygame.mixer.pre_init(44100, -16, 1, 512)
        pygame.init()
        self.pantalla = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Meteoritos - Simple Pygame")
        self.reloj = pygame.time.Clock()
        # Three font sizes: normal, small and title.
        self.fuente = pygame.font.SysFont(None, 36)
        self.fuente_peq = pygame.font.SysFont(None, 24)
        self.fuente_grande = pygame.font.SysFont(None, 72)
        # Translucent black layer drawn over the game on pause / game over.
        self.velo = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.velo.fill((0, 0, 0, 150))

        self.sonidos = Sonidos()
        self.imagenes = {}                                   # image cache (name -> Surface)
        self.progreso = cargar_progreso()
        self.high_score = self.progreso["high_score"]        # CHALLENGE 9: high score
        self.num_jugadores = 2                               # 1 or 2 players (TAB in the menu)
        self.nivel_menu = 1                                  # level highlighted in the menu
        self.mensaje, self.mensaje_t = "", 0.0               # temporary message and its remaining time
        self.corriendo = True                                # False -> exit the main loop
        self.estado = MENU
        self.nivel = 1
        self.jugadores = []
        self._crear_grupos()
        self.fondo = self.crear_fondo(1)
        self.puntos = 0
        self.tiempo_nivel = 0.0

    # ------------------------------------------------------------ setup
    def cargar_imagen(self, nombre, alpha):
        """Load (and cache) an image from assets/images; fall back to a flat color if it fails."""
        if nombre not in self.imagenes:
            try:
                img = pygame.image.load(os.path.join(ASSETS_DIR, "images", nombre))
                # convert()/convert_alpha() make blitting much faster.
                img = img.convert_alpha() if alpha else img.convert()
            except (pygame.error, FileNotFoundError):
                img = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA if alpha else 0)
                if not alpha:
                    img.fill((10, 10, 30))
            self.imagenes[nombre] = img
        return self.imagenes[nombre]

    def crear_fondo(self, nivel):
        """Moving background: the level's nebula + two star layers at different speeds."""
        return FondoMovil([
            (self.cargar_imagen(LEVELS[nivel]["fondo"], alpha=False), 35),     # slowest = farthest
            (self.cargar_imagen("estrellas_lejanas.png", alpha=True), 80),
            (self.cargar_imagen("estrellas_cercanas.png", alpha=True), 170),   # fastest = closest
        ])

    def _crear_grupos(self):
        """Create empty sprite groups (also used to clear everything when a level starts)."""
        self.meteoritos = pygame.sprite.Group()
        self.balas_jugador = pygame.sprite.Group()
        self.balas_enemigas = pygame.sprite.Group()
        self.enemigos = pygame.sprite.Group()
        self.explosiones = pygame.sprite.Group()
        self.grupo_jugadores = pygame.sprite.Group()

    def esta_desbloqueado(self, nivel):
        """A level can be played if it is level 1 or the previous one has been beaten."""
        return nivel == 1 or (nivel - 1) in self.progreso["completados"]

    def iniciar_nivel(self, nivel):
        """Reset everything and start playing the given level (also used to restart)."""
        self.nivel = nivel
        self.cfg = LEVELS[nivel]  # shortcut to this level's settings
        self.fondo = self.crear_fondo(nivel)
        self._crear_grupos()
        self.jugadores = [Player(300, 500, COLOR_J1, TECLAS_J1, "J1")]          # Player 1 (blue): arrow keys
        if self.num_jugadores == 2:
            self.jugadores.append(Player(500, 500, COLOR_J2, TECLAS_J2, "J2"))  # Player 2 (green): WASD
        self.grupo_jugadores.add(self.jugadores)
        self.puntos = 0
        self.tiempo_nivel = 0.0
        self.intervalo_meteorito = self.cfg["meteorito_intervalo"]   # current spawn interval (it shrinks)
        self.temporizador_meteorito = 0.0                            # time since the last meteor spawned
        self.meteoritos_generados = 0
        self.temporizador_enemigo = self.cfg["enemigo_cada"] * 0.5   # first enemy comes earlier
        self.estado = JUGANDO

    def ir_al_menu(self):
        self.estado = MENU
        self.fondo = self.crear_fondo(1)
        self.nivel_menu = min(self.nivel_menu, TOTAL_NIVELES)

    def avisar(self, texto):
        """Show a temporary message in the menu (visible for 2.5 s)."""
        self.mensaje, self.mensaje_t = texto, 2.5

    # ------------------------------------------------------------ events
    def manejar_evento(self, evento):
        """Dispatch a single pygame event depending on the current state."""
        if evento.type == pygame.QUIT:  # window closed
            self.corriendo = False
        elif evento.type == pygame.KEYDOWN:
            if self.estado == MENU:
                self.tecla_menu(evento.key)
            elif self.estado in (JUGANDO, PAUSA):
                self.tecla_partida(evento.key)
            elif self.estado == GAME_OVER:
                if evento.key == pygame.K_r:                      # CHALLENGE 5: restart with R
                    self.iniciar_nivel(self.nivel)
                elif evento.key == pygame.K_ESCAPE:
                    self.ir_al_menu()
            elif self.estado == NIVEL_COMPLETADO:
                if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    if self.nivel < TOTAL_NIVELES:
                        self.iniciar_nivel(self.nivel + 1)        # go to the next level
                    else:
                        self.ir_al_menu()                         # it was the last level
                elif evento.key == pygame.K_r:
                    self.iniciar_nivel(self.nivel)                # replay this level
                elif evento.key == pygame.K_ESCAPE:
                    self.ir_al_menu()

    def tecla_menu(self, tecla):
        """Menu keys: navigate, play, change number of players, reset progress, quit."""
        if tecla in (pygame.K_UP, pygame.K_w):
            self.nivel_menu = max(1, self.nivel_menu - 1)
        elif tecla in (pygame.K_DOWN, pygame.K_s):
            self.nivel_menu = min(TOTAL_NIVELES, self.nivel_menu + 1)
        elif pygame.K_1 <= tecla <= pygame.K_1 + TOTAL_NIVELES - 1:
            # Number keys 1-4 jump straight to that level (their key codes are consecutive).
            self.nivel_menu = tecla - pygame.K_1 + 1
        elif tecla in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.esta_desbloqueado(self.nivel_menu):
                self.iniciar_nivel(self.nivel_menu)
            else:
                self.avisar(f"Nivel bloqueado: termina antes el nivel {self.nivel_menu - 1}")
        elif tecla == pygame.K_TAB:
            self.num_jugadores = 1 if self.num_jugadores == 2 else 2
        elif tecla == pygame.K_b:
            # Erase the completed levels (the high score is kept).
            self.progreso["completados"] = []
            guardar_progreso(self.progreso)
            self.nivel_menu = 1
            self.avisar("Progreso borrado")
        elif tecla == pygame.K_ESCAPE:
            self.corriendo = False

    def tecla_partida(self, tecla):
        """Keys while playing or paused: pause toggle, back to menu and P1 speed."""
        if tecla == pygame.K_ESCAPE:                              # CHALLENGE 4: pause with ESC
            self.estado = PAUSA if self.estado == JUGANDO else JUGANDO
        elif tecla == pygame.K_q and self.estado == PAUSA:
            self.ir_al_menu()
        elif tecla == pygame.K_m:                                 # CHALLENGE 8: change P1 speed
            self.jugadores[0].speed = min(MAX_SPEED, self.jugadores[0].speed + 1)
        elif tecla == pygame.K_n:
            self.jugadores[0].speed = max(MIN_SPEED, self.jugadores[0].speed - 1)

    # ------------------------------------------------------------ update
    def actualizar(self, dt, teclas):
        """Advance the game by `dt` seconds. What runs depends on the state."""
        if self.estado != PAUSA:
            self.fondo.update(dt)  # the background keeps moving everywhere except on pause
        if self.mensaje_t > 0:
            self.mensaje_t -= dt
        if self.estado == JUGANDO:
            self.actualizar_partida(dt, teclas)
        elif self.estado in (GAME_OVER, NIVEL_COMPLETADO):
            self.explosiones.update(dt)  # let the last explosions finish

    def actualizar_partida(self, dt, teclas):
        """One frame of actual gameplay: input, spawns, movement, collisions, win/lose checks."""
        self.tiempo_nivel += dt   # CHALLENGE 6: survival timer (does not run while paused)

        # Players: movement and shooting (dead players are skipped).
        for j in self.vivos():
            j.update(dt, teclas)
            bala = j.disparar(teclas)
            if bala:
                self.balas_jugador.add(bala)
                self.sonidos.play("disparo")

        # Spawn meteors: accumulate time and spawn when the interval is reached.
        self.temporizador_meteorito += dt
        if self.temporizador_meteorito >= self.intervalo_meteorito:
            self.temporizador_meteorito -= self.intervalo_meteorito
            self.generar_meteorito()

        # Spawn enemy ships (counting down), never more than ENEMIGO_MAX at once.
        self.temporizador_enemigo -= dt
        if self.temporizador_enemigo <= 0 and len(self.enemigos) < ENEMIGO_MAX:
            self.temporizador_enemigo = self.cfg["enemigo_cada"]
            self.enemigos.add(EnemyShip(random.randint(80, SCREEN_WIDTH - 80), random.randint(70, 140),
                                        self.cfg["enemigo_cadencia"], self.cfg["enemigo_apunta"],
                                        self.cfg["enemigo_vel_bala"]))

        # Move meteors. list(...) copies the group because we may remove meteors while looping.
        for met in list(self.meteoritos):
            met.update(dt)
            if met.rect.top > SCREEN_HEIGHT:                     # left through the bottom: dodged
                if not met.es_fragmento:
                    self.puntos += PUNTOS_ESQUIVAR
                met.kill()
            elif met.rect.right < -80 or met.rect.left > SCREEN_WIDTH + 80:
                met.kill()                                       # drifted too far sideways
        # Move bullets (they remove themselves when they leave the screen).
        self.balas_jugador.update(dt)
        self.balas_enemigas.update(dt)
        # Move enemy ships; their update() returns a bullet when they shoot.
        for enemigo in list(self.enemigos):
            bala = enemigo.update(dt, self.vivos())
            if bala:
                self.balas_enemigas.add(bala)
                self.sonidos.play("disparo_enemigo")
        self.explosiones.update(dt)

        self.colisiones()

        # Lose: nobody left alive. Win: survived the whole level duration.
        if not self.vivos():
            self.terminar_partida()
        elif self.tiempo_nivel >= LEVEL_DURATION:
            self.completar_nivel()

    def vivos(self):
        """Players that still have lives."""
        return [j for j in self.jugadores if j.vidas > 0]

    def generar_meteorito(self):
        """Create one meteor above the screen with a random size, position and speed."""
        # Weighted random size: 50% large, 35% medium, 15% small.
        tam = random.choices((3, 2, 1), weights=(50, 35, 15))[0]
        # Small sideways drift (x) and falling speed (y) taken from the level settings.
        velocidad = (random.uniform(-40, 40), random.uniform(*self.cfg["meteorito_vel"]))
        self.meteoritos.add(Meteor(tam, (random.randint(40, SCREEN_WIDTH - 40), -60), velocidad))
        self.meteoritos_generados += 1
        # CHALLENGE 7: difficulty goes up every 10 meteors (spawn interval gets shorter).
        if self.meteoritos_generados % 10 == 0:
            self.intervalo_meteorito = max(self.cfg["meteorito_intervalo_min"],
                                           self.intervalo_meteorito - INTERVALO_BAJADA)

    # ------------------------------------------------------------ collisions
    def colisiones(self):
        """Resolve every collision of the frame. All use collide_mask = pixel-perfect."""
        # 1) Player bullets vs meteors. Args: (group1, group2, kill group1?, kill group2?, test).
        #    Bullets are removed (True); meteors are handled manually so they can split.
        for meteorito in pygame.sprite.groupcollide(self.meteoritos, self.balas_jugador, False, True,
                                                    pygame.sprite.collide_mask):
            self.destruir_meteorito(meteorito)

        # 2) Player bullets vs enemy ships. groupcollide returns {enemy: [bullets that hit it]}.
        golpes = pygame.sprite.groupcollide(self.enemigos, self.balas_jugador, False, True,
                                            pygame.sprite.collide_mask)
        for enemigo, balas in golpes.items():
            if enemigo.recibir_golpe(len(balas)):  # True when its life reaches 0
                self.puntos += PUNTOS_ENEMIGO
                self.sonidos.play("explosion")
                self.crear_explosion(enemigo.pos, 40)
                enemigo.kill()

        # 3) Damage to players (CHALLENGE 3: collision with P1 or P2).
        for j in self.vivos():
            if j.invulnerable > 0:
                continue  # still blinking: nothing can hurt him
            for grupo in (self.meteoritos, self.balas_enemigas, self.enemigos):
                choques = pygame.sprite.spritecollide(j, grupo, False, pygame.sprite.collide_mask)
                if not choques:
                    continue
                objeto = choques[0]
                if grupo is self.meteoritos:       # the meteor breaks on impact (no points, no split)
                    self.crear_explosion(objeto.pos, max(18, int(objeto.rect.width * 0.7)))
                    objeto.kill()
                elif grupo is self.balas_enemigas:  # the enemy bullet is used up
                    objeto.kill()
                self.dano_jugador(j)
                break  # one hit per frame is enough

    def destruir_meteorito(self, met):
        """A meteor was shot: give points, explode, split into smaller pieces and remove it."""
        self.puntos += PUNTOS_METEORITO[met.tam]            # extra points (more for smaller ones)
        self.sonidos.play("explosion")
        self.crear_explosion(met.pos, max(18, int(met.rect.width * 0.7)))
        self.meteoritos.add(*met.partir())                  # fragments join the game (empty list = nothing)
        met.kill()

    def dano_jugador(self, jugador):
        """Apply one hit to a player; if it was his last life, he explodes and is removed."""
        if not jugador.recibir_dano():
            return
        self.sonidos.play("dano")
        if jugador.vidas <= 0:
            self.sonidos.play("explosion")
            self.crear_explosion(jugador.pos, 45)
            jugador.kill()  # removed from the drawing group

    def crear_explosion(self, centro, radio):
        self.explosiones.add(Explosion(centro, radio))

    # ------------------------------------------------------------ end of a run
    def actualizar_record(self):
        """Store the high score if the current score beats it (CHALLENGE 9)."""
        if self.puntos > self.high_score:
            self.high_score = self.puntos
            self.progreso["high_score"] = self.high_score
            guardar_progreso(self.progreso)

    def terminar_partida(self):
        """All players dead -> game over."""
        self.estado = GAME_OVER
        self.actualizar_record()

    def completar_nivel(self):
        """Survived the whole level: celebrate, save it and unlock the next level."""
        self.estado = NIVEL_COMPLETADO
        self.sonidos.play("victoria")
        if self.nivel not in self.progreso["completados"]:
            self.progreso["completados"].append(self.nivel)
        # Highlight the next level in the menu (the unlock itself is computed from "completados").
        self.nivel_menu = min(self.nivel + 1, TOTAL_NIVELES)
        self.actualizar_record()
        guardar_progreso(self.progreso)

    # ------------------------------------------------------------ drawing
    def texto(self, txt, fuente, color, pos, centrado=False):
        """Draw text. `pos` is the top-left corner, or the center if centrado=True."""
        surf = fuente.render(txt, True, color)  # True = anti-aliased
        rect = surf.get_rect(center=pos) if centrado else surf.get_rect(topleft=pos)
        self.pantalla.blit(surf, rect)

    def dibujar(self):
        """Draw one full frame: background first, then the menu or the game on top."""
        self.fondo.dibujar(self.pantalla)
        if self.estado == MENU:
            self.dibujar_menu()
        else:
            self.dibujar_partida()
        pygame.display.flip()  # show the finished frame on screen

    def dibujar_menu(self):
        cx = SCREEN_WIDTH // 2  # horizontal center of the screen
        self.texto("METEORITOS", self.fuente_grande, WHITE, (cx, 80), centrado=True)
        self.texto("Elige nivel: flechas o 1-4  |  ENTER para jugar", self.fuente_peq, GRAY, (cx, 130), centrado=True)
        # One box per level.
        for nivel in range(1, TOTAL_NIVELES + 1):
            y = 170 + (nivel - 1) * 70
            caja = pygame.Rect(cx - 260, y, 520, 56)
            libre = self.esta_desbloqueado(nivel)
            # Semi-transparent box background: lighter for the selected level.
            fondo_caja = pygame.Surface(caja.size, pygame.SRCALPHA)
            fondo_caja.fill((255, 255, 255, 40) if nivel == self.nivel_menu else (0, 0, 0, 110))
            self.pantalla.blit(fondo_caja, caja)
            # Yellow thick border for the selected level, thin gray for the others.
            pygame.draw.rect(self.pantalla, YELLOW if nivel == self.nivel_menu else GRAY, caja, 3 if nivel == self.nivel_menu else 1)
            self.texto(f"Nivel {nivel}: {LEVELS[nivel]['nombre']}", self.fuente, WHITE if libre else GRAY, (caja.x + 18, y + 16))
            # Status label on the right side of the box.
            if not libre:
                estado, color = "BLOQUEADO", GRAY
            elif nivel in self.progreso["completados"]:
                estado, color = "COMPLETADO", (90, 230, 120)
            else:
                estado, color = "JUGAR", YELLOW
            etiqueta = self.fuente_peq.render(estado, True, color)
            self.pantalla.blit(etiqueta, etiqueta.get_rect(midright=(caja.right - 18, y + 28)))
        # Footer: high score, options and controls.
        self.texto(f"Récord: {self.high_score}", self.fuente, YELLOW, (cx, 468), centrado=True)
        self.texto(f"TAB: jugadores ({self.num_jugadores})   |   B: borrar progreso   |   ESC: salir",
                   self.fuente_peq, GRAY, (cx, 505), centrado=True)
        self.texto("J1: flechas + Ctrl dcho / Shift dcho    J2: WASD + Espacio", self.fuente_peq, GRAY, (cx, 530), centrado=True)
        self.texto("Sobrevive 1:30 para superar cada nivel", self.fuente_peq, GRAY, (cx, 555), centrado=True)
        # Temporary warning (e.g. "level locked"), only while its timer is running.
        if self.mensaje_t > 0:
            self.texto(self.mensaje, self.fuente_peq, (255, 110, 110), (cx, 585), centrado=True)

    def dibujar_partida(self):
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        # Drawing order = layer order: later groups are painted on top of earlier ones.
        self.meteoritos.draw(self.pantalla)
        self.enemigos.draw(self.pantalla)
        self.balas_enemigas.draw(self.pantalla)
        self.balas_jugador.draw(self.pantalla)
        self.grupo_jugadores.draw(self.pantalla)
        self.explosiones.draw(self.pantalla)

        # Level progress bar along the top edge (fills up as the 90 s go by).
        pygame.draw.rect(self.pantalla, (40, 40, 70), (0, 0, SCREEN_WIDTH, 6))
        progreso = min(1.0, self.tiempo_nivel / LEVEL_DURATION)
        pygame.draw.rect(self.pantalla, (90, 200, 255), (0, 0, int(SCREEN_WIDTH * progreso), 6))

        # HUD, top-left (CHALLENGES 6 and 9: timer and high score; 8: P1 speed).
        p1 = self.jugadores[0]
        self.texto(f"Score: {self.puntos}", self.fuente, WHITE, (10, 10))
        self.texto(f"High Score: {self.high_score}", self.fuente, WHITE, (10, 40))
        self.texto(f"Time: {int(self.tiempo_nivel)}/{LEVEL_DURATION}s", self.fuente, WHITE, (10, 70))
        self.texto(f"P1 Speed (M/N): {p1.speed}", self.fuente, COLOR_J1, (10, 100))
        # HUD, top-right: level number and one row of lives per player.
        etiqueta = self.fuente.render(f"Nivel {self.nivel}", True, WHITE)
        self.pantalla.blit(etiqueta, etiqueta.get_rect(topright=(SCREEN_WIDTH - 10, 10)))
        for i, j in enumerate(self.jugadores):
            y = 44 + i * 26
            self.texto(j.nombre, self.fuente_peq, j.color, (SCREEN_WIDTH - 140, y + 2))
            for v in range(j.vidas):  # one mini ship per remaining life
                self.pantalla.blit(j.icono, (SCREEN_WIDTH - 105 + v * 22, y))

        # Overlays: a dark veil over the game plus a message.
        if self.estado == PAUSA:                                  # CHALLENGE 4
            self.pantalla.blit(self.velo, (0, 0))
            self.texto("PAUSA", self.fuente_grande, RED, (cx, cy - 20), centrado=True)
            self.texto("ESC: continuar   Q: menú   M/N: velocidad J1", self.fuente_peq, WHITE, (cx, cy + 30), centrado=True)
        elif self.estado == GAME_OVER:                            # CHALLENGE 5
            self.pantalla.blit(self.velo, (0, 0))
            self.texto("GAME OVER", self.fuente_grande, RED, (cx, cy - 40), centrado=True)
            self.texto(f"Puntos: {self.puntos}", self.fuente, WHITE, (cx, cy + 10), centrado=True)
            self.texto("Pulsa 'R' para reiniciar  |  ESC: menú", self.fuente, WHITE, (cx, cy + 50), centrado=True)
        elif self.estado == NIVEL_COMPLETADO:
            self.pantalla.blit(self.velo, (0, 0))
            self.texto(f"¡NIVEL {self.nivel} COMPLETADO!", self.fuente_grande, (90, 230, 120), (cx, cy - 40), centrado=True)
            self.texto(f"Puntos: {self.puntos}", self.fuente, WHITE, (cx, cy + 10), centrado=True)
            siguiente = "ENTER: siguiente nivel" if self.nivel < TOTAL_NIVELES else "¡Has superado todos los niveles!  ENTER: menú"
            self.texto(f"{siguiente}  |  R: repetir  |  ESC: menú", self.fuente_peq, WHITE, (cx, cy + 50), centrado=True)

    # ------------------------------------------------------------ main loop
    def run(self):
        while self.corriendo:
            # tick() caps the frame rate and returns the milliseconds since the last frame.
            # dt is in seconds; capped at 0.05 so a lag spike cannot make objects teleport.
            dt = min(self.reloj.tick(FPS) / 1000, 0.05)
            for evento in pygame.event.get():
                self.manejar_evento(evento)
            # Held keys (continuous movement/shooting) are read here, one-off key presses in manejar_evento.
            self.actualizar(dt, pygame.key.get_pressed())
            self.dibujar()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
