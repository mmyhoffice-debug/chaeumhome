# SH·GH와 각 지방공사의 임대 공고를 공사 공고 게시판에서 직접 읽는다.
# 공사들은 마이홈포털에 안 올리는 공고가 많아서 따로 받는다. myhome.py가 불러 쓰고, 같은 공고가 마이홈에 있으면 마이홈 것을 쓴다.
import datetime, html, re, time, urllib.parse, urllib.request
SH = 'https://www.i-sh.co.kr/app/lay2/program/S48T1581C563/www/brd/m_247/'
GH = 'https://apply.gh.or.kr/sb/sr/sr7150/selectPbancRentHouseList.do'


def get(u):
    for tr in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (compatible; chaeumhome-bot)'}), timeout=30).read().decode('utf-8', 'replace')
        except Exception as e:
            print('  재시도', u.split('/')[2], tr + 1, str(e)[:120]); time.sleep(4 * (tr + 1))
    raise RuntimeError(u.split('/')[2] + ' 못 받음')


def text(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<!--.*?-->|<(script|style).*?</\1>', ' ', h)))).strip()


def iso(y, m, d):
    try: return datetime.date(int(y), int(m), int(d)).isoformat()
    except ValueError: return ''


def item(i, title, typ, org, region, sgg, posted, start, end, url, nodate=False):
    return {'id': i, 'title': title, 'type': typ, 'org': org, 'pan': '', 'region': region, 'sgg': sgg, 'status': '', 'posted': posted, 'start': start, 'end': end,
            'ann': '', 'dep': [], 'rent': [], 'addr': '', 'name': '', 'url': url, 'nodate': nodate}


def period(t, posted):
    """본문에서 접수 기간. 확실하지 않으면 ('','')"""
    best = []
    for m in re.finditer(r'(?:접수|신청|청약|모집 ?기간)[^~]{0,40}?(20\d\d)\s*[.년]\s*(\d{1,2})\s*[.월]\s*(\d{1,2})[^~0-9]{0,12}(?:\d{1,2}\s*[:시]\s*\d{0,2}[^~0-9]{0,6})?~\s*(?:(20\d\d)\s*[.년]\s*)?(\d{1,2})\s*[.월]\s*(\d{1,2})', t):
        if re.search('서류|발표|계약|열람', t[max(0, m.start() - 12):m.start(1)]): continue
        y, a, b, y2, c, d = m.groups()
        s, e = iso(y, a, b), iso(y2 or y, c, d)
        # 순위별로 하루씩 받는 경우(예: 2순위 1.18, 3순위 1.19)까지 마감일에 넣는다
        rest = re.split('■|서류|발표|계약|경쟁률', t[m.end():m.end() + 500])[0]
        if e and '순위' in rest:
            for q in re.finditer(r'(20\d\d)\s*[.년]\s*(\d{1,2})\s*[.월]\s*(\d{1,2})', rest): e = max(e, iso(*q.groups()))
        if s and e and posted <= s <= e and (datetime.date.fromisoformat(e) - datetime.date.fromisoformat(s)).days <= 60: best.append((s, e))
    return (min(x[0] for x in best), max(x[1] for x in best)) if best else ('', '')


def kind(t):
    for k in ('미리내집', '장기전세', '행복주택', '국민임대', '영구임대', '통합공공임대', '매입임대', '전세임대', '청년안심주택', '희망하우징', '공공임대', '재개발임대', '도시형생활주택'):
        if k in t.replace(' ', ''): return '장기전세(미리내집)' if k == '미리내집' else k
    return '공공임대'


def sh(known):
    out, seen = [], set()
    since = (datetime.date.today() - datetime.timedelta(days=60)).isoformat()
    for page in range(1, 9):
        h = get(f'{SH}list.do?multi_itm_seq=2&page={page}')
        rows, fresh, oldest = 0, 0, '9999'
        for tr in re.findall(r'(?s)<tr[^>]*>(.*?)</tr>', h):
            m = re.search(r"\(\s*['\"]?(\d{5,7})['\"]?", tr); dt = re.search(r'20\d\d-\d\d-\d\d', tr); a = re.search(r'(?s)<a[^>]*>(.*?)</a>', tr)
            if not (m and dt and a): continue
            rows += 1; seq, posted, title = m.group(1), dt.group(0), re.sub(r'\s*NEW\s*$|^NEW\s+', '', text(a.group(1))); oldest = min(oldest, posted)
            if seq in seen: continue
            seen.add(seq); fresh += 1
            if posted < since or not re.search(r'모집', title) or re.search(r'발표|경쟁률|결과|당첨|선정|계약|상가|취소|변경 ?안내|순번|돌보미|채용|직원|위탁|운영기관 모집', title): continue
            i = 'sh' + seq
            if i in known and not known[i].get('nodate') and known[i]['end'] < datetime.date.today().isoformat(): out.append(known[i]); continue
            url = f'{SH}view.do?multi_itm_seq=2&seq={seq}'
            s, e = period(text(get(url)), posted); nd = not e
            if nd: e = (datetime.date.fromisoformat(posted) + datetime.timedelta(days=21)).isoformat()   # 화면에서 내리는 날짜로만 씀
            out.append(item(i, title, kind(title), 'SH', '서울특별시', [], posted, s, e, url, nd))
        if page == 1 and not rows: raise RuntimeError('SH 게시판 모양이 바뀜')
        if not fresh or oldest < since: break
    return out


def gh(known):
    out, seen = [], set()
    for page in range(1, 6):
        h = get(f'{GH}?pageIndex={page}'); rows, fresh, live = 0, 0, 0
        for tr in re.findall(r'(?s)<tr[^>]*>(.*?)</tr>', h):
            m = re.search(r'data-pbancNo="(\d+)"', tr); a = re.search(r'(?s)<a[^>]*data-pbancNo[^>]*>(.*?)</a>', tr); ds = re.findall(r'20\d\d-\d\d-\d\d', tr); bz = re.search(r'data-bizTyNm="([^"]*)"', tr)
            if not (m and a and len(ds) >= 2): continue
            rows += 1
            if m.group(1) in seen: continue
            seen.add(m.group(1)); fresh += 1; title = text(a.group(1))
            if ds[1] >= (datetime.date.today() - datetime.timedelta(days=30)).isoformat(): live += 1
            else: continue
            c = re.search(r'(?s)</a>.*?<td[^>]*>\s*([가-힣]+(?:시|군|구))', tr)
            typ = '분양' if '매각' in title else (bz.group(1) if bz and bz.group(1) else kind(title))
            out.append(item('gh' + m.group(1), title, typ, 'GH', '경기도', [c.group(1)] if c else [], ds[0], '', ds[1], GH))
        if page == 1 and not rows: raise RuntimeError('GH 게시판 모양이 바뀜')
        if not fresh or not live: break
    return out


# 모양이 비슷한 공사 게시판: (기관, 시·도, 목록 주소({p}=쪽), 상세 링크 안의 글번호, 임대 전용 게시판인가)
BOARDS = {
    'dudc': ('대구도시개발공사', '대구광역시', 'https://www.dudc.or.kr/ko/page.do?mnu_uid=101&appId=sale&pageNo={p}', r'board_idx=(\d+)', False),
    'dcco': ('대전도시공사', '대전광역시', 'https://www.dcco.kr/web/board/list.do?mId=43&page={p}', r'brdIdx=(\d+)', True),
    'umca': ('울산도시공사', '울산광역시', 'https://www.umca.co.kr/umca/bbs/list.do?bbsId=BBS_0000000000000004&mId=001001004000000000&pageIndex={p}', r'dataId=(\d+)', True),
    'cbdc': ('충북개발공사', '충청북도', 'https://www.cbdc.co.kr/zboard/list.do?lmCode=BBSMSTR_000000000028&pageIndex={p}', r'pd_pkid=(\d+)', False),
    'gdco': ('강원개발공사', '강원특별자치도', 'https://www.gdco.co.kr/customer/notice_list.php?strBoardID=NOTI&page={p}', r'intSeq=(\d+)', False),
}
SKIP = '발표|경쟁률|결과|당첨|선정|상가|취소|순번|돌보미|채용|직원|위탁|용지|평가위원|모니터|수행기관|대행|완료|종료|매입 ?공고|감독|협약'


def board(nm, known):
    org, region, url, idre, only = BOARDS[nm]
    today = datetime.date.today(); since = (today - datetime.timedelta(days=60)).isoformat(); out, seen = [], set()
    for page in range(1, 7):
        u = url.format(p=page); h = get(u); rows = fresh = 0; new = False
        for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', h):
            a = re.search(r'(?is)<a[^>]*href=["\']([^"\']*' + idre + r'[^"\']*)["\'][^>]*>(.*?)</a>', tr); dt = re.search(r'20\d\d[-.]\d\d[-.]\d\d', text(tr))
            if not (a and dt): continue
            rows += 1; no = a.group(2); posted = dt.group(0).replace('.', '-')
            if no in seen: continue
            seen.add(no); fresh += 1; new = new or posted >= since
            title = re.sub(r'^(\[(모집공고|주택임대|공고결과)\]\s*)+', '', text(a.group(3))); row = text(tr)
            if posted < since or '모집' not in title or re.search(SKIP, title) or '모집종료' in row or '[공고결과]' in row: continue
            if not only and not re.search('임대|주택|아파트', title): continue
            i = nm + no
            if i in known and not known[i].get('nodate') and known[i]['end'] < today.isoformat(): out.append(known[i]); continue
            link = urllib.parse.urljoin(u, html.unescape(a.group(1)))
            s, e = period(text(get(link)), posted); nd = not e
            if nd: e = (datetime.date.fromisoformat(posted) + datetime.timedelta(days=21)).isoformat()
            out.append(item(i, title, kind(title), org, region, [], posted, s, e, link, nd))
        if page == 1 and not rows: raise RuntimeError(org + ' 게시판 모양이 바뀜')
        if not fresh or not new: break
    return out
