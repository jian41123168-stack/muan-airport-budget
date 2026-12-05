# -*- coding: utf-8 -*-
"""reportn-preview og.png (1200x750) 재생성 — 리스트형 뉴스 카드 (메인 1 + 하단 3줄)

- 캔버스 1200x750, 페이스북 1.91:1(1200x630) 중앙 크롭 기준으로 y 60~690 안전영역에만 글자 배치
- 폰트: 맑은 고딕 볼드(시스템 한글 고딕)
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 750
M = 60                      # 좌우 여백
RIGHT = W - M

NAVY = (15, 36, 62)
INK = (16, 29, 46)
GREY = (110, 120, 133)
LGREY = (150, 160, 172)
RULE = (226, 230, 236)
RED = (185, 42, 33)
WHITE = (255, 255, 255)

FONT_B = "/workspace/.local/share/fonts/MalgunGothic-Bold.ttf"
FONT_R = "/workspace/.local/share/fonts/MalgunGothic.ttf"

ROOT = "/workspace"
OUT = os.path.join(ROOT, "work/muan-airport-budget/reportn-preview/og-1205-v2.png")
OUT_ALIAS = os.path.join(ROOT, "work/muan-airport-budget/reportn-preview/og.png")

MAIN_IMG = os.path.join(ROOT, "work/2026-12-04_154kv_media/03_photos_own/대표이미지_현수막_줌크롭.jpg")
IMG2 = os.path.join(ROOT, "work/2026-12-04_yeongam3_media/01_official_photo/영암군청_전경_공식보도자료.png")
IMG3 = os.path.join(ROOT, "work/2026-12-04_uchubi2_media/사진/14_민형배시장_직원공감톡톡_클로즈업_20261105.jpg")
IMG4 = os.path.join(ROOT, "work/gun_airport/mamcafe_banner_graphic.png")

img = Image.new("RGB", (W, H), WHITE)
d = ImageDraw.Draw(img)


def F(path, size):
    return ImageFont.truetype(path, size)


def wrap(text, font, maxw, draw):
    """공백 기준 줄바꿈. 한 단어가 넘치면 글자 단위로 자른다."""
    lines, cur = [], ""
    for word in text.split(" "):
        cand = word if not cur else cur + " " + word
        if draw.textlength(cand, font=font) <= maxw:
            cur = cand
            continue
        if cur:
            lines.append(cur)
        if draw.textlength(word, font=font) <= maxw:
            cur = word
        else:  # 아주 긴 단어
            piece = ""
            for ch in word:
                if draw.textlength(piece + ch, font=font) <= maxw:
                    piece += ch
                else:
                    lines.append(piece)
                    piece = ch
            cur = piece
    if cur:
        lines.append(cur)
    return lines


def wrap_smart(text, font, maxw, maxlines, draw):
    """말줄임표(…) 앞에서 끊는 것을 우선하는 줄바꿈."""
    if "…" in text:
        i = text.index("…") + 1
        p1, p2 = text[:i], text[i:].strip()
        l1 = wrap(p1, font, maxw, draw)
        l2 = wrap(p2, font, maxw, draw) if p2 else []
        if len(l1) == 1 and l1 and len(l2) <= maxlines - 1:
            return l1 + l2
    return wrap(text, font, maxw, draw)[:maxlines]


def draw_lines(lines, font, x, y, fill, lh):
    for i, ln in enumerate(lines):
        d.text((x, y + i * lh), ln, font=font, fill=fill)
    return y + len(lines) * lh


def cover(path, w, h, focus_x=0.5, focus_y=0.5):
    """비율 유지 크롭(cover). focus 는 0~1 위치."""
    im = Image.open(path).convert("RGB")
    src_ratio = im.width / im.height
    dst_ratio = w / h
    if src_ratio > dst_ratio:
        new_h = im.height
        new_w = int(round(im.height * dst_ratio))
        left = int(round((im.width - new_w) * focus_x))
        left = max(0, min(im.width - new_w, left))
        im = im.crop((left, 0, left + new_w, new_h))
    else:
        new_w = im.width
        new_h = int(round(im.width / dst_ratio))
        top = int(round((im.height - new_h) * focus_y))
        top = max(0, min(im.height - new_h, top))
        im = im.crop((0, top, new_w, top + new_h))
    return im.resize((w, h), Image.LANCZOS)


def paste_rounded(canvas, tile, x, y, radius=12, border=None):
    mask = Image.new("L", tile.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tile.width - 1, tile.height - 1], radius=radius, fill=255)
    canvas.paste(tile, (x, y), mask)
    if border:
        ImageDraw.Draw(canvas).rounded_rectangle(
            [x, y, x + tile.width - 1, y + tile.height - 1], radius=radius, outline=border, width=2)


# ── 상단 라벨 ──────────────────────────────────────────────
f_brand = F(FONT_B, 38)
f_label = F(FONT_B, 24)
f_url = F(FONT_R, 23)

d.text((M, 90), "취재N", font=f_brand, fill=NAVY)
bw = d.textlength("취재N", font=f_brand)
bar_x = M + bw + 18
d.line([(bar_x, 98), (bar_x, 124)], fill=(205, 211, 220), width=2)
d.text((bar_x + 18, 98), "단독 기사 링크모음 (7편)", font=f_label, fill=(78, 90, 106))

url = "reportn.co.kr"
uw = d.textlength(url, font=f_url)
d.text((RIGHT - uw, 100), url, font=f_url, fill=LGREY)

d.line([(M, 138), (RIGHT, 138)], fill=RULE, width=2)

# ── 메인 1번 ───────────────────────────────────────────────
MAIN_W, MAIN_H = 396, 223     # 16:9
MX, MY = M, 140
paste_rounded(img, cover(MAIN_IMG, MAIN_W, MAIN_H, focus_x=0.5, focus_y=0.45), MX, MY, radius=10)

TX = MX + MAIN_W + 34
TW = RIGHT - TX

f_kick = F(FONT_B, 23)
d.text((TX, 156), "행정감시", font=f_kick, fill=RED)

f_main = F(FONT_B, 39)
main_lines = wrap_smart("목포시가 허가한 ‘데이터센터 선로’…한전 계약은 신안 압해읍", f_main, TW, 4, d)
y = draw_lines(main_lines, f_main, TX, 196, NAVY, 51)

f_meta = F(FONT_R, 21)
meta = "목포시·한전·윈드쏠라 확인 · 서면 질의 2026-00537호"
m_lines = wrap(meta, f_meta, TW, d)
draw_lines(m_lines[:2], f_meta, TX, 302, GREY, 29)

d.line([(M, 384), (RIGHT, 384)], fill=RULE, width=2)

# ── 하단 3줄 ──────────────────────────────────────────────
ROWS = [
    ("영암군, 선관위 직원 참석 저녁 식사비 군 예산 집행…장부엔 ‘이튿날 낮 결제’", IMG2, dict(focus_x=0.5, focus_y=0.5)),
    ("민형배 시장, 직원 인사예산으로 언론인 간담회…전국 광역단체 중 유일", IMG3, dict(focus_x=0.5, focus_y=0.17)),
    ("전남광주, 무안공항 예산으로 민간·군공항 이전 홍보…맘카페 배너까지", IMG4, dict(special=True)),
]

THUMB = 88
PITCH = 90
ROW_Y = 392
TX2 = M + THUMB + 24
TW2 = RIGHT - TX2

f_row = F(FONT_B, 33)

for i, (title, path, opt) in enumerate(ROWS):
    y = ROW_Y + i * PITCH
    if opt.get("special"):
        # 데이터 그래픽은 네이비 타일에 담아 문서 느낌으로
        tile = Image.new("RGB", (THUMB, THUMB), NAVY)
        g = Image.open(path).convert("RGB").crop((0, 0, 1200, 660))
        gw = THUMB - 8
        gh = int(round(g.height * gw / g.width))
        if gh > THUMB - 8:
            gh = THUMB - 8
            gw = int(round(g.width * gh / g.height))
        g = g.resize((gw, gh), Image.LANCZOS)
        tile.paste(g, ((THUMB - gw) // 2, (THUMB - gh) // 2))
    else:
        tile = cover(path, THUMB, THUMB, **opt)
    paste_rounded(img, tile, M, y, radius=8, border=RULE)

    lines = wrap_smart(title, f_row, TW2, 2, d)
    lh = 42
    ty = y + (THUMB - lh * len(lines)) // 2 + 2
    draw_lines(lines, f_row, TX2, ty, INK, lh)

img.save(OUT, optimize=True)
img.save(OUT_ALIAS, optimize=True)
print("saved", OUT, img.size)
print("saved", OUT_ALIAS, img.size)
