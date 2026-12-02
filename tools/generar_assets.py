"""Generates the game assets from code: backgrounds, star layers and sounds.

You do not need to run it to play (the assets are already in assets/), but if
assets/ is deleted the game calls it automatically. Requires: numpy and pillow.

    python tools/generar_assets.py
"""
import os
import random
import wave

import numpy as np
from PIL import Image, ImageDraw

ANCHO, ALTO = 800, 600
FS = 44100  # sample rate of the sounds (samples per second)

# (dark color, light color) of each level's background
PALETAS = {
    1: ((8, 8, 34), (70, 40, 130)),    # violet
    2: ((4, 22, 32), (20, 110, 120)),  # teal
    3: ((32, 6, 22), (140, 35, 75)),   # magenta
    4: ((28, 14, 4), (150, 80, 25)),   # orange
}


# ----------------------------------------------------------------- IMAGES
def generar_fondo(nivel, ruta):
    """Nebula that tiles seamlessly in vertical (needed for the scrolling).

    Several sine waves with INTEGER frequencies in x and y are added up, so the
    last row of pixels at the bottom lines up with the first one at the top.
    """
    oscuro, claro = (np.array(c, dtype=float) for c in PALETAS[nivel])
    rng = np.random.default_rng(nivel)  # seeded by level -> same image every run
    y, x = np.mgrid[0:ALTO, 0:ANCHO]
    campo = np.zeros((ALTO, ANCHO))  # the "cloud" intensity of every pixel
    for _ in range(6):
        fx = int(rng.integers(0, 4))  # whole waves across the width (0 = none)
        fy = int(rng.integers(1, 5))  # whole waves along the height (>=1 so it varies vertically)
        fase = rng.uniform(0, 2 * np.pi)  # random phase shift
        amplitud = rng.uniform(0.5, 1.0)
        campo += amplitud * np.sin(2 * np.pi * (fx * x / ANCHO + fy * y / ALTO) + fase)
    campo = (campo - campo.min()) / (campo.max() - campo.min())  # normalize to 0..1
    campo = campo ** 2.2  # more contrast: dark areas dominate
    # Blend between the dark and light color according to the intensity.
    img = oscuro + (claro - oscuro) * campo[..., None]
    img += rng.normal(0, 1.5, (ALTO, ANCHO, 1))  # soft grain
    # Clip to the valid 0..255 range and save as an RGB PNG.
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").save(ruta)


def generar_estrellas(ruta, cantidad, radios, brillo_min, semilla):
    """Transparent layer with stars (also tileable in vertical)."""
    rng = random.Random(semilla)  # seeded so the layer is always the same
    img = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(cantidad):
        x, y = rng.randrange(ANCHO), rng.randrange(ALTO)
        r = rng.choice(radios)  # star radius in pixels (0 = a single pixel)
        brillo = rng.randint(brillo_min, 255)  # brightness, used as the alpha value
        tinte = rng.choice([(255, 255, 255), (200, 220, 255), (255, 240, 200)])
        # Draw each star three times (shifted up / in place / down) so stars near
        # the top or bottom edge wrap around and the layer still tiles.
        for dy in (-ALTO, 0, ALTO):
            if r == 0:
                d.point((x, y + dy), fill=(*tinte, brillo))
            else:
                d.ellipse((x - r, y + dy - r, x + r, y + dy + r), fill=(*tinte, brillo))
    img.save(ruta)


# ------------------------------------------------------------------ SOUNDS
def _tiempo(dur):
    """Array of time stamps (seconds) for a sound of `dur` seconds."""
    return np.linspace(0, dur, int(FS * dur), endpoint=False)


def _fase_barrido(t, f0, f1):
    """Phase of a wave whose frequency slides exponentially from f0 to f1."""
    dur = t[-1] + 1 / FS
    # Instantaneous frequency at every sample, then the running sum gives the phase.
    f = f0 * (f1 / f0) ** (t / dur)
    return 2 * np.pi * np.cumsum(f) / FS


def _guardar_wav(ruta, senal):
    """Normalize the signal (peak 0.85), convert to 16-bit integers and write a mono .wav."""
    senal = senal / max(1e-9, float(np.max(np.abs(senal)))) * 0.85
    datos = (senal * 32767).astype(np.int16)
    with wave.open(ruta, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FS)
        w.writeframes(datos.tobytes())


def sonido_disparo(f0=1100, f1=250, dur=0.18):
    """'Pew': falling frequency sweep, square wave mixed with a sine."""
    t = _tiempo(dur)
    fase = _fase_barrido(t, f0, f1)
    onda = 0.6 * np.sign(np.sin(fase)) + 0.4 * np.sin(fase)
    return onda * np.exp(-t * 16)  # exponential fade-out so it ends quickly


def sonido_explosion():
    """Low rumbling noise that fades out + a bass thump."""
    rng = np.random.default_rng(7)
    t = _tiempo(0.8)
    ruido = rng.normal(0, 1, t.size)  # white noise
    # Moving averages work as low-pass filters: a longer window = a deeper rumble.
    grave = np.convolve(ruido, np.ones(24) / 24, mode="same")
    medio = np.convolve(ruido, np.ones(6) / 6, mode="same")
    golpe = np.sin(2 * np.pi * 55 * t)  # 55 Hz sine = the bass thump
    # Mix: rumble + mid noise (fast decay) + thump.
    return 4 * grave * np.exp(-t * 4.5) + 0.5 * medio * np.exp(-t * 12) + 0.8 * golpe * np.exp(-t * 6)


def sonido_dano():
    """Low harsh buzz (distorted sawtooth) + a short crackle."""
    rng = np.random.default_rng(3)
    t = _tiempo(0.35)
    fase = _fase_barrido(t, 220, 60)
    sierra = 2 * ((fase / (2 * np.pi)) % 1) - 1  # sawtooth wave between -1 and 1
    # tanh distorts (saturates) the wave; the noise adds a brief crackle at the start.
    return np.tanh(2.5 * sierra) * np.exp(-t * 7) + 0.4 * rng.normal(0, 1, t.size) * np.exp(-t * 25)


def sonido_victoria():
    """Rising C-E-G-C arpeggio."""
    partes = []
    # (frequency in Hz, duration in s) of each note; the last one rings longer.
    for f, dur in ((523.25, 0.14), (659.25, 0.14), (783.99, 0.14), (1046.5, 0.45)):
        t = _tiempo(dur)
        partes.append((np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 5))
    return np.concatenate(partes)  # notes one after another


# --------------------------------------------------------------------- MAIN
def generar_todo(ruta_assets):
    """Create the assets/ folder structure and every image and sound."""
    imagenes = os.path.join(ruta_assets, "images")
    sonidos = os.path.join(ruta_assets, "sounds")
    os.makedirs(imagenes, exist_ok=True)
    os.makedirs(sonidos, exist_ok=True)

    # One background per level, plus two star layers (many small dim stars far
    # away, few bigger bright stars close by).
    for nivel in PALETAS:
        generar_fondo(nivel, os.path.join(imagenes, f"fondo_{nivel}.png"))
    generar_estrellas(os.path.join(imagenes, "estrellas_lejanas.png"), 130, (0, 0, 0, 1), 90, 1)
    generar_estrellas(os.path.join(imagenes, "estrellas_cercanas.png"), 45, (1, 1, 2), 170, 2)

    # Sounds. The enemy shot is the same effect but lower and longer.
    _guardar_wav(os.path.join(sonidos, "disparo.wav"), sonido_disparo())
    _guardar_wav(os.path.join(sonidos, "disparo_enemigo.wav"), sonido_disparo(600, 120, 0.25))
    _guardar_wav(os.path.join(sonidos, "explosion.wav"), sonido_explosion())
    _guardar_wav(os.path.join(sonidos, "dano.wav"), sonido_dano())
    _guardar_wav(os.path.join(sonidos, "victoria.wav"), sonido_victoria())
    print(f"Assets generated in {ruta_assets}")


if __name__ == "__main__":
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generar_todo(os.path.join(raiz, "assets"))
