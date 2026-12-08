#!/usr/bin/env python3
"""Render the eight original scenes of "Astral Age", a pilot for an 80s
New Age space magic fantasy series.

Every pixel here is drawn by this program alone: vertical gradients,
nebula glows, starfields, a crescent moon, a floating crystal, a hooded
star-mage, a portal ring, aurora ribbons, twin moons, a crystal spire
and a closing starburst. No image is borrowed, traced or downloaded.

Usage:  python3 generate_video.py <output-dir>
Writes scene-0.png ... scene-7.png (540x960) into <output-dir>.
Standard library only.
"""

import math
import os
import random
import struct
import sys
import zlib

W, H = 540, 960


def clamp255(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


class Canvas:
    """A flat RGB framebuffer with small drawing helpers."""

    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _idx(self, x, y):
        return (y * W + x) * 3

    def set(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = self._idx(x, y)
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def add(self, x, y, r, g, b):
        if 0 <= x < W and 0 <= y < H:
            i = self._idx(x, y)
            px = self.px
            px[i] = clamp255(px[i] + r)
            px[i + 1] = clamp255(px[i + 1] + g)
            px[i + 2] = clamp255(px[i + 2] + b)

    def vgrad(self, stops):
        """Fill with a vertical gradient. stops: [(0..1, (r,g,b)), ...]."""
        px = self.px
        for y in range(H):
            t = y / (H - 1)
            for k in range(len(stops) - 1):
                p0, c0 = stops[k]
                p1, c1 = stops[k + 1]
                if p0 <= t <= p1:
                    f = 0.0 if p1 == p0 else (t - p0) / (p1 - p0)
                    r = clamp255(c0[0] + (c1[0] - c0[0]) * f)
                    g = clamp255(c0[1] + (c1[1] - c0[1]) * f)
                    b = clamp255(c0[2] + (c1[2] - c0[2]) * f)
                    break
            else:
                r, g, b = stops[-1][1]
            base = y * W * 3
            for x in range(W):
                px[base + x * 3] = r
                px[base + x * 3 + 1] = g
                px[base + x * 3 + 2] = b

    def blob(self, cx, cy, rx, ry, color, peak=1.0):
        """Soft elliptical nebula glow, added over the canvas."""
        x0 = max(0, int(cx - rx))
        x1 = min(W - 1, int(cx + rx))
        y0 = max(0, int(cy - ry))
        y1 = min(H - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            for x in range(x0, x1 + 1):
                dx = (x - cx) / rx
                d2 = dx * dx + dy * dy
                if d2 >= 1.0:
                    continue
                fall = math.exp(-3.0 * d2) * peak
                self.add(x, y, color[0] * fall, color[1] * fall,
                         color[2] * fall)

    def disc(self, cx, cy, r, color, additive=False):
        r2 = r * r
        x0 = max(0, int(cx - r))
        x1 = min(W - 1, int(cx + r))
        y0 = max(0, int(cy - r))
        y1 = min(H - 1, int(cy + r))
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                if dx * dx + dy * dy <= r2:
                    if additive:
                        self.add(x, y, *color)
                    else:
                        self.set(x, y, color)

    def ring(self, cx, cy, r, thick, color):
        for a in range(0, 720):
            th = a * math.pi / 360.0
            self.disc(int(cx + r * math.cos(th)), int(cy + r * math.sin(th)),
                      thick, color, additive=True)

    def poly(self, points, color):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in points]
        y0 = max(0, int(min(ys)))
        y1 = min(H - 1, int(max(ys)))
        n = len(points)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, y0p = points[i]
                x1, y1p = points[(i + 1) % n]
                if (y0p <= y < y1p) or (y1p <= y < y0p):
                    xs.append(x0 + (y - y0p) * (x1 - x0) / (y1p - y0p))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(xs[k]))
                xb = min(W - 1, int(xs[k + 1]))
                for x in range(xa, xb + 1):
                    self.set(x, y, color)

    def line(self, x0, y0, x1, y1, w, color):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        steps = int(length) + 1
        for s in range(steps + 1):
            t = s / steps
            self.disc(int(x0 + dx * t), int(y0 + dy * t), w, color)

    def star(self, x, y, r, color):
        self.disc(x, y, max(1, r), color, additive=True)
        if r >= 2:
            self.line(x - r * 3, y, x + r * 3, y, 1, color)
            self.line(x, y - r * 3, x, y + r * 3, 1, color)

    def starfield(self, rng, count, y_max=H, bright=1.0):
        for _ in range(count):
            x = rng.randint(0, W - 1)
            y = rng.randint(0, y_max - 1)
            r = rng.choice([1, 1, 1, 2, 2, 3])
            b = rng.uniform(0.35, 1.0) * bright
            tint = rng.choice([(255, 255, 255), (255, 240, 200),
                               (200, 220, 255), (255, 210, 230)])
            self.star(x, y, r, (int(tint[0] * b), int(tint[1] * b),
                                int(tint[2] * b)))

    def save_png(self, path):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            raw += self.px[y * W * 3:(y + 1) * W * 3]

        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        png += chunk(b"IEND", b"")
        with open(path, "wb") as fh:
            fh.write(png)


# ---------------------------------------------------------------- scenes

def scene_moonrise(cv, rng):
    cv.vgrad([(0.0, (8, 6, 32)), (0.55, (28, 14, 64)), (1.0, (64, 24, 78))])
    cv.blob(120, 300, 220, 160, (150, 60, 140), 0.55)
    cv.blob(430, 650, 240, 180, (40, 120, 140), 0.5)
    cv.blob(280, 120, 180, 120, (90, 60, 160), 0.6)
    cv.starfield(rng, 260)
    cv.blob(400, 210, 130, 130, (255, 220, 150), 0.25)
    cv.disc(400, 210, 78, (250, 232, 170))
    cv.disc(428, 186, 72, (21, 13, 54))  # bite out the crescent
    cv.poly([(0, 960), (0, 860), (90, 800), (180, 872), (300, 812),
             (420, 880), (540, 830), (540, 960)], (10, 8, 30))


def scene_crystal(cv, rng):
    cv.vgrad([(0.0, (6, 24, 40)), (0.6, (12, 52, 66)), (1.0, (30, 90, 80))])
    cv.blob(270, 420, 260, 220, (60, 200, 190), 0.5)
    cv.starfield(rng, 200)
    cx, cy = 270, 430
    cv.blob(cx, cy, 190, 210, (120, 240, 230), 0.7)
    top, right, bottom, left = (cx, cy - 190), (cx + 78, cy - 10), (cx, cy + 130), (cx - 78, cy - 10)
    cv.poly([top, right, bottom, left], (150, 235, 225))
    cv.poly([top, (cx, cy - 10), bottom, left], (90, 190, 200))
    cv.poly([top, right, bottom, (cx, cy - 10)], (200, 250, 245))
    cv.line(top[0], top[1], bottom[0], bottom[1], 2, (240, 255, 250))
    cv.poly([(0, 960), (0, 900), (140, 860), (270, 905), (400, 858),
             (540, 900), (540, 960)], (8, 18, 30))
    for a in range(0, 360, 45):
        th = a * math.pi / 180
        cv.star(int(cx + 130 * math.cos(th)), int(cy + 110 * math.sin(th)),
                2, (220, 250, 255))


def scene_mage(cv, rng):
    cv.vgrad([(0.0, (14, 10, 46)), (0.5, (52, 22, 82)), (1.0, (110, 52, 88))])
    cv.blob(120, 180, 200, 140, (170, 90, 160), 0.5)
    cv.starfield(rng, 230)
    cv.blob(420, 170, 60, 60, (230, 200, 160), 0.6)
    cv.disc(420, 170, 44, (235, 210, 165))
    for a in range(0, 360, 6):
        th = a * math.pi / 180
        cv.set(int(420 + 62 * math.cos(th)), int(170 + 18 * math.sin(th)),
               (220, 190, 140))
    cx, base = 250, 880
    cv.poly([(0, 960), (0, 830), (120, 780), (250, 815), (400, 775),
             (540, 835), (540, 960)], (12, 10, 34))
    robe = [(cx - 40, base), (cx - 30, base - 150), (cx - 14, base - 195),
            (cx + 14, base - 195), (cx + 30, base - 150), (cx + 40, base)]
    cv.poly(robe, (8, 7, 22))
    cv.disc(cx, base - 208, 20, (8, 7, 22))
    cv.poly([(cx - 20, base - 208), (cx + 20, base - 208),
             (cx + 12, base - 178), (cx - 12, base - 178)], (8, 7, 22))
    cv.line(cx + 36, base - 8, cx + 48, base - 225, 3, (30, 22, 50))
    cv.blob(cx + 48, base - 232, 34, 34, (255, 210, 120), 0.9)
    cv.disc(cx + 48, base - 232, 12, (255, 225, 150))


def scene_portal(cv, rng):
    cv.vgrad([(0.0, (10, 6, 38)), (0.6, (30, 12, 70)), (1.0, (70, 22, 80))])
    cv.starfield(rng, 180)
    cx, cy = 270, 440
    cv.blob(cx, cy, 240, 240, (150, 90, 220), 0.65)
    cv.blob(cx, cy, 150, 150, (90, 200, 230), 0.5)
    for k in range(90):
        th = k * 0.35 + rng.uniform(-0.1, 0.1)
        rr = 60 + (k % 5) * 14
        cv.star(int(cx + rr * math.cos(th)), int(cy + rr * math.sin(th)),
                1, (230, 240, 255))
    cv.ring(cx, cy, 165, 4, (200, 170, 255))
    cv.ring(cx, cy, 150, 2, (140, 230, 255))
    cv.poly([(0, 960), (0, 890), (160, 850), (330, 895), (540, 860),
             (540, 960)], (10, 8, 30))


def scene_aurora(cv, rng):
    cv.vgrad([(0.0, (6, 10, 34)), (0.55, (16, 30, 60)), (1.0, (40, 60, 70))])
    cv.starfield(rng, 240)
    for band, color, amp in [(330, (80, 230, 170), 46),
                             (270, (120, 160, 255), 60),
                             (390, (230, 120, 200), 36)]:
        for x in range(W):
            yc = band + amp * math.sin(x * 0.011) + 18 * math.sin(x * 0.031 + 1.3)
            for y in range(int(yc - 42), int(yc + 42)):
                if 0 <= y < H:
                    fall = math.exp(-((y - yc) ** 2) / (2 * 20.0 ** 2))
                    cv.add(x, y, color[0] * fall * 0.55,
                           color[1] * fall * 0.55, color[2] * fall * 0.55)
    cv.poly([(0, 700), (70, 620), (150, 680), (240, 610), (330, 675),
             (430, 615), (540, 670), (540, 960), (0, 960)], (10, 14, 34))
    for y in range(730, 950, 16):
        for _ in range(5):
            sx = rng.randint(0, W - 120)
            ln = rng.randint(30, 120)
            tint = rng.choice([(80, 200, 160), (110, 150, 240),
                               (210, 110, 190), (200, 220, 255)])
            fade = 1.0 - (y - 730) / 260.0
            cv.line(sx, y, sx + ln, y, 1,
                    (int(tint[0] * 0.45 * fade), int(tint[1] * 0.45 * fade),
                     int(tint[2] * 0.45 * fade)))


def scene_moons(cv, rng):
    cv.vgrad([(0.0, (24, 12, 52)), (0.5, (74, 30, 84)), (1.0, (140, 70, 80))])
    cv.blob(150, 300, 220, 170, (200, 110, 150), 0.45)
    cv.starfield(rng, 230)
    cv.blob(180, 240, 90, 90, (255, 215, 160), 0.7)
    cv.disc(180, 240, 62, (250, 228, 180))
    cv.disc(200, 226, 9, (225, 200, 150))
    cv.disc(165, 262, 7, (225, 200, 150))
    cv.blob(400, 150, 60, 60, (255, 200, 110), 0.8)
    cv.disc(400, 150, 38, (255, 214, 130))
    cv.poly([(0, 960), (0, 880), (130, 830), (270, 878), (410, 832),
             (540, 880), (540, 960)], (12, 10, 34))
    cx, cy = 270, 700
    cv.blob(cx, cy, 90, 110, (150, 230, 235), 0.55)
    cv.poly([(cx, cy - 95), (cx + 34, cy - 6), (cx, cy + 62), (cx - 34, cy - 6)],
            (170, 235, 230))
    cv.poly([(cx, cy - 95), (cx, cy - 6), (cx, cy + 62), (cx - 34, cy - 6)],
            (110, 200, 210))


def scene_spire(cv, rng):
    cv.vgrad([(0.0, (12, 8, 44)), (0.55, (44, 18, 84)), (1.0, (96, 40, 90))])
    cv.blob(270, 350, 240, 200, (160, 90, 200), 0.5)
    cv.starfield(rng, 220)
    cx = 270
    cv.blob(cx, 520, 130, 260, (140, 220, 250), 0.7)
    cv.poly([(cx, 180), (cx + 52, 520), (cx + 30, 760), (cx - 30, 760),
             (cx - 52, 520)], (170, 235, 245))
    cv.poly([(cx, 180), (cx, 520), (cx + 30, 760), (cx - 30, 760),
             (cx - 52, 520)], (100, 190, 210))
    cv.poly([(cx, 180), (cx + 52, 520), (cx, 520)], (215, 250, 250))
    cv.blob(cx, 180, 60, 60, (255, 240, 180), 0.95)
    cv.disc(cx, 180, 16, (255, 245, 200))
    for dx in (-120, -60, 60, 120):
        cv.poly([(cx, 200), (cx + dx, 940), (cx + dx + 26, 940)],
                (120, 180, 220))
    cv.poly([(0, 960), (0, 900), (150, 860), (270, 905), (400, 862),
             (540, 900), (540, 960)], (10, 9, 30))
    cv.poly([(cx - 90, 905), (cx - 84, 845), (cx - 76, 905)], (6, 6, 18))


def scene_starburst(cv, rng):
    cv.vgrad([(0.0, (8, 6, 30)), (0.6, (26, 12, 60)), (1.0, (60, 20, 74))])
    cv.starfield(rng, 200)
    cx, cy = 270, 460
    for r in (300, 220, 150):
        cv.ring(cx, cy, r, 2, (150, 140, 255))
    px = cv.px
    for y in range(H):
        dy = y - cy
        for x in range(W):
            dx = x - cx
            dist = math.hypot(dx, dy)
            if dist > 320 or dist < 1:
                continue
            th = math.atan2(dy, dx)
            rays = max(0.0, math.cos(th * 8)) ** 6
            core = math.exp(-(dist ** 2) / (2 * 90.0 ** 2))
            glow = (rays * 0.8 + core) * math.exp(-dist / 260.0)
            if glow <= 0.01:
                continue
            i = (y * W + x) * 3
            px[i] = clamp255(px[i] + 255 * glow)
            px[i + 1] = clamp255(px[i + 1] + 225 * glow)
            px[i + 2] = clamp255(px[i + 2] + 170 * glow)
    cv.blob(cx, cy, 70, 70, (255, 240, 190), 1.0)
    cv.disc(cx, cy, 26, (255, 248, 220))
    cv.star(cx, cy, 6, (255, 250, 230))


SCENES = [scene_moonrise, scene_crystal, scene_mage, scene_portal,
          scene_aurora, scene_moons, scene_spire, scene_starburst]


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "build/scenes"
    os.makedirs(out_dir, exist_ok=True)
    for i, scene in enumerate(SCENES):
        cv = Canvas()
        scene(cv, random.Random(1000 + i))
        path = os.path.join(out_dir, f"scene-{i}.png")
        cv.save_png(path)
        print(f"wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
