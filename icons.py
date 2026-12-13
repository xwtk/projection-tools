"""icons.py <packages dir> [id ...]   (default all)
Draws <id>/files/icon.png (256 px, the NEMESIS.data favicon) for the projection add-on packages, in the style of
enhanced.projection's icon (native/app/icon/icon.swift): white strokes on the same blue tile. Needs Pillow.
"""
import math
import os
import sys

from PIL import Image, ImageDraw

S = 4                      # supersampling; drawn at 1024 px, saved at 256
WHITE = (255, 255, 255, 255)
INK = (16, 62, 140, 255)   # strokes on a white badge
TOP, BOTTOM = (33, 120, 219), (10, 41, 92)   # icon.swift's gradient, top left to bottom right


def tile():
    img = Image.new("RGBA", (256 * S, 256 * S), (0, 0, 0, 0))
    grad = Image.new("RGBA", img.size)
    px = grad.load()
    (x0, y0), (x1, y1) = (40 * S, 8 * S), (216 * S, 248 * S)
    dx, dy = x1 - x0, y1 - y0
    n = dx * dx + dy * dy
    for y in range(img.size[1]):
        for x in range(img.size[0]):
            t = min(1.0, max(0.0, ((x - x0) * dx + (y - y0) * dy) / n))
            px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)) + (255,)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((8 * S, 8 * S, 248 * S, 248 * S), 52 * S, fill=255)
    img.paste(grad, (0, 0), mask)
    return img


class Pen:
    """Strokes in 256-px coordinates (y down) with round caps and joins."""

    def __init__(self, img):
        self.d = ImageDraw.Draw(img)

    def dot(self, x, y, r, c=WHITE):
        self.d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=c)

    def line(self, pts, w, c=WHITE):
        self.d.line([(x * S, y * S) for x, y in pts], fill=c, width=w * S, joint="curve")
        for x, y in pts:
            self.dot(x, y, w / 2, c)

    def arc(self, cx, cy, r, a0, a1, w, c=WHITE):
        """a0 to a1 in degrees, clockwise on screen (0 is +x)"""
        n = max(8, int(abs(a1 - a0) / 3))
        self.line([(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                    cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w, c)

    def rrect(self, box, r, w, c=WHITE):
        self.d.rounded_rectangle([v * S for v in box], r * S, outline=c, width=w * S)

    def fill(self, pts, c=WHITE):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=c)


def carplay_aa(p):
    """a phone sending both ways: wireless CarPlay and Android Auto"""
    p.rrect((98, 70, 158, 186), 13, 11)
    p.line([(119, 167), (137, 167)], 10)
    for r in (62, 90):
        p.arc(128, 128, r, -36, 36, 11)
        p.arc(128, 128, r, 144, 216, 11)


def carplay_ultra(p):
    """a gauge: the car's own panels in CarPlay"""
    p.arc(128, 142, 82, 135, 405, 13)
    for k in range(1, 6):
        a = math.radians(135 + 45 * k)
        p.line([(128 + 54 * math.cos(a), 142 + 54 * math.sin(a)), (128 + 62 * math.cos(a), 142 + 62 * math.sin(a))], 9)
    p.line([(128, 142), (128 + 42 * math.cos(math.radians(292)), 142 + 42 * math.sin(math.radians(292)))], 11)
    p.dot(128, 142, 14)


def ev_routing(p):
    """a map pin with a charging bolt"""
    cx, cy, r, tip = 128, 106, 64, (128, 224)
    a = math.degrees(math.asin(r / (tip[1] - cy)))
    n = 60
    ring = [(cx + r * math.cos(math.radians(90 + (90 - a) + (360 - 2 * (90 - a)) * i / n)),
             cy + r * math.sin(math.radians(90 + (90 - a) + (360 - 2 * (90 - a)) * i / n))) for i in range(n + 1)]
    p.line([tip] + ring + [tip], 12)
    p.fill([(138, 62), (100, 116), (124, 116), (114, 152), (154, 96), (130, 96)])


def turn_by_turn(p):
    """the next turn"""
    p.line([(98, 214), (98, 138)], 22)
    p.arc(148, 138, 50, 180, 270, 22)
    p.line([(148, 88), (160, 88)], 22)
    p.fill([(208, 88), (158, 52), (158, 124)])


def wifi(p, cx, cy, radii, w, dot):
    for r in radii:
        p.arc(cx, cy, r, 225, 315, w)
    p.dot(cx, cy, dot)


def wireless_projection(p):
    """the head unit's own Wi-Fi"""
    wifi(p, 128, 192, (44, 84, 124), 17, 16)


def wifi_recovery(p):
    """Wi-Fi with a badge: the hotspot comes back"""
    wifi(p, 110, 168, (34, 66, 98), 14, 13)
    bx, by = 184, 186
    p.dot(bx, by, 44)
    p.arc(bx, by, 24, 30, 285, 9, INK)
    e = math.radians(285)
    ex, ey = bx + 24 * math.cos(e), by + 24 * math.sin(e)
    tx, ty, nx, ny = -math.sin(e), math.cos(e), math.cos(e), math.sin(e)
    p.fill([(ex + 17 * tx, ey + 17 * ty), (ex + 13 * nx - 2 * tx, ey + 13 * ny - 2 * ty),
            (ex - 13 * nx - 2 * tx, ey - 13 * ny - 2 * ty)], INK)


ICONS = {
    "projection.carplay-aa": carplay_aa,
    "projection.carplay-ultra": carplay_ultra,
    "projection.ev-routing": ev_routing,
    "projection.turn-by-turn": turn_by_turn,
    "wireless.projection": wireless_projection,
    "projection.wifi-recovery": wifi_recovery,
}


def draw(k):
    img = tile()
    ICONS[k](Pen(img))
    return img.resize((256, 256), Image.LANCZOS)


if __name__ == "__main__":
    root = sys.argv[1]
    for k in sys.argv[2:] or list(ICONS):
        out = os.path.join(root, k, "files", "icon.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        draw(k).save(out, optimize=True)
        print(out, os.path.getsize(out))
