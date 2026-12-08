# LH 임대·분양 공고 수집(대구) — data.go.kr '한국토지주택공사_분양임대공고문 조회 서비스'
import json, os, urllib.request, urllib.parse, datetime
KEY = os.environ.get('DATA_GO_KR_KEY', '')
sk = KEY if '%' in KEY else urllib.parse.quote(KEY, safe='')
today = datetime.date.today(); st = today - datetime.timedelta(days=75)
REG = {'27': '대구', '47': '경북', '': '전국'}
out = []
for cd, nm in REG.items():
    for page in range(1, 11):
        u = ('https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1'
             f'?serviceKey={sk}&PG_SZ=100&PAGE={page}' + (f'&CNP_CD={cd}' if cd else '') +
             f'&PAN_ST_DT={st:%Y%m%d}&PAN_ED_DT={today:%Y%m%d}')
        t = None
        for tr in range(4):
            try:
                t = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'chaeumhome-bot'}), timeout=40).read().decode('utf-8', 'replace'); break
            except Exception as e:
                print('  재시도', tr + 1, e); import time; time.sleep(5 * (tr + 1))
        if t is None: print('  건너뜀', nm, page); break
        try: j = json.loads(t)
        except Exception: print('응답 이상', t[:300]); raise
        rows = []
        for part in j if isinstance(j, list) else [j]:
            if isinstance(part, dict) and 'dsList' in part: rows = part['dsList'] or []
        print(nm, page, len(rows))
        for r in rows:
            out.append({'title': r.get('PAN_NM'), 'type': r.get('AIS_TP_CD_NM') or r.get('UPP_AIS_TP_NM'), 'region': r.get('CNP_CD_NM'),
                        'status': r.get('PAN_SS'), 'posted': r.get('PAN_NT_ST_DT') or r.get('PAN_DT'), 'close': r.get('CLSG_DT'),
                        'url': r.get('DTL_URL'), 'id': r.get('PAN_ID')})
        for r in out[-len(rows):] if rows else []: r['_set'] = nm
        if len(rows) < 100 or page >= (10 if not cd else 5): break
seen = set(); res = []
for r in out:
    k = r['id'] or r['title']
    if k in seen: continue
    seen.add(k); res.append(r)
res.sort(key=lambda r: (r['status'] not in ('접수중', '공고중'), str(r['close'] or '')))
os.makedirs('data/lh', exist_ok=True)
up = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')
dg = [dict((k, v) for k, v in r.items() if k != '_set') for r in res if r.get('_set') in ('대구', '경북')]
al = [dict((k, v) for k, v in r.items() if k != '_set') for r in res]
json.dump({'updated': up, 'items': dg}, open('data/lh/daegu.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'updated': up, 'items': al}, open('data/lh/all.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('대구경북', len(dg), '전국', len(al))
print('저장', len(res))
