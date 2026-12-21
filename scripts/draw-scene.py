#!/usr/bin/env python3
"""Draws the layered, animated MapleStory-inspired background scene (original art).

Usage:  python3 scripts/draw-scene.py [--pixel] [--composite DIR]

Draws every layer/sprite as SVG for each theme (day = sun-drenched Victoria Island / Henesys;
night = starlit moonlit village with glowing portal & warm lanterns). Art goes to
public/assets/scene/{day,night}/ and the manifest (placement + animation of every sprite)
to src/data/scene.json, which SceneBackground.tsx renders.
--composite DIR also writes flat preview images (one per theme) for checking the art.
Needs rsvg-convert for PNG output; Pillow, if installed, shrinks the PNGs to 256 colours.
"""
import json, math, os, random, re, shutil, subprocess, sys, tempfile

W, H, PAD = 1600, 900, 80          # scene units; PAD = horizontal overscan for parallax
FULL = (-PAD, 0, W + 2 * PAD, H)
GY = 795                           # ground level
PX = 0.5                           # art pixels per scene unit when rendering PNGs
VECTOR = '--pixel' not in sys.argv
TAU = math.tau

# ---------------------------------------------------------------- colour
def h2r(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def r2h(c): return '#%02x%02x%02x' % tuple(max(0, min(255, round(v))) for v in c)
def mix(a, b, t): A, B = h2r(a), h2r(b); return r2h([A[i] + (B[i] - A[i]) * t for i in range(3)])

class Theme:
    """Callable palette: day colours pass through, night colours get a moonlit shift."""
    def __init__(self, night): self.night, self.name = night, 'night' if night else 'day'
    def __call__(self, c):
        if not self.night: return c
        r, g, b = h2r(c)
        return mix(r2h([r * 0.35, g * 0.45, b * 0.68]), '#162254', 0.16)
    def chr(self, c):  # characters stay a little brighter at night so they read cleanly
        return mix(self(c), c, 0.52) if self.night else c
    def lit(self, day, night): return night if self.night else day

# ---------------------------------------------------------------- svg helpers
def fmt(v): return (f'{v:.2f}'.rstrip('0').rstrip('.') if isinstance(v, float) else str(v))
def attrs(kw): return ''.join(f' {k.replace("_", "-")}="{fmt(v)}"' for k, v in kw.items() if v is not None)
def P(d, **kw): return f'<path d="{d}"{attrs(kw)}/>'
def Ci(cx, cy, r, **kw): return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}"{attrs(kw)}/>'
def El(cx, cy, rx, ry, rot=0, **kw):
    t = f' transform="rotate({rot:.0f} {cx:.1f} {cy:.1f})"' if rot else ''
    return f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}"{t}{attrs(kw)}/>'
def Re(x, y, w, h, rx=0, **kw): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}"{attrs(kw)}/>'
def G(inner, **kw): return f'<g{attrs(kw)}>{inner}</g>'

TAG = re.compile(r'<(path|circle|ellipse|rect)\b([^>]*?)(/?)>')
GRAD = re.compile(r'<(?:linear|radial)Gradient id="([^"]+)"[^>]*>(.*?)</(?:linear|radial)Gradient>')
def lum(c): r, g, b = h2r(c); return 0.3 * r + 0.59 * g + 0.11 * b

def recolor_outlines(svg, soft):
    """Outlines take a darker shade of the shape they wrap, and get thinner (background art: fainter still)."""
    grads = {i: re.findall(r'stop-color="(#[0-9a-fA-F]{6})"', body) for i, body in GRAD.findall(svg)}
    def base(fill):
        if fill.startswith('#') and len(fill) == 7: return fill
        m = re.fullmatch(r'url\(#([^)]+)\)', fill)
        stops = grads.get(m.group(1)) if m else None
        return min(stops, key=lum) if stops else None
    def fix(m):
        tag, at, close = m.groups()
        f, st, sw = (re.search(rf' {k}="([^"]+)"', at) for k in ('fill', 'stroke', 'stroke-width'))
        if not (f and st and sw) or f.group(1) == 'none' or not st.group(1).startswith('#'): return m.group(0)
        b = base(f.group(1))
        if not b: return m.group(0)
        col = mix(b, '#000000', 0.25) if soft else mix(mix(b, '#000000', 0.5), st.group(1), 0.32)
        wd = float(sw.group(1)) * (0.4 if soft else 0.62)
        at = at.replace(st.group(0), f' stroke="{col}"').replace(sw.group(0), f' stroke-width="{max(0.9, wd):.2f}"')
        return f'<{tag}{at}{close}>'
    return TAG.sub(fix, svg)

class Doc:
    def __init__(self, name, th, x, y, w, h, soft=False):
        self.name, self.C, self.vb, self.soft = name, th, (x, y, w, h), soft
        self.defs, self.body, self.n = [], [], 0
        self.pfx = re.sub(r'[^a-z0-9]', '', name) + th.name[0]
    def _id(self): self.n += 1; return f'{self.pfx}{self.n}'
    def _stops(self, stops, raw):
        return ''.join(f'<stop offset="{o}" stop-color="{c if raw else self.C(c)}"' +
                       (f' stop-opacity="{a[0]}"' if a else '') + '/>' for o, c, *a in stops)
    def lin(self, stops, x1=0, y1=0, x2=0, y2=1, raw=False):
        i = self._id()
        self.defs.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{self._stops(stops, raw)}</linearGradient>')
        return f'url(#{i})'
    def rad(self, stops, cx=.5, cy=.5, r=.5, raw=False):
        i = self._id()
        self.defs.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}">{self._stops(stops, raw)}</radialGradient>')
        return f'url(#{i})'
    def blur(self, sd):
        i = self._id()
        self.defs.append(f'<filter id="{i}" x="-25%" y="-25%" width="150%" height="150%"><feGaussianBlur stdDeviation="{sd}"/></filter>')
        return f'url(#{i})'
    def add(self, *parts): self.body.extend(parts)
    def inner(self):
        s = ('<defs>' + ''.join(self.defs) + '</defs>' if self.defs else '') + ''.join(self.body)
        return recolor_outlines(re.sub(r'(\d+\.\d\d)\d+', r'\1', s), self.soft)
    def svg(self):
        x, y, w, h = self.vb
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:.1f} {y:.1f} {w:.1f} {h:.1f}">{self.inner()}</svg>'

def smooth(pts, closed=False, f=1.0):
    """Catmull-Rom spline through pts, as cubic beziers."""
    n = len(pts); d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    for i in range(n if closed else n - 1):
        p1, p2 = pts[i], pts[(i + 1) % n]
        p0 = pts[(i - 1) % n] if (closed or i > 0) else p1
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else p2
        d += (f' C{p1[0] + (p2[0] - p0[0]) / 6 * f:.1f},{p1[1] + (p2[1] - p0[1]) / 6 * f:.1f}'
              f' {p2[0] - (p3[0] - p1[0]) / 6 * f:.1f},{p2[1] - (p3[1] - p1[1]) / 6 * f:.1f} {p2[0]:.1f},{p2[1]:.1f}')
    return d + ('Z' if closed else '')

def blob(cx, cy, rx, ry, n=10, jit=0.15, rnd=random, phase=0.0):
    return smooth([(cx + math.cos(phase + TAU * i / n) * rx * (1 + rnd.uniform(-jit, jit)),
                    cy + math.sin(phase + TAU * i / n) * ry * (1 + rnd.uniform(-jit, jit))) for i in range(n)], True)

def poly(pts): return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + 'Z'

# ---------------------------------------------------------------- palettes (Victoria Island / Henesys day values)
LEAF = dict(d='#25763f', m='#47ab4a', l='#86d954', h='#d6f896', ol='#164a28')
LEAF2 = dict(d='#1e6c52', m='#379b6a', l='#6ecf88', h='#c2f2c6', ol='#134536')
MAPLE = dict(d='#9e2b1c', m='#d94e26', l='#f78a2e', h='#ffd662', ol='#5c1810')
GOLD = dict(d='#a85c18', m='#de8a24', l='#f7be42', h='#ffef96', ol='#63330a')
PINK = dict(d='#cc4e86', m='#ef83b0', l='#ffb6d2', h='#ffe9f3', ol='#862b56')
BARK = dict(l='#bd8752', m='#8f5c35', d='#5e391e', ol='#3b2210')
SOIL = dict(l='#cb8a4c', m='#a56336', d='#764220', ol='#4a2914', st='#d8b88e', sth='#f2dec0')
GRASS = dict(l='#a2ea60', m='#5ec23a', d='#378f2a', ol='#1d5f26', h='#ddffa4')
ROCK = dict(l='#c4b8a8', m='#988876', d='#6f5e4e', ol='#443528')
WOOD = dict(l='#dfa868', m='#bc8346', d='#8a5828', ol='#543416')

def haze_pal(pal, tint='#a8d6f0', amt=0.36):
    """Push a palette toward atmospheric sky haze so midground recedes cleanly behind the playfield."""
    return {k: mix(v, tint, amt * (1.25 if k == 'ol' else 1.0)) for k, v in pal.items()}

# ---------------------------------------------------------------- foliage
def leaf_puff(cx, cy, rx, ry, rnd, bumps=8, depth=0.17, phase=0.0):
    """Organic scalloped leaf-cluster silhouette (painterly MapleStory foliage)."""
    pts = []
    for i in range(bumps):
        a0 = phase + TAU * i / bumps
        a1 = phase + TAU * (i + 1) / bumps
        am = (a0 + a1) / 2
        j0 = 1 + rnd.uniform(-0.08, 0.08)
        jm = (1 + depth) * (1 + rnd.uniform(-0.06, 0.06))
        p0 = (cx + math.cos(a0) * rx * 0.88 * j0, cy + math.sin(a0) * ry * 0.88 * j0)
        pm = (cx + math.cos(am) * rx * jm, cy + math.sin(am) * ry * jm)
        pts.append((p0, pm))
    d = f'M{pts[0][0][0]:.1f},{pts[0][0][1]:.1f}'
    for i in range(bumps):
        _, pm = pts[i]
        p1 = pts[(i + 1) % bumps][0]
        d += f' Q{pm[0]:.1f},{pm[1]:.1f} {p1[0]:.1f},{p1[1]:.1f}'
    return d + 'Z'

def canopy(doc, cx, cy, rx, ry, seed, pal=LEAF, ow=4.0):
    """Painterly MapleStory tree crown: layered scalloped leaf tiers with sunlit crown & deep shadow underside."""
    C, rnd = doc.C, random.Random(seed)
    big = math.sqrt(rx * ry) > 120
    ring = mix(pal['ol'], pal['d'], 0.68 if doc.soft else 0.35)
    stroke_w = ow * (0.35 if doc.soft else 0.78)

    clusters = []
    n_ring = max(8, int((rx + ry) / (30 if big else 20)))
    for i in range(n_ring):
        a = TAU * i / n_ring + rnd.uniform(-0.16, 0.16)
        px = cx + math.cos(a) * rx * rnd.uniform(0.56, 0.72)
        py = cy + math.sin(a) * ry * rnd.uniform(0.52, 0.68)
        crx = rx * rnd.uniform(0.32, 0.45)
        cry = ry * rnd.uniform(0.3, 0.43)
        clusters.append((px, py, crx, cry, rnd.uniform(0, TAU)))
    n_in = max(6, int((rx * ry) / (2200 if big else 1100)))
    for _ in range(n_in):
        a, dd = rnd.uniform(0, TAU), math.sqrt(rnd.random()) * 0.48
        px = cx + math.cos(a) * dd * rx
        py = cy + math.sin(a) * dd * ry - ry * 0.04
        crx = rx * rnd.uniform(0.32, 0.46)
        cry = ry * rnd.uniform(0.28, 0.42)
        clusters.append((px, py, crx, cry, rnd.uniform(0, TAU)))

    clusters.sort(key=lambda c: -c[1] * 0.4 + c[0] * 0.1)
    shapes = [(x, y, crx, cry, leaf_puff(x, y, crx, cry, rnd, bumps=8 if big else 7, depth=0.18, phase=ph))
              for x, y, crx, cry, ph in clusters]

    out = []
    if not doc.soft:
        out.extend(P(p, fill=C(ring), stroke=C(ring), stroke_width=stroke_w * 2, stroke_linejoin='round') for _, _, _, _, p in shapes)
    for x, y, crx, cry, p in shapes:
        t = max(0.0, min(1.0, 0.52 + (y - cy) / (ry * 1.35) + (x - cx) / (rx * 2.4)))
        out.append(P(p, fill=C(mix(pal['m'], pal['d'], min(1.0, 0.35 + t * 0.65)))))
    for x, y, crx, cry, ph in sorted(clusters, key=lambda c: -c[1]):
        t = max(0.0, min(1.0, 0.48 + (y - cy) / (ry * 1.25) + (x - cx) / (rx * 2.6)))
        if t < 0.86:
            p_mid = leaf_puff(x - crx * 0.06, y - cry * 0.12, crx * 0.84, cry * 0.76, rnd, bumps=7, depth=0.17, phase=ph + 0.3)
            out.append(P(p_mid, fill=C(mix(pal['l'], pal['m'], t * 0.8))))
        if t < 0.54:
            p_hi = leaf_puff(x - crx * 0.12, y - cry * 0.24, crx * 0.58, cry * 0.48, rnd, bumps=6, depth=0.16, phase=ph + 0.7)
            out.append(P(p_hi, fill=C(mix(pal['h'], pal['l'], t * 1.15)), opacity=0.68))
    if big:
        for x, y, crx, cry, _ in clusters[::2]:
            if y > cy - ry * 0.35:
                out.append(P(f'M{x - crx * 0.48:.1f},{y + cry * 0.26:.1f} Q{x:.1f},{y + cry * 0.52:.1f} {x + crx * 0.46:.1f},{y + cry * 0.22:.1f}',
                             fill='none', stroke=C(pal['d']), stroke_width=2.6, stroke_linecap='round', opacity=0.3))
    doc.add(*out)

def trunk(doc, x, gy, top, wb, wt, seed=0, lean=0.0, pal=BARK):
    C, rnd, tx, hh = doc.C, random.Random(seed), x + lean, gy - top
    d = (f'M{x - wb * 0.84:.1f},{gy} Q{x - wb * 0.54:.1f},{gy - wb * 0.16:.1f} {x - wb * 0.46:.1f},{gy - wb * 0.58:.1f} '
         f'C{x - wb * 0.42:.1f},{gy - hh * 0.48:.1f} {tx - wt / 2:.1f},{top + hh * 0.32:.1f} {tx - wt / 2:.1f},{top} '
         f'L{tx + wt / 2:.1f},{top} C{tx + wt / 2:.1f},{top + hh * 0.32:.1f} {x + wb * 0.42:.1f},{gy - hh * 0.48:.1f} {x + wb * 0.46:.1f},{gy - wb * 0.58:.1f} '
         f'Q{x + wb * 0.54:.1f},{gy - wb * 0.16:.1f} {x + wb * 0.84:.1f},{gy} Z')
    st = dict(stroke=C(pal['ol']), stroke_width=max(2.0, min(4, wb / 12)), stroke_linejoin='round') if not doc.soft else {}
    doc.add(P(d, fill=doc.lin([(0, pal['l']), (0.48, pal['m']), (1, pal['d'])], 0, 0, 1, 0), **st))
    if hh > 70 and wb < 90:
        for sg in (-1, 1):
            by = top + hh * rnd.uniform(0.14, 0.24)
            bx = x + (tx - x) * (1 - (by - top) / hh)
            doc.add(P(f'M{bx:.1f},{by:.1f} Q{bx + sg * wt * 0.9:.1f},{by - hh * 0.1:.1f} {bx + sg * wt * 1.55:.1f},{top - hh * 0.08:.1f}',
                      fill='none', stroke=C(pal['m']), stroke_width=max(3.0, wt * 0.42), stroke_linecap='round'))
    if not doc.soft:
        for _ in range(int(hh / 36)):
            bx, by = x + rnd.uniform(-wb * 0.22, wb * 0.22), gy - rnd.uniform(0.1, 0.88) * hh
            doc.add(P(f'M{bx:.1f},{by:.1f} q{rnd.uniform(-4, 4):.1f},-12 {rnd.uniform(-3, 3):.1f},-{min(28, hh * 0.2):.0f}',
                      fill='none', stroke=C(pal['ol']), stroke_width=2.2, stroke_linecap='round', opacity=0.36))

def tree(doc, x, gy, s, seed, pal=LEAF, bark=BARK):
    rnd = random.Random(seed + 101)
    lean = rnd.uniform(-10, 10) * s
    trunk(doc, x, gy, gy - 196 * s, 32 * s, 17 * s, seed, lean=lean, pal=bark)
    canopy(doc, x + lean, gy - 260 * s, 98 * s, 90 * s, seed, pal, ow=max(2.2, 3.8 * s))

def bush(doc, x, gy, s, seed, pal=LEAF):
    canopy(doc, x, gy - 18 * s, 46 * s, 23 * s, seed, pal, ow=2.8)

def tuft(doc, x, y, s=1.0):
    """Soft curved Henesys grass cluster."""
    C = doc.C
    doc.add(P(f'M{x - 8 * s:.1f},{y} Q{x - 10 * s:.1f},{y - 10 * s:.1f} {x - 13 * s:.1f},{y - 14 * s:.1f} '
              f'Q{x - 6 * s:.1f},{y - 9 * s:.1f} {x - 3 * s:.1f},{y - 4 * s:.1f} '
              f'Q{x - 1 * s:.1f},{y - 14 * s:.1f} {x + 2 * s:.1f},{y - 18 * s:.1f} '
              f'Q{x + 4 * s:.1f},{y - 10 * s:.1f} {x + 5 * s:.1f},{y - 5 * s:.1f} '
              f'Q{x + 9 * s:.1f},{y - 12 * s:.1f} {x + 13 * s:.1f},{y - 13 * s:.1f} '
              f'Q{x + 9 * s:.1f},{y - 6 * s:.1f} {x + 7 * s:.1f},{y}Z',
              fill=C(GRASS['l']), stroke=C(GRASS['ol']), stroke_width=1.8, stroke_linejoin='round'))

def vine(doc, x, y, length, seed):
    C, rnd = doc.C, random.Random(seed)
    n = max(3, int(length / 22))
    pts = [(x, y)] + [(x + rnd.uniform(-7, 7), y + length * i / n) for i in range(1, n + 1)]
    doc.add(P(smooth(pts), fill='none', stroke=C('#2d8234'), stroke_width=3.5, stroke_linecap='round'))
    for px, py in pts[1:]:
        sg = rnd.choice([-1, 1])
        doc.add(El(px + sg * 7, py - 3, 7, 3.8, sg * 28, fill=C('#64c84c'), stroke=C(GRASS['ol']), stroke_width=1.4))

# ---------------------------------------------------------------- terrain (Henesys grassySoil & wooden decks)
def grass_cap(doc, x, y, w, seed, th=18, over=10):
    """Henesys-style thick mossy grass cap with rounded overhanging tufts and soft curved grass blades."""
    C, rnd = doc.C, random.Random(seed)
    x0, x1 = x - over, x + w + over
    def fringe(dy, dmin, dmax, wmin=18, wmax=38):
        d = f'M{x0},{y + dy} Q{x0},{y - th} {x0 + 16},{y - th} L{x1 - 16},{y - th} Q{x1},{y - th} {x1},{y + dy} '
        cur = x1
        while cur > x0 + 0.5:
            tw = min(rnd.uniform(wmin, wmax), cur - x0)
            dp = rnd.uniform(dmin, dmax)
            d += f'c{-tw * 0.22:.1f},{dp * 1.45:.1f} {-tw * 0.78:.1f},{dp * 1.45:.1f} {-tw:.1f},0 '
            cur -= tw
        return d + 'Z'
    doc.add(P(fringe(13, 10, 20), fill=C(SOIL['ol']), opacity=0.28))
    doc.add(P(fringe(7, 8, 17), fill=C(GRASS['d']), stroke=C(GRASS['ol']), stroke_width=3.2, stroke_linejoin='round'))
    doc.add(P(fringe(1, 5, 13, 16, 34), fill=doc.lin([(0, GRASS['l']), (0.65, GRASS['m']), (1, GRASS['d'])]),
              stroke=C(GRASS['ol']), stroke_width=2.8, stroke_linejoin='round'))
    doc.add(Re(x0 + 12, y - th + 2.5, w + 2 * over - 24, 5, 2.5, fill=C(GRASS['h']), opacity=0.68))
    sx = x0 + 22
    while sx < x1 - 20:
        sy = y - th * 0.25 + rnd.uniform(-2, 4)
        doc.add(P(f'M{sx:.1f},{sy:.1f} q{rnd.uniform(-2, 2):.1f},5 {rnd.uniform(-3, 3):.1f},8',
                  fill='none', stroke=C(GRASS['d']), stroke_width=1.8, stroke_linecap='round', opacity=0.45))
        sx += rnd.uniform(22, 42)
    bx = x0 + rnd.uniform(12, 28)
    while bx < x1 - 16:
        hg = rnd.uniform(7, 13)
        ln = rnd.uniform(-7, 7)
        doc.add(P(f'M{bx - 3.5:.1f},{y - th + 2.5} Q{bx - 1 + ln * 0.4:.1f},{y - th - hg * 0.7:.1f} {bx + ln:.1f},{y - th - hg:.1f} '
                  f'Q{bx + 2.5 + ln * 0.35:.1f},{y - th - hg * 0.45:.1f} {bx + 3.5:.1f},{y - th + 2.5}Z',
                  fill=C(GRASS['l']), stroke=C(GRASS['ol']), stroke_width=1.6, stroke_linejoin='round'))
        if rnd.random() < 0.32:
            ln2 = -ln * 0.7 + rnd.uniform(-3, 3)
            hg2 = hg * rnd.uniform(0.55, 0.8)
            doc.add(P(f'M{bx + 2:.1f},{y - th + 2.5} Q{bx + 3 + ln2 * 0.4:.1f},{y - th - hg2 * 0.65:.1f} {bx + 4 + ln2:.1f},{y - th - hg2:.1f} '
                      f'Q{bx + 5 + ln2 * 0.3:.1f},{y - th - hg2 * 0.4:.1f} {bx + 6:.1f},{y - th + 2.5}Z',
                      fill=C(GRASS['m']), stroke=C(GRASS['ol']), stroke_width=1.5, stroke_linejoin='round'))
        bx += rnd.uniform(26, 56)

def ledge(doc, x, y, w, h, seed, cap=True):
    """Henesys-style grass-topped earth block with rich layered soil strata, crevices, and faceted stones."""
    C, rnd = doc.C, random.Random(seed)
    doc.add(Re(x, y - 4, w, h + 4, 14, fill=doc.lin([(0, SOIL['l']), (0.48, SOIL['m']), (1, SOIL['d'])]), stroke=C(SOIL['ol']), stroke_width=3.8))
    d, cur = f'M{x + 2},{y} L{x + w - 2},{y} L{x + w - 2},{y + 30} ', x + w - 2
    while cur > x + 2.5:
        st = min(rnd.uniform(26, 48), cur - (x + 2)); d += f'q{-st / 2:.1f},{rnd.uniform(6, 15):.1f} {-st:.1f},0 '; cur -= st
    doc.add(P(d + 'Z', fill=C(SOIL['d']), opacity=0.52))
    for f, op in ((0.38, 0.28), (0.64, 0.34), (0.84, 0.25)):
        if h * f > 46:
            pts = [(x + 8 + (w - 16) * i / 10, y + h * f + rnd.uniform(-7, 7)) for i in range(11)]
            doc.add(P(smooth(pts), fill='none', stroke=C(SOIL['d']), stroke_width=3.5, opacity=op, stroke_linecap='round'))
            doc.add(P(smooth([(px, py - 3) for px, py in pts]), fill='none', stroke=C(SOIL['l']), stroke_width=2, opacity=op * 0.8, stroke_linecap='round'))
    for _ in range(max(1, int(w / 140))):
        rx_ = rnd.uniform(x + 24, x + w - 24)
        doc.add(P(f'M{rx_:.1f},{y + 12} q{rnd.uniform(-5, 5):.1f},14 {rnd.uniform(-6, 6):.1f},{rnd.uniform(20, 34):.1f}',
                  fill='none', stroke=C(BARK['d']), stroke_width=2.2, opacity=0.45, stroke_linecap='round'))
    placed, want = [], int(w * min(h, 260) / 5600) + 1
    stone_tones = (SOIL['st'], '#cfa87e', '#b9936d', '#c7ae8e')
    for _ in range(want * 8):
        if len(placed) >= want: break
        sr = rnd.uniform(8, 21)
        sx, sy = rnd.uniform(x + 28, x + w - 28), rnd.uniform(y + 44, y + min(h, 275) - sr - 10)
        if sy < y + 44 or any((sx - px) ** 2 + (sy - py) ** 2 < (sr + pr + 18) ** 2 for px, py, pr in placed): continue
        placed.append((sx, sy, sr))
        col = rnd.choice(stone_tones)
        doc.add(P(blob(sx + 1.5, sy + 2.5, sr * 1.06, sr * 0.72, 7, 0.22, rnd), fill=C(SOIL['ol']), opacity=0.28))
        doc.add(P(blob(sx, sy, sr, sr * rnd.uniform(0.58, 0.78), 7, 0.22, rnd), fill=C(col), stroke=C(SOIL['ol']), stroke_width=2.2, stroke_linejoin='round'))
        doc.add(P(f'M{sx - sr * 0.45:.1f},{sy - sr * 0.15:.1f} Q{sx - sr * 0.1:.1f},{sy - sr * 0.42:.1f} {sx + sr * 0.35:.1f},{sy - sr * 0.22:.1f}',
                  fill='none', stroke=C(SOIL['sth']), stroke_width=max(1.8, sr * 0.16), stroke_linecap='round', opacity=0.7))
        if sr > 13 and rnd.random() < 0.55:
            px2, py2 = sx + rnd.choice([-1, 1]) * (sr + 5), sy + rnd.uniform(-4, 6)
            if x + 16 < px2 < x + w - 16:
                doc.add(P(blob(px2, py2, 5, 3.6, 6, 0.2, rnd), fill=C('#c4a17a'), stroke=C(SOIL['ol']), stroke_width=1.6))
    for _ in range(int(w * min(h, 260) / 2200)):
        doc.add(Ci(rnd.uniform(x + 12, x + w - 12), rnd.uniform(y + 34, y + min(h, 275) - 8), rnd.uniform(1.4, 2.8), fill=C(SOIL['d']), opacity=0.48))
    doc.add(Re(x + w - 22, y + 2, 20, h - 6, 10, fill=C(SOIL['d']), opacity=0.24))
    doc.add(Re(x + 2, y + 2, 14, h - 6, 8, fill=C(SOIL['sth']), opacity=0.12))
    if cap: grass_cap(doc, x, y, w, seed + 1)

def island(doc, x, y, w, h, seed, tips=3):
    """Floating island: faceted rocky underside with hanging points, grass cap on top."""
    C, rnd = doc.C, random.Random(seed)
    pts, tipl = [(x + w, y), (x + w - rnd.uniform(4, 10), y + h * 0.22)], []
    for i in range(tips):
        tx = x + w * (1 - (i + 0.5) / tips) + rnd.uniform(-w * 0.04, w * 0.04)
        dp = h * (0.62 + 0.38 * math.sin(math.pi * (i + 0.5) / tips)) * rnd.uniform(0.86, 1.05)
        a, b = (tx + w / tips * 0.28, y + h * rnd.uniform(0.34, 0.48)), (tx - w / tips * 0.28, y + h * rnd.uniform(0.34, 0.48))
        pts += [a, (tx, y + dp), b]; tipl.append((a, (tx, y + dp), b))
    pts += [(x + rnd.uniform(4, 10), y + h * 0.22), (x, y)]
    doc.add(P(poly(pts), fill=doc.lin([(0, SOIL['m']), (0.28, ROCK['m']), (1, ROCK['d'])]), stroke=C(ROCK['ol']), stroke_width=3.8, stroke_linejoin='round'))
    for a, t, b in tipl:
        doc.add(P(poly([b, t, (t[0], y + h * 0.26), (b[0], y + h * 0.2)]), fill=C(ROCK['l']), opacity=0.38))
        doc.add(P(poly([a, t, (t[0], y + h * 0.26), (a[0], y + h * 0.2)]), fill=C(ROCK['d']), opacity=0.25))
        doc.add(P(f'M{t[0]:.1f},{y + h * 0.3:.1f} L{t[0] + rnd.uniform(-5, 5):.1f},{t[1] - h * 0.2:.1f}', stroke=C(ROCK['ol']), stroke_width=2.2, opacity=0.4, fill='none'))
    doc.add(Re(x + 4, y, w - 8, h * 0.16, 4, fill=C(SOIL['d']), opacity=0.5))
    grass_cap(doc, x, y, w, seed + 1)

def platform(doc, x, y, w, seed):
    """Thin floating grassy ledge with rugged earth-and-stone underside and hanging roots."""
    C, rnd = doc.C, random.Random(seed)
    n = max(4, int(w / 32))
    under = [(x + w - 4, y + 12)] + [(x + w - w * i / n, y + rnd.uniform(24, 40)) for i in range(1, n)] + [(x + 4, y + 12)]
    doc.add(P(f'M{x},{y} L{x + w},{y} ' + smooth(under)[0:].replace('M', 'L', 1) + 'Z',
              fill=doc.lin([(0, SOIL['l']), (0.6, SOIL['m']), (1, SOIL['d'])]), stroke=C(SOIL['ol']), stroke_width=3.4, stroke_linejoin='round'))
    for i in range(int(w / 56)):
        sx = x + 22 + i * 56 + rnd.uniform(-6, 6)
        doc.add(P(blob(sx, y + 18, 7.5, 5, 6, 0.2, rnd), fill=C(SOIL['st']), stroke=C(SOIL['ol']), stroke_width=1.8))
    for _ in range(3):
        rx_ = x + w * rnd.uniform(0.16, 0.84)
        doc.add(P(f'M{rx_:.1f},{y + 27} q{rnd.uniform(-5, 5):.1f},11 {rnd.uniform(-4, 4):.1f},{rnd.uniform(14, 24):.1f}',
                  fill='none', stroke=C(BARK['d']), stroke_width=2.4, stroke_linecap='round'))
    grass_cap(doc, x, y, w, seed + 1, th=14, over=7)

def wood_platform(doc, x, y, w, seed, posts_to=None):
    """Iconic Henesys Hunting Ground wooden timber deck with cross-beams, planks, nails, and corner braces."""
    C, rnd = doc.C, random.Random(seed)
    # Optional timber support stilts down to the ground
    if posts_to is not None:
        for px in (x + 28, x + w - 28):
            doc.add(Re(px - 7, y + 18, 14, posts_to - y - 16, 2, fill=doc.lin([(0, WOOD['m']), (1, WOOD['d'])], 0, 0, 1, 0),
                       stroke=C(WOOD['ol']), stroke_width=2.6))
            # Diagonal knee braces
            sg = 1 if px < x + w / 2 else -1
            doc.add(P(f'M{px},{y + 44} L{px + sg * 24},{y + 18}', stroke=C(WOOD['ol']), stroke_width=10, stroke_linecap='round'))
            doc.add(P(f'M{px},{y + 44} L{px + sg * 24},{y + 18}', stroke=C(WOOD['d']), stroke_width=5.5, stroke_linecap='round'))
    # Heavy underside support beam
    doc.add(Re(x + 10, y + 14, w - 20, 14, 3, fill=doc.lin([(0, WOOD['m']), (1, WOOD['d'])]), stroke=C(WOOD['ol']), stroke_width=2.8))
    # Main horizontal plank deck (split into weathered timber boards)
    n_planks = max(4, int(w / 46))
    pw = w / n_planks
    for i in range(n_planks):
        px = x + i * pw
        col_top = mix(WOOD['l'], '#f0c486', rnd.uniform(0, 0.35))
        doc.add(Re(px, y - 4, pw + 1, 20, 4, fill=doc.lin([(0, col_top), (0.65, WOOD['m']), (1, WOOD['d'])]),
                   stroke=C(WOOD['ol']), stroke_width=2.6))
        # Subtle plank highlight & nail heads
        doc.add(P(f'M{px + 5:.1f},{y:.1f} h{pw - 10:.1f}', stroke=C('#f8dca8'), stroke_width=1.8, opacity=0.55, stroke_linecap='round'))
        for nx in (px + 7, px + pw - 7):
            doc.add(Ci(nx, y + 6, 1.8, fill=C('#4a3826')))
    # Little mossy grass patches growing on the plank ends (classic Henesys detail)
    for gx in (x + 18, x + w - 28):
        doc.add(P(f'M{gx - 10},{y - 3} Q{gx - 4},{y - 10} {gx + 2},{y - 4} Q{gx + 8},{y - 11} {gx + 14},{y - 3}Z',
                  fill=C(GRASS['m']), stroke=C(GRASS['ol']), stroke_width=1.6, stroke_linejoin='round'))

def bridge(doc, x, y, w):
    """Gently arched Henesys wooden footbridge spanning the meadow pond."""
    C = doc.C
    arch = lambda t: (x + w * t, y - math.sin(math.pi * t) * 18)
    # Railing posts & top rail
    rail_pts = [(p[0], p[1] - 26) for p in [arch(i / 6) for i in range(7)]]
    for px, py in [arch(i / 4) for i in range(5)]:
        doc.add(Re(px - 4, py - 30, 8, 34, 2, fill=C(WOOD['m']), stroke=C(WOOD['ol']), stroke_width=2))
    doc.add(P(smooth(rail_pts), fill='none', stroke=C(WOOD['ol']), stroke_width=8, stroke_linecap='round'))
    doc.add(P(smooth(rail_pts), fill='none', stroke=C(WOOD['l']), stroke_width=4.5, stroke_linecap='round'))
    # Curved plank deck
    top_pts = [arch(i / 8) for i in range(9)]
    bot_pts = [(px, py + 12) for px, py in reversed(top_pts)]
    doc.add(P(smooth(top_pts) + ' L' + smooth(bot_pts)[1:] + 'Z',
              fill=doc.lin([(0, WOOD['l']), (1, WOOD['d'])]), stroke=C(WOOD['ol']), stroke_width=2.6, stroke_linejoin='round'))
    for i in range(1, 8):
        px, py = arch(i / 8)
        doc.add(P(f'M{px:.1f},{py:.1f} v11', stroke=C(WOOD['ol']), stroke_width=1.6, opacity=0.55))

def rope(doc, x, y0, y1):
    """Climbing rope: twisted strands, wooden peg where it is tied, knot at the end."""
    C = doc.C
    doc.add(P(f'M{x},{y0} V{y1}', stroke=C('#6b4a22'), stroke_width=9, stroke_linecap='round'))
    doc.add(P(f'M{x},{y0} V{y1}', stroke=C('#d8b47a'), stroke_width=5.5, stroke_linecap='round'))
    doc.add(P(''.join(f'M{x - 2.6},{yy:.1f} l5.2,-4 ' for yy in [y0 + 6 + 7 * i for i in range(int((y1 - y0 - 8) / 7))]), stroke=C('#9a7340'), stroke_width=1.8, fill='none'))
    doc.add(El(x, y1 + 2, 7, 6, fill=C('#c9a26a'), stroke=C('#6b4a22'), stroke_width=2.5))
    doc.add(Re(x - 9, y0 - 5, 18, 9, 3, fill=C(WOOD['m']), stroke=C(WOOD['ol']), stroke_width=2.5))

def ladder(doc, x, y0, y1, w=30):
    C = doc.C
    for yy in range(int(y0) + 16, int(y1) - 4, 22):
        doc.add(Re(x - w / 2, yy, w, 6, 2, fill=C(WOOD['l']), stroke=C(WOOD['ol']), stroke_width=2.2))
    for sx in (-w / 2, w / 2):
        doc.add(Re(x + sx - 4, y0 - 8, 8, y1 - y0 + 8, 3, fill=doc.lin([(0, WOOD['l']), (1, WOOD['m'])], 0, 0, 1, 0), stroke=C(WOOD['ol']), stroke_width=2.5))

def rock(doc, x, gy, r, seed):
    C, rnd = doc.C, random.Random(seed)
    doc.add(P(blob(x, gy - r * 0.55, r, r * 0.62, 8, 0.18, rnd), fill=doc.lin([(0, ROCK['l']), (1, ROCK['m'])]), stroke=C(ROCK['ol']), stroke_width=2.8, stroke_linejoin='round'))
    doc.add(P(f'M{x - r * 0.55:.1f},{gy - r * 0.68:.1f} Q{x - r * 0.2:.1f},{gy - r * 0.96:.1f} {x + r * 0.2:.1f},{gy - r * 0.8:.1f}',
              fill='none', stroke='#ffffff', stroke_width=max(2, r * 0.14), stroke_linecap='round', opacity=doc.C.lit(0.45, 0.15)))
    doc.add(P(f'M{x + r * 0.2:.1f},{gy - r * 0.9:.1f} l{r * 0.2:.1f},{r * 0.4:.1f} l{-r * 0.1:.1f},{r * 0.3:.1f}', stroke=C(ROCK['ol']), stroke_width=2, fill='none', opacity=0.45))

# ---------------------------------------------------------------- distance (Victoria Island skyline)
def ridge(peaks, rnd, rough=16):
    pts = peaks[:]
    for it in range(2):
        nxt = []
        for a, b in zip(pts, pts[1:]):
            nxt += [a, ((a[0] + b[0]) / 2 + rnd.uniform(-6, 6), (a[1] + b[1]) / 2 + rnd.uniform(-rough, rough) / (it + 1))]
        pts = nxt + [pts[-1]]
    return pts

def mountains(doc, peaks, base, top_c, bot_c, shade_c, seed, snow_below=None):
    C, rnd = doc.C, random.Random(seed)
    pts = ridge(peaks, rnd)
    doc.add(P(poly(pts + [(pts[-1][0], base), (pts[0][0], base)]), fill=doc.lin([(0, top_c), (1, bot_c)])))
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        if not (py < pts[i - 1][1] and py <= pts[i + 1][1]): continue
        j = i
        while j + 1 < len(pts) and pts[j + 1][1] > pts[j][1]: j += 1
        if pts[j][1] - py < 40: continue
        ex, spine, y, k = pts[j][0], [], py, 0
        while y < base:
            t = (y - py) / (base - py)
            spine.append((px + (ex - px) * 0.28 * t + (9 if k % 2 else -5) * (t > 0), y)); y += 34; k += 1
        doc.add(P(poly(pts[i:j + 1] + [(ex, base), (spine[-1][0], base)] + spine[::-1][:-1]), fill=C(shade_c), opacity=0.4))
        if snow_below is not None and py < snow_below:
            sd = rnd.uniform(26, 40)
            def cut(q): t = min(1.0, sd / max(1.0, q[1] - py)); return (px + (q[0] - px) * t, py + (q[1] - py) * t)
            l, r = cut(pts[i - 1]), cut(pts[i + 1])
            zig = [(r[0] + (l[0] - r[0]) * t, max(l[1], r[1]) + (9 if n % 2 else -4)) for n, t in enumerate((0.2, 0.4, 0.6, 0.8))]
            doc.add(P(poly([l, (px, py), r] + zig), fill=C('#ffffff'), opacity=0.9))
            doc.add(P(poly([(px, py), r, zig[0], zig[1]]), fill=C('#b8d0ec'), opacity=0.68))

def forest_row(doc, x0, x1, base, hmin, hmax, col, hi, seed, bottom):
    C, rnd, dark, light, x = doc.C, random.Random(seed), [], [], x0
    while x < x1:
        hg = rnd.uniform(hmin, hmax); wd = hg * rnd.uniform(0.55, 0.82)
        if rnd.random() < 0.26:
            for k in range(3):
                ty, hw = base - hg * 1.2 + k * hg * 0.3, wd * (0.24 + 0.14 * k)
                dark.append(P(poly([(x, ty), (x + hw, ty + hg * 0.5), (x - hw, ty + hg * 0.5)]), fill=C(col)))
                light.append(P(poly([(x, ty), (x - hw, ty + hg * 0.5), (x - hw * 0.25, ty + hg * 0.5)]), fill=C(hi), opacity=0.48))
        else:
            r = wd / 2
            for dx, dy, rr in [(0, -hg + r, r), (-r * 0.7, -hg + r * 1.5, r * 0.75), (r * 0.7, -hg + r * 1.6, r * 0.7)]:
                dark.append(Ci(x + dx, base + dy, rr, fill=C(col)))
                light.append(Ci(x + dx - rr * 0.25, base + dy - rr * 0.25, rr * 0.6, fill=C(hi), opacity=0.52))
            dark.append(Re(x - r, base - hg + r, 2 * r, hg - r, fill=C(col)))
        x += wd * rnd.uniform(0.5, 0.85)
    doc.add(Re(x0, base - 2, x1 - x0, bottom - base + 2, fill=C(col)), *dark, *light)

def far_isle(doc, x, y, w, seed):
    C, cx = doc.C, x + w / 2
    doc.add(Re(x + w * 0.62, y + 6, w * 0.05 + 3, 190, fill=doc.lin([(0, '#ffffff', 0.8), (1, '#ffffff', 0)])))
    doc.add(P(poly([(x, y), (x + w * 0.12, y + w * 0.2), (cx - w * 0.2, y + w * 0.3), (cx - w * 0.08, y + w * 0.62), (cx + w * 0.06, y + w * 0.36),
                    (cx + w * 0.22, y + w * 0.5), (x + w * 0.86, y + w * 0.22), (x + w, y)]), fill=doc.lin([(0, '#9db8d6'), (1, '#c2d8ea')])))
    doc.add(Re(x - 5, y - 9, w + 10, 16, 8, fill=C('#a5d9a4')))
    for f, r in ((0.2, 0.1), (0.32, 0.13), (0.46, 0.09), (0.8, 0.1)):
        doc.add(Ci(x + w * f, y - 9 - w * r * 0.6, w * r, fill=C('#8fcb9c')), Ci(x + w * f - w * r * 0.25, y - 9 - w * r * 0.8, w * r * 0.55, fill=C('#b1e2b4'), opacity=0.7))

def henesys_skyline(doc, x, y):
    """Distant Victoria Island hilltop sanctuary: misty mushroom-domed cottages & whimsical clock spire."""
    C, body, roof, cap_c = doc.C, '#bdd6ec', '#8aaed6', '#d8a5b4'
    win = doc.C.lit(C(roof), '#ffd86b')
    # Central whimsical peaked clock-tower spire
    doc.add(Re(x - 16, y - 122, 32, 122, 4, fill=C(body)))
    doc.add(P(poly([(x - 26, y - 120), (x, y - 176), (x + 26, y - 120)]), fill=C(roof)))
    doc.add(P(f'M{x},{y - 176} v-18 l16,6 l-16,6', fill=C('#ed9282'), stroke=C(roof), stroke_width=1.8))
    if doc.C.night:
        doc.add(Ci(x, y - 94, 18, fill=doc.rad([(0, '#ffd86b', 0.5), (1, '#ffd86b', 0)], raw=True)))
    doc.add(Ci(x, y - 94, 8, fill=doc.C.lit(C('#edf6ff'), '#ffe48a'), stroke=C(roof), stroke_width=2))
    # Flanking misty mushroom-cap village domes
    for dx, sc in ((-64, 0.92), (-30, 0.72), (48, 1.05), (86, 0.76)):
        mx, rw, rh, sh = x + dx, 24 * sc, 22 * sc, 34 * sc
        doc.add(Re(mx - rw * 0.52, y - sh, rw * 1.04, sh, 4, fill=C(body)))
        doc.add(P(f'M{mx - rw},{y - sh + 4} Q{mx - rw * 1.05},{y - sh - rh * 0.85} {mx},{y - sh - rh} '
                  f'Q{mx + rw * 1.05},{y - sh - rh * 0.85} {mx + rw},{y - sh + 4}Z', fill=C(mix(roof, cap_c, 0.4))))
        if doc.C.night:
            doc.add(Ci(mx, y - sh * 0.45, 11 * sc, fill=doc.rad([(0, '#ffd86b', 0.45), (1, '#ffd86b', 0)], raw=True)))
        doc.add(Ci(mx, y - sh * 0.45, 3.5 * sc, fill=win))

def mini_cottage(doc, x, gy, s=1.0):
    """Distant Henesys mushroom cottage on the midground hills (atmospheric haze, zero harsh outlines)."""
    C = doc.C
    stalk_l, stalk_r = mix('#fff0d2', '#c8e4f4', 0.25), mix('#dfd0b0', '#b4d6ea', 0.25)
    cap_top, cap_bot = mix('#f48b58', '#cde2f2', 0.24), mix('#d0583a', '#a8c6de', 0.26)
    doc.add(P(f'M{x - 22 * s},{gy} Q{x - 20 * s},{gy - 36 * s} {x - 16 * s},{gy - 44 * s} '
              f'L{x + 16 * s},{gy - 44 * s} Q{x + 20 * s},{gy - 36 * s} {x + 22 * s},{gy}Z',
              fill=doc.lin([(0, stalk_l), (1, stalk_r)], 0, 0, 1, 0)))
    doc.add(P(f'M{x - 36 * s},{gy - 40 * s} Q{x - 38 * s},{gy - 74 * s} {x},{gy - 82 * s} '
              f'Q{x + 38 * s},{gy - 74 * s} {x + 36 * s},{gy - 40 * s} Q{x},{gy - 34 * s} {x - 36 * s},{gy - 40 * s}Z',
              fill=doc.lin([(0, cap_top), (1, cap_bot)])))
    for dx, dy, rx_, ry_ in ((-14, -62, 6, 4.5), (12, -66, 5, 3.8), (22, -50, 4.5, 3.5)):
        doc.add(El(x + dx * s, gy + dy * s, rx_ * s, ry_ * s, fill=C(mix('#fff2d4', '#cfe6f5', 0.24)), opacity=0.85))
    # Tiny glowing window & door
    wx, wy = x + 6 * s, gy - 22 * s
    if doc.C.night:
        doc.add(Ci(wx, wy, 20 * s, fill=doc.rad([(0, '#ffd86b', 0.55), (1, '#ffd86b', 0)], raw=True)))
    doc.add(P(f'M{x - 12 * s},{gy} v-{18 * s} a6,6 0 0 1 {12 * s},0 v{18 * s}Z', fill=C(mix('#9c683c', '#88aec8', 0.25))))
    doc.add(Ci(wx, wy, 5 * s, fill=doc.C.lit(C('#9fd2f0'), '#ffe078')))

# ---------------------------------------------------------------- sky
def cloud_bank_doc(th):
    """Painterly MapleStory horizon cumulus bank sitting softly behind the distant mountains."""
    d, rnd = Doc('cloudbank', th, *FULL), random.Random(17)
    back_puffs, mid_puffs = [], []
    x = -PAD - 40
    while x < W + PAD + 80:
        r = rnd.uniform(56, 118)
        y = rnd.uniform(350, 445)
        back_puffs.append((x, y, r))
        x += r * rnd.uniform(0.75, 1.15)
    x = -PAD - 30
    while x < W + PAD + 80:
        r = rnd.uniform(44, 92)
        y = rnd.uniform(415, 488)
        mid_puffs.append((x, y, r))
        x += r * rnd.uniform(0.7, 1.1)

    b_top = th.lit('#fffdf7', '#2b386c')
    b_bot = th.lit('#d8ecfb', '#192250')
    m_top = th.lit('#ffffff', '#35437c')
    m_bot = th.lit('#c6e2f8', '#1d2758')
    b_sh = th.lit('#c2def7', '#161f47')

    back_g = ''.join(Ci(px, py, pr) for px, py, pr in back_puffs) + Re(-PAD, 430, W + 2 * PAD, 220)
    d.add(G(back_g, fill=d.lin([(0, b_top, th.lit(0.76, 0.26)), (0.65, b_bot, th.lit(0.7, 0.22)), (1, b_bot, 0)], raw=True)))
    mid_sh = ''.join(Ci(px + 6, py + 9, pr) for px, py, pr in mid_puffs) + Re(-PAD, 470, W + 2 * PAD, 200)
    mid_hi = ''.join(Ci(px, py, pr * 0.96) for px, py, pr in mid_puffs) + Re(-PAD, 466, W + 2 * PAD, 200)
    d.add(G(mid_sh, fill=b_sh, opacity=th.lit(0.52, 0.2)))
    d.add(G(mid_hi, fill=d.lin([(0, m_top, th.lit(0.84, 0.28)), (0.7, m_bot, th.lit(0.78, 0.22)), (1, m_bot, 0)], raw=True)))
    return d

def cloud_doc(th, name, s, seed, far=False):
    """Billowy painterly cumulus cloud with warm sunlit crown and soft periwinkle underside."""
    rnd = random.Random(seed)
    lobes, xs, n = [], 0.0, rnd.randint(4, 6)
    for _ in range(n + 2):
        r = rnd.uniform(22, 34) * s; lobes.append((xs, -r * 0.46, r)); xs += r * 1.2
    for i in range(n):
        t = (i + 0.5) / n; r = rnd.uniform(38, 60) * (0.5 + 0.95 * math.sin(math.pi * t)) * s
        lobes.append((xs * (0.08 + 0.84 * t), -r * 0.86 - 8 * s, r))
    x0 = min(x - r for x, y, r in lobes) - 12; y0 = min(y - r for x, y, r in lobes) - 14
    doc = Doc(name, th, x0, y0, xs - x0 + 34 * s, -y0 + 28 * s)
    sh = th.lit('#c3dcf5', '#232e60')
    top0 = th.lit('#fffef9', '#616fab')
    top1 = th.lit('#e8f4fe', '#3a4680')
    shape = ''.join(Ci(x, y, r) for x, y, r in lobes) + Re(-16 * s, -22 * s, xs + 6 * s, 30 * s, 15 * s)
    hi = ''.join(Ci(x - 3.5 * s, y - 6.5 * s, r * 0.92) for x, y, r in lobes) + Re(-18 * s, -27 * s, xs + 2 * s, 26 * s, 13 * s)
    g = G(G(shape, fill=sh) + G(hi, fill=doc.lin([(0, top0), (1, top1)], raw=True)), opacity=0.72 if far else 0.94,
          filter=doc.blur(2.0) if far else None)
    doc.add(g); return doc

def sun_docs(th, cx, cy):
    """Warm painterly sun: soft multi-ring atmospheric glow with gentle diffused sunbeams."""
    glow = Doc('sun', th, cx - 240, cy - 240, 480, 480)
    glow.add(Ci(cx, cy, 240, fill=glow.rad([(0, '#fff9d6', 0.82), (0.26, '#fff2b2', 0.42), (0.6, '#ffe9a8', 0.14), (1, '#ffe9a8', 0)], raw=True)))
    glow.add(Ci(cx, cy, 46, fill=glow.rad([(0, '#ffffff'), (0.55, '#fff6c4'), (0.9, '#ffe078'), (1, '#ffc94d', 0.85)], raw=True)))
    rays = Doc('sunrays', th, cx - 240, cy - 240, 480, 480)
    ray_grad = rays.rad([(0.16, '#fff8cf', 0.34), (0.52, '#fff5bf', 0.14), (0.95, '#fff5bf', 0)], raw=True)
    for i in range(10):
        a = TAU * i / 10
        wd = 0.095 if i % 2 else 0.065
        ln = 208 if i % 2 else 166
        rays.add(P(poly([(cx + math.cos(a - wd * 0.45) * 44, cy + math.sin(a - wd * 0.45) * 44),
                         (cx + math.cos(a - wd) * ln, cy + math.sin(a - wd) * ln),
                         (cx + math.cos(a + wd) * ln, cy + math.sin(a + wd) * ln),
                         (cx + math.cos(a + wd * 0.45) * 44, cy + math.sin(a + wd * 0.45) * 44)]),
                   fill=ray_grad, filter=rays.blur(3)))
    return glow, rays

def moon_doc(th, cx, cy):
    d = Doc('moon', th, cx - 180, cy - 180, 360, 360)
    d.add(Ci(cx, cy, 180, fill=d.rad([(0, '#cfe0ff', 0.55), (0.35, '#9db8ff', 0.22), (1, '#9db8ff', 0)], raw=True)))
    d.add(Ci(cx, cy, 52, fill=d.rad([(0, '#fffdf0'), (1, '#f1e9bd')], .4, .35, .7, raw=True), stroke='#fff8d8', stroke_width=2))
    for dx, dy, r in ((-16, -13, 10), (15, 8, 13), (-7, 22, 7.5), (22, -20, 5.5), (-27, 9, 4.8)):
        d.add(Ci(cx + dx, cy + dy, r, fill='#e2d9a8', opacity=0.72), Ci(cx + dx + 1.4, cy + dy + 1.4, r * 0.8, fill='#efe7c0', opacity=0.78))
    return d

def stars_doc(th):
    d, rnd = Doc('stars', th, *FULL), random.Random(5)
    for _ in range(260):
        d.add(Ci(rnd.uniform(-PAD, W + PAD), rnd.uniform(0, 600), rnd.choice([0.7, 0.9, 1.1, 1.4, 1.9]),
                 fill=rnd.choice(['#ffffff', '#ffffff', '#cfe0ff', '#fff3cf']), opacity=rnd.uniform(0.35, 0.95)))
    for _ in range(14):
        x, y, r = rnd.uniform(-PAD, W + PAD), rnd.uniform(10, 420), rnd.uniform(4, 7)
        d.add(P(f'M{x},{y - r} Q{x},{y} {x + r},{y} Q{x},{y} {x},{y + r} Q{x},{y} {x - r},{y} Q{x},{y} {x},{y - r}Z', fill='#ffffff', opacity=0.9))
    return d

# ---------------------------------------------------------------- landmarks & props (Henesys Mushroom Cottage + Map Portal!)
def mushroom_cottage(doc, x, gy):
    """Iconic Henesys giant mushroom cottage: spotted orange-terracotta dome roof, curved cream stalk walls, chimney, arched door, flowerbox."""
    C, lit = doc.C, doc.C.lit('#9fd6f8', '#ffd86b')
    # Wooden hanging lantern bracket bolted to the right side of the stalk
    doc.add(P(f'M{x + 56},{gy - 134} Q{x + 88},{gy - 148} {x + 118},{gy - 146}', fill='none', stroke=C(WOOD['ol']), stroke_width=13, stroke_linecap='round'))
    doc.add(P(f'M{x + 56},{gy - 134} Q{x + 88},{gy - 148} {x + 118},{gy - 146}', fill='none', stroke=C(WOOD['m']), stroke_width=8, stroke_linecap='round'))
    doc.add(P(f'M{x + 68},{gy - 108} L{x + 92},{gy - 142}', fill='none', stroke=C(WOOD['ol']), stroke_width=8, stroke_linecap='round'))
    doc.add(P(f'M{x + 68},{gy - 108} L{x + 92},{gy - 142}', fill='none', stroke=C(WOOD['d']), stroke_width=4.5, stroke_linecap='round'))

    # Curved cream plaster mushroom-stalk body
    stalk = (f'M{x - 86},{gy + 2} C{x - 90},{gy - 58} {x - 74},{gy - 136} {x - 66},{gy - 178} '
             f'L{x + 66},{gy - 178} C{x + 74},{gy - 136} {x + 90},{gy - 58} {x + 86},{gy + 2}Z')
    doc.add(P(stalk, fill=doc.lin([(0, '#fff7e4'), (0.55, '#f2dfb8'), (1, '#cfb386')], 0, 0, 1, 0),
              stroke=C('#5e4326'), stroke_width=4.2, stroke_linejoin='round'))
    # Cobblestone base trim around the foot of the cottage
    for sx, sw in ((-78, 28), (-52, 26), (48, 28), (70, 20)):
        doc.add(Re(x + sx, gy - 14, sw, 15, 5, fill=C(ROCK['l']), stroke=C(ROCK['ol']), stroke_width=2.2))
    # Shadow cast under the overhanging mushroom cap
    doc.add(P(f'M{x - 72},{gy - 156} Q{x},{gy - 136} {x + 72},{gy - 156} L{x + 68},{gy - 180} L{x - 68},{gy - 180}Z',
              fill=C('#6d4626'), opacity=0.35))

    # Arched wooden door (left-of-center)
    dx, dw, dh = x - 20, 34, 126
    doc.add(Re(dx - 44, gy - 6, 88, 10, 4, fill=C(ROCK['l']), stroke=C(ROCK['ol']), stroke_width=2.4))
    dd = f'M{dx - dw},{gy - 4} L{dx - dw},{gy - dh + dw} A{dw},{dw} 0 0 1 {dx + dw},{gy - dh + dw} L{dx + dw},{gy - 4}Z'
    if doc.C.night:
        doc.add(Ci(dx, gy - 82, 68, fill=doc.rad([(0, '#ffd86b', 0.42), (1, '#ffd86b', 0)], raw=True)))
    doc.add(P(dd, fill=doc.lin([(0, '#cb8d4e'), (1, '#98602e')], 0, 0, 1, 0), stroke=C('#4a2b12'), stroke_width=4.5, stroke_linejoin='round'))
    doc.add(P(f'M{dx - 12},{gy - 6} v-{dh - 16} M{dx + 12},{gy - 6} v-{dh - 16}', stroke=C('#6b401e'), stroke_width=2, opacity=0.6))
    for hy in (gy - 34, gy - dh + 42):
        doc.add(Re(dx - dw + 3, hy, 20, 6, 2, fill=C('#5e6472'), stroke=C('#2c303a'), stroke_width=1.8))
    doc.add(Ci(dx, gy - dh + 34, 11, fill=lit, stroke=C('#4a2b12'), stroke_width=3.2),
            P(f'M{dx - 11},{gy - dh + 34} h22 M{dx},{gy - dh + 23} v22', stroke=C('#4a2b12'), stroke_width=2.2))
    doc.add(Ci(dx + 22, gy - 62, 4.2, fill=C('#ffd84a'), stroke=C('#7a5410'), stroke_width=1.5))

    # Round leaded window + blooming flower box (right of door)
    wx, wy = x + 44, gy - 88
    if doc.C.night:
        doc.add(Ci(wx, wy, 56, fill=doc.rad([(0, '#ffd86b', 0.56), (1, '#ffd86b', 0)], raw=True)))
    doc.add(Ci(wx, wy, 20, fill=lit, stroke=C('#5a391c'), stroke_width=4.8))
    doc.add(P(f'M{wx - 20},{wy} h40 M{wx},{wy - 20} v40', stroke=C('#5a391c'), stroke_width=3.2))
    doc.add(El(wx - 7, wy - 8, 5.5, 3, -30, fill='#ffffff', opacity=0.58))
    doc.add(Re(wx - 24, wy + 18, 48, 12, 3, fill=C(WOOD['m']), stroke=C(WOOD['ol']), stroke_width=2.4))
    for i, col in enumerate(('#ff7aa8', '#ffd84a', '#ffffff', '#ff8c42')):
        doc.add(Ci(wx - 17 + i * 11, wy + 15, 4.8, fill=C(col), stroke=C(mix(col, '#3a2a1e', 0.5)), stroke_width=1.4))

    # Cozy stone & red-brick chimney poking out of the upper-right slope of the mushroom cap
    chx, chy = x + 68, gy - 294
    doc.add(Re(chx - 13, chy, 26, 56, 3, fill=doc.lin([(0, '#c77c64'), (1, '#944a38')], 0, 0, 1, 0),
               stroke=C('#4d241b'), stroke_width=3.2))
    doc.add(Re(chx - 17, chy - 9, 34, 12, 4, fill=C('#d49078'), stroke=C('#4d241b'), stroke_width=3))
    for by in (chy + 12, chy + 24, chy + 36):
        doc.add(P(f'M{chx - 11},{by} h22', stroke=C('#5e2d22'), stroke_width=1.8, opacity=0.5))

    # Fluted creamy mushroom gills visible under the overhanging rim
    doc.add(El(x, gy - 172, 114, 24, fill=doc.lin([(0, '#e8cfa2'), (1, '#fae7c2')]), stroke=C('#6d4626'), stroke_width=3.2))
    for gx in range(-92, 96, 18):
        doc.add(P(f'M{x + gx},{gy - 166} Q{x + gx * 0.72},{gy - 174} {x + gx * 0.55},{gy - 184}',
                  fill='none', stroke=C('#b58d5e'), stroke_width=2.0, opacity=0.65))

    # Huge plump Henesys orange-terracotta spotted mushroom dome roof!
    cap = (f'M{x - 126},{gy - 168} C{x - 134},{gy - 242} {x - 74},{gy - 304} {x},{gy - 308} '
           f'C{x + 74},{gy - 304} {x + 134},{gy - 242} {x + 126},{gy - 168} '
           f'Q{x + 62},{gy - 148} {x},{gy - 150} Q{x - 62},{gy - 148} {x - 126},{gy - 168}Z')
    cid = doc._id(); doc.defs.append(f'<clipPath id="{cid}"><path d="{cap}"/></clipPath>')
    doc.add(P(cap, fill=doc.rad([(0, '#ffac68'), (0.45, '#f06a38'), (0.85, '#cc3d22'), (1, '#9e2618')], 0.36, 0.28, 0.85)))
    # Creamy-ivory organic spots clipped cleanly inside the mushroom cap
    spots = ''.join(
        El(x + dx, gy + dy, rx_, ry_, rot, fill=C('#fff3d4'), opacity=0.92) +
        El(x + dx + 1.5, gy + dy + 2, rx_ * 0.82, ry_ * 0.76, rot, fill=C('#f5deb0'), opacity=0.55)
        for dx, dy, rx_, ry_, rot in (
            (-64, -242, 24, 17, -24), (16, -274, 22, 15, 8), (82, -214, 20, 16, 28),
            (-10, -206, 17, 13, -6), (-102, -196, 18, 13, -38), (44, -184, 15, 11, 14)
        )
    )
    # Soft rim shading & sunlit dome gloss inside clip
    cap_shade = P(f'M{x - 128},{gy - 168} Q{x},{gy - 148} {x + 128},{gy - 168}', fill='none', stroke=C('#7c1c12'), stroke_width=14, opacity=0.38)
    cap_hi = P(f'M{x - 76},{gy - 262} Q{x - 24},{gy - 298} {x + 28},{gy - 284}', fill='none', stroke='#fff6dc', stroke_width=8, stroke_linecap='round', opacity=0.35)
    doc.add(G(spots + cap_shade + cap_hi, clip_path=f'url(#{cid})'))
    doc.add(P(cap, fill='none', stroke=C('#5c1c12'), stroke_width=4.4, stroke_linejoin='round'))

    # Cute round attic dormer window tucked into the mushroom cap!
    ax, ay = x - 8, gy - 234
    if doc.C.night:
        doc.add(Ci(ax, ay, 42, fill=doc.rad([(0, '#ffd86b', 0.55), (1, '#ffd86b', 0)], raw=True)))
    doc.add(Ci(ax, ay, 15, fill=lit, stroke=C('#5c2c16'), stroke_width=4.2))
    doc.add(P(f'M{ax - 15},{ay} h30 M{ax},{ay - 15} v30', stroke=C('#5c2c16'), stroke_width=2.8))

def portal_base(doc, x, gy):
    """Mossy carved MapleStory portal stone plinth resting on the grassy terrace."""
    C = doc.C
    doc.add(El(x, gy - 2, 54, 13, fill=C('#2d6b38'), opacity=0.35))
    doc.add(P(f'M{x - 48},{gy - 2} L{x - 42},{gy - 16} L{x + 42},{gy - 16} L{x + 48},{gy - 2} Q{x},{gy + 6} {x - 48},{gy - 2}Z',
              fill=doc.lin([(0, '#c6d2dc'), (0.5, '#96a5b6'), (1, '#68778a')], 0, 0, 1, 0),
              stroke=C('#3d4958'), stroke_width=3, stroke_linejoin='round'))
    doc.add(El(x, gy - 16, 42, 9, fill=doc.lin([(0, '#d8f6ff'), (0.6, '#7cd8ff'), (1, '#3b9be8')], raw=True),
               stroke=C('#3d4958'), stroke_width=2.4))
    # Subtle glowing rune ticks carved into the plinth rim
    for dx in (-26, -10, 10, 26):
        doc.add(P(f'M{x + dx},{gy - 11} v6', stroke='#8ae6ff', stroke_width=2.2, stroke_linecap='round', opacity=doc.C.lit(0.75, 0.95)))
    if doc.C.night:
        doc.add(El(x, gy - 8, 96, 26, fill=doc.rad([(0, '#5ce1ff', 0.52), (0.5, '#2b8cff', 0.2), (1, '#2b8cff', 0)], raw=True)))

def portal_doc(th, x, gy, n=4):
    """Iconic glowing swirling cyan-blue MapleStory Map Portal (4-frame shimmering sprite sheet)."""
    VW, VH = 176, 210
    VX, VY = x - VW / 2, gy - 196
    d = Doc('portal', th, VX, VY, VW * n, VH)
    outer_glow = d.rad([(0, '#72ebff', th.lit(0.75, 0.9)), (0.4, '#24b4ff', th.lit(0.45, 0.6)),
                        (0.74, '#1564e8', th.lit(0.2, 0.3)), (1, '#1564e8', 0)], raw=True)
    vortex_fill = d.lin([(0, '#d8fcff', 0.14), (0.28, '#72e6ff', 0.88), (0.7, '#229cff', 0.94), (1, '#ffffff', 0.96)], raw=True)
    core_fill = d.lin([(0, '#ffffff', 0.08), (0.3, '#defcff', 0.84), (0.75, '#ffffff', 0.95), (1, '#b8f5ff', 0.98)], raw=True)

    for fi in range(n):
        ph = fi * TAU / n
        f_parts = []
        # Wide ambient portal halo
        f_parts.append(El(x, gy - 86, 80, 94, fill=outer_glow))
        # Outer luminous plasma plume (classic MapleStory tapered vertical vortex)
        w0 = 38 + 3 * math.sin(ph)
        w1 = 44 + 4 * math.cos(ph)
        plume = (f'M{x - w0:.1f},{gy - 16} C{x - w1:.1f},{gy - 66} {x - 32 + 5 * math.sin(ph):.1f},{gy - 122} '
                 f'{x + 4 * math.cos(ph):.1f},{gy - 168 - 6 * math.sin(ph):.1f} '
                 f'C{x + 32 + 5 * math.cos(ph):.1f},{gy - 122} {x + w1:.1f},{gy - 66} {x + w0:.1f},{gy - 16} '
                 f'Q{x},{gy - 6} {x - w0:.1f},{gy - 16}Z')
        f_parts.append(P(plume, fill=vortex_fill))
        # Swirling inner helical ribbons climbing up the vortex
        for k in range(3):
            a = ph + k * TAU / 3
            pts = []
            for s_i in range(7):
                t = s_i / 6
                rad_x = (30 * (1 - t * 0.62))
                px = x + math.sin(a + t * 4.4) * rad_x
                py = gy - 18 - t * 136
                pts.append((px, py))
            f_parts.append(P(smooth(pts), fill='none', stroke='#e8feff', stroke_width=4.2 - k * 0.6,
                             stroke_linecap='round', opacity=0.82))
        # Bright incandescent inner pillar
        core = (f'M{x - 19},{gy - 16} C{x - 22},{gy - 58} {x - 14},{gy - 102} {x},{gy - 134 - 5 * math.cos(ph):.1f} '
                f'C{x + 14},{gy - 102} {x + 22},{gy - 58} {x + 19},{gy - 16} Q{x},{gy - 10} {x - 19},{gy - 16}Z')
        f_parts.append(P(core, fill=core_fill))
        # Glowing energy ring at the base
        f_parts.append(El(x, gy - 16, 40 + 2 * math.sin(ph), 9.5, fill='none', stroke='#e8feff', stroke_width=3.2, opacity=0.9))
        f_parts.append(El(x, gy - 16, 28, 6.5, fill='#ffffff', opacity=0.85))
        # Floating 4-point cyan/white magic sparkles rising around the portal
        for si, (dx, base_y, r) in enumerate(((-44, 58, 5.5), (42, 92, 6.2), (-26, 132, 4.5), (30, 44, 4.2), (6, 158, 5.0))):
            sy = gy - ((base_y + fi * 22) % 146) - 24
            sx = x + dx + math.sin(ph + si) * 5
            f_parts.append(P(f'M{sx:.1f},{sy - r:.1f} q0,{r} {r},{r} q-{r},0 -{r},{r} q0,-{r} -{r},-{r} q{r},0 {r},-{r}Z',
                             fill='#ffffff', opacity=0.92))
        d.add(G(''.join(f_parts), transform=f'translate({VW * fi} 0)'))
    return d

def fence(doc, x, y, n):
    C = doc.C
    for ry in (y - 30, y - 15):
        doc.add(Re(x - 6, ry, (n - 1) * 32 + 28, 8, 3, fill=C(WOOD['m']), stroke=C(WOOD['ol']), stroke_width=2.5))
    for i in range(n):
        px = x + i * 32
        doc.add(P(f'M{px},{y} v-40 l8,-9 l8,9 v40Z', fill=doc.lin([(0, WOOD['l']), (1, WOOD['m'])], 0, 0, 1, 0), stroke=C(WOOD['ol']), stroke_width=2.5, stroke_linejoin='round'))

def signpost(doc, x, y, flip=False):
    """Wooden Henesys trail signpost with a carved maple-leaf crest."""
    C, k = doc.C, -1 if flip else 1
    doc.add(Re(x - 6, y - 82, 12, 82, 3, fill=C(WOOD['m']), stroke=C(WOOD['ol']), stroke_width=2.8))
    doc.add(P(f'M{x - 38 * k},{y - 102} h{68 * k} l{15 * k},16 l{-15 * k},16 h{-68 * k}Z',
              fill=doc.lin([(0, WOOD['l']), (1, WOOD['m'])]), stroke=C(WOOD['ol']), stroke_width=3.2, stroke_linejoin='round'))
    doc.add(P(f'M{x - 10 * k},{y - 90} h{34 * k} M{x - 10 * k},{y - 80} h{24 * k}', stroke=C(WOOD['ol']), stroke_width=2.6, stroke_linecap='round', opacity=0.55, fill='none'))
    lx, ly = x - 24 * k, y - 85
    doc.add(P(f'M{lx},{ly - 7} l2.5,4 l4.5,-1 l-2,4 l3,3 l-5,0.5 l-1.5,3.5 l-1.5,-3.5 l-5,-0.5 l3,-3 l-2,-4 l4.5,1Z',
              fill=C('#e85c2a'), stroke=C('#7c2410'), stroke_width=1.1, stroke_linejoin='round'))

def lamp_post(doc, x, gy):
    """Classic Henesys curved wooden streetlamp post beside the portal."""
    C = doc.C
    doc.add(Re(x - 6, gy - 122, 12, 122, 3, fill=doc.lin([(0, WOOD['l']), (1, WOOD['d'])], 0, 0, 1, 0),
               stroke=C(WOOD['ol']), stroke_width=2.6))
    doc.add(P(f'M{x},{gy - 120} Q{x - 2},{gy - 144} {x - 28},{gy - 144}', fill='none', stroke=C(WOOD['ol']), stroke_width=10, stroke_linecap='round'))
    doc.add(P(f'M{x},{gy - 120} Q{x - 2},{gy - 144} {x - 28},{gy - 144}', fill='none', stroke=C(WOOD['m']), stroke_width=5.5, stroke_linecap='round'))
    lx, ly = x - 28, gy - 124
    if doc.C.night:
        doc.add(Ci(lx, ly + 8, 56, fill=doc.rad([(0, '#ffe285', 0.65), (0.45, '#ffb84d', 0.25), (1, '#ffb84d', 0)], raw=True)))
    doc.add(P(f'M{lx},{gy - 144} v14', stroke=C('#4a4f5c'), stroke_width=2.5))
    doc.add(P(f'M{lx - 11},{ly} L{lx},{ly - 8} L{lx + 11},{ly}Z', fill=C('#4a4f5c'), stroke=C('#23262e'), stroke_width=2))
    doc.add(Re(lx - 9, ly, 18, 22, 4, fill=doc.C.lit('#ffe9a3', '#ffd86b'), stroke=C('#4a4f5c'), stroke_width=3))
    doc.add(Re(lx - 11, ly + 20, 22, 5, 2, fill=C('#4a4f5c')))

def barrel(doc, x, y):
    C = doc.C
    doc.add(P(f'M{x - 18},{y} Q{x - 25},{y - 24} {x - 18},{y - 48} L{x + 18},{y - 48} Q{x + 25},{y - 24} {x + 18},{y}Z',
              fill=doc.lin([(0, WOOD['l']), (0.6, WOOD['m']), (1, WOOD['d'])], 0, 0, 1, 0), stroke=C(WOOD['ol']), stroke_width=3, stroke_linejoin='round'))
    for by in (y - 38, y - 12): doc.add(Re(x - 22, by, 44, 6, 2, fill=C('#6f7480'), stroke=C('#3a3d46'), stroke_width=2))
    doc.add(El(x, y - 48, 18, 5, fill=C(WOOD['d']), stroke=C(WOOD['ol']), stroke_width=2.5))

def flowers_doc(th, name, x, gy, cols, seed):
    d, rnd, C = Doc(name, th, x - 34, gy - 62, 68, 64), random.Random(seed), th
    for i, col in enumerate(cols):
        fx, top = x - 20 + i * 20 + rnd.uniform(-3, 3), gy - rnd.uniform(34, 52)
        d.add(P(f'M{fx:.1f},{gy} Q{fx + rnd.uniform(-5, 5):.1f},{(gy + top) / 2:.1f} {fx:.1f},{top:.1f}', stroke=C('#2f8a34'), stroke_width=3, fill='none', stroke_linecap='round'))
        d.add(El(fx + 6, (gy + top) / 2 + 6, 7, 3.5, -30, fill=C('#5cc24a'), stroke=C(GRASS['ol']), stroke_width=1.5))
        for k in range(5):
            a = TAU * k / 5 - 1.57
            d.add(Ci(fx + math.cos(a) * 6.5, top + math.sin(a) * 6.5, 5.2, fill=C(col), stroke=C(mix(col, '#3a2a1e', 0.55)), stroke_width=1.5))
        d.add(Ci(fx, top, 3.6, fill=C('#ffd84a'), stroke=C('#a8741a'), stroke_width=1.2))
    return d

def lantern_doc(th, x, y):
    """Hanging lantern with generous viewBox padding so the night-mode radial halo never clips."""
    d, C = Doc('lantern', th, x - 96, y - 48, 192, 200), th
    if th.night:
        d.add(Ci(x, y + 48, 86, fill=d.rad([(0, '#ffe285', 0.68), (0.38, '#ffb84d', 0.28), (0.72, '#ff9c33', 0.08), (1, '#ff9c33', 0)], raw=True)))
    d.add(P(f'M{x},{y} v28', stroke=C('#5a3a1c'), stroke_width=3))
    d.add(P(f'M{x - 15},{y + 34} L{x},{y + 24} L{x + 15},{y + 34}Z', fill=C('#4a4f5c'), stroke=C('#23262e'), stroke_width=2.5, stroke_linejoin='round'))
    d.add(Re(x - 12, y + 34, 24, 30, 5, fill=th.lit('#ffe9a3', '#ffd86b'), stroke=C('#4a4f5c'), stroke_width=4))
    d.add(P(f'M{x},{y + 34} v30', stroke=C('#4a4f5c'), stroke_width=2.5), Re(x - 14, y + 62, 28, 6, 3, fill=C('#4a4f5c')))
    return d

# ---------------------------------------------------------------- characters & Maple-inspired critters (original designs)
def eyes(K, x1, x2, y, ry=6.0):
    return ''.join(El(x, y, ry * 0.65, ry, fill=K('#1b1420')) + Ci(x + 1.5, y - 2.5, ry * 0.33, fill='#ffffff') for x in (x1, x2))

def jelly_doc(th, name, x, gy, s=1.0):
    """Teal-emerald gel slime with a leaf sprout: glossy, slightly see-through (original design)."""
    K, w, h = th.chr, 34 * s, 46 * s
    d = Doc(name, th, x - w - 10, gy - h * 1.75, 2 * w + 20, h * 1.75 + 4)
    body = (f'M{x - w},{gy - 2} Q{x - w - 6},{gy - h * 0.55} {x - w * 0.42},{gy - h * 0.92} Q{x},{gy - h * 1.14} {x + w * 0.42},{gy - h * 0.92} '
            f'Q{x + w + 6},{gy - h * 0.55} {x + w},{gy - 2} Q{x},{gy + 3} {x - w},{gy - 2}Z')
    d.add(El(x, gy, w * 0.95, 4.5 * s, fill='#000000', opacity=0.15))
    d.add(P(body, fill=d.rad([(0, K('#d8fff6')), (0.45, K('#6fdcc6')), (1, K('#1f9886'))], .36, .3, .85, raw=True), stroke=K('#16524a'), stroke_width=3.5, stroke_linejoin='round'))
    d.add(El(x + w * 0.2, gy - h * 0.18, w * 0.62, h * 0.22, fill=K('#bff7ec'), opacity=0.35))
    d.add(El(x - w * 0.45, gy - h * 0.7, 9 * s, 5 * s, -32, fill='#ffffff', opacity=0.85), Ci(x - w * 0.18, gy - h * 0.86, 2.8 * s, fill='#ffffff', opacity=0.85))
    d.add(Ci(x + w * 0.55, gy - h * 0.42, 3 * s, fill='#ffffff', opacity=0.4))
    d.add(P(f'M{x},{gy - h * 1.04} q-2,-12 4,-18', stroke=K('#2f7a2a'), stroke_width=3, fill='none'))
    d.add(P(f'M{x + 4},{gy - h * 1.04 - 18} q-16,-10 -20,4 q12,6 20,-4Z', fill=K('#7fd05a'), stroke=K('#2f6a24'), stroke_width=2.5))
    d.add(P(f'M{x + 4},{gy - h * 1.04 - 18} q14,-12 20,2 q-12,8 -20,-2Z', fill=K('#9be36e'), stroke=K('#2f6a24'), stroke_width=2.5))
    d.add(El(x - 16 * s, gy - h * 0.34, 4.5 * s, 2.5 * s, fill=K('#ff8fb0'), opacity=0.42),
          El(x + 16 * s, gy - h * 0.34, 4.5 * s, 2.5 * s, fill=K('#ff8fb0'), opacity=0.42))
    d.add(eyes(K, x - 9 * s, x + 9 * s, gy - h * 0.48, 6.5 * s))
    d.add(P(f'M{x - 5 * s},{gy - h * 0.28} Q{x},{gy - h * 0.16} {x + 5 * s},{gy - h * 0.28}', stroke=K('#1b1420'), stroke_width=2.5, fill='none', stroke_linecap='round'))
    return d

def snail_doc(th, name, x, gy, s=1.0):
    """Cute blue-shelled Maple-inspired snail gliding along the grass (original design)."""
    K = th.chr
    d = Doc(name, th, x - 36 * s, gy - 48 * s, 72 * s, 52 * s)
    OL = K('#24385c'); ol = dict(stroke=OL, stroke_width=3.0, stroke_linejoin='round', stroke_linecap='round')
    g = El(0, 0, 26, 4.2, fill='#000000', opacity=0.15)
    # Soft cream body facing right
    g += P('M-26,-3 Q-28,-13 -12,-14 L10,-16 Q22,-18 25,-9 Q27,-2 18,-2 L-22,-2 Q-26,-2 -26,-3Z',
           fill=d.rad([(0, K('#fff7dc')), (1, K('#e5cf9e'))], .65, .4, .85, raw=True), **ol)
    # Little bobbing eye-stalks
    for ex, ey in ((18, -26), (25, -24)):
        g += P(f'M{ex - 3},-14 Q{ex - 2},-20 {ex},{ey}', fill='none', stroke=OL, stroke_width=2.6, stroke_linecap='round')
        g += Ci(ex, ey, 3.6, fill=K('#fff7dc'), stroke=OL, stroke_width=2) + Ci(ex + 0.8, ey - 0.5, 1.8, fill=K('#1b1420'))
    # Glossy cobalt-cyan spiral shell
    g += Ci(-5, -21, 17, fill=d.rad([(0, K('#9ce8ff')), (0.48, K('#3c9ef0')), (1, K('#2054a8'))], .35, .3, .85, raw=True), **ol)
    g += P('M-5,-21 m-9,2 a9,9 0 1 1 14,5 a5.5,5.5 0 1 1 -8,-4 a2.5,2.5 0 1 1 3,1.5',
           fill='none', stroke=K('#183c7c'), stroke_width=2.4, stroke_linecap='round', opacity=0.8)
    g += El(-11, -29, 6.2, 3.2, -32, fill='#ffffff', opacity=0.72)
    g += P('M17,-7 Q20,-5 23,-7', fill='none', stroke=K('#4a3420'), stroke_width=1.8, stroke_linecap='round')
    d.add(G(g, transform=f'translate({x} {gy}) scale({s})'))
    return d

def acorn_doc(th, x, gy, s=1.0):
    """Grumpy acorn critter."""
    K = th.chr; d = Doc('acorn', th, x - 34 * s, gy - 72 * s, 68 * s, 76 * s)
    for sg in (-1, 1): d.add(El(x + sg * 9 * s, gy - 3, 7 * s, 4 * s, fill=K('#6b3f1c'), stroke=K('#3a2210'), stroke_width=2))
    d.add(El(x, gy - 26 * s, 22 * s, 24 * s, fill=d.rad([(0, K('#f4bc74')), (1, K('#b8702e'))], .35, .35, .8, raw=True), stroke=K('#5a3214'), stroke_width=3.5))
    d.add(P(f'M{x - 25 * s},{gy - 34 * s} Q{x},{gy - 66 * s} {x + 25 * s},{gy - 34 * s} Q{x},{gy - 28 * s} {x - 25 * s},{gy - 34 * s}Z', fill=K('#8a5a2e'), stroke=K('#4a2c12'), stroke_width=3.5, stroke_linejoin='round'))
    for dx in (-14, -4, 6): d.add(P(f'M{x + dx * s},{gy - 44 * s} l4,4 l4,-4', stroke=K('#5f3a18'), stroke_width=2, fill='none'))
    d.add(P(f'M{x},{gy - 52 * s} q2,-10 8,-12', stroke=K('#4a2c12'), stroke_width=3.5, fill='none', stroke_linecap='round'))
    d.add(P(f'M{x - 13 * s},{gy - 27 * s} l9,3 M{x + 13 * s},{gy - 27 * s} l-9,3', stroke=K('#1b1420'), stroke_width=3, stroke_linecap='round'))
    d.add(eyes(K, x - 7 * s, x + 7 * s, gy - 19 * s, 4.5 * s))
    d.add(P(f'M{x - 4 * s},{gy - 9 * s} q{4 * s},-{3 * s} {8 * s},0', stroke=K('#1b1420'), stroke_width=2.5, fill='none', stroke_linecap='round'))
    return d

def pebble_doc(th, x, gy, s=1.0):
    """Sleepy mossy pebble."""
    K = th.chr; d = Doc('pebble', th, x - 44 * s, gy - 62 * s, 88 * s, 66 * s)
    d.add(P(f'M{x - 32 * s},{gy} Q{x - 38 * s},{gy - 34 * s} {x - 6 * s},{gy - 40 * s} Q{x + 30 * s},{gy - 44 * s} {x + 34 * s},{gy - 12 * s} Q{x + 34 * s},{gy} {x + 20 * s},{gy} Z',
            fill=d.rad([(0, K('#dcd7f2')), (1, K('#968fbc'))], .35, .3, .8, raw=True), stroke=K('#48426a'), stroke_width=3.5, stroke_linejoin='round'))
    d.add(Ci(x + 16 * s, gy - 26 * s, 4 * s, fill=K('#8d86b0')), Ci(x - 20 * s, gy - 12 * s, 3 * s, fill=K('#8d86b0')))
    for dx, dy, r in ((-14, -40, 8), (-4, -44, 9), (8, -41, 7)): d.add(Ci(x + dx * s, gy + dy * s, r * s, fill=K('#6cbf4a'), stroke=K('#2f6a24'), stroke_width=2))
    for cx in (x - 10 * s, x + 8 * s): d.add(P(f'M{cx - 5 * s},{gy - 20 * s} q{5 * s},{4 * s} {10 * s},0', stroke=K('#1b1420'), stroke_width=2.5, fill='none', stroke_linecap='round'))
    d.add(El(x - 1, gy - 11 * s, 3 * s, 2 * s, fill=K('#1b1420')))
    return d

def zzz_doc(th, x, y):
    d = Doc('zzz', th, x - 4, y - 4, 22, 22)
    d.add(P(f'M{x},{y} h12 l-12,13 h12', fill='none', stroke=th.lit('#48426a', '#1c1a33'), stroke_width=6, stroke_linecap='round', stroke_linejoin='round'))
    d.add(P(f'M{x},{y} h12 l-12,13 h12', fill='none', stroke='#ffffff', stroke_width=2.8, stroke_linecap='round', stroke_linejoin='round'))
    return d

def wisp_doc(th, x, y, s=1.0):
    """Little floating light spirit (night only)."""
    d = Doc('wisp', th, x - 50 * s, y - 50 * s, 100 * s, 100 * s)
    d.add(Ci(x, y, 48 * s, fill=d.rad([(0, '#cfeaff', 0.7), (0.35, '#9cd0ff', 0.3), (1, '#9cd0ff', 0)], raw=True)))
    d.add(P(f'M{x - 16 * s},{y} Q{x - 18 * s},{y - 22 * s} {x},{y - 22 * s} Q{x + 18 * s},{y - 22 * s} {x + 16 * s},{y} Q{x + 12 * s},{y + 14 * s} {x + 2 * s},{y + 12 * s} '
            f'Q{x - 6 * s},{y + 28 * s} {x - 10 * s},{y + 16 * s} Q{x - 18 * s},{y + 10 * s} {x - 16 * s},{y}Z', fill='#f1f9ff', stroke='#7c9fdc', stroke_width=3, stroke_linejoin='round'))
    d.add(eyes(lambda c: c, x - 6 * s, x + 6 * s, y - 6 * s, 4 * s))
    return d

def cape_doc(th, x, gy, n=4):
    """The hero's cape streaming in the wind: n frames of a travelling wave, side by side (a sprite sheet)."""
    K = th.chr; VX, VY, VW, VH = x - 104, gy - 174, 226, 182
    d = Doc('herocape', th, VX, VY, VW * n, VH)
    OL, k = K('#1f1a2e'), 2 * math.pi * 1.2
    def pt(t, side, ph, dx=0.0):
        hw = 13 + 13 * t
        wave = 10 * t ** 1.15 * math.sin(k * t - ph - 0.25 * (side + 1))
        return (x - 4 - 76 * t + 3 * t * math.cos(k * t - ph) + dx, gy - 61 + 16 * t + side * hw + wave)
    def qpath(pts, close=False):
        o = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
        for i in range(1, len(pts) - 1):
            o += f' Q{pts[i][0]:.1f},{pts[i][1]:.1f} {(pts[i][0] + pts[i + 1][0]) / 2:.1f},{(pts[i][1] + pts[i + 1][1]) / 2:.1f}'
        return o + f' L{pts[-1][0]:.1f},{pts[-1][1]:.1f}' + ('Z' if close else '')
    ts = [i / 8 for i in range(9)]
    hem = [(-0.6, -5), (-0.2, 2), (0.2, -5), (0.6, 2)]
    def shapes(ph):
        outline = [pt(t, -1, ph) for t in ts] + [pt(1, sd, ph, dx) for sd, dx in hem] + [pt(t, 1, ph) for t in reversed(ts)]
        folds = [[pt(t, sd, ph) for t in ts[1:8]] for sd in (-0.4, 0.25)]
        trim = [pt(0.93, -0.92, ph)] + [pt(0.93, sd, ph, dx) for sd, dx in hem] + [pt(0.93, 0.92, ph)]
        return [qpath(outline, True)] + [qpath(f) for f in folds] + [qpath(trim)]
    frames = [shapes(i * TAU / n) for i in range(n)]
    looks = [dict(fill=d.lin([(0, K('#4a7df0')), (1, K('#1c348c'))], raw=True), stroke=OL, stroke_width=2.6, stroke_linejoin='round'),
             dict(fill='none', stroke=K('#16286e'), stroke_width=2.4, stroke_linecap='round', opacity=0.5),
             dict(fill='none', stroke=K('#16286e'), stroke_width=2.4, stroke_linecap='round', opacity=0.5),
             dict(fill='none', stroke=K('#e0a21e'), stroke_width=3, stroke_linecap='round', stroke_linejoin='round')]
    for k, f in enumerate(frames):
        d.add(G(''.join(P(f[i], **look) for i, look in enumerate(looks)), transform=f'translate({VW * k} 0)'))
    return d

def mushroom_doc(th, name, x, gy, s=1.0, orange=True):
    """Henesys-style bouncy mushroom critter: warm orange-amber cap (or red toadstool variant), cream stem (original design)."""
    K = th.chr; w = 32
    d = Doc(name, th, x - (w + 8) * s, gy - 68 * s, (2 * w + 16) * s, 72 * s)
    OL = K('#522a14' if orange else '#4a2418')
    ol = dict(stroke=OL, stroke_width=3.2, stroke_linejoin='round', stroke_linecap='round')
    g = El(0, 0, 25, 4.5, fill='#000000', opacity=0.16)
    for fx in (-11, 11): g += El(fx, -3, 8, 5, fill=K('#e2b98a'), **ol)
    g += P('M-16,-30 C-31,-28 -29,-3 -12,-2 L12,-2 C29,-3 31,-28 16,-30Z', fill=d.rad([(0, K('#fffaf0')), (1, K('#ecd2a8'))], .4, .3, .8, raw=True), **ol)
    g += El(-9, -18, 4, 6, -20, fill='#ffffff', opacity=0.5)
    cap = f'M{-w},-27 Q{-w - 5},-50 -14,-60 Q0,-66 14,-60 Q{w + 5},-50 {w},-27 Q16,-20 0,-20 Q-16,-20 {-w},-27Z'
    cid = d._id(); d.defs.append(f'<clipPath id="{cid}"><path d="{cap}"/></clipPath>')
    if orange:
        cap_fill = d.rad([(0, K('#ffd67a')), (0.48, K('#f78c2e')), (1, K('#cc4d14'))], .38, .28, .85, raw=True)
        spot_col, rim_col = K('#ffe8b5'), K('#9e340c')
    else:
        cap_fill = d.rad([(0, K('#ff9a86')), (1, K('#d4323c'))], .38, .3, .85, raw=True)
        spot_col, rim_col = K('#fff1d6'), K('#9c1f2a')
    g += P(cap, fill=cap_fill)
    spots = ''.join(El(dx, dy, rx, ry, rot, fill=spot_col, opacity=0.88) for dx, dy, rx, ry, rot in
                    ((-15, -47, 7, 5.5, -25), (8, -55, 5.5, 4, 10), (22, -40, 5, 4.5, 30), (-1, -37, 4, 3.2, 0), (-29, -33, 5, 4, -40), (29, -28, 4, 3, 0)))
    g += G(spots + P(f'M{-w},-27 Q-16,-20 0,-20 Q16,-20 {w},-27', fill='none', stroke=rim_col, stroke_width=7, opacity=0.45), clip_path=f'url(#{cid})')
    g += P(cap, fill='none', **ol) + El(-17, -52, 8, 3.6, -35, fill='#ffffff', opacity=0.75) + Ci(-7, -57, 2.2, fill='#ffffff', opacity=0.75)
    g += El(-14.5, -9, 3.5, 2.0, fill=K('#ff8aa6'), opacity=0.48) + El(15.5, -9, 3.5, 2.0, fill=K('#ff8aa6'), opacity=0.48)
    g += eyes(K, -7.5, 8.5, -13, 5.2)
    g += P('M-3.5,-6 Q0.5,-1.5 4.5,-6', fill='none', stroke=K('#1b1420'), stroke_width=2.2, stroke_linecap='round')
    d.add(G(g, transform=f'translate({x} {gy}) scale({s})'))
    return d

def hero_doc(th, x, gy):
    """Anime-chibi knight in a ready stance with a two-handed greatsword: cool, focused expression (original character)."""
    K = th.chr; d = Doc('hero', th, x - 104, gy - 174, 226, 182); a = d.add
    OL = K('#1f1a2e')
    ol = dict(stroke=OL, stroke_width=2.6, stroke_linejoin='round', stroke_linecap='round')
    thin = dict(stroke=OL, stroke_width=2, stroke_linejoin='round', stroke_linecap='round')
    blade_steel = d.lin([(0, K('#f8fafe')), (0.5, K('#cfd8ea')), (1, K('#929fbe'))], 0, 0, 1, 0, raw=True)
    steel_h = d.lin([(0, K('#6c738b')), (0.5, K('#40455a')), (1, K('#23262f'))], 0, 0, 1, 0, raw=True)
    steel_v = d.lin([(0, K('#636a82')), (1, K('#272a35'))], raw=True)
    gold = d.lin([(0, K('#ffe994')), (1, K('#dc9a1c'))], raw=True)
    GL, navy = K('#e0a21e'), K('#1b1d2a')
    def rim(dd): return P(dd, fill='none', stroke='#ffffff', stroke_width=1.5, stroke_linecap='round', opacity=0.38)
    def trim(dd, w=2.2): return P(dd, fill='none', stroke=GL, stroke_width=w, stroke_linecap='round', stroke_linejoin='round')

    a(El(x, gy, 38, 6, fill='#000000', opacity=0.18))

    # ---- back hair: a tall, messy black mop with a few flyaway strands
    hx, hy = x + 2, gy - 108
    SK = lambda c: mix(th(c), c, 0.78) if th.night else c
    skin_flat = SK('#f9d2ae')
    hair_fill = d.lin([(0, K('#353849')), (1, K('#15161e'))], raw=True)
    back = (f'M{hx - 34},{hy + 10} Q{hx - 40},{hy + 4} {hx - 39},{hy - 8} Q{hx - 45},{hy - 14} {hx - 43},{hy - 24} Q{hx - 46},{hy - 32} {hx - 38},{hy - 38} '
            f'L{hx - 44},{hy - 46} Q{hx - 36},{hy - 44} {hx - 30},{hy - 46} Q{hx - 27},{hy - 54} {hx - 17},{hy - 52} L{hx - 16},{hy - 61} Q{hx - 10},{hy - 55} {hx - 3},{hy - 55} '
            f'Q{hx + 8},{hy - 60} {hx + 18},{hy - 54} L{hx + 27},{hy - 61} Q{hx + 26},{hy - 52} {hx + 33},{hy - 47} Q{hx + 42},{hy - 44} {hx + 43},{hy - 33} '
            f'L{hx + 52},{hy - 34} Q{hx + 45},{hy - 28} {hx + 46},{hy - 18} Q{hx + 50},{hy - 8} {hx + 44},{hy} L{hx + 49},{hy + 8} Q{hx + 41},{hy + 8} {hx + 37},{hy + 14}Z')
    a(P(back, fill=hair_fill, **ol))

    # ---- legs: dark cloth, steel greaves with gold knees, pointed sabatons
    for lx in (-15, 13):
        a(Re(x + lx - 7, gy - 40, 14, 18, 3, fill=navy, **ol))
        a(P(poly([(x + lx - 8, gy - 25), (x + lx + 8, gy - 25), (x + lx + 7, gy - 6), (x + lx - 7, gy - 6)]), fill=steel_h, **ol))
        a(trim(f'M{x + lx - 7},{gy - 10} h14'))
        a(P(poly([(x + lx - 9, gy - 27), (x + lx, gy - 35), (x + lx + 9, gy - 27), (x + lx, gy - 19)]), fill=gold, **thin))
        a(rim(f'M{x + lx - 5},{gy - 21} v10'))
        a(P(f'M{x + lx - 9},{gy} L{x + lx - 9},{gy - 8} L{x + lx + 7},{gy - 8} Q{x + lx + 16},{gy - 6} {x + lx + 17},{gy}Z', fill=steel_v, **ol))
        a(trim(f'M{x + lx + 4},{gy - 7} Q{x + lx + 9},{gy - 4} {x + lx + 10},{gy - 1}'))

    # ---- torso: breastplate, belt, tassets and tabard
    a(P(f'M{x - 17},{gy - 77} L{x + 17},{gy - 77} Q{x + 23},{gy - 61} {x + 16},{gy - 45} L{x - 16},{gy - 45} Q{x - 23},{gy - 61} {x - 17},{gy - 77}Z', fill=steel_v, **ol))
    a(trim(f'M{x - 14},{gy - 75} L{x},{gy - 56} L{x + 14},{gy - 75}', 2.6), trim(f'M{x - 17},{gy - 52} Q{x},{gy - 47} {x + 17},{gy - 52}', 1.8))
    a(Ci(x, gy - 68, 7, fill=K('#58c8ff'), opacity=0.55, filter=d.blur(2.5)))
    a(P(poly([(x, gy - 74), (x + 4.5, gy - 68), (x, gy - 62), (x - 4.5, gy - 68)]), fill=d.lin([(0, K('#d6f6ff')), (1, K('#2f9cf0'))], raw=True), **thin))
    a(rim(f'M{x - 17},{gy - 72} Q{x - 20},{gy - 62} {x - 17},{gy - 52}'))
    for sg in (-1, 1):
        a(P(poly([(x + sg * 21, gy - 43), (x + sg * 4, gy - 43), (x + sg * 6, gy - 27), (x + sg * 13, gy - 21), (x + sg * 21, gy - 27)]), fill=steel_v, **ol))
        a(trim(f'M{x + sg * 6.5},{gy - 29} L{x + sg * 13},{gy - 23.5} L{x + sg * 20},{gy - 29}'))
    a(P(poly([(x - 5, gy - 43), (x + 5, gy - 43), (x + 5, gy - 23), (x, gy - 17), (x - 5, gy - 23)]), fill=d.lin([(0, K('#4f86ee')), (1, K('#2a56b4'))], raw=True), **ol))
    a(trim(f'M{x - 4},{gy - 24} L{x},{gy - 20} L{x + 4},{gy - 24}'))
    a(Re(x - 20, gy - 47, 40, 7, 2.5, fill=K('#7a4a22'), **thin), Re(x - 5, gy - 48.5, 10, 10, 2, fill=gold, **thin))
    a(Re(x - 19, gy - 43, 10, 10, 2.5, fill=K('#8f5d35'), **thin), P(f'M{x - 19},{gy - 39} h10', stroke=OL, stroke_width=1.5))

    # ---- arms: cloth sleeve, steel bracer with a gold cuff
    def arm(sh, el, wr):
        seg = lambda p, q, col, w: (P(f'M{p[0]},{p[1]} L{q[0]},{q[1]}', fill='none', stroke=OL, stroke_width=w + 5, stroke_linecap='round') +
                                    P(f'M{p[0]},{p[1]} L{q[0]},{q[1]}', fill='none', stroke=col, stroke_width=w, stroke_linecap='round'))
        at = lambda t: (el[0] + (wr[0] - el[0]) * t, el[1] + (wr[1] - el[1]) * t)
        a(seg(sh, el, navy, 8.5), seg(el, wr, K('#40455a'), 10.5))
        c0, c1 = at(0.72), at(0.9)
        a(P(f'M{c0[0]:.1f},{c0[1]:.1f} L{c1[0]:.1f},{c1[1]:.1f}', fill='none', stroke=GL, stroke_width=10.5), Ci(el[0], el[1], 4.2, fill=gold, **thin))
    arm((x - 24, gy - 64), (x - 19, gy - 41), (x + 11, gy - 33.5))
    arm((x + 25, gy - 64), (x + 43, gy - 49), (x + 37, gy - 43))
    for sg in (-1, 1):
        a(P(f'M{x + sg * 14},{gy - 69} L{x + sg * 17},{gy - 83} Q{x + sg * 29},{gy - 89} {x + sg * 44},{gy - 81} L{x + sg * 38},{gy - 66} Q{x + sg * 25},{gy - 61} {x + sg * 14},{gy - 69}Z', fill=steel_v, **ol))
        a(rim(f'M{x + sg * 20},{gy - 82} Q{x + sg * 30},{gy - 86} {x + sg * 39},{gy - 80}'))
        a(trim(f'M{x + sg * 37},{gy - 68} Q{x + sg * 25},{gy - 63} {x + sg * 15},{gy - 71}', 2.6))
        a(P(f'M{x + sg * 36},{gy - 63} Q{x + sg * 26},{gy - 57} {x + sg * 16},{gy - 65} L{x + sg * 17},{gy - 57} Q{x + sg * 27},{gy - 50} {x + sg * 35},{gy - 56}Z', fill=steel_v, **ol))
        a(Ci(x + sg * 27, gy - 74, 2.6, fill=K('#58c8ff'), stroke=OL, stroke_width=1.4))

    # ---- greatsword: flared blade with barbs, glowing core, winged guard (original design)
    tf = f'translate({x + 36} {gy - 56}) rotate(34)'
    blade = 'M-11,-7 L-11,-21 L-17,-27 L-11.5,-34 L-12.5,-86 Q-14,-106 0,-130 Q14,-106 12.5,-86 L11.5,-34 L17,-27 L11,-21 L11,-7Z'
    wing = 'M3,-7 Q19,-7 29,-22 Q28,-11 22,-4 L27,-1 Q19,8 3,7Z'
    red = d.rad([(0, K('#ffa294')), (1, K('#cf2434'))], .35, .3, .8, raw=True)
    wings = P(wing, fill=gold, **ol) + P('M8,0 Q18,-2 24,-11', fill='none', stroke=K('#b97a12'), stroke_width=1.6, stroke_linecap='round')
    sword = (P(blade, fill='none', stroke=K('#6fd2ff'), stroke_width=10, opacity=0.55, filter=d.blur(4)) +
             P(blade, fill=blade_steel, **ol) +
             P('M-6.5,-32 L-7.5,-88 Q-8,-103 0,-118 Q8,-103 7.5,-88 L6.5,-32Z', fill=K('#a9b5d2'), opacity=0.8) +
             P('M-2.8,-32 L-2.8,-92 L0,-106 L2.8,-92 L2.8,-32Z', fill=d.lin([(0, K('#e2f6ff')), (1, K('#3f8ff0'))], raw=True), stroke=K('#2a56b4'), stroke_width=1) +
             ''.join(P(poly([(0, yy - 4.5), (2.8, yy), (0, yy + 4.5), (-2.8, yy)]), fill=K('#ffe994')) for yy in (-50, -68, -86)) +
             P('M-9.8,-37 L-10.7,-90', stroke='#ffffff', stroke_width=2.2, opacity=0.9, fill='none', stroke_linecap='round') +
             P('M-11,-7 L-11,-21 L0,-34 L11,-21 L11,-7Z', fill=gold, **thin) +
             P(poly([(0, -27), (4, -18.5), (0, -11), (-4, -18.5)]), fill=K('#58c8ff'), stroke=OL, stroke_width=1.4) +
             Re(-4.5, 5, 9, 35, 3, fill=navy, **thin) + P('M-4.5,21 l9,3.5 M-4.5,36 l9,3', stroke=GL, stroke_width=1.6) +
             P(poly([(0, 38), (7, 46.5), (0, 56), (-7, 46.5)]), fill=gold, **thin) + Ci(0, 46.5, 2.3, fill=red) +
             wings + G(wings, transform='scale(-1 1)') +
             Ci(0, 0, 8.5, fill=gold, **ol) + Ci(0, 0, 5.2, fill=red, stroke=OL, stroke_width=1.4) + Ci(-1.6, -1.6, 1.5, fill='#ffffff', opacity=0.9) +
             P('M-19,-112 q0,7 7,7 q-7,0 -7,7 q0,-7 -7,-7 q7,0 7,-7Z', fill='#ffffff', opacity=0.95) +
             P('M19,-70 q0,4.5 4.5,4.5 q-4.5,0 -4.5,4.5 q0,-4.5 -4.5,-4.5 q4.5,0 4.5,-4.5Z', fill='#ffffff', opacity=0.85))
    def fist(y0, side):
        f = (Re(-7, y0, 16.5, 11.5, 4.5, fill=skin_flat, **thin) +
             P(f'M-7,{y0 + 3.2} H0.5 M-7,{y0 + 5.9} H0.5 M-7,{y0 + 8.6} H0.5', fill='none', stroke=SK('#c98a66'), stroke_width=1.2, stroke_linecap='round') +
             El(1.8, y0 + 2.2, 4.3, 2.7, fill=skin_flat, stroke=OL, stroke_width=1.6))
        return f if side > 0 else G(f, transform='scale(-1 1)')
    a(G(sword + fist(9, 1) + fist(23.5, -1), transform=tf))

    # ---- head: ear, face, messy fringe swept across the forehead, cool focused eyes
    skin = d.rad([(0, SK('#ffe4c8')), (1, SK('#f6c8a2'))], .55, .45, .75, raw=True)
    a(El(hx - 33, hy + 8, 5.5, 8, fill=skin_flat, **ol))
    face = (f'M{hx - 33},{hy - 6} C{hx - 33},{hy + 10} {hx - 24},{hy + 25} {hx - 7},{hy + 31} Q{hx + 4},{hy + 35} {hx + 14},{hy + 31} '
            f'C{hx + 29},{hy + 25} {hx + 35},{hy + 10} {hx + 35},{hy - 6} C{hx + 35},{hy - 32} {hx - 33},{hy - 32} {hx - 33},{hy - 6}Z')
    a(P(face, fill=skin, **ol))
    fringe = (f'M{hx - 37},{hy - 10} Q{hx - 37},{hy + 3} {hx - 33},{hy + 9} Q{hx - 30},{hy - 4} {hx - 27},{hy - 12} Q{hx - 22},{hy - 17} {hx - 15},{hy - 16} '
              f'Q{hx - 12},{hy - 10} {hx - 8},{hy - 7} Q{hx - 6},{hy - 11} {hx - 2},{hy - 13} Q{hx + 3},{hy - 7} {hx + 9},{hy - 3} Q{hx + 10},{hy - 8} {hx + 13},{hy - 10} '
              f'Q{hx + 20},{hy - 5} {hx + 27},{hy + 2} Q{hx + 28},{hy - 3} {hx + 31},{hy - 6} Q{hx + 35},{hy + 2} {hx + 37},{hy + 11} Q{hx + 40},{hy + 3} {hx + 39},{hy - 6}')
    bangs = fringe + f' C{hx + 41},{hy - 26} {hx + 30},{hy - 44} {hx + 10},{hy - 47} C{hx - 16},{hy - 49} {hx - 38},{hy - 40} {hx - 37},{hy - 10}Z'
    cid = d._id(); d.defs.append(f'<clipPath id="{cid}"><path d="{face}"/></clipPath>')
    a(G(P(bangs, fill=SK('#d99878'), opacity=0.45, transform='translate(0 4)'), clip_path=f'url(#{cid})'))
    a(P(bangs, fill=hair_fill), P(fringe, fill='none', **ol))
    for dd in (f'M{hx - 22},{hy - 40} Q{hx - 4},{hy - 36} {hx + 8},{hy - 8}', f'M{hx - 8},{hy - 46} Q{hx + 14},{hy - 36} {hx + 25},{hy - 4}',
               f'M{hx + 8},{hy - 48} Q{hx + 30},{hy - 36} {hx + 35},{hy - 6}', f'M{hx - 31},{hy - 30} Q{hx - 20},{hy - 24} {hx - 10},{hy - 12}'):
        a(P(dd, fill='none', stroke=K('#08090e'), stroke_width=1.6, stroke_linecap='round', opacity=0.55))
    a(P(f'M{hx - 19},{hy - 35} Q{hx - 2},{hy - 35} {hx + 9},{hy - 23}', fill='none', stroke=K('#7d84a4'), stroke_width=3.5, stroke_linecap='round', opacity=0.6))
    a(P(f'M{hx + 15},{hy - 39} Q{hx + 28},{hy - 33} {hx + 33},{hy - 20}', fill='none', stroke=K('#7d84a4'), stroke_width=2.5, stroke_linecap='round', opacity=0.5))
    eye = d.lin([(0, K('#120a08')), (0.6, K('#2e1a10')), (1, K('#7a4a26'))], raw=True)
    for ex, sg in ((hx - 9, -1), (hx + 18, 1)):
        ey, o, i = hy + 11, ex + sg * 5, ex - sg * 5
        a(P(f'M{o},{ey - 6.6} L{i},{ey - 4} Q{i},{ey + 7.8} {ex},{ey + 7.8} Q{o},{ey + 7.8} {o},{ey - 6.6}Z', fill=eye))
        a(El(ex - 1.2, ey - 1.6, 1.8, 2.4, fill='#ffffff'), Ci(ex + 1.6, ey + 4, 1.1, fill='#ffffff', opacity=0.85))
        a(P(f'M{o + sg * 1.6},{ey - 6.8} L{i - sg * 0.6},{ey - 4.1}', fill='none', stroke=OL, stroke_width=2.8, stroke_linecap='round'))
        a(P(f'M{o + sg * 1.8},{ey - 13} L{i},{ey - 9.4}', fill='none', stroke=K('#15161e'), stroke_width=3, stroke_linecap='round'))
    a(P(f'M{hx + 1},{hy + 25.5} h7.5', fill='none', stroke=SK('#8a4030'), stroke_width=2.2, stroke_linecap='round'))
    return d

def butterfly_doc(th, name, col):
    d, K = Doc(name, th, -16, -13, 32, 26), th.chr
    for sg in (-1, 1):
        d.add(P(f'M0,0 Q{sg * 6},-16 {sg * 14},-9 Q{sg * 16},0 0,2Z', fill=K(col), stroke=K('#3a2a1e'), stroke_width=1.6, stroke_linejoin='round'))
        d.add(P(f'M0,2 Q{sg * 12},4 {sg * 9},11 Q{sg * 3},11 0,4Z', fill=K(mix(col, '#ffffff', 0.35)), stroke=K('#3a2a1e'), stroke_width=1.6, stroke_linejoin='round'))
        d.add(Ci(sg * 9, -6, 2, fill='#ffffff', opacity=0.85))
    d.add(El(0, 2, 1.8, 7, fill=K('#3a2a1e')))
    return d

def bird_doc(th):
    d = Doc('bird', th, -14, -8, 28, 14)
    d.add(P('M-12,2 Q-6,-8 0,0 Q6,-8 12,2', fill='none', stroke=th.lit('#3d5a80', '#0f1a36'), stroke_width=3, stroke_linecap='round', stroke_linejoin='round'))
    return d

def maple_leaf_doc(th, name, c0, c1, ol):
    """Stylized 5-point autumn Maple Leaf drifting across the breeze."""
    d = Doc(name, th, -11, -11, 22, 22)
    leaf = 'M0,-9 L2.5,-4 L7.5,-5.5 L4.5,-0.5 L9,2 L4,3.5 L5,7 L0.8,5 L0,9.5 L-0.8,5 L-5,7 L-4,3.5 L-9,2 L-4.5,-0.5 L-7.5,-5.5 L-2.5,-4Z'
    d.add(P(leaf, fill=d.lin([(0, c0), (1, c1)], 0, 0, 1, 1, raw=True), stroke=ol, stroke_width=0.9, stroke_linejoin='round'))
    return d

def fall_doc(th):
    """Vertically tiling waterfall streaks."""
    d = Doc('fall', th, 0, 0, 16, 60)
    d.add(Re(0, 0, 16, 60, fill=th.lit('#bfe7ff', '#6f93cf')))
    for x, y, h in ((2, 4, 22), (6, 30, 26), (10, 10, 18), (13, 40, 16), (4, 50, 8), (9, 0, 6)):
        d.add(Re(x, y, 2, h, 1, fill='#ffffff', opacity=th.lit(0.95, 0.6)))
    return d

# ---------------------------------------------------------------- assemble (Henesys Outskirts — Victoria Island)
def build(th):
    C = th; files, layers, boxes, vbs = {}, [], {}, {}
    def D(name, vb=FULL): return Doc(name, th, *vb, soft=layers[-1]['depth'] < 0.3)
    def pct(v, tot): return round(v / tot * 100, 3)
    def layer(lid, depth):
        L = {'id': lid, 'depth': depth, 'sprites': []}; layers.append(L); return L
    def put(L, key, vb, doc=None, src=None, a=None, a2=None, when='both', o=None, v=None, cls=None, mob=True):
        """Place a sprite. doc: drawn art (saved as <key>.svg); src: reuse another sprite's art; neither: CSS-only."""
        x, y, w, h = vb
        if doc is not None:
            doc.soft = doc.soft or L['depth'] < 0.3
            files[key], vbs[key], src = doc.svg(), doc.vb, key
        e = {'k': key, 'src': src, 'l': pct(x + PAD, W + 2 * PAD), 't': pct(y, H), 'w': pct(w, W + 2 * PAD), 'h': pct(h, H),
             'a': a, 'a2': a2, 'when': when, 'o': o, 'v': v or {}, 'cls': cls, 'mob': mob}
        L['sprites'].append(e); boxes[key] = vb; return e
    def full(L, key, doc, **kw): return put(L, key, FULL, doc, **kw)
    rnd = random.Random(42)

    # --- sky
    L = layer('sky', 0.015)
    full(L, 'stars', stars_doc(th), when='night')
    SX, SY = 610, 102
    glow, rays = sun_docs(th, SX, SY)
    put(L, 'sunrays', rays.vb, rays, a='spin', when='day', v={'--dur': '160s'})
    put(L, 'sun', glow.vb, glow, when='day', a2='glow', v={'--dur': '6s'})
    m = moon_doc(th, SX, SY); put(L, 'moon', m.vb, m, when='night', a2='glow', v={'--dur': '8s'})
    for i in range(16):
        x, y = rnd.uniform(-40, W + 40), rnd.uniform(10, 430)
        put(L, f'twinkle{i}', (x, y, 5, 5), cls='scn-twinkle', a='twinkle', when='night', v={'--dur': f'{rnd.uniform(2.2, 5):.1f}s', '--delay': f'-{rnd.uniform(0, 5):.1f}s'}, mob=i < 8)
    put(L, 'shoot0', (1120, 60, 130, 3), cls='scn-shoot', a='shoot', when='night', v={'--dur': '13s', '--delay': '-3s'})
    put(L, 'shoot1', (420, 150, 110, 3), cls='scn-shoot', a='shoot', when='night', v={'--dur': '19s', '--delay': '-11s'}, mob=False)

    def clouds(L, specs, far):
        for i, (y, s, dur, frac, seed) in enumerate(specs):
            name = f'cloud{"f" if far else "n"}{i}'
            doc = cloud_doc(th, name, s, seed, far); _, _, cw, ch = doc.vb
            e = put(L, name, (-PAD - cw, y, cw, ch), doc, a='drift',
                    v={'--dur': f'{dur}s', '--delay': f'-{dur * frac:.0f}s', '--dist': f'{(W + 2 * PAD + cw) / cw * 100:.1f}%', '--frac': f'{frac}'})
            e['_px'] = -PAD - cw + (W + 2 * PAD + cw) * frac

    L = layer('clouds-far', 0.03)
    full(L, 'cloudbank', cloud_bank_doc(th))
    clouds(L, [(250, 0.62, 330, 0.18, 11), (170, 0.5, 380, 0.52, 12), (300, 0.7, 300, 0.8, 13), (120, 0.45, 420, 0.36, 14)], True)

    # --- mountains
    L = layer('mountains', 0.06); d = D('mountains')
    mountains(d, [(-90, 520), (60, 400), (190, 470), (330, 330), (470, 450), (600, 380), (740, 480), (880, 340), (1010, 440),
                  (1140, 360), (1280, 460), (1410, 320), (1540, 430), (1690, 380)], 640, '#88b3e2', '#d5e9f8', '#5c8bc4', 21, snow_below=420)
    mountains(d, [(-90, 560), (120, 470), (260, 540), (420, 440), (560, 530), (720, 470), (860, 550), (1020, 450), (1180, 540),
                  (1330, 460), (1480, 540), (1690, 480)], 660, '#76a6d8', '#c6e2f4', '#4d7fba', 22, snow_below=455)
    d.add(Re(-PAD, 470, W + 2 * PAD, 200, fill=d.lin([(0, th.lit('#ffffff', '#3a4a8a'), 0), (1, th.lit('#ffffff', '#3a4a8a'), th.lit(0.75, 0.5))], raw=True)))
    full(L, 'mountains', d)

    # --- far floating isles + distant Henesys hilltop sanctuary skyline
    L = layer('isles', 0.09); d = D('isles')
    far_isle(d, 400, 300, 170, 1); far_isle(d, 1020, 250, 130, 2); far_isle(d, 690, 190, 96, 3)
    d.add(P(smooth([(550, 600), (675, 518), (806, 492), (940, 520), (1070, 600)]) + ' L1070,640 L550,640Z', fill=C('#a8cbe6')))
    henesys_skyline(d, 806, 498)
    d.add(Re(-PAD, 520, W + 2 * PAD, 130, fill=d.lin([(0, th.lit('#ffffff', '#3a4a8a'), 0), (1, th.lit('#ffffff', '#3a4a8a'), th.lit(0.6, 0.4))], raw=True)))
    full(L, 'isles', d)
    b = bird_doc(th)
    for i, (y, dur, frac, sc) in enumerate([(210, 70, 0.2, 1.0), (236, 70, 0.23, 0.8), (150, 95, 0.7, 0.9)]):
        w = 28 * sc
        e = put(L, f'bird{i}', (-PAD - w, y, w, 14 * sc), b if i == 0 else None, src='bird0', a='drift', a2='flapy', when='day',
                v={'--dur': f'{dur}s', '--delay': f'-{dur * frac:.0f}s', '--dist': f'{(W + 2 * PAD + w) / w * 100:.0f}%', '--dur2': '0.7s', '--frac': f'{frac}'}, mob=i < 1)
        e['_px'] = -PAD - w + (W + 2 * PAD + w) * frac

    L = layer('clouds-near', 0.12)
    clouds(L, [(70, 1.15, 210, 0.08, 31), (190, 0.95, 170, 0.42, 32), (40, 1.0, 240, 0.63, 33), (150, 1.25, 190, 0.9, 34)], False)

    # --- forest line
    L = layer('forest', 0.15); d = D('forest')
    forest_row(d, -PAD, W + PAD, 588, 46, 88, '#8fd2b4', '#b4e6cc', 41, 700)
    forest_row(d, -PAD, W + PAD, 612, 54, 104, '#5fb98a', '#8ad8a8', 42, 700)
    d.add(Re(-PAD, 560, W + 2 * PAD, 110, fill=d.lin([(0, th.lit('#d8f2ff', '#283670'), 0), (1, th.lit('#d8f2ff', '#283670'), th.lit(0.35, 0.25))], raw=True)))
    full(L, 'forest', d)

    # --- painterly rolling Henesys meadow hills (soft atmospheric haze, zero harsh outlines)
    L = layer('hills', 0.21); d = D('hills')
    M_LEAF = haze_pal(LEAF, '#b4dcf2', 0.36)
    M_LEAF2 = haze_pal(LEAF2, '#b4dcf2', 0.4)
    M_MAPLE = haze_pal(MAPLE, '#c8def2', 0.36)
    M_GOLD = haze_pal(GOLD, '#cbe0f2', 0.36)
    M_BARK = haze_pal(BARK, '#9fc4de', 0.4)
    F_LEAF = haze_pal(LEAF, '#bee2e8', 0.24)
    F_LEAF2 = haze_pal(LEAF2, '#bee2e8', 0.28)
    F_MAPLE = haze_pal(MAPLE, '#d4e2f0', 0.26)
    F_BARK = haze_pal(BARK, '#a8c6d8', 0.3)

    back = [(-80, 610), (150, 578), (420, 604), (700, 572), (980, 598), (1250, 566), (1500, 592), (1680, 580)]
    d.add(P(smooth(back) + f' L1680,{H} L-80,{H}Z', fill=d.lin([(0, '#a6df80'), (1, '#7ac46c')])))
    # Distant maple & emerald trees + miniature Henesys mushroom cottage on the open sunlit ridge
    tree(d, 310, 608, 0.42, 53, M_LEAF2, M_BARK)
    tree(d, 695, 596, 0.42, 51, M_GOLD, M_BARK)
    mini_cottage(d, 1146, 598, 0.84)
    tree(d, 1216, 596, 0.46, 52, M_LEAF, M_BARK)
    tree(d, 1345, 594, 0.44, 59, M_MAPLE, M_BARK)

    front = [(-80, 700), (120, 672), (380, 690), (640, 650), (900, 676), (1160, 644), (1420, 678), (1680, 660)]
    d.add(P(smooth(front) + f' L1680,{H} L-80,{H}Z', fill=d.lin([(0, '#96db6a'), (1, '#5bb34c')])))
    d.add(P(smooth(front), fill='none', stroke=C('#ccf49e'), stroke_width=5, opacity=0.45, stroke_linecap='round'))

    # Winding sunlit village trail leading toward Henesys valley
    lp = [(700, 900), (760, 800), (840, 730), (800, 690), (760, 664)]
    rp = [(980, 900), (930, 800), (900, 730), (832, 690), (776, 664)]
    d.add(P(smooth(lp) + ' L' + smooth(rp[::-1])[1:] + 'Z', fill=d.lin([(0, '#f5e4b8'), (1, '#e1c894')])))
    for x, y in ((800, 780), (858, 742), (812, 846), (880, 820), (790, 700)):
        d.add(El(x, y, 9, 3.5, fill=C('#d0b47e'), opacity=0.58))

    # Sparkling blue meadow pond + classic arched wooden footbridge!
    d.add(El(1085, 742, 108, 27, fill=C('#478f42'), opacity=0.4),
          El(1085, 738, 102, 24, fill=d.lin([(0, th.lit('#9fe2ff', '#6c8ee0')), (1, th.lit('#47a2df', '#263e8c'))], raw=True)))
    for x, y, w in ((1042, 732, 34), (1104, 744, 42), (1134, 730, 22)):
        d.add(Re(x, y, w, 3, 1.5, fill='#ffffff', opacity=th.lit(0.65, 0.32)))
    if th.night:
        d.add(El(1085, 738, 46, 9, fill='#d6e6ff', opacity=0.2))
    for x, y in ((1024, 746), (1158, 740)):
        d.add(El(x, y, 11, 5, fill=C('#62bd58')), Ci(x + 3, y - 3, 3, fill=C('#ffa4c8')))
    bridge(d, 1022, 730, 128)

    # Framing midground trees (autumn maple + emerald oak) positioned cleanly away from foreground ledges
    tree(d, 384, 706, 0.62, 54, F_LEAF, F_BARK)
    tree(d, 742, 672, 0.44, 56, F_MAPLE, F_BARK)
    tree(d, 1246, 668, 0.64, 55, F_LEAF2, F_BARK)
    bush(d, 555, 706, 0.85, 57, F_LEAF); bush(d, 990, 692, 0.72, 58, F_LEAF2)
    r2 = random.Random(60)
    for _ in range(44):
        x = r2.uniform(-60, 1660); t = (x + 80) / 1760 * 7; i = min(6, int(t))
        y0 = front[i][1] + (front[i + 1][1] - front[i][1]) * (t - i)
        y = y0 + r2.uniform(26, 110)
        if 690 < x < 1190: continue
        if r2.random() < 0.55:
            d.add(P(f'M{x - 4:.0f},{y:.0f} q2,-7 4,-8 q1,4 2,8 q2,-7 5,-8', fill='none', stroke=C('#4a9c42'), stroke_width=1.8, opacity=0.45, stroke_linecap='round'))
        else:
            d.add(Ci(x, y, 2.8, fill=C(r2.choice(['#ffffff', '#ffe478', '#ffa8cc', '#ffb066']))), Ci(x + 6.5, y + 2.5, 2.2, fill=C(r2.choice(['#ffffff', '#ffe478']))))
    veil_c = th.lit('#e6f6ff', '#26346e')
    d.add(Re(-PAD, 470, W + 2 * PAD, 270, fill=d.lin([(0, veil_c, 0), (0.38, veil_c, th.lit(0.16, 0.12)), (1, veil_c, 0)], raw=True)))
    full(L, 'hills', d)

    # --- playfield: Henesys Mushroom Cottage, Autumn Maple Trees, Wooden Platforms, Glowing Map Portal
    L = layer('ground', 0.34)
    # Floating Maple Island (bobs) with golden-crimson maple tree & sky-mist waterfall
    IX, IY, IW = 918, 174, 192
    d = D('isle', (IX - 30, IY - 190, IW + 60, 420))
    island(d, IX, IY, IW, 112, 71)
    vine(d, IX + 24, IY + 8, 70, 72); vine(d, IX + IW - 64, IY + 6, 96, 73)
    rope(d, IX + 128, IY + 40, IY + 196)
    tree(d, IX + 118, IY - 14, 0.44, 74, MAPLE); rock(d, IX + 54, IY - 13, 15, 75)
    d.add(El(IX + IW - 16, IY - 13, 26, 7, fill=th.lit('#9fdcff', '#6f93cf'), stroke=C('#2f7fb8'), stroke_width=2.5))
    d.add(Re(IX + IW - 20, IY - 15, 16, 3, 1.5, fill='#ffffff', opacity=0.7), Re(IX + IW - 14, IY - 13, 16, 16, 4, fill=th.lit('#bfe7ff', '#6f93cf')))
    bobv = {'--dur': '7s', '--amp': '-2.6%'}
    put(L, 'fall', (IX + IW - 14, IY - 2, 16, 274), fall_doc(th), a='bob', a2='flow', cls='scn-fall', v={'--dur': '7s', '--amp': '-3.5%', '--dur2': '3.2s'})
    put(L, 'mist', (IX + IW - 58, IY + 210, 104, 74), cls='scn-mist', a='glow', v={'--dur': '4s'})
    put(L, 'isle', d.vb, d, a='bob', v=bobv)
    for i, (rx_, ry_, rr) in enumerate([(IX + 36, IY + 150, 13), (IX + 150, IY + 172, 9)]):
        dd = D(f'chip{i}', (rx_ - rr - 6, ry_ - rr * 1.4 - 6, rr * 2 + 12, rr * 1.6 + 12)); rock(dd, rx_, ry_, rr, 80 + i)
        put(L, f'chip{i}', dd.vb, dd, a='bob', v={'--dur': f'{5 + i * 1.5}s', '--amp': '-30%', '--delay': f'-{i * 2}s'})

    d = D('ground')
    # Stepping ledges & main left/right terraces
    ledge(d, 1178, 722, 108, 90, 61); ledge(d, 312, 700, 126, 110, 62)
    ledge(d, -PAD - 20, 602, 410, 210, 63); ledge(d, 1260, 640, 440, 170, 64)

    # Left margin: Giant Crimson-Gold Maple Tree trunk behind the iconic Henesys Mushroom Cottage!
    MTX = 16
    trunk(d, MTX, 604, 240, 96, 54, 15, lean=26)
    CX = 138
    mushroom_cottage(d, CX, 602)
    barrel(d, 26, 600); fence(d, 224, 600, 2)

    # Right margin: Towering Golden-Crimson Autumn Maple Tree + Henesys Streetlamp + Portal Stone Plinth!
    PX_PORTAL = 1548
    tree(d, 1652, 640, 1.02, 65, MAPLE)
    tree(d, 1586, 640, 0.72, 66, GOLD)
    lamp_post(d, 1622, 640)
    portal_base(d, PX_PORTAL, 638)
    rock(d, 1660, 638, 16, 66); bush(d, 1614, 640, 0.58, 67, LEAF2)

    # Props, ladders, wooden hunting deck, grassy floating platform, and climbable ropes
    signpost(d, 386, 698); rock(d, 1208, 720, 14, 68); bush(d, 1248, 722, 0.58, 69)
    for x, y in ((218, 600), (296, 600), (1348, 638), (1464, 638), (1598, 638), (334, 698), (1226, 720)): tuft(d, x, y)
    ladder(d, 296, 602, GY - 4)

    # Tier 1: Classic Henesys wooden timber hunting deck + Tier 2: Grassy floating platform
    PL = [(458, 558, 224), (866, 400, 204)]
    wood_platform(d, PL[0][0], PL[0][1], PL[0][2], 90, posts_to=GY)
    platform(d, PL[1][0], PL[1][1], PL[1][2], 91)
    rope(d, 570, 578, 772); rope(d, 906, 424, 768)

    # Main ground strip across the bottom
    ledge(d, -PAD - 20, GY, W + 2 * PAD + 40, 150, 70)
    rock(d, 434, GY - 2, 20, 81); rock(d, 466, GY - 2, 11, 82); rock(d, 1166, GY - 2, 17, 83)
    bush(d, 588, GY - 2, 0.78, 84); bush(d, 1086, GY - 2, 0.72, 85, LEAF2)
    for x in (36, 172, 266, 520, 672, 840, 1010, 1260, 1390, 1548): tuft(d, x, GY - 2, 1.1)
    full(L, 'ground', d)

    # Swaying fiery autumn Maple Tree canopy arching over the left Mushroom Cottage!
    d = D('canopy', (-170, -10, 520, 340))
    canopy(d, 74, 166, 232, 146, 91, MAPLE, ow=4.8)
    put(L, 'canopy', d.vb, d, a='sway', o='30% 100%', v={'--dur': '7.2s', '--rot': '0.9deg'})

    # Chimney smoke curls drifting lazily up from the mushroom cottage chimney lip!
    for i in range(3):
        put(L, f'smoke{i}', (CX + 58, 286, 20, 20), cls='scn-smoke', a='rise',
            v={'--dur': '4.8s', '--delay': f'-{i * 1.6:.1f}s'}, mob=i < 2)

    # Swinging cottage lantern (pivots cleanly at the wooden bracket tip: 48 / 200 = 24%)
    ld = lantern_doc(th, CX + 118, 456)
    put(L, 'lantern', ld.vb, ld, a='sway', o='50% 24%', v={'--dur': '3.6s', '--rot': '5deg'})

    # Iconic shimmering animated blue MapleStory Map Portal!
    pt = portal_doc(th, PX_PORTAL, 638, n=4); px_, py_, pw_, ph_ = pt.vb
    put(L, 'portal', (px_, py_, pw_ / 4, ph_), pt, a='pulse', a2='frames', o='50% 92%',
        v={'--dur': '3.2s', '--dur2': '0.85s', '--n': '4'})

    # Swaying flowers
    fl = [('fla', 54, 600, ('#ff7aa8', '#ffffff', '#ffd84a'), 1), ('flb', 1626, 638, ('#ffb054', '#ffd84a', '#ff7aa8'), 2),
          ('flc', 344, GY - 2, ('#ffffff', '#ff7aa8', '#ffd84a'), 3), ('fld', 1326, GY - 2, ('#ffd84a', '#b9a4ff', '#ffffff'), 4),
          ('fle', 782, GY - 2, ('#ff7aa8', '#ffd84a', '#ffffff'), 5)]
    for i, (n, x, y, cols, seed) in enumerate(fl):
        fd = flowers_doc(th, n, x, y, cols, seed)
        put(L, n, fd.vb, fd, a='sway', o='50% 100%', v={'--dur': f'{3 + i * 0.4:.1f}s', '--rot': '4deg', '--delay': f'-{i * 0.7:.1f}s'})

    # Characters: Cool Stoic Hero + Animated Cape beside the Portal, plus MapleStory-inspired critters!
    HX = 1400
    c = cape_doc(th, HX, 638); cx_, cy_, cw_, ch_ = c.vb
    put(L, 'herocape', (cx_, cy_, cw_ / 4, ch_), c, a='breathe', a2='frames', o='50% 100%', v={'--dur': '2.8s', '--dur2': '1.2s', '--n': '4'})
    h = hero_doc(th, HX, 638); put(L, 'hero', h.vb, h, a='breathe', o='50% 100%', v={'--dur': '2.8s'})

    # Teal-emerald slimes (hopping cleanly with squash & stretch)
    j = jelly_doc(th, 'jelly', 1290, 638, 0.86); put(L, 'jelly', j.vb, j, a='hop', o='50% 100%', v={'--dur': '2.4s'})
    x, y, w, hh = j.vb
    put(L, 'jelly2', (246 - w * 0.41, GY - 2 - hh * 0.82, w * 0.82, hh * 0.82), src='jelly', a='hop', o='50% 100%', v={'--dur': '2.9s', '--delay': '-1.1s'})
    put(L, 'jelly3', (984 - w * 0.45, PL[1][1] - 2 - hh * 0.9, w * 0.9, hh * 0.9), src='jelly', a='hop', o='50% 100%', v={'--dur': '2.6s', '--delay': '-0.4s'}, mob=False)

    # Classic Henesys Orange Mushroom on the ground + Red Toadstool on the wooden hunting deck!
    mu = mushroom_doc(th, 'mushroom', 1372, GY - 2, 1.12, orange=True); mx, my, mw, mh = mu.vb
    put(L, 'mushroom', mu.vb, mu, a='waddle', a2='step', o='50% 100%', v={'--dur': '11s', '--dist': f'{108 / mw * 100:.0f}%', '--dur2': '0.5s'})
    mu2 = mushroom_doc(th, 'toadstool', 488, PL[0][1] - 4, 0.88, orange=False); mx2, my2, mw2, mh2 = mu2.vb
    put(L, 'toadstool', mu2.vb, mu2, a='waddle', a2='step', o='50% 100%',
        v={'--dur': '10s', '--delay': '-3s', '--dist': f'{116 / mw2 * 100:.0f}%', '--dur2': '0.5s'}, mob=False)

    # Cute Blue-Shelled Snail gliding slowly across the meadow ground!
    sn = snail_doc(th, 'snail', 684, GY - 2, 1.0); sw = sn.vb[2]
    put(L, 'snail', sn.vb, sn, a='waddle', o='50% 100%', v={'--dur': '18s', '--dist': f'{140 / sw * 100:.0f}%'}, mob=False)

    # Grumpy acorn outside the mushroom cottage + sleeping mossy pebble on the lower-left grass
    ac = acorn_doc(th, 206, 600, 0.94); aw = ac.vb[2]
    put(L, 'acorn', ac.vb, ac, a='waddle', a2='step', o='50% 100%', v={'--dur': '9s', '--dist': f'{64 / aw * 100:.0f}%', '--dur2': '0.45s'})
    pb = pebble_doc(th, 108, GY - 2); put(L, 'pebble', pb.vb, pb, a='breathe', o='50% 100%', v={'--dur': '4.2s'})
    for i in range(2):
        z = zzz_doc(th, 136, GY - 66)
        put(L, f'zzz{i}', z.vb, z if i == 0 else None, src='zzz0', a='zzz', v={'--dur': '3.4s', '--delay': f'-{i * 1.7}s'})

    wd = wisp_doc(th, 0, 0)
    for i, (x, y, s) in enumerate([(356, 444, 0.88), (1268, 412, 0.92), (656, 412, 0.72)]):
        put(L, f'wisp{i}', (x - 50 * s, y - 50 * s, 100 * s, 100 * s), wd if i == 0 else None, src='wisp0', a='float', a2='glow', when='night',
            v={'--dur': f'{9 + i * 2}s', '--delay': f'-{i * 3}s', '--dur2': '3s'}, mob=i < 2)
    for i, (x, y, col) in enumerate([(262, 512, '#ffb347'), (1450, 446, '#8fd0ff'), (820, 720, '#ff9fc4')]):
        bd = butterfly_doc(th, f'bfly{i}', col)
        put(L, f'bfly{i}', (x, y, 26, 21), bd, a='flutter', a2='flap', when='day', v={'--dur': f'{12 + i * 3}s', '--delay': f'-{i * 4}s', '--dur2': '0.32s'}, mob=i < 2)

    # --- drifting particles: Autumn Maple Leaves (day) & glowing fireflies (night)
    L = layer('fx', 0.45)
    lf0 = maple_leaf_doc(th, 'leaf0', '#ff8e3c', '#cf381e', '#7c1c10')
    lf1 = maple_leaf_doc(th, 'leaf1', '#ffe066', '#f28c24', '#8f440c')
    for i in range(18):
        x, y, s = rnd.uniform(160, W + 280), rnd.uniform(-80, 380), rnd.uniform(15, 22)
        dur = rnd.uniform(13, 24)
        kind = i % 2
        doc = lf0 if i == 0 else (lf1 if i == 1 else None)
        put(L, f'leaf{i}', (x, y, s, s), doc, src=f'leaf{kind}', a='fall', a2='tumble', when='day', mob=i < 8,
            v={'--dur': f'{dur:.0f}s', '--delay': f'-{rnd.uniform(0, dur):.0f}s', '--dx': f'-{rnd.uniform(380, 720) / s * 100:.0f}%', '--dy': f'{rnd.uniform(520, 760) / s * 100:.0f}%', '--dur2': f'{rnd.uniform(2.6, 5.2):.1f}s'})
    for i in range(22):
        side = i % 3
        x = rnd.uniform(-40, 330) if side == 0 else rnd.uniform(1270, W + 40) if side == 1 else rnd.uniform(340, 1260)
        y = rnd.uniform(430, 790)
        put(L, f'fly{i}', (x, y, 7, 7), cls='scn-firefly', a='wander', a2='glow', when='night', mob=i < 9,
            v={'--dur': f'{rnd.uniform(9, 17):.0f}s', '--delay': f'-{rnd.uniform(0, 12):.0f}s', '--dur2': f'{rnd.uniform(1.8, 3.6):.1f}s',
               '--wx': f'{rnd.choice([-1, 1]) * rnd.uniform(500, 1100):.0f}%', '--wy': f'-{rnd.uniform(300, 900):.0f}%'})

    return files, layers, boxes, vbs

def composite(th, files, layers, boxes, vbs, png_dir=None):
    """Flat preview of one theme (static frame of the animated scene)."""
    sky = th.lit(('#3b8eea', '#6dc2f7', '#bce8ff', '#fff3d6'), ('#060a22', '#101948', '#252e6e', '#453c7a'))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" stop-color="{sky[0]}"/><stop offset=".38" stop-color="{sky[1]}"/><stop offset=".66" stop-color="{sky[2]}"/><stop offset=".82" stop-color="{sky[3]}"/></linearGradient>'
           f'<linearGradient id="fallgrad" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" stop-color="{th.lit("#bfe7ff", "#6f93cf")}" stop-opacity="0.9"/>'
           f'<stop offset="0.55" stop-color="{th.lit("#bfe7ff", "#6f93cf")}" stop-opacity="0.85"/>'
           f'<stop offset="1" stop-color="{th.lit("#bfe7ff", "#6f93cf")}" stop-opacity="0"/></linearGradient>'
           f'<radialGradient id="mistgrad" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{th.lit("#ffffff", "#a0beff")}" stop-opacity="{th.lit(0.8, 0.4)}"/><stop offset="1" stop-color="{th.lit("#ffffff", "#a0beff")}" stop-opacity="0"/></radialGradient>'
           f'<radialGradient id="smokegrad" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{th.lit("#fffcf5", "#bed0f5")}" stop-opacity="{th.lit(0.62, 0.3)}"/><stop offset="1" stop-color="{th.lit("#fffcf5", "#bed0f5")}" stop-opacity="0"/></radialGradient></defs>'
           f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    smoke_i = 0
    for L in layers:
        for e in L['sprites']:
            if e['when'] not in ('both', th.name): continue
            x, y, w, h = boxes[e['k']]; x = e.get('_px', x)
            if e['cls'] == 'scn-mist':
                out.append(f'<ellipse cx="{x + w / 2:.1f}" cy="{y + h / 2:.1f}" rx="{w / 2:.1f}" ry="{h / 2:.1f}" fill="url(#mistgrad)"/>')
                continue
            if e['cls'] == 'scn-smoke':
                sx, sy, sr = x + w / 2 + smoke_i * 12, y - smoke_i * 22, (w / 2) * (0.9 + smoke_i * 0.35)
                out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{sr:.1f}" fill="url(#smokegrad)"/>')
                smoke_i += 1
                continue
            if e['cls'] == 'scn-fall':
                out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="url(#fallgrad)"/>')
                for sx, sy, sh in ((2, 12, 42), (6, 70, 56), (10, 28, 48), (12, 120, 44), (4, 150, 36)):
                    out.append(f'<rect x="{x + sx:.1f}" y="{y + sy:.1f}" width="2" height="{sh}" rx="1" fill="#ffffff" opacity="{th.lit(0.75, 0.4)}"/>')
                continue
            if not e['src']: continue
            n = int(e['v'].get('--n', 1))
            fx, fy, fw, fh = vbs[e['src']]
            if png_dir:
                pw, ph = px_size(vbs[e['src']])
                inner = f'<image width="{pw}" height="{ph}" preserveAspectRatio="none" style="image-rendering:pixelated" href="file://{png_dir}/{e["src"]}.png"/>'
                view = f'0 0 {pw / n} {ph}'
            else:
                body = files[e['src']]; inner = body[body.index('>') + 1:-len('</svg>')]
                view = f'{fx} {fy} {fw / n} {fh}'
            out.append(f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="{view}" preserveAspectRatio="none">{inner}</svg>')
    return ''.join(out) + '</svg>'

def px_size(vb): return max(1, round(vb[2] * PX)), max(1, round(vb[3] * PX))

def rasterize(svg, png, vb, quant):
    """SVG -> small PNG (scaled up with crisp pixels on the page); 256 colours when Pillow is available."""
    pw, ph = px_size(vb)
    subprocess.run([RSVG, '-w', str(pw), '-h', str(ph), '-o', png, svg], check=True)
    if quant:
        from PIL import Image
        Image.open(png).convert('RGBA').quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(png, optimize=True)

RSVG = shutil.which('rsvg-convert') or '/opt/anaconda3/bin/rsvg-convert'
SOFT_GLOWS = {'stars', 'sun', 'sunrays', 'moon', 'lantern', 'wisp0', 'cloudbank', 'portal'}   # keep full colour: 256 colours would band them

def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_assets, out_manifest = os.path.join(root, 'public/assets/scene'), os.path.join(root, 'src/data/scene.json')
    comp_dir = sys.argv[sys.argv.index('--composite') + 1] if '--composite' in sys.argv else None
    try:
        import PIL  # noqa: F401
        quant = True
    except ImportError:
        quant = False
        if not VECTOR: print('note: Pillow not installed, PNGs keep full colour (larger files)')
    shutil.rmtree(out_assets, ignore_errors=True)
    manifest, ext = None, 'svg' if VECTOR else 'png'
    with tempfile.TemporaryDirectory() as tmp:
        for night in (False, True):
            th = Theme(night); files, layers, boxes, vbs = build(th)
            out_dir = os.path.join(out_assets, th.name); os.makedirs(out_dir, exist_ok=True)
            for name, svg in files.items():
                if VECTOR: open(os.path.join(out_dir, name + '.svg'), 'w').write(svg)
                else:
                    sp = os.path.join(tmp, f'{th.name}-{name}.svg'); open(sp, 'w').write(svg)
                    rasterize(sp, os.path.join(out_dir, name + '.png'), vbs[name], quant and name not in SOFT_GLOWS)
            if comp_dir:
                comp = composite(th, files, layers, boxes, vbs, None if VECTOR else out_dir)
                open(os.path.join(comp_dir, f'composite-{th.name}.svg'), 'w').write(comp)
            clean = [{'id': L['id'], 'depth': L['depth'], 'sprites': [{k: v for k, v in e.items() if not k.startswith('_')} for e in L['sprites']]} for L in layers]
            if manifest is None: manifest = clean
            else: assert manifest == clean, 'day and night layouts differ'
            size = sum(os.path.getsize(os.path.join(out_dir, f)) for f in os.listdir(out_dir))
            print(f'{th.name}: {len(files)} files, {size / 1024:.0f} KB ({ext})')
    json.dump({'w': W, 'h': H, 'pad': PAD, 'ext': ext, 'layers': manifest}, open(out_manifest, 'w'), separators=(',', ':'))
    print('sprites:', sum(len(L['sprites']) for L in manifest))

if __name__ == '__main__':
    main()
