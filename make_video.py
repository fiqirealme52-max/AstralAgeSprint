#!/usr/bin/env python3
"""Render the pilot for an 80s New Age space magic fantasy series.

A 48-second vertical video (1080x1920, 30 fps) in eight six-second shots.
A hooded traveller crosses a chrome-and-nebula world, lights a sigil gate,
raises a glowing orb, and is remembered at the end. Frames are drawn with
PIL and numpy; the soundtrack is a synthesized synth pad; ffmpeg assembles
the final file. Run: python3 make_video.py
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

W, H = 1080, 1920
FPS = 30
DUR = 48
NFRAMES = FPS * DUR
SHOT_LEN = DUR // 8
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "video.mp4")

NW, NH = 1600, 2800
GW, GH = 270, 480
GS = GW / W

CHROME = None


def lerp(a, b, u):
    return a + (b - a) * u


def make_nebula():
    rng = np.random.default_rng(11)
    y, x = np.mgrid[0:NH, 0:NW].astype(np.float32)
    img = np.zeros((NH, NW, 3), np.float32)
    t = (y / NH)[..., None]
    top = np.array([12, 9, 46], np.float32)
    bot = np.array([44, 14, 82], np.float32)
    img += top * (1 - t) + bot * t
    palette = [
        (150, 60, 190),
        (215, 60, 140),
        (40, 190, 190),
        (90, 40, 160),
        (235, 150, 60),
        (60, 90, 220),
    ]
    for _ in range(16):
        cx = rng.uniform(0, NW)
        cy = rng.uniform(0, NH)
        sx = rng.uniform(140, 480)
        sy = rng.uniform(140, 480)
        amp = rng.uniform(0.25, 0.85)
        col = np.array(palette[int(rng.integers(0, len(palette)))], np.float32)
        g = np.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2))
        img += g[..., None] * col * amp
    img += rng.normal(0, 4, (NH, NW, 1)).astype(np.float32)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def make_stars(n=380, seed=5):
    rng = np.random.default_rng(seed)
    stars = []
    for _ in range(n):
        stars.append((
            float(rng.uniform(0, NW)),
            float(rng.uniform(0, NH)),
            float(rng.uniform(0.6, 2.4)),
            float(rng.uniform(0.35, 1.0)),
            float(rng.uniform(0, 2 * math.pi)),
            float(rng.uniform(1.5, 4.0)),
            int(rng.integers(0, 3)),
        ))
    return stars


def make_vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
    v = np.clip(1.0 - 0.55 * np.clip(d - 0.55, 0, None) ** 2, 0.35, 1.0)
    grey = Image.fromarray((v * 255).astype(np.uint8), "L")
    return Image.merge("RGB", (grey, grey, grey))


_SLAB_CACHE = {}


def get_slab(w, h):
    key = (w, h)
    slab = _SLAB_CACHE.get(key)
    if slab is None:
        slab = CHROME.resize((w, h))
        _SLAB_CACHE[key] = slab
    return slab


def make_chrome_gradient():
    h, w = 256, 64
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    base = 205 - 145 * y
    sheen = 65 * np.exp(-((x + y - 0.9) ** 2) / 0.02)
    edge = 1 - 0.35 * (np.abs(x - 0.5) * 2) ** 3
    v = np.clip((base + sheen) * edge, 0, 255)
    rgb = np.repeat(v[..., None], 3, axis=2)
    rgb[..., 2] = np.clip(rgb[..., 2] * 1.08, 0, 255)
    return Image.fromarray(rgb.astype(np.uint8), "RGB")


def draw_stars(draw, stars, left, top, s, t, streak):
    cx, cy = W / 2, H / 2
    for (sx, sy, r, base, phase, period, tint) in stars:
        x = (sx - left) * s
        y = (sy - top) * s
        if x < -40 or x > W + 40 or y < -40 or y > H + 40:
            continue
        tw = 0.6 + 0.4 * math.sin(2 * math.pi * t / period + phase)
        b = base * tw
        if tint == 1:
            col = (255, int(220 * b), int(170 * b))
        elif tint == 2:
            col = (int(200 * b), int(225 * b), 255)
        else:
            col = (int(255 * b), int(255 * b), int(255 * b))
        if streak > 0.05 and base > 0.55:
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy) or 1.0
            L = streak * 45 * (d / 900.0)
            ux, uy = dx / d, dy / d
            pale = (int(190 * b), int(210 * b), 255)
            draw.line([x - ux * L, y - uy * L, x + ux * L, y + uy * L],
                      fill=pale, width=1)
        else:
            rr = max(0.7, r * s * (0.7 + 0.5 * b))
            draw.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col)
            if r > 1.9 and b > 0.75:
                draw.line([x - r * s * 3, y, x + r * s * 3, y], fill=col, width=1)
                draw.line([x, y - r * s * 3, x, y + r * s * 3], fill=col, width=1)


def draw_ground(draw, gd, horizon_y, t):
    draw.polygon([(0, horizon_y), (W, horizon_y), (W, H), (0, H)],
                 fill=(12, 10, 28))
    for i in range(10):
        x = (i * 211 + 60) % W
        ln = 15 + ((i * 37) % 30)
        a = 25 + ((i * 17) % 20)
        draw.line([x, horizon_y + 8, x, horizon_y + 8 + ln],
                  fill=(70, 60, 120, a), width=2)
    gd.rectangle([0, (horizon_y - 6) * GS, W * GS, (horizon_y + 6) * GS],
                 fill=(120, 70, 160))


def draw_monolith(img, draw, gd, x, base_y, w, h):
    w, h = int(w), int(h)
    bx0, by0 = int(x - w / 2), int(base_y - h)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    top_w = w * 0.72
    md.polygon([(w / 2 - top_w / 2, 0), (w / 2 + top_w / 2, 0),
                (w, h), (0, h)], fill=255)
    slab = get_slab(w, h)
    img.paste(slab, (bx0, by0), mask)
    draw.line([bx0 + (w - top_w) / 2, by0, bx0, by0 + h],
              fill=(238, 242, 255), width=3)
    draw.line([bx0 + w - (w - top_w) / 2, by0, bx0 + w, by0 + h],
              fill=(150, 160, 190), width=2)
    gd.ellipse([(x - w * 0.9) * GS, (base_y - 14) * GS,
                (x + w * 0.9) * GS, (base_y + 14) * GS],
               fill=(70, 120, 160))


def draw_gate(draw, gd, cx, cy, r, glow_amt):
    g = int(60 + 120 * glow_amt)
    gd.ellipse([(cx - r) * GS, (cy - r) * GS, (cx + r) * GS, (cy + r) * GS],
               fill=(30, int(g * 0.7), int(g * 0.9)))
    gd.ellipse([(cx - r * 1.05) * GS, (cy - r * 1.05) * GS,
                (cx + r * 1.05) * GS, (cy + r * 1.05) * GS],
               outline=(int(80 + 120 * glow_amt), 200, 200), width=4)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                 outline=(90, 230, 230), width=8)
    draw.ellipse([cx - r * 0.88, cy - r * 0.88, cx + r * 0.88, cy + r * 0.88],
                 outline=(255, 200, 90), width=3)
    for k in range(24):
        ang = 2 * math.pi * k / 24
        x1 = cx + math.cos(ang) * r * 0.94
        y1 = cy + math.sin(ang) * r * 0.94
        x2 = cx + math.cos(ang) * r * 1.06
        y2 = cy + math.sin(ang) * r * 1.06
        draw.line([x1, y1, x2, y2], fill=(200, 240, 255), width=3)
    # faint inner rings and a bright core inside the disc
    draw.ellipse([cx - r * 0.6, cy - r * 0.6, cx + r * 0.6, cy + r * 0.6],
                 outline=(120, 200, 220, 90), width=2)
    draw.ellipse([cx - r * 0.35, cy - r * 0.35, cx + r * 0.35, cy + r * 0.35],
                 outline=(255, 210, 120, 90), width=2)
    gd.ellipse([(cx - r * 0.22) * GS, (cy - r * 0.22) * GS,
                (cx + r * 0.22) * GS, (cy + r * 0.22) * GS],
               fill=(int(60 + 90 * glow_amt), 170, 180))


def draw_traveller(img, draw, gd, x, feet_y, h, pose, sigil, t, arm=0.0):
    u = float(h)
    bob = 0.0
    lean = 0.0
    if pose == "walk":
        bob = -6 * abs(math.sin(t * math.pi * 2 / 0.9))
        lean = 0.03
    pts = [(-0.16, -0.80), (0.16, -0.80), (0.20, -0.55), (0.24, -0.30),
           (0.33, -0.06), (0.28, 0.00), (0.14, -0.03), (0.0, 0.01),
           (-0.14, -0.03), (-0.28, 0.00), (-0.33, -0.06), (-0.24, -0.30),
           (-0.20, -0.55)]
    poly = []
    for (px, py) in pts:
        lx = px + lean * (-py)
        poly.append((x + lx * u, feet_y + bob + py * u))
    # thin glowing rim around the cloak
    gpoly = [(px * GS, py * GS) for (px, py) in poly]
    gd.line(gpoly + [gpoly[0]], fill=(90, 130, 165), width=2, joint="curve")
    # soft pool of light under the feet
    gd.ellipse([(x - 0.35 * u) * GS, (feet_y - 4) * GS,
                (x + 0.35 * u) * GS, (feet_y + 26) * GS],
               fill=(55, 40, 95))
    draw.polygon(poly, fill=(20, 16, 42))
    # hood
    hx, hy = x, feet_y + bob - 0.86 * u
    draw.ellipse([hx - 0.15 * u, hy - 0.14 * u, hx + 0.15 * u, hy + 0.14 * u],
                 fill=(16, 13, 36))
    gd.ellipse([(hx - 0.15 * u) * GS, (hy - 0.14 * u) * GS,
                (hx + 0.15 * u) * GS, (hy + 0.14 * u) * GS],
               outline=(90, 130, 165), width=2)
    draw.polygon([(hx - 0.10 * u, hy - 0.10 * u), (hx + 0.02 * u, hy - 0.20 * u),
                  (hx + 0.12 * u, hy - 0.08 * u)], fill=(16, 13, 36))
    # face in shadow, with two faint eye glints
    draw.ellipse([hx - 0.075 * u, hy - 0.09 * u, hx + 0.075 * u, hy + 0.11 * u],
                 fill=(2, 2, 6))
    gd.ellipse([(hx - 0.028 * u - 2) * GS, (hy - 0.01 * u - 2) * GS,
                (hx - 0.028 * u + 2) * GS, (hy - 0.01 * u + 2) * GS],
               fill=(40, 160, 160))
    gd.ellipse([(hx + 0.028 * u - 2) * GS, (hy - 0.01 * u - 2) * GS,
                (hx + 0.028 * u + 2) * GS, (hy - 0.01 * u + 2) * GS],
               fill=(40, 160, 160))
    # glowing sigil on the chest
    sx, sy = x, feet_y + bob - 0.60 * u
    sr = 0.055 * u
    draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr],
                 outline=(255, 200, 90), width=3)
    draw.line([sx - sr, sy, sx + sr, sy], fill=(255, 210, 110), width=2)
    draw.line([sx, sy - sr, sx, sy + sr], fill=(255, 210, 110), width=2)
    g = int(140 + 115 * sigil)
    gd.ellipse([(sx - sr * 1.6) * GS, (sy - sr * 1.6) * GS,
                (sx + sr * 1.6) * GS, (sy + sr * 1.6) * GS],
               fill=(g, int(g * 0.75), 30))
    # raised arm holding the orb
    orb_pos = None
    if arm > 0:
        shx, shy = x + 0.16 * u, feet_y + bob - 0.70 * u
        hx2 = x + lerp(0.20, 0.42, arm) * u
        hy2 = feet_y + bob - lerp(0.72, 1.06, arm) * u
        draw.line([shx, shy, hx2, hy2], fill=(20, 16, 42), width=int(0.05 * u))
        orb_pos = (hx2, hy2 - 0.04 * u)
    return orb_pos


def draw_orb(draw, gd, ox, oy, r, bright):
    for k in range(12):
        ang = 2 * math.pi * k / 12 + 0.3
        x1, y1 = ox + math.cos(ang) * r * 1.2, oy + math.sin(ang) * r * 1.2
        x2, y2 = ox + math.cos(ang) * r * 2.6, oy + math.sin(ang) * r * 2.6
        draw.line([x1, y1, x2, y2], fill=(255, 220, 140, int(90 * bright)), width=3)
    draw.ellipse([ox - r, oy - r, ox + r, oy + r],
                 outline=(255, 210, 110), width=3)
    draw.ellipse([ox - r * 0.55, oy - r * 0.55, ox + r * 0.55, oy + r * 0.55],
                 fill=(255, 244, 214))
    g = int(200 * bright)
    gd.ellipse([(ox - r * 2.2) * GS, (oy - r * 2.2) * GS,
                (ox + r * 2.2) * GS, (oy + r * 2.2) * GS],
               fill=(g, int(g * 0.8), 40))


def shot_params(shot, u, t):
    if shot == 0:  # opening: traveller against the nebula, monolith on the horizon
        return dict(cam=(800, lerp(1500, 1440, u), lerp(1.22, 1.08, u)),
                    trav=(540, 1700, 680, "stand"), sigil=0.9, orb=0.0,
                    gate=0.0, streak=0.0, horizon=1250,
                    monoliths=[(820, 1250, 90, 380)], boost=1.0, arm=0.0)
    if shot == 1:  # journey: walking across a starfield plain
        return dict(cam=(lerp(700, 880, u), lerp(1450, 1420, u), lerp(1.15, 1.10, u)),
                    trav=(lerp(250, 830, u), 1700, 460, "walk"), sigil=0.6,
                    orb=0.0, gate=0.0, streak=0.0, horizon=1300,
                    monoliths=[(lerp(150, -80, u), 1300, 70, 300),
                               (lerp(500, 300, u), 1300, 80, 420),
                               (lerp(900, 700, u), 1300, 60, 260)],
                    boost=1.0, arm=0.0)
    if shot == 2:  # chrome geometry: tall slabs, teal rim light
        return dict(cam=(720, 1200, 1.12),
                    trav=(420, 1680, 560, "stand"), sigil=0.7, orb=0.0,
                    gate=0.0, streak=0.0, horizon=1200,
                    monoliths=[(180, 1200, 100, 700), (430, 1200, 80, 900),
                               (700, 1200, 110, 780), (950, 1200, 70, 520)],
                    boost=1.0, arm=0.0)
    if shot == 3:  # the sigil gate lights up as the traveller approaches
        return dict(cam=(720, 1250, 1.10),
                    trav=(540, 1720, lerp(520, 560, u), "walk"), sigil=0.8,
                    orb=0.0, gate=lerp(0.3, 1.0, u), streak=0.0, horizon=1300,
                    monoliths=[(120, 1300, 60, 240), (960, 1300, 60, 240)],
                    boost=1.0, arm=0.0)
    if shot == 4:  # climax begins: sigil blazes, arm starts to rise
        return dict(cam=(720, lerp(1280, 1220, u), lerp(1.10, 1.05, u)),
                    trav=(540, 1700, 640, "raise"), sigil=lerp(0.7, 1.0, u),
                    orb=lerp(0.0, 0.5, u), gate=0.0, streak=0.2, horizon=1500,
                    monoliths=[], boost=1.05, arm=lerp(0.0, 0.7, u))
    if shot == 5:  # the orb: arm raised, light rays, nebula swirling
        return dict(cam=(720, lerp(1220, 1180, u), lerp(1.05, 1.02, u)),
                    trav=(540, 1700, 660, "raise"), sigil=1.0,
                    orb=0.85, gate=0.0, streak=0.5, horizon=1500,
                    monoliths=[], boost=1.10, arm=1.0)
    if shot == 6:  # peak: full blaze, star streaks
        return dict(cam=(720, lerp(1180, 1150, u), lerp(1.02, 1.0, u)),
                    trav=(540, 1700, 680, "raise"), sigil=1.0,
                    orb=1.0, gate=0.0, streak=1.0, horizon=1500,
                    monoliths=[], boost=1.15, arm=1.0)
    # ending: the traveller again, same silhouette as the opening, nebula calm
    return dict(cam=(720, lerp(1240, 1280, u), lerp(1.08, 1.22, u)),
                trav=(540, 1700, 680, "stand"), sigil=0.7, orb=0.0,
                gate=0.0, streak=0.0, horizon=1250,
                monoliths=[(820, 1250, 90, 380)], boost=1.0, arm=0.0)


def render_frame(t, nebula, stars, vignette):
    shot = min(7, int(t // SHOT_LEN))
    u = (t - shot * SHOT_LEN) / SHOT_LEN
    P = shot_params(shot, u, t)
    cx, cy, zoom = P["cam"]
    cw, ch = W * zoom, H * zoom
    left = max(0.0, min(NW - cw, cx - cw / 2))
    top = max(0.0, min(NH - ch, cy - ch / 2))
    crop = nebula.crop((int(left), int(top), int(left + cw), int(top + ch)))
    img = crop.resize((W, H), Image.BILINEAR)
    if P.get("boost", 1.0) != 1.0:
        img = ImageEnhance.Brightness(img).enhance(P["boost"])
    draw = ImageDraw.Draw(img, "RGBA")
    glow = Image.new("RGB", (GW, GH), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    s = W / cw
    draw_stars(draw, stars, left, top, s, t, P.get("streak", 0.0))
    if P.get("horizon") is not None:
        draw_ground(draw, gd, P["horizon"], t)
    for m in P.get("monoliths", []):
        draw_monolith(img, draw, gd, *m)
    if P.get("gate", 0.0) > 0:
        draw_gate(draw, gd, 540, 950, 380, P["gate"])
    tx, tfy, th, pose = P["trav"]
    orb_pos = draw_traveller(img, draw, gd, tx, tfy, th, pose,
                             P.get("sigil", 0.7), t, P.get("arm", 0.0))
    if orb_pos is not None and P.get("orb", 0.0) > 0:
        draw_orb(draw, gd, orb_pos[0], orb_pos[1], 0.09 * th, P["orb"])
    glow = glow.filter(ImageFilter.GaussianBlur(5))
    glow = glow.resize((W, H), Image.BILINEAR)
    img = ImageChops.screen(img, glow)
    return ImageChops.multiply(img, vignette)


def make_audio(path, dur=DUR, sr=44100):
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    freqs = [110.0, 164.81, 220.0, 277.18, 329.63]
    sig = np.zeros_like(t)
    for i, f in enumerate(freqs):
        for det in (-0.45, 0.0, 0.45):
            env = 0.5 + 0.5 * np.sin(2 * np.pi * (0.05 + 0.012 * i) * t + i * 1.3)
            amp = 0.30 if i == 0 else 0.18
            sig += np.sin(2 * np.pi * (f + det) * t) * env * amp
    attack = np.clip(t / 4.0, 0, 1)
    release = np.clip((dur - t) / 6.0, 0, 1)
    sig *= attack * release
    rng = np.random.default_rng(3)
    noise = rng.normal(0, 1, len(t))
    kernel = np.ones(201) / 201
    lp = np.convolve(noise, kernel, mode="same")
    sig += lp * 0.10
    out = sig.copy()
    for delay, decay in ((0.45, 0.35), (0.9, 0.20), (1.35, 0.10)):
        d = int(delay * sr)
        out[d:] += sig[:-d] * decay
    peak = np.max(np.abs(out))
    if peak > 0:
        out /= peak
    out *= 0.85
    left = out
    right = np.roll(out, int(0.008 * sr))
    stereo = np.stack([left, right], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def test_frames():
    global CHROME
    nebula = make_nebula()
    stars = make_stars()
    vignette = make_vignette()
    CHROME = make_chrome_gradient()
    outdir = "/tmp/astral-test"
    os.makedirs(outdir, exist_ok=True)
    for i in range(8):
        t = (i + 0.5) * DUR / 8
        frame = render_frame(t, nebula, stars, vignette)
        frame.save(os.path.join(outdir, f"test-{i}.png"))
        print(f"saved test-{i}.png (t={t:.1f}s)", flush=True)


def main():
    global CHROME
    print("building nebula...", flush=True)
    nebula = make_nebula()
    stars = make_stars()
    vignette = make_vignette()
    CHROME = make_chrome_gradient()
    audio_path = os.path.join(HERE, "_audio.wav")
    print("synthesizing audio...", flush=True)
    make_audio(audio_path)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", audio_path,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "18", "-preset", "medium",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        "-shortest", OUT,
    ]
    print("rendering frames...", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in range(NFRAMES):
        t = f / FPS
        frame = render_frame(t, nebula, stars, vignette)
        try:
            proc.stdin.write(frame.tobytes())
        except BrokenPipeError:
            break
        if f % 150 == 0:
            print(f"frame {f}/{NFRAMES} ({t:.1f}s)", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if os.path.exists(audio_path):
        os.remove(audio_path)
    if rc != 0:
        raise SystemExit(f"ffmpeg failed with code {rc}")
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_frames()
    else:
        main()
