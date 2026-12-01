# 유튜브 채널 새 영상(RSS)을 읽어, 제목·설명에 키워드가 들어간 영상을 공고 페이지(/g/슬러그/)에 자동 연결 → videos.json
import json, os, re, urllib.request, xml.etree.ElementTree as ET
CH='UC0N1hG3OIJ8Ik-WadEWf1ng'   # 공인중개사 이정제 (@estate_chaeum)
MAP=json.load(open('.github/scripts/match.json',encoding='utf-8'))   # {슬러그: {"kw":[키워드…], "since":"YYYY-MM-DD"}}
xml=urllib.request.urlopen(urllib.request.Request(f'https://www.youtube.com/feeds/videos.xml?channel_id={CH}',headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read()
ns={'a':'http://www.w3.org/2005/Atom','yt':'http://www.youtube.com/xml/schemas/2015','m':'http://search.yahoo.com/mrss/'}
items=[]
for e in ET.fromstring(xml).findall('a:entry',ns):
    vid=e.find('yt:videoId',ns).text; t=e.find('a:title',ns).text or ''; pub=e.find('a:published',ns).text[:10]
    d=e.find('m:group/m:description',ns); d=(d.text or '') if d is not None else ''
    items.append((pub,vid,t+' '+d))
items.sort(reverse=True)
cur=json.load(open('videos.json',encoding='utf-8')) if os.path.exists('videos.json') else {}
new=dict(cur)
for slug,c in MAP.items():
    if cur.get(slug): continue
    for pub,vid,txt in items:
        if pub>=c.get('since','2000-01-01') and all(any(k in txt for k in grp.split('|')) for grp in c['kw']):
            new[slug]=vid; print('연결',slug,vid); break
if new!=cur: json.dump(new,open('videos.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
