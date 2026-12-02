# Meteoritos – Juego de naves con Pygame

Juego de naves para **1 o 2 jugadores** hecho con Python y Pygame. Esquiva y destruye meteoritos que giran y se parten, derriba naves enemigas que disparan y sobrevive **1 min 30 s** para superar cada uno de los **4 niveles**.

## Gameplay

![Gameplay del juego](docs/gameplay.gif)

> Vista previa en GIF (sin sonido). **[Ver el gameplay completo en vídeo, con sonido (`docs/gameplay.mp4`)](docs/gameplay.mp4)**

## Cómo jugar

```bash
pip install -r requirements.txt
python game.py
```

| Acción | Jugador 1 (azul) | Jugador 2 (verde) |
|---|---|---|
| Mover | Flechas | W A S D |
| Disparar | Ctrl derecho o Shift derecho | Espacio |

| Tecla | Efecto |
|---|---|
| `ESC` | Pausa / continuar (en pausa, `Q` vuelve al menú) |
| `M` / `N` | Subir / bajar la velocidad del Jugador 1 (también en pausa) |
| `R` | Reiniciar el nivel tras un Game Over (o repetirlo al completarlo) |
| Menú: flechas o `1`-`4` | Elegir nivel · `ENTER` jugar · `TAB` 1 o 2 jugadores · `B` borrar progreso |

Cada jugador tiene 3 vidas. La partida termina cuando **los dos** se quedan sin vidas.

## Estructura del proyecto

```
game.py                  Bucle principal, estados (menú, pausa...), colisiones, HUD y progreso
sprites.py               Clases: Player, Bullet, Meteor, EnemyShip, Explosion, FondoMovil
settings.py              Constantes, teclas, puntuaciones y configuración de los 4 niveles
tools/generar_assets.py  Genera por código los fondos, estrellas y sonidos
assets/images, sounds    Fondos (uno por nivel), capas de estrellas y sonidos .wav
docs/gameplay.mp4/.gif   Grabación del juego (vídeo completo y vista previa en GIF)
progress.json            Se crea solo: niveles completados y récord (no se sube a git)
```

---

## Explicación de cada punto del ejercicio

### 1. Background de juego
Cada nivel tiene su propio fondo de nebulosa (`assets/images/fondo_1.png` … `fondo_4.png`, de colores distintos: violeta, turquesa, magenta y naranja). Se cargan en `Game.cargar_imagen` y se eligen en `Game.crear_fondo` según el nivel. Las imágenes las crea `tools/generar_assets.py` sumando ondas senoidales, de modo que el fondo se **repite sin costuras en vertical**; eso es lo que hace posible el punto 7.

### 2. El jugador dispara y destruye meteoritos (puntos extra)
- `Player.disparar` crea una `Bullet` hacia arriba cuando se pulsa la tecla de disparo, con un enfriamiento de 0,28 s (`PLAYER_COOLDOWN`) para no disparar 60 balas por segundo.
- En `Game.colisiones`, `pygame.sprite.groupcollide(meteoritos, balas_jugador, False, True, collide_mask)` detecta qué balas aciertan; la bala desaparece y el meteorito se destruye en `Game.destruir_meteorito`.
- **Puntos extra** (`settings.py`): meteorito grande **+10**, mediano **+20**, pequeño **+30** (más pequeño = más difícil de acertar), nave enemiga **+50**. Esquivar un meteorito original da +1.

### 3. Sonidos: disparo, explosión y daño
La clase `Sonidos` (en `game.py`) carga los `.wav` de `assets/sounds/` y los reproduce con `play(nombre)`:
- `disparo.wav` al disparar un jugador (`disparo_enemigo.wav`, más grave, al disparar un enemigo).
- `explosion.wav` al destruir un meteorito, una nave enemiga o al morir un jugador.
- `dano.wav` cuando un jugador pierde una vida (`Game.dano_jugador`).
- `victoria.wav` al completar un nivel.

Los sonidos se sintetizan por código en `tools/generar_assets.py` (barridos de frecuencia y ruido filtrado). Si el ordenador no tiene salida de audio, el juego arranca igualmente sin sonido.

### 4. Meteoritos que giran y colisiones precisas
- `Meteor` guarda la imagen **original** (una roca irregular dibujada en `crear_roca`, con fondo transparente) y un ángulo que aumenta cada frame con una velocidad de giro aleatoria. En `_actualizar_imagen` rota la original con `pygame.transform.rotate` (rotar siempre la original evita que la imagen se deforme).
- **Colisión precisa:** en el mismo método se recalcula `pygame.mask.from_surface(self.image)`. Una *máscara* marca qué píxeles son sólidos, y `pygame.sprite.collide_mask` solo detecta choque cuando se tocan **píxeles reales**, no los rectángulos. Así una bala o una nave que pasa por una esquina vacía de la roca no cuenta como impacto. Jugadores, balas y naves enemigas también tienen máscara.
- Los meteoritos tienen tamaños aleatorios dentro de cada categoría (`TAMANOS_METEORITO`), y caen con velocidad y deriva lateral aleatorias.

### 5. Meteoritos que se parten
`Meteor.partir` devuelve **dos fragmentos de un tamaño menor** (grande → 2 medianos → 2 pequeños → nada). Cada fragmento sale con la velocidad del original rotada entre 25° y 45° hacia cada lado, así que se abren en abanico. `Game.destruir_meteorito` los añade al grupo de meteoritos y cada uno puede volver a ser destruido. Los fragmentos no puntúan al esquivarlos (para no inflar la puntuación).

### 6. Naves enemigas que disparan
`EnemyShip` aparece por arriba, baja hasta una altura aleatoria y patrulla de lado a lado disparando cada cierto tiempo (`enemigo_cadencia`). Tiene 3 de vida (parpadea en blanco al recibir un impacto) y se marcha por arriba si pasa 14 s en pantalla. Sus disparos son orbes rojos (`Bullet` con `enemiga=True`); si te alcanzan pierdes una vida. En los niveles 1 y 2 disparan **hacia abajo**; en los niveles 3 y 4 **apuntan al jugador más cercano**. Nunca hay más de 2 a la vez (`ENEMIGO_MAX`).

### 7. Fondo en movimiento
`FondoMovil` (en `sprites.py`) dibuja **tres capas** que bajan a distinta velocidad, lo que da sensación de profundidad (efecto *parallax*): la nebulosa (35 px/s), estrellas lejanas (80 px/s) y estrellas cercanas (170 px/s). Cada capa mide lo mismo que la pantalla y se dibuja dos veces, una encima de la otra, avanzando un `offset` que vuelve a 0 al llegar al alto de la imagen (operador `%`), así el movimiento es infinito. El fondo se detiene durante la pausa.

---

## Opcionales

### Crear 4 niveles
Los 4 niveles se definen en el diccionario `LEVELS` de `settings.py`. Cada uno cambia el fondo y la dificultad:

| Nivel | Nombre | Meteoritos (intervalo inicial → mínimo) | Velocidad de caída (px/s) | Nave enemiga cada | Cadencia enemiga | Disparo |
|---|---|---|---|---|---|---|
| 1 | Cinturón tranquilo | 1,20 s → 0,60 s | 130–260 | 20 s | 2,2 s | recto |
| 2 | Lluvia de rocas | 1,00 s → 0,50 s | 160–320 | 14 s | 1,8 s | recto |
| 3 | Zona enemiga | 0,85 s → 0,40 s | 190–370 | 10 s | 1,5 s | apunta al jugador |
| 4 | Tormenta final | 0,70 s → 0,30 s | 230–430 | 7 s | 1,2 s | apunta al jugador |

Dentro de un nivel la dificultad sigue subiendo: cada 10 meteoritos generados el intervalo baja 50 ms hasta el mínimo (`Game.generar_meteorito`).

### Terminar un nivel si me mantengo 1 min 30 s
`Game.tiempo_nivel` suma los segundos reales de juego (`dt`) y **no avanza en pausa**. Al llegar a `LEVEL_DURATION = 90` se ejecuta `Game.completar_nivel`: se muestra la pantalla de nivel completado y suena `victoria.wav`. Una barra azul en la parte superior de la pantalla muestra el progreso.

### Menú inicial para seleccionar nivel
Al abrir el juego aparece el menú (`Game.dibujar_menu`) con los 4 niveles, su estado (`JUGAR`, `COMPLETADO` o `BLOQUEADO`) y el récord. Se navega con las flechas o con las teclas `1`–`4`, y `ENTER` empieza el nivel. Desde ahí también se elige entre 1 o 2 jugadores con `TAB`.

### Solo puedes ir al nivel siguiente si has terminado el anterior
`Game.esta_desbloqueado(n)` devuelve `True` solo para el nivel 1 o si el nivel `n-1` está en la lista de completados. Si intentas entrar en un nivel bloqueado, el menú muestra un aviso. Los niveles completados se guardan en `progress.json` (junto con el récord), así que el progreso se conserva entre ejecuciones. Con `B` en el menú se borra para empezar de cero.

---

## Retos del código original que se conservan

El juego parte del ejercicio base y mantiene todos sus retos: límites de pantalla (`Player.update`), tamaño aleatorio de los obstáculos, colisión con J1 o J2, pausa con `ESC`, reinicio con `R`, temporizador de supervivencia, dificultad progresiva, velocidad de J1 con `M`/`N` y récord (`high_score`). Los movimientos y temporizadores ahora usan `dt` (segundos entre frames) en lugar de contar frames, de modo que el juego va igual de rápido en cualquier ordenador y la pausa congela de verdad los contadores.

## Regenerar los assets (opcional)

Los assets ya están incluidos. Si los borras, `game.py` los regenera solo (necesita `pip install numpy pillow`), o puedes hacerlo a mano:

```bash
python tools/generar_assets.py
```

## Subir el proyecto a GitHub

```bash
git init
git add .
git commit -m "Juego de meteoritos con Pygame"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/TU_REPOSITORIO.git
git push -u origin main
```
