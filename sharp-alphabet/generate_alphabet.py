#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор алфавита в стиле образца (острая вытянутая A, красный + чёрная обводка).

Буквы строятся как скелетные штрихи (LineString.buffer с mitre-стыками) +
автоматические шипы на терминалах и y-экстремумах, затем объединяются
 shapely в единый силуэт. Цвета образца: заливка #FF0000, обводка #000000.

Выходы:
  svg/glyphs/*.svg            — каждая буква отдельным файлом (для Figma)
  svg/poster-latin.svg        — плакат A–Z
  svg/poster-cyrillic.svg     — плакат А–Я (+Ё)
  svg/poster-digits-lower.svg — малые a–z + цифры + знаки
  figma-plugin/code.js        — плагин: рисует те же буквы векторами в Figma

Запуск: python3 sharp-alphabet/generate_alphabet.py   (нужен shapely)
"""
import json, math, os

try:
    from shapely.geometry import LineString, Polygon, MultiPolygon
    from shapely.ops import unary_union
    from shapely import affinity
except ImportError:
    import sys; sys.path.insert(0, "/tmp/pylibs")
    from shapely.geometry import LineString, Polygon, MultiPolygon
    from shapely.ops import unary_union
    from shapely import affinity

BASE = os.path.dirname(os.path.abspath(__file__))
RED, BLACK, STROKE_W = "#FF0000", "#000000", 7

# ---------------- примитивы ----------------
def norm(vx, vy):
    L = math.hypot(vx, vy) or 1.0
    return vx / L, vy / L

def spike_triangle(tip_pt, out_dir, w, length):
    """Треугольник-шип: вершина в tip_pt, основание перпендикулярно out_dir в точке tip_pt-out_dir*length."""
    ux, uy = out_dir
    px, py = -uy, ux
    bx, by = tip_pt[0] - ux * length, tip_pt[1] - uy * length
    hw = w * 0.46
    return Polygon([(bx + px * hw, by + py * hw), (tip_pt[0], tip_pt[1]), (bx - px * hw, by - py * hw)])

def stroke_part(pts, w, spikes="a"):
    """Один штрих: pts — точки скелета; spikes: a=авто(верх/низ), s/e/b=явно, n=нет."""
    parts = []
    if len(pts) >= 2:
        buf = LineString(pts).buffer(w / 2, resolution=2, cap_style=3, join_style=2, mitre_limit=8)
        parts.append(buf)
    def want(idx, y):
        if spikes == "s": return idx == 0
        if spikes == "e": return idx == len(pts) - 1
        if spikes == "b": return True
        if spikes == "n": return False
        # auto: только у верхней кромки и у baseline
        return y < 92 or y > 238
    # терминальные шипы
    for idx, p, q in [(0, pts[0], pts[1]), (len(pts) - 1, pts[-1], pts[-2])]:
        if len(pts) < 2 or not want(idx, p[1]): continue
        dx, dy = norm(p[0] - q[0], p[1] - q[1])
        length = 30 if p[1] < 92 else 27
        parts.append(spike_triangle((p[0] + dx * length, p[1] + dy * length), (dx, dy), w * 0.92, length + 6))
    # шипы на внутренних y-экстремумах (apex A, дно V/M, верх W...)
    for i in range(1, len(pts) - 1):
        y0, y1, y2 = pts[i - 1][1], pts[i][1], pts[i + 1][1]
        is_top = y1 < y0 and y1 < y2
        is_bot = y1 > y0 and y1 > y2
        if not (is_top or is_bot): continue
        # бисектриса наружу (противоположна сумме направлений к соседям)
        ax, ay = norm(pts[i - 1][0] - pts[i][0], pts[i - 1][1] - pts[i][1])
        bx, by = norm(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        dx, dy = norm(ax + bx, ay + by)
        length = 34 if is_top else 30
        p = pts[i]
        parts.append(spike_triangle((p[0] + dx * length, p[1] + dy * length), (dx, dy), w * 0.92, length + 6))
    return parts

def S(pts, w=28, spikes="a"):
    return (pts, w, spikes)

def arc(cx, cy, rx, ry, a1, a2, n=9):
    """Точки дуги эллипса от a1 к a2 (градусы), заострённая сверху/снизу форма — через обычный эллипс."""
    pts = []
    for i in range(n + 1):
        a = math.radians(a1 + (a2 - a1) * i / n)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts

def oval_pts(cx, cy, rx, ry, pointed=0.82):
    """Замкнутый контур заострённого овала: 12 точек эллипса, верх/низ сужены."""
    pts = []
    for k in range(12):
        a = math.radians(k * 30)
        x = cx + rx * math.cos(a); y = cy + ry * math.sin(a)
        # сужение к полюсам: у точек вблизи верха/низа поджимаем x к центру
        pole = abs(math.sin(a))
        if pole > 0.86:
            x = cx + (x - cx) * pointed
        pts.append((x, y))
    pts.append(pts[0])
    return pts

def diamond(cx, cy, r):
    return Polygon([(cx, cy - r), (cx + r * 0.72, cy), (cx, cy + r), (cx - r * 0.72, cy)])

def build_glyph(spec):
    parts = []
    for pts, w, sp in spec["strokes"]:
        parts += stroke_part(pts, w, sp)
    for extra in spec.get("extra", []):
        parts.append(extra)
    geom = unary_union(parts)
    geom = geom.simplify(0.7, preserve_topology=True)
    return geom

def geom_to_path(geom):
    polys = []
    if geom.geom_type == "Polygon": polys = [geom]
    elif geom.geom_type == "MultiPolygon": polys = list(geom.geoms)
    else: return ""
    out = []
    for poly in polys:
        for ring in [poly.exterior] + list(poly.interiors):
            pts = list(ring.coords)
            if not pts: continue
            d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
            out.append(d)
    return "".join(out)

# ---------------- определения букв ----------------
# Скелетные координаты: высота капса ~300 (baseline у ~285, шипы ног — ниже), верх ~45-55.
GLYPHS = {}
def G(ch, strokes, extra=None):
    GLYPHS[ch] = {"strokes": strokes, "extra": extra or []}

# --- Латиница A-Z ---
G("A", [S([(42, 282), (78, 50), (130, 292)], 26),
        S([(38, 208), (126, 208)], 22, "n")])
G("B", [S([(34, 282), (34, 48)], 30),
        S([(34, 52), (90, 52), (118, 86), (110, 122), (84, 148), (34, 152)], 26),
        S([(34, 152), (98, 152), (126, 192), (118, 248), (86, 278), (34, 282)], 26)])
G("C", [S(arc(80, 155, 58, 118, -52, 232, 10), 28)])
# дуга C: от -52° через 180° (левая сторона) — arc() идти должен длинной дугой; см. поправку ниже в build_c
G("D", [S([(34, 282), (34, 48)], 30),
        S([(34, 50), (94, 58), (128, 106), (136, 166), (120, 236), (82, 272), (34, 280)], 28)])
G("E", [S([(32, 282), (32, 48)], 30),
        S([(32, 52), (118, 52)], 26),
        S([(32, 158), (96, 158)], 24, "e"),
        S([(32, 278), (124, 278)], 26)])
G("F", [S([(32, 282), (32, 48)], 30),
        S([(32, 52), (116, 52)], 26),
        S([(32, 158), (94, 158)], 24, "e")])
G("G", [S(arc(80, 155, 60, 118, -48, 128, 10), 28),
        S([(76, 170), (134, 170)], 24, "e"),
        S([(134, 170), (134, 226)], 24)])
G("H", [S([(34, 282), (34, 48)], 30), S([(116, 282), (116, 48)], 30),
        S([(34, 162), (116, 162)], 24, "n")])
G("I", [S([(45, 282), (45, 52)], 32),
        S([(20, 52), (72, 52)], 22), S([(20, 280), (72, 280)], 22)])
G("J", [S([(24, 52), (102, 52)], 24),
        S([(88, 52), (88, 232), (62, 280), (28, 264)], 28)])
G("K", [S([(34, 282), (34, 48)], 30),
        S([(42, 160), (120, 48)], 26),
        S([(46, 148), (128, 284)], 26)])
G("L", [S([(34, 52), (34, 278)], 30),
        S([(40, 278), (118, 278)], 26)])
G("M", [S([(30, 282), (30, 52), (92, 188), (154, 52), (154, 282)], 26)])
G("N", [S([(34, 282), (34, 48)], 30), S([(116, 282), (116, 48)], 30),
        S([(34, 60), (116, 266)], 26, "n")])
G("O", [S(oval_pts(75, 155, 56, 120), 28)])
G("P", [S([(34, 282), (34, 48)], 30),
        S([(34, 52), (92, 52), (120, 84), (116, 128), (88, 156), (34, 158)], 26)])
G("Q", [S(oval_pts(75, 150, 58, 116), 28),
        S([(92, 200), (140, 286)], 24)])
G("R", [S([(34, 282), (34, 48)], 30),
        S([(34, 52), (92, 52), (120, 84), (116, 128), (88, 156), (34, 158)], 26),
        S([(62, 156), (132, 284)], 26)])
G("S", [S([(108, 74), (74, 40), (38, 62), (36, 104), (66, 138), (104, 158), (116, 202), (92, 248), (52, 262), (16, 238)], 28)])
G("T", [S([(22, 54), (128, 54)], 28), S([(75, 56), (75, 284)], 30)])
G("U", [S([(36, 50), (38, 222), (60, 270), (94, 280), (120, 246), (122, 50)], 28)])
G("V", [S([(28, 50), (76, 276), (124, 42)], 28)])
G("W", [S([(24, 52), (52, 270), (95, 118), (138, 270), (166, 52)], 26)])
G("X", [S([(26, 48), (124, 282)], 26), S([(124, 48), (26, 282)], 26)])
G("Y", [S([(26, 48), (75, 152), (124, 48)], 26), S([(75, 152), (75, 284)], 28)])
G("Z", [S([(24, 54), (128, 54)], 28), S([(122, 62), (34, 268)], 26, "n"),
        S([(28, 276), (132, 276)], 28)])

# --- Кириллица: совпадающие с латиницей ---
for cyr, lat in [("А", "A"), ("В", "B"), ("С", "C"), ("Е", "E"), ("Н", "H"), ("К", "K"),
                 ("М", "M"), ("О", "O"), ("Р", "P"), ("Т", "T"), ("Х", "X")]:
    GLYPHS[cyr] = GLYPHS[lat]
GLYPHS["У"] = GLYPHS["Y"]
G("П", [S([(28, 54), (132, 54)], 26),
        S([(38, 56), (38, 282)], 28), S([(122, 56), (122, 282)], 28)])
# уникальная кириллица
G("Б", [S([(32, 58), (112, 58)], 26),
        S([(40, 58), (42, 208), (68, 260), (112, 258), (128, 222)], 28)])
G("Г", [S([(28, 56), (122, 56)], 28), S([(38, 56), (38, 282)], 30)])
G("Д", [S([(28, 262), (82, 52), (136, 262)], 26),
        S([(22, 264), (142, 264)], 24),
        S([(82, 60), (82, 258)], 22, "n")])
G("Ж", [S([(82, 42), (82, 282)], 28),
        S([(26, 52), (138, 278)], 24), S([(138, 52), (26, 278)], 24)])
G("З", [S([(104, 58), (52, 44), (24, 84), (34, 128), (78, 150), (108, 178), (104, 232), (62, 262), (22, 244)], 28)])
G("И", [S([(34, 282), (34, 52)], 30), S([(116, 282), (116, 52)], 30),
        S([(116, 60), (34, 266)], 26, "n")])
G("Й", [S([(34, 282), (34, 74)], 30), S([(116, 282), (116, 74)], 30),
        S([(116, 82), (34, 266)], 26, "n"),
        S([(52, 28), (82, 8), (114, 28)], 17, "n")])
G("Л", [S([(26, 268), (72, 56), (126, 268)], 28)])
G("Ф", [S(oval_pts(75, 158, 52, 104), 26), S([(75, 20), (75, 290)], 26)])
G("Ц", [S([(36, 52), (38, 214), (62, 250), (92, 250), (116, 216), (118, 52)], 26),
        S([(42, 238), (42, 288)], 20), S([(112, 238), (112, 288)], 20)])
G("Ч", [S([(112, 52), (112, 282)], 30),
        S([(30, 278), (112, 122)], 26),
        S([(30, 168), (112, 168)], 24, "n")])
G("Ш", [S([(30, 282), (30, 52)], 26), S([(82, 282), (82, 52)], 26), S([(134, 282), (134, 52)], 26),
        S([(30, 276), (134, 276)], 24, "n")])
G("Щ", [S([(30, 282), (30, 52)], 26), S([(82, 316), (82, 52)], 26), S([(134, 282), (134, 52)], 26),
        S([(30, 276), (134, 276)], 24, "n")])
G("Ъ", [S([(116, 52), (116, 282)], 30),
        S([(40, 56), (116, 56)], 24), S([(40, 56), (40, 174)], 24), S([(40, 174), (116, 174)], 24)])
G("Ы", [S([(38, 52), (38, 282)], 28), S([(126, 52), (126, 282)], 28),
        S([(40, 104), (124, 252)], 24, "n")])
G("Ь", [S([(116, 52), (116, 282)], 30),
        S([(44, 56), (116, 56)], 24), S([(44, 56), (44, 140)], 24), S([(44, 140), (116, 140)], 24)])
G("Э", [S(arc(78, 155, 58, 118, 128, -128, 10), 28),
        S([(30, 158), (92, 158)], 24, "n")])
G("Ю", [S([(36, 42), (36, 292)], 28), S(oval_pts(104, 168, 62, 100), 24)])
G("Я", [S([(118, 52), (118, 282)], 28),
        S([(118, 56), (62, 56), (36, 84), (40, 130), (70, 156), (118, 160)], 26),
        S([(86, 160), (30, 284)], 26)])
G("Ё", [S([(32, 292), (32, 64)], 30),
        S([(32, 68), (118, 68)], 26), S([(32, 172), (96, 172)], 24, "e"),
        S([(32, 290), (124, 290)], 26)],
  extra=[diamond(52, 10, 12), diamond(96, 10, 12)])

# --- Цифры и знаки ---
G("0", [S(oval_pts(65, 155, 48, 122), 28)])
G("1", [S([(62, 74), (62, 284)], 28), S([(62, 80), (28, 46)], 22),
        S([(34, 280), (96, 280)], 22)])
G("2", [S([(26, 60), (54, 38), (94, 46), (112, 86), (94, 130), (30, 250), (24, 280)], 28),
        S([(24, 278), (126, 278)], 26)])
G("3", [S([(24, 58), (60, 38), (100, 52), (112, 92), (84, 128), (52, 142), (84, 160), (112, 196), (100, 246), (58, 264), (22, 240)], 28)])
G("4", [S([(102, 60), (102, 284)], 28),
        S([(30, 170), (102, 78)], 26, "n"),
        S([(24, 168), (132, 168)], 24, "b")])
GLYPHS["З"] = GLYPHS["3"]
G("5", [S([(114, 54), (36, 54), (36, 150), (86, 142), (112, 172), (104, 232), (66, 260), (24, 240)], 27)])
G("6", [S(oval_pts(72, 198, 50, 80), 26),
        S([(66, 132), (44, 84), (66, 46), (104, 54)], 26)])
G("7", [S([(26, 54), (128, 54)], 28), S([(122, 58), (44, 284)], 26)])
G("8", [S(oval_pts(70, 96, 44, 74), 26), S(oval_pts(70, 214, 52, 84), 26)])
G("9", [S(oval_pts(72, 102, 50, 80), 26),
        S([(76, 168), (98, 216), (76, 256), (36, 248)], 26)])
G("?", [S([(30, 74), (56, 44), (92, 52), (106, 90), (84, 124), (64, 142), (62, 170)], 26)],
  extra=[diamond(62, 214, 16)])
G("!", [S([(32, 52), (32, 188)], 28)], extra=[diamond(32, 244, 17)])
G("*", [], extra=[Polygon([(62, 43), (72, 81), (106, 61), (86, 95), (124, 105), (86, 115),
                            (106, 149), (72, 129), (62, 167), (52, 129), (18, 149), (38, 115),
                            (0, 105), (38, 95), (18, 61), (52, 81)])])
G(":", [], extra=[diamond(30, 110, 14), diamond(30, 205, 14)])
G(".", [], extra=[diamond(28, 262, 15)])

# Поправка дуги C и G: arc() идёт по возрастанию угла; для C нужен проход через левую сторону (180°)
def fix_arc(ch, a1, a2, flip=False):
    if ch not in GLYPHS: return
    strokes = GLYPHS[ch]["strokes"]
    # первая дуга — пересобираем точки вручную через 180°
    cx, cy, rx, ry = 80, 155, 58, 118
    if ch == "G": cx, cy, rx, ry = 80, 155, 60, 118
    pts = []
    steps = 12
    for i in range(steps + 1):
        a = math.radians(a1 + (a2 - a1) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    strokes[0] = (pts, strokes[0][1], strokes[0][2])
fix_arc("C", -52, -308)    # -52° -> -180° (левая сторона) -> -308° (=52°, низ справа)
fix_arc("G", -48, -315)    # верх справа -> слева -> правый низ к бару (≈45°)

# ---------------- сборка ----------------
def glyph_geom(ch):
    return build_glyph(GLYPHS[ch])

def lower_geom(ch_upper):
    """Малая буква = уменьшённый капс (small-cap стиль), сидит на baseline."""
    g = glyph_geom(ch_upper)
    minx, miny, maxx, maxy = g.bounds
    g2 = affinity.scale(g, xfact=0.80, yfact=0.72, origin=(minx, maxy))
    return g2

ALL = []
LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CYRILLIC = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
DIGITS = "0123456789"
LOWER = "abcdefghijklmnopqrstuvwxyz"
SYMBOLS = ["?", "!", "*", ":", "."]

paths = {}   # ch -> (path_d, bounds)
geoms = {}
for ch in LATIN + CYRILLIC + DIGITS + "".join(SYMBOLS):
    if ch in paths: continue
    g = glyph_geom(ch)
    geoms[ch] = g
    paths[ch] = (geom_to_path(g), g.bounds)
for ch in LOWER:
    g = lower_geom(ch.upper())
    geoms[ch] = g
    paths[ch] = (geom_to_path(g), g.bounds)

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def path_elem(d, transform=""):
    tr = f' transform="{transform}"' if transform else ""
    return (f'<path{tr} d="{d}" fill="{RED}" fill-rule="evenodd" stroke="{BLACK}" '
            f'stroke-width="{STROKE_W}" stroke-linejoin="miter" stroke-miterlimit="10"/>')

def svg_doc(title, w, h, body):
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(w)}" height="{int(h)}" viewBox="0 0 {int(w)} {int(h)}">\n'
            f'<title>{esc(title)}</title>\n{body}\n</svg>\n')

def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: f.write(content)
    print("wrote", os.path.relpath(path, BASE))

# --- индивидуальные глифы ---
GLYPH_DIR = os.path.join(BASE, "svg", "glyphs")
FNAME = {ch: ch for ch in paths}
FNAME.update({"?": "question", "!": "exclamation", "*": "star", ":": "colon", ".": "period"})
for ch, (d, b) in paths.items():
    pad = 16
    w = (b[2] - b[0]) + pad * 2; h = (b[3] - b[1]) + pad * 2
    body = path_elem(d, f"translate({-b[0] + pad:.1f} {-b[1] + pad:.1f})")
    write(os.path.join(GLYPH_DIR, f"{FNAME[ch]}.svg"), svg_doc(f"Glyph {ch}", w, h, body))

# --- плакаты ---
def poster(chars, title, subtitle, cols, fname):
    cell_w, cell_h = 212, 308
    rows = math.ceil(len(chars) / cols)
    W = cols * cell_w + 80
    H = 150 + rows * cell_h + 30
    body = [f'<rect x="0" y="0" width="{W}" height="{H}" fill="#D9D9D9"/>',
            f'<text x="40" y="62" font-family="Inter, sans-serif" font-size="34" font-weight="800" fill="#111111">{esc(title)}</text>',
            f'<text x="40" y="92" font-family="Inter, sans-serif" font-size="16" font-weight="400" fill="#555555">{esc(subtitle)}</text>']
    for i, ch in enumerate(chars):
        d, b = paths[ch]
        gw, gh = b[2] - b[0], b[3] - b[1]
        target_h = 238
        s = target_h / gh
        if gw * s > 172: s = 172 / gw
        cx = 40 + (i % cols) * cell_w + cell_w / 2
        top = 140 + (i // cols) * cell_h
        tx = cx - (b[0] + gw / 2) * s
        if gh < 200 and ch in ".:":
            s = target_h / 320.0
            tx = cx - (b[0] + gw / 2) * s
            ty = (top + 8 + target_h - gh * s - b[1] * s) if ch == "." else (top + 120 - (b[1] + gh / 2) * s)
        else:
            ty = top + 8 - b[1] * s
        body.append(f'<g data-name="Glyph {esc(ch)}">{path_elem(d, f"translate({tx:.1f} {ty:.1f}) scale({s:.4f})")}'
                    f'<text x="{cx}" y="{top + cell_h - 18}" text-anchor="middle" font-family="Inter, sans-serif" '
                    f'font-size="22" font-weight="700" fill="#111111">{esc(ch)}</text></g>')
    write(os.path.join(BASE, "svg", fname), svg_doc(title, W, H, "\n".join(body)))

poster(LATIN, "SHARP ALPHABET — A–Z", "стиль образца: вытянутая острая A · заливка #FF0000 · обводка #000000", 7, "poster-latin.svg")
poster(CYRILLIC, "SHARP ALPHABET — А–Я", "кириллический набор в том же стиле · АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ", 6, "poster-cyrillic.svg")
poster(LOWER + DIGITS + "".join(SYMBOLS), "SHARP ALPHABET — a–z · 0–9", "малые буквы (small-cap уменьшенные капсы) · цифры · знаки ? ! * : .", 8, "poster-digits-lower.svg")

PLUGIN_MANIFEST = """{
  "name": "Sharp Alphabet — Red Metal",
  "id": "sharp-alphabet-red-metal",
  "api": "1.0.0",
  "main": "code.js",
  "editorType": ["figma"],
  "documentAccess": "dynamic-loading",
  "networkAccess": {"allowedDomains": ["none"], "reasoning": "Плагин только рисует векторы в текущем файле Figma."}
}
"""

PLUGIN_TEMPLATE = r"""
/*
 * Sharp Alphabet — генератор алфавита в стиле образца (острая красная A).
 * Создаёт страницу «Sharp Alphabet» с плакатами A-Z, А-Я, a-z+0-9 и рядами
 * отдельных букв — векторы с заливкой #FF0000 и чёрной обводкой.
 * Запуск: Plugins → Development → Import plugin from manifest… → Run.
 */
const GLYPHS = __GLYPH_DATA__;
const RED = { type: 'SOLID', color: { r: 1, g: 0, b: 0 } };
const BLACK = { type: 'SOLID', color: { r: 0, g: 0, b: 0 } };
const BG_GREY = { type: 'SOLID', color: { r: 0.851, g: 0.851, b: 0.851 } };
const INK = { type: 'SOLID', color: { r: 0.07, g: 0.07, b: 0.07 } };

function makeLabel(parent, txt, x, y, size, weight, color) {
  const t = figma.createText();
  t.name = 'Label ' + txt;
  t.fontName = { family: 'Inter', style: weight };
  t.fontSize = size;
  t.fills = [color || INK];
  t.characters = txt;
  t.textAutoResize = 'WIDTH_AND_HEIGHT';
  parent.appendChild(t);
  t.x = x; t.y = y;
  return t;
}
function makeGlyph(parent, ch, cx, topY, targetH) {
  const g = GLYPHS[ch];
  if (!g) return null;
  const s = Math.min(targetH / g.h, 172 / g.w);
  const v = figma.createVector();
  v.name = 'Glyph ' + ch;
  v.vectorPaths = [{ pathData: g.d, windingRule: 'EVENODD' }];
  v.fills = [RED];
  v.strokes = [BLACK];
  v.strokeWeight = 7;
  v.strokeJoin = 'MITER';
  parent.appendChild(v);
  const w = g.w * s, h = g.h * s;
  v.resize(w, h);
  v.x = cx - w / 2;
  v.y = topY;
  return v;
}
function makePoster(page, name, title, subtitle, chars, cols, fx, fy) {
  const cellW = 212, cellH = 308;
  const rows = Math.ceil(chars.length / cols);
  const W = cols * cellW + 80, H = 150 + rows * cellH + 30;
  const f = figma.createFrame();
  f.name = name;
  f.resize(W, H); f.x = fx; f.y = fy;
  f.fills = [BG_GREY]; f.clipsContent = true;
  page.appendChild(f);
  makeLabel(f, title, 40, 34, 34, 'ExtraBold');
  makeLabel(f, subtitle, 40, 76, 16, 'Regular', { type: 'SOLID', color: { r: 0.33, g: 0.33, b: 0.33 } });
  Array.from(chars).forEach(function (ch, i) {
    const cx = 40 + (i % cols) * cellW + cellW / 2;
    const top = 140 + Math.floor(i / cols) * cellH;
    makeGlyph(f, ch, cx, top + 8, 238);
    const lab = makeLabel(f, ch, 0, top + cellH - 42, 22, 'Bold');
    lab.x = cx - lab.width / 2;
  });
  return f;
}
(async function () {
  try {
    await Promise.all(['Regular', 'Bold', 'ExtraBold'].map(function (style) {
      return figma.loadFontAsync({ family: 'Inter', style });
    }));
  } catch (e) {
    figma.closePlugin('Не удалось загрузить Inter (Regular/Bold/ExtraBold). Установите Inter и запустите ещё раз.');
    return;
  }
  let page = figma.root.children.find(function (p) { return p.name === 'Sharp Alphabet'; });
  if (!page) { page = figma.createPage(); page.name = 'Sharp Alphabet'; }
  figma.currentPage = page;
  const old = page.children.slice();
  for (const n of old) { if (n.type === 'FRAME') n.remove(); }
  const created = [];
  created.push(makePoster(page, 'Poster — Latin A-Z', 'SHARP ALPHABET — A–Z',
    'стиль образца · #FF0000 + чёрная обводка', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 7, 0, 0));
  created.push(makePoster(page, 'Poster — Cyrillic А-Я', 'SHARP ALPHABET — А–Я',
    'кириллический набор в том же стиле', 'АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ', 6, 1600, 0));
  created.push(makePoster(page, 'Poster — a-z 0-9', 'SHARP ALPHABET — a–z · 0–9',
    'малые буквы (small-cap) · цифры · знаки', 'abcdefghijklmnopqrstuvwxyz0123456789?!*:.', 8, 0, 1700));
  figma.currentPage.selection = created;
  figma.viewport.scrollAndZoomIntoView(created);
  figma.closePlugin('Готово: страница «Sharp Alphabet» — 3 плаката (A-Z, А-Я, a-z/0-9), буквы-векторы подписаны.');
})();
"""

# --- плагин Figma (code.js с вложенными pathData) ---
plugin_data = {}
for ch, (d, b) in paths.items():
    # нормализуем к началу координат (0,0) — так Figma Vector расположится по bbox
    nd = geom_to_path(affinity.translate(geoms[ch], -b[0], -b[1]))
    plugin_data[ch] = {"d": nd, "w": round(b[2] - b[0], 1), "h": round(b[3] - b[1], 1)}
plugin_code = PLUGIN_TEMPLATE.replace("__GLYPH_DATA__", json.dumps(plugin_data, ensure_ascii=False))
write(os.path.join(BASE, "figma-plugin", "code.js"), plugin_code)
write(os.path.join(BASE, "figma-plugin", "manifest.json"), PLUGIN_MANIFEST)
print("done:", len(paths), "glyphs")

