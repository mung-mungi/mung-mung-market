#!/usr/bin/env python3
"""오늘의 데스크(p-desk.html) 자료 만들기 — 사용자 2026-12-27.
여러 페이지 자료를 한 장짜리 d/desk.json(가벼움)으로 모은다. Claude 크레딧 없이 Actions(desk.yml)에서 돈다.
- 미 국채 금리 지형: 재무부 공식 일별 금리(home.treasury.gov) → 월말값만 d/desk_tsy.json에 쌓아 둠(올해·작년만 다시 받음)
- 테마: d/desk_theme.json(브리핑·사람이 씀, 이틀 안이면 사용) → 없으면 허브 '오늘' 헤드라인 + 자동 숫자
- 바뀐 내용이 없으면 파일을 다시 쓰지 않음(헛커밋 방지)
"""
import csv, io, json, os, re, sys, datetime as dt, statistics as st, urllib.request, collections

R = sys.argv[1] if len(sys.argv) > 1 else '.'
P = lambda *a: os.path.join(R, *a)


def J(p, d=None):
    try:
        return json.load(open(P(p), encoding='utf-8'))
    except Exception:
        return d


MATS = [('3 Mo', '3M'), ('6 Mo', '6M'), ('1 Yr', '1Y'), ('2 Yr', '2Y'), ('3 Yr', '3Y'), ('5 Yr', '5Y'), ('7 Yr', '7Y'), ('10 Yr', '10Y'), ('20 Yr', '20Y'), ('30 Yr', '30Y')]
URL = 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv'


def tsy():
    """월말 금리 곡선 [{'d':'YYYY-MM-DD','v':[10개]}] + 역전 일수. 실패하면 쌓아 둔 것 그대로."""
    cache = J('d/desk_tsy.json', {}) or {}
    days = cache.get('days') or {}          # 'YYYY-MM-DD' -> [10]
    inv = cache.get('inv') or {}            # 연도 -> [역전일, 전체일]
    now = dt.date.today()
    years = [now.year - 1, now.year] if days else list(range(now.year - 10, now.year + 1))
    for y in years:
        try:
            req = urllib.request.Request(URL.format(y=y), headers={'User-Agent': 'Mozilla/5.0 mung-desk'})
            txt = urllib.request.urlopen(req, timeout=25).read().decode('utf-8', 'replace')
        except Exception as e:
            print('tsy fail', y, e)
            continue
        n_inv = n_all = 0
        for r in csv.DictReader(io.StringIO(txt)):
            try:
                d = dt.datetime.strptime(r['Date'], '%m/%d/%Y').date()
                v = [float(r[m]) for m, _ in MATS]
            except Exception:
                continue
            n_all += 1
            n_inv += v[0] > v[7]
            days[d.isoformat()] = v
        if n_all:
            inv[str(y)] = [n_inv, n_all]
    # 월말값만 남기기(가볍게) + 최근 10일은 그대로
    keys = sorted(days)
    keep = {}
    for i, k in enumerate(keys):
        nxt = keys[i + 1] if i + 1 < len(keys) else None
        if nxt is None or nxt[:7] != k[:7] or k >= keys[max(0, len(keys) - 10)]:
            keep[k] = days[k]
    lo = (now - dt.timedelta(days=366 * 11)).isoformat()
    keep = {k: v for k, v in keep.items() if k >= lo}
    cache = {'days': keep, 'inv': inv, 'src': 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve'}
    old = J('d/desk_tsy.json')
    if old != cache:
        json.dump(cache, open(P('d/desk_tsy.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    ks = sorted(keep)
    surf = []
    for i, k in enumerate(ks):
        nxt = ks[i + 1] if i + 1 < len(ks) else None
        if nxt is None or nxt[:7] != k[:7]:
            surf.append([k, keep[k]])
    week = None
    last = dt.date.fromisoformat(ks[-1]) if ks else None
    if last:
        c = [k for k in ks if k <= (last - dt.timedelta(days=7)).isoformat()]
        week = keep[c[-1]] if c else None
    tot = [0, 0]
    for y, (a, b) in inv.items():
        if int(y) >= now.year - 10:
            tot[0] += a; tot[1] += b
    return surf, tot, week


def strip(s):
    return re.sub(r'\*\*', '', s or '').strip()


def wk(series, days=7):
    if not series:
        return None
    last = dt.date.fromisoformat(series[-1][0])
    tgt = (last - dt.timedelta(days=days)).isoformat()
    c = [v for d, v in series if d <= tgt]
    return c[-1] if c else None


def main():
    out = {}
    hub = J('d/hub.json', {}) or {}
    out['asof'] = hub.get('asof', '')
    today = hub.get('today') or {}
    out['issue'] = strip(today.get('headline', ''))
    cards = hub.get('cards') or {}
    out['cal'] = strip((cards.get('calendar') or {}).get('line', ''))
    out['shortline'] = strip((cards.get('shorts') or {}).get('line', ''))

    # 시세·사슬
    P_ = J('d/prices/prices.json', []) or []
    skip = {'시장 지수 ETF', '반도체 지수 ETF', '리츠'}
    cat = collections.OrderedDict()
    for x in sorted(P_, key=lambda x: x.get('order') or 0):
        if x.get('category') in skip or not x.get('price') or not x.get('m1_close'):
            continue
        cat.setdefault(x['category'], []).append([x['ticker'], (x.get('name') or '').split('(')[0], round((x['price'] / x['m1_close'] - 1) * 100, 1)])
    out['cat'] = cat
    q = next((x for x in P_ if x['ticker'] == 'QQQ'), None)
    if q and q.get('m1_close'):
        out['qqq'] = {'p': q['price'], 'c': round((q['price'] / q['m1_close'] - 1) * 100, 1), 'd': q.get('price_date')}
    want = ['QQQ', 'SOXX', 'NVDA', 'AVGO', 'MU', 'TSM', 'AMD', 'ORCL', 'CRWV', 'NBIS', 'IREN', 'ANET', 'VRT', 'GEV', 'META', 'MSFT', 'GOOGL', 'AMZN']
    out['tape'] = [[x['ticker'], x['price'], round((x['price'] / x['m1_close'] - 1) * 100, 1)] for x in P_ if x['ticker'] in want and x.get('price') and x.get('m1_close')]

    # 금리 지형
    surf, tot, wk10 = tsy()
    out['surf'] = surf
    out['mats'] = [b for _, b in MATS]
    out['inv'] = tot

    # 경고등 3판 점수
    F = J('d/lights/fresh.json', {}) or {}
    out['lights'] = {'score': F.get('score'), 'stage': F.get('stage'), 'bands': F.get('bands'), 'hist': (F.get('score_hist') or [])[-30:],
                     'head': (F.get('review') or {}).get('head') if isinstance(F.get('review'), dict) else None}
    sox = []
    for r in J('d/lights/lights_log.json', []) or []:
        if r.get('id') == 'soxdd' and r.get('val') is not None:
            sox.append((r['date'], r['val']))
    sox = sorted(dict(sox).items())[-60:]
    out['sox'] = sox

    fg = J('d/fng.json', {}) or {}
    out['fng'] = fg.get('fng'); out['vix'] = fg.get('vix')
    term = J('d/opt/term.json', []) or []
    out['term'] = term[-1] if term else None

    krw = [[k['date'], k['usdkrw']] for k in (J('d/fx/usdkrw.json', []) or []) if k.get('usdkrw')][-90:]
    out['krw'] = krw
    oil = [[x['date'], x['wti']] for x in (J('d/lights/oil.json', []) or []) if x.get('wti')][-90:]
    out['oil'] = oil

    # 돈줄 × 네오클라우드
    hy = [[x['date'], x['hy']] for x in (J('d/bond/hy_spread.json', []) or []) if x.get('hy') is not None]
    hyd = dict(hy)
    neo = ['CRWV', 'NBIS', 'IREN']
    px = collections.defaultdict(dict)
    for r in J('d/prices/history.json', []) or []:
        if r.get('ticker') in neo and r.get('kind', 'd') == 'd':
            px[r['ticker']][r['date']] = r['close']
    basket = []
    if all(px[t] for t in neo):
        dates = sorted(set.intersection(*[set(px[t]) for t in neo]))
        common = [d for d in dates if d in hyd][-180:]
        if common:
            base = {t: px[t][common[0]] for t in neo}
            basket = [[d, round(sum(px[t][d] / base[t] for t in neo) / 3 * 100, 1), hyd[d]] for d in common]
    out['neo'] = basket
    corr = None
    if len(basket) > 30:
        w = basket[::5]
        a = [w[i][1] / w[i - 1][1] - 1 for i in range(1, len(w))]; b = [w[i][2] - w[i - 1][2] for i in range(1, len(w))]
        try:
            ma, mb = st.mean(a), st.mean(b)
            corr = round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / ((sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5), 2)
        except Exception:
            corr = None
    out['neocorr'] = corr

    # 3관문
    G = (J('d/ideas/gates.json', {}) or {}).get('items') or {}
    allp = [[k, v.get('name')] for k, v in G.items() if (v.get('chain') or {}).get('lv', 0) >= 3 and (v.get('fin') or {}).get('lv', 0) >= 3 and (v.get('spot') or {}).get('lv', 0) >= 3 and not v.get('stop')]
    two = sum(1 for v in G.values() if (v.get('chain') or {}).get('lv', 0) >= 3 and (v.get('fin') or {}).get('lv', 0) >= 3 and not v.get('stop'))
    out['gates'] = {'n': len(G), 'all': allp, 'two': two, 'stop': sum(1 for v in G.values() if v.get('stop'))}

    # 목표주가 7일
    T = J('d/targets/events.json', []) or []
    if T:
        last = max(x['date'] for x in T)
        d0 = (dt.date.fromisoformat(last) - dt.timedelta(days=7)).isoformat()
        rec = [x for x in T if x['date'] > d0]
        up = [x for x in rec if x.get('pt_from') and (x.get('pt_to') or 0) > x['pt_from']]
        dn = [x for x in rec if x.get('pt_from') and x.get('pt_to') and x['pt_to'] < x['pt_from']]
        tops = collections.Counter(x['ticker'] for x in up).most_common(1)
        out['tg'] = {'last': last, 'n': len(rec), 'up': len(up), 'dn': len(dn), 'top': tops[0][0] if tops else None}

    # 실적 AI 판정
    E = (J('d/earn_feed.json', {}) or {}).get('items') or []
    out['earn'] = [[(e.get('name') or '').split(' ')[0], (e.get('date') or '')[5:], ('호재' if 'AI 관점 호재' in (e.get('sum') or '') else '경고' if 'AI 관점 경고' in (e.get('sum') or '') else '중립')] for e in E[:8]]

    # 경제지표: 예상치가 있으면 예상 대비, 없으면 전월 대비
    S = J('d/econ/series.json', {}) or {}
    cal = {x.get('id'): x for x in (J('d/econ/calendar.json', []) or []) + (J('d/econ/alert_extra.json', []) or []) if isinstance(x, dict)}
    ec = []
    for k, lab, u in [('cpi', 'CPI', '%'), ('core-cpi', '근원CPI', '%'), ('ppi', 'PPI 전월', '%'), ('nfp', '고용', '천'), ('ur', '실업률', '%')]:
        s = S.get(k) or {}
        p = s.get('pts') or []
        if len(p) < 2:
            continue
        per = p[-1][0]
        c = cal.get(f'{k}-{per}') or {}
        cons = c.get('consensus')
        ec.append({'k': lab, 'v': p[-1][1], 'prev': p[-2][1], 'cons': cons, 'u': u, 'per': per})
    out['econ'] = ec

    # 테마
    th = J('d/desk_theme.json')
    use = None
    if th and th.get('date'):
        try:
            if (dt.date.today() - dt.date.fromisoformat(th['date'])).days <= 2:
                use = th
        except Exception:
            pass
    if not use:
        chips = []
        sx = next((x for x in P_ if x['ticker'] == 'SOXX'), None)
        if sx and sx.get('m1_close'):
            chips.append(['반도체 1개월', f"{(sx['price'] / sx['m1_close'] - 1) * 100:+.1f}%", 'u' if sx['price'] >= sx['m1_close'] else 'd'])
        if surf:
            chips.append(['미 10년물', f"{surf[-1][1][7]:.2f}%", 'nn'])
        if out['tape']:
            b = max(out['tape'], key=lambda x: x[2])
            chips.append([b[0] + ' 1개월', f"{b[2]:+.1f}%", 'u'])
        use = {'name': '', 'chips': chips}
    out['theme'] = {'name': use.get('name', ''), 'chips': use.get('chips', []), 'line': use.get('line') or out['issue']}

    # 1주 전 값(비교 버튼)
    out['prev'] = {'y10': wk10[7] if wk10 else None, 'fng': (out['fng'] or {}).get('prev_week'), 'hy': wk(hy), 'sox': wk(sox), 'krw': wk(krw), 'oil': wk(oil),
                   'score': wk(out['lights']['hist']) if out['lights']['hist'] else None,
                   'vix': wk(sorted({r['date']: r['val'] for r in (J('d/lights/lights_log.json', []) or []) if r.get('id') == 'vix' and r.get('val') is not None}.items()))}

    s = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    try:
        old = open(P('d/desk.json'), encoding='utf-8').read()
    except Exception:
        old = ''
    if old != s:
        open(P('d/desk.json'), 'w', encoding='utf-8').write(s)
        print('desk.json 갱신', len(s))
    else:
        print('변화 없음')


if __name__ == '__main__':
    main()
