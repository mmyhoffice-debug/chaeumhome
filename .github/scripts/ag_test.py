import agencies as a,re,json
from concurrent.futures import ThreadPoolExecutor as T
b=re.search(r'id="BBS_ID"[^>]*value="(\w+)"',a.get(a.GNDC+'boardlist.do?seqId=0000006202')).group(1)
r=json.loads(a.get(f'{a.GNDC}getBbsArticleList.do?BBS_ID={b}&BBS_TYPE=L&CURRENT_PAGE=1'))
print('GN',{k:str(v)[:60] for k,v in r['resultList'][0].items()}); 
for x in r['resultList']: print('  ',x.get('CPDS_SUBJECT'),[str(v) for k,v in x.items() if 'DATE' in k or 'DT' in k])
def f(n):
    try: return a.ALL[n][0]({})
    except Exception as e: return repr(e)
with T(5) as t: R=dict(zip(a.ALL,t.map(f,a.ALL)))
for n,r in R.items():
    print('##',n,len(r) if isinstance(r,list) else r)
    if isinstance(r,list) and n not in('sh','gh'):
        for x in r: print('  ',x['title'],x['type'],x['posted'],x['start'],x['end'],'미정' if x['nodate'] else '',x['url'])
