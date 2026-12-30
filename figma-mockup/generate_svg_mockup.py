#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор SVG-макета для Figma — «Орфография ЕГЭ» (index.html).

SVG можно перетащить прямо на канвас Figma (drag-and-drop):
каждый файл — отдельный фрейм с редактируемыми векторными слоями и текстом Inter.

Все размеры/цвета/состояния взяты 1-в-1 из index.html:
  --bg #F7F8FA, --card #FFFFFF, --text #1E293B, --muted #64748B, --line #E2E8F0
  --accent #6366F1, --accent-h #4F46E5, --ok #10B981 / #ECFDF5, --bad #F43F5E / #FFF1F2
Шрифт Inter 400/500/600/700/800.

Запуск:  python3 figma-mockup/generate_svg_mockup.py
(нужен pillow + InterVariable.ttf по пути /tmp/fonts/InterVariable.ttf
 или рядом со скриптом; если шрифта нет — используются приближённые метрики)
"""
import html, os, sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "svg")
FONT_PATHS = ["/tmp/fonts/InterVariable.ttf",
              os.path.join(os.path.dirname(os.path.abspath(__file__)), "InterVariable.ttf")]

# ---------- метрики текста (PIL + Inter Variable, ось wght) ----------
try:
    sys.path.insert(0, "/tmp/pylibs")
    from PIL import ImageFont
    _FONT_FILE = next((p for p in FONT_PATHS if os.path.exists(p)), None)
    _cache = {}
    def _pil_font(px, weight):
        key = (px, weight)
        if key not in _cache:
            f = ImageFont.truetype(_FONT_FILE, px)
            try: f.set_variation_by_axes([14, weight])
            except Exception: pass
            _cache[key] = f
        return _cache[key]
    def text_w(s, size, weight=400, ls=0.0):
        if not _FONT_FILE:
            raise RuntimeError("no font")
        font = _pil_font(400, weight)
        w = 0.0; run = ""
        def flush():
            nonlocal w, run
            if run: w += font.getlength(run) * (size / 400.0); run = ""
        for ch in s:
            if ord(ch) > 0xFFFF or ch in "🔥🛠✓✗→🔄😊":
                flush(); w += size * 1.08
            else:
                run += ch
        flush()
        return w + ls * len(s)
except Exception:
    def text_w(s, size, weight=400, ls=0.0):
        # приближение: ~0.52em на символ (кириллица Inter)
        w = 0.0
        for ch in s:
            if ord(ch) > 0xFFFF or ch in "🔥🛠✓✗→🔄😊":
                w += size * 1.08
            elif ch == " ": w += size * 0.28
            elif ch in "илj.,:;'|": w += size * 0.30
            elif ch in "шмщЖШМЩЮД": w += size * 0.72
            else: w += size * 0.54
        return w + ls * len(s)

def wrap(s, max_w, size, weight=400, ls=0.0):
    lines, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if text_w(trial, size, weight, ls) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = word
    if cur: lines.append(cur)
    return lines

# ---------- цвета (из index.html :root + инлайн-стили состояний) ----------
C = dict(
    bg="#F7F8FA", card="#FFFFFF", ink="#1E293B", muted="#64748B", line="#E2E8F0",
    accent="#6366F1", accentH="#4F46E5", accentSoft="#EEF2FF",
    ok="#10B981", okBg="#ECFDF5", bad="#F43F5E", badBg="#FFF1F2",
    warnBg="#FFF7ED", warnBorder="#FED7AA", warnText="#C2410C", streak="#EA580C",
    slotBg="#EEF0F6", slotBorder="#E5E9F2",
    white="#FFFFFF",
)

def e(s): return html.escape(str(s), quote=True)
def n(v): return f"{v:.1f}".rstrip("0").rstrip(".") if abs(v - round(v)) > 0.04 else str(int(round(v)))

class Svg:
    def __init__(self, title):
        self.title = title; self.parts = []
        self.parts.append(f"""<defs>
<linearGradient id="logoGrad" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#6366F1"/><stop offset="1" stop-color="#A5B4FC"/>
</linearGradient>
<filter id="cardShadow" x="-30%" y="-30%" width="160%" height="160%">
<feDropShadow dx="0" dy="18" stdDeviation="20" flood-color="#1E293B" flood-opacity="0.16"/>
</filter>
<filter id="tabShadow" x="-30%" y="-60%" width="160%" height="220%">
<feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#6366F1" flood-opacity="0.55"/>
</filter>
<filter id="btnShadow" x="-30%" y="-60%" width="160%" height="220%">
<feDropShadow dx="0" dy="10" stdDeviation="11" flood-color="#6366F1" flood-opacity="0.60"/>
</filter>
<filter id="toastShadow" x="-30%" y="-80%" width="160%" height="260%">
<feDropShadow dx="0" dy="12" stdDeviation="15" flood-color="#1E293B" flood-opacity="0.40"/>
</filter>
<filter id="logoShadow" x="-80%" y="-80%" width="260%" height="260%">
<feDropShadow dx="0" dy="2" stdDeviation="4" flood-color="#6366F1" flood-opacity="0.60"/>
</filter>
</defs>""")
    def add(self, s): self.parts.append(s)
    def rect(self, x, y, w, h, r=0, fill="none", stroke="none", sw=1, dash="", filt="", opacity="", name=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        f = f' filter="url(#{filt})"' if filt else ""
        o = f' opacity="{opacity}"' if opacity != "" else ""
        nm = f' data-name="{e(name)}"' if name else ""
        return (f'<rect{nm} x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}{f}{o}/>')
    def text(self, x, y, s, size=14, weight=400, fill=C["ink"], anchor="start", ls=0, opacity="", name="", text_len=None):
        # y — центр строки (baseline вычисляется как size*0.35)
        lsattr = f' letter-spacing="{n(ls)}"' if ls else ""
        o = f' opacity="{opacity}"' if opacity != "" else ""
        nm = f' data-name="{e(name)}"' if name else ""
        tl = f' textLength="{n(text_len)}" lengthAdjust="spacingAndGlyphs"' if text_len else ""
        return (f'<text{nm} x="{n(x)}" y="{n(y + size*0.35)}" text-anchor="{anchor}" '
                f'font-family="Inter, sans-serif" font-size="{n(size)}" font-weight="{weight}" '
                f'fill="{fill}"{lsattr}{o}{tl}>{e(s)}</text>')
    def line(self, x1, y1, x2, y2, stroke, sw=1.5):
        return f'<line x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}" stroke="{stroke}" stroke-width="{sw}"/>'
    # Векторные иконки вместо эмодзи 🔥 / 🛠 — так они гарантированно импортируются в Figma слоями.
    # Пути: Lucide (flame / wrench / rotate-ccw), viewBox 24.
    def flame(self, x, y, size, color=None):
        color = color or C["streak"]; s = size / 24.0
        return (f'<path data-name="Icon / flame" transform="translate({n(x)} {n(y)}) scale({s:.4f})" '
                f'd="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 '
                f'2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z" fill="{color}"/>')
    def wrench(self, x, y, size, color):
        s = size / 24.0
        return (f'<path data-name="Icon / wrench" transform="translate({n(x)} {n(y)}) scale({s:.4f})" '
                f'd="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91'
                f'a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" fill="none" stroke="{color}" '
                f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    def rotate(self, x, y, size, color):
        s = size / 24.0
        return (f'<g data-name="Icon / rotate" transform="translate({n(x)} {n(y)}) scale({s:.4f})" '
                f'fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
                f'<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
                f'<path d="M3 3v5h5"/></g>')
    def render(self, w, h):
        body = "\n".join(self.parts)
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(w)}" height="{int(h)}" '
                f'viewBox="0 0 {int(w)} {int(h)}">\n<title>{e(self.title)}</title>\n{body}\n</svg>\n')

# ---------- общие блоки сайта ----------
TABS = [("all", "Все задания"), (9, "Задание 9"), (10, "Задание 10"),
        (11, "Задание 11"), (12, "Задание 12"), (15, "Задание 15")]
ROOT_OPTIONS = [("all", "Все типы"), ("dictionary", "Словарные"),
                ("checked", "Проверяемые"), ("alternating", "Чередующиеся")]

def pill(svg, x, y, label, size, weight, pad_x, pad_y, fill, stroke, txt_color, r=999, sw=1, name="", underline=False):
    """Пилл/кнопка: возвращает ширину. y — верх."""
    tw = text_w(label, size, weight)
    w = tw + pad_x * 2
    h = size * 1.42 + pad_y * 2
    svg.add(svg.rect(x, y, w, h, r, fill, stroke, sw, name=name))
    svg.add(svg.text(x + w/2, y + h/2, label, size, weight, txt_color, "middle", name=name + " / text"))
    if underline:
        svg.add(svg.line(x + pad_x, y + h/2 + size*0.62, x + pad_x + tw, y + h/2 + size*0.62, txt_color, 1.4))
    return w, h

def draw_topbar(svg, W, streak, mobile=False):
    """header.topbar: padding 14px 18px, sticky, blur — в макете твёрдый фон #F7F8FA + бордер снизу."""
    if mobile:
        bsize, ssize, gsize = 16, 13, 13
        streak_h = 13*1.42 + 14; ghost_h = 13*1.42 + 14
        top_h = 14 + streak_h + 14
    else:
        bsize, ssize, gsize = 18, 15, 14
        streak_h = 15*1.42 + 16; ghost_h = 14*1.42 + 16
        top_h = 14 + streak_h + 14
    cy = top_h / 2
    svg.add(svg.rect(0, 0, W, top_h, 0, C["bg"], name="Topbar / фон"))
    svg.add(svg.rect(18, cy - 8, 16, 16, 6, "url(#logoGrad)", filt="logoShadow", name="Topbar / Logo dot 16x16 r6 gradient"))
    svg.add(svg.text(44, cy, "Орфография ЕГЭ", bsize, 800, C["ink"], "start", ls=-0.2, name="Topbar / Brand 18px ExtraBold"))
    # справа: streak, затем Сбросить (gap 10)
    gw = text_w("Сбросить", gsize, 600) + 28 if not mobile else text_w("Сбросить", gsize, 600) + 22
    # streak: иконка пламени (вместо 🔥) + gap 4 + число, padding 8px 14px (mobile 7px 11px)
    sp_pad = 11 if mobile else 14
    sw_ = 15 + 4 + text_w(str(streak), ssize, 800) + sp_pad * 2
    gx = W - 18 - gw; sx = gx - 10 - sw_
    svg.add(svg.rect(sx, 14, sw_, streak_h, 999, C["warnBg"], name="Topbar / Streak pill"))
    svg.add(svg.flame(sx + sp_pad, 14 + (streak_h - 15) / 2, 15))
    svg.add(svg.text(sx + sp_pad + 15 + 4, 14 + streak_h/2, str(streak), ssize, 800, C["streak"], "start", name="Topbar / Streak text"))
    svg.add(svg.rect(gx, 14 + (streak_h - ghost_h)/2, gw, ghost_h, 999, C["white"], C["line"], 1, name="Topbar / Ghost button Сбросить"))
    svg.add(svg.text(gx + gw/2, 14 + (streak_h - ghost_h)/2 + ghost_h/2, "Сбросить", gsize, 600, C["muted"], "middle", name="Topbar / Сбросить text"))
    svg.add(svg.rect(0, top_h, W, 1, 0, C["line"], opacity="0.7", name="Topbar / border-bottom"))
    return top_h + 1

def draw_tabs(svg, y, active_id, x0=18):
    """nav.tabs: padding 14px 18px 6px, gap 8, overflow-x:auto."""
    x = x0; ty = y + 14; h = 14*1.42 + 18
    for tid, label in TABS:
        active = (str(tid) == str(active_id)) if active_id is not None else False
        w = text_w(label, 14, 600) + 32
        if active:
            svg.add(svg.rect(x, ty, w, h, 999, C["accent"], C["accent"], 1, filt="tabShadow", name=f"Tabs / {label} (active)"))
            svg.add(svg.text(x + w/2, ty + h/2, label, 14, 600, C["white"], "middle", name=f"Tabs / {label} text"))
        else:
            svg.add(svg.rect(x, ty, w, h, 999, C["white"], C["line"], 1, name=f"Tabs / {label}"))
            svg.add(svg.text(x + w/2, ty + h/2, label, 14, 600, C["muted"], "middle", name=f"Tabs / {label} text"))
        x += w + 8
    return ty + h + 6

def draw_root_filters(svg, x, y, inner_w, active="all"):
    """section.root-filters (только задания all/9): лейбл 13px/700 muted, чипсы 7px 12px r999."""
    svg.add(svg.text(x, y + 9, "Корни · задание 9", 13, 700, C["muted"], "start", name="RootFilters / label"))
    oy = y + 18 + 8
    cx = x; max_x = x + inner_w; row_h = 13*1.42 + 14
    rows = 1
    for oid, label in ROOT_OPTIONS:
        w = text_w(label, 13, 600) + 24
        if cx + w > max_x and cx > x:
            cx = x; oy += row_h + 7; rows += 1
        is_active = (oid == active)
        fill = C["accentSoft"] if is_active else C["white"]
        stroke = C["accent"] if is_active else C["line"]
        tc = C["accentH"] if is_active else C["muted"]
        svg.add(svg.rect(cx, oy, w, row_h, 999, fill, stroke, 1, name=f"RootFilters / {label}" + (" (active)" if is_active else "")))
        svg.add(svg.text(cx + w/2, oy + row_h/2, label, 13, 600, tc, "middle", name=f"RootFilters / {label} text"))
        cx += w + 7
    # section margin-bottom 14
    return oy + row_h + 14

def draw_mode_banner(svg, x, y, w):
    """div.mode-banner: #FFF7ED / #FED7AA, r14, padding 10px 16px."""
    h = 14*1.42 + 20
    svg.add(svg.rect(x, y, w, h, 14, C["warnBg"], C["warnBorder"], 1, name="ModeBanner / Работа над ошибками"))
    svg.add(svg.wrench(x + 16, y + (h - 16) / 2, 16, C["warnText"]))
    svg.add(svg.text(x + 16 + 22, y + h/2, "Режим «Работа над ошибками»", 14, 600, C["warnText"], "start", name="ModeBanner / text"))
    tw = text_w("Выйти", 14, 700)
    svg.add(svg.text(x + w - 16 - tw/2, y + h/2, "Выйти", 14, 700, C["warnText"], "middle", name="ModeBanner / Выйти (underline)"))
    svg.add(svg.line(x + w - 16 - tw, y + h/2 + 9, x + w - 16, y + h/2 + 9, C["warnText"], 1.4))
    return y + h + 16  # margin-bottom 16

SLOT_STYLE = {
    "empty":   (C["slotBg"], C["slotBorder"], C["accent"], ""),
    "filled":  (C["accentSoft"], C["accent"], C["accent"], ""),
    "correct": (C["okBg"], C["ok"], C["ok"], ""),
    "wrong":   (C["badBg"], C["bad"], C["bad"], " (shake-анимация в сайте)"),
}

def draw_word(svg, cx_center, y_top, parts, slots, mobile=False):
    """Слово: сегменты 42px/700 (mobile 32px), слоты min36 h54 r14 border2 (mobile min30 h46)."""
    wsize = 32 if mobile else 42
    ssize = 27 if mobile else 34
    sh = 46 if mobile else 54
    smin = 30 if mobile else 36
    smarg = 2 if mobile else 3
    pad = 8
    # ширина всего слова
    total = 0.0; items = []
    for i, part in enumerate(parts):
        if part:
            pw = text_w(part, wsize, 700, ls=0.5)
            items.append(("seg", part, pw)); total += pw
        if i < len(slots):
            letter = slots[i].get("letter", "")
            swd = max(smin, text_w(letter, ssize, 800) + pad*2 if letter else smin)
            items.append(("slot", slots[i], swd)); total += swd + smarg*2
    # gap:1px между flex-элементами — пренебрегаем (1px), центрируем по total
    x = cx_center - total/2
    baseline = y_top + sh - 7
    for kind, val, wd in items:
        if kind == "seg":
            svg.add(svg.text(x, baseline - ssize*0.18, val, wsize, 700, C["ink"], "start", ls=0.5, name="Card / Word segment", text_len=wd))
            x += wd
        else:
            st = val.get("state", "empty"); letter = val.get("letter", "")
            fill, stroke, tc, note = SLOT_STYLE[st]
            sx = x + smarg
            svg.add(svg.rect(sx, y_top, wd, sh, 14, fill, stroke, 2, name=f"Card / Slot ({st}){note}"))
            if letter:
                svg.add(svg.text(sx + wd/2, y_top + sh/2, letter, ssize, 800, tc, "middle", name=f"Card / Slot letter ({st})"))
            x += wd + smarg*2
    return y_top + sh

def draw_card(svg, x, y, w, badge, parts, slots, mode, mobile=False):
    """
    section.card: r24 (mobile 20), padding 38/28/34 (mobile 30/16/26), центр.
    mode = {type:'question', choices:[...], hint:str}
         | {type:'feedback', ok:bool, answer:str, rule:str}
    Возвращает y низа карточки.
    """
    pad_t, pad_x, pad_b = (30, 16, 26) if mobile else (38, 28, 34)
    radius = 20 if mobile else 24
    inner_w = w - pad_x*2
    cx = x + w/2
    # предрасчёт высоты
    badge_h = 14*1.42 + 12
    word_h = 46 if mobile else 54
    content_h = pad_t + badge_h + 22 + word_h
    if mode["type"] == "question":
        content_h += 30 + 62
        hint_lines = wrap(mode["hint"], inner_w, 14, 400)
        content_h += 18 + len(hint_lines) * (14*1.55)
    else:
        rule_lines = wrap(mode["rule"], min(460, inner_w - 40), 15, 400)
        ans_size = 26 if mobile else 32
        fb_h = 22 + (20*1.42 + 6) + (8 + ans_size*1.42 + 8) + len(rule_lines)*(15*1.55) + 22
        content_h += 26 + fb_h + 26 + 60
    card_h = content_h + pad_b
    svg.add(svg.rect(x, y, w, card_h, radius, C["card"], filt="cardShadow", name="Card / карточка r24"))
    cy = y + pad_t
    # бейдж
    bw = text_w(badge, 14, 700) + 30
    svg.add(svg.rect(cx - bw/2, cy, bw, badge_h, 999, C["accentSoft"], name="Card / Badge"))
    svg.add(svg.text(cx, cy + badge_h/2, badge, 14, 700, C["accent"], "middle", name="Card / Badge text"))
    cy += badge_h + 22
    cy = draw_word(svg, cx, cy, parts, slots, mobile)
    if mode["type"] == "question":
        cy += 30
        # кнопки вариантов: min66x62 (mobile min58), font 22 (mobile 20), padding 0 22/18, gap 12, r14 border2
        ch = 58 if mobile else 62
        cfs = 20 if mobile else 22
        cmin = 58 if mobile else 66
        cpad = 18 if mobile else 22
        widths = [max(cmin, text_w(c, cfs, 700) + cpad*2) for c in mode["choices"]]
        gap = 12
        total_w = sum(widths) + gap*(len(widths)-1)
        bx = cx - total_w/2
        for lab, bw2 in zip(mode["choices"], widths):
            svg.add(svg.rect(bx, cy, bw2, ch, 14, C["white"], C["line"], 2, name=f"Card / Choice '{lab}'"))
            svg.add(svg.text(bx + bw2/2, cy + ch/2, lab, cfs, 700, C["ink"], "middle", name=f"Card / Choice '{lab}' text"))
            bx += bw2 + gap
        cy += ch + 18
        for ln in hint_lines:
            svg.add(svg.text(cx, cy + 7, ln, 14, 400, C["muted"], "middle", name="Card / Hint"))
            cy += 14*1.55
    else:
        cy += 26
        ok = mode["ok"]
        fb_fill = C["okBg"] if ok else C["badBg"]
        st_color = C["ok"] if ok else C["bad"]
        status = "✓ Верно!" if ok else "✗ Ошибка"
        ans_size = 26 if mobile else 32
        rule_lines = wrap(mode["rule"], min(460, inner_w - 40), 15, 400)
        fb_h = 22 + (20*1.42 + 6) + (8 + ans_size*1.42 + 8) + len(rule_lines)*(15*1.55) + 22
        svg.add(svg.rect(x + pad_x, cy, inner_w, fb_h, 18, fb_fill, name=f"Card / Feedback ({'ok' if ok else 'bad'})"))
        fy = cy + 22
        svg.add(svg.text(cx, fy + 10, status, 20, 800, st_color, "middle", name="Card / Feedback status"))
        fy += 20*1.42 + 6 + 8
        svg.add(svg.text(cx, fy + ans_size/2, mode["answer"], ans_size, 800, C["ink"], "middle", ls=1, name="Card / Feedback answer"))
        fy += ans_size*1.42 + 8
        for ln in rule_lines:
            svg.add(svg.text(cx, fy + 7.5, ln, 15, 400, C["muted"], "middle", name="Card / Feedback rule"))
            fy += 15*1.55
        cy += fb_h + 26
        # кнопка Дальше →
        nw = text_w("Дальше →", 18, 700) + 72
        svg.add(svg.rect(cx - nw/2, cy, nw, 60, 14, C["accent"], filt="btnShadow", name="Card / Button Дальше →"))
        svg.add(svg.text(cx, cy + 30, "Дальше →", 18, 700, C["white"], "middle", name="Card / Дальше text"))
        cy += 60
    return y + card_h

def draw_errbox(svg, x, y, w, count):
    """div.errbox > button.errbtn: dashed border, r16, padding 16/20, disabled opacity .5 при 0."""
    h = 15*1.42 + 32
    disabled = (count == 0)
    op = ' opacity="0.5"' if disabled else ""
    svg.add(f'<g{op} data-name="ErrBox / Работа над ошибками' + (' (disabled, opacity .5)' if disabled else '') + '">')
    svg.add(svg.rect(x, y, w, h, 16, C["white"], C["line"], 1, dash="7 5", name="ErrBox / кнопка dashed"))
    label = "Работа над ошибками"
    cnt_label = str(count)
    lw = text_w(label, 15, 700); cw = text_w(cnt_label, 15, 800) + 20; chh = 15*1.42 + 4
    total = 15 + 8 + lw + 8 + cw
    tx = x + w/2 - total/2
    svg.add(svg.wrench(tx, y + (h - 15) / 2, 15, C["ink"]))
    svg.add(svg.text(tx + 15 + 8, y + h/2, label, 15, 700, C["ink"], "start", name="ErrBox / label"))
    tx = tx + 15 + 8 + lw
    svg.add(svg.rect(tx + 8, y + h/2 - chh/2, cw, chh, 999, C["badBg"], name="ErrBox / counter pill"))
    svg.add(svg.text(tx + 8 + cw/2, y + h/2, cnt_label, 15, 800, C["bad"], "middle", name="ErrBox / counter"))
    svg.add("</g>")
    return y + h

def build_screen(title, W, active_tab, streak, err_count, badge, parts, slots, mode,
                 mobile=False, show_root=False, root_active="all", training=False):
    svg = Svg(title)
    svg.add(svg.rect(0, 0, W, 2000, 0, C["bg"], name="Background #F7F8FA"))
    y = draw_topbar(svg, W, streak, mobile)
    y = draw_tabs(svg, y, None if training else active_tab)
    # main.app: max-width 680, padding 12px 16px 48px
    if mobile:
        inner_x, inner_w = 16, W - 32
    else:
        app_w = min(680, W); inner_x = (W - app_w)/2 + 16; inner_w = app_w - 32
    y += 12
    if show_root and not training:
        y = draw_root_filters(svg, inner_x, y, inner_w, root_active)
    if training:
        y += 6
        y = draw_mode_banner(svg, inner_x, y, inner_w)
    card_bottom = draw_card(svg, inner_x, y, inner_w, badge, parts, slots, mode, mobile)
    y = draw_errbox(svg, inner_x, card_bottom + 22, inner_w, err_count)
    total_h = y + 48
    # фон на всю высоту — перерисуем первым элементом нельзя (уже добавлен), но rect 2000 перекроет?
    # Поэтому: фон уже первым rect высотой 2000; обрежем viewBox — лишнее обрежется при импорте как фрейм.
    return svg.render(W, total_h).replace('height="2000"', f'height="{int(total_h)}"')

HINT = "Выбери букву или сочетание мышью. Одиночные буквы можно вводить с клавиатуры"

def screen(name, **kw):
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f: f.write(build_screen(**kw))
    print("wrote", name)

# ============================= ЭКРАНЫ 01–08 =============================
# 01 — начальное состояние: Все задания, корни видны (Все типы), пустые слоты, ошибка-кнопка disabled
screen("01_Desktop_Initial-Question.svg",
    title="01 · Орфография ЕГЭ — начальный экран (вопрос)", W=1440, active_tab="all", streak=0, err_count=0,
    badge="Задание 9", parts=["в", "н", "грет"],
    slots=[{"state": "empty"}, {"state": "empty"}],
    mode={"type": "question", "choices": ["а", "и", "е"], "hint": HINT}, show_root=True)

# 02 — первый слот заполнен
screen("02_Desktop_Filled-Slot.svg",
    title="02 · Орфография ЕГЭ — слот заполнен", W=1440, active_tab="all", streak=0, err_count=0,
    badge="Задание 9", parts=["в", "н", "грет"],
    slots=[{"state": "filled", "letter": "и"}, {"state": "empty"}],
    mode={"type": "question", "choices": ["а", "и", "е"], "hint": HINT}, show_root=True)

# 03 — верно
screen("03_Desktop_Correct-Feedback.svg",
    title="03 · Орфография ЕГЭ — верно", W=1440, active_tab="all", streak=1, err_count=0,
    badge="Задание 9", parts=["в", "н", "грет"],
    slots=[{"state": "correct", "letter": "и"}, {"state": "correct", "letter": "е"}],
    mode={"type": "feedback", "ok": True, "answer": "винегрет",
          "rule": "Словарное слово, запомнить: винегрет."}, show_root=True)

# 04 — ошибка (в слотах сайт показывает правильные буквы красным — см. wordHTML())
screen("04_Desktop_Wrong-Feedback.svg",
    title="04 · Орфография ЕГЭ — ошибка", W=1440, active_tab="all", streak=0, err_count=1,
    badge="Задание 9", parts=["в", "н", "грет"],
    slots=[{"state": "wrong", "letter": "и"}, {"state": "wrong", "letter": "е"}],
    mode={"type": "feedback", "ok": False, "answer": "винегрет",
          "rule": "Словарное слово, запомнить: винегрет."}, show_root=True)

# 05 — режим «Работа над ошибками»: баннер, бейдж, ни один таб не активен, корни скрыты
screen("05_Desktop_Error-Training-Mode.svg",
    title="05 · Орфография ЕГЭ — работа над ошибками", W=1440, active_tab=None, streak=0, err_count=3,
    badge="Работа над ошибками", parts=["з", "мля"],
    slots=[{"state": "empty"}],
    mode={"type": "question", "choices": ["е", "и"], "hint": HINT}, training=True)

# 06 — задание 15, Н/НН: широкая кнопка «нн»
screen("06_Desktop_Task15-NN.svg",
    title="06 · Орфография ЕГЭ — задание 15 (Н/НН)", W=1440, active_tab=15, streak=0, err_count=1,
    badge="Задание 15", parts=["стекля", "ый"],
    slots=[{"state": "empty"}],
    mode={"type": "question", "choices": ["н", "нн"], "hint": HINT})

# 07 — мобильный вопрос (≤480px токены), табы прокручиваются по горизонтали
screen("07_Mobile-390_Task10-Question.svg",
    title="07 · Орфография ЕГЭ — mobile 390, задание 10", W=390, active_tab=10, streak=0, err_count=0,
    badge="Задание 10", parts=["пр", "клеить"],
    slots=[{"state": "empty"}],
    mode={"type": "question", "choices": ["е", "и"], "hint": HINT}, mobile=True)

# 08 — мобильный верно, задание 11
screen("08_Mobile-390_Task11-Correct.svg",
    title="08 · Орфография ЕГЭ — mobile 390, верно", W=390, active_tab=11, streak=2, err_count=0,
    badge="Задание 11", parts=["звоноч", "к"],
    slots=[{"state": "correct", "letter": "е"}],
    mode={"type": "feedback", "ok": True, "answer": "звоночек",
          "rule": "-ек-/-ик-: если гласная выпадает (беглая) — ек (звоночек)."}, mobile=True)

# ============================= ЭКРАН 09 — TOKENS & COMPONENTS =============================
def build_tokens():
    W = 1440; PAD = 48
    svg = Svg("09 · Орфография ЕГЭ — Design Tokens & Components")
    svg.add(svg.rect(0, 0, W, 3000, 0, C["bg"], name="Background #F7F8FA"))
    y = 44
    svg.add(svg.rect(PAD, y + 2, 20, 20, 7, "url(#logoGrad)", filt="logoShadow", name="Logo dot"))
    svg.add(svg.text(PAD + 30, y + 12, "Орфография ЕГЭ — токены и компоненты", 26, 800, C["ink"], "start", ls=-0.3, name="Title"))
    y += 38
    svg.add(svg.text(PAD, y + 10, "Макет переноса сайта index.html в Figma · шрифт Inter · база 1672 слова (задания 9/10/11/12/15) · эмодзи заменены векторными иконками", 14, 400, C["muted"], "start", name="Subtitle"))
    y += 36

    def section(t):
        nonlocal y
        y += 14
        svg.add(svg.text(PAD, y + 10, t, 17, 800, C["ink"], "start", name=f"Section / {t}"))
        y += 28

    def label(t, x=PAD):
        svg.add(svg.text(x, y + 8, t, 12, 700, C["muted"], "start", name=f"Label / {t}"))

    # ---- Цвета ----
    section("Цвета")
    colors = [
        ("bg", "фон страницы", "#F7F8FA"), ("card", "карточка", "#FFFFFF"),
        ("ink", "текст, toast", "#1E293B"), ("muted", "вторичный текст", "#64748B"),
        ("line", "бордеры", "#E2E8F0"), ("accent", "primary, активный таб", "#6366F1"),
        ("accentH", "hover primary", "#4F46E5"), ("accentSoft", "badge, filled-слот", "#EEF2FF"),
        ("logo gradient 135°", "#6366F1 → #A5B4FC", "url(#logoGrad)"),
        ("ok", "верно", "#10B981"), ("okBg", "верно · фон", "#ECFDF5"),
        ("bad", "ошибка", "#F43F5E"), ("badBg", "ошибка · фон", "#FFF1F2"),
        ("warnBg", "streak и баннер · фон", "#FFF7ED"), ("warnBorder / warnText", "баннер", "#FED7AA / #C2410C"),
        ("streak", "серия ответов", "#EA580C"), ("slotBg", "пустой слот", "#EEF0F6"),
        ("slotBorder", "пустой слот · бордер", "#E5E9F2"),
    ]
    colw = (W - PAD * 2) // 3
    for i, (nm_, role, hexv) in enumerate(colors):
        cx = PAD + (i % 3) * colw; cy_ = y + (i // 3) * 52
        fill = hexv if hexv.startswith("url") else hexv.split("/")[0].strip()
        stroke = C["line"] if fill in ("#FFFFFF", "#F7F8FA", "#EEF2FF", "#ECFDF5", "#FFF1F2", "#FFF7ED", "#EEF0F6") else "none"
        svg.add(svg.rect(cx, cy_, 54, 36, 8, fill, stroke, 1, name=f"Color / {nm_}"))
        svg.add(svg.text(cx + 66, cy_ + 12, nm_, 13, 700, C["ink"], "start", name=f"Color / {nm_} name"))
        svg.add(svg.text(cx + 66, cy_ + 29, role, 12, 400, C["muted"], "start", name=f"Color / {nm_} role"))
        svg.add(svg.text(cx + colw - 16, cy_ + 18, hexv if not hexv.startswith("url") else "#6366F1 → #A5B4FC", 12, 600, C["muted"], "end", name=f"Color / {nm_} hex"))
    y += ((len(colors) + 2) // 3) * 52 + 8

    # ---- Типографика ----
    section("Типографика — Inter")
    typo = [
        ("Brand «Орфография ЕГЭ»", "ExtraBold 800 · 18px · tracking −0.2px (mobile 16px)"),
        ("Бейдж «Задание N»", "Bold 700 · 14px · #6366F1 на #EEF2FF · padding 6px 15px · r999"),
        ("Табы / чипсы корней", "SemiBold 600 · 14px / 13px · padding 9px 16px / 7px 12px · r999 · gap 8 / 7px"),
        ("Слово с пропусками", "Bold 700 · 42px · letter-spacing 0.5px · lh 1.1 (mobile 32px)"),
        ("Слот буквы", "ExtraBold 800 · 34px (mobile 27px) · min 36×54 r14 border 2px (mobile 30×46)"),
        ("Кнопки вариантов", "Bold 700 · 22px (mobile 20px) · min 66×62, padding 0 22px (mobile 58×58 / 0 18px) · r14 border 2px"),
        ("Feedback", "статус ExtraBold 800 · 20px · ответ ExtraBold 800 · 32px ls 1px (mobile 26px) · правило Regular 400 · 15px lh 1.55 muted max-width 460px"),
        ("Подсказка под вариантами", "Regular 400 · 14px · #64748B"),
        ("Кнопка «Дальше →»", "Bold 700 · 18px · min-height 60px · padding 0 36px · r14 · тень accent"),
        ("Toast", "Medium 500 · 14px · белый на #1E293B · padding 12px 20px · r12 · снизу по центру, 2.2 c"),
    ]
    for lab, spec in typo:
        svg.add(svg.text(PAD, y + 10, lab, 13, 600, C["muted"], "start", name=f"Type / {lab}"))
        svg.add(svg.text(PAD + 330, y + 10, spec, 13, 400, C["ink"], "start", name=f"Type / {lab} spec"))
        y += 26
    y += 10

    # ---- Компоненты: табы ----
    section("Компоненты и состояния")
    label("Табы — nav.tabs (активен «Задание 9»); в режиме ошибок активен только режим-баннер, ни один таб")
    y += 22
    y = draw_tabs(svg, y, 9, x0=PAD)
    y += 6
    label("Фильтр корней задания 9 — активен «Словарные» (на стартовом экране активен «Все типы»)")
    y += 24
    y = draw_root_filters(svg, PAD, y, 760, "dictionary")
    y += 8

    # ---- Бейдж, streak, ghost, slots, choices ----
    bx = PAD
    label("Бейдж"); svg.add(svg.text(bx + 260, y + 8, "Серия (streak)", 12, 700, C["muted"], "start"))
    svg.add(svg.text(bx + 470, y + 8, "Ghost «Сбросить»: обычный / hover", 12, 700, C["muted"], "start"))
    y += 20
    bw_ = text_w("Задание 9", 14, 700) + 30; bh_ = 14*1.42 + 12
    svg.add(svg.rect(bx, y, bw_, bh_, 999, C["accentSoft"], name="Comp / Badge"))
    svg.add(svg.text(bx + bw_/2, y + bh_/2, "Задание 9", 14, 700, C["accent"], "middle"))
    sw2 = 15 + 4 + text_w("3", 15, 800) + 28; sh2 = 15*1.42 + 16
    svg.add(svg.rect(bx + 260, y - 3, sw2, sh2, 999, C["warnBg"], name="Comp / Streak pill"))
    svg.add(svg.flame(bx + 260 + 14, y - 3 + (sh2 - 15)/2, 15))
    svg.add(svg.text(bx + 260 + 14 + 19, y - 3 + sh2/2, "3", 15, 800, C["streak"], "start"))
    gw2 = text_w("Сбросить", 14, 600) + 28
    svg.add(svg.rect(bx + 470, y, gw2, sh2, 999, C["white"], C["line"], 1, name="Comp / Ghost"))
    svg.add(svg.text(bx + 470 + gw2/2, y + sh2/2, "Сбросить", 14, 600, C["muted"], "middle"))
    svg.add(svg.rect(bx + 470 + gw2 + 12, y, gw2, sh2, 999, C["white"], C["bad"], 1, name="Comp / Ghost hover"))
    svg.add(svg.text(bx + 470 + gw2 + 12 + gw2/2, y + sh2/2, "Сбросить", 14, 600, C["bad"], "middle"))
    y += sh2 + 26

    label("Слоты: пустой / заполненный / верный / ошибочный (в ошибке сайт показывает правильную букву красным)")
    y += 18
    y = draw_word(svg, PAD + 270, y, ["в", "н", "г", "р", "т"],
                  [{"state": "empty"}, {"state": "filled", "letter": "и"},
                   {"state": "correct", "letter": "е"}, {"state": "wrong", "letter": "а"}], mobile=False)
    y += 28

    label("Кнопки вариантов: обычный / hover / «нн» (ширина по контенту)")
    y += 18
    cx = PAD
    for lab, hover, wide in [("а", False, False), ("е", True, False), ("нн", False, True)]:
        wch = max(66, text_w(lab, 22, 700) + 44)
        stroke = C["accent"] if hover else C["line"]; tc = C["accent"] if hover else C["ink"]
        svg.add(svg.rect(cx, y, wch, 62, 14, C["white"], stroke, 2, filt="btnShadow" if hover else "", name=f"Comp / Choice {lab}{' hover' if hover else ''}"))
        svg.add(svg.text(cx + wch/2, y + 31, lab, 22, 700, tc, "middle"))
        svg.add(svg.text(cx + wch/2, y + 62 + 16, "hover" if hover else ("для Н/НН" if wide else "обычный"), 11, 400, C["muted"], "middle"))
        cx += wch + 12
    y += 62 + 30

    label("Основная кнопка: обычная / hover")
    y += 18
    nw2 = text_w("Дальше →", 18, 700) + 72
    svg.add(svg.rect(PAD, y, nw2, 60, 14, C["accent"], filt="btnShadow", name="Comp / Next"))
    svg.add(svg.text(PAD + nw2/2, y + 30, "Дальше →", 18, 700, C["white"], "middle"))
    svg.add(svg.rect(PAD + nw2 + 16, y, nw2, 60, 14, C["accentH"], name="Comp / Next hover"))
    svg.add(svg.text(PAD + nw2 + 16 + nw2/2, y + 30, "Дальше →", 18, 700, C["white"], "middle"))
    svg.add(svg.text(PAD + nw2 + 16 + nw2/2, y + 60 + 16, "hover: #4F46E5", 11, 400, C["muted"], "middle"))
    y += 60 + 26

    label("Кнопка «Работа над ошибками»: включена (3) / выключена (0, opacity .5)")
    y += 14
    y1 = draw_errbox(svg, PAD, y, 520, 3)
    draw_errbox(svg, PAD + 544, y, 520, 0)
    y = y1 + 26

    label("Режим-баннер и Toast-уведомления")
    y += 20
    by = draw_mode_banner(svg, PAD, y, 648)
    # toast 1
    t1 = "Прогресс сброшен"; tw1 = text_w(t1, 14, 500) + 20 + 6 + 14 + 20
    svg.add(svg.rect(PAD + 680, y + 2, tw1, 14*1.42 + 24, 12, C["ink"], filt="toastShadow", name="Comp / Toast 1"))
    svg.add(svg.text(PAD + 680 + 20, y + 2 + (14*1.42 + 24)/2, t1, 14, 500, C["white"], "start"))
    svg.add(svg.rotate(PAD + 680 + 20 + text_w(t1, 14, 500) + 6, y + 2 + (14*1.42 + 24 - 14)/2, 14, C["white"]))
    t2 = "Пока нет ошибок — тренируйся дальше!"
    tw2 = text_w(t2, 14, 500) + 40
    svg.add(svg.rect(PAD + 680, y + 2 + 14*1.42 + 24 + 10, tw2, 14*1.42 + 24, 12, C["ink"], filt="toastShadow", name="Comp / Toast 2"))
    svg.add(svg.text(PAD + 680 + 20, y + 2 + 14*1.42 + 24 + 10 + (14*1.42 + 24)/2, t2, 14, 500, C["white"], "start"))
    toast2_bottom = y + 2 + 14*1.42 + 24 + 10 + (14*1.42 + 24)
    y = max(by, toast2_bottom) + 6

    label("Feedback: верно / ошибка")
    y += 20
    fbw = 648; fbh = 22 + (20*1.42 + 6) + (8 + 32*1.42 + 8) + 15*1.55 + 22
    for i, (ok_, ans, rule) in enumerate([(True, "винегрет", "Словарное слово, запомнить: винегрет."),
                                          (False, "кошечка", "В суффиксах -ечк-/-ичк-: кошечка.")]):
        fx = PAD + i * (fbw + 24)
        svg.add(svg.rect(fx, y, fbw, fbh, 18, C["okBg"] if ok_ else C["badBg"], name=f"Comp / Feedback {'ok' if ok_ else 'bad'}"))
        svg.add(svg.text(fx + fbw/2, y + 22 + 10, "✓ Верно!" if ok_ else "✗ Ошибка", 20, 800, C["ok"] if ok_ else C["bad"], "middle"))
        svg.add(svg.text(fx + fbw/2, y + 22 + 20*1.42 + 6 + 8 + 16, ans, 32, 800, C["ink"], "middle", ls=1))
        svg.add(svg.text(fx + fbw/2, y + 22 + 20*1.42 + 6 + 8 + 32*1.42 + 8 + 7, rule, 15, 400, C["muted"], "middle"))
    y += fbh + 30

    section("Заметки по макету и логике")
    notes = [
        "База: 1672 слова — задание 9: 792 (словарные 544 · проверяемые 111 · чередующиеся 137), задания 10 / 11 / 12 / 15 — по 220 слов.",
        "Карточка: вопрос → слоты заполняются по порядку слева направо → «✓ Верно!» / «✗ Ошибка» + правильный ответ и правило + кнопка «Дальше →».",
        "Клавиатура: одиночные буквы вводятся с клавиатуры; Enter или пробел — «Дальше». Многосимвольные варианты (нн, пре/при) — кликом.",
        "Ошибка добавляет слово в «Работу над ошибками» (localStorage: ege_errors); верный ответ в этом режиме убирает его. Серия: ege_streak/ege_best.",
        "Контейнер .app: max-width 680px, padding 12px 16px 48px. Карточка r24, padding 38px 28px 34px, тень 0 18px 40px −16px rgba(30,41,59,.16).",
        "Брейкпоинт ≤480px: карточка r20 padding 30px 16px 26px, слово 32px, слот 30×46 / 27px, варианты 58×58 / 20px, ответ 26px (экраны 07–08).",
        "Hover: варианты и primary-кнопка приподнимаются на 1–2px с тенью; «Сбросить» при hover — красная граница и текст (#F43F5E).",
    ]
    for t in notes:
        svg.add(svg.text(PAD, y + 10, "•  " + t, 13, 400, C["ink"], "start", name="Note"))
        y += 24
    y += 36
    total_h = y
    return svg.render(W, total_h).replace('height="3000"', f'height="{int(total_h)}"')

with open(os.path.join(OUT, "09_Design-Tokens-Components.svg"), "w", encoding="utf-8") as f:
    f.write(build_tokens())
print("wrote 09_Design-Tokens-Components.svg")
print("screens 01-09 done")
