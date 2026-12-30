/*
 * «Орфография ЕГЭ» — генератор макета для Figma (плагин, plain JS, без сборки).
 *
 * Что делает: создаёт страницу «Орфография ЕГЭ — Mockup» и рисует 9 фреймов
 * (экраны 01–08 + токены/компоненты 09) настоящими редактируемыми слоями Figma:
 * текст Inter, прямоугольники с заливками/обводками/тенями, те же размеры,
 * цвета и состояния, что в index.html сайта.
 *
 * Как запустить: открыть/создать файл Figma → Plugins → Development →
 *   Import plugin from manifest… → выбрать этот manifest.json → запустить плагин.
 */
const C = {
  bg: 'F7F8FA', card: 'FFFFFF', ink: '1E293B', muted: '64748B', line: 'E2E8F0',
  accent: '6366F1', accentH: '4F46E5', accentSoft: 'EEF2FF',
  ok: '10B981', okBg: 'ECFDF5', bad: 'F43F5E', badBg: 'FFF1F2',
  warnBg: 'FFF7ED', warnBorder: 'FED7AA', warnText: 'C2410C', streak: 'EA580C',
  slotBg: 'EEF0F6', slotBorder: 'E5E9F2', white: 'FFFFFF',
};
const LH = 1.42; // line-height в макете (как обычный line-height Inter в браузере)
const HINT = 'Выбери букву или сочетание мышью. Одиночные буквы можно вводить с клавиатуры';

function rgb(hex) {
  const v = parseInt(hex, 16);
  return { r: ((v >> 16) & 255) / 255, g: ((v >> 8) & 255) / 255, b: (v & 255) / 255 };
}
function solid(hex, opacity) {
  const c = rgb(hex); const p = { type: 'SOLID', color: c };
  if (opacity !== undefined) p.opacity = opacity;
  return [p];
}
function shadow(hex, a, dx, dy, radius, spread) {
  return {
    type: 'DROP_SHADOW', color: { r: rgb(hex).r, g: rgb(hex).g, b: rgb(hex).b, a },
    offset: { x: dx, y: dy }, radius, spread: spread || 0, visible: true, blendMode: 'NORMAL',
  };
}
const SHADOWS = {
  card: [shadow(C.ink, 0.16, 0, 18, 20, -4), shadow(C.ink, 0.08, 0, 6, 7, 0)],
  tabActive: [shadow(C.accent, 0.55, 0, 8, 9, -4)],
  btn: [shadow(C.accent, 0.6, 0, 10, 11, -2)],
  toast: [shadow(C.ink, 0.4, 0, 12, 15, 0)],
  logo: [shadow(C.accent, 0.6, 0, 2, 4, 0)],
  choiceHover: [shadow(C.accent, 0.45, 0, 10, 10, -2)],
};

function rect(parent, x, y, w, h, r, fillHex, strokeHex, sw, name, opts) {
  opts = opts || {};
  const node = figma.createRectangle();
  node.name = name || 'Rectangle';
  node.resize(w, h); node.x = x; node.y = y;
  node.cornerRadius = Math.min(r, Math.min(w, h) / 2 + 0.01) === r ? r : Math.min(r, Math.min(w, h) / 2);
  if (opts.gradient) {
    node.fills = [{
      type: 'GRADIENT_LINEAR',
      gradientTransform: [[0.7071, 0.7071, 0], [-0.7071, 0.7071, 0]],
      gradientStops: [
        { position: 0, color: { r: 0.388, g: 0.4, b: 0.945, a: 1 } },
        { position: 1, color: { r: 0.647, g: 0.706, b: 0.988, a: 1 } },
      ],
    }];
  } else if (fillHex) {
    node.fills = solid(fillHex, opts.opacity !== undefined && fillHex === null ? opts.opacity : undefined);
  } else {
    node.fills = [];
  }
  if (strokeHex) {
    node.strokes = solid(strokeHex); node.strokeWeight = sw || 1;
    if (opts.dash) { try { node.dashPattern = opts.dash; } catch (e) { /* старая версия API */ } }
    if (opts.opacity !== undefined) node.opacity = opts.opacity;
  } else {
    node.strokes = [];
    if (opts.opacity !== undefined) node.opacity = opts.opacity;
  }
  if (opts.shadow) node.effects = SHADOWS[opts.shadow];
  parent.appendChild(node);
  return node;
}

/* Текст: x,y — центр по вертикали; anchor: 'left' | 'center'.
   opts: ls (letter-spacing px), lh (множитель), width (фикс. ширина бокса, перенос), align. */
function text(parent, x, yCenter, str, size, style, colorHex, anchor, opts) {
  opts = opts || {};
  const t = figma.createText();
  t.name = opts.name || ('Text: ' + str);
  t.fontName = { family: 'Inter', style };
  t.fontSize = size;
  t.lineHeight = { type: 'PIXELS', value: size * (opts.lh || LH) };
  if (opts.ls) t.letterSpacing = { type: 'PIXELS', value: opts.ls };
  t.fills = solid(colorHex);
  t.characters = str;
  parent.appendChild(t);
  if (opts.width) {
    t.textAutoResize = 'HEIGHT';
    t.resize(opts.width, Math.max(t.height, size * (opts.lh || LH)));
    t.textAlignHorizontal = opts.align || 'CENTER';
  } else {
    t.textAutoResize = 'WIDTH_AND_HEIGHT';
  }
  if (anchor === 'center') t.x = x - t.width / 2; else t.x = x;
  t.y = yCenter - t.height / 2;
  return t;
}
/* Измерить ширину строки временным текстовым узлом (для пиллов/кнопок). */
function measure(parent, str, size, style, ls) {
  const t = figma.createText();
  t.fontName = { family: 'Inter', style }; t.fontSize = size;
  t.lineHeight = { type: 'PIXELS', value: size * LH };
  if (ls) t.letterSpacing = { type: 'PIXELS', value: ls };
  t.characters = str; t.textAutoResize = 'WIDTH_AND_HEIGHT';
  parent.appendChild(t);
  const w = t.width, h = t.height;
  t.remove();
  return { w, h };
}
/* Пилл/кнопка слева направо от xLeft: возвращает {w,h}. */
function pill(parent, xLeft, yCenter, label, size, style, padX, padY, bg, strokeHex, txtColor, name, opts) {
  opts = opts || {};
  const m = measure(parent, label, size, style, opts.ls);
  const w = Math.max(opts.minW || 0, m.w + padX * 2);
  const h = Math.max(opts.minH || 0, m.h + padY * 2);
  const r = rect(parent, xLeft, yCenter - h / 2, w, h, opts.radius !== undefined ? opts.radius : 999,
    bg, strokeHex, opts.sw || 1, name, opts);
  const t = text(parent, xLeft + w / 2, yCenter, label, size, style, txtColor, 'center', { name: name + ' / text', ls: opts.ls });
  if (opts.underline) {
    const u = figma.createRectangle();
    u.name = 'Underline'; u.resize(m.w, 1.4);
    u.x = xLeft + (w - m.w) / 2; u.y = yCenter + size * 0.62;
    u.fills = solid(txtColor); u.strokes = [];
    parent.appendChild(u);
  }
  return { w, h, rect: r, text: t };
}

const TABS = [['all', 'Все задания'], [9, 'Задание 9'], [10, 'Задание 10'], [11, 'Задание 11'], [12, 'Задание 12'], [15, 'Задание 15']];
const ROOT_OPTIONS = [['all', 'Все типы'], ['dictionary', 'Словарные'], ['checked', 'Проверяемые'], ['alternating', 'Чередующиеся']];

function buildTopbar(frame, W, streak, mobile) {
  const bsize = mobile ? 16 : 18, ssize = mobile ? 13 : 15, gsize = mobile ? 13 : 14;
  const spPadX = mobile ? 11 : 14, spPadY = mobile ? 7 : 8;
  const streakH = ssize * LH + spPadY * 2;
  const topH = 14 + streakH + 14;
  const cy = topH / 2;
  rect(frame, 0, 0, W, topH, 0, C.bg, null, 0, 'Topbar / фон');
  rect(frame, 0, topH, W, 1, 0, C.line, null, 0, 'Topbar / border-bottom', { opacity: 0.7 });
  rect(frame, 18, cy - 8, 16, 16, 6, null, null, 0, 'Topbar / Logo dot 16x16 r6 gradient', { gradient: true, shadow: 'logo' });
  text(frame, 44, cy, 'Орфография ЕГЭ', bsize, 'ExtraBold', C.ink, 'left', { ls: -0.2, name: 'Topbar / Brand' });
  const gw = measure(frame, 'Сбросить', gsize, 'SemiBold').w + spPadX * 2;
  const gx = W - 18 - gw;
  pill(frame, gx, cy, 'Сбросить', gsize, 'SemiBold', spPadX, spPadY, C.white, C.line, C.muted, 'Topbar / Ghost button Сбросить');
  const label = '🔥 ' + streak;
  const sw = measure(frame, label, ssize, 'ExtraBold').w + spPadX * 2;
  pill(frame, gx - 10 - sw, cy, label, ssize, 'ExtraBold', spPadX, spPadY, C.warnBg, null, C.streak, 'Topbar / Streak pill');
  return topH + 1;
}

function drawTabs(frame, y, activeId, x0) {
  let x = x0 || 18; const ty = y + 14; const h = 14 * LH + 18;
  for (const [tid, label] of TABS) {
    const active = activeId !== null && String(tid) === String(activeId);
    const w = measure(frame, label, 14, 'SemiBold').w + 32;
    rect(frame, x, ty, w, h, 999, active ? C.accent : C.white, active ? C.accent : C.line, 1,
      'Tabs / ' + label + (active ? ' (active)' : ''), active ? { shadow: 'tabActive' } : {});
    text(frame, x + w / 2, ty + h / 2, label, 14, 'SemiBold', active ? C.white : C.muted, 'center', { name: 'Tabs / ' + label + ' text' });
    x += w + 8;
  }
  return ty + h + 6;
}

function drawRootFilters(frame, x, y, innerW, active) {
  text(frame, x, y + 9, 'Корни · задание 9', 13, 'Bold', C.muted, 'left', { name: 'RootFilters / label' });
  let oy = y + 18 + 8; let cx = x;
  const rowH = 13 * LH + 14;
  for (const [oid, label] of ROOT_OPTIONS) {
    const w = measure(frame, label, 13, 'SemiBold').w + 24;
    if (cx + w > x + innerW && cx > x) { cx = x; oy += rowH + 7; }
    const isActive = oid === active;
    rect(frame, cx, oy, w, rowH, 999, isActive ? C.accentSoft : C.white, isActive ? C.accent : C.line, 1,
      'RootFilters / ' + label + (isActive ? ' (active)' : ''));
    text(frame, cx + w / 2, oy + rowH / 2, label, 13, 'SemiBold', isActive ? C.accentH : C.muted, 'center');
    cx += w + 7;
  }
  return oy + rowH + 14;
}

function drawModeBanner(frame, x, y, w) {
  const h = 14 * LH + 20;
  rect(frame, x, y, w, h, 14, C.warnBg, C.warnBorder, 1, 'ModeBanner / Работа над ошибками');
  text(frame, x + 16, y + h / 2, '🛠 Режим «Работа над ошибками»', 14, 'SemiBold', C.warnText, 'left', { name: 'ModeBanner / text' });
  const tw = measure(frame, 'Выйти', 14, 'Bold').w;
  text(frame, x + w - 16 - tw / 2, y + h / 2, 'Выйти', 14, 'Bold', C.warnText, 'center', { name: 'ModeBanner / Выйти' });
  const u = figma.createRectangle();
  u.name = 'ModeBanner / underline'; u.resize(tw, 1.4); u.x = x + w - 16 - tw; u.y = y + h / 2 + 9;
  u.fills = solid(C.warnText); u.strokes = []; frame.appendChild(u);
  return y + h + 16;
}

const SLOT_STYLE = {
  empty: [C.slotBg, C.slotBorder, C.accent],
  filled: [C.accentSoft, C.accent, C.accent],
  correct: [C.okBg, C.ok, C.ok],
  wrong: [C.badBg, C.bad, C.bad],
};
function drawWord(frame, cxCenter, yTop, parts, slots, mobile) {
  const wsize = mobile ? 32 : 42, ssize = mobile ? 27 : 34;
  const sh = mobile ? 46 : 54, smin = mobile ? 30 : 36, smarg = mobile ? 2 : 3;
  // сначала измерим сегменты и слоты
  const items = [];
  let total = 0;
  for (let i = 0; i < parts.length; i++) {
    if (parts[i]) {
      const mw = measure(frame, parts[i], wsize, 'Bold', 0.5).w;
      items.push({ kind: 'seg', txt: parts[i], w: mw }); total += mw;
    }
    if (i < slots.length) {
      const letter = slots[i].letter || '';
      const swd = letter ? Math.max(smin, measure(frame, letter, ssize, 'ExtraBold').w + 16) : smin;
      items.push({ kind: 'slot', slot: slots[i], w: swd }); total += swd + smarg * 2;
    }
  }
  let x = cxCenter - total / 2;
  for (const it of items) {
    if (it.kind === 'seg') {
      text(frame, x, yTop + sh / 2, it.txt, wsize, 'Bold', C.ink, 'left', { ls: 0.5, lh: 1.1, name: 'Card / Word segment' });
      x += it.w;
    } else {
      const st = SLOT_STYLE[it.slot.state || 'empty'];
      rect(frame, x + smarg, yTop, it.w, sh, 14, st[0], st[1], 2, 'Card / Slot (' + (it.slot.state || 'empty') + ')');
      if (it.slot.letter) {
        text(frame, x + smarg + it.w / 2, yTop + sh / 2, it.slot.letter, ssize, 'ExtraBold', st[2], 'center', { name: 'Card / Slot letter' });
      }
      x += it.w + smarg * 2;
    }
  }
  return yTop + sh;
}

function wrapEst(str, maxW, size) {
  const lines = []; let cur = '';
  for (const word of str.split(' ')) {
    const trial = (cur + ' ' + word).trim();
    if (trial.length * size * 0.52 <= maxW || !cur) cur = trial; else { lines.push(cur); cur = word; }
  }
  if (cur) lines.push(cur);
  return lines;
}

function drawCard(frame, x, y, w, badge, parts, slots, mode, mobile) {
  const padT = mobile ? 30 : 38, padX = mobile ? 16 : 28, padB = mobile ? 26 : 34;
  const radius = mobile ? 20 : 24;
  const innerW = w - padX * 2, cx = x + w / 2;
  const badgeH = 14 * LH + 12;
  const wordH = mobile ? 46 : 54;
  let contentH = padT + badgeH + 22 + wordH;
  let fbH = 0, hintLines = 1, ruleLines = 1;
  if (mode.type === 'question') {
    hintLines = wrapEst(mode.hint, innerW, 14).length;
    contentH += 30 + 62 + 18 + hintLines * (14 * 1.55);
  } else {
    ruleLines = wrapEst(mode.rule, Math.min(460, innerW - 40), 15).length;
    const ansSize = mobile ? 26 : 32;
    fbH = 22 + (20 * LH + 6) + (8 + ansSize * LH + 8) + ruleLines * (15 * 1.55) + 22;
    contentH += 26 + fbH + 26 + 60;
  }
  const cardH = contentH + padB;
  rect(frame, x, y, w, cardH, radius, C.card, null, 0, 'Card / карточка r24 (mobile r20)', { shadow: 'card' });
  let cy = y + padT;
  const bw = measure(frame, badge, 14, 'Bold').w + 30;
  rect(frame, cx - bw / 2, cy, bw, badgeH, 999, C.accentSoft, null, 0, 'Card / Badge');
  text(frame, cx, cy + badgeH / 2, badge, 14, 'Bold', C.accent, 'center', { name: 'Card / Badge text' });
  cy += badgeH + 22;
  cy = drawWord(frame, cx, cy, parts, slots, mobile);
  if (mode.type === 'question') {
    cy += 30;
    const ch = mobile ? 58 : 62, cfs = mobile ? 20 : 22, cmin = mobile ? 58 : 66, cpad = mobile ? 18 : 22;
    const widths = mode.choices.map(function (c) { return Math.max(cmin, measure(frame, c, cfs, 'Bold').w + cpad * 2); });
    const totalW = widths.reduce(function (a, b) { return a + b; }, 0) + 12 * (widths.length - 1);
    let bx = cx - totalW / 2;
    mode.choices.forEach(function (lab, i) {
      rect(frame, bx, cy, widths[i], ch, 14, C.white, C.line, 2, "Card / Choice '" + lab + "'");
      text(frame, bx + widths[i] / 2, cy + ch / 2, lab, cfs, 'Bold', C.ink, 'center');
      bx += widths[i] + 12;
    });
    cy += ch + 18;
    text(frame, cx, cy + 7, mode.hint, 14, 'Regular', C.muted, 'center', { width: innerW, lh: 1.55, name: 'Card / Hint', align: 'CENTER' });
  } else {
    cy += 26;
    const ok = mode.ok;
    const ansSize = mobile ? 26 : 32;
    rect(frame, x + padX, cy, innerW, fbH, 18, ok ? C.okBg : C.badBg, null, 0, 'Card / Feedback (' + (ok ? 'ok' : 'bad') + ')');
    let fy = cy + 22;
    text(frame, cx, fy + 10, ok ? '✓ Верно!' : '✗ Ошибка', 20, 'ExtraBold', ok ? C.ok : C.bad, 'center', { name: 'Card / Feedback status' });
    fy += 20 * LH + 6 + 8;
    text(frame, cx, fy + ansSize / 2, mode.answer, ansSize, 'ExtraBold', C.ink, 'center', { ls: 1, name: 'Card / Feedback answer' });
    fy += ansSize * LH + 8;
    text(frame, cx, fy + 7.5, mode.rule, 15, 'Regular', C.muted, 'center', { width: Math.min(460, innerW - 40), lh: 1.55, name: 'Card / Feedback rule', align: 'CENTER' });
    cy += fbH + 26;
    const nw = measure(frame, 'Дальше →', 18, 'Bold').w + 72;
    rect(frame, cx - nw / 2, cy, nw, 60, 14, C.accent, null, 0, 'Card / Button Дальше →', { shadow: 'btn' });
    text(frame, cx, cy + 30, 'Дальше →', 18, 'Bold', C.white, 'center', { name: 'Card / Дальше text' });
  }
  return y + cardH;
}

function drawErrbox(frame, x, y, w, count) {
  const h = 15 * LH + 32;
  const disabled = count === 0;
  const g = figma.createFrame();
  g.name = 'ErrBox / Работа над ошибками' + (disabled ? ' (disabled, opacity .5)' : '');
  g.resize(w, h); g.x = x; g.y = y; g.fills = []; g.strokes = [];
  g.clipsContent = false;
  if (disabled) g.opacity = 0.5;
  frame.appendChild(g);
  rect(g, 0, 0, w, h, 16, C.white, C.line, 1, 'ErrBox / кнопка dashed', { dash: [7, 5] });
  const label = '🛠 Работа над ошибками';
  const m = measure(g, label, 15, 'Bold');
  const cw = measure(g, String(count), 15, 'ExtraBold').w + 20;
  const total = m.w + 8 + cw;
  const tx = w / 2 - total / 2;
  text(g, tx, h / 2, label, 15, 'Bold', C.ink, 'left', { name: 'ErrBox / label' });
  const chh = 15 * LH + 4;
  rect(g, tx + m.w + 8, h / 2 - chh / 2, cw, chh, 999, C.badBg, null, 0, 'ErrBox / counter pill');
  text(g, tx + m.w + 8 + cw / 2, h / 2, String(count), 15, 'ExtraBold', C.bad, 'center');
  return y + h;
}

function buildScreen(page, spec, fx, fy) {
  const f = figma.createFrame();
  f.name = spec.name;
  f.resize(spec.W, 200);
  f.x = fx; f.y = fy;
  f.fills = solid(C.bg);
  f.clipsContent = true;
  page.appendChild(f);
  let y = buildTopbar(f, spec.W, spec.streak, spec.mobile);
  y = drawTabs(f, y, spec.training ? null : spec.activeTab, 18);
  let innerX, innerW;
  if (spec.mobile) { innerX = 16; innerW = spec.W - 32; }
  else { const appW = Math.min(680, spec.W); innerX = (spec.W - appW) / 2 + 16; innerW = appW - 32; }
  y += 12;
  if (spec.showRoot && !spec.training) y = drawRootFilters(f, innerX, y, innerW, spec.rootActive || 'all');
  if (spec.training) { y += 6; y = drawModeBanner(f, innerX, y, innerW); }
  const cardBottom = drawCard(f, innerX, y, innerW, spec.badge, spec.parts, spec.slots, spec.mode, spec.mobile);
  y = drawErrbox(f, innerX, cardBottom + 22, innerW, spec.errCount);
  f.resize(spec.W, y + 48);
  return f;
}

function buildTokens(page, fx, fy) {
  const W = 1440, PAD = 48;
  const f = figma.createFrame();
  f.name = '09 · Design Tokens & Components';
  f.resize(W, 200); f.x = fx; f.y = fy; f.fills = solid(C.bg); f.clipsContent = true;
  page.appendChild(f);
  let y = 44;
  rect(f, PAD, y + 2, 20, 20, 7, null, null, 0, 'Logo dot', { gradient: true, shadow: 'logo' });
  text(f, PAD + 30, y + 12, 'Орфография ЕГЭ — токены и компоненты', 26, 'ExtraBold', C.ink, 'left', { ls: -0.3, name: 'Title' });
  y += 38;
  text(f, PAD, y + 10, 'Макет переноса сайта index.html в Figma · шрифт Inter · база 1672 слова (задания 9/10/11/12/15)', 14, 'Regular', C.muted, 'left', { name: 'Subtitle' });
  y += 36;
  function section(t) {
    y += 14;
    text(f, PAD, y + 10, t, 17, 'ExtraBold', C.ink, 'left', { name: 'Section / ' + t });
    y += 28;
  }
  function label(t, x) {
    text(f, x || PAD, y + 8, t, 12, 'Bold', C.muted, 'left');
  }
  section('Цвета');
  const colors = [
    ['bg', 'фон страницы', 'F7F8FA', '#F7F8FA'], ['card', 'карточка', 'FFFFFF', '#FFFFFF'],
    ['ink', 'текст, toast', '1E293B', '#1E293B'], ['muted', 'вторичный текст', '64748B', '#64748B'],
    ['line', 'бордеры', 'E2E8F0', '#E2E8F0'], ['accent', 'primary, активный таб', '6366F1', '#6366F1'],
    ['accentH', 'hover primary', '4F46E5', '#4F46E5'], ['accentSoft', 'badge, filled-слот', 'EEF2FF', '#EEF2FF'],
    ['logo gradient 135°', '#6366F1 → #A5B4FC', null, '#6366F1 → #A5B4FC'],
    ['ok', 'верно', '10B981', '#10B981'], ['okBg', 'верно · фон', 'ECFDF5', '#ECFDF5'],
    ['bad', 'ошибка', 'F43F5E', '#F43F5E'], ['badBg', 'ошибка · фон', 'FFF1F2', '#FFF1F2'],
    ['warnBg', 'streak и баннер · фон', 'FFF7ED', '#FFF7ED'], ['warnBorder / warnText', 'баннер', 'FED7AA', '#FED7AA / #C2410C'],
    ['streak', 'серия ответов', 'EA580C', '#EA580C'], ['slotBg', 'пустой слот', 'EEF0F6', '#EEF0F6'],
    ['slotBorder', 'пустой слот · бордер', 'E5E9F2', '#E5E9F2'],
  ];
  const colw = Math.floor((W - PAD * 2) / 3);
  colors.forEach(function (c, i) {
    const cx = PAD + (i % 3) * colw, cy = y + Math.floor(i / 3) * 52;
    if (c[2] === null) rect(f, cx, cy, 54, 36, 8, null, null, 0, 'Color / ' + c[0], { gradient: true });
    else rect(f, cx, cy, 54, 36, 8, c[2], (c[2] === 'FFFFFF' || c[2] === 'F7F8FA') ? C.line : null, 1, 'Color / ' + c[0]);
    text(f, cx + 66, cy + 12, c[0], 13, 'Bold', C.ink, 'left');
    text(f, cx + 66, cy + 29, c[1], 12, 'Regular', C.muted, 'left');
    text(f, cx + colw - 16 - measure(f, c[3], 12, 'SemiBold').w / 2 + 0, cy + 18, c[3], 12, 'SemiBold', C.muted, 'center');
  });
  y += Math.ceil(colors.length / 3) * 52 + 8;

  section('Типографика — Inter');
  const typo = [
    ['Brand «Орфография ЕГЭ»', 'ExtraBold 800 · 18px · tracking −0.2px (mobile 16px)'],
    ['Бейдж «Задание N»', 'Bold 700 · 14px · #6366F1 на #EEF2FF · padding 6px 15px · r999'],
    ['Табы / чипсы корней', 'SemiBold 600 · 14px / 13px · padding 9px 16px / 7px 12px · r999 · gap 8 / 7px'],
    ['Слово с пропусками', 'Bold 700 · 42px · letter-spacing 0.5px · lh 1.1 (mobile 32px)'],
    ['Слот буквы', 'ExtraBold 800 · 34px (mobile 27px) · min 36×54 r14 border 2px (mobile 30×46)'],
    ['Кнопки вариантов', 'Bold 700 · 22px (mobile 20px) · min 66×62, padding 0 22px (mobile 58×58 / 0 18px) · r14 border 2px'],
    ['Feedback', 'статус ExtraBold 800 · 20px · ответ ExtraBold 800 · 32px ls 1px (mobile 26px) · правило Regular 400 · 15px lh 1.55 muted max-width 460px'],
    ['Подсказка под вариантами', 'Regular 400 · 14px · #64748B'],
    ['Кнопка «Дальше →»', 'Bold 700 · 18px · min-height 60px · padding 0 36px · r14 · тень accent'],
    ['Toast', 'Medium 500 · 14px · белый на #1E293B · padding 12px 20px · r12 · снизу по центру, 2.2 c'],
  ];
  for (const row of typo) {
    text(f, PAD, y + 10, row[0], 13, 'SemiBold', C.muted, 'left');
    text(f, PAD + 330, y + 10, row[1], 13, 'Regular', C.ink, 'left');
    y += 26;
  }
  y += 10;

  section('Компоненты и состояния');
  label('Табы — nav.tabs (активен «Задание 9»); в режиме ошибок активен только режим-баннер, ни один таб');
  y += 22;
  y = drawTabs(f, y, 9, PAD);
  y += 6;
  label('Фильтр корней задания 9 — активен «Словарные» (на стартовом экране активен «Все типы»)');
  y += 24;
  y = drawRootFilters(f, PAD, y, 760, 'dictionary');
  y += 8;

  const bx = PAD;
  text(f, bx, y + 8, 'Бейдж', 12, 'Bold', C.muted, 'left');
  text(f, bx + 260, y + 8, 'Серия (streak)', 12, 'Bold', C.muted, 'left');
  text(f, bx + 470, y + 8, 'Ghost «Сбросить»: обычный / hover', 12, 'Bold', C.muted, 'left');
  y += 20;
  pill(f, bx, y + 16, 'Задание 9', 14, 'Bold', 15, 6, C.accentSoft, null, C.accent, 'Comp / Badge');
  pill(f, bx + 260, y + 18, '🔥 3', 15, 'ExtraBold', 14, 8, C.warnBg, null, C.streak, 'Comp / Streak pill');
  const gw2 = pill(f, bx + 470, y + 18, 'Сбросить', 14, 'SemiBold', 14, 8, C.white, C.line, C.muted, 'Comp / Ghost').w;
  pill(f, bx + 470 + gw2 + 12, y + 18, 'Сбросить', 14, 'SemiBold', 14, 8, C.white, C.bad, C.bad, 'Comp / Ghost hover');
  y += 36 + 26;

  label('Слоты: пустой / заполненный / верный / ошибочный (в ошибке сайт показывает правильную букву красным)');
  y += 18;
  y = drawWord(f, PAD + 270, y, ['в', 'н', 'г', 'р', 'т'],
    [{ state: 'empty' }, { state: 'filled', letter: 'и' }, { state: 'correct', letter: 'е' }, { state: 'wrong', letter: 'а' }], false);
  y += 28;

  label('Кнопки вариантов: обычный / hover / «нн» (ширина по контенту)');
  y += 18;
  let cx = PAD;
  [['а', false, 'обычный'], ['е', true, 'hover'], ['нн', false, 'для Н/НН']].forEach(function (it) {
    const wch = Math.max(66, measure(f, it[0], 22, 'Bold').w + 44);
    rect(f, cx, y, wch, 62, 14, C.white, it[1] ? C.accent : C.line, 2, 'Comp / Choice ' + it[0], it[1] ? { shadow: 'choiceHover' } : {});
    text(f, cx + wch / 2, y + 31, it[0], 22, 'Bold', it[1] ? C.accent : C.ink, 'center');
    text(f, cx + wch / 2, y + 78, it[2], 11, 'Regular', C.muted, 'center');
    cx += wch + 12;
  });
  y += 62 + 30;

  label('Основная кнопка: обычная / hover');
  y += 18;
  const nw = measure(f, 'Дальше →', 18, 'Bold').w + 72;
  rect(f, PAD, y, nw, 60, 14, C.accent, null, 0, 'Comp / Next', { shadow: 'btn' });
  text(f, PAD + nw / 2, y + 30, 'Дальше →', 18, 'Bold', C.white, 'center');
  rect(f, PAD + nw + 16, y, nw, 60, 14, C.accentH, null, 0, 'Comp / Next hover');
  text(f, PAD + nw + 16 + nw / 2, y + 30, 'Дальше →', 18, 'Bold', C.white, 'center');
  y += 60 + 26;

  label('Кнопка «Работа над ошибками»: включена (3) / выключена (0, opacity .5)');
  y += 14;
  const y1 = drawErrbox(f, PAD, y, 520, 3);
  drawErrbox(f, PAD + 544, y, 520, 0);
  y = y1 + 26;

  label('Режим-баннер и Toast-уведомления');
  y += 20;
  const by = drawModeBanner(f, PAD, y, 648);
  const t1 = 'Прогресс сброшен 🔄';
  const tw1 = measure(f, t1, 14, 'Medium').w + 40;
  rect(f, PAD + 680, y + 2, tw1, 14 * LH + 24, 12, C.ink, null, 0, 'Comp / Toast 1', { shadow: 'toast' });
  text(f, PAD + 680 + 20, y + 2 + (14 * LH + 24) / 2, t1, 14, 'Medium', C.white, 'left');
  const t2 = 'Пока нет ошибок — тренируйся дальше!';
  const tw2 = measure(f, t2, 14, 'Medium').w + 40;
  rect(f, PAD + 680, y + 2 + 14 * LH + 24 + 10, tw2, 14 * LH + 24, 12, C.ink, null, 0, 'Comp / Toast 2', { shadow: 'toast' });
  text(f, PAD + 680 + 20, y + 2 + 14 * LH + 24 + 10 + (14 * LH + 24) / 2, t2, 14, 'Medium', C.white, 'left');
  y = Math.max(by, y + 2 + 14 * LH + 24 + 10 + (14 * LH + 24)) + 6;

  label('Feedback: верно / ошибка');
  y += 20;
  const fbw = 648, fbh = 22 + (20 * LH + 6) + (8 + 32 * LH + 8) + 15 * 1.55 + 22;
  [[true, 'винегрет', 'Словарное слово, запомнить: винегрет.'], [false, 'кошечка', 'В суффиксах -ечк-/-ичк-: кошечка.']].forEach(function (it, i) {
    const fx2 = PAD + i * (fbw + 24);
    rect(f, fx2, y, fbw, fbh, 18, it[0] ? C.okBg : C.badBg, null, 0, 'Comp / Feedback ' + (it[0] ? 'ok' : 'bad'));
    text(f, fx2 + fbw / 2, y + 22 + 10, it[0] ? '✓ Верно!' : '✗ Ошибка', 20, 'ExtraBold', it[0] ? C.ok : C.bad, 'center');
    text(f, fx2 + fbw / 2, y + 22 + 20 * LH + 6 + 8 + 16, it[1], 32, 'ExtraBold', C.ink, 'center', { ls: 1 });
    text(f, fx2 + fbw / 2, y + 22 + 20 * LH + 6 + 8 + 32 * LH + 8 + 7, it[2], 15, 'Regular', C.muted, 'center');
  });
  y += fbh + 30;

  section('Заметки по макету и логике');
  const notes = [
    'База: 1672 слова — задание 9: 792 (словарные 544 · проверяемые 111 · чередующиеся 137), задания 10 / 11 / 12 / 15 — по 220 слов.',
    'Карточка: вопрос → слоты заполняются по порядку слева направо → «✓ Верно!» / «✗ Ошибка» + правильный ответ и правило + кнопка «Дальше →».',
    'Клавиатура: одиночные буквы вводятся с клавиатуры; Enter или пробел — «Дальше». Многосимвольные варианты (нн, пре/при) — кликом.',
    'Ошибка добавляет слово в «Работу над ошибками» (localStorage: ege_errors); верный ответ в этом режиме убирает его. Серия: ege_streak/ege_best.',
    'Контейнер .app: max-width 680px, padding 12px 16px 48px. Карточка r24, padding 38px 28px 34px, тень 0 18px 40px −16px rgba(30,41,59,.16).',
    'Брейкпоинт ≤480px: карточка r20 padding 30px 16px 26px, слово 32px, слот 30×46 / 27px, варианты 58×58 / 20px, ответ 26px (экраны 07–08).',
    'Hover: варианты и primary-кнопка приподнимаются на 1–2px с тенью; «Сбросить» при hover — красная граница и текст (#F43F5E).',
  ];
  for (const t of notes) {
    text(f, PAD, y + 10, '•  ' + t, 13, 'Regular', C.ink, 'left');
    y += 24;
  }
  y += 36;
  f.resize(W, y);
  return f;
}

(async function () {
  try {
    await Promise.all(['Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold'].map(function (style) {
      return figma.loadFontAsync({ family: 'Inter', style });
    }));
  } catch (e) {
    figma.closePlugin('Не удалось загрузить шрифт Inter (Regular/Medium/SemiBold/Bold/ExtraBold). Установите Inter в Figma и запустите плагин ещё раз.');
    return;
  }
  let page = figma.root.children.find(function (p) { return p.name === 'Орфография ЕГЭ — Mockup'; });
  if (!page) { page = figma.createPage(); page.name = 'Орфография ЕГЭ — Mockup'; }
  figma.currentPage = page;
  const old = page.children.slice();
  // оставляем только что созданную пустую страницу: удаляем старые фреймы макета
  for (const n of old) { if (n.type === 'FRAME' && /Орфография|Design Tokens/.test(n.name)) n.remove(); }

  const Q = function (hint) { return { type: 'question', choices: hint.choices, hint: HINT }; };
  const screens = [
    { name: '01 · Desktop — Initial / Question', W: 1440, activeTab: 'all', streak: 0, errCount: 0, badge: 'Задание 9',
      parts: ['в', 'н', 'грет'], slots: [{ state: 'empty' }, { state: 'empty' }],
      mode: { type: 'question', choices: ['а', 'и', 'е'], hint: HINT }, showRoot: true },
    { name: '02 · Desktop — Slot filled', W: 1440, activeTab: 'all', streak: 0, errCount: 0, badge: 'Задание 9',
      parts: ['в', 'н', 'грет'], slots: [{ state: 'filled', letter: 'и' }, { state: 'empty' }],
      mode: { type: 'question', choices: ['а', 'и', 'е'], hint: HINT }, showRoot: true },
    { name: '03 · Desktop — Correct feedback', W: 1440, activeTab: 'all', streak: 1, errCount: 0, badge: 'Задание 9',
      parts: ['в', 'н', 'грет'], slots: [{ state: 'correct', letter: 'и' }, { state: 'correct', letter: 'е' }],
      mode: { type: 'feedback', ok: true, answer: 'винегрет', rule: 'Словарное слово, запомнить: винегрет.' }, showRoot: true },
    { name: '04 · Desktop — Wrong feedback', W: 1440, activeTab: 'all', streak: 0, errCount: 1, badge: 'Задание 9',
      parts: ['в', 'н', 'грет'], slots: [{ state: 'wrong', letter: 'и' }, { state: 'wrong', letter: 'е' }],
      mode: { type: 'feedback', ok: false, answer: 'винегрет', rule: 'Словарное слово, запомнить: винегрет.' }, showRoot: true },
    { name: '05 · Desktop — Error training mode', W: 1440, activeTab: null, streak: 0, errCount: 3, badge: 'Работа над ошибками',
      parts: ['з', 'мля'], slots: [{ state: 'empty' }],
      mode: { type: 'question', choices: ['е', 'и'], hint: HINT }, training: true },
    { name: '06 · Desktop — Task 15 (Н/НН)', W: 1440, activeTab: 15, streak: 0, errCount: 1, badge: 'Задание 15',
      parts: ['стекля', 'ый'], slots: [{ state: 'empty' }],
      mode: { type: 'question', choices: ['н', 'нн'], hint: HINT } },
    { name: '07 · Mobile 390 — Task 10 question', W: 390, activeTab: 10, streak: 0, errCount: 0, badge: 'Задание 10',
      parts: ['пр', 'клеить'], slots: [{ state: 'empty' }],
      mode: { type: 'question', choices: ['е', 'и'], hint: HINT }, mobile: true },
    { name: '08 · Mobile 390 — Task 11 correct', W: 390, activeTab: 11, streak: 2, errCount: 0, badge: 'Задание 11',
      parts: ['звоноч', 'к'], slots: [{ state: 'correct', letter: 'е' }],
      mode: { type: 'feedback', ok: true, answer: 'звоночек', rule: '-ек-/-ик-: если гласная выпадает (беглая) — ек (звоночек).' }, mobile: true },
  ];
  const created = [];
  screens.forEach(function (spec, i) {
    if (spec.W > 400) {
      const col = i % 2, row = Math.floor(i / 2);
      created.push(buildScreen(page, spec, col * 1520, row * 980));
    }
  });
  screens.filter(function (s) { return s.mobile; }).forEach(function (spec, i) {
    created.push(buildScreen(page, spec, 3120, i * 980));
  });
  const tokens = buildTokens(page, 0, 3 * 980);
  created.push(tokens);
  figma.currentPage.selection = created;
  figma.viewport.scrollAndZoomIntoView(created);
  figma.closePlugin('Готово: создана страница «Орфография ЕГЭ — Mockup» с 9 фреймами (01–09).');
})();
