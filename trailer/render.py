"""4K (3840x2160, 24 fps) procedural teaser for the AI series "Последният залез".

Usage: python3 render.py <fonts_dir> <out_dir> [workers]
Renders the picture in parallel segments; mux with the WAV from sound.py.
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 3840, 2160
HW, HH = W // 2, H // 2  # backgrounds are drawn at half resolution, then upscaled
FPS = 24
DUR = 48.0
BAR = 276  # 2.39:1 letterbox
FONTS = sys.argv[1] if len(sys.argv) > 1 else "fonts"
OUT = sys.argv[2] if len(sys.argv) > 2 else "out"

GOLD = (236, 196, 92)
CREAM = (246, 236, 214)


# ---------------------------------------------------------------- utilities
def font(name, weight, size):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    f.set_variation_by_name(weight)
    return f


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return float(smooth((t - a) / (b - a))) if b > a else float(t >= a)


def env(t, a, b, fi=0.4, fo=0.4):
    """1 inside [a,b] with smooth fades."""
    return min(ramp(t, a, a + fi), 1 - ramp(t, b - fo, b))


def up(img):
    """half-res float RGB -> 4K float RGB"""
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.resize((W, H), Image.BICUBIC), dtype=np.float32) / 255


YY, XX = np.mgrid[0:HH, 0:HW].astype(np.float32)
NX, NY = XX / HW, YY / HH


def value_noise(seed, shape=(HH, HW), cells=(9, 16), octaves=4):
    r = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        g = r.random((cells[0] * 2 ** o + 1, cells[1] * 2 ** o + 1)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((shape[1], shape[0]), Image.BICUBIC)
        out += np.asarray(im, np.float32) / 255 * amp
        tot += amp
        amp *= 0.5
    return out / tot


# ---------------------------------------------------------------- text
def tracked(draw, xy, text, fnt, fill, tracking=0):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += fnt.getlength(ch) + tracking


def tracked_width(text, fnt, tracking):
    return sum(fnt.getlength(c) for c in text) + tracking * (len(text) - 1)


class Layer:
    """Pre-rendered RGBA text block, cropped to its bounding box."""

    def __init__(self, lines, glow=0, gold=False):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for ln in lines:
            text, fnt, cy, col, tr = ln
            w = tracked_width(text, fnt, tr)
            bb = fnt.getbbox(text)
            tracked(d, ((W - w) / 2, cy - (bb[1] + bb[3]) / 2), text, fnt, col, tr)
        a = np.asarray(im, np.float32) / 255
        if gold:  # metallic vertical gradient
            ys = np.linspace(0, 1, H)[:, None]
            band = 0.5 + 0.5 * np.cos((ys * 9.0) * np.pi)
            a[..., 0] = np.clip(0.98 - 0.10 * band, 0, 1) * (a[..., 3] > 0)
            a[..., 1] = np.clip(0.80 - 0.22 * band, 0, 1) * (a[..., 3] > 0)
            a[..., 2] = np.clip(0.40 - 0.22 * band, 0, 1) * (a[..., 3] > 0)
        if glow:
            g = im.split()[3].filter(ImageFilter.GaussianBlur(glow))
            self.glow = np.asarray(g, np.float32) / 255
        else:
            self.glow = None
        ys, xs = np.nonzero(a[..., 3] > 0.01)
        pad = glow * 3 + 4
        self.y0, self.y1 = max(ys.min() - pad, 0), min(ys.max() + pad, H)
        self.x0, self.x1 = max(xs.min() - pad, 0), min(xs.max() + pad, W)
        self.rgb = a[self.y0:self.y1, self.x0:self.x1, :3].copy()
        self.a = a[self.y0:self.y1, self.x0:self.x1, 3:4].copy()
        if self.glow is not None:
            self.glow = self.glow[self.y0:self.y1, self.x0:self.x1, None].copy()

    def draw(self, frame, alpha, dy=0, glow_col=(1.0, 0.55, 0.15), shine=None):
        if alpha <= 0.001:
            return
        y0, y1 = self.y0 + dy, self.y1 + dy
        reg = frame[y0:y1, self.x0:self.x1]
        if self.glow is not None:
            reg += self.glow * np.array(glow_col, np.float32) * 0.55 * alpha
        rgb = self.rgb
        if shine is not None:  # diagonal light sweep, shine in 0..1
            xs = np.arange(self.x1 - self.x0, dtype=np.float32)[None, :, None]
            ys = np.arange(y1 - y0, dtype=np.float32)[:, None, None]
            pos = shine * (self.x1 - self.x0 + 900) - 450
            band = np.exp(-(((xs + ys * 0.45) - pos) / 110) ** 2)
            rgb = np.clip(rgb + band * 0.75, 0, 1)
        a = self.a * alpha
        reg[:] = reg * (1 - a) + rgb * a


# ---------------------------------------------------------------- assets
def bullet_hole(seed, cx, cy, size=520):
    r = np.random.default_rng(seed)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(26):  # radial cracks
        ang = r.uniform(0, 2 * math.pi)
        length = r.uniform(0.35, 1.0) * size
        pts, x, y = [(cx, cy)], cx, cy
        steps = 7
        for s in range(steps):
            ang += r.normal(0, 0.18)
            x += math.cos(ang) * length / steps
            y += math.sin(ang) * length / steps
            pts.append((x, y))
        d.line(pts, fill=(235, 240, 245, 210), width=int(r.integers(2, 6)))
    for rr in (size * 0.18, size * 0.33, size * 0.5):  # concentric fractures
        for _ in range(9):
            a0 = r.uniform(0, 360)
            d.arc([cx - rr, cy - rr, cx + rr, cy + rr], a0, a0 + r.uniform(12, 40),
                  fill=(225, 230, 240, 160), width=3)
    glint = im.filter(ImageFilter.GaussianBlur(6))
    im = Image.alpha_composite(glint, im)
    d = ImageDraw.Draw(im)
    d.ellipse([cx - 60, cy - 60, cx + 60, cy + 60], fill=(200, 205, 215, 200))
    d.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=(8, 8, 10, 255))
    a = np.asarray(im, np.float32) / 255
    return a[..., :3], a[..., 3:4]


def draw_hole(frame, hole, alpha):
    rgb, a = hole
    a = a * alpha
    frame[:] = frame * (1 - a) + rgb * a


# ---------------------------------------------------------------- backgrounds (half res)
SEA_NOISE = value_noise(1, cells=(40, 6), octaves=3)
SMOKE = value_noise(2)
FIRE = value_noise(3, cells=(6, 10), octaves=5)
VIGN = (1 - 0.55 * (((NX - 0.5) * 1.3) ** 2 + ((NY - 0.5) * 1.6) ** 2) ** 1.1)[..., None]
VIGN = np.clip(VIGN, 0.25, 1)


def sunset(t, dark=0.0):
    zoom = 1 + 0.04 * t / 6
    nx = (NX - 0.5) / zoom + 0.5
    ny = (NY - 0.5) / zoom + 0.5
    hor = 0.58
    sky_t = np.clip(ny / hor, 0, 1)[..., None]
    top = np.array([0.10, 0.05, 0.20])
    mid = np.array([0.85, 0.30, 0.12])
    low = np.array([1.0, 0.72, 0.32])
    sky = np.where(sky_t < 0.6, top + (mid - top) * (sky_t / 0.6), mid + (low - mid) * ((sky_t - 0.6) / 0.4))
    sy = hor - 0.06 + 0.02 * t / 6
    d = np.sqrt(((nx - 0.5) * 1.78) ** 2 + (ny - sy) ** 2)
    sun = np.clip(1 - d / 0.055, 0, 1) ** 0.4 * (ny < hor)
    halo = np.exp(-d / 0.16) * 0.55
    sky = sky + (sun[..., None] * np.array([1, .9, .6]) + halo[..., None] * np.array([1, .55, .2]))
    # clouds
    cl = np.roll(SMOKE, int(t * 6), axis=1)
    band = np.exp(-((ny - 0.22) / 0.12) ** 2) + 0.6 * np.exp(-((ny - 0.40) / 0.05) ** 2)
    sky = sky * (1 - 0.45 * (cl * band)[..., None] * np.array([0.3, 0.55, 0.6]))
    # sea
    depth = np.clip((ny - hor) / (1 - hor), 0, 1)[..., None]
    sea = np.array([0.30, 0.13, 0.10]) * (1 - depth) + np.array([0.02, 0.04, 0.08]) * depth
    rows = (ny - hor) * 220
    ripple = np.roll(SEA_NOISE, int(t * 14), axis=1)
    glitter = (0.5 + 0.5 * np.sin(rows * (1 + depth[..., 0] * 3) - t * 3 + ripple * 9)) ** 6
    col = np.exp(-((nx - 0.5) / (0.05 + 0.18 * depth[..., 0])) ** 2)
    sea = sea + (glitter * col * (1.2 - depth[..., 0] * 0.7))[..., None] * np.array([1, .7, .35])
    img = np.where((ny < hor)[..., None], sky, sea)
    img = img * (1 - dark)
    return img * VIGN


BOKEH = [(np.random.default_rng(10 + i).random(4)) for i in range(34)]


def port_night(t):
    img = np.zeros((HH, HW, 3), np.float32)
    img += (np.array([0.02, 0.04, 0.09]) + (NY[..., None]) * np.array([0.02, 0.03, 0.05]))
    im = Image.new("RGB", (HW, HH))
    d = ImageDraw.Draw(im)
    for i, (a, b, c, e) in enumerate(BOKEH):
        x = (a * HW + t * (20 + 40 * e)) % HW
        y = HH * (0.25 + 0.5 * b)
        rr = 20 + 70 * c
        col = (255, int(140 + 60 * e), 60) if i % 3 else (120, 170, 255)
        k = 0.35 + 0.4 * e
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(int(v * k) for v in col))
    im = im.filter(ImageFilter.GaussianBlur(10))
    img += np.asarray(im, np.float32) / 255
    # rain streaks
    r = np.random.default_rng(int(t * 24))
    rain = Image.new("L", (HW, HH))
    dr = ImageDraw.Draw(rain)
    for _ in range(420):
        x, y = r.uniform(0, HW), r.uniform(0, HH)
        ln = r.uniform(30, 90)
        dr.line([(x, y), (x - ln * 0.18, y + ln)], fill=int(r.uniform(50, 140)), width=1)
    img += (np.asarray(rain, np.float32) / 255)[..., None] * np.array([0.55, 0.62, 0.75])
    return img * VIGN


def flare_smoke(t, hue=(1.0, 0.12, 0.08)):
    s = np.roll(SMOKE, (int(-t * 40), int(t * 25)), axis=(0, 1))
    d = np.sqrt(((NX - 0.5) * 1.78) ** 2 + (NY - 0.6) ** 2)
    core = np.exp(-d / 0.08)
    v = np.clip(s * 1.4 - 0.25, 0, 1) * np.exp(-d / 0.45) + core * 1.2
    return v[..., None] * np.array(hue) * VIGN


def fire_colormap(v):
    v = np.clip(v, 0, 1.6)[..., None]
    c = np.concatenate([np.clip(v * 2.2, 0, 1), np.clip(v * 1.6 - 0.45, 0, 1),
                        np.clip(v * 1.4 - 1.0, 0, 1)], axis=-1)
    return c


def fireball(lt):
    R = 0.12 + 0.55 * (1 - math.exp(-lt * 1.6))
    n = np.roll(FIRE, (int(-lt * 60), int(lt * 10)), axis=(0, 1))
    d = np.sqrt(((NX - 0.5) * 1.78) ** 2 + (NY - 0.55) ** 2)
    v = (1 - d / R) * 1.5 + (n - 0.5) * 1.6
    v = v * (1.15 - 0.35 * min(lt / 2.5, 1))
    img = fire_colormap(v)
    smoke = np.clip((n - 0.45) * 2, 0, 1)[..., None] * (d > R * 0.8)[..., None] * 0.15
    return (img + smoke * np.array([0.6, 0.35, 0.2])) * VIGN


def muzzle(cx, cy, k):
    d = np.sqrt(((NX - cx) * 1.78) ** 2 + (NY - cy) ** 2) + 1e-4
    th = np.arctan2(NY - cy, (NX - cx) * 1.78)
    star = (0.55 + 0.45 * np.cos(th * 7) ** 8)
    v = np.exp(-d / (0.06 * star)) * 2.2 * k + np.exp(-d / 0.3) * 0.5 * k
    return fire_colormap(v)


def colour_card(t, c1, c2):
    leak = np.exp(-(((NX - (0.2 + 0.08 * t)) * 1.5) ** 2) * 6)
    g = c1 * (1 - NY[..., None]) + c2 * NY[..., None]
    g = g + leak[..., None] * np.array([0.25, 0.12, 0.04])
    sm = np.roll(SMOKE, int(t * 30), axis=1)
    return g * (0.75 + 0.5 * sm[..., None]) * VIGN


def embers(t, seed=5, n=140):
    r = np.random.default_rng(seed)
    im = Image.new("RGB", (HW, HH))
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x0, sp, sz, ph = r.uniform(0, HW), r.uniform(25, 90), r.uniform(1.5, 5), r.uniform(0, 1)
        y = HH - ((ph * HH + t * sp) % (HH + 50))
        x = x0 + 25 * math.sin(t * 1.3 + ph * 9)
        b = r.uniform(0.5, 1)
        d.ellipse([x - sz, y - sz, x + sz, y + sz], fill=(int(255 * b), int(150 * b), int(50 * b)))
    g = im.filter(ImageFilter.GaussianBlur(4))
    return (np.asarray(im, np.float32) + np.asarray(g, np.float32) * 2) / 255


# ---------------------------------------------------------------- build text layers
def build_layers():
    serif = font("Playfair.ttf", "Regular", 92)
    serif_s = font("Playfair.ttf", "Regular", 70)
    obold = lambda s: font("Oswald.ttf", "Bold", s)
    olight = lambda s: font("Oswald.ttf", "Light", s)
    oreg = lambda s: font("Oswald.ttf", "Regular", s)
    L = {}
    L["s1"] = Layer([("ЧЕРНОМОРИЕТО. ПОСЛЕДНОТО ЛЯТО.", oreg(64), 1700, CREAM, 22)])
    L["s2"] = Layer([("Тя открадна нещо, което не биваше.", serif, H // 2, CREAM, 0)])
    L["s3"] = Layer([("Той се закле никога вече да не стреля.", serif, 1640, CREAM, 0)])
    L["s5"] = Layer([("…до тази нощ.", serif, 1560, CREAM, 0)])
    cast = [("ДАМЯН КОСТОВ", "в ролята на ВИКТОР „ВИК“ СТОЯНОВ", "бивш командос. Капитан на чартърна лодка."),
            ("МИРА РАДЕВА", "в ролята на ЕЛЕНА МАРИНОВА", "журналистка. Знае твърде много."),
            ("КОНСТАНТИН ВЪЛЧЕВ", "в ролята на „БЕЛИЯ“", "контролира пристанището. И полицията.")]
    for i, (n, r, d) in enumerate(cast):
        L[f"cast{i}"] = Layer([(n, obold(250), 980, CREAM, 18),
                               (r, oreg(80), 1205, GOLD, 10),
                               (d, serif_s, 1330, CREAM, 0)], glow=0)
    for w in ["ЛЮБОВ.", "ПРЕДАТЕЛСТВО.", "КУРШУМИ.", "ОТМЪЩЕНИЕ."]:
        L[w] = Layer([(w, obold(330), H // 2, CREAM, 30)])
    L["t1"] = Layer([("Някои любови започват с поглед.", serif, H // 2, CREAM, 0)])
    L["t2"] = Layer([("Тази започна с изстрел.", serif, H // 2, CREAM, 0)])
    L["title"] = Layer([("ПОСЛЕДНИЯТ", obold(400), 800, GOLD, 26),
                        ("ЗАЛЕЗ", obold(520), 1290, GOLD, 60)], glow=28, gold=True)
    L["sub"] = Layer([("A I   С Е Р И А Л   ·   С Е З О Н   1", olight(70), 1700, CREAM, 8)])
    L["end1"] = Layer([("НОВ ЕПИЗОД ВСЯКА СЕДМИЦА", obold(190), 900, GOLD, 16)], glow=18, gold=True)
    L["end2"] = Layer([("ПРЕМИЕРА СКОРО", oreg(110), 1150, CREAM, 40)])
    credits = "РЕЖИСЬОР  ТИ   |   АКТЬОРИ  AI   |   КАМЕРА  AI   |   ГЛАСОВЕ  AI   |   МУЗИКА  AI   |   ЕКИП  НЯМА"
    L["end3"] = Layer([(credits, olight(54), 1500, CREAM, 6)])
    return L


# ---------------------------------------------------------------- timeline
MONTAGE = [  # (start, kind, arg)  — gunshots in sound.py line up with "gun" cuts
    (23.0, "gun", (0.30, 0.45)), (23.25, "word", "ЛЮБОВ."), (24.0, "gun", (0.70, 0.55)),
    (24.25, "flare", None), (25.0, "gun", (0.45, 0.40)), (25.25, "word", "ПРЕДАТЕЛСТВО."),
    (25.75, "gun", (0.62, 0.50)), (26.0, "rain", None), (26.5, "gun", (0.35, 0.58)),
    (26.75, "word", "КУРШУМИ."), (27.0, "gun", (0.55, 0.45)), (27.25, "flare", None),
    (27.5, "gun", (0.40, 0.50)), (27.75, "gun", (0.66, 0.42)), (28.0, "gun", (0.50, 0.55)),
    (28.25, "word", "ОТМЪЩЕНИЕ."), (28.5, None, None),
]


def shake(frame, amp, t):
    if amp <= 0:
        return frame
    dx = int(amp * math.sin(t * 91.0))
    dy = int(amp * math.cos(t * 73.0))
    return np.roll(frame, (dy, dx), axis=(0, 1))


class Renderer:
    def __init__(self):
        self.L = build_layers()
        self.hole1 = bullet_hole(11, 2350, 980)
        self.hole2 = bullet_hole(12, 1500, 1150, 600)
        r = np.random.default_rng(99)
        self.grain = [r.normal(0, 0.035, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(6)]

    def frame(self, t):
        L = self.L
        flash = 0.0
        shk = 0.0
        if t < 6.0:
            f = up(sunset(t)) * ramp(t, 0, 1.2) * (1 - ramp(t, 5.4, 6.0))
            L["s1"].draw(f, env(t, 1.5, 5.6, 0.8, 0.6))
        elif t < 9.5:
            f = np.zeros((H, W, 3), np.float32)
            L["s2"].draw(f, env(t, 6.3, 9.3, 0.6, 0.5))
        elif t < 12.0:
            f = up(port_night(t)) * ramp(t, 9.5, 10.0)
            L["s3"].draw(f, env(t, 9.8, 12.0, 0.4, 0.05))
        elif t < 15.5:
            lt = t - 12.0
            f = np.zeros((H, W, 3), np.float32)
            if lt < 0.5:
                f += up(muzzle(0.61, 0.45, 1 - lt / 0.5))
            flash = max(0.0, 1 - lt / 0.12)
            shk = 30 * max(0.0, 1 - lt / 0.4)
            draw_hole(f, self.hole1, 1.0 - ramp(t, 15.1, 15.5))
            L["s5"].draw(f, env(t, 13.0, 15.5, 0.5, 0.4))
        elif t < 23.0:
            idx = 0 if t < 18.0 else (1 if t < 20.5 else 2)
            st = [15.5, 18.0, 20.5][idx]
            lt = t - st
            pals = [(np.array([0.30, 0.10, 0.03]), np.array([0.05, 0.02, 0.01])),
                    (np.array([0.35, 0.03, 0.06]), np.array([0.04, 0.0, 0.02])),
                    (np.array([0.10, 0.15, 0.22]), np.array([0.0, 0.01, 0.03]))]
            f = up(colour_card(lt, *pals[idx]))
            if idx == 1:
                f += up(embers(lt, seed=8, n=60)) * 0.5
            if idx == 2:
                f += up(port_night(t)) * 0.25
            L[f"cast{idx}"].draw(f, env(t, st + 0.05, st + 2.5, 0.25, 0.25), dy=int(-30 * lt))
            flash = max(0.0, 1 - lt / 0.1) * 0.9
        elif t < 28.5:
            i = max(k for k, m in enumerate(MONTAGE) if m[0] <= t)
            st, kind, arg = MONTAGE[i]
            lt = t - st
            if kind == "gun":
                f = up(muzzle(*arg, 1.3 - lt * 4) + flare_smoke(t, (0.25, 0.08, 0.02)) * 0.4)
                flash = max(0.0, 0.8 - lt / 0.08)
                shk = 22 * max(0.0, 1 - lt / 0.2)
            elif kind == "word":
                f = np.zeros((H, W, 3), np.float32)
                L[arg].draw(f, 1.0)
            elif kind == "flare":
                f = up(flare_smoke(t))
            else:
                f = up(port_night(t))
        elif t < 31.0:
            lt = t - 28.5
            f = up(fireball(lt))
            flash = max(0.0, 1 - lt / 0.25)
            shk = 40 * max(0.0, 1 - lt / 1.5)
            f *= 1 - ramp(t, 30.6, 31.0)
        elif t < 35.3:
            f = np.zeros((H, W, 3), np.float32)
            L["t1"].draw(f, env(t, 31.3, 33.4, 0.6, 0.3))
            L["t2"].draw(f, env(t, 33.5, 35.0, 0.4, 0.0))
            if t >= 35.0:
                lt = t - 35.0
                f += up(muzzle(0.4, 0.5, 1 - lt / 0.3))
                draw_hole(f, self.hole2, 1.0)
                flash = max(0.0, 1 - lt / 0.12)
                shk = 30
        elif t < 43.0:
            lt = t - 35.3
            f = up(sunset(5.5 + lt * 0.1, dark=0.72) + embers(lt) * 0.9)
            a = ramp(lt, 0.0, 0.5)
            L["title"].draw(f, a * (1 - ramp(t, 42.4, 43.0)), shine=ramp(lt, 1.2, 3.6))
            L["sub"].draw(f, env(t, 37.0, 43.0, 0.8, 0.6))
            draw_hole(f, self.hole2, 1 - ramp(lt, 0, 0.6))
            flash = max(0.0, 1 - lt / 0.2) * 0.8
        else:
            lt = t - 43.0
            f = up(embers(lt + 8, seed=6, n=70) * 0.6)
            a = 1 - ramp(t, 47.0, 48.0)
            L["end1"].draw(f, ramp(lt, 0, 0.5) * a, shine=ramp(lt, 1.5, 3.5))
            L["end2"].draw(f, ramp(lt, 1.5, 2.2) * a)
            L["end3"].draw(f, ramp(lt, 2.4, 3.2) * a)
        # global finishing: shake, flash, grain, letterbox
        f = shake(f, shk, t)
        if flash > 0:
            f = f + flash * (1 - f) * np.array([1.0, 0.95, 0.85], np.float32)
        g = self.grain[int(t * FPS) % len(self.grain)]
        g = np.repeat(np.repeat(g, 2, 0), 2, 1)
        f = f + g * (0.3 + 0.7 * f)
        f[:BAR] = 0
        f[H - BAR:] = 0
        return (np.clip(f, 0, 1) * 255).astype(np.uint8)


def render_segment(args):
    seg, f0, f1 = args
    r = Renderer()
    path = os.path.join(OUT, f"seg{seg:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                          "-preset", "medium", "-crf", "20", "-tune", "film", "-pix_fmt", "yuv420p",
                          path], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(r.frame(fi / FPS).tobytes())
    p.stdin.close()
    p.wait()
    return path


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    total = int(DUR * FPS)
    nseg = workers * 3
    bounds = np.linspace(0, total, nseg + 1).astype(int)
    jobs = [(i, bounds[i], bounds[i + 1]) for i in range(nseg)]
    with Pool(workers) as pool:
        paths = pool.map(render_segment, jobs)
    with open(os.path.join(OUT, "list.txt"), "w") as fh:
        for pth in paths:
            fh.write(f"file '{os.path.abspath(pth)}'\n")
    print("segments done", len(paths))
