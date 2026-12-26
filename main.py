#!/usr/bin/env python3
"""High Noon on the Rug: a robot vacuum and one stubborn sock, wordless.

Draws one 1024x1024 PNG with the standard library only. The scene is
rendered at twice the output size with scanline shape fills, then box
downsampled for antialiasing, and encoded as a PNG by hand.
"""
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
RW, RH = W * S, H * S
buf = bytearray(RW * RH * 3)
rng = random.Random(20261226)


def put_span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= RH:
        return
    x0 = max(0, int(x0))
    x1 = min(RW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * RW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[i:i + n * 3] = bytes(col) * n
    else:
        a = alpha / 255.0
        seg = buf[i:i + n * 3]
        out = bytearray(n * 3)
        for k in range(3):
            ch = seg[k::3]
            out[k::3] = bytes(int(c + (col[k] - c) * a) for c in ch)
        buf[i:i + n * 3] = out


def rect(x0, y0, x1, y1, col, alpha=255):
    for y in range(int(y0 * S), int(y1 * S)):
        put_span(y, x0 * S, x1 * S, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255, rot=0.0):
    if rot:
        pts = [(cx + rx * math.cos(t) * math.cos(rot) - ry * math.sin(t) * math.sin(rot),
                cy + rx * math.cos(t) * math.sin(rot) + ry * math.sin(t) * math.cos(rot))
               for t in [i * math.pi / 40 for i in range(80)]]
        polygon(pts, col, alpha)
        return
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        dy = (yy / S - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        put_span(yy, (cx - dx) * S, (cx + dx) * S, col, alpha)


def polygon(pts, col, alpha=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            put_span(yy, a * S, b * S, col, alpha)


def line(x1, y1, x2, y2, w, col, alpha=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / max(1.0, w)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, col, alpha)


def polyline(pts, w, col, alpha=255):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], w, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, w, col, alpha=255):
    steps = 60
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    polyline(pts, w, col, alpha)


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# palette
WALL_TOP, WALL_BOT = (246, 205, 150), (226, 164, 108)
FLOOR_A, FLOOR_B = (146, 96, 58), (122, 76, 44)
RUG, RUG_D, RUG_TEAL, RUG_CREAM = (168, 62, 44), (132, 44, 34), (31, 104, 105), (240, 214, 170)
SOFA, SOFA_D = (38, 92, 96), (26, 68, 74)
INK = (43, 30, 26)
VAC, VAC_D, VAC_L = (23, 126, 137), (15, 82, 94), (88, 196, 201)
SOCK, SOCK_SH = (250, 238, 214), (226, 205, 172)
RED = (196, 48, 44)
TAN, TAN_D = (198, 145, 84), (158, 108, 58)
DUST = (232, 214, 186)


def background():
    for y in range(0, 452):
        t = y / 452
        rect(0, y, W, y + 1, mix(WALL_TOP, WALL_BOT, t))
    # sun stripes on the wall from blinds, right side
    for i in range(7):
        polygon([(640 + i * 52, 0), (676 + i * 52, 0), (560 + i * 52, 452),
                 (524 + i * 52, 452)], (255, 232, 180), 70)
    # window, left, blazing noon
    rect(56, 52, 300, 356, (120, 78, 48))
    rect(72, 68, 284, 340, (255, 240, 196))
    rect(72, 68, 284, 200, (255, 248, 220))
    ellipse(228, 128, 42, 42, (255, 255, 244))
    ellipse(228, 128, 66, 66, (255, 246, 200), 90)
    rect(170, 68, 186, 340, (120, 78, 48))
    rect(72, 196, 284, 212, (120, 78, 48))
    # cactus silhouette in the window: the desert is outside, apparently
    line(118, 340, 118, 252, 26, (74, 128, 84))
    polyline([(118, 292), (92, 292), (92, 262)], 18, (74, 128, 84))
    polyline([(118, 306), (146, 306), (146, 272)], 18, (74, 128, 84))
    # light shaft spilling onto the rug
    polygon([(90, 356), (300, 356), (700, 900), (330, 980)], (255, 238, 190), 64)
    # framed picture, abstract hills, no words anywhere
    rect(806, 70, 962, 232, (104, 66, 40))
    rect(820, 84, 948, 218, (250, 224, 178))
    ellipse(884, 128, 26, 26, (240, 160, 70))
    polygon([(820, 218), (872, 150), (916, 218)], (150, 96, 62))
    polygon([(884, 218), (928, 166), (948, 218)], (116, 72, 48))
    # wall clock, both hands straight up: high noon
    ellipse(512, 148, 86, 86, (104, 66, 40))
    ellipse(512, 148, 72, 72, (252, 244, 224))
    for k in range(12):
        a = k * math.pi / 6
        line(512 + 58 * math.cos(a), 148 + 58 * math.sin(a),
             512 + 66 * math.cos(a), 148 + 66 * math.sin(a), 6, INK)
    line(512, 148, 512, 92, 11, INK)
    line(512, 148, 512, 104, 8, RED)
    ellipse(512, 148, 9, 9, RED)
    # sofa back across the room, cushions, arms
    rect(330, 300, 1024, 486, SOFA)
    rect(330, 300, 1024, 330, mix(SOFA, (255, 255, 255), 0.14))
    for x in (452, 640, 828):
        rect(x, 322, x + 168, 470, SOFA_D, 120)
        rect(x + 8, 330, x + 160, 462, SOFA)
    ellipse(352, 420, 58, 96, SOFA_D)
    ellipse(352, 420, 44, 82, SOFA)
    rect(0, 356, 120, 486, SOFA_D)
    ellipse(58, 430, 62, 80, SOFA)
    # a cushion slumped like a spectator who has seen this before
    polygon([(862, 330), (958, 318), (972, 420), (876, 436)], (214, 128, 62))
    polygon([(876, 344), (946, 334), (956, 410), (888, 422)], (228, 148, 76))


def floor_and_rug():
    for y in range(452, H):
        t = (y - 452) / (H - 452)
        rect(0, y, W, y + 1, mix(FLOOR_A, FLOOR_B, t))
    for i in range(9):  # plank seams converging
        x_top = 60 + i * 116
        line(x_top, 452, x_top + (x_top - 512) * 0.55, H, 4, (96, 58, 34), 160)
    for y in (540, 660, 810):
        line(0, y, W, y, 4, (96, 58, 34), 110)
    # the arena: one big rug
    rug = [(196, 486), (828, 486), (980, 1024), (44, 1024)]
    polygon(rug, RUG_D)
    polygon([(216, 504), (808, 504), (946, 1024), (78, 1024)], RUG)
    polygon([(252, 536), (772, 536), (896, 1024), (128, 1024)], RUG_TEAL)
    polygon([(276, 560), (748, 560), (862, 1024), (162, 1024)], RUG)
    # diamond motifs marching down the rug
    for row, (cy, sc) in enumerate([(640, 0.62), (770, 0.85), (930, 1.15)]):
        for cx in (330, 512, 694):
            r = 46 * sc
            polygon([(cx, cy - r), (cx + r * 0.72, cy), (cx, cy + r), (cx - r * 0.72, cy)],
                    RUG_CREAM, 200)
            r2 = r * 0.55
            polygon([(cx, cy - r2), (cx + r2 * 0.72, cy), (cx, cy + r2),
                     (cx - r2 * 0.72, cy)], RUG_TEAL, 220)
    # fringe at the near edge
    for x in range(70, 960, 26):
        line(x, 1006, x - 6, 1024, 7, RUG_CREAM, 220)


def dust_puff(cx, cy, r, alpha=150):
    for dx, dy, rr in ((0, 0, 1.0), (-0.7, 0.25, 0.7), (0.7, 0.2, 0.75), (0.1, -0.45, 0.65)):
        ellipse(cx + dx * r, cy + dy * r, rr * r, rr * r * 0.72, DUST, alpha)


def vacuum():
    cx, cy = 348, 712
    # long noon shadow raking toward the viewer
    polygon([(170, 790), (540, 790), (640, 1000), (120, 1000)], (70, 34, 30), 110)
    ellipse(cx + 30, cy + 118, 252, 52, (70, 34, 30), 130)
    # body: a wide glossy disc, three-quarter view
    ellipse(cx, cy + 34, 238, 104, VAC_D)
    ellipse(cx, cy + 16, 238, 104, VAC)
    ellipse(cx, cy - 6, 224, 94, mix(VAC, VAC_L, 0.35))
    ellipse(cx - 6, cy - 26, 196, 76, mix(VAC, (255, 255, 255), 0.16))
    # front bumper arc facing the sock
    arc(cx, cy + 16, 232, 100, -0.55, 0.75, 26, (32, 42, 48))
    arc(cx, cy + 16, 232, 100, -0.2, 0.35, 12, (84, 100, 108))
    # top deck rings and buttons
    ellipse(cx - 30, cy - 34, 128, 46, VAC_D, 200)
    ellipse(cx - 30, cy - 40, 128, 46, mix(VAC, VAC_L, 0.2))
    ellipse(cx - 118, cy - 30, 26, 12, (32, 42, 48))
    ellipse(cx + 62, cy - 26, 20, 10, RED)
    ellipse(cx + 62, cy - 28, 8, 4, (255, 170, 150))
    # lidar turret wearing a cowboy hat, tilted low
    ellipse(cx - 30, cy - 78, 58, 30, VAC_D)
    ellipse(cx - 30, cy - 88, 58, 30, (32, 42, 48))
    ellipse(cx - 30, cy - 96, 118, 26, TAN_D, rot=-0.10)
    ellipse(cx - 30, cy - 102, 118, 26, TAN, rot=-0.10)
    polygon([(cx - 92, cy - 104), (cx - 70, cy - 176), (cx + 16, cy - 186),
             (cx + 34, cy - 108)], TAN)
    polygon([(cx - 92, cy - 104), (cx - 70, cy - 176), (cx - 34, cy - 180),
             (cx - 40, cy - 106)], mix(TAN, TAN_D, 0.45))
    polyline([(cx - 88, cy - 118), (cx + 30, cy - 124)], 16, (120, 52, 40))
    ellipse(cx - 28, cy - 122, 13, 10, (240, 200, 90))
    # one glaring eye lens, narrowed at the sock
    ellipse(cx + 128, cy - 34, 52, 40, (24, 32, 38))
    ellipse(cx + 134, cy - 36, 38, 30, (250, 246, 230))
    ellipse(cx + 148, cy - 34, 17, 20, INK)
    ellipse(cx + 154, cy - 42, 6, 7, (255, 255, 255))
    polyline([(cx + 84, cy - 66), (cx + 168, cy - 50)], 15, INK)   # brow, slanted down
    # grim mouth slit
    polyline([(cx + 96, cy + 44), (cx + 176, cy + 36)], 10, (24, 32, 38))
    # sheriff star pinned to the shell: this rug has a law, and it vacuums
    star = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 34 if k % 2 == 0 else 15
        star.append((cx - 128 + r * math.cos(a), cy + 40 + r * 0.82 * math.sin(a)))
    polygon(star, (240, 192, 72))
    ellipse(cx - 128, cy + 40, 7, 6, (196, 140, 40))
    # side brush: bristles splayed like a gunslinger's fingers over the holster
    bx, by = cx + 196, cy + 84
    ellipse(bx, by, 30, 20, (32, 42, 48))
    for k in range(9):
        a = -0.25 + k * 0.24
        ex, ey = bx + 96 * math.cos(a), by + 58 * math.sin(a) + 26
        line(bx, by, ex, ey, 9, (250, 196, 84))
        ellipse(ex, ey, 8, 8, (250, 196, 84))
    # trembling motion arcs by the brush hand
    arc(bx + 40, by + 6, 118, 74, -0.7, 0.9, 7, (255, 244, 214), 190)
    arc(bx + 40, by + 6, 142, 92, -0.6, 0.8, 6, (255, 244, 214), 130)
    dust_puff(bx + 120, by + 66, 34, 140)
    dust_puff(cx - 210, cy + 96, 42, 120)
    # scuffed trail it rolled in on
    for i in range(6):
        ellipse(120 + i * 34, 884 - i * 13, 20, 8, (90, 40, 34), 90)


def sock():
    # long shadow, planted like a fence post's
    polygon([(676, 872), (806, 872), (900, 1024), (700, 1024)], (70, 34, 30), 110)
    ellipse(742, 884, 118, 30, (70, 34, 30), 130)
    # body: upright leg, foot thrust toward the vacuum, heel dug in behind
    body = [(676, 470), (788, 452), (798, 690), (836, 786), (838, 868),
            (636, 876), (600, 846), (612, 796), (676, 762), (690, 700)]
    polygon(body, SOCK_SH)
    inner = [(690, 478), (776, 462), (784, 688), (818, 788), (820, 852),
             (648, 858), (620, 836), (630, 802), (688, 764), (702, 700)]
    polygon(inner, SOCK)
    # toe cap pointing at the vacuum, red as a warning
    polygon([(620, 836), (648, 858), (716, 856), (700, 782), (630, 802)], RED)
    polygon([(620, 836), (648, 858), (684, 857), (668, 792), (630, 802)],
             mix(RED, (255, 255, 255), 0.18))
    # heel patch tucked at the back of the foot, where a heel belongs
    polygon([(818, 788), (820, 852), (772, 854), (778, 796)], RED)
    # crease where the foot bends, so the L of the sock reads at a glance
    polyline([(700, 782), (688, 764)], 7, SOCK_SH)
    # stripes up the leg
    for i, y in enumerate((520, 566, 612)):
        polygon([(684 - i * 2, y), (786, y - 14), (788, y + 12), (686 - i * 2, y + 26)],
                RED if i % 2 == 0 else RUG_TEAL)
    # cuff flopped over like a hat brim
    polygon([(660, 486), (806, 462), (824, 404), (700, 388), (648, 428)], RED)
    polygon([(676, 472), (792, 452), (806, 412), (706, 400), (666, 432)],
             mix(RED, (255, 255, 255), 0.16))
    for x in range(686, 800, 18):
        line(x, 452 - (x - 686) * 0.16, x + 8, 414 - (x - 686) * 0.16, 6,
             mix(RED, INK, 0.25), 160)
    # face: two button eyes under one furious brow
    ellipse(712, 664, 17, 21, INK)
    ellipse(762, 656, 17, 21, INK)
    ellipse(717, 656, 6, 7, (255, 255, 255))
    ellipse(767, 648, 6, 7, (255, 255, 255))
    polyline([(682, 626), (728, 644)], 14, INK)
    polyline([(792, 618), (748, 640)], 14, INK)
    # gritted mouth
    polyline([(706, 716), (772, 708)], 9, INK)
    for x in (722, 740, 758):
        line(x, 706, x - 2, 722, 5, INK)
    # arms akimbo: one fist on the hip, one hovering, ready
    polyline([(688, 700), (628, 740), (650, 788)], 34, SOCK_SH)
    polyline([(688, 700), (628, 740), (650, 788)], 24, SOCK)
    ellipse(652, 790, 21, 19, SOCK)
    polyline([(796, 690), (858, 722), (846, 778)], 34, SOCK_SH)
    polyline([(796, 690), (858, 722), (846, 778)], 24, SOCK)
    ellipse(846, 780, 21, 19, SOCK)
    for dx in (-14, 0, 14):
        line(846 + dx, 796, 846 + dx * 1.4, 818, 8, SOCK_SH)
    # sweat drop: brave, not relaxed
    ellipse(640, 560, 13, 19, (120, 200, 230))
    polygon([(640, 528), (628, 556), (652, 556)], (120, 200, 230))
    ellipse(635, 556, 4, 6, (255, 255, 255))
    dust_puff(668, 872, 30, 150)
    dust_puff(826, 866, 26, 130)


def tumbleweed_and_witnesses():
    # a dust bunny rolls between them, oblivious, as tradition demands
    cx, cy = 612, 902
    ellipse(cx, cy + 34, 66, 14, (70, 34, 30), 110)
    for k in range(26):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(18, 44)
        line(cx, cy, cx + r * math.cos(a), cy + r * 0.8 * math.sin(a), 7,
             (196, 178, 152), 220)
    ellipse(cx, cy, 34, 28, (214, 196, 168))
    ellipse(cx - 12, cy - 4, 6, 8, INK)
    ellipse(cx + 12, cy - 4, 6, 8, INK)
    arc(cx, cy + 4, 14, 10, 0.3, 2.8, 5, INK)
    for i in range(4):
        dust_puff(cx - 70 - i * 34, cy + 26 - i * 4, 16 - i * 2, 100)
    # two smaller dust bunnies watching from under the sofa, holding each other
    for cx, cy, r in ((452, 500, 26), (506, 506, 20)):
        for k in range(14):
            a = rng.uniform(0, 2 * math.pi)
            line(cx, cy, cx + r * 1.25 * math.cos(a), cy + r * math.sin(a), 6,
                 (196, 178, 152), 220)
        ellipse(cx, cy, r, r * 0.82, (206, 188, 160))
        ellipse(cx - r * 0.34, cy - 3, 4.5, 6, INK)
        ellipse(cx + r * 0.34, cy - 3, 4.5, 6, INK)
        ellipse(cx, cy + r * 0.34, 5, 4, INK)
    # scattered crumbs that have wisely retreated to the rug's edge
    for x, y in ((250, 946), (300, 972), (880, 952), (916, 916), (196, 900)):
        ellipse(x, y, 12, 8, (226, 186, 120))
        ellipse(x - 4, y - 3, 4, 3, (250, 220, 170))


def texture():
    # painterly dabs and rug speckle, deterministic
    for _ in range(1500):
        x, y = rng.uniform(0, W), rng.uniform(452, H)
        c = rng.choice([(255, 230, 190), (90, 50, 36), (240, 214, 170)])
        ellipse(x, y, rng.uniform(2, 5), rng.uniform(1.5, 3), c, 30)
    for _ in range(500):
        x, y = rng.uniform(0, W), rng.uniform(0, 452)
        ellipse(x, y, rng.uniform(3, 8), rng.uniform(2, 4), (255, 240, 210), 22)
    # vignette corners
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        for r, a in ((420, 26), (320, 30), (230, 34)):
            ellipse(cx, cy, r, r, (60, 32, 24), a)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * RW * 3
        r1 = r0 + RW * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            o = (y * W + x) * 3
            for k in range(3):
                out[o + k] = (buf[i0 + k] + buf[i0 + 3 + k] +
                              buf[i1 + k] + buf[i1 + 3 + k] + 2) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = b''.join(b'\x00' + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)


def main():
    background()
    floor_and_rug()
    vacuum()
    sock()
    tumbleweed_and_witnesses()
    texture()
    write_png(os.environ.get('ENTRY_OUT', '/output/entry.png'), downsample())


if __name__ == '__main__':
    main()
