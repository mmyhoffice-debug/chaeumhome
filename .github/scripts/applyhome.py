# 청약홈 아파트 청약 공고 수집 — data.go.kr '한국부동산원_청약홈 분양정보 조회 서비스'(api.odcloud.kr)
# 결과: data/applyhome/all.json  (청약 노트가 이 파일을 읽어 '청약' 탭에 자동으로 합침)
# 키: GitHub Secrets 의 DATA_GO_KR_KEY (LH 수집과 같은 키, 청약홈 분양정보 API 활용신청 필요)
import json, os, time, urllib.request, urllib.parse, datetime

KEY = os.environ.get('DATA_GO_KR_KEY', '')
BASE = 'https://api.odcloud.kr/api/ApplyhomeInfoDetailSvc/v1/'
OUT = 'data/applyhome/all.json'
KST = datetime.timezone(datetime.timedelta(hours=9))
today = datetime.datetime.now(KST).date()
since = (today - datetime.timedelta(days=60)).isoformat()   # 최근 60일 안에 나온 공고
keep_from = (today - datetime.timedelta(days=30)).isoformat()  # 마감 30일 지난 것은 버림


def mask(s):
    return str(s).replace(KEY, '***') if KEY else str(s)


def get(op, cond, page=1, per=500):
    q = {'page': page, 'perPage': per, 'serviceKey': urllib.parse.unquote(KEY)}
    q.update(cond)
    url = BASE + op + '?' + urllib.parse.urlencode(q)
    last = None
    for tr in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'chaeumhome-bot/1.0'})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode('utf-8', 'replace'))
        except Exception as e:
            last = e; print('  재시도', op, tr + 1, mask(e)); time.sleep(5 * (tr + 1))
    raise RuntimeError(op + ' 실패: ' + mask(last))


def all_rows(op, cond):
    rows, page = [], 1
    while page <= 10:
        j = get(op, cond, page)
        data = j.get('data') or []
        rows += data
        if len(rows) >= int(j.get('matchCount') or j.get('totalCount') or 0) or len(data) < 500:
            break
        page += 1
    return rows


def ymd(v):
    s = ''.join(ch for ch in str(v or '') if ch.isdigit())
    return f'{s[:4]}-{s[4:6]}-{s[6:8]}' if len(s) >= 8 else ''


def won(man):  # 만 원 → '4억 9,100만'
    man = int(man or 0)
    if man <= 0: return ''
    e, m = divmod(man, 10000)
    return (f'{e}억' if e else '') + (f' {m:,}만' if m else '') if e else f'{m:,}만'


prev = {}
if os.path.exists(OUT):
    try:
        for it in json.load(open(OUT, encoding='utf-8')).get('items', []):
            prev[it['id']] = it
    except Exception:
        pass

cond = {'cond[RCRIT_PBLANC_DE::GTE]': since}
items, errs = [], []
JOBS = [('apt', 'getAPTLttotPblancDetail', 'getAPTLttotPblancMdl'),
        ('remndr', 'getRemndrLttotPblancDetail', 'getRemndrLttotPblancMdl')]
for kind, op, mdl in JOBS:
    try:
        rows = all_rows(op, cond)
    except Exception as e:
        errs.append(str(e)); print(e)
        items += [dict(v, _mdl=mdl, _hm='', _pn='') for v in prev.values() if v.get('kind') == kind and v.get('end', '') >= keep_from]
        continue  # 이번에 못 받은 종류는 지난번 목록 유지
    print(kind, len(rows))
    for o in rows:
        start = ymd(o.get('RCEPT_BGNDE') or o.get('SUBSCRPT_RCEPT_BGNDE') or o.get('GNRL_RCEPT_BGNDE'))
        end = ymd(o.get('RCEPT_ENDDE') or o.get('SUBSCRPT_RCEPT_ENDDE') or o.get('GNRL_RCEPT_ENDDE'))
        if not end or end < keep_from:
            continue
        hm, pn = str(o.get('HOUSE_MANAGE_NO') or ''), str(o.get('PBLANC_NO') or '')
        iid = 'h' + hm + '_' + pn
        mv = str(o.get('MVN_PREARNGE_YM') or '')
        url = str(o.get('PBLANC_URL') or '')
        items.append({
            'id': iid, 'kind': kind, 'name': o.get('HOUSE_NM') or '',
            'type': o.get('HOUSE_DTL_SECD_NM') or o.get('HOUSE_SECD_NM') or '',
            'area': o.get('SUBSCRPT_AREA_CODE_NM') or '', 'addr': o.get('HSSPLY_ADRES') or '',
            'posted': ymd(o.get('RCRIT_PBLANC_DE')), 'start': start, 'end': end,
            'spsply': [ymd(o.get('SPSPLY_RCEPT_BGNDE')), ymd(o.get('SPSPLY_RCEPT_ENDDE'))],
            'rank1': ymd(o.get('GNRL_RNK1_CRSPAREA_RCPTDE')),
            'ann': ymd(o.get('PRZWNER_PRESNATN_DE')),
            'cntrct': [ymd(o.get('CNTRCT_CNCLS_BGNDE')), ymd(o.get('CNTRCT_CNCLS_ENDDE'))],
            'units': int(o.get('TOT_SUPLY_HSHLDCO') or 0),
            'movein': (mv[:4] + '.' + mv[4:6]) if len(mv) >= 6 else '',
            'home': o.get('HMPG_ADRES') or '', 'url': url if url.startswith('http') else '',
            'company': o.get('BSNS_MBY_NM') or '',
            '_mdl': mdl, '_hm': hm, '_pn': pn,
        })

# 주택형별 최고 분양가 → '○억부터 (84㎡)'. 지난번에 받은 값은 다시 묻지 않음
for it in items:
    old = prev.get(it['id'])
    if old and old.get('price'):
        it['price'], it['priceNote'] = old['price'], old.get('priceNote', ''); continue
    try:
        ms = get(it['_mdl'], {'cond[HOUSE_MANAGE_NO::EQ]': it['_hm'], 'cond[PBLANC_NO::EQ]': it['_pn']}, per=100).get('data') or []
        best = None
        for m in ms:
            amt = int(str(m.get('LTTOT_TOP_AMOUNT') or '0').replace(',', '') or 0)
            if amt and (best is None or amt < best[0]):
                ty = str(m.get('HOUSE_TY') or '').split('.')[0].lstrip('0')
                best = (amt, ty)
        if best:
            it['price'] = won(best[0]) + ' 원'
            it['priceNote'] = '부터' + (f' ({best[1]}㎡)' if best[1] else '') + ' · 최고가 기준'
    except Exception as e:
        print('  분양가 못 받음', it['name'], mask(e))

for it in items:
    for k in ('_mdl', '_hm', '_pn'): it.pop(k, None)

seen, res = set(), []
for it in sorted(items, key=lambda r: (r['end'], r['name'])):
    if it['id'] in seen: continue
    seen.add(it['id']); res.append(it)

if not res and prev and errs:
    print('이번 수집 실패 — 지난 파일 유지'); raise SystemExit(0)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({'updated': datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC'), 'since': since, 'errors': errs, 'items': res},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('저장', len(res), '오류', len(errs))
