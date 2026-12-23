// 청약 노트의 공공임대(LH·SH·GH·지방공사) 자동 목록 — 지역 이름, 집 공고만, 정정된 옛 공고 빼기, 두 자료 합치기
(function(){
  // 앞부분만 비교: '전남광주통합특별시', '대전광역시 외' 같은 이름도 놓치지 않게
  var SD=[['서울','서울'],['부산','부산'],['대구','대구'],['인천','인천'],['대전','대전'],['울산','울산'],['세종','세종'],['경기','경기'],['강원','강원'],['충청북','충북'],['충북','충북'],['충청남','충남'],['충남','충남'],['전북','전북'],['전라북','전북'],['전남','광주·전남'],['전라남','광주·전남'],['광주','광주·전남'],['경상북','경북'],['경북','경북'],['경상남','경남'],['경남','경남'],['제주','제주']];
  function region(x){ x=String(x||'').trim(); for(var i=0;i<SD.length;i++) if(x.indexOf(SD[i][0])===0) return SD[i][1]; return '전국'; }
  function key(x){ return String(x||'').replace(/\[[^\]]*\]|\([^)]*\)|\s|\d{8}_|예비|자격완화|입주자|모집|공고/g,''); }
  function ymd(x){ return String(x||'').replace(/\./g,'-').slice(0,10); }
  function today(){ return new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Seoul'}); }
  function clean(items){
    var a=(items||[]).filter(function(r){ return r.close && !/토지|상가|어린이집/.test(r.type||''); });
    return a.filter(function(r){
      if(r.status!=='정정공고중') return true;            // '정정공고중' = 새 정정공고로 바뀐 옛 공고. 새 공고가 있을 때만 뺀다
      var k=key(r.title);
      return !a.some(function(o){ return o!==r && o.region===r.region && o.status!=='정정공고중' && /정정공고/.test(o.title) && key(o.title)===k; });
    });
  }
  function ended(r){ return r.status==='접수마감' || ymd(r.close)<today(); }
  function pan(u){ var m=String(u||'').match(/panId=([^&]+)/); return m?m[1]:''; }
  function md2(x){ return x?x.slice(5).replace('-','.'):''; }
  function won(x){   // 1억 9,960만 · 1,377만 · 10.4만 (단위 '원'은 rng가 붙임)
    if(x<10000) return x.toLocaleString('ko-KR');
    if(x<1000000) return (Math.round(x/1000)/10)+'만';
    var m=Math.round(x/10000), e=Math.floor(m/10000), r=m%10000; return (e?e+'억':'')+(e&&r?' ':'')+(r?r.toLocaleString('ko-KR')+'만':''); }
  function rng(a){ if(!a||!a.length) return ''; var x=won(a[0]), y=won(a[1]); return (x===y?x:x+'~'+y)+' 원'; }
  function tabOf(t){ return /분양|매각/.test(t)&&!/임대/.test(t) ? '분양' : '임대'; }
  function idOf(x){ return String(x).replace(/[^0-9A-Za-z]/g,''); }
  // 마이홈 공고에서 접수일·보증금·월세·위치를 채운다
  function fill(it,m){
    it.start=m.start; it.pre=false;
    if(m.nodate){ it.stLabel='접수일은 공고문 확인'; it.sched=[['공고',md2(m.posted)]]; }
    else it.sched=m.start ? [['접수',md2(m.start)+(m.start!==m.end?'~'+md2(m.end):'')]] : [['공고',md2(m.posted)],['마감',md2(m.end)]];
    if(!m.start&&!m.nodate) it.pre=true; if(m.ann) it.sched.push(['발표',md2(m.ann)]);
    var k=[]; if(rng(m.dep)) k.push(['보증금',rng(m.dep)]); if(rng(m.rent)) k.push(['월 임대료',rng(m.rent)]); if(k.length) it.keys=k;
    if(m.sgg&&m.sgg.length) it.sgg=m.sgg.slice(0,3).join('·')+(m.sgg.length>3?' 외':'');
    if(m.addr) it.addr=m.addr;
    if(it.region==='전국') it.region=region(m.region);
    return it;
  }
  // 노트에 넣을 공공임대 목록을 만든다: LH 목록 + 마이홈(SH·GH·지방공사·지자체, LH 목록에 아직 없는 LH 공고). 같은 공고는 공고번호로만 가린다.
  function merge(lh,mh,have){
    var out=[], seen={}, byPan={}; (have||[]).forEach(function(it){ seen[it.id]=1; if(/^l/.test(it.id)&&pan(it.notice)) seen['p'+pan(it.notice)]=1; });
    (mh||[]).forEach(function(m){ if(m.pan) byPan[m.pan]=m; });
    var old={}, keep=clean(lh); (lh||[]).forEach(function(r){ old[r.id]=1; });
    keep.forEach(function(r){ if(!r.id||seen['p'+r.id]) return; seen['p'+r.id]=1;
      var it={id:'lh'+idOf(r.id), tab:tabOf((r.type||'')+((/임대/.test(r.type||''))?'':r.title)), badge:'LH '+(r.type||''), name:r.title, region:region(r.region), posted:ymd(r.posted), end:ymd(r.close),
        closed:r.status==='접수마감', pre:/공고중/.test(r.status||''), notice:r.url, sched:[['공고',String(r.posted||'')],['마감',String(r.close||'')]],
        src:'LH 분양임대공고(공공데이터포털) 자동 수집 · '+(r.status||''), copyname:r.title};
      out.push(byPan[r.id]?fill(it,byPan[r.id]):it); });
    // 마이홈에 같은 공고가 번호만 다르게 두 번 올라온 것(정정 등)은 나중 것 하나만
    var last={}; function same(m){ return [m.org,key(m.title),m.region,m.end].join('|'); }
    (mh||[]).forEach(function(m){ var k=same(m), o=last[k]; if(!o||String(m.posted)+m.id>String(o.posted)+o.id) last[k]=m; });
    (mh||[]).forEach(function(m){ if(!m.pan||!old[m.pan]){ if(last[same(m)]!==m) return; } if(!m.end||seen['l'+m.id]) return; if(m.pan&&(seen['p'+m.pan]||old[m.pan])) return; if(m.pan) seen['p'+m.pan]=1;
      out.push(fill({id:'mh'+idOf(m.id), tab:tabOf(m.type||''), badge:(m.org+' '+m.type).trim(), name:m.title, region:region(m.region), posted:m.posted, end:m.end,
        notice:m.url||'https://www.myhome.go.kr', src:m.org+' 공고(마이홈포털) 자동 수집', copyname:m.title},m)); });
    return out;
  }
  function get(u){ return fetch(u,{cache:'no-store'}).then(function(r){ return r.ok?r.json():null; }).catch(function(){ return null; }); }
  // add(목록, 갱신시각) — 한쪽을 못 받아도 받은 쪽은 보여 준다
  function load(have,add){
    Promise.all([get('/data/lh/all.json'),get('/data/myhome/all.json')]).then(function(a){
      var u=[a[0],a[1]].filter(Boolean).map(function(j){ return j.updated; }).sort().pop(); if(!u) return;
      add(merge(a[0]&&a[0].items,a[1]&&a[1].items,have), new Date(u.replace(' UTC','Z').replace(' ','T'))); });
  }
  window.LHD={load:load,merge:merge,pan:pan,region:region,key:key,ymd:ymd,today:today,clean:clean,ended:ended};
})();
