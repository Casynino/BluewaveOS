"""BlueWave's sign-in scene, rendered as a looping film.

Nino, 2 Dec 2026, holding up his ZELab sign-in page: the scene should be
designed, modelled and more colourful, and it should show what the business
does. So this is BlueWave's night at the port in Foshan, in 3D, by the same
small renderer ZELab uses (r3d.py): cargo arriving at the BlueWave warehouse by
lorry, the forklift and the people loading it, a yard of colourful containers,
the quay cranes loading a ship alongside, and ships sailing out to sea —
Dar es Salaam is beyond the horizon. The brand rides on the things themselves
(the warehouse sign, the lorries, the navy containers), never on billboards.

    python3 scripts/scene/world.py --preview landscape     one frame, to look at
    python3 scripts/scene/world.py --preview portrait
    python3 scripts/scene/world.py --loop landscape        the full loop (minutes)
    python3 scripts/scene/world.py --loop portrait

Writes into public/scene/:
    landscape.webp, landscape-poster.webp     computers (1600 x 900)
    portrait.webp, portrait-poster.webp       phones (840 x 1680)

Everything periodic divides the loop exactly, so it joins without a seam.

The camera stands on land and looks out to sea. X runs along the quay, Z runs
out to sea, Y is up; a lorry is ~420 long.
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


WAREHOUSE = (-1250, 0, 300)          # the BlueWave warehouse; its doors face the camera (-Z)
WH_W, WH_D, WH_H = 1100, 460, 250
DOOR_Z = WAREHOUSE[2] - WH_D / 2     # the face with the bays
BAYS = (-1610, -1370, -1130, -890)


def warehouse():
    x, _, z = WAREHOUSE
    q = []
    q += r3d.box_quads(WH_W, WH_H, WH_D, f(WALL, back=WALL_TEX), pos=WAREHOUSE, y0=8)
    q += r3d.box_quads(WH_W + 40, 22, WH_D + 40, f(ROOF, top=ROOF_TEX), pos=WAREHOUSE, y0=WH_H + 8)
    for bx in BAYS:
        q += r3d.box_quads(168, 150, 12, f(DARK), pos=(bx, 0, DOOR_Z - 4), y0=8)            # the opening
        q += r3d.box_quads(180, 12, 20, f(CORAL), pos=(bx, 0, DOOR_Z - 8), y0=160)          # the lintel
        for lvl in range(3):                                                                # stock inside
            q += r3d.box_quads(52, 40, 20, CARTON, pos=(bx - 40, 0, DOOR_Z + 2), y0=12 + lvl * 42)
            q += r3d.box_quads(52, 40, 20, CARTON, pos=(bx + 40, 0, DOOR_Z + 2), y0=12 + lvl * 42)
        lamp = r3d.box_quads(40, 10, 16, f(LAMP), pos=(bx, 0, DOOR_Z - 14), y0=184)
        for quad in lamp: quad.shade = 1.2
        q += lamp
    # the sign over the middle of the front, lit
    q += r3d.box_quads(380, 120, 12, f(WALL, back=SIGN), pos=(x + 20, 0, DOOR_Z - 10), y0=WH_H + 30)
    for dx in (-140, 140):
        q += r3d.box_quads(10, 40, 10, f(STEEL), pos=(x + 20 + dx, 0, DOOR_Z - 4), y0=WH_H + 4)
    return q


SHORE = 1000                          # the quay's edge; water beyond it
CRANES = (60, 560, 1060)
SHIP = (560, 0, 1250)                # the ship alongside, being loaded
ROAD_Z = (-700, -580)                  # two lanes along the front of the yard


def crane(x, reach, t):
    """A quay crane in coral and white: legs on the quay, the boom out over the
    ship, a box hanging under the trolley. `reach` 0 is over the yard, 1 over
    the ship."""
    q = []
    z = SHORE - 70
    for dx in (-70, 70):
        for dz in (-90, 90):
            q += r3d.box_quads(30, 420, 30, f(CORAL), pos=(x + dx, 0, z + dz), y0=24)
        q += r3d.box_quads(30, 26, 200, f(WHITE), pos=(x + dx, 0, z), y0=140)              # the cross brace
    q += r3d.box_quads(170, 34, 210, f(CORAL), pos=(x, 0, z), y0=444)                     # the portal
    q += r3d.box_quads(70, 34, 900, f(WHITE), pos=(x, 0, z + 260), y0=478)                # the boom
    q += r3d.box_quads(60, 70, 60, f(CORAL), pos=(x, 0, z - 30), y0=512)                  # the machinery house
    lamp = r3d.box_quads(14, 10, 14, f(LAMP), pos=(x, 0, z + 700), y0=516)
    for quad in lamp: quad.shade = 1.25
    q += lamp
    tz = z - 160 + reach * 520
    q += r3d.box_quads(76, 24, 70, f(DARK), pos=(x, 0, tz), y0=452)                       # the trolley
    hang = 170 + 150 * math.sin(reach * math.pi)
    q += r3d.box_quads(6, 452 - hang - 62, 6, f(STEEL), pos=(x, 0, tz), y0=hang + 62)
    base = PALETTE[int(x / 700) % len(PALETTE)]
    q += container((x, 0, tz), 0, base if x != CRANES[1] else BW_NAVY, brand=x == CRANES[1], y0=hang)
    return q


def ship(pos, bob, k=1.0, d=1, layer=0, seed=1, tiers=(2, 4)):
    """A container ship: navy hull with the coral line of the logo's ship, a
    white bridge aft, and its deck stacked with every colour of box. Each bay
    is drawn as one block per tier, so its long side reads as the boxes in it."""
    rnd = random.Random(seed)
    q = []
    x, _, z = pos
    L, B = 1700 * k, 280 * k
    q += r3d.box_quads(L, 70 * k, B, f(NAVY), pos=(x, 0, z), y0=-20 * k + bob, layer=layer)
    q += r3d.box_quads(L + 6, 12 * k, B + 6, f(CORAL), pos=(x, 0, z), y0=-24 * k + bob, layer=layer)
    q += r3d.box_quads(L - 60 * k, 8 * k, B - 10 * k, f(WHITE), pos=(x, 0, z), y0=50 * k + bob, layer=layer)
    q += r3d.box_quads(160 * k, 50 * k, B - 20 * k, f(NAVY), pos=(x - d * (L / 2 - 90 * k), 0, z), y0=50 * k + bob, layer=layer)  # the bow
    bridge_x = x + d * (L / 2 - 120 * k)
    q += r3d.box_quads(130 * k, 210 * k, B - 40 * k, f(WHITE), pos=(bridge_x, 0, z), y0=58 * k + bob, layer=layer)
    q += r3d.box_quads(132 * k, 20 * k, B - 38 * k, f(GLASS), pos=(bridge_x, 0, z), y0=240 * k + bob, layer=layer)
    q += r3d.box_quads(40 * k, 80 * k, 40 * k, f(CORAL), pos=(bridge_x + d * 20 * k, 0, z), y0=268 * k + bob, layer=layer)  # funnel
    for i in range(10):
        bx = x - d * (L / 2 - 260 * k) + d * i * 118 * k
        n = rnd.randint(*tiers)
        for lvl in range(n):
            base = BW_NAVY if rnd.random() < 0.22 else PALETTE[rnd.randrange(len(PALETTE))]
            tex = cont_tex(base, base == BW_NAVY, 120)
            q += r3d.box_quads(112 * k, 58 * k, B - 70 * k, tex, pos=(bx, 0, z), y0=(58 + lvl * 59) * k + bob, layer=layer)
    return q


def tug(pos, bob, yaw):
    q = []
    q += part(200, 40, 76, CORAL, pos, yaw, (0, bob - 10, 0))
    q += part(80, 50, 60, WHITE, pos, yaw, (-20, bob + 30, 0))
    q += part(82, 14, 62, GLASS, pos, yaw, (-20, bob + 66, 0))
    return q


def tree(pos, h, rnd):
    q = r3d.box_quads(14, h * 0.6, 14, f(TRUNK), pos=pos, sheen=0.0)
    w = h * rnd.uniform(0.6, 0.9)
    q += r3d.box_quads(w, h * 0.6, w, f(LEAF), pos=pos, y0=h * 0.5, sheen=0.0)
    return q


def house(pos, yaw, w=110, d=90, h=70, roof=CORAL):
    q = []
    q += part(w, h, d, HOUSE, pos, yaw, (0, 0, 0))
    q += part(w + 16, 14, d + 16, roof, pos, yaw, (0, h, 0))
    q += part(22, 26, 4, LAMP, pos, yaw, (w * 0.2, h * 0.4, -d / 2 - 2))
    return q


def mast(x, z, h=520):
    """A high-mast floodlight over the yard."""
    q = r3d.box_quads(16, h, 16, f(STEEL), pos=(x, 0, z))
    lamp = r3d.box_quads(70, 14, 30, f(LAMP), pos=(x, 0, z), y0=h)
    for quad in lamp: quad.shade = 1.25
    return q + lamp


# ── the world at time t ──────────────────────────────────────────────────────
def world(t):
    """Everything in the scene at loop time t in [0, 1): quads, ground shadows,
    and the pools of light to paint afterwards."""
    q, sh, lights = [], [], []
    rnd = random.Random(11)

    # ground and water, in tiles (one plane would vanish whole the moment a
    # corner fell behind the camera). None nearer than z = -1500: neither
    # camera sees ground that close, and a tile beside the camera projects
    # into a sliver stretched across the sky.
    T = 1500
    for gx in range(-12000, 16500, T):
        for gz in range(-1500, 36000, T):
            m = WATER if gz + T / 2 > SHORE else GROUND
            q += flat(T + 4, T + 4, m, (gx + T / 2, 0, gz + T / 2), layer=-3)
    q += flat(28000, 40, M((150, 160, 172), (0, 0, 0), (0, 0, 0)), (2000, 0, SHORE + 10), y0=1, layer=-2)  # the quay lip

    # the town side of the road: a green verge with small trees and street
    # lamps, low houses beyond it with their windows lit
    q += flat(28000, 260, GRASS, (2000, 0, -930), y0=1, layer=-2)
    for _ in range(34):
        tx, tz = rnd.uniform(-5200, 6200), rnd.uniform(-1040, -850)
        q += tree((tx, 0, tz), rnd.uniform(70, 110), rnd)
    for lx in range(-4800, 6400, 700):
        q += mast(lx, -830, h=170)
        lights.append(((lx, 0, -760), 230, 130, (255, 214, 150), 0.30))
    # the town: streets of low houses in rows, every roof its own colour,
    # windows lit, a tree here and there
    hrnd = random.Random(5)
    roofs = tuple(mat(tone(c, 0.62)) for c in ((214, 60, 80), (56, 124, 214), (38, 148, 150), (240, 184, 56), (124, 92, 196), (46, 150, 96)))
    for row, hz in enumerate((-1180, -1420, -1660)):
        hx = -5400 + (row % 2) * 120
        while hx < 6400:
            if hrnd.random() < 0.82:
                q += house((hx + hrnd.uniform(-20, 20), 0, hz + hrnd.uniform(-25, 25)), hrnd.uniform(-6, 6),
                           w=hrnd.uniform(90, 130), d=hrnd.uniform(70, 100), h=hrnd.uniform(44, 72),
                           roof=roofs[hrnd.randrange(len(roofs))])
                if hrnd.random() < 0.6:
                    lights.append(((hx, 0, hz - 70), 110, 60, (255, 214, 150), 0.22))
            else:
                q += tree((hx, 0, hz), hrnd.uniform(80, 120), hrnd)
            hx += hrnd.uniform(200, 260)
        q += flat(12000, 60, TARMAC, (500, 0, hz - 120), y0=2, layer=-2)            # the street in front of the row

    # the road along the front of the port
    q += flat(28000, 300, TARMAC, (2000, 0, -640), y0=2, layer=-2)
    for x in range(-12000, 16000, 220):
        q += flat(110, 10, LINE, (x, 0, -640), y0=3, layer=-1)

    # ── the BlueWave warehouse: apron, lorries at the bays, a forklift, people ──
    q += flat(1900, 900, APRON, (-1250, 0, -20), y0=2, layer=-2)
    q += warehouse()
    sh.append((-WH_W / 2, WH_W / 2, -WH_D / 2, WH_D / 2, WH_H, WAREHOUSE, 0, 0.45))
    lights.append(((-1250, 0, DOOR_Z - 260), 900, 320, (255, 210, 150), 0.32))
    for bx in BAYS:
        lights.append(((bx, 0, DOOR_Z - 60), 160, 100, (255, 222, 170), 0.42))
    for bx in (BAYS[0], BAYS[2]):                       # two lorries backed up to the bays
        p = (bx, 0, DOOR_Z - 230)
        q += lorry(p, 90, 0, lit=False)
        sh.append((-212, 212, -64, 64, 200, p, 90, 0.5))
    for (px, pz, n) in ((-1490, DOOR_Z - 130, 3), (-1010, DOOR_Z - 120, 2), (-760, DOOR_Z - 260, 2), (-1700, DOOR_Z - 380, 1)):
        q += pallet((px, 0, pz), n)
        sh.append((-52, 52, -52, 52, 20 + n * 47, (px, 0, pz), 0, 0.4))
    u = (math.cos(t * 4 * math.pi) + 1) / 2              # the forklift: pallet to lorry and back, twice a loop
    fp = (-1260 + u * 260, 0, DOOR_Z - 300)
    going = math.sin(t * 4 * math.pi) > 0
    q += forklift(fp, 0 if going else 180, (1 - u) * 50)
    sh.append((-80, 110, -50, 50, 180, fp, 0, 0.45))
    for (x0, z0, dx, ph, vest) in ((-1440, DOOR_Z - 120, 300, 0.0, HIVIS), (-960, DOOR_Z - 150, -260, 0.5, ORANGEVEST),
                                   (-1660, DOOR_Z - 300, 240, 0.25, ORANGEVEST)):
        v = (math.cos((t + ph) * 4 * math.pi) + 1) / 2
        wp = (x0 + v * dx, 0, z0)
        yaw = 0 if (dx > 0) == (math.sin((t + ph) * 4 * math.pi) < 0) else 180
        q += worker(wp, yaw, (t + ph) * 8, vest=vest)
        sh.append((-40, 60, -34, 34, 156, wp, yaw, 0.4))

    # ── the yard: rows of boxes, three high in places, floodlit ──
    q += flat(4400, 1000, APRON, (1500, 0, 440), y0=2, layer=-2)
    yrnd = random.Random(23)
    for row, z in enumerate((180, 340, 500, 660)):
        x = 1500 + row * 30
        while x < 3900:
            n = yrnd.choice((1, 2, 2, 3, 3))
            for lvl in range(n):
                base = BW_NAVY if yrnd.random() < 0.25 else PALETTE[yrnd.randrange(len(PALETTE))]
                q += container((x, 0, z), 0, base, brand=base == BW_NAVY, y0=lvl * 63)
            sh.append((-120, 120, -31, 31, n * 63, (x, 0, z), 0, 0.35))
            x += 262 if yrnd.random() < 0.8 else 420
    for (mx, mz) in ((-380, 520), (720, 420), (1700, 420), (2900, 420)):
        q += mast(mx, mz)
        lights.append(((mx, 0, mz), 640, 420, (255, 226, 176), 0.3))
    # boxes waiting under the cranes on trailers, and one crossing the apron to them
    for i, x in enumerate(CRANES):
        p = (x - 40, 0, SHORE - 230)
        q += box_truck(p, 0, 0, PALETTE[(i * 3 + 1) % len(PALETTE)] if i != 1 else BW_NAVY, i == 1)
        sh.append((-262, 262, -60, 60, 120, p, 0, 0.45))
    v = (math.cos(t * 2 * math.pi) + 1) / 2
    p = (1400 - v * 900, 0, 560)
    q += box_truck(p, 180 if math.sin(t * 2 * math.pi) < 0 else 0, p[0] / 30.0, PALETTE[1], False)
    sh.append((-262, 262, -60, 60, 120, p, 0, 0.45))

    # ── the quay, the cranes working, the ship alongside ──
    q += r3d.box_quads(6000, 22, 200, f(QUAY), pos=(800, 0, SHORE - 100), y0=0, sheen=0.0)
    for i, x in enumerate(CRANES):
        reach = (1 - math.cos(2 * math.pi * (2 * t + i * 0.33))) / 2
        q += crane(x, reach, t)
        sh.append((-90, 90, -110, 110, 470, (x, 0, SHORE - 70), 0, 0.3))
        lights.append(((x, 0, SHORE - 120), 260, 180, (255, 236, 210), 0.30))
    q += ship(SHIP, math.sin(t * 4 * math.pi) * 4, seed=3)
    lights.append(((SHIP[0], 0, SHIP[2] + 240), 1100, 140, (190, 214, 255), 0.16))

    # a tug working off the ship's bow, out and back once a loop
    tv = (math.cos(t * 2 * math.pi) + 1) / 2
    tp = (-520 + tv * 260, 0, SHIP[2] + 330)
    q += tug(tp, math.sin(t * 6 * math.pi) * 3, 0 if math.sin(t * 2 * math.pi) < 0 else 180)
    lights.append(((tp[0], 0, tp[2] + 20), 160, 40, (255, 255, 255), 0.2))

    # ── the sea lane: one ship sailing out, one coming in farther off ──
    sx = -6500 + t * 15000
    q += ship((sx, 0, 3300), math.sin(t * 4 * math.pi + 1) * 6, k=0.9, d=1, seed=7, layer=-1)
    lights.append(((sx - 1100, 0, 3300), 1200, 70, (230, 240, 255), 0.12))     # the wake
    lights.append(((sx + 760, 0, 3300), 80, 60, (230, 240, 255), 0.30))        # the bow wave
    sx2 = 10500 - t * 16000
    q += ship((sx2, 0, 6200), math.sin(t * 4 * math.pi + 2) * 6, k=0.85, d=-1, seed=9, layer=-1, tiers=(3, 4))
    lights.append(((sx2 + 1000, 0, 6200), 1000, 60, (230, 240, 255), 0.10))

    # the port's lights lie on the water in streaks, and the sky on the swell
    lights.append(((1200, 0, SHORE + 500), 2400, 260, (120, 190, 240), 0.10))
    wrnd = random.Random(3)
    for _ in range(34):
        wx, wz = wrnd.uniform(-5000, 7000), wrnd.uniform(SHORE + 300, SHORE + 7000)
        lights.append(((wx, 0, wz + math.sin(t * 2 * math.pi + wx / 400) * 40),
                       wrnd.uniform(300, 900), wrnd.uniform(14, 30), (140, 190, 240), 0.08))

    # ── the road: box trucks both ways, spread around the loop ──
    for phase, base, brand in ((0.0, BW_NAVY, True), (0.34, PALETTE[2], False), (0.67, PALETTE[0], False)):
        s = (t + phase) % 1.0
        x = -6500 + s * 15000
        p = (x, 0, ROAD_Z[0])
        q += box_truck(p, 0, x / 30.0, base, brand)
        sh.append((-262, 262, -60, 60, 120, p, 0, 0.5))
        lights.append(((x + 420, 0, ROAD_Z[0]), 260, 110, (255, 236, 200), 0.24))
    for phase in (0.18, 0.62):
        s = (t + phase) % 1.0
        x = 8500 - s * 15000
        p = (x, 0, ROAD_Z[1])
        q += lorry(p, 180, -x / 30.0)
        sh.append((-212, 212, -64, 64, 200, p, 180, 0.5))
        lights.append(((x - 380, 0, ROAD_Z[1]), 240, 100, (255, 236, 200), 0.22))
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


CAMS = {
    # A computer: wide, the warehouse at the left foot, the yard and the cranes
    # across the middle, open sea and the sky above for the words.
    "landscape": dict(size=(1600, 900), target=(300, 0, 1750), dist=4300, az=-156, el=16, fov=42),
    # A phone: the same port seen closer, the sea climbing the frame.
    "portrait": dict(size=(840, 1680), target=(150, 0, 2300), dist=4300, az=-160, el=24, fov=54),
}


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
    mask.paste(grad, (0, horizon))
    fog = Image.new("RGBA", (W, H), (30, 74, 128, 0)); fog.putalpha(mask)
    canvas.alpha_composite(fog)


def vignette(canvas):
    """The edges of the picture fall away into the night, the foot most of all,
    so the eye stays on the port and the words over it stay quiet."""
    W, H = canvas.size
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for i in range(40):
        k = i / 40
        d.rectangle([int(W * 0.5 * k * 0.12), int(H * 0.5 * k * 0.10), W - int(W * 0.5 * k * 0.12), H - int(H * 0.5 * k * 0.34)],
                    outline=int(150 * (1 - k) ** 1.6), width=int(max(W, H) * 0.012))
    m = m.filter(ImageFilter.GaussianBlur(max(W, H) // 40))
    foot = Image.new("L", (1, H))
    for y in range(H):
        foot.putpixel((0, y), int(170 * max(0.0, (y / H - 0.72) / 0.28) ** 1.4))
    from PIL import ImageChops
    m = ImageChops.lighter(m, foot.resize((W, H)))
    dark = Image.new("RGBA", (W, H), (4, 12, 28, 0)); dark.putalpha(m)
    canvas.alpha_composite(dark)


def frame(name, t):
    c = CAMS[name]
    W, H = c["size"]
    cam = r3d.Camera(target=c["target"], dist=c["dist"], az=c["az"], el=c["el"], fov=c["fov"], W=W, H=H)
    q, sh, lights = world(t)
    # A shadow is cast by projecting its corners: one belonging to a lorry that
    # has driven past or behind the camera projects through it and smears a
    # dark wedge across the sky. Only shadows wholly in front are kept.
    def in_front(s):
        xmin, xmax, zmin, zmax, h, pos, yaw, _ = s
        pts = [r3d.add(r3d.roty((x, y, z), yaw), pos) for x in (xmin, xmax) for z in (zmin, zmax) for y in (0, h)]
        return all(cam.project(p)[2] > 200 for p in pts)
    sh = [s for s in sh if in_front(s)]
    shade, obj = r3d.render(q, cam, light=(0.35, 0.8, -0.55), ambient=0.78, shadows=sh)
    hz = int(cam.H * horizon_of(c))
    canvas = sky(cam.W, cam.H, hz)
    canvas.alpha_composite(shade)
    canvas.alpha_composite(obj)
    paint_lights(canvas, cam, lights)
    haze(canvas, hz)
    vignette(canvas)
    return canvas.convert("RGB").resize((W, H), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", choices=CAMS.keys())
    ap.add_argument("--loop", choices=CAMS.keys())
    ap.add_argument("--frames", type=int, default=200)
    ap.add_argument("--fps", type=int, default=10)
    ap.add_argument("--t", type=float, default=0.0)
    ap.add_argument("--out", help="where a preview is written")
    a = ap.parse_args()
    if a.preview:
        t0 = time.time()
        im = frame(a.preview, a.t)
        p = a.out or os.path.join(OUT, f"{a.preview}-preview.png")
        im.save(p)
        print(p, im.size, f"{time.time() - t0:.1f}s")
    if a.loop:
        frames = []
        t0 = time.time()
        for i in range(a.frames):
            frames.append(frame(a.loop, i / a.frames))
            if i % 10 == 0:
                print(f"  {i}/{a.frames}  {time.time() - t0:.0f}s", flush=True)
        poster = os.path.join(OUT, f"{a.loop}-poster.webp")
        frames[0].save(poster, "WEBP", quality=80, method=6)
        p = os.path.join(OUT, f"{a.loop}.webp")
        frames[0].save(p, "WEBP", save_all=True, append_images=frames[1:], duration=int(1000 / a.fps),
                       loop=0, quality=68, method=4, minimize_size=True, allow_mixed=True, kmax=a.frames)
        print(f"{p}  {os.path.getsize(p) / 1048576:.2f} MB   poster {os.path.getsize(poster) / 1024:.0f} KB   {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
