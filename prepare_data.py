# -*- coding: utf-8 -*-
"""
무안공항 활성화 사업 지출현황 정리 스크립트 (취재N)

사용법
  python3 prepare_data.py

입력  raw/ 폴더의 연도별 파일. 파일 이름에 회계연도(2024, 2025, 2026)가 들어 있어야 한다.
      - 지방재정365 '세부사업별 세출현황 > 지출현황'에서 내려받은 XLSX
      - 또는 같은 열(지급일자, 부서명, 지급내역, 편성목, 통계목, 지출액)을 가진 TSV/CSV
출력  data/spending.csv   전체 행(중복 표시 행 포함) + 중복표시·분류·GOAD 대조 열
      data/summary.json  연도별 합계·분류별 합계·검증 결과
      data/data.js       화면(index.html)이 읽는 자료

원칙
  - 원자료 행은 지우지 않는다. 조직개편으로 같은 지출이 두 부서 이름으로 올라간 행은
    '중복표시'를 붙이고 합계에서만 뺀다.
  - 같은 부서에서 같은 날 같은 금액이 여러 번 나오면 실제로 여러 번 지급했을 수 있으므로
    중복으로 처리하지 않는다.
  - 분류는 적요(지급내역) 문구만으로 기계적으로 정한다. 규칙은 RULES에 있다.
"""
import csv, json, os, re, sys, glob
from collections import defaultdict
from datetime import date

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, 'raw')
OUT = os.path.join(BASE, 'data')

# 연도별로 현재 소관 부서(중복 쌍에서 남기는 쪽)
KEEP_DEPT = {2024: '정책기획관', 2025: '도로정책과', 2026: '공항지원과'}

# 2025회계연도 검증값(기사 수치). 하나라도 다르면 공개하지 않는다.
CHECK_2025 = {
    '중복 제외 합계': 303849220,
    "'통합이전' 명시": 237128240,
    "'통합이전' 명시+'통합' 표기+군공항 관련": 240763740,
}

RULES = [  # (분류, 정규식) — 위에서부터 처음 맞는 규칙을 쓴다
    ("'통합이전' 명시", r'통합\s?이전'),
    ("'통합' 표기", r'통합'),
    ('군공항 관련(본지 분류)', r'6자 협의체|(^|[\s·‧])군 \*\*\*'),
    ('기타', r'여객기참사|표창장'),
    ('무안공항 홍보', r'(무안|활성화|kbc).*(홍보|캠페인|현수막|랭핑|광고|현황판)'),
    ('추진단 운영', r'추진단|업무추진비|시책추진|여비|프린터|물품|업무보고'),
    ('적요 가림·용도 불분명', r'.*'),
]
CATS = [r[0] for r in RULES]


def classify(text):
    for name, pat in RULES:
        if re.search(pat, text):
            return name


def won(s):
    s = str(s).replace(',', '').strip()
    return int(float(s)) if s not in ('', 'nan', 'None') else 0


def read_any(path):
    if path.lower().endswith('.xlsx'):
        import openpyxl
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        rows = [[('' if c is None else str(c)) for c in r] for r in ws.iter_rows(values_only=True)]
        hi = next(i for i, r in enumerate(rows) if '지급일자' in r)
        head, body = rows[hi], rows[hi + 1:]
    else:
        with open(path, encoding='utf-8-sig') as f:
            sample = f.read(2048); f.seek(0)
            rdr = csv.reader(f, delimiter='\t' if '\t' in sample else ',')
            rows = list(rdr)
        head, body = rows[0], rows[1:]
    idx = {h.strip(): i for i, h in enumerate(head)}
    need = ['지급일자', '부서명', '지급내역', '편성목', '통계목', '지출액']
    out = []
    for r in body:
        if not r or not str(r[idx['지급일자']]).strip():
            continue
        out.append({k: str(r[idx[k]]).strip() for k in need})
    return out


def fiscal_year(path):
    m = re.search(r'(20\d\d)', os.path.basename(path))
    if not m:
        sys.exit(f'파일 이름에 연도가 없습니다: {path}')
    return int(m.group(1))


def d(s):
    s = s.replace('-', '').replace('.', '')
    return date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def mark_duplicates(rows, fy):
    keep = KEEP_DEPT.get(fy)
    # 1) 같은 날·같은 적요·같은 금액이 서로 다른 부서로 올라간 경우
    groups = defaultdict(list)
    for r in rows:
        groups[(r['지급일자'], r['지급내역'], r['통계목'], r['지출액'])].append(r)
    for g in groups.values():
        by = defaultdict(list)
        for r in g:
            by[r['부서명']].append(r)
        if len(by) < 2:
            continue
        real = max(len(v) for v in by.values())  # 실제 지급 건수로 보는 값
        kept = 0
        for dept in sorted(by, key=lambda x: (x != keep, x)):
            for r in by[dept]:
                if kept < real:
                    kept += 1
                else:
                    r['중복표시'] = '중복(다른 부서 이름으로 같은 지출)'
    # 2) 짝이 안 맞는 행: 같은 적요·금액이 다른 부서에 10일 안쪽으로 따로 있는 경우
    single = [r for r in rows if not r['중복표시']]
    cnt = defaultdict(int)
    for r in single:
        cnt[(r['지급일자'], r['지급내역'], r['지출액'])] += 1
    for a in single:
        if a['중복표시'] or a['부서명'] == keep:
            continue
        for b in single:
            if b is a or b['중복표시'] or b['부서명'] == a['부서명']:
                continue
            if b['지급내역'] == a['지급내역'] and b['지출액'] == a['지출액'] \
               and 0 < abs((d(a['지급일자']) - d(b['지급일자'])).days) <= 10 \
               and cnt[(a['지급일자'], a['지급내역'], a['지출액'])] == 1:
                a['중복표시'] = f"중복 의심(지급일 다름: {b['부서명']} {b['지급일자']})"
                break


def main():
    files = sorted(glob.glob(os.path.join(RAW, '*.xlsx')) + glob.glob(os.path.join(RAW, '*.tsv'))
                   + glob.glob(os.path.join(RAW, '*.csv')))
    if not files:
        sys.exit('raw 폴더에 자료가 없습니다.')
    goad = {}
    gpath = os.path.join(OUT, 'goad_match.csv')
    if os.path.exists(gpath):
        with open(gpath, encoding='utf-8-sig') as f:
            for g in csv.DictReader(f):
                goad[(g['지급일자'], won(g['지출액']))] = g['대조ID']
    allrows = []
    for p in files:
        fy = fiscal_year(p)
        rows = read_any(p)
        for r in rows:
            r['회계연도'] = fy
            r['지출액'] = won(r['지출액'])
            r['중복표시'] = ''
        mark_duplicates(rows, fy)
        for r in rows:
            r['분류'] = classify(r['지급내역'])
            r['GOAD대조'] = goad.get((r['지급일자'], r['지출액']), '') if not r['중복표시'] else ''
        allrows += rows
    allrows.sort(key=lambda r: (r['회계연도'], r['지급일자']), reverse=True)

    os.makedirs(OUT, exist_ok=True)
    cols = ['회계연도', '지급일자', '부서명', '지급내역', '편성목', '통계목', '지출액', '중복표시', '분류', 'GOAD대조']
    with open(os.path.join(OUT, 'spending.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader(); w.writerows(allrows)

    summary = {}
    for fy in sorted({r['회계연도'] for r in allrows}):
        ys = [r for r in allrows if r['회계연도'] == fy]
        live = [r for r in ys if not r['중복표시']]
        cat = {c: sum(r['지출액'] for r in live if r['분류'] == c) for c in CATS}
        summary[fy] = {
            '전체 행': len(ys), '중복 표시 행': len(ys) - len(live),
            '중복 표시 행 금액': sum(r['지출액'] for r in ys if r['중복표시']),
            '중복 제외 합계': sum(r['지출액'] for r in live),
            '분류별': cat,
        }
    s25 = summary.get(2025)
    ok = None
    if s25:
        c = s25['분류별']
        got = {
            '중복 제외 합계': s25['중복 제외 합계'],
            "'통합이전' 명시": c["'통합이전' 명시"],
            "'통합이전' 명시+'통합' 표기+군공항 관련": c["'통합이전' 명시"] + c["'통합' 표기"] + c['군공항 관련(본지 분류)'],
        }
        ok = all(got[k] == v for k, v in CHECK_2025.items())
        print('\n[2025회계연도 검증]')
        for k, v in CHECK_2025.items():
            print(f"  {k}: {got[k]:,}원 (기준 {v:,}원) {'일치' if got[k] == v else '불일치'}")
    with open(os.path.join(OUT, 'summary.json'), 'w', encoding='utf-8') as f:
        json.dump({'연도별': summary, '2025 검증 통과': ok, '분류 규칙': RULES}, f, ensure_ascii=False, indent=1)
    meta = json.load(open(os.path.join(OUT, 'meta.json'), encoding='utf-8')) if os.path.exists(os.path.join(OUT, 'meta.json')) else {}
    goadrows = []
    if os.path.exists(gpath):
        with open(gpath, encoding='utf-8-sig') as f:
            goadrows = list(csv.DictReader(f))
    with open(os.path.join(OUT, 'data.js'), 'w', encoding='utf-8') as f:
        f.write('window.DATA=' + json.dumps({'rows': allrows, 'summary': summary, 'cats': CATS,
                                             'goad': goadrows, 'meta': meta, 'check2025': ok},
                                            ensure_ascii=False) + ';')
    for fy, s in summary.items():
        print(f"{fy}: {s['전체 행']}행, 중복 표시 {s['중복 표시 행']}행({s['중복 표시 행 금액']:,}원), 합계 {s['중복 제외 합계']:,}원")
    print('\n모든 검증값 일치' if ok else '\n검증값 불일치 — 공개하지 마십시오')


if __name__ == '__main__':
    main()
