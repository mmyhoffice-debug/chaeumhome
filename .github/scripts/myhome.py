# 전국 공공임대 공고 수집(LH + SH·GH·지방공사·지자체 등 마이홈포털에 올라오는 모든 기관) — data.go.kr '국토교통부_마이홈포털 공공주택 모집공고 조회 서비스'
# 결과: data/myhome/all.json (청약 노트의 임대·분양 칸이 읽음). LH 공고는 'pan'(LH 공고번호)으로 lh.py 목록과 합쳐, 접수 시작일·보증금·월세를 채운다.
import json, os, re, sys, time, urllib.request, urllib.parse, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agencies
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ.get('DATA_GO_KR_KEY', '')
sk = KEY if '%' in KEY else urllib.parse.quote(KEY, safe='')
OUT = 'data/myhome/all.json'
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
keep_from = (today - datetime.timedelta(days=30)).isoformat()


def ymd(v):
    m = re.search(r'(\d{4})\D{0,3}(\d{2})\D{0,3}(\d{2})', str(v or ''))
    return '-'.join(m.groups()) if m else ''


def num(v): return int(float(re.sub(r'[^0-9.]', '', str(v or '')) or 0))


def get(page):
    u = f'https://apis.data.go.kr/1613000/HWSPR02/rsdtRcritNtcList?serviceKey={sk}&pageNo={page}&numOfRows=100'
    for tr in range(4):
        try:
            t = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'chaeumhome-bot'}), timeout=25).read().decode('utf-8', 'replace')
            j = json.loads(t); j = j.get('response', j); b = j.get('body') or {}
            if str((j.get('header') or {}).get('resultCode', '0')).strip('0'): raise ValueError(str(j.get('header')))
            it = b.get('item') or b.get('items') or []
            if isinstance(it, dict): it = it.get('item') or []
            return (it if isinstance(it, list) else [it]), int(b.get('totalCount') or 0)
        except Exception as e:
            print('  재시도', page, tr + 1, str(e).replace(sk, '***')[:200]); time.sleep(5 * (tr + 1))
    return None, 0


rows, full = [], False
for page in range(1, 61):
    it, total = get(page)
    if it is None: break
    rows += it
    if not it or page * 100 >= total: full = True; break
print('받은 줄', len(rows), '전부 받음' if full else '일부만 받음')
if not rows: print('마이홈을 못 받음 — 지난 목록 이어 쓰고 공사 게시판만 새로 받음')
G = {}
for o in rows:
    org = str(o.get('suplyInsttNm') or '')
    m = re.search(r'panId=([^&]+)', str(o.get('url') or '')); pan = m.group(1) if m else ''
    lh = bool(re.search('LH|토지주택', org))
    end, posted = ymd(o.get('endDe')), ymd(o.get('rcritPblancDe'))
    if not end or end < keep_from: continue
    i = str(o.get('pblancId') or o.get('pblancNm'))
    g = G.setdefault(i, {'id': i, 'title': o.get('pblancNm') or '', 'type': o.get('suplyTyNm') or o.get('houseTyNm') or '', 'org': 'LH' if lh else org, 'pan': pan,
                         'region': o.get('brtcNm') or '', 'sgg': [], 'status': o.get('sttusNm') or '', 'posted': posted, 'start': ymd(o.get('beginDe')), 'end': end,
                         'ann': ymd(o.get('przwnerPresnatnDe')), 'dep': [], 'rent': [], 'addr': o.get('fullAdres') or '', 'name': o.get('hsmpNm') or '',
                         'url': (o.get('url') if pan else '') or o.get('pcUrl') or o.get('url') or '', '_n': 0})
    g['_n'] += 1
    if o.get('brtcNm') and g['region'] != o['brtcNm']: g['region'] = '전국'   # 여러 시·도에 걸친 공고(전세임대 수시모집 등)는 모든 지역에서 보이게
    if o.get('signguNm') and o['signguNm'] not in g['sgg']: g['sgg'].append(o['signguNm'])
    if num(o.get('rentGtn')): g['dep'].append(num(o['rentGtn']))
    if num(o.get('mtRntchrg')): g['rent'].append(num(o['mtRntchrg']))
for g in G.values():
    for k in ('dep', 'rent'): g[k] = [min(g[k]), max(g[k])] if g[k] else []
    if g.pop('_n') > 1: g['addr'] = ''; g['name'] = ''
    if g['region'] == '전국': g['sgg'] = []
old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
prev = {x['id']: x for x in old.get('items', [])}
if not full:
    for i, x in prev.items():
        if i not in G and x['end'] >= keep_from and not re.match('(?:' + '|'.join(agencies.ALL) + r')\d', i): G[i] = x


def norm(t): return re.sub(r'\[[^\]]*\]|\([^)]*\)|\s|예비|입주자|모집|공고|및', '', t)


def read(nm):
    try: return agencies.ALL[nm][0](prev), ''
    except Exception as e: return [x for i, x in prev.items() if re.match(nm + r'\d', i)], str(e)[:200]


# 기관마다 마지막으로 잘 받은 때(ok)를 남긴다. 잠깐 못 받은 건 지난 목록으로 넘기고, 24시간 넘게 못 받으면 실행을 실패로 표시한다
now = datetime.datetime.now(datetime.timezone.utc); stamp = lambda d: d.strftime('%Y-%m-%d %H:%M')
ok, bad = dict(old.get('ok') or {}), []
with ThreadPoolExecutor(5) as ex: done = dict(zip(agencies.ALL, ex.map(read, agencies.ALL)))
for nm, (got, err) in done.items():
    org = agencies.ALL[nm][1]
    if err:
        print(nm.upper(), '못 받음, 지난 목록 이어 씀:', err)
        if ok.setdefault(nm, stamp(now)) < stamp(now - datetime.timedelta(hours=24)): bad.append(nm.upper())
    else: ok[nm] = stamp(now); print(nm.upper(), len(got))
    mine = [norm(x['title']) for x in G.values() if org in x['org']]
    for x in got:
        n = norm(x['title'])
        if x['end'] >= keep_from and not (n and any(n == k for k in mine)): G[x['id']] = x
res = sorted(G.values(), key=lambda x: (x['end'], x['id']))
os.makedirs('data/myhome', exist_ok=True)
json.dump({'updated': datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC'), 'complete': full, 'ok': ok, 'items': res}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
op = [x for x in res if x['end'] >= today.isoformat()]
cnt = {}
for x in op: cnt[x['org']] = cnt.get(x['org'], 0) + 1
print('저장', len(res), '열린 것', len(op), '기관별', cnt)
if bad or not full: raise SystemExit('일부 기관을 못 받음: ' + ' '.join(bad or ['마이홈']))   # 저장은 끝난 뒤. 실행을 실패로 표시해 메일 알림이 가게 함
