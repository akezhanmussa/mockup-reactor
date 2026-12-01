#!/usr/bin/env python3
"""Brick-model renderer: LEGO-booklet style instructions, BOM, LDraw export, validator.

Usage: python3 -I builds/tools/render.py builds/<name>/model.json
See builds/SPEC.md for the model format.
"""
import csv
import glob
import heapq
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# ----------------------------------------------------------------------------
# constants
# ----------------------------------------------------------------------------
PAGE_W, PAGE_H = 1600, 1200
SS = 2  # supersampling for the 3D drawing
BG = (250, 250, 251)
COVER_BG = (243, 244, 246)
INK = (28, 28, 32)
GREY = (120, 122, 128)
LIGHT = (222, 224, 228)
HIGHLIGHT = (255, 150, 0)
RED = (214, 40, 40)

PAL = {
    "black": (46, 46, 50),
    "dark_bluish_grey": (92, 95, 100),
    "light_bluish_grey": (160, 165, 170),
    "white": (244, 244, 242),
    "dark_red": (128, 36, 40),
    "reddish_brown": (112, 66, 42),
    "dark_tan": (154, 140, 112),
    "tan": (222, 198, 152),
    "dark_blue": (34, 62, 100),
    "dark_green": (34, 100, 64),
    "orange": (238, 128, 30),
    "trans_clear": (205, 228, 238),
    "trans_orange": (244, 150, 52),
    "trans_yellow": (248, 224, 70),
}
LDRAW = {
    "black": 0, "dark_bluish_grey": 72, "light_bluish_grey": 71, "white": 15,
    "dark_red": 320, "reddish_brown": 70, "dark_tan": 28, "tan": 19,
    "dark_blue": 272, "dark_green": 288, "orange": 25, "trans_clear": 47,
    "trans_orange": 182, "trans_yellow": 46,
}

# projection: camera front-right-above, 30 degree elevation
R2 = 1 / math.sqrt(2)
ELEV = math.radians(30)
SE, CE = math.sin(ELEV), math.cos(ELEV)
PLATE = 0.4  # plate height in stud units
STUD_R = 0.30
STUD_H = 0.5  # in plates


# ----------------------------------------------------------------------------
# fonts
# ----------------------------------------------------------------------------
_FONT_CACHE = {}


def font(size, bold=False):
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    cands = []
    if bold:
        cands += ["/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
                  "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                  "/Library/Fonts/Arial Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    else:
        cands += ["/System/Library/Fonts/Supplemental/Arial.ttf",
                  "/Library/Fonts/Arial.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    f = None
    for c in cands:
        if os.path.exists(c):
            try:
                f = ImageFont.truetype(c, size)
                break
            except Exception:
                pass
    if f is None:
        try:
            f = ImageFont.load_default(size)
        except Exception:
            f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def text_w(d, s, f):
    return d.textlength(s, font=f)


def wrap(d, s, f, maxw):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(d, t, f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ----------------------------------------------------------------------------
# colour helpers
# ----------------------------------------------------------------------------
def tone(c, t):
    """t>0 lerp towards white, t<0 towards black."""
    if t >= 0:
        return tuple(int(v + (255 - v) * t) for v in c)
    return tuple(int(v * (1 + t)) for v in c)


def outline_col(c):
    return tuple(int(v * 0.32) for v in c)


def color_name(c):
    return c.replace("_", " ").title().replace("Grey", "Grey")


# ----------------------------------------------------------------------------
# camera
# ----------------------------------------------------------------------------
class Cam:
    def __init__(self, S=1.0, ox=0.0, oy=0.0):
        self.S, self.ox, self.oy = S, ox, oy

    def P(self, x, y, z):
        """x,y in studs, z in plates."""
        return (self.ox + self.S * (x + y) * R2,
                self.oy + self.S * ((x - y) * R2 * SE - z * PLATE * CE))


def parts_bbox(parts):
    cam = Cam()
    pts = []
    for p in parts:
        x0, y0, z0 = p["x"], p["y"], p["z"]
        x1, y1, z1 = x0 + p["w"], y0 + p["d"], z0 + p["h"] + (STUD_H if p["shape"] in ("box", "round") else 0)
        for x in (x0, x1):
            for y in (y0, y1):
                for z in (z0, z1):
                    pts.append(cam.P(x, y, z))
    xs = [q[0] for q in pts]
    ys = [q[1] for q in pts]
    return min(xs), min(ys), max(xs), max(ys)


def fit_cam(parts, W, H, fx, fy, cx, cy, smax=None):
    minx, miny, maxx, maxy = parts_bbox(parts)
    bw, bh = max(maxx - minx, 1e-6), max(maxy - miny, 1e-6)
    S = min(fx * W / bw, fy * H / bh)
    if smax:
        S = min(S, smax)
    ox = cx * W - S * (minx + maxx) / 2
    oy = cy * H - S * (miny + maxy) / 2
    return Cam(S, ox, oy)


# ----------------------------------------------------------------------------
# items (drawable pieces) and painter ordering
# ----------------------------------------------------------------------------
def build_items(parts, steps):
    items = []
    for i, p in enumerate(parts):
        sh = p["shape"]
        x, y, z, w, d, h = p["x"], p["y"], p["z"], p["w"], p["d"], p["h"]
        if sh in ("box", "tile"):
            for cx in range(x, x + w):
                for cy in range(y, y + d):
                    items.append({"kind": "cell", "part": i, "step": steps[i],
                                  "box": (cx, cy, z, cx + 1, cy + 1, z + h)})
        else:
            items.append({"kind": "whole", "part": i, "step": steps[i],
                          "box": (x, y, z, x + w, y + d, z + h)})
    return items


def sort_items(items):
    n = len(items)
    if n == 0:
        return []
    b = np.array([it["box"] for it in items], dtype=np.int32)
    x0, y0, z0, x1, y1, z1 = [b[:, k] for k in range(6)]
    before = ((x1[:, None] <= x0[None, :]) | (y0[:, None] >= y1[None, :]) |
              (z1[:, None] <= z0[None, :]))
    edge = before & ~before.T
    indeg = edge.sum(axis=0).astype(np.int64)
    key = (x0 - y0 + z0 * PLATE * 2.5)  # tiebreak: far/low first
    heap = [(float(key[i]), i) for i in range(n) if indeg[i] == 0]
    heapq.heapify(heap)
    done = np.zeros(n, bool)
    order = []
    while len(order) < n:
        if not heap:  # cycle fallback
            rest = [i for i in range(n) if not done[i]]
            i = min(rest, key=lambda k: key[k])
            heap = [(float(key[i]), i)]
        _, i = heapq.heappop(heap)
        if done[i]:
            continue
        done[i] = True
        order.append(i)
        for j in np.nonzero(edge[i])[0]:
            indeg[j] -= 1
            if indeg[j] == 0 and not done[j]:
                heapq.heappush(heap, (float(key[j]), int(j)))
    return [items[i] for i in order]


# ----------------------------------------------------------------------------
# drawing primitives
# ----------------------------------------------------------------------------
def frustum(d, cam, cx, cy, z0, z1, r0, r1, col, mono, lw, top=True, top_tone=0.16):
    bx, by = cam.P(cx, cy, z0)
    tx, ty = cam.P(cx, cy, z1)
    a0, a1 = r0 * cam.S, r1 * cam.S
    b0, b1 = a0 * SE, a1 * SE
    n = max(12, int(a0 / 1.3))
    for i in range(n):
        t0 = -1 + 2 * i / n
        t1 = -1 + 2 * (i + 1) / n
        tm = (t0 + t1) / 2
        if mono is not None:
            fill = mono
        else:
            fill = tone(col, 0.10 - 0.42 * ((tm + 1) / 2) ** 1.25)
        q = [(bx + t0 * a0, by + b0 * math.sqrt(max(0, 1 - t0 * t0))),
             (bx + t1 * a0, by + b0 * math.sqrt(max(0, 1 - t1 * t1))),
             (tx + t1 * a1, ty - b1 * math.sqrt(max(0, 1 - t1 * t1))),
             (tx + t0 * a1, ty - b1 * math.sqrt(max(0, 1 - t0 * t0)))]
        d.polygon(q, fill=fill)
    if top:
        d.ellipse([tx - a1, ty - b1, tx + a1, ty + b1],
                  fill=mono if mono is not None else tone(col, top_tone))
    if mono is None:
        oc = outline_col(col)
        d.arc([bx - a0, by - b0, bx + a0, by + b0], 0, 180, fill=oc, width=lw)
        d.line([(bx - a0, by), (tx - a1, ty)], fill=oc, width=lw)
        d.line([(bx + a0, by), (tx + a1, ty)], fill=oc, width=lw)
        if top:
            d.ellipse([tx - a1, ty - b1, tx + a1, ty + b1], outline=oc, width=lw)


def draw_stud(d, cam, cx, cy, z, col, mono, lw):
    frustum(d, cam, cx, cy, z, z + STUD_H, STUD_R, STUD_R, col, mono, max(1, int(lw * 0.75)),
            top_tone=0.24)


def edge(d, cam, a, b, col, lw):
    pa, pb = cam.P(*a), cam.P(*b)
    d.line([pa, pb], fill=col, width=lw)
    r = lw / 2.0
    for p in (pa, pb):
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


def draw_item(d, cam, it, parts, covered, mono=None):
    p = parts[it["part"]]
    col = PAL[p["color"]]
    lw = max(2, int(round(cam.S * 0.026)))
    x0, y0, z0, x1, y1, z1 = it["box"]
    sh = p["shape"]
    P = cam.P
    if it["kind"] == "cell":
        if mono is not None:
            ctop = cfront = cright = mono
        else:
            ctop, cfront, cright = tone(col, 0.16), tone(col, 0.0), tone(col, -0.28)
        px0, py0, px1, py1 = p["x"], p["y"], p["x"] + p["w"], p["y"] + p["d"]
        d.polygon([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], fill=ctop)
        front = (y0 == py0)
        right = (x1 == px1)
        if front:
            d.polygon([P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1)], fill=cfront)
        if right:
            d.polygon([P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], fill=cright)
        if mono is None:
            oc = outline_col(col)
            E = lambda a, b: edge(d, cam, a, b, oc, lw)
            if x0 == px0:
                E((x0, y0, z1), (x0, y1, z1))
            if x1 == px1:
                E((x1, y0, z1), (x1, y1, z1))
            if front:
                E((x0, y0, z1), (x1, y0, z1))
                E((x0, y0, z0), (x1, y0, z0))
                if x0 == px0:
                    E((x0, y0, z0), (x0, y0, z1))
                if x1 == px1:
                    E((x1, y0, z0), (x1, y0, z1))
            if y1 == py1:
                E((x0, y1, z1), (x1, y1, z1))
            if right:
                E((x1, y0, z0), (x1, y1, z0))
                if y1 == py1:
                    E((x1, y1, z0), (x1, y1, z1))
        if sh == "box" and (x0, y0, z1) not in covered:
            draw_stud(d, cam, x0 + 0.5, y0 + 0.5, z1, col, mono, lw)
    else:  # whole: round / round_tile / cone
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        r = min(x1 - x0, y1 - y0) / 2.0
        if sh == "cone":
            frustum(d, cam, cx, cy, z0, z1, r, r * 0.32, col, mono, lw)
        else:
            frustum(d, cam, cx, cy, z0, z1, r, r, col, mono, lw)
            if sh == "round":
                cells = sorted(((x, y) for x in range(x0, x1) for y in range(y0, y1)),
                               key=lambda c: c[0] - c[1])
                for (x, y) in cells:
                    if (x, y, z1) not in covered:
                        draw_stud(d, cam, x + 0.5, y + 0.5, z1, col, mono, lw)


def covered_set(items, parts):
    s = set()
    for it in items:
        x0, y0, z0, x1, y1, z1 = it["box"]
        for x in range(x0, x1):
            for y in range(y0, y1):
                s.add((x, y, z0))
    return s


def shadow_layer(size, cam, parts, shown_parts, ss):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    if not shown_parts:
        return m
    zmin = min(p["z"] for p in shown_parts)
    for p in shown_parts:
        if p["z"] != zmin:
            continue
        x0, y0, x1, y1 = p["x"] - 0.1, p["y"] - 0.1, p["x"] + p["w"] + 0.1, p["y"] + p["d"] + 0.1
        z = zmin
        dx, dy = 0.35, -0.15
        d.polygon([cam.P(x0 + dx, y0 + dy, z), cam.P(x1 + dx, y0 + dy, z),
                   cam.P(x1 + dx, y1 + dy, z), cam.P(x0 + dx, y1 + dy, z)], fill=255)
    return m.filter(ImageFilter.GaussianBlur(10 * ss))


def render_scene(parts, order, shown_max_step, new_step, cam, size, bg, ss=SS, shadow=True):
    """Return RGB image of size (w,h) (1x) with the model drawn."""
    W, H = size
    big = (W * ss, H * ss)
    camb = Cam(cam.S * ss, cam.ox * ss, cam.oy * ss)
    shown = [it for it in order if it["step"] <= shown_max_step]
    shown_parts = [p for i, p in enumerate(parts) if _step_of[id(p)] <= shown_max_step]
    img = Image.new("RGB", big, bg)
    if shadow:
        sm = shadow_layer(big, camb, parts, shown_parts, ss).point(lambda v: int(v * 0.16))
        img.paste((40, 44, 60), mask=sm)
    cov = covered_set(shown, parts)
    d = ImageDraw.Draw(img)
    for it in shown:
        draw_item(d, camb, it, parts, cov)
    if new_step is not None:
        mask = Image.new("L", big, 0)
        md = ImageDraw.Draw(mask)
        for it in shown:
            draw_item(md, camb, it, parts, cov, mono=255 if it["step"] == new_step else 0)
        r = 5 * ss
        dil = mask.filter(ImageFilter.GaussianBlur(r)).point(lambda v: 255 if v > 22 else 0)
        dil = dil.filter(ImageFilter.GaussianBlur(0.8 * ss))
        ring = ImageChops.subtract(dil, mask)
        img.paste(HIGHLIGHT, mask=ring)
    return img.resize((W, H), Image.LANCZOS)


_step_of = {}


# ----------------------------------------------------------------------------
# icons
# ----------------------------------------------------------------------------
def render_icon(part, w, h, bg=(255, 255, 255)):
    p = dict(part)
    p["x"], p["y"], p["z"] = 0, 0, 0
    parts = [p]
    steps = [0]
    items = sort_items(build_items(parts, steps))
    big = (w * 3, h * 3)
    cam = fit_cam(parts, big[0], big[1], 0.92, 0.9, 0.5, 0.5, smax=36 * 3)
    img = Image.new("RGB", big, bg)
    d = ImageDraw.Draw(img)
    cov = set()
    for it in items:
        draw_item(d, cam, it, parts, cov)
    return img.resize((w, h), Image.LANCZOS)


# ----------------------------------------------------------------------------
# pages
# ----------------------------------------------------------------------------
def group_parts(plist):
    groups = {}
    for p in plist:
        k = (p["part"], p["color"], p["desc"], p["shape"], bool(p.get("in_10698", True)))
        if k not in groups:
            groups[k] = {"p": p, "n": 0}
        groups[k]["n"] += 1
    return list(groups.values())


def rounded(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def draw_callout(img, d, groups, x, y, width, max_h):
    n = len(groups)
    row_h = int(min(124, (max_h - 30) / max(n, 1)))
    row_h = max(row_h, 64)
    pad = 16
    total = row_h * n + pad * 2
    # soft shadow
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((x + 2, y + 6, x + width + 2, y + total + 6), 26, fill=255)
    sh = sh.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.12))
    img.paste((30, 30, 40), mask=sh)
    rounded(d, (x, y, x + width, y + total), 26, fill=(255, 255, 255), outline=(206, 209, 215), width=2)
    k = row_h / 124.0
    f_n = font(int(44 * k + 6), True)
    f_d = font(int(20 * k + 4))
    f_s = font(int(17 * k + 3))
    for i, g in enumerate(groups):
        p = g["p"]
        ry = y + pad + i * row_h
        if i:
            d.line([(x + 24, ry), (x + width - 24, ry)], fill=(234, 236, 240), width=2)
        iw, ih = int(row_h * 1.15), row_h - 14
        icon = render_icon(p, iw, ih)
        img.paste(icon, (x + 18, ry + 7))
        tx = x + 18 + iw + 14
        d.text((tx, ry + 4), "%dx" % g["n"], font=f_n, fill=INK)
        ncw = text_w(d, "%dx" % g["n"], f_n)
        lines = wrap(d, p["desc"], f_d, width - (tx - x) - 18)[:2]
        ty = ry + 4 + f_n.size + 2
        for ln in lines:
            d.text((tx, ty), ln, font=f_d, fill=(50, 52, 58))
            ty += f_d.size + 3
        # colour swatch + name
        sw = f_s.size
        cc = PAL[p["color"]]
        d.ellipse([tx, ty + 2, tx + sw, ty + 2 + sw], fill=cc, outline=outline_col(cc), width=1)
        label = "%s  #%s" % (color_name(p["color"]), p["part"])
        d.text((tx + sw + 8, ty + 1), label, font=f_s, fill=GREY)
        if not p.get("in_10698", True):
            d.text((tx + ncw + 14, ry + 12), "not in set", font=f_s, fill=RED)
    return y + total


def step_page(model, parts, order, steps_idx, s, nsteps, cam, step_parts):
    img = render_scene(parts, order, s, s, cam, (PAGE_W, PAGE_H), BG)
    d = ImageDraw.Draw(img)
    # page frame
    rounded(d, (14, 14, PAGE_W - 14, PAGE_H - 14), 22, outline=(232, 234, 238), width=2)
    # step number
    d.text((54, 28), str(s + 1), font=font(150, True), fill=INK)
    groups = group_parts(step_parts)
    cy = 205
    y_end = draw_callout(img, d, groups, 46, cy, 440, PAGE_H - cy - 150)
    d = ImageDraw.Draw(img)
    note = model["steps"][s].get("note")
    if note:
        f = font(23)
        ny = y_end + 22
        for ln in wrap(d, note, f, 420):
            d.text((54, ny), ln, font=f, fill=(70, 72, 80))
            ny += 31
    # footer
    d.text((54, PAGE_H - 62), model.get("title", ""), font=font(19), fill=(160, 162, 168))
    t = "%d / %d" % (s + 1, nsteps)
    d.text((PAGE_W - 54 - text_w(d, t, font(22)), PAGE_H - 64), t, font=font(22), fill=(160, 162, 168))
    return img


def cover_page(model, parts, order, nsteps):
    cam = fit_cam(parts, PAGE_W, PAGE_H, 0.74, 0.58, 0.5, 0.60)
    img = render_scene(parts, order, nsteps, None, cam, (PAGE_W, PAGE_H), COVER_BG)
    d = ImageDraw.Draw(img)
    title = model.get("title", model.get("name", ""))
    f = font(64, True)
    lines = wrap(d, title, f, PAGE_W - 200)
    y = 70
    for ln in lines:
        d.text(((PAGE_W - text_w(d, ln, f)) / 2, y), ln, font=f, fill=INK)
        y += 76
    sub = "Built from %s parts" % model.get("source_set", "LEGO Classic 10698")
    f2 = font(32)
    d.text(((PAGE_W - text_w(d, sub, f2)) / 2, y + 8), sub, font=f2, fill=GREY)
    info = "%d parts  -  %d steps" % (len(parts), nsteps)
    f3 = font(24)
    d.text(((PAGE_W - text_w(d, info, f3)) / 2, PAGE_H - 80), info, font=f3, fill=(150, 152, 158))
    return img


def bom_pages(model, parts):
    groups = group_parts(parts)
    cols, cw, ch, gap = 4, 355, 172, 18
    mx, top = 60, 170
    rows_pp = max(1, (PAGE_H - top - 90) // (ch + gap))
    per = cols * rows_pp
    pages = []
    npages = max(1, math.ceil(len(groups) / per))
    for pg in range(npages):
        img = Image.new("RGB", (PAGE_W, PAGE_H), BG)
        d = ImageDraw.Draw(img)
        d.text((mx, 40), "Parts list" + (" (%d/%d)" % (pg + 1, npages) if npages > 1 else ""),
               font=font(58, True), fill=INK)
        sub = "%d pieces, %d different parts" % (len(parts), len(groups))
        d.text((mx, 112), sub, font=font(24), fill=GREY)
        for k, g in enumerate(groups[pg * per:(pg + 1) * per]):
            p = g["p"]
            r, c = divmod(k, cols)
            x = mx + c * (cw + gap)
            y = top + r * (ch + gap)
            miss = not p.get("in_10698", True)
            rounded(d, (x, y, x + cw, y + ch), 22, fill=(255, 255, 255),
                    outline=RED if miss else (210, 213, 219), width=3 if miss else 2)
            icon = render_icon(p, 130, 110)
            img.paste(icon, (x + 12, y + 14))
            d = ImageDraw.Draw(img)
            tx = x + 154
            d.text((tx, y + 10), "%dx" % g["n"], font=font(46, True), fill=INK)
            d.text((tx, y + 66), "#" + p["part"], font=font(21, True), fill=(60, 62, 70))
            cc = PAL[p["color"]]
            d.ellipse([tx, y + 98, tx + 20, y + 118], fill=cc, outline=outline_col(cc), width=1)
            d.text((tx + 28, y + 97), color_name(p["color"]), font=font(19), fill=GREY)
            fd = font(17)
            ly = y + ch - 34
            lines = wrap(d, p["desc"], fd, cw - 28)[:1]
            d.text((x + 16, ly), lines[0] if lines else "", font=fd, fill=(80, 82, 90))
            if miss:
                d.ellipse([x + cw - 40, y + 12, x + cw - 12, y + 40], fill=RED)
                d.text((x + cw - 26 - text_w(d, "!", font(22, True)) / 2, y + 13), "!",
                       font=font(22, True), fill=(255, 255, 255))
        d.ellipse([mx, PAGE_H - 62, mx + 22, PAGE_H - 40], fill=RED)
        d.text((mx + 32, PAGE_H - 63), "Not included in %s - buy separately" % model.get("source_set", "LEGO Classic 10698"),
               font=font(22), fill=(80, 82, 90))
        pages.append(img)
    return pages


# ----------------------------------------------------------------------------
# exports
# ----------------------------------------------------------------------------
def write_csv(path, parts):
    groups = {}
    for p in parts:
        k = (p["part"], p["desc"], p["color"], bool(p.get("in_10698", True)))
        groups[k] = groups.get(k, 0) + 1
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["part", "desc", "color", "count", "in_10698"])
        for (pn, desc, col, inset), n in groups.items():
            w.writerow([pn, desc, col, n, "true" if inset else "false"])


def write_ldr(path, model, parts, step_of):
    name = model.get("name", "model")
    lines = ["0 %s" % model.get("title", name), "0 Name: %s.ldr" % name,
             "0 Author: brick renderer", "0 !LDRAW_ORG Unofficial_Model", ""]
    nsteps = len(model["steps"])
    for s in range(nsteps):
        for i, p in enumerate(parts):
            if step_of[i] != s:
                continue
            X = (p["x"] + p["w"] / 2.0) * 20
            Z = (p["y"] + p["d"] / 2.0) * 20  # +Z = back; keeps handedness (no mirroring)
            Y = -(p["z"] + p["h"]) * 8
            if p["w"] >= p["d"]:
                m = "1 0 0 0 1 0 0 0 1"
            else:
                m = "0 0 1 0 1 0 -1 0 0"
            fmt = lambda v: ("%g" % v)
            lines.append("1 %d %s %s %s %s %s.dat" % (
                LDRAW[p["color"]], fmt(X), fmt(Y), fmt(Z), m, p["part"]))
        lines.append("0 STEP")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


# ----------------------------------------------------------------------------
# validator
# ----------------------------------------------------------------------------
def label(p, i, step_of):
    return "step %d part #%d %s '%s' %s @(%d,%d,%d)" % (
        step_of[i] + 1, i, p["part"], p["desc"], p["color"], p["x"], p["y"], p["z"])


def validate(parts, step_of):
    errors, warns = 0, 0
    n = len(parts)
    for i, p in enumerate(parts):
        if p["color"] not in PAL:
            print("ERROR: unknown colour '%s' in %s" % (p["color"], label(p, i, step_of)))
            errors += 1
        if p["shape"] not in ("box", "tile", "round", "round_tile", "cone"):
            print("ERROR: unknown shape '%s' in %s" % (p["shape"], label(p, i, step_of)))
            errors += 1
        if min(p["w"], p["d"], p["h"]) <= 0:
            print("ERROR: non-positive size in %s" % label(p, i, step_of))
            errors += 1
    for i in range(n):
        a = parts[i]
        for j in range(i + 1, n):
            b = parts[j]
            if (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and
                    a["y"] < b["y"] + b["d"] and b["y"] < a["y"] + a["d"] and
                    a["z"] < b["z"] + b["h"] and b["z"] < a["z"] + a["h"]):
                print("ERROR: overlap: [%s] and [%s]" % (label(a, i, step_of), label(b, j, step_of)))
                errors += 1
    for i, a in enumerate(parts):
        if a["z"] <= 0:
            continue
        dl = a["desc"].lower()
        if "hinge" in dl or "door" in dl:
            continue
        ok = False
        for j, b in enumerate(parts):
            if i == j:
                continue
            if (b["z"] + b["h"] == a["z"] and a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and
                    a["y"] < b["y"] + b["d"] and b["y"] < a["y"] + a["d"]):
                ok = True
                break
        if not ok:
            print("WARNING: floating: [%s] has no part directly below" % label(a, i, step_of))
            warns += 1
    print("validation: %d error(s), %d warning(s), %d parts" % (errors, warns, n))


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 0
    mpath = os.path.abspath(sys.argv[1])
    out = os.path.dirname(mpath)
    with open(mpath) as f:
        model = json.load(f)
    name = model.get("name") or os.path.basename(out)
    model.setdefault("name", name)

    parts, step_of = [], []
    for s, st in enumerate(model["steps"]):
        for p in st["parts"]:
            q = dict(p)
            q.setdefault("shape", "box")
            q.setdefault("in_10698", True)
            q.setdefault("desc", q.get("part", ""))
            for k in ("x", "y", "z", "w", "d", "h"):
                q[k] = int(q[k])
            q["part"] = str(q["part"])
            parts.append(q)
            step_of.append(s)
    nsteps = len(model["steps"])
    for p, s in zip(parts, step_of):
        _step_of[id(p)] = s

    validate(parts, step_of)
    bad = [p for p in parts if p["color"] not in PAL or p["shape"] not in
           ("box", "tile", "round", "round_tile", "cone")]
    if bad or not parts:
        print("cannot render: invalid parts")
        return 0

    items = build_items(parts, step_of)
    order = sort_items(items)
    cam = fit_cam(parts, PAGE_W, PAGE_H, 0.60, 0.60, 0.62, 0.58)

    sdir = os.path.join(out, "steps")
    os.makedirs(sdir, exist_ok=True)
    for old in glob.glob(os.path.join(sdir, "step-*.png")):
        os.remove(old)
    pages = []
    cover = cover_page(model, parts, order, nsteps)
    cover.save(os.path.join(out, "cover.png"))
    pages.append(cover)
    for s in range(nsteps):
        sp = [p for p, k in zip(parts, step_of) if k == s]
        img = step_page(model, parts, order, step_of, s, nsteps, cam, sp)
        img.save(os.path.join(sdir, "step-%02d.png" % (s + 1)))
        pages.append(img)
        print("rendered step %d/%d" % (s + 1, nsteps))
    bpages = bom_pages(model, parts)
    for k, b in enumerate(bpages):
        b.save(os.path.join(out, "bom.png" if k == 0 else "bom-%d.png" % (k + 1)))
    pages += bpages
    pages[0].save(os.path.join(out, "instructions.pdf"), save_all=True,
                  append_images=pages[1:], resolution=150.0)
    write_csv(os.path.join(out, "bom.csv"), parts)
    write_ldr(os.path.join(out, "%s.ldr" % name), model, parts, step_of)
    print("wrote cover.png, steps/, bom.png, instructions.pdf, bom.csv, %s.ldr in %s" % (name, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
