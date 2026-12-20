#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist -- one wordless comedic image.

Concept variants drafted in-session (win method):
  1. CHOSEN: the huge dopey guard dog stands on its hind legs, proudly
     tilting the whole cookie jar so cookies cascade into the tiny
     raccoon's open sack on the counter, other paw giving the viewer a
     thumbs-up. Most active "helping", reads at a glance, escalating
     absurdity (jar -> waterfall of cookies -> overflowing sack).
  2. REJECTED: dog as a living ladder, raccoon on its head reaching a
     shelf. Funny, but the dog reads passive and the snack source is
     less clear than a pouring jar.
  3. REJECTED: dog as a waiter carrying a tray of snacks to the raccoon.
     Charming but static; no heist energy, no cascade gag.

Pure stdlib rasterizer (scanline polygons, stamped thick lines,
2x supersampling) writing entry.png into MAKEFUN_OUTPUT_DIR.
No text or lettering anywhere in the picture.
"""
import math
import os
import struct
import zlib

W, H, S = 1200, 900, 2
INK = (43, 33, 24)
buf = bytearray(W * S * H * S * 3)


def put(x, y, c, a=1.0):
    if 0 <= x < W * S and 0 <= y < H * S:
        i = (y * W * S + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = c
        else:
            buf[i] = int(buf[i] * (1 - a) + c[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def span(y, x0, x1, c, a=1.0):
    y = int(round(y * S))
    if not (0 <= y < H * S):
        return
    x0 = max(0, int(round(x0 * S)))
    x1 = min(W * S - 1, int(round(x1 * S)))
    base = y * W * S * 3
    if a >= 1.0:
        row = bytes(c) * (x1 - x0 + 1)
        buf[base + x0 * 3: base + (x1 + 1) * 3] = row
    else:
        for x in range(x0, x1 + 1):
            put(x, y, c, a)


def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    y = math.ceil(min(ys) * S) / S
    while y <= max(ys):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c, a)
        y += 1.0 / S


def ellipse(cx, cy, rx, ry, c, rot=0.0, a=1.0):
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    poly(pts, c, a)


def circle(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a=a)


def rect(x, y, w, h, c, a=1.0):
    poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], c, a)


def rrect(x, y, w, h, r, c, a=1.0):
    rect(x + r, y, w - 2 * r, h, c, a)
    rect(x, y + r, w, h - 2 * r, c, a)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c, a)


def line(p, q, w, c, a=1.0):
    d = math.hypot(q[0] - p[0], q[1] - p[1])
    steps = max(2, int(d / max(2.0, w * 0.25)))
    for i in range(steps + 1):
        t = i / steps
        circle(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, w / 2, c, a)


def path(pts, w, c, a=1.0):
    for p, q in zip(pts, pts[1:]):
        line(p, q, w, c, a)


def arc(cx, cy, rx, ry, a0, a1, w, c, alpha=1.0):
    pts = []
    for i in range(41):
        t = a0 + (a1 - a0) * i / 40
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    path(pts, w, c, alpha)


def outlined_ellipse(cx, cy, rx, ry, c, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, c, rot)


def cookie(x, y, r, seed=0):
    circle(x, y, r + 3, INK)
    circle(x, y, r, (196, 128, 62))
    circle(x, y, r * 0.82, (216, 152, 82))
    for dx, dy in ((-0.4, -0.3), (0.35, -0.45), (0.05, 0.1),
                   (-0.45, 0.4), (0.45, 0.35)):
        a = seed + dx * 3
        circle(x + (dx * math.cos(a) - dy * math.sin(a)) * r,
               y + (dx * math.sin(a) + dy * math.cos(a)) * r,
               max(2.5, r * 0.16), (92, 52, 30))


def sparkle(x, y, r, c=(255, 205, 70)):
    poly([(x, y - r), (x + r * 0.28, y - r * 0.28), (x + r, y),
          (x + r * 0.28, y + r * 0.28), (x, y + r),
          (x - r * 0.28, y + r * 0.28), (x - r, y),
          (x - r * 0.28, y - r * 0.28)], c)


def heart(x, y, r, c=(232, 84, 96)):
    circle(x - r * 0.45, y - r * 0.25, r * 0.55, c)
    circle(x + r * 0.45, y - r * 0.25, r * 0.55, c)
    poly([(x - r * 0.95, y), (x + r * 0.95, y), (x, y + r * 1.15)], c)


def kitchen():
    rect(0, 0, W, H, (247, 227, 184))
    for gx in range(0, W, 100):            # wall tiles
        line((gx, 0), (gx, 800), 3, (238, 210, 160))
    for gy in range(0, 800, 100):
        line((0, gy), (W, gy), 3, (238, 210, 160))
    rect(0, 800, W, 100, (176, 106, 59))   # floor
    for gx in range(-200, W, 180):
        line((gx, 900), (gx + 90, 800), 4, (150, 86, 46))
    line((0, 800), (W, 800), 6, INK)
    # night window, moon, stars, curtains
    rrect(56, 52, 292, 322, 18, INK)
    rrect(68, 64, 268, 298, 12, (38, 52, 96))
    circle(258, 140, 42, (250, 238, 190))
    circle(240, 128, 38, (38, 52, 96))
    for sx, sy in ((120, 110), (170, 190), (110, 270), (290, 250), (200, 310)):
        sparkle(sx, sy, 13, (255, 240, 180))
    line((202, 64), (202, 362), 10, (96, 62, 40))
    line((68, 213), (336, 213), 10, (96, 62, 40))
    poly([(56, 52), (140, 52), (110, 300), (56, 360)], (205, 72, 72))
    poly([(348, 52), (272, 52), (300, 300), (348, 360)], (205, 72, 72))
    # wall cabinets top right
    rrect(716, 44, 448, 176, 14, INK)
    rrect(728, 56, 424, 152, 10, (46, 125, 116))
    line((940, 56), (940, 208), 8, INK)
    rrect(748, 76, 172, 112, 10, (58, 143, 133))
    rrect(960, 76, 172, 112, 10, (58, 143, 133))
    circle(908, 132, 9, (250, 214, 120))
    circle(972, 132, 9, (250, 214, 120))
    # shelf with plain jars (no labels) centre top
    rect(420, 150, 250, 16, (122, 76, 44))
    line((420, 166), (670, 166), 5, INK)
    for jx, jc in ((452, (222, 120, 80)), (522, (110, 170, 200)),
                   (592, (240, 200, 90))):
        rrect(jx, 92, 52, 60, 10, INK)
        rrect(jx + 5, 97, 42, 50, 8, jc)
        rect(jx + 4, 84, 44, 14, (122, 76, 44))
    # counter right
    poly([(636, 566), (1184, 566), (1184, 600), (636, 600)], INK)
    poly([(644, 572), (1176, 572), (1176, 594), (644, 594)], (217, 154, 91))
    rect(656, 600, 508, 252, INK)
    rect(666, 610, 488, 232, (46, 125, 116))
    line((910, 610), (910, 842), 8, INK)
    rrect(690, 634, 196, 184, 12, (58, 143, 133))
    rrect(934, 634, 196, 184, 12, (58, 143, 133))
    circle(872, 726, 10, (250, 214, 120))
    circle(948, 726, 10, (250, 214, 120))
    # hanging lamp glow over the heist
    line((910, 0), (910, 66), 6, INK)
    poly([(852, 118), (968, 118), (934, 62), (886, 62)], INK)
    poly([(862, 112), (958, 112), (930, 68), (890, 68)], (240, 178, 70))
    ellipse(910, 330, 330, 250, (255, 230, 150), a=0.16)


def dog():
    gold, cream, brown = (232, 169, 78), (252, 236, 200), (146, 90, 46)
    # wagging tail + motion arcs
    path([(268, 700), (176, 660), (128, 566)], 62, INK)
    path([(268, 700), (176, 660), (128, 566)], 46, gold)
    circle(128, 566, 26, cream)
    for r in (70, 104):
        arc(196, 612, r, r * 0.8, -3.05, -2.45, 9, (190, 140, 90))
    # legs and big feet
    outlined_ellipse(340, 792, 62, 84, gold, 0.15)
    outlined_ellipse(520, 792, 62, 84, gold, -0.15)
    outlined_ellipse(318, 866, 86, 34, cream)
    outlined_ellipse(548, 866, 86, 34, cream)
    for fx in (278, 322, 508, 552):
        line((fx, 846), (fx, 874), 6, INK)
    # body and belly
    outlined_ellipse(430, 628, 188, 216, gold)
    ellipse(430, 672, 122, 152, cream)
    # left arm: thumbs-up to the viewer
    path([(282, 560), (176, 512), (142, 428)], 78, INK)
    path([(282, 560), (176, 512), (142, 428)], 60, gold)
    outlined_ellipse(140, 404, 46, 52, cream)
    line((160, 384), (184, 336), 52, INK)
    line((160, 384), (184, 336), 38, cream)
    for i, fx in enumerate((108, 134, 160)):
        line((fx, 378 - i * 4), (fx + 4, 424), 6, INK)
    # raised right arm reaching to the jar
    path([(566, 540), (652, 448), (700, 368)], 80, INK)
    path([(566, 540), (652, 448), (700, 368)], 62, gold)
    # floppy ears
    outlined_ellipse(272, 348, 58, 128, brown, 0.28)
    outlined_ellipse(588, 348, 58, 128, brown, -0.28)
    ellipse(282, 366, 30, 88, (176, 118, 66), 0.28)
    ellipse(578, 366, 30, 88, (176, 118, 66), -0.28)
    # head
    outlined_ellipse(430, 348, 176, 164, gold)
    ellipse(430, 262, 120, 62, (240, 188, 104))
    # muzzle, huge grin, tongue
    outlined_ellipse(430, 428, 108, 76, cream)
    ellipse(430, 392, 46, 32, (52, 40, 36))
    ellipse(414, 382, 15, 9, (255, 255, 255))
    arc(430, 430, 76, 52, 0.25, math.pi - 0.25, 10, INK)
    poly([(392, 468), (468, 468), (452, 548), (408, 548)], INK)
    poly([(400, 472), (460, 472), (448, 540), (412, 540)], (240, 120, 140))
    line((430, 486), (430, 532), 6, (205, 84, 108))
    circle(330, 442, 26, (244, 160, 120), a=0.65)
    circle(530, 442, 26, (244, 160, 120), a=0.65)
    # proud dopey eyes looking at viewer, raised brows
    for ex in (356, 504):
        outlined_ellipse(ex, 322, 34, 42, (255, 255, 255), ow=6)
        circle(ex + 6, 330, 17, INK)
        circle(ex + 12, 322, 6, (255, 255, 255))
        arc(ex, 268, 44, 26, math.pi * 1.15, math.pi * 1.85, 11, brown)
    # red collar with round tag (blank, wordless)
    arc(430, 486, 150, 92, 0.35, math.pi - 0.35, 34, INK)
    arc(430, 486, 150, 92, 0.35, math.pi - 0.35, 22, (205, 60, 60))
    circle(430, 586, 24, INK)
    circle(430, 586, 18, (250, 214, 120))
    sparkle(430, 586, 10, (255, 244, 200))


def jar_and_cascade():
    # tilted glass cookie jar held over the sack, mouth down-right
    cx, cy, ang = 768, 272, -0.85
    def rot(x, y):
        return (cx + x * math.cos(ang) - y * math.sin(ang),
                cy + x * math.sin(ang) + y * math.cos(ang))
    body = [rot(-92, -118), rot(92, -118), rot(92, 118), rot(-92, 118)]
    poly([(x, y) for x, y in body], INK)
    inner = [rot(-82, -108), rot(82, -108), rot(82, 108), rot(-82, 108)]
    poly(inner, (205, 232, 238), a=0.55)
    for lx, ly, r in ((-40, -70, 34), (38, -58, 36), (-6, -6, 38),
                      (-48, 44, 34), (42, 34, 34), (0, 82, 32)):
        px, py = rot(lx, ly)
        cookie(px, py, r, lx)
    poly(inner, (220, 240, 246), a=0.28)
    rim = [rot(-100, 104), rot(100, 104), rot(100, 132), rot(-100, 132)]
    poly(rim, INK)
    rim2 = [rot(-92, 110), rot(92, 110), rot(92, 126), rot(-92, 126)]
    poly(rim2, (150, 190, 200))
    lid = [rot(-104, -146), rot(104, -146), rot(104, -116), rot(-104, -116)]
    poly(lid, INK)
    # dog paw gripping the jar
    px, py = rot(-96, 30)
    outlined_ellipse(px, py, 44, 38, (252, 236, 200), ang)
    for i in range(3):
        tx, ty = rot(-88, -6 + i * 34)
        outlined_ellipse(tx, ty, 17, 13, (252, 236, 200), ang, ow=5)
    # cookie waterfall from jar mouth into the sack
    mx, my = rot(30, 140)
    for i, (dx, dy, r) in enumerate(((6, 30, 30), (44, 66, 32),
                                     (22, 104, 30), (58, 132, 32))):
        cookie(mx + dx, my + dy, r, i * 1.7)
    for sx, sy in ((mx - 52, my + 60), (mx + 92, my + 120),
                   (mx - 30, my + 190)):
        sparkle(sx, sy, 17)


def raccoon_and_sack():
    grey, dark, cream = (141, 153, 166), (70, 78, 92), (240, 240, 235)
    # striped tail curling behind
    path([(1096, 520), (1152, 470), (1146, 372)], 58, INK)
    path([(1096, 520), (1152, 470), (1146, 372)], 42, grey)
    for tx, ty in ((1148, 420), (1152, 466), (1132, 512)):
        line((tx - 24, ty - 12), (tx + 22, ty + 14), 20, dark)
    # sack bulging with cookies on the counter
    poly([(856, 470), (1006, 470), (1030, 566), (832, 566)], INK)
    poly([(866, 478), (996, 478), (1018, 558), (844, 558)], (74, 140, 84))
    ellipse(931, 478, 72, 26, INK)
    ellipse(931, 478, 62, 19, (46, 92, 54))
    for cx, cy, r in ((892, 462, 30), (946, 452, 33), (990, 466, 27)):
        cookie(cx, cy, r, cx)
    arc(931, 520, 58, 34, 0.2, math.pi - 0.2, 8, (46, 92, 54))
    # little body standing on counter, feet
    outlined_ellipse(1064, 478, 66, 84, grey)
    ellipse(1064, 500, 40, 56, cream)
    outlined_ellipse(1022, 562, 34, 16, dark)
    outlined_ellipse(1106, 562, 34, 16, dark)
    # arms holding the sack open, delighted
    path([(1018, 452), (962, 478)], 34, INK)
    path([(1018, 452), (962, 478)], 22, grey)
    circle(958, 480, 18, dark)
    path([(1108, 440), (1140, 386)], 34, INK)
    path([(1108, 440), (1140, 386)], 22, grey)
    circle(1142, 382, 18, dark)
    # head, ears, bandit mask, pleased grin
    for ex, sgn in ((1018, -1), (1110, 1)):
        poly([(ex, 300), (ex + 34 * sgn, 238), (ex + 58 * sgn, 306)], INK)
        poly([(ex + 8 * sgn, 296), (ex + 32 * sgn, 256),
              (ex + 46 * sgn, 298)], grey)
        poly([(ex + 18 * sgn, 292), (ex + 32 * sgn, 268),
              (ex + 38 * sgn, 292)], (240, 180, 190))
    outlined_ellipse(1064, 356, 78, 70, grey)
    ellipse(1064, 392, 48, 36, cream)
    ellipse(1064, 342, 72, 34, dark)
    for ex in (1036, 1092):
        circle(ex, 342, 15, (255, 255, 255))
        circle(ex - 4, 344, 8, INK)
        circle(ex - 7, 340, 3, (255, 255, 255))
    ellipse(1064, 378, 15, 11, INK)
    arc(1064, 392, 34, 24, 0.3, math.pi - 0.3, 7, INK)
    circle(1006, 386, 15, (244, 160, 150), a=0.7)
    circle(1122, 386, 15, (244, 160, 150), a=0.7)
    cookie(1156, 332, 26, 3)  # trophy cookie in raised paw


def extras():
    # empty guard bowl + bone on the floor: duty abandoned
    poly([(96, 838), (268, 838), (240, 884), (124, 884)], INK)
    poly([(106, 844), (258, 844), (236, 878), (128, 878)], (205, 60, 60))
    ellipse(182, 838, 86, 18, INK)
    ellipse(182, 838, 76, 12, (160, 40, 40))
    path([(300, 862), (356, 846)], 20, INK)
    path([(300, 862), (356, 846)], 12, (252, 246, 230))
    for bx, by in ((296, 852), (298, 872), (360, 836), (362, 856)):
        circle(bx, by, 13, (252, 246, 230))
    # paw-print trail and crumbs toward the counter
    for px, py in ((420, 872), (520, 852), (618, 870)):
        ellipse(px, py, 17, 13, (140, 82, 44))
        for dx in (-18, 0, 18):
            circle(px + dx, py - 20, 7, (140, 82, 44))
    for cx, cy in ((700, 856), (760, 838), (826, 862)):
        cookie(cx, cy, 13, cx)
    heart(668, 168, 26)
    heart(724, 116, 18, (244, 130, 150))
    sparkle(612, 240, 20)
    sparkle(150, 470, 18)


def main():
    kitchen()
    extras()
    dog()
    raccoon_and_sack()
    jar_and_cascade()
    # downsample 2x and write PNG
    raw = bytearray()
    sw = W * S
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * sw * 3
        r1 = (2 * y + 1) * sw * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    print("wrote", path, len(png), "bytes")


if __name__ == "__main__":
    main()
