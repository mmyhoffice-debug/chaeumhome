// LH 공고 공통 정리 (/lh/ 와 /note/ 가 같이 씀) — 지역 이름, 집 공고만, 정정된 옛 공고 빼기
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
  window.LHD={region:region,key:key,ymd:ymd,today:today,clean:clean,ended:ended};
})();
