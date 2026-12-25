"""Synthesizes the game's retro sound effects into sfx/*.wav (22050 Hz, 16-bit mono).
Standard library only. Run: python tools/gen_sfx.py, then reimport in Godot.

Each sound is built from a few primitives: tone() sweeps an oscillator between two pitches,
noise() is white noise, lowpass() softens it, env() shapes the volume, crush() adds the
8-bit grit. Seeded, so every run writes the same files."""
import math
import os
import random
import struct
import wave

RATE = 22050
OUT = os.path.join(os.path.dirname(__file__), "..", "sfx")
rnd = random.Random(7)


def n(sec):
    return int(sec * RATE)


def tone(sec, f0, f1, wave_="square", duty=0.5, vib=0.0, vib_hz=0.0):
    """Oscillator sweeping exponentially from f0 to f1 Hz."""
    out, ph = [], 0.0
    for i in range(n(sec)):
        k = i / max(1, n(sec) - 1)
        f = f0 * (f1 / f0) ** k
        if vib:
            f *= 1.0 + vib * math.sin(2 * math.pi * vib_hz * i / RATE)
        ph = (ph + f / RATE) % 1.0
        if wave_ == "square":
            v = 1.0 if ph < duty else -1.0
        elif wave_ == "saw":
            v = 2.0 * ph - 1.0
        elif wave_ == "tri":
            v = 4.0 * abs(ph - 0.5) - 1.0
        else:
            v = math.sin(2 * math.pi * ph)
        out.append(v)
    return out


def noise(sec):
    return [rnd.uniform(-1, 1) for _ in range(n(sec))]


def lowpass(x, a0, a1=None):
    """One-pole lowpass; coefficient glides from a0 to a1 (0..1, higher = brighter)."""
    a1 = a0 if a1 is None else a1
    y, out = 0.0, []
    for i, v in enumerate(x):
        a = a0 + (a1 - a0) * i / max(1, len(x) - 1)
        y += a * (v - y)
        out.append(y)
    return out


def env(x, attack=0.002, decay=1.0, curve=2.0):
    """Linear attack, then a power-curve decay over the rest (decay: share of length)."""
    out = []
    na = max(1, n(attack))
    for i, v in enumerate(x):
        if i < na:
            g = i / na
        else:
            k = (i - na) / max(1, len(x) - na)
            g = max(0.0, 1.0 - k / decay) ** curve
        out.append(v * g)
    return out


def mix(*parts):
    """parts: (signal, gain, start s)."""
    length = max(n(st) + len(s) for s, g, st in parts)
    out = [0.0] * length
    for s, g, st in parts:
        o = n(st)
        for i, v in enumerate(s):
            out[o + i] += v * g
    return out


def crush(x, levels=48, hold=2):
    """Fewer amplitude steps and a sample-and-hold: the 8-bit crunch."""
    out, last = [], 0.0
    for i, v in enumerate(x):
        if i % hold == 0:
            last = round(v * levels) / levels
        out.append(last)
    return out


def save(name, x, peak=0.85):
    m = max(1e-6, max(abs(v) for v in x))
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(v / m * peak * 32767)) for v in x))


def boom(sec, bright, rumble_hz):
    body = env(lowpass(noise(sec), bright, 0.02), 0.003, 1.0, 2.2)
    rumble = env(tone(sec, rumble_hz, rumble_hz * 0.4, "tri"), 0.005, 0.9, 1.8)
    crackle = env([v if rnd.random() < 0.04 else 0.0 for v in noise(sec * 0.6)], 0.0, 1.0, 1.5)
    return crush(mix((body, 1.0, 0), (rumble, 0.7, 0), (crackle, 0.5, 0.05)), 40, 2)


def laser_loop():
    """Seamless loop: every partial completes whole cycles in 0.5 s."""
    sec = 0.5
    a = tone(sec, 110, 110, "saw")
    b = tone(sec, 222, 222, "square", duty=0.3)
    wob = [1.0 + 0.25 * math.sin(2 * math.pi * 8 * i / RATE) for i in range(n(sec))]
    hiss = lowpass(noise(sec), 0.3)
    x = [(a[i] * 0.6 + b[i] * 0.35) * wob[i] + hiss[i] * 0.15 for i in range(n(sec))]
    return crush(x, 32, 2)


def arc_loop():
    """Seamless loop: mains hum with random crackle."""
    a = tone(0.5, 100, 100, "saw")
    b = tone(0.5, 1800, 1800, "square", 0.2)
    gate = [rnd.random() < 0.35 for _ in range(25)]
    return crush([a[i] * 0.5 + (b[i] * 0.5 + rnd.uniform(-1, 1) * 0.6) * gate[i * 25 // len(a)] for i in range(len(a))], 20, 2)


def gravity_loop():
    """Seamless loop: two low tones beating slowly."""
    a, b = tone(1.0, 55, 55, "tri"), tone(1.0, 58, 58, "sine")
    return crush([a[i] * 0.6 + b[i] * 0.6 for i in range(len(a))], 40, 2)


def flamer_loop():
    """Roaring noise; its end fades into its start so the loop has no seam."""
    x = lowpass(noise(0.7), 0.22)
    k = n(0.2)
    body = x[k:]
    for i in range(k):
        j = len(body) - k + i
        body[j] = body[j] * (1 - i / k) + x[i] * (i / k)
    return crush(body, 40, 2)


def swell(x, top):
    """Rises to its loudest at `top` (share of the length), then dies away."""
    out = []
    for i, v in enumerate(x):
        k = i / max(1, len(x) - 1)
        out.append(v * ((k / top) ** 1.8 if k < top else (1.0 - (k - top) / (1.0 - top)) ** 1.6))
    return out


def static():
    """A radio losing its station: hiss that comes in shreds, whistles, then nothing."""
    hiss = lowpass(noise(0.95), 0.7, 0.35)
    out, on, left = [], 1.0, 0
    for i, v in enumerate(hiss):
        if left == 0:
            left, on = n(rnd.uniform(0.012, 0.07)), rnd.choice([1.0, 1.0, 0.75, 0.2, 0.0])
        left -= 1
        k = i / len(hiss)
        out.append(v * on * min(1.0, 0.35 + 1.6 * k) * (1.0 if k < 0.88 else 0.0))
    whistle = env(tone(0.6, 2300, 700, "sine", vib=0.05, vib_hz=13), 0.2, 1.0, 1.0)
    return crush(mix((out, 1.0, 0), (whistle, 0.14, 0.1)), 24, 2)


SOUNDS = {
    "gun": lambda: crush(mix(
        (env(tone(0.07, 1100, 260, "square", 0.25), 0.001, 1.0, 1.5), 0.6, 0),
        (env(lowpass(noise(0.05), 0.6), 0.0, 1.0, 2.0), 0.5, 0)), 24, 2),
    "rocket": lambda: crush(mix(
        (env(lowpass(noise(0.5), 0.05, 0.4), 0.05, 1.0, 1.4), 1.0, 0),
        (env(tone(0.18, 140, 50, "tri"), 0.002, 1.0, 2.0), 0.8, 0),
        (env(tone(0.4, 300, 900, "square", 0.2), 0.08, 1.0, 1.0), 0.15, 0.02)), 32, 2),
    "laser": laser_loop,
    "overheat": lambda: crush(mix(*[
        (env(tone(0.08, f, f, "square"), 0.002, 1.0, 1.0), 0.5, i * 0.1)
        for i, f in enumerate([880, 660, 440])]), 16, 2),
    "enemy_shot": lambda: crush(mix(
        (env(tone(0.11, 1500, 420, "sine"), 0.001, 1.0, 1.4), 0.7, 0),
        (env(tone(0.11, 750, 210, "square", 0.5), 0.001, 1.0, 2.0), 0.2, 0)), 32, 2),
    "hit": lambda: crush(mix(
        (env(noise(0.035), 0.0, 1.0, 2.0), 0.7, 0),
        (env(tone(0.08, 1900, 1500, "square", 0.5), 0.0, 1.0, 3.0), 0.25, 0)), 16, 2),
    "hit_player": lambda: crush(mix(
        (env(lowpass(noise(0.12), 0.5, 0.1), 0.0, 1.0, 1.6), 0.9, 0),
        (env(tone(0.12, 300, 90, "square"), 0.0, 1.0, 1.8), 0.5, 0)), 16, 2),
    "shield": lambda: crush(mix(
        (env(tone(0.13, 380, 1700, "sine", vib=0.3, vib_hz=60), 0.001, 1.0, 1.6), 0.7, 0),
        (env(lowpass(noise(0.06), 0.7), 0.0, 1.0, 2.0), 0.25, 0)), 32, 2),
    "shield_down": lambda: crush(env(tone(0.5, 900, 120, "square", 0.5, vib=0.2, vib_hz=18),
        0.005, 1.0, 1.2), 16, 2),
    "boom": lambda: boom(0.6, 0.5, 90),
    "boom_big": lambda: boom(1.3, 0.35, 60),
    "splash": lambda: crush(mix(
        (env(lowpass(noise(0.9), 0.9, 0.15), 0.01, 1.0, 2.5), 1.0, 0),
        (env(tone(0.15, 200, 70, "sine"), 0.003, 1.0, 2.0), 0.6, 0),
        (env([v if rnd.random() < 0.08 else 0.0 for v in noise(0.6)], 0.05, 1.0, 1.0), 0.35, 0.15)), 40, 2),
    "thud": lambda: crush(mix(
        (env(tone(0.22, 110, 40, "sine"), 0.002, 1.0, 2.0), 1.0, 0),
        (env(lowpass(noise(0.18), 0.25, 0.05), 0.0, 1.0, 2.0), 0.7, 0)), 32, 2),
    "pickup": lambda: crush(mix(*[
        (env(tone(0.07, f, f, "square", 0.25), 0.002, 1.0, 1.2), 0.5, i * 0.06)
        for i, f in enumerate([523, 659, 784, 1046])]), 16, 2),
    "menu_move": lambda: crush(env(tone(0.04, 1200, 1200, "square", 0.25), 0.001, 1.0, 1.0), 16, 2),
    "menu_select": lambda: crush(mix(
        (env(tone(0.06, 784, 784, "square", 0.25), 0.001, 1.0, 1.0), 0.5, 0),
        (env(tone(0.1, 1175, 1175, "square", 0.25), 0.001, 1.0, 1.2), 0.5, 0.06)), 16, 2),
    "game_over": lambda: crush(mix(*[
        (env(tone(0.3, f, f * 0.97, "square", 0.5, vib=0.02, vib_hz=6), 0.005, 1.0, 1.4), 0.5, i * 0.28)
        for i, f in enumerate([392, 330, 262, 196])]), 16, 2),
    "ricochet": lambda: crush(mix(
        (env(tone(0.2, 3400, 1300, "sine", vib=0.04, vib_hz=70), 0.0, 1.0, 1.6), 0.6, 0),
        (env(tone(0.12, 2600, 2500, "square", 0.3), 0.0, 1.0, 3.0), 0.2, 0),
        (env(noise(0.012), 0.0, 1.0, 1.0), 0.6, 0)), 32, 2),
    "flak": lambda: crush(mix(
        (env(tone(0.16, 220, 70, "square", 0.4), 0.001, 1.0, 1.8), 0.7, 0),
        (env(lowpass(noise(0.14), 0.4, 0.1), 0.0, 1.0, 2.0), 0.8, 0)), 24, 2),
    "railgun": lambda: crush(mix(
        (env(tone(0.5, 2600, 90, "saw"), 0.001, 1.0, 1.8), 0.7, 0),
        (env(noise(0.05), 0.0, 1.0, 1.5), 0.8, 0),
        (env(lowpass(noise(0.5), 0.5, 0.03), 0.01, 1.0, 1.6), 0.5, 0)), 24, 2),
    "arc": arc_loop,
    "gravity": gravity_loop,
    "flamer": flamer_loop,
    "broadside": lambda: crush(mix(
        (env(tone(0.3, 130, 38, "tri"), 0.001, 1.0, 1.8), 1.0, 0),
        (env(lowpass(noise(0.25), 0.55, 0.05), 0.0, 1.0, 1.8), 0.9, 0)), 24, 2),
    "tailgun": lambda: crush(mix(
        (env(tone(0.06, 820, 190, "square", 0.35), 0.001, 1.0, 1.5), 0.6, 0),
        (env(lowpass(noise(0.05), 0.4), 0.0, 1.0, 2.0), 0.5, 0)), 24, 2),
    "mines": lambda: crush(mix(
        (env(tone(0.05, 300, 180, "square", 0.5), 0.001, 1.0, 1.5), 0.6, 0),
        (env(tone(0.05, 1500, 1500, "square", 0.25), 0.001, 1.0, 1.0), 0.35, 0.1)), 16, 2),
    "nova": lambda: crush(mix(
        (env(tone(0.6, 160, 900, "sine", vib=0.1, vib_hz=30), 0.005, 1.0, 1.6), 0.8, 0),
        (env(lowpass(noise(0.6), 0.1, 0.6), 0.02, 1.0, 1.8), 0.7, 0)), 32, 2),
    "drones": lambda: crush(env(tone(0.05, 1700, 800, "square", 0.25), 0.001, 1.0, 1.5), 24, 2),
    "grind": lambda: crush(mix(
        (env(tone(0.22, 62, 48, "saw", vib=0.12, vib_hz=31), 0.01, 1.0, 1.3), 0.8, 0),
        (env(lowpass(noise(0.22), 0.25, 0.1), 0.01, 1.0, 1.5), 0.9, 0)), 28, 3),
    "beam_up": lambda: crush(mix(
        (env(tone(1.0, 110, 760, "saw", vib=0.04, vib_hz=22), 0.7, 1.0, 0.6), 0.45, 0),
        (env(tone(1.0, 220, 1520, "sine"), 0.8, 1.0, 0.6), 0.5, 0)), 24, 2),
    "talk": lambda: crush(lowpass(env(tone(0.045, 430, 400, "square", 0.3), 0.003, 1.0, 1.4), 0.45), 20, 2),
    "static": static,
    "light": lambda: crush(mix(
        (swell(tone(2.6, 90, 880, "sine", vib=0.01, vib_hz=7), 0.62), 0.45, 0),
        (swell(tone(2.6, 180, 1770, "tri", vib=0.012, vib_hz=9), 0.62), 0.25, 0),
        (swell(lowpass(noise(2.6), 0.02, 0.8), 0.62), 0.6, 0)), 40, 2),
}

if __name__ == "__main__":
    for name, make in SOUNDS.items():
        if name == "rocket":
            noise(0.14)  # draws of a removed sound: keeps the ones after it identical
        if name == "nova":
            noise(0.02)  # the same for another one
        save(name, make())
    print("wrote", len(SOUNDS), "sounds to", os.path.normpath(OUT))
