# Liftler V1.1: eigener Mini-Holzschnitt je Gebiet, mit Wettervarianten.
# Gleiche Bildsprache wie Kopfbild B2: ruhige Flächen, gesetzte Schnitte, Morgenlicht-Palette.
#
# Aufruf (aus dem Repo-Ordner): python3 werkzeuge/drucke.py web/drucke
# Schreibt je Gebiet <id>-<wetter>-<schneelage>.svg:
#   wetter: sun, partly, cloud, snow, none (keine Prognose: heller, leerer Himmel)
#   schneelage: 3 gut, 2 mittel, 1 schlecht, 0 unbekannt (kein Schnee bekannt: brauner Boden, keine Kappen)
# Regen hat kein eigenes Bild, die Seite zeigt dann "cloud" und die Warnung "Rain possible".
import math, random, sys
from pathlib import Path

S = 150  # quadratisch

PAL = dict(papier='#f7f0e0', tinte='#1b1512', kobalt='#22408c', tief='#142a57', krapp='#7e1b28',
           gelb='#e8b52a', ocker='#f3cf86', schnee='#fbf6ee', schnee_sch='#b9c3e3', tanne='#24382f',
           holz='#6b4a3a', lav='#c7b9c9', lav_d='#8f8fb6')

WETTER = {
    'sun':    dict(baender=[(22, '#5b7bc4'), (16, '#8aa1d4'), (14, '#c9c6d6'), (16, '#efd9b0'), (82, '#f3cf86')],
                   schnitt='#fbecc7', sonne=True, wolke=False, flocken=False),
    'partly': dict(baender=[(24, '#6f85bf'), (18, '#9aa7cf'), (18, '#cfc8d4'), (90, '#ead7b4')],
                   schnitt='#f6ead2', sonne=True, wolke=True, flocken=False),
    'cloud':  dict(baender=[(26, '#7d8196'), (22, '#9a9cad'), (20, '#b4b3bf'), (82, '#c9c6cc')],
                   schnitt='#d9d6dc', sonne=False, wolke=True, flocken=False),
    'snow':   dict(baender=[(30, '#1d2b55'), (24, '#263a6e'), (96, '#34508a')],
                   schnitt='#4a67a3', sonne=False, wolke=False, flocken=True),
    'none':   dict(baender=[(150, '#e4dccb')], schnitt='#efe6d2', sonne=False, wolke=False, flocken=False),
}

def P(pts): return ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)

class B:
    def __init__(s, seed): s.R = random.Random(seed); s.o = []
    def poly(s, pts, f, op=1): s.o.append(f'<polygon points="{P(pts)}" fill="{f}"' + (f' opacity="{op}"' if op != 1 else '') + '/>')
    def raw(s, t): s.o.append(t)
    def cut(s, x, y, a, L, w, col, op=1):
        dx, dy = math.cos(a), math.sin(a); nx, ny = -dy, dx
        s.poly([(x, y), (x+dx*L*.45+nx*w, y+dy*L*.45+ny*w), (x+dx*L, y+dy*L), (x+dx*L*.55-nx*w*.5, y+dy*L*.55-ny*w*.5)], col, op)

def himmel(b, w, sonne_xy=(112, 30)):
    y = 0
    for h, c in w['baender']:
        b.poly([(-2, y-1), (S+2, y-1), (S+2, y+h+1), (-2, y+h+1)], c); y += h
    y = 0
    for h, c in w['baender'][:-1]:
        y += h; x = b.R.uniform(-15, 5)
        while x < S:
            L = b.R.uniform(14, 30); b.cut(x, y + b.R.uniform(-1, 1), 0, L, .8, w['schnitt'], .9); x += L + b.R.uniform(8, 20)
    if w['sonne']:
        sx, sy = sonne_xy
        for r in range(17, 44, 5):
            a = b.R.uniform(0, .8)
            while a < 2*math.pi:
                seg = b.R.uniform(.4, 1.0)
                if b.R.random() < .75:
                    x0, y0 = sx + r*math.cos(a), sy + r*math.sin(a); x1, y1 = sx + r*math.cos(a+seg), sy + r*math.sin(a+seg)
                    b.raw(f'<path d="M{x0:.1f},{y0:.1f} A{r},{r} 0 0,1 {x1:.1f},{y1:.1f}" fill="none" stroke="#fbecc7" stroke-width="1.2" stroke-linecap="round" opacity="{max(.3, 1-(r-12)/40):.2f}"/>')
                a += seg + b.R.uniform(.15, .4)
        b.raw(f'<circle cx="{sx}" cy="{sy}" r="12" fill="#fbecc7"/><circle cx="{sx}" cy="{sy}" r="10" fill="{PAL["gelb"]}"/>'
              f'<circle cx="{sx}" cy="{sy}" r="5.5" fill="none" stroke="#f6e3a2" stroke-width="1"/>')
    if w['wolke']:
        dunkel = w['sonne'] is False
        for cy, x0, x1, c in ((38, 58, 140, '#7d8196' if dunkel else '#9aa0b8'), (24, -5, 70, '#8e90a4' if dunkel else '#b3b4c8')):
            pts = [(x0, cy)]; x = x0
            while x < x1: x += b.R.uniform(8, 14); pts.append((x, cy - b.R.uniform(3, 9)))
            x = x1
            while x > x0: pts.append((x, cy + b.R.uniform(3, 6))); x -= b.R.uniform(8, 14)
            b.poly(pts, c)
            for i in range(3): b.cut(b.R.uniform(x0+6, x1-20), cy + b.R.uniform(-2, 2), 0, b.R.uniform(10, 20), .7, '#e4e2ea', .8)

def flocken(b):
    for i in range(46):
        x, y = b.R.uniform(2, S-2), b.R.uniform(2, S-4)
        r = b.R.choice([1.1, 1.4, 1.8])
        b.raw(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#f4f6f2" opacity="{b.R.uniform(.7, 1):.2f}"/>')

def berg(b, gipfel, base, licht, schatten, schnee, schnee_sch, lvl, links_schatten=True, schnitte=True):
    """gipfel: Liste von Punkten der Silhouette (links nach rechts), Gipfel = lokale Minima in y."""
    pts = [(gipfel[0][0], base)] + gipfel + [(gipfel[-1][0], base)]
    b.poly(pts, licht)
    for i in range(1, len(gipfel)-1):
        (xa, ya), (xp, yp), (xc, yc) = gipfel[i-1], gipfel[i], gipfel[i+1]
        if yp < ya and yp < yc:
            fuss = (xp - (xp-xa)*.12 + (base-yp)*.06, base)
            b.poly([(xp, yp), (xa, ya), fuss], schatten)
            # Schneekappe je nach Schneelage
            tiefe = {3: 52, 2: 26, 1: 8}.get(lvl, 0)
            t = min(.92, tiefe / max(1, min(ya, yc) - yp)) if tiefe else 0
            if t:
                hl, hr = (ya-yp)*t, (yc-yp)*t
                xl, xr = xp + (xa-xp)*t, xp + (xc-xp)*t
                cap = [(xp, yp), (xr, yp+hr)]
                n = 5
                for k in range(1, n):
                    q = k/n; xx = xr + (xl-xr)*q; yy = yp + (hr + (hl-hr)*q) + (4 if k % 2 else -3)
                    cap.append((xx, yy))
                cap.append((xl, yp+hl))
                b.poly(cap, schnee)
                b.poly([(xp, yp), (xl, yp+hl), (xp - (xp-fuss[0])*t*1.2, yp + (base-yp)*t*1.1)], schnee_sch)
            if schnitte:
                ang = math.atan2(base-yp, xa-xp)
                for k in range(4):
                    sx = xp - 2 - k*2.6; sy = yp + 8 + k*5
                    if sy < base-4: b.cut(sx, sy, ang, b.R.uniform(8, 16), .6, '#9aa7d6', .8)

def boden(b, y0, lvl):
    if lvl >= 2 or lvl == 0:
        col = PAL['schnee'] if lvl >= 2 else '#9a8a6a'
    else:
        col = '#a08f74'
    pts = [(-2, y0)]; x = -2
    while x < S+2: x += b.R.uniform(18, 34); pts.append((x, y0 + b.R.uniform(-3, 3)))
    pts += [(S+2, S+2), (-2, S+2)]
    b.poly(pts, col)
    if lvl == 2:
        b.poly([(-2, S-14), (40, S-22), (70, S-12), (52, S+2), (-2, S+2)], '#a08f74')
        b.poly([(96, S-8), (130, S-18), (S+2, S-14), (S+2, S+2), (90, S+2)], '#a08f74')
    if lvl >= 2:
        b.poly([(-2, y0+6), (60, y0+2), (100, S+2), (-2, S+2)], PAL['schnee_sch'], .45)
        for k in range(7): b.cut(b.R.uniform(-5, S-20), b.R.uniform(y0+6, S-3), b.R.uniform(-.06, .04), b.R.uniform(12, 26), .7, '#9fb0d6', .9)
    else:
        for k in range(6): b.cut(b.R.uniform(-5, S-20), b.R.uniform(y0+6, S-3), 0, b.R.uniform(10, 22), .7, '#7c6a52', .9)

def tanne(b, cx, base, h, w, schnee=False):
    pts = [(cx, base-h)]; n = 5
    for i in range(1, n+1):
        yy = base-h+h*i/n; ww = w*i/n; pts += [(cx+ww, yy), (cx+ww*.4, yy-h/n*.3)]
    pts += [(cx+1.2, base), (cx-1.2, base)]
    for i in range(n, 0, -1):
        yy = base-h+h*i/n; ww = w*i/n; pts += [(cx-ww*.4, yy-h/n*.3), (cx-ww, yy)]
    b.poly(pts, PAL['tanne'])
    if schnee:
        for i in range(1, n):
            yy = base-h+h*i/n; ww = w*i/n
            b.poly([(cx+ww*.1, yy-h/n*.5), (cx+ww*.9, yy-.5), (cx+ww*.35, yy-h/n*.2)], PAL['schnee'])

def kirche(b, x, y, s, turm='spitz', dach_schnee=True):
    """Kleine Kirche: Schiff + Turm. turm: spitz | zwiebel"""
    b.poly([(x, y), (x+16*s, y), (x+16*s, y-8*s), (x, y-8*s)], PAL['papier'])
    b.poly([(x-1.5*s, y-7.5*s), (x+7*s, y-13*s), (x+17.5*s, y-7.5*s)], PAL['krapp'])
    if dach_schnee: b.poly([(x-1.5*s, y-7.5*s), (x+7*s, y-13*s), (x+17.5*s, y-7.5*s), (x+7*s, y-11.5*s)], PAL['schnee'])
    tx = x + 16*s
    b.poly([(tx, y), (tx+5*s, y), (tx+5*s, y-18*s), (tx, y-18*s)], PAL['papier'])
    b.raw(f'<rect x="{tx+1.6*s:.1f}" y="{y-15*s:.1f}" width="{1.8*s:.1f}" height="{3*s:.1f}" fill="{PAL["tinte"]}"/>')
    if turm == 'spitz':
        b.poly([(tx-.6*s, y-18*s), (tx+2.5*s, y-30*s), (tx+5.6*s, y-18*s)], PAL['krapp'])
    else:
        cx = tx + 2.5*s
        b.raw(f'<path d="M{tx-.4*s:.1f},{y-18*s:.1f} C{tx-1.6*s:.1f},{y-21*s:.1f} {cx-1*s:.1f},{y-23*s:.1f} {cx:.1f},{y-27*s:.1f} '
              f'C{cx+1*s:.1f},{y-23*s:.1f} {tx+6.6*s:.1f},{y-21*s:.1f} {tx+5.4*s:.1f},{y-18*s:.1f} Z" fill="{PAL["krapp"]}"/>')
        b.poly([(cx-.4*s, y-27*s), (cx, y-31*s), (cx+.4*s, y-27*s)], PAL['krapp'])
    b.raw(f'<rect x="{x+3*s:.1f}" y="{y-5*s:.1f}" width="{2*s:.1f}" height="{2.6*s:.1f}" fill="{PAL["gelb"]}"/>'
          f'<rect x="{x+9*s:.1f}" y="{y-5*s:.1f}" width="{2*s:.1f}" height="{2.6*s:.1f}" fill="{PAL["gelb"]}"/>')

def gondel(b, x0, y0, x1, y1, t):
    b.raw(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{PAL["tinte"]}" stroke-width="1"/>')
    cx, cy = x0 + (x1-x0)*t, y0 + (y1-y0)*t
    b.raw(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx:.1f}" y2="{cy+6:.1f}" stroke="{PAL["tinte"]}" stroke-width="1"/>')
    b.raw(f'<rect x="{cx-5:.1f}" y="{cy+6:.1f}" width="10" height="8" rx="1.5" fill="{PAL["krapp"]}"/>'
          f'<rect x="{cx-3.5:.1f}" y="{cy+7.5:.1f}" width="7" height="3" fill="#f6e3a2"/>')

# ---------- Zusatzformen ----------
def huegel(b, pts, col):
    d = f'M{pts[0][0]},{pts[0][1]} '
    for i in range(1, len(pts)):
        (x0, y0), (x1, y1) = pts[i-1], pts[i]
        d += f'Q{(x0+x1)/2:.1f},{min(y0, y1) - 6:.1f} {x1},{y1} '
    d += f'L{S+2},{S+2} L-2,{S+2} Z'
    b.raw(f'<path d="{d}" fill="{col}"/>')

def wald(b, y, n, h, w, x0=-4, x1=S+4, schnee=False):
    xs = [x0 + (x1-x0)*i/(n-1) + b.R.uniform(-3, 3) for i in range(n)]
    for x in xs: tanne(b, x, y + b.R.uniform(-2, 2), h*b.R.uniform(.8, 1.15), w, schnee)

def haus(b, x, y, s, dach=None, schnee=True):
    b.poly([(x, y), (x+12*s, y), (x+12*s, y-8*s), (x, y-8*s)], '#8a5a3c')
    b.poly([(x-2*s, y-7*s), (x+6*s, y-14*s), (x+14*s, y-7*s)], dach or PAL['krapp'])
    if schnee: b.poly([(x-2*s, y-7*s), (x+6*s, y-14*s), (x+14*s, y-7*s), (x+6*s, y-11*s)], PAL['schnee'])
    b.raw(f'<rect x="{x+3*s:.1f}" y="{y-5*s:.1f}" width="{2.4*s:.1f}" height="{2.4*s:.1f}" fill="{PAL["gelb"]}"/>')

def fluss(b, col='#5b7bc4'):
    b.raw(f'<path d="M58,{S+2} C70,138 40,130 62,122 C80,116 96,118 104,110 L110,110 C102,121 88,122 72,128 C56,134 84,142 76,{S+2} Z" fill="{col}"/>')
    for k in range(3): b.cut(60 + k*12, 132 - k*7, -.4, 9, .6, '#c9d6ee', .9)

ROCK = '#a99cb3'

# ---------- Gebiete: jeweils eigener Bildaufbau ----------
def warth(b, lvl):
    # Breiter, wuchtiger Widderstein als Felsklotz, davor Dorf mit Kirche auf der Terrasse
    berg(b, [(-2, 76), (18, 66), (34, 34), (48, 40), (60, 28), (74, 36), (90, 64), (116, 72), (152, 62)], 104,
         ROCK, '#4a5a94', PAL['schnee'], PAL['schnee_sch'], lvl)
    boden(b, 100, lvl)
    huegel(b, [(-2, 118), (40, 112), (90, 116), (152, 108)], PAL['schnee'] if lvl >= 2 else '#a08f74')
    kirche(b, 96, 114, 1.0, 'spitz', lvl >= 2)
    haus(b, 64, 118, .8, schnee=lvl >= 2); haus(b, 124, 116, .7, schnee=lvl >= 2)
    wald(b, 152, 3, 34, 8, -2, 40, lvl >= 2)

def damuels(b, lvl):
    # Sanfte Walser-Hügel, viel Weiß, Mittagsspitze klein dahinter, Kirche auf der Kuppe
    berg(b, [(40, 92), (70, 64), (86, 36), (100, 62), (128, 74), (152, 70)], 100,
         ROCK, '#3a5cb0', PAL['schnee'], PAL['schnee_sch'], lvl)
    weiss = PAL['schnee'] if lvl >= 2 else '#a08f74'
    huegel(b, [(-2, 86), (34, 78), (70, 98), (110, 92), (152, 100)], '#e9e4ef' if lvl >= 2 else '#968670')
    huegel(b, [(-2, 112), (46, 98), (88, 114), (152, 104)], weiss)
    boden(b, 132, lvl)
    kirche(b, 30, 101, .95, 'spitz', lvl >= 2)
    haus(b, 96, 122, .8, schnee=lvl >= 2); haus(b, 118, 116, .7, schnee=lvl >= 2)

def silvretta(b, lvl):
    # Hochalpin: großer Gletscherberg von unten, weite Schneefelder, Gondel groß im Vordergrund
    berg(b, [(-2, 60), (30, 18), (52, 40), (70, 28), (98, 58), (126, 44), (152, 50)], 108,
         {3: '#b9c3e3', 2: '#b3b0cf', 1: ROCK}.get(lvl, ROCK), '#22408c', PAL['schnee'], PAL['schnee_sch'], lvl)
    boden(b, 104, lvl)
    if lvl == 2:  # mittlere Lage: Boden schon deutlich aper
        b.poly([(-2, 112), (30, 108), (64, 116), (58, 128), (20, 126), (-2, 130)], '#a08f74')
        b.poly([(70, 134), (110, 120), (152, 124), (152, 140), (96, 146)], '#a08f74')
    gondel(b, -2, 96, 152, 38, .565)
    b.raw(f'<line x1="22" y1="150" x2="26" y2="88" stroke="{PAL["tinte"]}" stroke-width="2"/>'
          f'<line x1="16" y1="90" x2="34" y2="86" stroke="{PAL["tinte"]}" stroke-width="2"/>')

def golm(b, lvl):
    # Zimba frei über dunklen Waldbändern des Montafon, Blick übers Tal
    berg(b, [(30, 100), (52, 64), (74, 14), (100, 70), (120, 92)], 104,
         ROCK, '#3a5cb0', PAL['schnee'], PAL['schnee_sch'], lvl)
    berg(b, [(-2, 82), (20, 70), (40, 86)], 104, '#bfb3c9', '#6f7db6', PAL['schnee'], PAL['schnee_sch'], lvl, schnitte=False)
    berg(b, [(110, 90), (132, 68), (152, 80)], 104, '#bfb3c9', '#6f7db6', PAL['schnee'], PAL['schnee_sch'], lvl, schnitte=False)
    boden(b, 100, lvl)
    wald(b, 116, 8, 16, 4.5, -4, S+4, lvl >= 2)
    wald(b, 134, 6, 24, 6, -6, S+6, lvl >= 2)
    wald(b, 154, 4, 36, 9, -8, S+8, lvl >= 2)

def lech(b, lvl):
    # Omeshorn, Tal mit der Lech, Ort mit Zwiebelturm am Ufer
    berg(b, [(-2, 70), (26, 50), (44, 58), (70, 20), (86, 44), (108, 50), (130, 36), (152, 54)], 100,
         ROCK, '#3a5cb0', PAL['schnee'], PAL['schnee_sch'], lvl)
    boden(b, 98, lvl)
    fluss(b)
    kirche(b, 112, 128, 1.1, 'zwiebel', lvl >= 2)
    haus(b, 20, 120, .8, schnee=lvl >= 2); haus(b, 34, 128, .75, schnee=lvl >= 2); haus(b, 132, 140, .7, schnee=lvl >= 2)

GEBIETE = [('warth-schroecken', 'Warth', warth, 3), ('damuels-mellau-faschina', 'Damüls', damuels, 5),
           ('silvretta-montafon', 'Silvretta', silvretta, 7), ('golm', 'Golm', golm, 11), ('lech-zuers', 'Lech', lech, 13)]

def render(fn, seed, wx, lvl, sonne_xy=(112, 30)):
    b = B(seed * 10 + len(wx))
    himmel(b, WETTER[wx], sonne_xy)
    fn(b, lvl)
    if WETTER[wx]['flocken']: flocken(b)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}">'
            f'<defs><filter id="r" x="-1%" y="-1%" width="102%" height="102%"><feTurbulence type="fractalNoise" baseFrequency="1.2" numOctaves="2" seed="5"/>'
            f'<feDisplacementMap in="SourceGraphic" scale="1.1"/></filter>'
            f'<filter id="k"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3"/><feColorMatrix values="0 0 0 0 .12  0 0 0 0 .09  0 0 0 0 .07  0 0 0 .32 -.08"/></filter>'
            f'<clipPath id="c"><rect width="{S}" height="{S}"/></clipPath></defs>'
            f'<g clip-path="url(#c)"><g filter="url(#r)">' + '\n'.join(b.o) + f'</g><rect width="{S}" height="{S}" filter="url(#k)" opacity=".3"/></g></svg>')

SONNE = {'warth-schroecken': (122, 26), 'damuels-mellau-faschina': (36, 30), 'silvretta-montafon': (124, 22),
         'golm': (34, 28), 'lech-zuers': (118, 24)}

if __name__ == '__main__':
    ziel = Path(sys.argv[1])
    ziel.mkdir(parents=True, exist_ok=True)
    n = 0
    for gid, name, fn, seed in GEBIETE:
        for wx in WETTER:
            for lvl in (3, 2, 1, 0):
                (ziel / f'{gid}-{wx}-{lvl}.svg').write_text(render(fn, seed, wx, lvl, SONNE[gid]), encoding='utf-8')
                n += 1
    print(f'{n} Drucke in {ziel}')
