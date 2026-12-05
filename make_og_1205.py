# -*- coding: utf-8 -*-
"""reportn-preview og.png (1200x630) 재생성 — 12.4~12.5 단독 모음"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
NAVY = (15, 36, 62)
BAND = (18, 42, 72)
YEL = (242, 193, 78)
IVORY = (246, 244, 238)
GREY = (201, 211, 223)

BOLD = "/workspace/.local/share/fonts/MalgunGothic-Bold.ttf"
REG = "/workspace/.local/share/fonts/MalgunGothic.ttf"

img = Image.new("RGB", (W, H), NAVY)
d = ImageDraw.Draw(img)
d.rectangle([0, 0, 14, H], fill=YEL)
d.rectangle([0, 480, W, H], fill=BAND)


def fit(text, path, start, maxw, minsize):
    size = start
    while size > minsize:
        f = ImageFont.truetype(path, size)
        w = d.textlength(text, font=f)
        if w <= maxw:
            return f, w
        size -= 2
    f = ImageFont.truetype(path, minsize)
    return f, d.textlength(text, font=f)


X = 84
# 브랜드
f_brand = ImageFont.truetype(BOLD, 56)
d.text((X, 62), "취재N", font=f_brand, fill=IVORY)
bw = d.textlength("취재N", font=f_brand)
# 날짜
f_date = ImageFont.truetype(BOLD, 27)
dx = X + bw + 20
d.line([(dx, 82), (dx, 112)], fill=(74, 95, 120), width=2)
d.text((dx + 18, 82), "2026년 12월 5일 토요일", font=f_date, fill=GREY)

# 큰 제목
title = "12.4~12.5 단독 모음"
f_title, tw = fit(title, BOLD, 116, W - X * 2, 60)
d.text((X - 3, 150), title, font=f_title, fill=IVORY)

# 요약 3줄
lines = [
    ("목포 데이터센터 선로, 한전 계약은 신안 압해읍", YEL),
    ("영암군, 선관위 직원 저녁 식사비 군 예산 집행", IVORY),
    ("민형배 시장, 직원 인사예산으로 언론인 간담회", IVORY),
]
y = 330
for text, color in lines:
    f, _ = fit(text, BOLD, 31, W - X * 2, 20)
    d.text((X, y), text, font=f, fill=color)
    y += 53

# 하단 주소
f_url = ImageFont.truetype(BOLD, 30)
d.text((X, 540), "reportn.co.kr", font=f_url, fill=(140, 160, 185))

img.save("/workspace/work/muan-airport-budget/reportn-preview/og.png", optimize=True)
print("saved", img.size)
