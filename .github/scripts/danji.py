# 단지 정보 수집기 — 매일 GitHub Actions가 실행. 키는 GitHub 비밀 칸(Secrets)에서만 읽음.
# 결과: data/danji/<slug>.json  (단지 페이지가 이 파일을 읽어 '단지 정보' 칸을 그림)
import json, os, math, urllib.request, urllib.parse, datetime, re, xml.etree.ElementTree as ET, traceback
K = {k: os.environ.get(k, '') for k in ['DATA_GO_KR_KEY', 'NEIS_KEY', 'SCHOOLINFO_KEY', 'VWORLD_KEY']}
CFG = json.load(open(os.path.join(os.path.dirname(__file__), 'danji.json'), encoding='utf-8'))
OUT = 'data/danji'; os.makedirs(OUT, exist_ok=True)
def get(url, timeout=25):
    req = urllib.request.Request(url, headers={'User-Agent': 'chaeumhome-bot/1.0', 'Referer': 'https://www.chaeumhome.com'})
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read().decode('utf-8', 'replace')
def sk(k):  # data.go.kr 키: 이미 인코딩된 키면 그대로
    return k if '%' in k else urllib.parse.quote(k, safe='')
def dist(a, b, c, d):
    R = 6371000; p = math.radians
    x = math.sin(p(c - a) / 2) ** 2 + math.cos(p(a)) * math.cos(p(c)) * math.sin(p(d - b) / 2) ** 2
    return round(2 * R * math.asin(math.sqrt(x)))
VW_OK = [True]
def geocode(addr):
    if not K['VWORLD_KEY'] or not VW_OK[0]: return None
    for typ in ('road', 'parcel'):
        try:
            u = ('https://api.vworld.kr/req/address?service=address&request=getcoord&version=2.0&crs=epsg:4326&format=json'
                 f'&type={typ}&address={urllib.parse.quote(addr)}&key={K["VWORLD_KEY"]}&domain=www.chaeumhome.com')
            j = json.loads(get(u))['response']
            if j.get('status') == 'OK':
                pt = j['result']['point']; return float(pt['y']), float(pt['x'])
        except Exception as e:
            print('  geocode 실패(브이월드는 해외 서버 접속을 막아 GitHub에선 안 될 수 있음)', e); VW_OK[0] = False; return None
    return None
def anchor(c):  # 단지 옆 정류장 이름으로 좌표 잡기(브이월드 대신, TAGO)
    u = (f'https://apis.data.go.kr/1613000/BusSttnInfoInqireService/getSttnNoList?serviceKey={sk(K["DATA_GO_KR_KEY"])}'
         f'&cityCode={c["city"]}&nodeNm={urllib.parse.quote(c["anchor_stop"])}&numOfRows=10&pageNo=1&_type=json')
    j = json.loads(get(u)); it = j['response']['body']['items']['item']
    it = it[0] if isinstance(it, list) else it
    return float(it['gpslati']), float(it['gpslong'])
def bus(lat, lon):
    u = (f'https://apis.data.go.kr/1613000/BusSttnInfoInqireService/getCrdntPrxmtSttnList?serviceKey={sk(K["DATA_GO_KR_KEY"])}'
         f'&gpsLati={lat}&gpsLong={lon}&numOfRows=30&pageNo=1&_type=json')
    t = get(u); j = json.loads(t)
    items = (((j.get('response') or {}).get('body') or {}).get('items') or {})
    items = items.get('item', []) if isinstance(items, dict) else []
    if isinstance(items, dict): items = [items]
    out = []
    for it in items:
        d = dist(lat, lon, float(it['gpslati']), float(it['gpslong']))
        out.append({'name': it.get('nodenm'), 'm': d})
    out.sort(key=lambda x: x['m']); return out[:6]
def schools(c, lat, lon):
    rows = []
    for pi in range(1, 8):
        u = (f'https://open.neis.go.kr/hub/schoolInfo?KEY={K["NEIS_KEY"]}&Type=json&pIndex={pi}&pSize=1000'
             f'&ATPT_OFCDC_SC_CODE={c["neis_office"]}')
        j = json.loads(get(u))
        if 'schoolInfo' not in j: break
        rr = j['schoolInfo'][1]['row']; rows += rr
        if len(rr) < 1000: break
    out = []
    for r in rows:
        ad = (r.get('ORG_RDNMA') or '') + ' ' + (r.get('ORG_RDNDA') or '')
        if all(a in ad for a in c['school_area'].split('|')) and (not c.get('school_any') or any(a in ad for a in c['school_any'])) and r.get('SCHUL_KND_SC_NM') in ('초등학교', '중학교', '고등학교'):
            g = geocode(r['ORG_RDNMA']) if lat else None; m = dist(lat, lon, *g) if g else None
            out.append({'name': r['SCHUL_NM'], 'kind': r['SCHUL_KND_SC_NM'], 'addr': r['ORG_RDNMA'], 'm': m})
    out.sort(key=lambda x: (x['m'] is None, x['m'] or 0)); return out[:8]
def trades(c):
    today = datetime.date.today(); res = []
    for lawd in c.get('lawds', [c['lawd']]):
     for k in range(4):
        y, m = today.year, today.month - k
        while m <= 0: y -= 1; m += 12
        ymd = f'{y}{m:02d}'
        u = (f'https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade?serviceKey={sk(K["DATA_GO_KR_KEY"])}'
             f'&LAWD_CD={lawd}&DEAL_YMD={ymd}&numOfRows=1000&pageNo=1')
        if c.get('trades_only'):
            try: t = get(u)
            except Exception: continue
        else: t = get(u)
        if c.get('trades_only') and '<item>' not in t: continue
        try: root = ET.fromstring(t)
        except ET.ParseError: print('  실거래 응답 이상', t[:200]); continue
        for it in root.iter('item'):
            g = lambda n: (it.findtext(n) or '').strip()
            try:
                if g('cdealType') == 'O': continue  # 해제된 거래 제외
                res.append({'apt': g('aptNm'), 'umd': g('umdNm'), 'area': float(g('excluUseAr')), 'floor': g('floor'),
                            'price': int(g('dealAmount').replace(',', '')), 'built': int(g('buildYear') or 0),
                            'date': f"{g('dealYear')}-{int(g('dealMonth')):02d}-{int(g('dealDay')):02d}"})
            except Exception: pass
    if c.get('trades_only'):
        if not res: raise ValueError('No transactions returned')
        res=list({tuple(r.items()):r for r in res}.values())
    # 비교용: 2018년 이후 준공 · 전용 80~86㎡
    lo, hi = c.get('area_rng', [80, 86])
    near = [r for r in res if (c.get('all_years') or r['built'] >= 2018) and lo <= r['area'] <= hi]
    near.sort(key=lambda r: r['date'], reverse=True)
    prices = sorted(r['price'] for r in near)
    med = prices[len(prices) // 2] if prices else None
    out = {'area_rng': [lo, hi], 'count_all': len(res), 'new84_count': len(near), 'new84_median': med, 'new84_recent': near[:6], 'months': 4}
    if c.get('umd_near'):  # 단지 주변 동만: 단지별 최근 거래로 비교표
        nb = [r for r in near if any(r['umd'].startswith(u) for u in c['umd_near'])]
        g = {}
        for r in nb: g.setdefault(r['apt'], []).append(r)
        rows = []
        for apt, rs in g.items():
            rs.sort(key=lambda r: r['date'], reverse=True); ps = sorted(r['price'] for r in rs)
            rows.append({'apt': apt, 'umd': rs[0]['umd'], 'built': rs[0]['built'], 'n': len(rs), 'last': rs[0]['price'], 'last_date': rs[0]['date'], 'last_floor': rs[0]['floor'], 'last_area': rs[0]['area'], 'median': ps[len(ps) // 2]})
        rows.sort(key=lambda r: -r['built'])
        out['near'] = rows if c.get('all_years') else rows[:10]; out['near_count'] = len(nb)
    return out
for slug, c in CFG.items():
    print('▶', slug)
    lat, lon = c.get('lat'), c.get('lon'); ok = False
    if c.get('anchor_stop'):
        try: lat, lon = anchor(c); ok = True; print('  기준 정류장 좌표', c['anchor_stop'], lat, lon)
        except Exception as e: print('  기준 정류장 실패', e)
    out = {'coord_ok': ok, 'slug': slug, 'name': c['name'], 'updated': datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC'), 'lat': lat, 'lon': lon}
    jobs = [('schools', lambda: schools(c, lat, lon)), ('trades', lambda: trades(c))]
    if c.get("trades_only"): jobs = [jobs[-1]]
    if ok: jobs.insert(0, ('bus', lambda: bus(lat, lon)))
    for key, fn in jobs:
        try:
            out[key] = fn(); print(' ', key, 'OK', (len(out[key]) if isinstance(out[key], list) else out[key].get('new84_count')))
        except Exception as e:
            print(' ', key, '실패', e); traceback.print_exc(limit=1); out[key] = None
    prev = os.path.join(OUT, slug + '.json')
    if os.path.exists(prev):  # 이번에 실패한 칸은 지난번 값 유지
        old = json.load(open(prev, encoding='utf-8'))
        for k in ('bus', 'schools', 'trades'):
            if k in out and out[k] is None and old.get(k) is not None: out[k] = old[k]
    json.dump(out, open(prev, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
