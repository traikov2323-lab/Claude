"""Procedural soundtrack for the "Последният залез" teaser (48 s, 48 kHz stereo)."""
import sys
import wave

import numpy as np
from scipy import signal

SR = 48000
T = 48.0
N = int(SR * T)
rng = np.random.default_rng(7)
L = np.zeros(N)
R = np.zeros(N)


def tt(d):
    return np.arange(int(d * SR)) / SR


def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR)
    if i0 >= N:
        return
    s = sig[: N - i0] * gain
    L[i0:i0 + len(s)] += s * np.sqrt(0.5 * (1 - pan))
    R[i0:i0 + len(s)] += s * np.sqrt(0.5 * (1 + pan))


def lp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), "low")
    return signal.lfilter(b, a, x)


def hp(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), "high")
    return signal.lfilter(b, a, x)


def bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), hi / (SR / 2)], "band")
    return signal.lfilter(b, a, x)


def fade(x, fi, fo):
    x = x.copy()
    a, b = int(fi * SR), int(fo * SR)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


IR = rng.standard_normal(int(2.2 * SR)) * np.exp(-tt(2.2) / 0.45)
IR = lp(IR, 5000)
IR /= np.sqrt(np.sum(IR ** 2))


def reverb(x, wet=0.35):
    y = signal.fftconvolve(np.concatenate([x, np.zeros(len(IR))]), IR)[: len(x) + len(IR)]
    dry = np.concatenate([x, np.zeros(len(IR))])
    return dry * (1 - wet) + y * wet


def saw(f, d):
    t = tt(d)
    return signal.sawtooth(2 * np.pi * f * t)


# --- sound design elements -------------------------------------------------
def gunshot(big=1.0):
    t = tt(0.6)
    crack = rng.standard_normal(len(t)) * np.exp(-t / 0.012)
    body = lp(rng.standard_normal(len(t)), 1800) * np.exp(-t / 0.10) * 3
    f = 90 * np.exp(-t / 0.08) + 38
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.14) * 1.4 * big
    return reverb(np.tanh((crack + body + thump) * 1.6), wet=0.45)


def braam(d=3.0, root=36.71):
    t = tt(d)
    x = sum(saw(root * m, d) * g for m, g in [(1, 1), (2, .8), (2.996, .55), (2.378, .5), (4, .3)])
    x = lp(np.tanh(x * 2.2), 700, 4)
    env = np.minimum(t / 0.04, 1) * np.exp(-t / (d * 0.45))
    sub = np.sin(2 * np.pi * root * t) * np.exp(-t / (d * 0.5)) * 1.2
    return reverb((x + sub) * env, wet=0.4)


def thump(f0=48, d=0.35):
    t = tt(d)
    f = f0 * (1 + 1.2 * np.exp(-t / 0.02))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09)


def piano(f, d=3.5):
    t = tt(d)
    x = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (1.2 + k * 0.9)) / k for k in range(1, 7))
    return reverb(x * np.minimum(t / 0.004, 1), wet=0.55)


def hat():
    t = tt(0.05)
    return hp(rng.standard_normal(len(t)), 7000) * np.exp(-t / 0.012)


def boom(d=4.0):
    t = tt(d)
    rumble = lp(rng.standard_normal(len(t)), 220, 3) * np.exp(-t / 1.1) * 9
    crackle = bp(rng.standard_normal(len(t)), 800, 4000) * np.exp(-t / 0.5) * 1.2
    sub = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-t / 0.6) + 25) / SR) * np.exp(-t / 1.3) * 1.6
    return reverb(np.tanh(rumble + crackle + sub), wet=0.5)


def riser(d):
    t = tt(d)
    f = 120 * (12 ** (t / d))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.35
    nz = hp(rng.standard_normal(len(t)), 2500) * 0.25
    return (tone + nz) * (t / d) ** 2.2


# --- arrangement ------------------------------------------------------------
# 0–9.5 sea waves under sunset + black card
d = 10.5
brown = np.cumsum(rng.standard_normal(int(d * SR)))
waves = lp(hp(brown, 40), 700) * 0.004
am = 0.35 + 0.65 * np.sin(np.pi * tt(d) / 4.5) ** 2
add(fade(waves * am, 1.5, 2.5), 0, 1.0)
gull = lp(hp(rng.standard_normal(int(d * SR)), 3000), 9000) * 0.03 * am
add(fade(gull, 2, 3), 0, 0.5, 0.3)

# low drone 0–31 with slow swell
d = 31.0
t = tt(d)
drone = (np.sin(2 * np.pi * 55 * t) + np.sin(2 * np.pi * 55.35 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t)
         + 0.25 * lp(saw(110, d), 400))
add(fade(drone * (0.15 + 0.85 * (t / d) ** 1.5), 3, 0.05), 0, 0.12)

# heartbeat 6–9.5
for k, hb in enumerate([6.25, 7.15, 8.0, 8.8]):
    add(thump(), hb, 0.9)
    add(thump(42), hb + 0.24, 0.6)

# rain + port hum 9.5–12
d = 2.6
rain = hp(rng.standard_normal(int(d * SR)), 2000) * 0.06
add(fade(rain, 0.3, 0.1), 9.5, 1.0, -0.2)
add(fade(lp(saw(50, d), 200) * 0.2, 0.3, 0.1), 9.5, 0.6)

# first gunshot
add(gunshot(1.3), 12.0, 1.0)

# cast cards with braams
for b in [15.5, 18.0, 20.5]:
    add(braam(3.2), b, 0.55)

# ostinato 15.5–28.5 (accelerating adrenaline pulse)
bpm = 132
step = 60 / bpm / 4
pattern = [73.42, 73.42, 87.31, 73.42, 73.42, 65.41, 73.42, 98.0]
t0 = 15.5
k = 0
while t0 < 28.5:
    f = pattern[k % len(pattern)]
    nd = step * 0.9
    n = lp(saw(f, nd) + 0.5 * saw(f * 2, nd), 1400) * np.exp(-tt(nd) / 0.07)
    prog = (t0 - 15.5) / 13
    add(n, t0, 0.10 + 0.12 * prog, -0.25 if k % 2 else 0.25)
    if k % 2 == 1 and t0 > 20.5:
        add(hat(), t0, 0.08 + 0.1 * prog, 0.5)
    if k % 8 == 0:
        add(thump(55, 0.3), t0, 0.35 + 0.3 * prog)
    t0 += step
    k += 1

# action montage gunshots (synced with renderer cut list)
for g in [23.0, 24.0, 25.0, 25.75, 26.5, 27.0, 27.5, 27.75, 28.0, 28.25]:
    add(gunshot(0.9), g, 0.75, float(rng.uniform(-0.6, 0.6)))
add(riser(3.5), 25.0, 0.5)

# explosion 28.5
add(boom(4.0), 28.5, 1.0)

# romance beat 31–35: hard silence then soft piano
for f, tp in [(220.0, 31.3), (261.6, 32.3), (329.6, 33.4), (293.7, 34.2)]:
    add(piano(f), tp, 0.22)

# the line "Тази — с изстрел." → gunshot at 35.0
add(gunshot(1.5), 35.0, 1.0)

# title 35.3–43
add(braam(6.0, root=36.71), 35.35, 0.85)
d = 12.6
t = tt(d)
pad = sum(np.sin(2 * np.pi * f * t) * g for f, g in [(73.42, .6), (110, .4), (146.8, .3), (174.6, .25), (220, .2)])
add(fade(pad * (0.6 + 0.4 * np.sin(2 * np.pi * t / 6) ** 2), 1.5, 2.5), 35.4, 0.10)
for _ in range(60):  # ember crackle
    add(hat() * 0.6, 35.6 + rng.uniform(0, 7), 0.05, float(rng.uniform(-0.8, 0.8)))

# end card 43–48
add(thump(45, 0.6), 43.0, 0.8)
add(braam(4.5, root=29.14), 44.5, 0.6)

# --- master ---------------------------------------------------------------
mix = np.stack([L, R], 1)
mix = np.tanh(mix / np.max(np.abs(mix)) * 1.6)
mix /= np.max(np.abs(mix)) * 1.03
fo = int(1.2 * SR)
mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
out = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "sound.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(out.tobytes())
print("ok", out.shape)
