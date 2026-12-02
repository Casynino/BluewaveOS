"""BlueWave's sign-in scene, rendered as a looping film.

Nino, 2 Dec 2026, holding up his ZELab sign-in page: the scene should be
designed, modelled and more colourful, and it should show what the business
does. Then, 2 Dec 2026: "I don't see the Dar warehouse or the China
warehouse… the camera far a bit, and moving, showing the activities." So this
is BlueWave's whole route at night, in 3D, by the same small renderer ZELab
uses (r3d.py): on the left shore China — the BlueWave Foshan warehouse with
its sign and the Chinese flag, lorries at its bays, the forklift and people
loading, a yard of colourful boxes, cranes loading a ship, the city's towers
behind; across the water Tanzania — the BlueWave Dar es Salaam warehouse with
the Tanzanian flag, cranes unloading, customers carrying their cargo out to
their lorries and bodas, palms and the low city. Ships sail the water between.

    python3 scripts/scene/world.py --preview landscape     one frame, to look at
    python3 scripts/scene/world.py --preview portrait
    python3 scripts/scene/world.py --loop landscape        the full loop as MP4 + poster (all cores, minutes)
    python3 scripts/scene/world.py --loop portrait

Writes into public/scene/:
    landscape.webp, landscape-poster.webp     computers (1600 x 900)
    portrait.webp, portrait-poster.webp       phones (840 x 1680)

Everything periodic divides the loop exactly, so it joins without a seam.

The camera stands at the mouth of the water and looks up it: China is on the
left (x < 0), Tanzania on the right (x > 0), the sea runs away to the horizon
(+Z), Y is up; a lorry is ~420 long. The cameras move (CAMS are functions of
loop time), and every motion is periodic, so the film joins without a seam.
"""

import math, os, sys, argparse, time, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r3d

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
PUB = os.path.join(ROOT, "public")
OUT = os.path.join(PUB, "scene")
os.makedirs(OUT, exist_ok=True)

FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
font = lambda size: ImageFont.truetype(FONT, size)


# ── materials: top face, side faces, end faces ──────────────────────────────
def M(top, side, end): return (top, side, end)
def tone(c, k): return tuple(max(0, min(255, int(v * k))) for v in c)
def mat(c): return M(c, tone(c, 0.76), tone(c, 0.88))

GROUND = M((30, 40, 54), (22, 30, 42), (26, 35, 48))
GRASS = M((26, 52, 50), (18, 38, 36), (22, 45, 42))
WATER = M((12, 36, 70), (9, 27, 54), (11, 32, 62))
TARMAC = M((46, 54, 66), (34, 40, 50), (40, 47, 58))
APRON = M((62, 70, 82), (46, 52, 62), (54, 61, 72))
QUAY = M((118, 126, 138), (84, 92, 104), (100, 108, 120))
LINE = M((236, 196, 80), (190, 150, 50), (212, 172, 64))
WALL = M((230, 236, 242), (186, 196, 208), (208, 216, 226))
ROOF = M((56, 124, 214), (32, 86, 168), (44, 104, 190))
NAVY = M((18, 44, 84), (11, 30, 60), (14, 37, 72))
CORAL = mat((214, 60, 80))
WHITE = M((246, 248, 250), (212, 218, 226), (230, 235, 240))
STEEL = M((100, 110, 124), (66, 74, 86), (82, 90, 102))
DARK = M((14, 20, 30), (10, 14, 22), (12, 17, 26))
GLASS = M((40, 70, 108), (26, 48, 78), (32, 58, 92))
TYRE = M((16, 18, 22), (10, 12, 14), (13, 15, 18))
LAMP = M((255, 242, 214), (255, 242, 214), (255, 242, 214))
SKIN = M((124, 84, 60), (96, 64, 46), (110, 74, 54))
CARD = M((214, 176, 128), (176, 140, 96), (196, 158, 112))
HIVIS = mat((248, 196, 40))
ORANGEVEST = mat((244, 122, 40))
LEAF = M((34, 86, 72), (22, 60, 50), (28, 72, 60))
TRUNK = M((58, 44, 36), (40, 30, 24), (48, 36, 30))
HOUSE = M((128, 136, 150), (96, 104, 118), (112, 120, 134))
FORK = mat((244, 186, 44))

# The containers: BlueWave's own in navy with the mark, and the rest of the
# yard in the colours of every line that calls at the port.
PALETTE = [(214, 60, 80), (52, 170, 214), (240, 184, 56), (46, 150, 96), (232, 120, 48),
           (236, 240, 244), (52, 104, 196), (150, 44, 52), (38, 148, 150), (124, 92, 196)]
BW_NAVY = (16, 52, 104)

def f(m, **over):
    top, side, end = m
    d = {"top": top, "right": side, "left": side, "front": end, "back": end}
    d.update(over)
    return d


def flat(W, D, m, pos, yaw=0, y0=0, layer=0):
    """A surface, not a box: only the top face, no sheen."""
    return r3d.box_quads(W, 1, D, {"top": m[0]}, pos=pos, yaw=yaw, y0=y0, layer=layer, sheen=0.0)


# ── the brand, as textures ──────────────────────────────────────────────────
def load(name): return Image.open(os.path.join(PUB, "brand", name)).convert("RGBA")
MARK = load("bluewave-mark.png")              # for a light ground
MARK_LIGHT = load("bluewave-mark-light.png")  # for a dark ground
WORD = load("bluewave-wordmark.png")
WORD_LIGHT = load("bluewave-wordmark-light.png")
LOGO_LIGHT = load("bluewave-logo-light.png")


def fit(im, w, h):
    s = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def panel_container(base, brand=False, w=480, h=124):
    """A container's long side: the colour, the corrugation, and on BlueWave's
    own boxes the mark and the name."""
    im = Image.new("RGBA", (w, h), base + (255,))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 12):
        d.rectangle([x, 0, x + 3, h], fill=(0, 0, 0, 42))
    d.rectangle([0, 0, w, 4], fill=(0, 0, 0, 70))
    d.rectangle([0, h - 6, w, h], fill=(0, 0, 0, 70))
    if brand:
        m = fit(MARK_LIGHT, int(w * 0.22), int(h * 0.66))
        im.alpha_composite(m, (int(w * 0.05), (h - m.height) // 2))
        wm = fit(WORD_LIGHT, int(w * 0.62), int(h * 0.26))
        im.alpha_composite(wm, (int(w * 0.31), (h - wm.height) // 2))
    return im


def panel_doors(base, w=124, h=124):
    """A container's end: two doors and their locking bars."""
    im = Image.new("RGBA", (w, h), tone(base, 0.86) + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle([w // 2 - 1, 0, w // 2 + 1, h], fill=(0, 0, 0, 90))
    for x in (int(w * 0.18), int(w * 0.36), int(w * 0.64), int(w * 0.82)):
        d.rectangle([x - 2, 6, x + 2, h - 6], fill=(0, 0, 0, 70))
    d.rectangle([0, 0, w, 5], fill=(0, 0, 0, 80))
    return im


_CONT = {}
def cont_tex(base, brand=False, length=240):
    key = (base, brand, length)
    if key not in _CONT:
        side = panel_container(base, brand, w=480 if length >= 200 else 240)
        doors = panel_doors(base)
        _CONT[key] = {"top": tone(base, 1.02), "front": side, "back": side, "left": doors, "right": doors}
    return _CONT[key]


def panel_lorry(w=560, h=340):
    """The long side of a BlueWave lorry: white, a navy band, the mark, the name."""
    im = Image.new("RGBA", (w, h), (246, 248, 250, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, int(h * 0.70), w, int(h * 0.80)], fill=(16, 52, 104, 255))
    d.rectangle([0, int(h * 0.80), w, int(h * 0.84)], fill=(214, 60, 80, 255))
    m = fit(MARK, int(w * 0.30), int(h * 0.48))
    im.alpha_composite(m, (int(w * 0.05), int(h * 0.12)))
    wm = fit(WORD, int(w * 0.56), int(h * 0.16))
    im.alpha_composite(wm, (int(w * 0.39), int(h * 0.30)))
    return im


def panel_sign(w=720, h=230):
    """The warehouse's sign: the logo, lit, on a navy board."""
    im = Image.new("RGBA", (w, h), (10, 30, 62, 255))
    lg = fit(LOGO_LIGHT, int(w * 0.92), int(h * 0.88))
    im.alpha_composite(lg, ((w - lg.width) // 2, (h - lg.height) // 2))
    return im


def panel_wall(w=1100, h=250, bays=4):
    """The warehouse's front: white cladding, a blue band under the eaves."""
    im = Image.new("RGBA", (w, h), (230, 236, 242, 255))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 22):
        d.line([(x, 0), (x, h)], fill=(196, 206, 218, 255), width=2)
    d.rectangle([0, 0, w, int(h * 0.12)], fill=(44, 104, 190, 255))
    return im


def panel_roof(w=1100, h=460):
    im = Image.new("RGBA", (w, h), (56, 124, 214, 255))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 40):
        d.line([(x, 0), (x, h)], fill=(46, 108, 196, 255), width=6)
    for k in range(1, 4):
        y = int(h * k / 4)
        d.rectangle([60, y - 10, w - 60, y + 10], fill=(150, 196, 240, 255))   # skylights
    return im


def disc(spin, r=64):
    """A wheel seen from the side: tyre, rim, and a hub mark that turns."""
    im = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=(18, 20, 24, 255))
    d.ellipse([r * 0.42, r * 0.42, r * 1.58, r * 1.58], fill=(150, 156, 166, 255))
    d.ellipse([r * 0.8, r * 0.8, r * 1.2, r * 1.2], fill=(60, 66, 76, 255))
    for k in range(5):
        a = spin + k * 2 * math.pi / 5
        x, y = r + math.cos(a) * r * 0.42, r + math.sin(a) * r * 0.42
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(60, 66, 76, 255))
    return im


def carton_tex():
    """A carton with the mark on its side: the goods themselves."""
    im = Image.new("RGBA", (120, 90), (214, 176, 128, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 40, 120, 50], fill=(190, 150, 104, 255))           # the tape
    m = fit(MARK, 54, 36)
    im.alpha_composite(m, (8, 50))
    return im


LORRY_SIDE = panel_lorry()
SIGN = panel_sign()
WALL_TEX = panel_wall()
ROOF_TEX = panel_roof()
CARTON_SIDE = carton_tex()
CARTON = f(CARD, front=CARTON_SIDE, back=CARTON_SIDE)


# ── the pieces ──────────────────────────────────────────────────────────────
def yaw_about(local, yaw):
    """box_quads rotates each box about its own pos; a vehicle is many boxes,
    so place parts relative to a heading."""
    a = math.radians(yaw)
    x, y, z = local
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def part(W, H, D, m, pos, yaw, local, y0=0, layer=0, tex=None):
    lx, ly, lz = local
    off = yaw_about((lx, 0, lz), yaw)
    return r3d.box_quads(W, H, D, tex or f(m), pos=(pos[0] + off[0], 0, pos[2] + off[2]), yaw=yaw,
                         y0=y0 + ly + pos[1], layer=layer)


def wheel(pos, yaw, local, r, spin, width=26, layer=0):
    d = disc(spin)
    return part(width, 2 * r, 2 * r, TYRE, pos, yaw, local, layer=layer, tex=f(TYRE, front=d, back=d))


def lamp_box(W, H, D, pos, yaw, local, layer=0):
    q = part(W, H, D, LAMP, pos, yaw, local, layer=layer)
    for quad in q: quad.shade = 1.2
    return q


def container(pos, yaw, base, brand=False, length=240, y0=0, layer=0):
    return r3d.box_quads(length, 62, 62, cont_tex(base, brand, length), pos=pos, yaw=yaw, y0=y0, layer=layer)


def lorry(pos, yaw, spin, lit=True, layer=0):
    """A BlueWave box lorry. It drives along +X in its own frame: nose at +X."""
    q = []
    q += part(420, 18, 112, STEEL, pos, yaw, (0, 26, 0), layer=layer)
    q += part(264, 160, 128, WHITE, pos, yaw, (-68, 44, 0), layer=layer, tex=f(WHITE, front=LORRY_SIDE, back=LORRY_SIDE))
    q += part(112, 112, 124, mat((44, 104, 190)), pos, yaw, (132, 44, 0), layer=layer)
    q += part(8, 48, 112, GLASS, pos, yaw, (188, 96, 0), layer=layer)
    q += part(80, 40, 128, GLASS, pos, yaw, (128, 100, 0), layer=layer)
    for dx in (-156, -68, 144):
        for dz in (-62, 62):
            q += wheel(pos, yaw, (dx, 0, dz), 30, spin, layer=layer)
    if lit:
        for dz in (-40, 40):
            q += lamp_box(6, 14, 20, pos, yaw, (192, 56, dz), layer=layer)
    return q


def box_truck(pos, yaw, spin, base, brand, layer=0):
    """A tractor pulling a 40-foot box on a skeletal trailer."""
    q = []
    q += part(400, 14, 90, STEEL, pos, yaw, (-60, 34, 0), layer=layer)                    # trailer
    q += part(240, 62, 62, None, pos, yaw, (-60, 48, 0), layer=layer, tex=cont_tex(base, brand))
    q += part(120, 104, 120, mat((52, 104, 196)) if not brand else NAVY, pos, yaw, (190, 40, 0), layer=layer)
    q += part(8, 40, 108, GLASS, pos, yaw, (250, 92, 0), layer=layer)
    for dx in (-200, -140, 200):
        for dz in (-50, 50):
            q += wheel(pos, yaw, (dx, 0, dz), 26, spin, width=22, layer=layer)
    for dz in (-36, 36):
        q += lamp_box(6, 12, 18, pos, yaw, (252, 50, dz), layer=layer)
    return q


def worker(pos, yaw, phase, layer=0, vest=HIVIS, carrying=True):
    """Walking: legs swing with the phase, a carton held in front."""
    sw = math.sin(phase * 2 * math.pi) * 14
    q = []
    q += part(20, 62, 22, DARK, pos, yaw, (sw, 0, -16), layer=layer)
    q += part(20, 62, 22, DARK, pos, yaw, (-sw, 0, 16), layer=layer)
    q += part(46, 66, 44, vest, pos, yaw, (0, 62, 0), layer=layer)
    q += part(28, 28, 28, SKIN, pos, yaw, (0, 128, 0), layer=layer)
    q += part(30, 10, 30, vest, pos, yaw, (0, 156, 0), layer=layer)                      # hard hat
    if carrying:
        q += part(62, 46, 50, CARD, pos, yaw, (42, 72, 0), layer=layer, tex=CARTON)
        q += part(16, 16, 52, SKIN, pos, yaw, (22, 92, 0), layer=layer)
    return q


def forklift(pos, yaw, lift, layer=0):
    q = []
    q += part(118, 74, 84, FORK, pos, yaw, (0, 22, 0), layer=layer)
    q += part(64, 46, 76, DARK, pos, yaw, (-26, 96, 0), layer=layer)
    for dx in (-52, 36):
        for dz in (-38, 38):
            q += part(10, 110, 10, STEEL, pos, yaw, (dx, 96, dz), layer=layer)
    q += part(110, 10, 92, STEEL, pos, yaw, (-8, 206, 0), layer=layer)
    for dz in (-30, 30):
        q += part(12, 150, 12, STEEL, pos, yaw, (66, 22, dz), layer=layer)
    q += part(66, 10, 86, STEEL, pos, yaw, (96, 74 + lift, 0), layer=layer)
    q += part(96, 46, 96, CARD, pos, yaw, (100, 84 + lift, 0), layer=layer, tex=CARTON)
    q += part(96, 46, 96, CARD, pos, yaw, (100, 131 + lift, 0), layer=layer, tex=CARTON)
    for dx in (-44, 52):
        for dz in (-44, 44):
            q += part(42, 42, 20, TYRE, pos, yaw, (dx, 0, dz), layer=layer)
    q += part(40, 54, 30, HIVIS, pos, yaw, (-4, 96, 0), layer=layer)
    q += part(26, 26, 26, SKIN, pos, yaw, (-4, 150, 0), layer=layer)
    return q


def pallet(pos, n, layer=0):
    q = r3d.box_quads(104, 12, 104, f(STEEL), pos=pos, y0=8, layer=layer)
    for lvl in range(n):
        q += r3d.box_quads(96, 46, 96, CARTON, pos=pos, y0=20 + lvl * 47, layer=layer)
    return q



# ── the two places ──────────────────────────────────────────────────────────
CJK = "/System/Library/Fonts/STHeiti Medium.ttc"


def panel_place_sign(place, second, cjk=False, w=900, h=240):
    """A warehouse's sign: the logo, the place, and a second line (in Chinese at Foshan)."""
    im = Image.new("RGBA", (w, h), (10, 30, 62, 255))
    lg = fit(LOGO_LIGHT, int(w * 0.34), int(h * 0.86))
    im.alpha_composite(lg, (int(w * 0.03), (h - lg.height) // 2))
    d = ImageDraw.Draw(im)
    x = int(w * 0.41)
    d.text((x, int(h * 0.18)), place, font=font(int(h * 0.24)), fill=(255, 255, 255, 255))
    f2 = ImageFont.truetype(CJK, int(h * 0.22)) if cjk and os.path.exists(CJK) else font(int(h * 0.18))
    d.text((x, int(h * 0.56)), second, font=f2, fill=(64, 192, 232, 255))
    return im


def _star(d, cx, cy, r, rot, fill):
    pts = []
    for k in range(10):
        a = math.radians(rot - 90 + k * 36)
        rr = r if k % 2 == 0 else r * 0.382
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def flag_china(w=300, h=200):
    im = Image.new("RGBA", (w, h), (222, 41, 16, 255))
    d = ImageDraw.Draw(im)
    u = w / 30
    _star(d, 5 * u, 5 * u, 3 * u, 0, (255, 222, 0, 255))
    for (x, y, rot) in ((10, 2, 23), (12, 4, 45), (12, 7, 0), (10, 9, 20)):
        _star(d, x * u, y * u, 1 * u, rot, (255, 222, 0, 255))
    return im


def flag_tanzania(w=300, h=200):
    im = Image.new("RGBA", (w, h), (0, 163, 221, 255))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (w, 0), (0, h)], fill=(30, 181, 58, 255))
    L = math.hypot(w, h)
    dx, dy = w / L, -h / L                        # along the diagonal, bottom-left to top-right
    nx, ny = h / L, w / L                         # across it
    def band(half, fill):
        a, b = (-dx * 60, h - dy * 60), (w + dx * 60, -dy * -60 - 0)
        a = (0 - dx * 60, h - dy * 60); b = (w + dx * 60, 0 + dy * 60)
        d.polygon([(a[0] + nx * half, a[1] + ny * half), (b[0] + nx * half, b[1] + ny * half),
                   (b[0] - nx * half, b[1] - ny * half), (a[0] - nx * half, a[1] - ny * half)], fill=fill)
    band(h * 0.21, (252, 209, 22, 255))
    band(h * 0.15, (0, 0, 0, 255))
    return im


_FACADE = {}
def facade(seed, ratio, warm=True):
    """A city building's face at night: rows of windows, most of them lit."""
    key = (seed, round(ratio, 1), warm)
    if key not in _FACADE:
        rnd = random.Random(seed)
        w = 120
        h = max(60, int(w * ratio))
        im = Image.new("RGBA", (w, h), (26, 34, 50, 255))
        d = ImageDraw.Draw(im)
        for y in range(8, h - 6, 14):
            for x in range(8, w - 8, 13):
                if rnd.random() < 0.58:
                    lit = (255, 210, 140, 255) if (warm and rnd.random() < 0.8) else (160, 205, 250, 255)
                    d.rectangle([x, y, x + 6, y + 7], fill=lit)
        _FACADE[key] = im
    return _FACADE[key]


def water_tex(size=256):
    """The swell: short lighter ripples on the night water."""
    rnd = random.Random(5)
    im = Image.new("RGBA", (size, size), WATER[0] + (255,))
    d = ImageDraw.Draw(im)
    for _ in range(90):
        x, y = rnd.randrange(size), rnd.randrange(size)
        L = rnd.randrange(10, 34)
        c = rnd.choice(((22, 54, 94), (28, 64, 108), (18, 46, 84)))
        d.line([(x, y), (x + L, y + rnd.choice((-1, 0, 1)))], fill=c + (255,), width=1)
    return im


def apron_tex(w=230, h=420):
    """Port concrete: slabs, a few stains, and the yellow lane lines."""
    rnd = random.Random(9)
    im = Image.new("RGBA", (w, h), APRON[0] + (255,))
    d = ImageDraw.Draw(im)
    for _ in range(40):
        x, y, r = rnd.randrange(w), rnd.randrange(h), rnd.randrange(2, 6)
        d.ellipse([x - r, y - r, x + r * 2, y + r], fill=(59, 67, 79, 255))
    for x in range(0, w, 46):
        d.line([(x, 0), (x, h)], fill=(57, 64, 75, 255), width=1)
    for y in range(0, h, 46):
        d.line([(0, y), (w, y)], fill=(57, 64, 75, 255), width=1)
    for x in (int(w * 0.18), int(w * 0.82)):
        for y in range(0, h, 16):
            d.line([(x, y), (x, y + 9)], fill=(200, 170, 70, 255), width=2)
    return im


def road_tex(w=60, h=240):
    im = Image.new("RGBA", (w, h), (40, 44, 52, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 60):
        d.rectangle([w // 2 - 2, y, w // 2 + 1, y + 30], fill=(225, 225, 225, 255))
    d.rectangle([2, 0, 4, h], fill=(170, 170, 170, 255))
    d.rectangle([w - 5, 0, w - 3, h], fill=(170, 170, 170, 255))
    return im


WATER_TEX = water_tex()
APRON_TEX = apron_tex()
ROAD_TEX = road_tex()
FLAG_CN = flag_china()
FLAG_TZ = flag_tanzania()
SIGN_FS = panel_place_sign("FOSHAN · CHINA", "佛山仓库", cjk=True)
SIGN_DAR = panel_place_sign("DAR ES SALAAM", "TANZANIA")

# the map of the world
SEA = 1400                       # the water runs between x = -SEA and x = +SEA
QUAY_X = SEA                     # each quay's edge
SIDES = (-1, 1)
CN = 1                           # the side China is on; the camera's screen has it on the left
WH_W, WH_D, WH_H = 900, 420, 240
CRANE_Z = (900, 1550)
DOCK_Z = 1300                    # the ship alongside each quay


def warehouse_at(cx, cz, sign, flag):
    """A BlueWave warehouse whose bays face the camera (-Z), its sign on the
    roof edge, its country's flag beside it."""
    q, lights = [], []
    door_z = cz - WH_D / 2
    q += r3d.box_quads(WH_W, WH_H, WH_D, f(WALL, back=WALL_TEX), pos=(cx, 0, cz), y0=8)
    q += r3d.box_quads(WH_W + 40, 22, WH_D + 40, f(ROOF, top=ROOF_TEX), pos=(cx, 0, cz), y0=WH_H + 8)
    for bx in (-300, -100, 100, 300):
        x = cx + bx
        q += r3d.box_quads(150, 140, 12, f(DARK), pos=(x, 0, door_z - 4), y0=8)
        q += r3d.box_quads(162, 12, 20, f(CORAL), pos=(x, 0, door_z - 8), y0=150)
        for lvl in range(3):
            q += r3d.box_quads(46, 38, 20, CARTON, pos=(x - 36, 0, door_z + 2), y0=12 + lvl * 40)
            q += r3d.box_quads(46, 38, 20, CARTON, pos=(x + 36, 0, door_z + 2), y0=12 + lvl * 40)
        lamp = r3d.box_quads(40, 10, 16, f(LAMP), pos=(x, 0, door_z - 14), y0=172)
        for quad in lamp: quad.shade = 1.25
        q += lamp
        lights.append(((x, 0, door_z - 70), 150, 100, (255, 222, 170), 0.42))
    q += r3d.box_quads(560, 150, 12, f(WALL, back=sign), pos=(cx, 0, door_z - 10), y0=WH_H + 26)
    for dx in (-200, 200):
        q += r3d.box_quads(10, 40, 10, f(STEEL), pos=(cx + dx, 0, door_z - 4), y0=WH_H + 4)
    # the flag on its pole at the corner of the apron
    fx = cx - WH_W / 2 - 120 if cx < 0 else cx + WH_W / 2 + 120
    q += r3d.box_quads(10, 420, 10, f(STEEL), pos=(fx, 0, door_z - 60))
    q += r3d.box_quads(150, 100, 4, f(WHITE, front=flag, back=flag), pos=(fx + (80 if cx < 0 else -80), 0, door_z - 60), y0=300)
    lights.append(((cx, 0, door_z - 300), 820, 340, (255, 210, 150), 0.34))
    return q, lights


def crane2(pos, yaw, reach, base, brand):
    """A quay crane: legs on the quay, the boom out over the ship along its own
    +Z, a box hanging under the trolley (`reach` 0 over the yard, 1 over the ship)."""
    q = []
    for dx in (-70, 70):
        for dz in (-90, 90):
            q += part(30, 420, 30, CORAL, pos, yaw, (dx, 24, dz))
        q += part(30, 26, 200, WHITE, pos, yaw, (dx, 140, 0))
    q += part(170, 34, 210, CORAL, pos, yaw, (0, 444, 0))
    q += part(70, 34, 900, WHITE, pos, yaw, (0, 478, 260))
    q += part(60, 70, 60, CORAL, pos, yaw, (0, 512, -30))
    q += lamp_box(14, 10, 14, pos, yaw, (0, 516, 700))
    tz = -170 + reach * 640
    q += part(76, 24, 70, DARK, pos, yaw, (0, 452, tz))
    hang = 170 + 150 * math.sin(reach * math.pi)
    q += part(6, 452 - hang - 62, 6, STEEL, pos, yaw, (0, hang + 62, tz))
    q += part(240, 62, 62, None, pos, yaw, (0, hang, tz), tex=cont_tex(base, brand))
    return q


def ship2(pos, yaw, bob, k=1.0, seed=1, tiers=(2, 4), layer=0):
    """A container ship (bow at its own -X): navy hull with the coral line of
    the logo's ship, a white bridge aft, and its deck stacked with every colour
    of box — each bay one block per tier, so its side reads as the boxes in it."""
    rnd = random.Random(seed)
    q = []
    P = (pos[0], 0, pos[2])
    L, B = 1700 * k, 280 * k
    def p(W, H, D, m, lx, ly, lz=0, tex=None):
        return part(W, H, D, m, P, yaw, (lx, ly + bob, lz), layer=layer, tex=tex)
    q += p(L, 70 * k, B, NAVY, 0, -20 * k)
    q += p(L + 6, 12 * k, B + 6, CORAL, 0, -24 * k)
    q += p(L - 60 * k, 8 * k, B - 10 * k, WHITE, 0, 50 * k)
    q += p(160 * k, 50 * k, B - 20 * k, NAVY, -(L / 2 - 90 * k), 50 * k)
    bx = L / 2 - 120 * k
    q += p(130 * k, 210 * k, B - 40 * k, WHITE, bx, 58 * k)
    q += p(132 * k, 20 * k, B - 38 * k, GLASS, bx, 240 * k)
    q += p(40 * k, 80 * k, 40 * k, CORAL, bx + 20 * k, 268 * k)
    q += p(10 * k, 10 * k, 10 * k, LAMP, bx, 300 * k)
    for i in range(10):
        cx = -(L / 2 - 260 * k) + i * 118 * k
        n = rnd.randint(*tiers)
        for lvl in range(n):
            base = BW_NAVY if rnd.random() < 0.22 else PALETTE[rnd.randrange(len(PALETTE))]
            q += p(112 * k, 58 * k, B - 70 * k, None, cx, (58 + lvl * 59) * k, tex=cont_tex(base, base == BW_NAVY, 120))
    return q


def heading_of(dx, dz):
    """The yaw that points a ship's bow (its own -X) along (dx, dz)."""
    return math.degrees(math.atan2(dz, -dx))


def tug(pos, yaw, bob):
    q = []
    q += part(200, 40, 76, CORAL, pos, yaw, (0, bob - 10, 0))
    q += part(80, 50, 60, WHITE, pos, yaw, (-20, bob + 30, 0))
    q += part(82, 14, 62, GLASS, pos, yaw, (-20, bob + 66, 0))
    return q


def boda(pos, yaw, spin):
    """A motorbike taxi carrying a customer's carton home."""
    q = []
    q += part(140, 10, 14, STEEL, pos, yaw, (0, 34, 0))
    q += part(40, 22, 30, CORAL, pos, yaw, (4, 48, 0))
    q += part(56, 44, 46, CARD, pos, yaw, (-56, 44, 0), tex=CARTON)
    q += wheel(pos, yaw, (56, 0, 0), 22, spin, width=12)
    q += wheel(pos, yaw, (-52, 0, 0), 22, spin, width=12)
    q += part(26, 44, 24, mat((52, 104, 196)), pos, yaw, (-6, 62, 0))
    q += part(16, 16, 16, SKIN, pos, yaw, (4, 106, 0))
    q += part(20, 8, 20, DARK, pos, yaw, (4, 120, 0))
    return q


def tree(pos, h, rnd):
    q = r3d.box_quads(14, h * 0.6, 14, f(TRUNK), pos=pos, sheen=0.0)
    w = h * rnd.uniform(0.6, 0.9)
    q += r3d.box_quads(w, h * 0.6, w, f(LEAF), pos=pos, y0=h * 0.5, sheen=0.0)
    return q


def palm(pos, h):
    """A coconut palm: a tall trunk and fronds crossing at the top."""
    q = r3d.box_quads(12, h, 12, f(TRUNK), pos=pos, sheen=0.0)
    for a in (0, 45, 90, 135):
        q += r3d.box_quads(170, 8, 26, f(LEAF), pos=pos, yaw=a, y0=h, sheen=0.0)
    return q


def tower(pos, w, d, h, seed, warm=True):
    tex = facade(seed, h / w, warm)
    return r3d.box_quads(w, h, d, {"top": (40, 48, 64), "front": tex, "back": tex, "left": tex, "right": tex}, pos=pos, sheen=0.04)


def house(pos, yaw, w=110, d=90, h=70, roof=CORAL):
    q = []
    q += part(w, h, d, HOUSE, pos, yaw, (0, 0, 0))
    q += part(w + 16, 14, d + 16, roof, pos, yaw, (0, h, 0))
    q += part(22, 26, 4, LAMP, pos, yaw, (w * 0.2, h * 0.4, -d / 2 - 2))
    return q


def mast(x, z, h=520):
    """A high-mast floodlight."""
    q = r3d.box_quads(16, h, 16, f(STEEL), pos=(x, 0, z))
    lamp = r3d.box_quads(70, 14, 30, f(LAMP), pos=(x, 0, z), y0=h)
    for quad in lamp: quad.shade = 1.25
    return q + lamp


class Loop:
    """A closed path through (x, z) points, walked at an even speed."""
    def __init__(self, pts):
        self.pts = pts
        n = len(pts)
        self.samples = []
        for i in range(n):
            p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            for k in range(40):
                u = k / 40
                self.samples.append(tuple(
                    0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u
                           + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u ** 3) for j in (0, 1)))
        self.cum = [0.0]
        for i in range(1, len(self.samples) + 1):
            a, b = self.samples[i - 1], self.samples[i % len(self.samples)]
            self.cum.append(self.cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.length = self.cum[-1]

    def at(self, s):
        """Position and heading (dx, dz) at fraction s of the way round."""
        d = (s % 1.0) * self.length
        lo, hi = 0, len(self.cum) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.cum[mid] <= d: lo = mid
            else: hi = mid
        a, b = self.samples[lo % len(self.samples)], self.samples[(lo + 1) % len(self.samples)]
        seg = self.cum[lo + 1] - self.cum[lo] or 1
        u = (d - self.cum[lo]) / seg
        return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), (b[0] - a[0], b[1] - a[1])


# the sea lane: out from China's quay to the open sea, round, and in to Dar's —
# then back across the mouth of the water. Two identical ships half a circuit
# apart, each sailing half of it per loop, so the loop joins without a seam.
LANE = Loop([(CN * x, z) for (x, z) in ((760, 2700), (720, 6500), (420, 11500), (0, 13500), (-420, 11500),
                                        (-720, 6500), (-760, 2700), (-380, 1500), (380, 1500))])


# ── the world at time t ──────────────────────────────────────────────────────
def world(t):
    """Everything in the scene at loop time t in [0, 1): quads, ground shadows,
    and the pools of light to paint afterwards."""
    q, sh, lights = [], [], []
    rnd = random.Random(11)

    # ground and water, in tiles — small ones near the cameras, so that the
    # one under a camera can be dropped without leaving a hole in the picture
    T = SEA
    for gx in range(-12 * T, 12 * T, T):
        for gz in range(0, 30 * T, T):
            m = (WATER_TEX,) if -SEA <= gx + T / 2 <= SEA else GROUND
            q += flat(T + 4, T + 4, m, (gx + T / 2, 0, gz + T / 2), layer=-3)
    t2 = T // 2
    for gx in range(-8 * T, 8 * T, t2):
        for gz in range(-5 * T, 0, t2):
            m = (WATER_TEX,) if -SEA <= gx + t2 / 2 <= SEA else GROUND
            q += flat(t2 + 4, t2 + 4, m, (gx + t2 / 2, 0, gz + t2 / 2), layer=-3)

    for side in SIDES:
        sx = side
        china = side == CN
        # the quay: a concrete edge along the water, its lip lit
        q += r3d.box_quads(260, 22, 9000, f(QUAY), pos=(sx * (QUAY_X + 130), 0, 3000), y0=0, sheen=0.0)
        q += flat(40, 9000, M((150, 160, 172), (0, 0, 0), (0, 0, 0)), (sx * (QUAY_X + 10), 0, 3000), y0=23, layer=-1)
        # the port's apron and the yard
        q += flat(2300, 4200, (APRON_TEX,), (sx * 2500, 0, 900), y0=2, layer=-2)
        # the road out of the port into the city, lorries coming and going on it
        for rz in range(-4000, 14000, 1000):
            q += flat(240, 1004, (ROAD_TEX,), (sx * 3780, 0, rz + 500), y0=3, layer=-1)
        for k, ph in enumerate((0.0, 0.5)):
            up = k == 0
            u = (t + ph + (0.25 if side > 0 else 0)) % 1.0
            rz = -3600 + u * 15600 if up else 12000 - u * 15600
            rp = (sx * (3780 + (-55 if up else 55) * sx), 0, rz)
            if up: q += box_truck(rp, -90, rz / 26.0, PALETTE[(k + 3) % len(PALETTE)], False)
            else: q += lorry(rp, 90, rz / 30.0, lit=True)
            sh.append((-212, 212, -64, 64, 200, rp, -90 if up else 90, 0.45))
            lights.append(((rp[0], 0, rz + (420 if up else -420)), 90, 260, (255, 236, 200), 0.30))
        yrnd = random.Random(23 if china else 41)
        for row, x in enumerate((1700, 1860, 2020, 2180)):
            z = -100 + row * 40
            while z < 2500:
                n = yrnd.choice((1, 2, 2, 3, 3))
                for lvl in range(n):
                    base = BW_NAVY if yrnd.random() < 0.25 else PALETTE[yrnd.randrange(len(PALETTE))]
                    q += container((sx * x, 0, z), 90, base, brand=base == BW_NAVY, y0=lvl * 63)
                sh.append((-120, 120, -31, 31, n * 63, (sx * x, 0, z), 90, 0.35))
                z += 262 if yrnd.random() < 0.8 else 420
        for mz in (300, 1500):
            q += mast(sx * 2350, mz)
            lights.append(((sx * 1950, 0, mz), 620, 520, (255, 226, 176), 0.32))
        # the cranes, out over the ship alongside; in China they load it, in Dar they empty it
        yaw = 90 if sx < 0 else -90
        for i, cz in enumerate(CRANE_Z):
            reach = (1 - math.cos(2 * math.pi * (2 * t + i * 0.37 + (0 if china else 0.5)))) / 2
            base = BW_NAVY if i == 0 else PALETTE[(i * 4 + (1 if china else 6)) % len(PALETTE)]
            q += crane2((sx * (QUAY_X + 160), 0, cz), yaw, reach, base, i == 0)
            sh.append((-90, 90, -110, 110, 470, (sx * (QUAY_X + 160), 0, cz), yaw, 0.3))
            lights.append(((sx * (QUAY_X + 120), 0, cz), 200, 260, (255, 236, 210), 0.30))
        q += ship2((sx * (QUAY_X - 175), 0, DOCK_Z), 90, math.sin(t * 4 * math.pi + side) * 4,
                   seed=3 if china else 5, tiers=(3, 4) if china else (1, 3))
        lights.append(((sx * (QUAY_X - 175), 0, DOCK_Z), 220, 900, (190, 214, 255), 0.14))
        # the warehouse
        wx = sx * 2750
        wq, wl = warehouse_at(wx, -260, SIGN_FS if china else SIGN_DAR, FLAG_CN if china else FLAG_TZ)
        q += wq
        lights += wl
        sh.append((-WH_W / 2, WH_W / 2, -WH_D / 2, WH_D / 2, WH_H, (wx, 0, -260), 0, 0.45))
        door_z = -260 - WH_D / 2
        q += flat(1800, 900, APRON, (wx, 0, door_z - 380), y0=2, layer=-2)
        # lorries at two bays
        for bx in (-300, 100):
            p = (wx + bx, 0, door_z - 230)
            q += lorry(p, 90, 0, lit=False)
            sh.append((-212, 212, -64, 64, 200, p, 90, 0.5))
        # a box truck between the warehouse and the yard, there and back twice a loop
        v = (math.cos(t * 4 * math.pi + (0 if china else 1.3)) + 1) / 2
        p = (sx * (1650 + v * 900), 0, -700)
        going_out = math.sin(t * 4 * math.pi + (0 if china else 1.3)) > 0
        q += box_truck(p, (0 if (going_out == (sx < 0)) else 180), p[0] / 30.0,
                       BW_NAVY if china else PALETTE[2], china)
        sh.append((-262, 262, -60, 60, 120, p, 0, 0.45))
        lights.append(((p[0], 0, p[2]), 300, 140, (255, 236, 200), 0.22))
        if china:
            # Foshan: the forklift and the people loading
            u = (math.cos(t * 4 * math.pi) + 1) / 2
            fp = (wx - 100 + u * 260, 0, door_z - 330)
            q += forklift(fp, 0 if math.sin(t * 4 * math.pi) > 0 else 180, (1 - u) * 50)
            sh.append((-80, 110, -50, 50, 180, fp, 0, 0.45))
            for (x0, z0, dx, ph, vest) in ((wx - 260, door_z - 120, 300, 0.0, HIVIS),
                                           (wx + 240, door_z - 140, -260, 0.5, ORANGEVEST)):
                vv = (math.cos((t + ph) * 4 * math.pi) + 1) / 2
                wp = (x0 + vv * dx, 0, z0)
                yw = 0 if (dx > 0) == (math.sin((t + ph) * 4 * math.pi) < 0) else 180
                q += worker(wp, yw, (t + ph) * 8, vest=vest)
                sh.append((-40, 60, -34, 34, 156, wp, yw, 0.4))
            for (px, pz, n) in ((wx - 380, door_z - 120, 3), (wx + 380, door_z - 140, 2)):
                q += pallet((px, 0, pz), n)
                sh.append((-52, 52, -52, 52, 20 + n * 47, (px, 0, pz), 0, 0.4))
        else:
            # Dar: customers carrying their cargo out to their lorries, and bodas leaving with it
            for (x0, z0, dx, ph, vest) in ((wx - 200, door_z - 110, -200, 0.1, mat((52, 104, 196))),
                                           (wx + 200, door_z - 130, 220, 0.6, mat((46, 150, 96))),
                                           (wx, door_z - 160, -160, 0.35, HIVIS)):
                vv = (math.cos((t + ph) * 4 * math.pi) + 1) / 2
                wp = (x0 + vv * dx, 0, z0)
                yw = 0 if (dx > 0) == (math.sin((t + ph) * 4 * math.pi) < 0) else 180
                q += worker(wp, yw, (t + ph) * 8, vest=vest)
                sh.append((-40, 60, -34, 34, 156, wp, yw, 0.4))
            for i, ph in enumerate((0.0, 0.5)):
                vv = (math.cos((t + ph) * 2 * math.pi) + 1) / 2
                bp = (wx + 600 - vv * 900, 0, door_z - 520 - i * 70)
                yw = 180 if math.sin((t + ph) * 2 * math.pi) > 0 else 0
                q += boda(bp, yw, bp[0] / 22.0)
                sh.append((-75, 75, -22, 22, 120, bp, yw, 0.45))
                lights.append(((bp[0], 0, bp[2]), 120, 60, (255, 236, 200), 0.24))

    # ── the cities behind each port ──
    crnd = random.Random(31)
    for i in range(26):                                   # China: towers, most windows lit
        x = CN * crnd.uniform(3600, 7600)
        z = crnd.uniform(1200, 9000)
        w = crnd.uniform(220, 420)
        h = crnd.uniform(500, 1500) * (1.0 if z > 3000 else 0.7)
        q += tower((x, 0, z), w, w * crnd.uniform(0.8, 1.2), h, seed=i, warm=True)
        lights.append(((x, 0, z - w), w * 1.4, 160, (255, 200, 140), 0.12))
    drnd = random.Random(37)
    for i in range(22):                                   # Dar: lower blocks
        x = -CN * drnd.uniform(3600, 7600)
        z = drnd.uniform(1000, 8000)
        w = drnd.uniform(220, 380)
        h = drnd.uniform(160, 520)
        q += tower((x, 0, z), w, w * drnd.uniform(0.8, 1.2), h, seed=100 + i, warm=True)
        lights.append(((x, 0, z - w), w * 1.3, 140, (255, 205, 150), 0.12))
    for i in range(18):                                   # palms at the sides of Dar's apron and along its road
        if i < 8:
            x = -CN * (1650 + (i % 2) * 230 + drnd.uniform(-30, 30) + (i // 4) * 0)
            z = -1700 + (i // 2) * 300 + drnd.uniform(-40, 40)
        elif i < 12:
            x = -CN * (3600 + drnd.uniform(-30, 30))
            z = -1700 + (i - 8) * 320
        else:
            x = -CN * (3980 + drnd.uniform(-30, 30))
            z = 300 + (i - 12) * 700
        q += palm((x, 0, z), drnd.uniform(220, 300))
    for i in range(14):                                   # trees on the Chinese side
        x = CN * (1600 + (i % 7) * 330 + crnd.uniform(-50, 50))
        z = -1500 + (i // 7) * 230
        q += tree((x, 0, z), crnd.uniform(90, 130), crnd)

    # ── the water: the lane, a tug at each port, the lights on the swell ──
    for k, ph in enumerate((0.0, 0.5)):
        s = (t * 0.5 + ph) % 1.0
        (x, z), (dx, dz) = LANE.at(s)
        q += ship2((x, 0, z), heading_of(dx, dz), math.sin(t * 4 * math.pi + k * 2) * 6, k=0.82, seed=9, tiers=(2, 4), layer=-1)
        hd = math.hypot(dx, dz) or 1
        lights.append(((x + dx / hd * 760, 0, z + dz / hd * 760), 160, 160, (230, 240, 255), 0.22))
        lights.append(((x - dx / hd * 980, 0, z - dz / hd * 980), 240, 240, (230, 240, 255), 0.10))
    for side in SIDES:
        tv = (math.cos(t * 2 * math.pi + side) + 1) / 2
        tp = (side * (QUAY_X - 520), 0, DOCK_Z - 1100 + tv * 260)
        q += tug(tp, 90 if math.sin(t * 2 * math.pi + side) < 0 else -90, math.sin(t * 6 * math.pi) * 3)
        lights.append(((tp[0], 0, tp[2]), 50, 130, (255, 255, 255), 0.22))
    wrnd = random.Random(3)
    for _ in range(40):
        wx, wz = wrnd.uniform(-SEA + 100, SEA - 100), wrnd.uniform(-1500, 16000)
        lights.append(((wx, 0, wz + math.sin(t * 2 * math.pi + wx / 300) * 40),
                       wrnd.uniform(120, 360), wrnd.uniform(14, 30), (140, 190, 240), 0.08))
    lights.append(((0, 0, 3000), 1300, 5000, (110, 170, 230), 0.06))
    return q, sh, lights


# ── light, painted on afterwards ────────────────────────────────────────────
def paint_lights(canvas, cam, lights):
    """Pools of light on the ground and the water, projected through the same
    camera, so a headlamp pool lands on the road in front of its lorry."""
    for (p, rx, rz, colour, alpha) in lights:
        pr = [cam.project((p[0] + rx * math.cos(a), 0, p[2] + rz * math.sin(a))) for a in
              [k * math.pi / 8 for k in range(16)]]
        if any(pt[2] <= 1 for pt in pr): continue
        pts = [pt[:2] for pt in pr]
        xs = [pt[0] for pt in pts]; ys = [pt[1] for pt in pts]
        pad = int(40 * r3d.SS)
        x0, y0 = max(int(min(xs)) - pad, 0), max(int(min(ys)) - pad, 0)
        x1, y1 = min(int(max(xs)) + pad, canvas.width), min(int(max(ys)) + pad, canvas.height)
        if x1 - x0 < 2 or y1 - y0 < 2: continue
        w, h = x1 - x0, y1 - y0
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in pts], fill=int(255 * alpha))
        m = m.filter(ImageFilter.GaussianBlur(max(6, min(w, h) // 5)))
        glow = Image.new("RGBA", (w, h), colour + (0,)); glow.putalpha(m)
        canvas.alpha_composite(glow, (x0, y0))


def sky(W, H, horizon):
    """Blue hour: the sign-in navy overhead, a cyan glow along the sea with a
    thread of coral at the horizon, a few stars and a moon."""
    im = Image.new("RGB", (W, H), (6, 20, 43))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = max(0.0, 1 - abs(y - horizon) / (H * 0.42)) ** 2.0
        c = (int(6 + 44 * k), int(20 + 92 * k), int(43 + 126 * k))
        if y < horizon:
            band = max(0.0, 1 - (horizon - y) / (H * 0.025))
            c = (int(c[0] + 120 * band), int(c[1] + 22 * band), int(c[2] + 10 * band))
        if y >= horizon:
            c = (12, 36, 70)
        d.line([(0, y), (W, y)], fill=c)
    rnd = random.Random(7)
    for _ in range(int(W * H / 9000)):
        x, y = rnd.randrange(W), rnd.randrange(max(1, int(horizon * 0.9)))
        b = rnd.randrange(110, 220)
        d.point((x, y), fill=(b - 10, b, min(255, b + 20)))
    mx, my, r = int(W * 0.86), int(horizon * 0.35), int(H * 0.018)
    if my > r * 2:
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse([mx - r * 4, my - r * 4, mx + r * 4, my + r * 4], fill=60)
        glow = glow.filter(ImageFilter.GaussianBlur(r * 2))
        im.paste((180, 210, 240), (0, 0), glow)
        ImageDraw.Draw(im).ellipse([mx - r, my - r, mx + r, my + r], fill=(236, 240, 250))
    return im.convert("RGBA")


# ── cameras: each a function of loop time, so they can move and still join ──
def cam_landscape(t):
    """A computer: the whole route at once — China left, the water, Tanzania
    right — the camera drifting from one port to the other and back."""
    k = math.cos(2 * math.pi * t)
    return dict(size=(1600, 900), target=(CN * 1250 * k, 0, 1050), dist=5900, az=180 - CN * 7 * k,
                el=21, fov=44)


def cam_portrait(t):
    """A phone is narrow: the camera travels from the Foshan warehouse across
    the water to Dar's and back, lingering at each end. The port sits in the
    lower half: the sign-in words stand over the top 42% of a phone."""
    k = math.cos(2 * math.pi * t)
    return dict(size=(840, 1680), target=(CN * 2300 * k, 0, 1800), dist=6200, az=180 - CN * 6 * k,
                el=22, fov=54)


CAMS = {"landscape": cam_landscape, "portrait": cam_portrait}


def cam_for(name, t):
    c = CAMS[name]
    return c(t) if callable(c) else c


def horizon_of(c):
    return 0.5 - math.tan(math.radians(c["el"])) / (2 * math.tan(math.radians(c["fov"]) / 2))


def haze(canvas, horizon):
    """Distance: the night's own blue laid over the far water, solid at the
    horizon and gone a third of the way down."""
    W, H = canvas.size
    band = int(H * 0.30)
    grad = Image.new("L", (1, band))
    for y in range(band):
        grad.putpixel((0, y), int(225 * ((1 - y / band) ** 1.5)))
    grad = grad.resize((W, band))
    mask = Image.new("L", (W, H), 0)
    mask.paste(grad, (0, max(0, horizon)))
    fog = Image.new("RGBA", (W, H), (30, 74, 128, 0)); fog.putalpha(mask)
    canvas.alpha_composite(fog)


def vignette(canvas):
    """The edges of the picture fall away into the night, the foot most of all."""
    from PIL import ImageChops
    W, H = canvas.size
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for i in range(40):
        k = i / 40
        d.rectangle([int(W * 0.5 * k * 0.12), int(H * 0.5 * k * 0.10), W - int(W * 0.5 * k * 0.12), H - int(H * 0.5 * k * 0.34)],
                    outline=int(130 * (1 - k) ** 1.6), width=int(max(W, H) * 0.012))
    m = m.filter(ImageFilter.GaussianBlur(max(W, H) // 40))
    foot = Image.new("L", (1, H))
    for y in range(H):
        foot.putpixel((0, y), int(150 * max(0.0, (y / H - 0.76) / 0.24) ** 1.4))
    m = ImageChops.lighter(m, foot.resize((W, H)))
    dark = Image.new("RGBA", (W, H), (4, 12, 28, 0)); dark.putalpha(m)
    canvas.alpha_composite(dark)


def render_cam(c, t):
    W, H = c["size"]
    cam = r3d.Camera(target=c["target"], dist=c["dist"], az=c["az"], el=c["el"], fov=c["fov"], W=W, H=H)
    q, sh, lights = world(t)
    # A shadow is cast by projecting its corners; one that reaches behind or
    # beside the camera smears a wedge across the sky. Only those wholly in
    # front are kept.
    def in_front(s_):
        xmin, xmax, zmin, zmax, h, pos, yaw, _ = s_
        pts = [r3d.add(r3d.roty((x, y, z), yaw), pos) for x in (xmin, xmax) for z in (zmin, zmax) for y in (0, h)]
        return all(cam.project(p)[2] > 200 for p in pts)
    sh = [s_ for s_ in sh if in_front(s_)]
    # Likewise a quad with a corner beside the camera projects into a sliver
    # across the sky; nothing that near is ever in the picture.
    q = [qd for qd in q if all(cam.project(p)[2] > 150 for p in qd.c)]
    shade, obj = r3d.render(q, cam, light=(0.35, 0.8, -0.55), ambient=0.84, shadows=sh)
    hz = int(cam.H * horizon_of(c))
    canvas = sky(cam.W, cam.H, hz)
    canvas.alpha_composite(shade)
    canvas.alpha_composite(obj)
    paint_lights(canvas, cam, lights)
    haze(canvas, hz)
    vignette(canvas)
    return canvas.convert("RGB").resize((W, H), Image.LANCZOS)


def frame(name, t):
    return render_cam(cam_for(name, t), t)


def _render_job(args):
    name, i, n = args
    return frame(name, i / n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", choices=CAMS.keys())
    ap.add_argument("--loop", choices=CAMS.keys())
    ap.add_argument("--frames", type=int, default=400)
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--crf", type=int, default=27)
    ap.add_argument("--t", type=float, default=0.0)
    ap.add_argument("--out", help="where a preview is written")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    if a.preview:
        t0 = time.time()
        im = frame(a.preview, a.t)
        p = a.out or os.path.join(OUT, f"{a.preview}-preview.png")
        im.save(p)
        print(p, im.size, f"{time.time() - t0:.1f}s")
    if a.loop:
        # The film is H.264, not an animated WebP: with the camera moving every
        # pixel changes every frame, which a WebP stored in 15 MB. Frames stream
        # into the encoder in order, so the loop never sits in memory.
        import subprocess
        from multiprocessing import Pool
        t0 = time.time()
        p = os.path.join(OUT, f"{a.loop}.mp4")
        enc = None
        with Pool(a.workers) as pool:
            for i, im in enumerate(pool.imap(_render_job, [(a.loop, i, a.frames) for i in range(a.frames)], chunksize=2)):
                if enc is None:
                    poster = os.path.join(OUT, f"{a.loop}-poster.webp")
                    im.save(poster, "WEBP", quality=80, method=6)
                    enc = subprocess.Popen([
                        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{im.width}x{im.height}", "-r", str(a.fps), "-i", "-", "-an",
                        "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", str(a.crf),
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", p], stdin=subprocess.PIPE)
                enc.stdin.write(im.convert("RGB").tobytes())
        enc.stdin.close()
        enc.wait()
        print(f"{p}  {os.path.getsize(p) / 1048576:.2f} MB   poster {os.path.getsize(poster) / 1024:.0f} KB   {time.time() - t0:.0f}s")

if __name__ == "__main__":
    main()
