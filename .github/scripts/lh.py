# LH 임대·분양 공고 수집(전국) — data.go.kr '한국토지주택공사_분양임대공고문 조회 서비스'
# 결과: data/lh/all.json (청약 노트의 임대·분양 칸이 읽음)
# 누락 방지: 한 쪽이라도 못 받으면 지난번 목록을 버리지 않고 이어 쓴다. 조회 기간보다 오래된 상시·선착순 공고도 마감일까지 남긴다.
import json, os, time, urllib.request, urllib.parse, datetime
KEY = os.environ.get('DATA_GO_KR_KEY', '')
sk = KEY if '%' in KEY else urllib.parse.quote(KEY, safe='')
OUT = 'data/lh/all.json'
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
st = today - datetime.timedelta(days=180)
keep_from = (today - datetime.timedelta(days=45)).strftime('%Y.%m.%d')  # 마감 45일 지난 것은 버림


def get(page):
    u = ('https://apis.data.go.kr/B552555/lhLeaseNoticeInfo1/lhLeaseNoticeInfo1'
         f'?serviceKey={sk}&PG_SZ=100&PAGE={page}&PAN_ST_DT={st:%Y%m%d}&PAN_ED_DT={today:%Y%m%d}')
    for tr in range(4):
        try:
            t = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'chaeumhome-bot'}), timeout=40).read().decode('utf-8', 'replace')
            for part in json.loads(t):
                if isinstance(part, dict) and 'dsList' in part: return part['dsList'] or []
            raise ValueError('목록 없음 ' + t[:200].replace(sk, '***'))
        except Exception as e:
            print('  재시도', page, tr + 1, str(e).replace(sk, '***')); time.sleep(5 * (tr + 1))
    return None


prev = {}
if os.path.exists(OUT):
    prev = {x['id']: x for x in json.load(open(OUT, encoding='utf-8')).get('items', []) if x.get('id')}
new, full = {}, False
for page in range(1, 41):
    rows = get(page)
    if rows is None: print('못 받음', page); break
    for r in rows:
        i = r.get('PAN_ID') or r.get('PAN_NM')
        new.setdefault(i, {'title': r.get('PAN_NM'), 'type': r.get('AIS_TP_CD_NM') or r.get('UPP_AIS_TP_NM'), 'region': r.get('CNP_CD_NM'),
                           'status': r.get('PAN_SS'), 'posted': r.get('PAN_NT_ST_DT') or r.get('PAN_DT'), 'close': r.get('CLSG_DT'),
                           'url': r.get('DTL_URL'), 'id': i})
    if len(rows) < 100: full = True; break
if not new: raise SystemExit('LH 공고를 하나도 못 받음 — 지난 파일 유지')
got = len(new)
for i, x in prev.items():
    if i not in new and (not full or str(x.get('posted') or '') < f'{st:%Y.%m.%d}'): new[i] = x
res = [x for x in new.values() if not any(k in (x['type'] or '') for k in ('토지', '상가', '어린이집')) and (not x['close'] or x['close'] >= keep_from)]
res.sort(key=lambda r: (r['status'] == '접수마감', str(r['close'] or ''), str(r['id'])))
os.makedirs('data/lh', exist_ok=True)
json.dump({'updated': datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC'), 'complete': full, 'items': res}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('받은 공고', got, '전부 받음' if full else '일부만 받음(지난 목록 이어 씀)', '저장', len(res), '마감일 없음', len([x for x in res if not x['close']]))
