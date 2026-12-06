#!/usr/bin/env python3
"""Draw the cutest puppy with pure-stdlib procedural code.

Renders at 2x supersampling (2048x2048) and box-downsamples to a smooth
1024x1024 RGB PNG written with a hand-rolled zlib/struct encoder.
Deterministic: fixed seed, no network, no external assets.
"""
import math
import random
import struct
import zlib

W = 1024
SS = 1
RW = W * SS  # render width (1x with analytic edge feathering)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))


def clamp255(v):
    return 0 if v < 0 else 255 if v > 255 else int(round(v))


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def blend(self, x, y, color, alpha=1.0):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        if alpha >= 1.0:
            self.px[i] = clamp255(color[0])
            self.px[i + 1] = clamp255(color[1])
            self.px[i + 2] = clamp255(color[2])
        else:
            ia = 1.0 - alpha
            self.px[i] = clamp255(color[0] * alpha + self.px[i] * ia)
            self.px[i + 1] = clamp255(color[1] * alpha + self.px[i + 1] * ia)
            self.px[i + 2] = clamp255(color[2] * alpha + self.px[i + 2] * ia)

    def fill_vertical_gradient(self, top, mid, bottom):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = lerp_color(top, mid, t * 2) if t < 0.5 else lerp_color(mid, bottom, (t - 0.5) * 2)
            row = bytes((clamp255(c[0]), clamp255(c[1]), clamp255(c[2]))) * self.w
            self.px[y * self.w * 3:(y + 1) * self.w * 3] = row

    def radial_glow(self, cx, cy, radius, color, strength):
        if strength <= 0:
            return
        px = self.px
        w = self.w
        r2 = radius * radius
        cr, cg, cb = color
        x0 = max(0, int(cx - radius)); x1 = min(self.w - 1, int(cx + radius))
        y0 = max(0, int(cy - radius)); y1 = min(self.h - 1, int(cy + radius))
        for y in range(y0, y1 + 1):
            dy = y - cy
            dy2 = dy * dy
            base = y * w * 3
            for x in range(x0, x1 + 1):
                dx = x - cx
                d2 = dx * dx + dy2
                if d2 < r2:
                    d = math.sqrt(d2) / radius
                    a = strength * (1.0 - d) * (1.0 - d)
                    ia = 1.0 - a
                    i = base + x * 3
                    px[i] = int(cr * a + px[i] * ia)
                    px[i + 1] = int(cg * a + px[i + 1] * ia)
                    px[i + 2] = int(cb * a + px[i + 2] * ia)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, angle=0.0,
                shade=None, light=(0.35, -0.35)):
        """Filled (optionally rotated, optionally radially shaded) ellipse.
        shade: (edge_color, center_color) for soft volume shading.
        Edges are feathered over ~1.5px for a smooth hand-drawn feel."""
        px = self.px
        w = self.w
        ca, sa = math.cos(angle), math.sin(angle)
        ext = math.hypot(rx, ry) + 2
        feather = 1.6 / min(rx, ry)
        x0 = max(0, int(cx - ext)); x1 = min(self.w - 1, int(cx + ext))
        y0 = max(0, int(cy - ext)); y1 = min(self.h - 1, int(cy + ext))
        cr, cg, cb = color
        if shade is not None:
            (er, eg, eb), (kr, kg, kb) = shade
        lx, ly = light
        irx, iry = 1.0 / rx, 1.0 / ry
        for y in range(y0, y1 + 1):
            dy = y - cy
            base = y * w * 3
            u_row = dy * sa * irx
            v_row = dy * ca * iry
            for x in range(x0, x1 + 1):
                dx = x - cx
                u = dx * ca * irx + u_row
                v = -dx * sa * iry + v_row
                d2 = u * u + v * v
                if d2 >= 1.0 + feather:
                    continue
                d = math.sqrt(d2)
                cov = 1.0 if d <= 1.0 - feather else max(0.0, (1.0 + feather - d) / (2 * feather))
                a = alpha * cov
                if a <= 0.0:
                    continue
                if shade is not None:
                    lum = 0.5 + 0.5 * (u * lx + v * ly)
                    t = (1.0 - d) * 0.85 + (lum - 0.5) * 0.55
                    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
                    r = er + (kr - er) * t
                    g = eg + (kg - eg) * t
                    b = eb + (kb - eb) * t
                else:
                    r, g, b = cr, cg, cb
                i = base + x * 3
                if a >= 0.999:
                    px[i] = int(r); px[i + 1] = int(g); px[i + 2] = int(b)
                else:
                    ia = 1.0 - a
                    px[i] = int(r * a + px[i] * ia)
                    px[i + 1] = int(g * a + px[i + 1] * ia)
                    px[i + 2] = int(b * a + px[i + 2] * ia)

    def circle(self, cx, cy, r, color, alpha=1.0, shade=None):
        self.ellipse(cx, cy, r, r, color, alpha, 0.0, shade)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys))); y1 = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            nodes = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if yy1 == yy2:
                    continue
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    nodes.append(x1 + (y - yy1) / (yy2 - yy1) * (x2 - x1))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                xa = max(0, int(round(nodes[k]))); xb = min(self.w - 1, int(round(nodes[k + 1])))
                for x in range(xa, xb + 1):
                    self.blend(x, y, color, alpha)

    def thick_line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        px = self.px
        w = self.w
        r = width / 2.0
        r2 = (r + 0.8) * (r + 0.8)
        x0 = max(0, int(min(x1, x2) - r - 1)); x1b = min(self.w - 1, int(max(x1, x2) + r + 1))
        y0 = max(0, int(min(y1, y2) - r - 1)); y1b = min(self.h - 1, int(max(y1, y2) + r + 1))
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy or 1.0
        cr, cg, cb = color
        for y in range(y0, y1b + 1):
            base = y * w * 3
            for x in range(x0, x1b + 1):
                t = ((x - x1) * dx + (y - y1) * dy) / length2
                t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
                ex = x - (x1 + t * dx)
                ey = y - (y1 + t * dy)
                d2 = ex * ex + ey * ey
                if d2 <= r2:
                    d = math.sqrt(d2)
                    cov = 1.0 if d <= r - 0.8 else max(0.0, (r + 0.8 - d) / 1.6)
                    a = alpha * cov
                    if a <= 0.0:
                        continue
                    i = base + x * 3
                    if a >= 0.999:
                        px[i] = int(cr); px[i + 1] = int(cg); px[i + 2] = int(cb)
                    else:
                        ia = 1.0 - a
                        px[i] = int(cr * a + px[i] * ia)
                        px[i + 1] = int(cg * a + px[i + 1] * ia)
                        px[i + 2] = int(cb * a + px[i + 2] * ia)

    def bezier_stroke(self, p0, p1, p2, p3, width, color, alpha=1.0, steps=60):
        prev = None
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
            if prev is not None:
                self.thick_line(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)

    def arc_stroke(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0, steps=48):
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            x = cx + rx * math.cos(a)
            y = cy + ry * math.sin(a)
            if prev is not None:
                self.thick_line(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)

    def heart(self, cx, cy, size, color, alpha=1.0):
        pts = []
        for i in range(40):
            t = 2 * math.pi * i / 40
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((cx + x * size / 16.0, cy - y * size / 16.0))
        self.polygon(pts, color, alpha)

    def downsample(self, factor):
        nw, nh = self.w // factor, self.h // factor
        out = bytearray(nw * nh * 3)
        n = factor * factor
        for y in range(nh):
            for x in range(nw):
                r = g = b = 0
                for dy in range(factor):
                    base = ((y * factor + dy) * self.w + x * factor) * 3
                    for dx in range(factor):
                        i = base + dx * 3
                        r += self.px[i]; g += self.px[i + 1]; b += self.px[i + 2]
                o = (y * nw + x) * 3
                out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
        return nw, nh, out


def s(v):
    return v * SS


def draw():
    cv = Canvas(RW, RW)
    rng = random.Random(20261206)

    # --- background: warm morning sky ---
    cv.fill_vertical_gradient((255, 246, 219), (255, 233, 199), (255, 220, 180))
    cv.radial_glow(s(512), s(430), s(560), (255, 252, 235), 0.55)
    cv.radial_glow(s(180), s(150), s(200), (255, 255, 255), 0.35)
    cv.radial_glow(s(860), s(120), s(180), (255, 255, 255), 0.30)

    # soft puffy clouds (clusters of circles, no hard disc edge)
    for (cx, cy) in [(185, 145), (845, 170)]:
        for (dx, dy, r) in [(-70, 8, 34), (-30, -6, 44), (15, -12, 50), (58, -2, 40), (85, 10, 28), (0, 12, 46)]:
            cv.circle(s(cx + dx), s(cy + dy), s(r), (255, 255, 255), 0.72)
        cv.ellipse(s(cx), s(cy + 16), s(95), s(24), (255, 255, 255), 0.55)

    # grass hill
    cv.ellipse(s(512), s(1160), s(760), s(380), (0, 0, 0), 1.0,
               shade=((110, 185, 105), (175, 222, 150)))
    cv.ellipse(s(512), s(1140), s(700), s(340), (0, 0, 0), 0.35,
               shade=((140, 205, 125), (195, 235, 170)))

    # distant daisies on the grass (behind puppy)
    def daisy(cx, cy, scale, petal=(255, 255, 255), center=(255, 205, 80)):
        for k in range(6):
            a = math.pi * k / 3 + 0.3
            cv.ellipse(s(cx + math.cos(a) * 11 * scale), s(cy + math.sin(a) * 11 * scale),
                       s(9 * scale), s(6 * scale), petal, 0.95, a)
        cv.circle(s(cx), s(cy), s(6.5 * scale), center, 1.0)

    for (cx, cy, sc) in [(110, 830, 0.9), (900, 850, 1.0), (180, 920, 1.1), (850, 940, 0.9), (70, 940, 0.8)]:
        daisy(cx, cy, sc)

    # soft ground shadow
    cv.ellipse(s(512), s(905), s(300), s(52), (90, 140, 80), 0.35)

    # --- tail: smooth wagging curve with a fluffy cream tip ---
    cv.bezier_stroke((s(690), s(815)), (s(815), s(790)), (s(865), s(675)), (s(828), s(615)),
                     s(52), (228, 176, 116), 1.0, steps=90)
    cv.bezier_stroke((s(692), s(808)), (s(810), s(782)), (s(856), s(672)), (s(822), s(618)),
                     s(20), (244, 200, 142), 0.55, steps=90)
    for (tx, ty, tr) in [(828, 615, 26), (812, 600, 18), (844, 602, 17)]:
        cv.circle(s(tx), s(ty), s(tr), (255, 243, 220), 1.0)

    # --- body: sitting puppy ---
    cv.ellipse(s(512), s(790), s(215), s(165), (0, 0, 0), 1.0,
               shade=((232, 190, 132), (255, 240, 210)))
    # chest patch
    cv.ellipse(s(512), s(810), s(120), s(120), (255, 250, 238), 0.9)

    # --- floppy ears (behind head) ---
    ear_shade = ((150, 92, 46), (205, 140, 80))
    cv.ellipse(s(232), s(470), s(88), s(215), (0, 0, 0), 1.0, 0.22, ear_shade)
    cv.ellipse(s(792), s(462), s(88), s(215), (0, 0, 0), 1.0, -0.22, ear_shade)
    # inner ears
    cv.ellipse(s(252), s(500), s(46), s(150), (244, 182, 158), 0.85, 0.22)
    cv.ellipse(s(772), s(492), s(46), s(150), (244, 182, 158), 0.85, -0.22)
    # ear fur strokes (very soft, just a hint of texture)
    for side, (ecx, ecy, ang) in enumerate([(232, 470, 0.22), (792, 462, -0.22)]):
        for _ in range(24):
            t = rng.uniform(-0.8, 0.95)
            off = rng.uniform(-0.5, 0.5)
            x = ecx + math.sin(ang) * t * 190 + math.cos(ang) * off * 55
            y = ecy + math.cos(ang) * t * 190 - math.sin(ang) * off * 55
            ln = rng.uniform(10, 20)
            c = (168, 108, 58) if rng.random() < 0.5 else (222, 160, 96)
            cv.thick_line(s(x), s(y), s(x + math.sin(ang) * ln), s(y + math.cos(ang) * ln),
                          s(2.2), c, 0.16)

    # --- head: big and round (baby proportions = instant aww) ---
    cv.ellipse(s(512), s(445), s(302), s(272), (0, 0, 0), 1.0,
               shade=((238, 202, 148), (255, 244, 218)))
    # caramel patch over the puppy's left eye (viewer's right), feathered edge
    cv.ellipse(s(650), s(360), s(140), s(114), (200, 138, 82), 0.35, -0.3)
    cv.ellipse(s(650), s(360), s(130), s(105), (0, 0, 0), 0.92, -0.3,
               shade=((172, 112, 60), (214, 152, 92)))
    # soft forehead light (radial falloff, no hard oval edge)
    cv.radial_glow(s(465), s(295), s(210), (255, 252, 240), 0.16)

    # forehead tuft: three small soft spikes hugging the head
    for (cx, cy, rx, ry, ang) in [(468, 205, 26, 34, -0.4), (512, 194, 28, 40, 0.0), (556, 205, 26, 34, 0.4)]:
        cv.ellipse(s(cx), s(cy), s(rx), s(ry), (255, 244, 218), 1.0, ang,
                   shade=((240, 206, 154), (255, 248, 228)))
    # faint fur texture on cheeks
    for _ in range(36):
        side = -1 if rng.random() < 0.5 else 1
        x = 512 + side * rng.uniform(180, 265)
        y = rng.uniform(480, 620)
        ln = rng.uniform(8, 16)
        cv.thick_line(s(x), s(y), s(x + side * ln * 0.4), s(y + ln), s(2.0), (240, 206, 154), 0.22)

    # --- muzzle ---
    cv.ellipse(s(512), s(600), s(150), s(105), (0, 0, 0), 1.0,
               shade=((250, 228, 190), (255, 251, 242)))

    # blush
    cv.ellipse(s(322), s(575), s(58), s(34), (250, 168, 155), 0.55, 0.15)
    cv.ellipse(s(702), s(568), s(58), s(34), (250, 168, 155), 0.55, -0.15)

    # freckles on muzzle
    for (fx, fy) in [(448, 585), (468, 600), (432, 602), (576, 585), (556, 600), (592, 602)]:
        cv.circle(s(fx), s(fy), s(4.5), (196, 150, 105), 0.8)

    # --- nose: wet, shiny, rounded ---
    nose_pts = []
    for i in range(36):
        t = 2 * math.pi * i / 36
        # rounded-triangle-ish nose via superellipse shaping
        x = 512 + 52 * math.sin(t) * (1 - 0.18 * math.cos(t))
        y = 552 + 36 * math.cos(t) + (14 if math.cos(t) > 0 else 0) * abs(math.sin(t)) * 0
        nose_pts.append((s(x), s(y)))
    # simpler: shaded ellipse + bottom point
    cv.ellipse(s(512), s(550), s(54), s(38), (0, 0, 0), 1.0,
               shade=((52, 34, 30), (112, 78, 68)))
    cv.polygon([(s(488), s(572)), (s(536), s(572)), (s(512), s(596))], (74, 50, 44), 1.0)
    # nostrils
    cv.ellipse(s(490), s(556), s(11), s(7), (40, 26, 24), 0.9, 0.3)
    cv.ellipse(s(534), s(556), s(11), s(7), (40, 26, 24), 0.9, -0.3)
    # wet highlight
    cv.ellipse(s(494), s(534), s(11), s(6), (255, 255, 255), 0.42, -0.35)
    cv.circle(s(528), s(541), s(3.5), (255, 255, 255), 0.35)

    # --- mouth + tongue ---
    # philtrum
    cv.thick_line(s(512), s(592), s(512), s(608), s(5), (120, 80, 62), 0.9)
    # happy "w" mouth
    cv.arc_stroke(s(482), s(606), s(32), s(24), math.radians(15), math.radians(150), s(6), (120, 80, 62), 0.95)
    cv.arc_stroke(s(542), s(606), s(32), s(24), math.radians(30), math.radians(165), s(6), (120, 80, 62), 0.95)
    # tongue sticking out, center (rounded top and tip)
    cv.ellipse(s(512), s(652), s(27), s(34), (246, 138, 156), 1.0)
    cv.ellipse(s(512), s(626), s(26), s(12), (246, 138, 156), 1.0)
    cv.ellipse(s(512), s(640), s(24), s(16), (250, 165, 178), 0.8)
    cv.thick_line(s(512), s(630), s(512), s(668), s(4), (222, 105, 128), 0.8)

    # --- eyes: huge, round, glossy ---
    def eye(cx, cy):
        # eye white hint + iris
        cv.circle(s(cx), s(cy), s(56), (255, 255, 255), 1.0)
        cv.circle(s(cx), s(cy + 2), s(52), (0, 0, 0), 1.0,
                  shade=((44, 26, 18), (122, 74, 40)))
        cv.circle(s(cx), s(cy + 6), s(30), (34, 20, 14), 1.0)
        # catchlights
        cv.circle(s(cx - 16), s(cy - 16), s(15), (255, 255, 255), 0.98)
        cv.circle(s(cx + 14), s(cy + 14), s(7), (255, 255, 255), 0.85)
        cv.circle(s(cx + 18), s(cy - 8), s(4), (255, 255, 255), 0.7)
        # upper lash line
        cv.arc_stroke(s(cx), s(cy), s(55), s(55), math.radians(195), math.radians(345), s(7), (60, 38, 26), 0.95)
        # lashes
        for (dx, dy, ex, ey) in [(-52, -22, -66, -30), (-44, -38, -54, -52), (52, -22, 66, -30), (44, -38, 54, -52)]:
            cv.thick_line(s(cx + dx), s(cy + dy), s(cx + ex), s(cy + ey), s(5), (60, 38, 26), 0.9)
        # lower lid sparkle line
        cv.arc_stroke(s(cx), s(cy + 4), s(50), s(48), math.radians(25), math.radians(155), s(3.5), (210, 170, 130), 0.6)

    eye(388, 452)
    eye(636, 445)

    # eyebrows: soft, raised in the middle (puppy-dog eyes)
    cv.arc_stroke(s(388), s(372), s(52), s(30), math.radians(200), math.radians(330), s(9), (196, 140, 84), 0.85)
    cv.arc_stroke(s(636), s(365), s(52), s(30), math.radians(210), math.radians(340), s(9), (150, 96, 50), 0.85)

    # --- collar with gold heart tag (chin shadow first so it sits on the neck) ---
    cv.ellipse(s(512), s(738), s(160), s(44), (190, 145, 95), 0.28)
    cv.arc_stroke(s(512), s(700), s(172), s(78), math.radians(2), math.radians(178), s(22), (56, 152, 142), 1.0)
    cv.arc_stroke(s(512), s(696), s(172), s(78), math.radians(2), math.radians(178), s(11), (64, 170, 160), 1.0)
    cv.arc_stroke(s(512), s(692), s(172), s(78), math.radians(20), math.radians(160), s(5), (92, 196, 186), 0.8)
    cv.circle(s(512), s(782), s(10), (220, 170, 70), 1.0)
    cv.heart(s(512), s(812), s(26), (250, 196, 80), 1.0)
    cv.circle(s(502), s(802), s(5), (255, 240, 190), 0.9)

    # --- side haunches first, then front paws on top ---
    cv.ellipse(s(318), s(862), s(70), s(52), (0, 0, 0), 1.0, 0.3,
               shade=((232, 190, 132), (252, 234, 200)))
    cv.ellipse(s(706), s(862), s(70), s(52), (0, 0, 0), 1.0, -0.3,
               shade=((232, 190, 132), (252, 234, 200)))

    # --- front paws: tiny, forward, with toe beans ---
    def paw(cx, cy, flip=1):
        cv.ellipse(s(cx), s(cy), s(72), s(46), (0, 0, 0), 1.0,
                   shade=((238, 202, 148), (255, 244, 218)))
        # short soft toe separations
        for dx in (-24, 24):
            cv.thick_line(s(cx + dx), s(cy - 32), s(cx + dx), s(cy - 16), s(4), (196, 150, 105), 0.75)
        # pink pads peeking
        cv.ellipse(s(cx), s(cy + 16), s(26), s(15), (248, 170, 175), 0.95)
        for dx in (-30, 30):
            cv.circle(s(cx + dx), s(cy + 4), s(8), (248, 170, 175), 0.9)

    paw(408, 896)
    paw(616, 896)

    # --- daisy clipped on the ear ---
    daisy(706, 268, 1.35)
    cv.circle(s(706), s(268), s(9), (255, 205, 80), 1.0)

    # --- butterfly near the other ear ---
    bx, by = 252, 250
    cv.ellipse(s(bx - 22), s(by - 10), s(24), s(15), (170, 150, 240), 0.95, -0.5)
    cv.ellipse(s(bx + 22), s(by - 10), s(24), s(15), (170, 150, 240), 0.95, 0.5)
    cv.ellipse(s(bx - 16), s(by + 12), s(16), s(11), (200, 180, 250), 0.95, 0.4)
    cv.ellipse(s(bx + 16), s(by + 12), s(16), s(11), (200, 180, 250), 0.95, -0.4)
    cv.ellipse(s(bx), s(by), s(6), s(18), (90, 70, 120), 1.0)
    cv.bezier_stroke((s(bx), s(by - 16)), (s(bx - 14), s(by - 30)), (s(bx - 20), s(by - 34)), (s(bx - 24), s(by - 30)), s(3), (90, 70, 120), 0.9)
    cv.bezier_stroke((s(bx), s(by - 16)), (s(bx + 14), s(by - 30)), (s(bx + 20), s(by - 34)), (s(bx + 24), s(by - 30)), s(3), (90, 70, 120), 0.9)
    cv.circle(s(bx - 24), s(by - 30), s(3.5), (90, 70, 120), 0.9)
    cv.circle(s(bx + 24), s(by - 30), s(3.5), (90, 70, 120), 0.9)

    # --- floating hearts + sparkles ---
    cv.heart(s(150), s(380), s(20), (250, 150, 165), 0.8)
    cv.heart(s(880), s(400), s(16), (250, 150, 165), 0.75)
    cv.heart(s(845), s(320), s(11), (252, 180, 190), 0.7)
    for (sx, sy, sr) in [(140, 300, 10), (890, 260, 12), (120, 520, 8), (905, 540, 9)]:
        cv.polygon([(s(sx), s(sy - sr)), (s(sx + sr * 0.28), s(sy - sr * 0.28)), (s(sx + sr), s(sy)),
                    (s(sx + sr * 0.28), s(sy + sr * 0.28)), (s(sx), s(sy + sr)),
                    (s(sx - sr * 0.28), s(sy + sr * 0.28)), (s(sx - sr), s(sy)),
                    (s(sx - sr * 0.28), s(sy - sr * 0.28))], (255, 214, 110), 0.9)

    # --- foreground grass tufts + daisies ---
    for _ in range(70):
        gx = rng.uniform(20, 1004)
        gy = rng.uniform(920, 1010)
        gh = rng.uniform(18, 42)
        if 320 < gx < 704:
            gh = min(gh, 16)  # keep the paws clear
        lean = rng.uniform(-8, 8)
        c = (110, 185, 105) if rng.random() < 0.5 else (140, 205, 125)
        cv.thick_line(s(gx), s(gy), s(gx + lean), s(gy - gh), s(4), c, 0.8)
    daisy(120, 962, 1.2)
    daisy(910, 970, 1.15)
    daisy(230, 985, 0.9, petal=(255, 225, 235))
    daisy(800, 988, 0.9, petal=(255, 225, 235))

    # gentle vignette
    cv.radial_glow(s(512), s(512), s(760), (255, 255, 255), 0.0)
    for (cx, cy) in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        cv.radial_glow(s(cx), s(cy), s(420), (240, 190, 140), 0.10)

    if SS == 1:
        return cv.w, cv.h, cv.px
    return cv.downsample(SS)


def write_png(path, w, h, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def generate(path="entry.png"):
    w, h, rgb = draw()
    return write_png(path, w, h, rgb)


if __name__ == "__main__":
    n = generate("entry.png")
    print(f"entry.png written: {n} bytes")
