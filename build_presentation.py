#!/usr/bin/env python3
"""Redesign of «Отчет 2209 Анализ процесса» — same content, new visual system, plus conclusions."""

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import nsmap, qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

MEDIA = Path("/workspace/presentation_assets")
OUT = Path("/workspace/Отчет 2209 Анализ процесса.pptx")

# --- Design tokens ---------------------------------------------------------
NAVY = RGBColor(0x0B, 0x1F, 0x3A)
NAVY_MID = RGBColor(0x14, 0x35, 0x5C)
TEAL = RGBColor(0x0E, 0x7C, 0x8B)
TEAL_DK = RGBColor(0x0A, 0x5F, 0x6B)
GOLD = RGBColor(0xC4, 0x95, 0x2F)
BG = RGBColor(0xF3, 0xF6, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CARD = RGBColor(0xFF, 0xFF, 0xFF)
TEXT = RGBColor(0x16, 0x20, 0x30)
MUTED = RGBColor(0x5B, 0x67, 0x78)
LINE = RGBColor(0xD5, 0xDE, 0xE8)
SOFT = RGBColor(0xE8, 0xEE, 0xF4)
RISK = RGBColor(0xB4, 0x23, 0x18)
RISK_BG = RGBColor(0xFD, 0xF2, 0xF2)
OK = RGBColor(0x1B, 0x7A, 0x4A)
OK_BG = RGBColor(0xED, 0xF7, 0xF1)
PILL = RGBColor(0xE6, 0xF4, 0xF6)

FONT = "Calibri"

W = Inches(13.333)
H = Inches(7.5)


def rgb_hex(c: RGBColor) -> str:
    return f"{c[0]:02X}{c[1]:02X}{c[2]:02X}"


def set_fill(shape, color: RGBColor):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color


def no_line(shape):
    shape.line.fill.background()


def set_line(shape, color: RGBColor, pt=1.0):
    shape.line.color.rgb = color
    shape.line.width = Pt(pt)


def rect(slide, l, t, w, h, fill, line=None, line_pt=1.0):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, l, t, w, h)
    set_fill(s, fill)
    if line is None:
        no_line(s)
    else:
        set_line(s, line, line_pt)
    s.shadow.inherit = False
    return s


def round_rect(slide, l, t, w, h, fill, line=None, line_pt=1.0, adj=0.08):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    set_fill(s, fill)
    if line is None:
        no_line(s)
    else:
        set_line(s, line, line_pt)
    try:
        s.adjustments[0] = adj
    except Exception:
        pass
    s.shadow.inherit = False
    return s


def _run(p, text, size, bold=False, color=TEXT, font=FONT, italic=False):
    # Drop the empty default run so font settings apply to the only run.
    p.text = ""
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font
    run.font.color.rgb = color
    return run


def tb(slide, l, t, w, h, text, size=16, bold=False, color=TEXT, align=PP_ALIGN.LEFT,
       anchor=MSO_ANCHOR.TOP, font=FONT, italic=False):
    box = slide.shapes.add_textbox(l, t, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    try:
        tf._txBody.bodyPr.set("anchor", {
            MSO_ANCHOR.TOP: "t",
            MSO_ANCHOR.MIDDLE: "ctr",
            MSO_ANCHOR.BOTTOM: "b",
        }.get(anchor, "t"))
    except Exception:
        pass
    p = tf.paragraphs[0]
    p.alignment = align
    _run(p, text, size, bold, color, font, italic)
    return box


def tb_multi(slide, l, t, w, h, paragraphs, anchor=MSO_ANCHOR.TOP):
    """paragraphs: list of dicts with text, size, bold, color, align, space_after, italic."""
    box = slide.shapes.add_textbox(l, t, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    try:
        tf._txBody.bodyPr.set("anchor", {
            MSO_ANCHOR.TOP: "t",
            MSO_ANCHOR.MIDDLE: "ctr",
            MSO_ANCHOR.BOTTOM: "b",
        }.get(anchor, "t"))
    except Exception:
        pass
    for i, spec in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = spec.get("align", PP_ALIGN.LEFT)
        if spec.get("space_after") is not None:
            p.space_after = Pt(spec["space_after"])
        if spec.get("space_before") is not None:
            p.space_before = Pt(spec["space_before"])
        _run(
            p,
            spec.get("text", ""),
            spec.get("size", 16),
            spec.get("bold", False),
            spec.get("color", TEXT),
            spec.get("font", FONT),
            spec.get("italic", False),
        )
    return box


def picture_fit(slide, path, left, top, box_w, box_h):
    im = Image.open(path)
    ar = im.width / im.height
    box_ar = box_w / box_h
    if ar > box_ar:
        w = box_w
        h = box_w / ar
    else:
        h = box_h
        w = box_h * ar
    l = int(left + (box_w - w) / 2)
    t = int(top + (box_h - h) / 2)
    pic = slide.shapes.add_picture(str(path), l, t, int(w), int(h))
    return pic


def footer(slide, page, total, section="Анализ процесса"):
    rect(slide, Inches(0.55), Inches(7.18), Inches(12.25), Emu(12700), LINE)
    tb(slide, Inches(0.55), Inches(7.22), Inches(9.2), Inches(0.24),
       f"Отчет 2209  ·  {section}", size=11, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    # page pill
    round_rect(slide, Inches(12.15), Inches(7.20), Inches(0.62), Inches(0.26), TEAL, adj=0.5)
    tb(slide, Inches(12.15), Inches(7.20), Inches(0.62), Inches(0.26),
       str(page), size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def content_chrome(slide):
    rect(slide, 0, 0, W, H, BG)
    rect(slide, 0, 0, Inches(0.12), H, TEAL)
    rect(slide, 0, 0, W, Inches(0.08), NAVY)


def kicker(slide, text):
    tb(slide, Inches(0.55), Inches(0.22), Inches(8), Inches(0.28),
       text.upper(), size=12, bold=True, color=TEAL, anchor=MSO_ANCHOR.MIDDLE)


def title_block(slide, title, subtitle=None, kicker_text="Отчет 2209", title_size=26):
    kicker(slide, kicker_text)
    tb(slide, Inches(0.55), Inches(0.48), Inches(12.2), Inches(0.92) if subtitle else Inches(1.0),
       title, size=title_size, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, Inches(0.55), Inches(1.32) if subtitle else Inches(1.38), Inches(1.35), Inches(0.06), GOLD)
    if subtitle:
        tb(slide, Inches(0.55), Inches(1.44), Inches(12.2), Inches(0.46),
           subtitle, size=14, color=MUTED, anchor=MSO_ANCHOR.TOP)
        return Inches(1.95)
    return Inches(1.55)


def style_table(table, col_widths, header=True):
    def set_cell(cell, fill, color, size, bold=False, align=PP_ALIGN.LEFT):
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        for p in tf.paragraphs:
            p.alignment = align
            for run in p.runs:
                run.font.name = FONT
                run.font.size = Pt(size)
                run.font.bold = bold
                run.font.color.rgb = color
        # margins
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        for tag, val in (("marL", "90000"), ("marR", "90000"), ("marT", "70000"), ("marB", "70000")):
            el = tcPr.find(qn(f"a:{tag}"))
            if el is None:
                el = etree.SubElement(tcPr, qn(f"a:{tag}"))
            el.set("val", val)

    for i, w in enumerate(col_widths):
        table.columns[i].width = w

    for r, row in enumerate(table.rows):
        for c, cell in enumerate(row.cells):
            if header and r == 0:
                set_cell(cell, NAVY, WHITE, 13, bold=True)
            else:
                fill = WHITE if r % 2 else SOFT
                set_cell(cell, fill, TEXT if c == 0 else TEXT, 13, bold=(c == 0))


# --- Build -----------------------------------------------------------------
prs = Presentation()
prs.slide_width = W
prs.slide_height = H
blank = prs.slide_layouts[6]
TOTAL = 15


def add():
    return prs.slides.add_slide(blank)


# ===================== 1. TITLE ============================================
s = add()
rect(s, 0, 0, W, H, NAVY)
rect(s, 0, 0, Inches(0.18), H, TEAL)
rect(s, Inches(10.6), 0, Inches(2.74), H, NAVY_MID)
# decorative blocks
round_rect(s, Inches(10.95), Inches(0.7), Inches(2.05), Inches(1.35), TEAL, adj=0.12)
round_rect(s, Inches(11.35), Inches(2.25), Inches(1.65), Inches(0.85), GOLD, adj=0.14)
round_rect(s, Inches(10.85), Inches(5.55), Inches(2.15), Inches(1.2), TEAL_DK, adj=0.12)

tb(s, Inches(0.7), Inches(1.55), Inches(9.4), Inches(0.35),
   "ВНУТРЕННИЙ АНАЛИЗ ПРОЦЕССА", size=13, bold=True, color=GOLD)
tb(s, Inches(0.7), Inches(2.05), Inches(9.6), Inches(2.2),
   "Анализ процесса по формированию отчета 2209", size=40, bold=True, color=WHITE)
rect(s, Inches(0.7), Inches(4.4), Inches(1.6), Inches(0.07), TEAL)
tb(s, Inches(0.7), Inches(4.65), Inches(9.4), Inches(0.7),
   "Текущее состояние, риски и варианты автоматизации", size=20, color=RGBColor(0xC9, 0xD6, 0xE3))
tb(s, Inches(0.7), Inches(6.7), Inches(9.0), Inches(0.3),
   "FOKD45  ·  ВОО-нерезиденты  ·  FOPNRZ  ·  Комиссии-нерезиденты", size=13, color=RGBColor(0x8A, 0xA0, 0xB5))


# ===================== 2. GOAL =============================================
s = add()
content_chrome(s)
title_block(
    s,
    "Цель анализа — сделать процесс прозрачным и управляемым",
    "В фокусе: как сегодня формируется отчет 2209 и где автоматизация принесет наибольший эффект.",
)
cards = [
    ("01", "Понять процесс", "Выявить все источники, промежуточные файлы и точки передачи данных."),
    ("02", "Выделить ручной труд", "Зафиксировать действия пользователя, которые создают риск ошибок и задержек."),
    ("03", "Сформировать путь", "Предложить поэтапный переход к контролируемому контуру обработки."),
]
cw, gap = Inches(3.85), Inches(0.28)
x0, y0 = Inches(0.55), Inches(2.15)
for i, (num, title, desc) in enumerate(cards):
    x = x0 + i * (cw + gap)
    fill = CARD if i != 1 else RGBColor(0xE8, 0xF5, 0xF7)
    round_rect(s, x, y0, cw, Inches(4.55), fill, LINE, 1.0, adj=0.06)
    rect(s, x, y0, Inches(0.10), Inches(4.55), TEAL if i != 1 else GOLD)
    tb(s, x + Inches(0.32), y0 + Inches(0.4), cw - Inches(0.5), Inches(0.7),
       num, size=32, bold=True, color=TEAL)
    tb(s, x + Inches(0.32), y0 + Inches(1.25), cw - Inches(0.55), Inches(1.15),
       title, size=22, bold=True, color=NAVY)
    tb(s, x + Inches(0.32), y0 + Inches(2.5), cw - Inches(0.55), Inches(1.6),
       desc, size=15, color=MUTED)
footer(s, 2, TOTAL)


# ===================== 3. TWO PROCESSES ====================================
s = add()
content_chrome(s)
title_block(s, "Формирование отчета делится на 2 отдельных мануальных процесса")
# two large cards
items = [
    ("01", "Ежедневно", "Работа с файлом FOKD45 (ежедневные операции)"),
    ("02", "Ежемесячно", "Работа с файлами “ВОО-нерезиденты”, FOPNRZ, ”Нерезеденты-комиссии”"),
]
for i, (num, badge, title) in enumerate(items):
    y = Inches(1.7) + i * Inches(2.5)
    round_rect(s, Inches(0.55), y, Inches(12.25), Inches(2.28), CARD, LINE, 1.0, adj=0.05)
    round_rect(s, Inches(0.85), y + Inches(0.42), Inches(1.7), Inches(1.44), PILL, adj=0.12)
    tb(s, Inches(0.85), y + Inches(0.42), Inches(1.7), Inches(1.44),
       num, size=30, bold=True, color=TEAL, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, Inches(2.85), y + Inches(0.48), Inches(9.5), Inches(0.38),
       badge.upper(), size=13, bold=True, color=TEAL)
    tb(s, Inches(2.85), y + Inches(0.92), Inches(9.5), Inches(0.9),
       title, size=22, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 3, TOTAL)


# ===================== 4. FOKD45 STREAMS ===================================
s = add()
content_chrome(s)
title_block(
    s,
    "FOKD45 ежедневно наполняется из трех потоков данных",
    "FOKD45 начинается пустым: один поток наполняет вкладки «Введенные» и «Квитовка», второй — ФОКД-ЭК и ФОКД-ИМ, третий – вкладка РОУ.",
)
rows = [
    ["Источник", "Что поступает", "Роль в процессе"],
    ["Green Screen — 3OC FPRVV", "TXT-файл — результат выполнения опции", "Источник для макроса «Выгрузка»"],
    ["Lotus-почта / Cognos", "Ежедневный Excel-файл с данными Cognos", "Источник для ФОКД-ЭК и ФОКД-ИМ"],
    ["Отдельный Exel файл", "Мануально заполненный Exel документ", "Рабочий файл для ежедневного наполнения"],
]
tbl_shape = s.shapes.add_table(len(rows), 3, Inches(0.55), Inches(2.15), Inches(12.25), Inches(4.4)).table
tbl_shape.columns[0].width = Inches(3.7)
tbl_shape.columns[1].width = Inches(4.5)
tbl_shape.columns[2].width = Inches(4.05)
for r, row in enumerate(rows):
    tbl_shape.rows[r].height = Inches(1.05 if r else 0.7)
    for c, val in enumerate(row):
        tbl_shape.cell(r, c).text = val
style_table(tbl_shape, [Inches(3.7), Inches(4.5), Inches(4.05)])
footer(s, 4, TOTAL)


# ===================== 5. FOKD45 SCHEME ====================================
s = add()
content_chrome(s)
title_block(
    s,
    "Схема процесса заполенения файла FOKD45",
    "FOKD45 начинается пустым: один поток наполняет вкладки «Введенные» и «Квитовка», второй — ФОКД-ЭК и ФОКД-ИМ, третий – вкладка РОУ.",
)
round_rect(s, Inches(2.55), Inches(1.95), Inches(8.25), Inches(4.95), CARD, LINE, 1.0, adj=0.03)
picture_fit(s, MEDIA / "image5.png", Inches(2.7), Inches(2.08), Inches(7.95), Inches(4.7))
footer(s, 5, TOTAL)


# ===================== 6. MANUAL EXCEL =====================================
s = add()
content_chrome(s)
title_block(
    s,
    "Ручные операции сосредоточены на переносе данных из Excel (Cognos)",
    "Макрос заполняет «Введенные» и «Квитовка»; Excel (Cognos) пользователь переносит вручную.",
)
steps = [
    ("1", "Получение Excel", "Ежедневное письмо Lotus с данными Cognos"),
    ("2", "Отбор данных", "Определение диапазонов для переноса"),
    ("3", "ФОКД-ЭК", "Ручное копирование данных в вкладку"),
    ("4", "ФОКД-ИМ", "Ручное копирование данных в вкладку"),
    ("5", "Проверка результата", "ФОКД-ЭК и ФОКД-ИМ питают «Экспорт» и «Импорт»"),
]
sw = Inches(2.28)
for i, (n, t, d) in enumerate(steps):
    x = Inches(0.55) + i * (sw + Inches(0.16))
    round_rect(s, x, Inches(2.1), sw, Inches(3.55), CARD, LINE, 1.0, adj=0.07)
    round_rect(s, x + Inches(0.22), Inches(2.32), Inches(0.48), Inches(0.48), TEAL, adj=0.2)
    tb(s, x + Inches(0.22), Inches(2.32), Inches(0.48), Inches(0.48),
       n, size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + Inches(0.18), Inches(3.0), sw - Inches(0.36), Inches(1.05),
       t, size=16, bold=True, color=NAVY)
    tb(s, x + Inches(0.18), Inches(4.1), sw - Inches(0.36), Inches(1.25),
       d, size=13, color=MUTED)
round_rect(s, Inches(0.55), Inches(5.8), Inches(12.25), Inches(1.1), RISK_BG, adj=0.06)
rect(s, Inches(0.55), Inches(5.8), Inches(0.12), Inches(1.1), RISK)
tb(s, Inches(0.9), Inches(5.8), Inches(11.7), Inches(1.1),
   "Следствие: ручной перенос из Excel остается основной точкой риска в ежедневном процессе.",
   size=16, bold=True, color=RISK, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 6, TOTAL)


# ===================== 7. MONTHLY FILES ====================================
s = add()
content_chrome(s)
title_block(s, "Ежемесячная работа с файлами “ВОО-Нерезиденты”, “FOPNRZ”, “Комиссии-нерезиденты”")
rows = [
    ["Источник", "Что поступает", "Роль в процессе"],
    ["Green Screen — 3OC FOPNRZ, QRY", "TXT-файл — результат выполнения опции", "Источник для “FOPNRZ”, “Нерезиденты-комиссии”"],
    ["Cognos", "Exel файл, который формируется из самого Cognos", "Источник для “ВОО-нерезиденты”"],
]
tbl_shape = s.shapes.add_table(len(rows), 3, Inches(0.55), Inches(1.85), Inches(12.25), Inches(4.7)).table
tbl_shape.columns[0].width = Inches(4.1)
tbl_shape.columns[1].width = Inches(4.25)
tbl_shape.columns[2].width = Inches(3.9)
for r, row in enumerate(rows):
    tbl_shape.rows[r].height = Inches(1.55 if r else 0.75)
    for c, val in enumerate(row):
        tbl_shape.cell(r, c).text = val
style_table(tbl_shape, [Inches(4.1), Inches(4.25), Inches(3.9)])
footer(s, 7, TOTAL)


# ===================== 8. MONTHLY SCHEME ===================================
s = add()
content_chrome(s)
title_block(s, "Схема работы с файлами “ВОО-Нерезиденты”, “FOPNRZ”, “Комиссии-нерезиденты”")
round_rect(s, Inches(3.15), Inches(1.6), Inches(7.05), Inches(5.25), CARD, LINE, 1.0, adj=0.03)
picture_fit(s, MEDIA / "image8.jpeg", Inches(3.3), Inches(1.72), Inches(6.75), Inches(5.0))
footer(s, 8, TOTAL)


# ===================== 9. UPPF MANUAL ======================================
s = add()
content_chrome(s)
title_block(s, "Ручные операции сосредоточены на проврке и добавлении данных в таблицу UPPF", title_size=24)
steps = [
    ("1", "Выгрузка данных из Cognos", "Выгрузка файла и сохранение его на сетевом диске"),
    ("2", "Мануальная выгрузка из EQ", "Получение файлов формата .txt для добавления этих данных путем макроса"),
    ("3", "Мануальная работа с файлами", "Мануальная сверка всех данных"),
    ("4", "Мануальный импорт данных из файлов в EQ", "Формирование файлов путем макросов, ручной перенос в папки, откуда данные загружаются в EQ"),
    ("5", "Мануальный ввод данных через GS", "Файл FOPNRZ – файл для сверки. Все операции по нему проводятся мануально через GS"),
    ("6", "Проверка результата", "Для проверки 3 различных файла"),
]
# 3x2 grid
gw, gh, gapx, gapy = Inches(4.0), Inches(1.55), Inches(0.18), Inches(0.14)
for i, (n, t, d) in enumerate(steps):
    col, row = i % 3, i // 3
    x = Inches(0.55) + col * (gw + gapx)
    y = Inches(1.62) + row * (gh + gapy)
    round_rect(s, x, y, gw, gh, CARD, LINE, 1.0, adj=0.08)
    round_rect(s, x + Inches(0.16), y + Inches(0.18), Inches(0.40), Inches(0.40), TEAL, adj=0.22)
    tb(s, x + Inches(0.16), y + Inches(0.18), Inches(0.40), Inches(0.40),
       n, size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + Inches(0.66), y + Inches(0.16), gw - Inches(0.82), Inches(0.48),
       t, size=13, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + Inches(0.18), y + Inches(0.72), gw - Inches(0.36), Inches(0.7),
       d, size=12, color=MUTED)
round_rect(s, Inches(0.55), Inches(5.85), Inches(12.25), Inches(1.05), RISK_BG, adj=0.08)
rect(s, Inches(0.55), Inches(5.85), Inches(0.12), Inches(1.05), RISK)
tb(s, Inches(0.9), Inches(5.85), Inches(11.7), Inches(1.05),
   "Следствие: работа в различных файлах черевата потерей данных и их невалидным вводом.",
   size=16, bold=True, color=RISK, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 9, TOTAL)


# ===================== 10. FOKD45 OPT ======================================
s = add()
content_chrome(s)
title_block(
    s,
    "Предложение по оптимизации процесса работы с файлом FOKD45",
    "Предлагаемая оптимизация, разделенная на 2 версии",
)
round_rect(s, Inches(0.45), Inches(1.95), Inches(12.45), Inches(4.95), CARD, LINE, 1.0, adj=0.025)
picture_fit(s, MEDIA / "image10.jpeg", Inches(0.6), Inches(2.08), Inches(12.15), Inches(4.7))
footer(s, 10, TOTAL)


# ===================== 11. NONRES OPT ======================================
s = add()
content_chrome(s)
title_block(
    s,
    "Предложение по оптимизации процесса работы с файломи “ВОО-Нерезиденты”, “FOPNRZ”, “Комиссии-нерезиденты”",
    "Предлагаемая оптимизация, разделенная на 2 версии",
    title_size=22,
)
round_rect(s, Inches(0.45), Inches(1.95), Inches(12.45), Inches(4.95), CARD, LINE, 1.0, adj=0.025)
picture_fit(s, MEDIA / "image11.png", Inches(0.6), Inches(2.15), Inches(12.15), Inches(4.55))
footer(s, 11, TOTAL)


# ===================== 12. SECTION — ВЫВОДЫ ================================
s = add()
rect(s, 0, 0, W, H, NAVY)
rect(s, 0, 0, Inches(0.18), H, GOLD)
tb(s, Inches(0.75), Inches(2.35), Inches(11.5), Inches(0.4),
   "ЧАСТЬ 2", size=14, bold=True, color=GOLD)
tb(s, Inches(0.75), Inches(2.8), Inches(11.5), Inches(1.2),
   "Выводы", size=48, bold=True, color=WHITE)
rect(s, Inches(0.75), Inches(4.15), Inches(1.5), Inches(0.07), TEAL)
tb(s, Inches(0.75), Inches(4.4), Inches(11.2), Inches(0.8),
   "Что показал разбор текущего контура и какой путь автоматизации даст наибольший эффект.",
   size=18, color=RGBColor(0xC9, 0xD6, 0xE3))
tb(s, Inches(12.15), Inches(7.10), Inches(0.62), Inches(0.26),
   "12", size=11, bold=True, color=GOLD, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


# ===================== 13. KEY FINDINGS ====================================
s = add()
content_chrome(s)
title_block(s, "Выводы: что показал анализ", kicker_text="Выводы")
findings = [
    ("Два независимых контура",
     "Отчет 2209 собирается не одним процессом, а двумя мануальными контурами: ежедневный FOKD45 и ежемесячные файлы нерезидентов. Оптимизировать их нужно раздельно, но по одной логике."),
    ("Уже есть точечная автоматизация",
     "Макрос «Выгрузка» закрывает вкладки «Введенные» и «Квитовка». Это не снимает основной риск: ручной перенос Excel (Cognos) и ручной ввод через GS."),
    ("Три потока на пустой файл",
     "FOKD45 каждый день стартует пустым. Green Screen / TXT, Lotus-Cognos и отдельный Excel сходятся на сетевом диске. Чем больше стыков, тем выше вероятность расхождения."),
    ("Ежемесячный контур ещё более разрознен",
     "Три файла (ВОО-нерезиденты, FOPNRZ, Нерезиденты-комиссии), макросы, папки, EQ и ручные правки в Green Screen перед записью в UPPF."),
]
for i, (t, d) in enumerate(findings):
    col, row = i % 2, i // 2
    x = Inches(0.55) + col * Inches(6.2)
    y = Inches(1.65) + row * Inches(2.5)
    round_rect(s, x, y, Inches(5.95), Inches(2.32), CARD, LINE, 1.0, adj=0.06)
    round_rect(s, x + Inches(0.22), y + Inches(0.28), Inches(0.48), Inches(0.48), TEAL, adj=0.2)
    tb(s, x + Inches(0.22), y + Inches(0.28), Inches(0.48), Inches(0.48),
       f"{i+1:02d}", size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + Inches(0.85), y + Inches(0.28), Inches(4.85), Inches(0.48),
       t, size=16, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + Inches(0.28), y + Inches(0.9), Inches(5.4), Inches(1.2),
       d, size=13, color=MUTED)
footer(s, 13, TOTAL, "Выводы")


# ===================== 14. RISKS ===========================================
s = add()
content_chrome(s)
title_block(s, "Выводы: риски текущего процесса", kicker_text="Выводы")
risks = [
    ("Ежедневно", "Ручной перенос из Excel (Cognos) в ФОКД-ЭК и ФОКД-ИМ",
     "Основная точка риска ежедневного контура: копирование диапазонов, ошибка строки, пропуск дня."),
    ("Ежемесячно", "Работа в нескольких файлах и ручной ввод в GS / UPPF",
     "Потеря данных, невалидный ввод, расхождение сверки FOPNRZ с фактической записью."),
    ("Инфраструктура", "Lotus, сетевой диск, макросы, Green Screen",
     "Хрупкая цепочка без единого контроля: сбой любого звена останавливает отчёт или даёт тихую ошибку."),
    ("Управление", "Нет контролируемого контура обработки",
     "Невозможно гарантировать полноту, повторяемость и аудит. Процесс зависит от исполнителя, а не от системы."),
]
for i, (tag, t, d) in enumerate(risks):
    y = Inches(1.62) + i * Inches(1.28)
    round_rect(s, Inches(0.55), y, Inches(12.25), Inches(1.16), CARD, LINE, 1.0, adj=0.08)
    rect(s, Inches(0.55), y, Inches(0.10), Inches(1.16), RISK)
    round_rect(s, Inches(0.85), y + Inches(0.34), Inches(1.7), Inches(0.48), RISK_BG, adj=0.3)
    tb(s, Inches(0.85), y + Inches(0.34), Inches(1.7), Inches(0.48),
       tag, size=12, bold=True, color=RISK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, Inches(2.75), y + Inches(0.12), Inches(9.75), Inches(0.42),
       t, size=16, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, Inches(2.75), y + Inches(0.55), Inches(9.75), Inches(0.48),
       d, size=13, color=MUTED, anchor=MSO_ANCHOR.TOP)
footer(s, 14, TOTAL, "Выводы")


# ===================== 15. RECOMMENDATIONS =================================
s = add()
content_chrome(s)
title_block(s, "Выводы: рекомендации и путь автоматизации", kicker_text="Выводы")

# left: V1 V2
round_rect(s, Inches(0.55), Inches(1.62), Inches(6.05), Inches(5.25), CARD, LINE, 1.0, adj=0.04)
tb(s, Inches(0.8), Inches(1.8), Inches(5.55), Inches(0.35),
   "Поэтапный переход", size=16, bold=True, color=NAVY)
# V1
round_rect(s, Inches(0.8), Inches(2.28), Inches(5.55), Inches(1.95), RGBColor(0xE8, 0xF5, 0xF7), adj=0.08)
tb(s, Inches(1.0), Inches(2.4), Inches(1.1), Inches(0.32), "V1", size=14, bold=True, color=TEAL)
tb(s, Inches(2.1), Inches(2.4), Inches(4.0), Inches(0.32), "Быстрый контур", size=14, bold=True, color=NAVY)
tb(s, Inches(1.0), Inches(2.8), Inches(5.15), Inches(1.25),
   "«Наш софт» забирает потоки и формирует файлы 6–7 / 8 дней и запись в UPPF. Cognos может остаться источником на первом шаге. Убираем Lotus-копирование, сетевые папки и ручной GS-ввод.",
   size=13, color=MUTED)
# V2
round_rect(s, Inches(0.8), Inches(4.4), Inches(5.55), Inches(2.15), RGBColor(0xED, 0xF7, 0xF1), adj=0.08)
tb(s, Inches(1.0), Inches(4.52), Inches(1.1), Inches(0.32), "V2", size=14, bold=True, color=OK)
tb(s, Inches(2.1), Inches(4.52), Inches(4.0), Inches(0.32), "Целевой контур", size=14, bold=True, color=NAVY)
tb(s, Inches(1.0), Inches(4.92), Inches(5.15), Inches(1.4),
   "Прямое чтение из БД в «наш софт», без Cognos и Green Screen как промежуточных звеньев. Один контролируемый контур: полнота, повторяемость, аудит.",
   size=13, color=MUTED)

# right: next steps
round_rect(s, Inches(6.8), Inches(1.62), Inches(6.0), Inches(5.25), CARD, LINE, 1.0, adj=0.04)
tb(s, Inches(7.05), Inches(1.8), Inches(5.5), Inches(0.35),
   "Что делать дальше", size=16, bold=True, color=NAVY)
nexts = [
    ("1", "Сначала ежедневный FOKD45", "Частота риска выше: ошибка повторяется каждый день. V1 здесь даёт быстрый эффект."),
    ("2", "Затем ежемесячный контур", "Тот же паттерн: софт вместо файлов и макросов, запись в UPPF без ручного GS."),
    ("3", "Зафиксировать источники БД", "Подтвердить таблицы за Cognos / GS (на схемах: «скорее всего разные таблицы»)."),
    ("4", "Не ломать макрос до V1", "«Выгрузка» остаётся рабочим контуром, пока софт не заберёт TXT и Excel-потоки."),
]
for i, (n, t, d) in enumerate(nexts):
    y = Inches(2.28) + i * Inches(1.08)
    round_rect(s, Inches(7.05), y, Inches(0.40), Inches(0.40), GOLD if i == 0 else TEAL, adj=0.22)
    tb(s, Inches(7.05), y, Inches(0.40), Inches(0.40),
       n, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, Inches(7.58), y - Inches(0.02), Inches(4.95), Inches(0.36),
       t, size=14, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, Inches(7.58), y + Inches(0.34), Inches(4.95), Inches(0.62),
       d, size=12, color=MUTED)
footer(s, 15, TOTAL, "Выводы")


# metadata
prs.core_properties.title = "Отчет 2209 Анализ процесса"
prs.core_properties.subject = "Текущее состояние, риски и варианты автоматизации"
prs.core_properties.author = "Анализ процесса"

prs.save(OUT)
print(f"saved {OUT} slides={len(prs.slides)}")
