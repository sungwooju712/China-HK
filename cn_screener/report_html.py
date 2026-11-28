# -*- coding: utf-8 -*-
"""결과 화면(HTML) — 애플 톤 클린 UI.

- 라이트/다크 전환(시스템 설정 기본, 토글 선택은 localStorage 기억)
- 종목명 한글/현지어 탭(표의 종목명 열이 바뀐다)
- 관심종목(별표) 담기/빼기 + 지정 간격 현재가 감시(프로그램 실행 중에만 동작)
"""
from html import escape

from .report_common import COLUMNS, conditions_text, name_pair, row_display

# 다크 팔레트(요청값 고정): 배경 #000000 · 카드 #1C1C1E · 본문 #F5F5F7 · 보조 #A1A1A6
#                          구분선 #2C2C2E · 포인트 #0A84FF
CSS = """
:root{
  --bg:#FFFFFF; --section:#F5F5F7; --card:#FFFFFF; --text:#1D1D1F; --muted:#6E6E73;
  --line:#E5E5EA; --accent:#0071E3; --accent-soft:#EAF3FE; --accent-ink:#0058B6;
  --up:#0F7B3F; --down:#B3261E; --danger:#B3261E; --btn:#0071E3;
  --price-up:#D70015; --price-down:#0A57C2; --star:#F5A623;
  --seg-bg:#F0F0F3; --seg-on:#FFFFFF;
  --radius:18px; --radius-sm:12px;
  --shadow:0 1px 2px rgba(0,0,0,.04), 0 8px 24px rgba(0,0,0,.05);
  color-scheme:light;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#000000; --section:#0F0F10; --card:#1C1C1E; --text:#F5F5F7; --muted:#A1A1A6;
    --line:#2C2C2E; --accent:#0A84FF; --accent-soft:#0A2A45; --accent-ink:#6FB4FF;
    --up:#30D158; --down:#FF6961; --danger:#FF6961; --btn:#1273E0;
    --price-up:#FF453A; --price-down:#64A8FF; --star:#FFD60A;
    --seg-bg:#1C1C1E; --seg-on:#3A3A3C;
    --shadow:0 1px 2px rgba(0,0,0,.5), 0 8px 24px rgba(0,0,0,.4);
    color-scheme:dark;
  }
}
:root[data-theme="dark"]{
  --bg:#000000; --section:#0F0F10; --card:#1C1C1E; --text:#F5F5F7; --muted:#A1A1A6;
  --line:#2C2C2E; --accent:#0A84FF; --accent-soft:#0A2A45; --accent-ink:#6FB4FF;
  --up:#30D158; --down:#FF6961; --danger:#FF6961; --btn:#1273E0;
  --price-up:#FF453A; --price-down:#64A8FF; --star:#FFD60A;
  --seg-bg:#1C1C1E; --seg-on:#3A3A3C;
  --shadow:0 1px 2px rgba(0,0,0,.5), 0 8px 24px rgba(0,0,0,.4);
  color-scheme:dark;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--bg);color:var(--text);
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","SF Pro Text","Pretendard",
  "Malgun Gothic","맑은 고딕",system-ui,"Segoe UI",sans-serif;
  -webkit-font-smoothing:antialiased;font-feature-settings:"tnum";}
body{transition:background-color .2s ease,color .2s ease}
[hidden]{display:none !important}
html[data-view="watch"] #screenView{display:none !important}
html[data-view="screen"] #watchView{display:none !important}
.wrap{max-width:1180px;margin:0 auto;padding:56px 28px 96px}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:24px;flex-wrap:wrap}
.eyebrow{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:600;margin:0 0 12px}
h1{font-size:44px;line-height:1.08;letter-spacing:-.02em;margin:0 0 12px;font-weight:700}
.sub{color:var(--muted);font-size:15px;line-height:1.6;margin:0}
.actions{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:flex-end}
.btn{display:inline-flex;align-items:center;gap:8px;padding:11px 18px;border-radius:980px;
  background:var(--btn);color:#fff;text-decoration:none;font-size:14px;font-weight:600;
  border:1px solid transparent;transition:transform .15s ease,opacity .15s ease;cursor:pointer;
  font-family:inherit}
.btn:hover{opacity:.9}
.btn.secondary{background:transparent;color:var(--text);border-color:var(--line)}
.btn.theme{background:transparent;color:var(--text);border-color:var(--line);min-width:112px;
  justify-content:center}
.btn.theme .ico{display:inline-flex;align-items:center}
.btn:disabled{opacity:.45;cursor:default}
.seg{display:inline-flex;background:var(--seg-bg);border-radius:980px;padding:3px;gap:2px;
  border:1px solid var(--line)}
.seg button{appearance:none;border:0;background:transparent;color:var(--muted);font:inherit;
  font-size:13.5px;font-weight:600;padding:8px 16px;border-radius:980px;cursor:pointer;
  transition:background-color .18s ease,color .18s ease;font-family:inherit;white-space:nowrap}
.seg button[aria-selected="true"]{background:var(--seg-on);color:var(--text);
  box-shadow:0 1px 2px rgba(0,0,0,.12)}
.seg button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.toolbar{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;
  margin:34px 0 0;padding:14px 16px;background:var(--section);border-radius:var(--radius-sm)}
.toolbar .lab{font-size:12.5px;color:var(--muted);font-weight:600;letter-spacing:.02em}
.toolbar .right{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:26px 0 12px}
.card{background:var(--section);border-radius:var(--radius);padding:24px 22px;border:1px solid transparent}
.card .k{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:600}
.card .v{font-size:32px;font-weight:700;letter-spacing:-.02em;margin:10px 0 6px}
.card .v small{font-size:15px;font-weight:500;color:var(--muted);margin-left:4px}
.card .n{font-size:13px;color:var(--muted);line-height:1.5}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0 8px}
.chip{font-size:13px;padding:7px 14px;border-radius:980px;background:var(--section);color:var(--text);
  border:1px solid var(--line)}
.note{color:var(--muted);font-size:13px;line-height:1.7;margin:16px 0 0}
section.block{margin-top:64px}
.block-head{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;margin-bottom:6px}
.block-head h2{font-size:26px;letter-spacing:-.01em;margin:0;font-weight:700}
.count{font-size:13px;font-weight:600;color:var(--accent-ink);background:var(--accent-soft);
  padding:4px 11px;border-radius:980px}
.block p.desc{margin:6px 0 18px;color:var(--muted);font-size:14px;line-height:1.6}
.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:var(--radius);background:var(--card);
  box-shadow:var(--shadow)}
table{border-collapse:collapse;width:100%;min-width:1080px;font-size:13px}
thead th{position:sticky;top:0;background:var(--section);color:var(--muted);font-weight:600;font-size:11.5px;
  letter-spacing:.02em;text-align:left;padding:13px 12px;border-bottom:1px solid var(--line);white-space:nowrap;z-index:1}
tbody td{padding:13px 12px;border-bottom:1px solid var(--line);white-space:nowrap;vertical-align:middle}
tbody tr:last-child td{border-bottom:none}
tbody tr:hover td{background:var(--section)}
td.num,th.num{text-align:right}
td.c,th.c{text-align:center}
td.name{font-weight:600}
td.tick{color:var(--muted)}
td.note-cell{color:var(--muted);font-size:12px;white-space:normal;min-width:120px}
.nm{display:none}
.nm-print{display:none}
html[data-name="ko"] .nm-ko{display:inline}
html[data-name="local"] .nm-local{display:inline}
html:not([data-name]) .nm-ko,html:not([data-name]) .nm-local{display:inline}
.nm-local{color:var(--muted);font-weight:400;margin-left:6px;font-size:12px}
.auto{color:var(--muted);font-size:10px;vertical-align:super;margin-left:2px}
/* 관심종목 별표 */
td.star-cell,th.star-cell{width:38px;padding:6px 4px 6px 14px;text-align:left}
button.star{appearance:none;border:0;background:transparent;color:var(--muted);cursor:pointer;
  font-size:16px;line-height:1;padding:5px 5px;border-radius:9px;font-family:inherit;
  transition:background-color .15s ease,color .15s ease,transform .12s ease}
button.star:hover{background:var(--seg-bg);color:var(--text);transform:scale(1.08)}
button.star:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
button.star.on{color:var(--star)}
button.star:disabled{opacity:.35;cursor:not-allowed;transform:none}
/* 관심종목 화면 */
.watchbar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:6px 0 18px}
.wstatus{font-size:13px;color:var(--muted);line-height:1.5}
.wstatus b{color:var(--text);font-weight:600}
.wmeta{font-size:12.5px;color:var(--muted);margin-left:auto}
.wbulb{display:inline-block;width:8px;height:8px;border-radius:99px;background:var(--muted);margin-right:7px;
  vertical-align:middle}
.wbulb.on{background:var(--up);box-shadow:0 0 0 3px rgba(48,209,88,.16)}
.wbulb.warn{background:#FF9F0A;box-shadow:0 0 0 3px rgba(255,159,10,.18)}
.wbulb.err{background:var(--danger);box-shadow:0 0 0 3px rgba(255,105,97,.16)}
.warnbox{background:var(--section);border:1px solid var(--line);border-radius:var(--radius-sm);
  padding:14px 16px;font-size:13px;color:var(--muted);line-height:1.65;margin:0 0 16px}
.up{color:var(--price-up)}
.down{color:var(--price-down)}
.flat{color:var(--muted)}
td.price{font-weight:600}
.wdash{color:var(--muted)}
.nowatch{color:var(--muted);font-size:14px;padding:30px 4px}
.empty{background:var(--section);border-radius:var(--radius);padding:36px 28px;color:var(--muted);font-size:14px}
.grid2{display:grid;grid-template-columns:1.15fr .85fr;gap:20px;margin-top:20px}
.panel{background:var(--section);border-radius:var(--radius);padding:26px 24px}
.panel h3{margin:0 0 14px;font-size:16px;font-weight:650}
.panel dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:10px 18px;font-size:13.5px}
.panel dt{color:var(--muted)}
.panel dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}
ul.plain{margin:0;padding-left:18px;color:var(--muted);font-size:13.5px;line-height:1.85}
footer{margin-top:72px;border-top:1px solid var(--line);padding-top:28px;color:var(--muted);font-size:12.5px;line-height:1.9}
footer b{color:var(--text);font-weight:600}
::-webkit-scrollbar{width:11px;height:11px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:#C7C7CC;border-radius:99px;border:3px solid var(--bg)}
:root[data-theme="dark"] ::-webkit-scrollbar-thumb,
:root:not([data-theme="light"]) ::-webkit-scrollbar-thumb{background:#3A3A3C}
@media (prefers-color-scheme: light){
  :root:not([data-theme="dark"]) ::-webkit-scrollbar-thumb{background:#C7C7CC}
}
@media (max-width:900px){
  h1{font-size:32px}
  .wrap{padding:36px 18px 64px}
  .cards{grid-template-columns:repeat(2,1fr)}
  .grid2{grid-template-columns:1fr}
  .actions{justify-content:flex-start}
  .wmeta{margin-left:0}
}
@media (max-width:520px){
  .cards{grid-template-columns:1fr}
  h1{font-size:28px}
  .seg button{padding:8px 12px;font-size:13px}
}
@media print{
  :root,:root[data-theme="dark"]{--bg:#FFFFFF;--section:#F5F5F7;--card:#FFFFFF;
    --text:#1D1D1F;--muted:#6E6E73;--line:#E5E5EA;--accent:#0071E3;--accent-soft:#EAF3FE;
    --btn:#0071E3;--shadow:none;color-scheme:light}
  .actions,.toolbar,.star-cell{display:none}
  #watchView{display:none !important}
  html[data-view="watch"] #screenView{display:block !important}
  .table-wrap{box-shadow:none}
  thead th{position:static}
  section.block{page-break-inside:auto}
  tr{page-break-inside:avoid}
  /* 인쇄물에는 두 이름을 함께 보여 준다 */
  html[data-name] .nm-ko,html[data-name] .nm-local{display:inline !important}
  html[data-name] thead .nm-ko,html[data-name] thead .nm-local{display:none !important}
  thead .nm-print{display:inline !important}
  .nm-local{margin-left:0}
  .nm-local:before{content:" ("}
  .nm-local:after{content:")"}
}
"""

# 머리에서 바로 테마·탭·화면 상태를 적용해 깜빡임을 막는다
HEAD_JS = """
(function(){try{
  var t=localStorage.getItem('cns-theme');
  if(t==='light'||t==='dark'){document.documentElement.setAttribute('data-theme',t);}
  var n=localStorage.getItem('cns-name')||'ko';
  document.documentElement.setAttribute('data-name',(n==='local')?'local':'ko');
  var v=localStorage.getItem('cns-view');
  document.documentElement.setAttribute('data-view',(v==='watch')?'watch':'screen');
}catch(e){document.documentElement.setAttribute('data-name','ko');}})();
"""

BODY_JS = """
(function(){
  var root=document.documentElement;
  var SUN='<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.6M12 18.9v2.6M2.5 12h2.6M18.9 12h2.6M5.2 5.2l1.9 1.9M16.9 16.9l1.9 1.9M18.8 5.2l-1.9 1.9M7.1 16.9l-1.9 1.9"/></svg>';
  var MOON='<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M21 12.8A8.6 8.6 0 1 1 11.2 3a6.8 6.8 0 0 0 9.8 9.8z"/></svg>';
  var btn=document.getElementById('themeBtn');
  var btnTxt=document.getElementById('themeTxt');
  var ico=document.getElementById('themeIco');
  var seg=document.getElementById('nameSeg');
  var viewSeg=document.getElementById('viewSeg');

  function systemDark(){return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;}
  function effective(){var t=root.getAttribute('data-theme');return t||(systemDark()?'dark':'light');}
  function paintTheme(){
    var dark=effective()==='dark';
    btn.setAttribute('aria-pressed',dark?'true':'false');
    btn.title=dark?'다크 모드 — 누르면 라이트로 바뀝니다':'라이트 모드 — 누르면 다크로 바뀝니다';
    btnTxt.textContent=dark?'다크':'라이트';
    ico.innerHTML=dark?MOON:SUN;
  }
  function paintSeg(el){
    var mode=root.getAttribute('data-name')||'ko';
    Array.prototype.forEach.call(el.querySelectorAll('button'),function(b){
      b.setAttribute('aria-selected', b.getAttribute('data-mode')===mode?'true':'false');
    });
  }
  function paintView(){
    var v=root.getAttribute('data-view')||'screen';
    Array.prototype.forEach.call(viewSeg.querySelectorAll('button'),function(b){
      b.setAttribute('aria-selected', b.getAttribute('data-view')===v?'true':'false');
    });
  }
  btn.addEventListener('click',function(){
    var next=effective()==='dark'?'light':'dark';
    root.setAttribute('data-theme',next);
    try{localStorage.setItem('cns-theme',next);}catch(e){}
    paintTheme();
  });
  seg.addEventListener('click',function(e){
    var b=e.target.closest('button'); if(!b) return;
    root.setAttribute('data-name',b.getAttribute('data-mode'));
    try{localStorage.setItem('cns-name',b.getAttribute('data-mode'));}catch(e){}
    paintSeg(seg);
  });
  viewSeg.addEventListener('click',function(e){
    var b=e.target.closest('button'); if(!b) return;
    root.setAttribute('data-view',b.getAttribute('data-view'));
    try{localStorage.setItem('cns-view',b.getAttribute('data-view'));}catch(e){}
    paintView(); paintWatch();
  });
  if(window.matchMedia){
    var mq=window.matchMedia('(prefers-color-scheme: dark)');
    var onChange=function(){ if(!root.getAttribute('data-theme')) paintTheme(); };
    if(mq.addEventListener) mq.addEventListener('change',onChange); else if(mq.addListener) mq.addListener(onChange);
  }
  paintTheme(); paintSeg(seg); paintView();

  /* --------------------------------------------------- 관심종목 · 현재가 감시 */
  var API=(location.protocol==='file:')?null:'api/';
  var ITEM={items:[],interval:300,count:0,max:200};
  var QUOTE={};           /* key → quote */
  var MON={running:false,timer:null,delay:0,failures:0,lastAt:null,quoteTime:null,notice:''};
  var LIST_SEQ=0;   /* 목록을 바꾼 횟수 — 늦게 도착한 옛 응답이 덮어쓰지 않게 */
  var FX={CNY:null,HKD:null};
  var body=document.getElementById('watchBody');
  var statusEl=document.getElementById('watchStatus');
  var metaEl=document.getElementById('watchMeta');
  var toggleBtn=document.getElementById('watchToggle');
  var noticeEl=document.getElementById('watchNotice');
  var countEl=document.getElementById('watchCount');
  var intervalSeg=document.getElementById('intervalSeg');
  var fileNote=document.getElementById('watchFileNote');

  function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  function keyOf(m,c){return m+':'+c;}
  function tickerOf(it){return it.market==='HK'?it.code+'.HK':it.code+'.'+(it.code.charAt(0)==='6'?'SH':'SZ');}
  function fxOf(m){return m==='HK'?FX.HKD:FX.CNY;}
  function fmtPrice(v){ if(v==null) return '—';
    return Number(v).toLocaleString('ko-KR',{minimumFractionDigits:2,maximumFractionDigits:2}); }
  function fmtKr(v){ if(v==null) return '—';
    return Number(v).toLocaleString('ko-KR',{maximumFractionDigits:0}); }
  function signed(v){ if(v==null) return '—'; var s=Number(v);
    return (s>0?'+':'')+s.toFixed(2); }

  function setStatus(kind,text){
    statusEl.innerHTML='<span class="wbulb '+(kind||'')+'"></span>'+text;
  }
  function note(msg){
    if(!noticeEl) return;
    if(msg){noticeEl.innerHTML=msg;noticeEl.hidden=false;} else {noticeEl.hidden=true;}
  }

  function rowHtml(it){
    var q=QUOTE[keyOf(it.market,it.code)]||null;
    var cur=it.market==='HK'?'HKD':'CNY';
    var fx=fxOf(it.market);
    var price=q&&q.price!=null?q.price:null;
    var pct=q&&q.change_pct!=null?q.change_pct:null;
    var chg=q&&q.change!=null?q.change:null;
    var cls=pct==null?'flat':(pct>0?'up':(pct<0?'down':'flat'));
    var arrow=pct==null?'':(pct>0?'▲':(pct<0?'▼':'—'));
    var krw=(price!=null&&fx)?price*fx:null;
    var stamp=q&&q.quote_time?q.quote_time.slice(11):'—';
    var nameKo=it.name_ko||it.name||'';
    var nameLocal=it.name||'';
    return '<tr data-key="'+esc(keyOf(it.market,it.code))+'">'+
      '<td class="name"><span class="nm nm-ko">'+esc(nameKo)+'</span>'+
        '<span class="nm nm-local">'+esc(nameLocal)+'</span></td>'+
      '<td class="tick">'+esc(tickerOf(it))+'</td>'+
      '<td class="num price">'+(price!=null?fmtPrice(price):'<span class="wdash">—</span>')+
        (price!=null?' <span class="tick">'+cur+'</span>':'')+'</td>'+
      '<td class="num '+cls+'">'+(pct!=null?arrow+' '+signed(pct)+'%':'—')+'</td>'+
      '<td class="num '+cls+'">'+(chg!=null?signed(chg):'—')+'</td>'+
      '<td class="num">'+(krw!=null?fmtKr(krw):'—')+'</td>'+
      '<td class="c tick">'+esc(stamp)+'</td>'+
      '<td class="c"><button type="button" class="star on" data-remove="'+esc(keyOf(it.market,it.code))+
        '" title="관심종목에서 빼기">★</button></td>'+
    '</tr>';
  }

  function renderWatch(){
    if(!body) return;
    if(countEl) countEl.textContent=ITEM.count+'종목';
    if(!ITEM.items.length){
      body.innerHTML='<tr><td colspan="8" class="nowatch">아직 담은 종목이 없습니다. '+
        '스크리닝 결과 표의 왼쪽 <b>☆</b> 를 누르면 이 목록에 담깁니다.</td></tr>';
    }else{
      body.innerHTML=ITEM.items.map(rowHtml).join('');
    }
    Array.prototype.forEach.call(intervalSeg.querySelectorAll('button'),function(b){
      b.setAttribute('aria-selected', Number(b.getAttribute('data-sec'))===Number(ITEM.interval)?'true':'false');
    });
  }

  function markStars(){
    var set={};
    ITEM.items.forEach(function(it){set[keyOf(it.market,it.code)]=true;});
    Array.prototype.forEach.call(document.querySelectorAll('button.star[data-market]'),function(b){
      var on=!!set[keyOf(b.getAttribute('data-market'),b.getAttribute('data-code'))];
      b.classList.toggle('on',on);
      b.textContent=on?'★':'☆';
      b.title=on?'관심종목에서 빼기':'관심종목에 담기';
    });
  }

  function jget(url){
    return fetch(url,{cache:'no-store'}).then(function(r){return r.json();});
  }
  function jpost(url,payload){
    return fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload)}).then(function(r){return r.json();});
  }

  function applyList(d){
    if(!d) return;
    if(d.items){ITEM.items=d.items;ITEM.count=d.items.length;}
    if(d.interval){ITEM.interval=d.interval;}
    if(d.max){ITEM.max=d.max;}
    if(d.fx){FX.CNY=d.fx.CNY;FX.HKD=d.fx.HKD;}
    renderWatch(); markStars();
  }

  function loadWatch(){
    if(!API){
      if(fileNote) fileNote.hidden=false;
      if(toggleBtn){toggleBtn.disabled=true;}
      setStatus('warn','파일로 연 화면 — 감시를 쓸 수 없습니다');
      return;
    }
    var mark=LIST_SEQ;
    jget(API+'watchlist').then(function(d){
      if(!d||!d.ok) throw new Error('watchlist');
      if(mark!==LIST_SEQ) return;      /* 그 사이 담기/빼기가 있었다 */
      applyList(d);
      if(!MON.running) setStatus('', ITEM.count? '대기 — 감시 시작을 누르세요':'대기 — 담은 종목 없음');
      paintWatch();
    }).catch(function(){
      setStatus('warn','관심종목을 불러오지 못했습니다');
    });
  }

  function effectiveDelay(){
    var sec=Number(ITEM.interval)||300;
    if(sec<300 && ITEM.count>30){ sec=300; }
    return sec*1000;
  }

  function schedule(ms){
    if(MON.timer) clearTimeout(MON.timer);
    MON.timer=setTimeout(fetchNow, ms);
  }

  function fetchNow(){
    if(!MON.running||!API) return;
    if(!ITEM.items.length){ stopWatch('담은 종목이 없습니다'); return; }
    var items=ITEM.items.map(function(it){return it.market+':'+it.code;}).join(',');
    setStatus('on','시세를 받는 중…');
    jget(API+'quotes?items='+encodeURIComponent(items)).then(function(d){
      if(!MON.running) return;
      if(d&&d.fx){FX.CNY=d.fx.CNY;FX.HKD=d.fx.HKD;}
      if(d&&d.ok){
        var map={};
        (d.quotes||[]).forEach(function(q){map[keyOf(q.market,q.code)]=q;});
        QUOTE=map;
        MON.failures=0;
        MON.lastAt=new Date();
        MON.quoteTime=d.quote_time||null;
        MON.notice='';
        renderWatch();
        setStatus('on','감시 중');
        if(metaEl){
          var t=MON.lastAt.toTimeString().slice(0,8);
          metaEl.textContent='마지막 갱신 '+t+(MON.quoteTime?' · 시세 시각 '+MON.quoteTime.slice(11):'')+
            ' · '+(effectiveDelay()/60000)+'분 간격';
        }
        schedule(effectiveDelay());
      }else{
        throw new Error((d&&d.error)||'quotes');
      }
    }).catch(function(err){
      MON.failures+=1;
      var base=effectiveDelay();
      var wait=Math.min(600000, base*Math.pow(2,Math.min(4,MON.failures)));
      setStatus('err','시세를 받지 못했습니다 ('+MON.failures+'회) — '+(wait/60000)+'분 뒤 다시 시도');
      note('시세 서버 응답이 없거나 차단되었습니다. 간격을 자동으로 늘려 재시도합니다. '+
           '계속 실패하면 잠시 후 다시 시작해 주세요.<br><span class="wdash">'+
           esc(String(err&&err.message||err))+'</span>');
      schedule(wait);
    });
  }

  function startWatch(){
    if(!API) return;
    if(!ITEM.items.length){ note('관심종목을 먼저 담아 주세요.'); return; }
    if(Number(ITEM.interval)<300 && ITEM.count>30){
      note('1분 간격은 관심종목 30개 이하에서만 됩니다. 지금은 '+ITEM.count+'개라 <b>5분</b>으로 늘렸습니다.');
      setIntervalRemote(300);
    }
    MON.running=true; MON.failures=0;
    if(toggleBtn) toggleBtn.textContent='감시 정지';
    note(MON.notice);
    fetchNow();
  }
  function stopWatch(msg){
    MON.running=false;
    if(MON.timer){clearTimeout(MON.timer);MON.timer=null;}
    if(toggleBtn) toggleBtn.textContent='감시 시작';
    setStatus('',msg||'일시 정지 — 다시 시작할 수 있습니다');
  }

  function setIntervalRemote(sec){
    LIST_SEQ+=1;
    ITEM.interval=sec;
    if(!API){renderWatch();return;}
    jpost(API+'watchlist',{action:'interval',interval:sec}).then(function(d){
      if(d&&d.ok) applyList(d);
    }).catch(function(){});
  }

  if(toggleBtn){
    toggleBtn.addEventListener('click',function(){
      if(MON.running) stopWatch(); else startWatch();
    });
  }
  if(intervalSeg){
    intervalSeg.addEventListener('click',function(e){
      var b=e.target.closest('button'); if(!b) return;
      var sec=Number(b.getAttribute('data-sec'));
      if(sec===Number(ITEM.interval)) return;
      if(sec<300 && ITEM.count>30){
        note('1분 간격은 관심종목 30개 이하에서만 됩니다(현재 '+ITEM.count+'개).');
        return;
      }
      setIntervalRemote(sec);
      renderWatch();
      if(MON.running) schedule(effectiveDelay());
    });
  }
  document.addEventListener('click',function(e){
    var rm=e.target.closest('button[data-remove]');
    if(rm){ e.preventDefault();
      var parts=rm.getAttribute('data-remove').split(':');
      removeItem(parts[0],parts[1]); return; }
    var st=e.target.closest('button.star[data-market]');
    if(st && !st.disabled){ e.preventDefault();
      var m=st.getAttribute('data-market'), c=st.getAttribute('data-code');
      if(st.classList.contains('on')) removeItem(m,c);
      else addItem(m,c,st.getAttribute('data-name-local')||'',st.getAttribute('data-name-ko')||'');
    }
  });

  function addItem(market,code,nameLocal,nameKo){
    if(!API){ note('관심종목 저장은 프로그램으로 실행해 연 화면에서만 됩니다.'); return; }
    LIST_SEQ+=1;
    jpost(API+'watchlist',{action:'add',market:market,code:code,name:nameLocal,name_ko:nameKo})
      .then(function(d){
        if(d&&d.ok){ applyList(d); if(!MON.running&&!ITEM.items.length){} }
        else note(d&&d.message?esc(d.message):'담지 못했습니다');
      }).catch(function(){note('담지 못했습니다 — 프로그램 화면에서 다시 시도해 주세요.');});
  }
  function removeItem(market,code){
    if(!API){ note('관심종목 저장은 프로그램으로 실행해 연 화면에서만 됩니다.'); return; }
    LIST_SEQ+=1;
    delete QUOTE[keyOf(market,code)];
    jpost(API+'watchlist',{action:'remove',market:market,code:code}).then(function(d){
      if(d&&d.ok){
        applyList(d);
        if(!ITEM.items.length && MON.running) stopWatch('담은 종목이 없습니다');
      }
    }).catch(function(){});
  }

  function paintWatch(){
    if(metaEl && !MON.lastAt) metaEl.textContent= API? '간격 '+(Number(ITEM.interval)/60)+'분' : '';
  }

  loadWatch();
  renderWatch();
})();
"""


def _name_cell(row):
    ko, local, auto = name_pair(row)
    ko_html = escape(str(ko))
    if auto:
        ko_html += '<span class="auto" title="공식 한글명이 아니라 한자 상용어 규칙으로 자동 변환한 음역입니다.">\u203b</span>'
    return ('<td class="name"><span class="nm nm-ko">%s</span>'
            '<span class="nm nm-local">%s</span></td>' % (ko_html, escape(str(local))))


def _star_cell(row):
    market = row.get("market") or "A"
    code = escape(str(row.get("code") or ""))
    ko, local, _auto = name_pair(row)
    return ('<td class="star-cell"><button type="button" class="star" data-market="%s" data-code="%s" '
            'data-name-ko="%s" data-name-local="%s" title="관심종목에 담기">\u2606</button></td>'
            % (escape(market), code, escape(str(ko)), escape(str(local))))


def _section_html(section, cfg):
    rows = section["rows"]
    head = (
        '<div class="block-head"><h2>%s</h2><span class="count">%d종목</span></div>'
        '<p class="desc">%s · %s</p>'
        % (escape(section["title"]), section["count"], escape(section["desc"]),
           escape(conditions_text(cfg)))
    )
    if not rows:
        return ('<section class="block">' + head + ('<div class="empty">조건을 통과한 종목이 없습니다(0건). '
                       '통과 종목이 없는 사유는 아래 데이터 점검을 참고하세요.</div>') + '</section>')
    th_cells = ['<th class="star-cell"></th>']
    for c in COLUMNS:
        cls = "num" if c["align"] == "right" else ("c" if c["align"] == "center" else "")
        if c["key"] == "name":
            label = ('<span class="nm nm-ko">%s</span><span class="nm nm-local">%s</span>'
                     '<span class="nm-print">종목명(한글)·현지어</span>'
                     % (escape(c.get("label_ko") or c["label"]), escape(c["label"])))
        else:
            label = escape(c["label"])
        th_cells.append('<th class="%s">%s</th>' % (cls, label))
    th = "".join(th_cells)
    body = []
    for row in rows:
        cells = [_star_cell(row)]
        values = row_display(row)
        for idx, (col, value) in enumerate(zip(COLUMNS, values)):
            if col["key"] == "name":
                cells.append(_name_cell(row))
                continue
            cls = "num" if col["align"] == "right" else ("c" if col["align"] == "center" else "")
            if col["key"] == "ticker":
                cls += " tick"
            elif col["key"] == "notes":
                cls = "note-cell"
            cells.append('<td class="%s">%s</td>' % (cls.strip(), escape(str(value))))
        body.append("<tr>%s</tr>" % "".join(cells))
    return ('<section class="block">' + head + ('<div class="table-wrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
                   % (th, "".join(body))) + '</section>')


def render(report, out_path):
    cfg = report["cfg"]
    fx = report["fx"]
    s = report["summary"]
    a_cnt = sum(sec["count"] for sec in report["sections"] if sec["market"] == "A")
    hk_cnt = sum(sec["count"] for sec in report["sections"] if sec["market"] == "HK")
    a_fin = next(sec["count"] for sec in report["sections"] if sec["key"] == "A_fin")
    a_non = next(sec["count"] for sec in report["sections"] if sec["key"] == "A_nonfin")
    hk_fin = next(sec["count"] for sec in report["sections"] if sec["key"] == "HK_fin")
    hk_non = next(sec["count"] for sec in report["sections"] if sec["key"] == "HK_nonfin")
    names = report.get("names") or {}

    def rate(cur):
        item = fx.get(cur) or {}
        if item.get("krw_per_unit"):
            return "%s/KRW %s" % (cur, format(item["krw_per_unit"], ",.2f"))
        return "%s 환율 없음" % cur

    price_a = (report["price_dates"].get("A") or "—")
    price_hk = (report["price_dates"].get("HK") or "—")
    warn_html = ""
    warnings = list(report["meta"].get("warnings") or []) + list(fx.get("_warnings") or [])
    if warnings:
        warn_html = ('<div class="panel"><h3>확인이 필요한 사항</h3><ul class="plain">%s</ul></div>'
                     % "".join("<li>%s</li>" % escape(w) for w in warnings))

    reasons = report["reasons"]
    funnel = [
        ("전체 조회 종목", s["universe"]["A"] + s["universe"]["HK"]),
        ("시가총액 조건 통과", s["passed_mv"]["A"] + s["passed_mv"]["HK"]),
        ("배당수익률 조건 통과", s["passed_div"]["A"] + s["passed_div"]["HK"]),
        ("최종 통과", a_cnt + hk_cnt),
    ]
    reason_labels = {
        "mktcap": "시가총액 미달",
        "dividend": "배당수익률 미달(또는 12개월 배당 없음)",
        "debt_over": "부채비율 100% 초과",
        "debt_missing": "부채비율 데이터 없음(판정 불가 제외)",
        "revenue_below": "매출액 기준 미달",
        "revenue_unknown_kept": "매출 판정 불가(통과 처리)",
        "fx_missing": "환율 없음",
    }
    reason_items = "".join("<li>%s: %s건</li>" % (escape(reason_labels.get(k, k)), format(v, ",d"))
                           for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]))
    missing = report["missing"]
    missing_items = "".join(
        "<li>%s: %s건</li>" % (escape(label), format(missing.get(key, 0), ",d"))
        for key, label in [("debt", "부채비율 값 없음"), ("revenue", "매출액 값 없음"),
                           ("industry", "업종 정보 없음"), ("dividend", "배당 데이터 없음")])

    sections_html = "".join(_section_html(sec, cfg) for sec in report["sections"])

    def pct(part):
        total = names.get("total") or 0
        return ("%.0f%%" % (part * 100.0 / total)) if total else "—"

    name_summary = ""
    if names:
        name_summary = (
            "<li>한글 종목명: 전체 %s종목 중 <b>%s종목</b>에 표시 — 네이버 증권 공식 표기 %s건"
            " · 한자 규칙 자동 음역 %s건 · 표기 없음 %s건 (%s).</li>"
            % (format(names.get("total", 0), ",d"), format(names.get("total", 0) - names.get("none", 0), ",d"),
               format(names.get("official", 0) + names.get("official_en", 0), ",d"),
               format(names.get("auto", 0), ",d"), format(names.get("none", 0), ",d"),
               pct(names.get("total", 0) - names.get("none", 0))))

    html_doc = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · {date}</title>
<script>{head_js}</script>
<style>{css}</style></head>
<body><div class="wrap">
<div class="top">
  <div>
    <p class="eyebrow">Monthly Screen · A-Shares &amp; Hong Kong</p>
    <h1>{title}</h1>
    <p class="sub">기준 {run_at} · A주 종가 {price_a} · 홍콩 종가 {price_hk}</p>
  </div>
  <div class="actions">
    <div class="seg" id="viewSeg" role="tablist" aria-label="화면 전환">
      <button type="button" role="tab" data-view="screen" aria-selected="true">스크리닝</button>
      <button type="button" role="tab" data-view="watch" aria-selected="false">관심종목</button>
    </div>
    <button type="button" class="btn theme" id="themeBtn" aria-pressed="false">
      <span class="ico" id="themeIco"></span><span id="themeTxt">라이트</span>
    </button>
    <a class="btn" href="{xlsx}">엑셀 내려받기</a>
    <a class="btn secondary" href="{pdf}">PDF 보고서</a>
  </div>
</div>

<div class="toolbar">
  <span class="lab">종목명 표시</span>
  <div class="right">
    <div class="seg" id="nameSeg" role="tablist" aria-label="종목명 언어">
      <button type="button" role="tab" data-mode="ko" aria-selected="true">한글명</button>
      <button type="button" role="tab" data-mode="local" aria-selected="false">현지어명</button>
    </div>
  </div>
</div>

<main id="screenView">
<div class="cards">
  <div class="card"><div class="k">최종 통과 종목</div><div class="v">{total}<small>종목</small></div>
    <div class="n">네 칸 합계 · 전체 {universe}종목 중</div></div>
  <div class="card"><div class="k">A주 (본토)</div><div class="v">{a_cnt}<small>종목</small></div>
    <div class="n">금융 {a_fin} · 비금융 {a_non}</div></div>
  <div class="card"><div class="k">홍콩</div><div class="v">{hk_cnt}<small>종목</small></div>
    <div class="n">금융 {hk_fin} · 비금융 {hk_non}</div></div>
  <div class="card"><div class="k">환율</div><div class="v" style="font-size:20px;line-height:1.4">{fx1}<br>{fx2}</div>
    <div class="n">출처 {fx_src} · {fx_date}</div></div>
</div>
<div class="chips">
  <span class="chip">시총 ≥ 5,000억 원</span>
  <span class="chip">배당수익률 ≥ 3%</span>
  <span class="chip">부채비율 ≤ 100% (금융주 제외)</span>
  <span class="chip">매출액 ≥ 2,000억 원</span>
  <span class="chip">월간 스크리닝</span>
</div>
<p class="note">시가총액은 최신 종가 × 상장주식수로 계산한 값이며, 조건 판정도 이 값(원화 환산)을 기준으로 합니다.
소스가 제공하는 시가총액은 참고로 함께 표시합니다.</p>
<p class="note">종목명은 <b>한글명</b>과 <b>현지어명</b> 두 가지로 표시합니다. 위 <b>한글명 / 현지어명</b> 탭으로 바꿔 볼 수 있고,
한글명은 네이버 증권 종목 마스터의 한국 표기를 그대로 쓰며, 마스터에 없는 종목만 한자 상용어 규칙으로 자동 음역해
<span class="auto">※</span>로 표시합니다. 자동 음역은 공식 한글명이 아닙니다.</p>

{sections}

<section class="block">
  <div class="block-head"><h2>데이터 점검</h2><span class="count">{funnel_last}종목 통과</span></div>
  <p class="desc">조건별 통과 단계와 데이터 누락 현황입니다.</p>
  <div class="grid2">
    <div class="panel"><h3>단계별 통과</h3><dl>{funnel}</dl></div>
    <div class="panel"><h3>제외 사유</h3><ul class="plain">{reasons}</ul></div>
  </div>
  <div class="grid2">
    <div class="panel"><h3>데이터 누락</h3><ul class="plain">{missing}{name_summary}</ul></div>
    {warn_panel}
  </div>
</section>
</main>

<main id="watchView">
<section class="block" style="margin-top:34px">
  <div class="block-head"><h2>관심종목</h2><span class="count" id="watchCount">0종목</span></div>
  <p class="desc">스크리닝 표의 <b>☆</b> 로 담은 종목만, 선택한 간격으로 현재가를 다시 받아옵니다.
  전체 시장을 다시 수집하지 않으므로 요청량이 적습니다. <b>이 창이 열려 있는 동안에만</b> 동작하고, 창을 닫거나 프로그램을 끄면 감시도 멈춥니다.</p>
  <div id="watchFileNote" class="warnbox" hidden>지금은 HTML 파일을 직접 연 화면입니다.
  관심종목 저장과 자동 갱신은 <b>프로그램(중국주식스크리닝.exe / run.bat)으로 실행해 브라우저로 열린 화면</b>에서 동작합니다.</div>
  <div class="watchbar">
    <div class="seg" id="intervalSeg" role="group" aria-label="갱신 간격">
      <button type="button" data-sec="60">1분</button>
      <button type="button" data-sec="120">2분</button>
      <button type="button" data-sec="300">5분</button>
      <button type="button" data-sec="600">10분</button>
    </div>
    <button type="button" class="btn" id="watchToggle">감시 시작</button>
    <span class="wstatus" id="watchStatus"><span class="wbulb"></span>대기</span>
    <span class="wmeta" id="watchMeta"></span>
  </div>
  <p class="note" id="watchNotice" hidden></p>
  <div class="table-wrap" style="margin-top:6px">
    <table class="watch"><thead><tr>
      <th class="name"><span class="nm nm-ko">종목명(한글)</span><span class="nm nm-local">종목명(현지어)</span></th>
      <th>티커</th><th class="num">현재가(현지통화)</th><th class="num">등락률</th><th class="num">전일 대비</th>
      <th class="num">원화 현재가</th><th class="c">시세 시각</th><th class="c"></th>
    </tr></thead><tbody id="watchBody"></tbody></table>
  </div>
  <p class="note">1분 간격은 관심종목 30개 이하일 때만 쓸 수 있습니다(초과하면 5분으로 자동 조정).
  시세 서버가 응답하지 않으면(연결 실패·차단) 간격을 스스로 늘려 재시도하고 화면에 알립니다.
  가격 색은 한국 시세 관례대로 <span class="up">상승 빨강</span> · <span class="down">하락 파랑</span>입니다.</p>
</section>
</main>

<footer>
  <p><b>데이터 출처</b> 동방재산(Eastmoney) 공개 API — 시세·시가총액·상장주식수(주가 {price_a} / {price_hk}),
  재무제표(A주 {a_period} · 홍콩 종목별 최근 보고서), 배당(A주 최근 12개월 지급 현금배당 합계, 홍콩 TTM 배당수익률).
  한글 종목명은 네이버 증권 종목 마스터(`api.stock.naver.com`). 관심종목 현재가도 동방재산 시세 API. 환율 {fx_src}({fx_date}).</p>
  <p><b>정의</b> 배당수익률 = 지난 12개월 주당 현금배당(세전) ÷ 최신 종가. 부채비율 = 부채총계 ÷ 자본총계(금융주는 조건 미적용).
  매출액 = 최근 회계연도 연간 매출(A주 {a_fy}). 시가총액 = 최신 종가 × 총상장주식수(A+H 복수상장 기업은 A주 가격으로 총주식수를 평가하는 소스 관행을 그대로 사용).</p>
  <p><b>한계</b> 한글명은 네이버 증권 표기 기준이며, 네이버 마스터에 없는 종목은 공식 명칭이 아니라
  한자 상용어 규칙으로 자동 변환한 음역(※)입니다. 현지어명이 영문인 종목(CATL·BYD 등)은 한국에서도 영문 상호를 쓰므로 그대로 표시합니다.
  홍콩 종목의 재무제표 표시통화는 소스가 제공하지 않아 액면가 통화·상장유형으로 추정했습니다.
  A주와 홍콩에 함께 상장된 기업은 각 시장 칸에 따로 표시되므로 같은 회사가 두 번 나올 수 있습니다.
  관심종목 감시는 프로그램 화면이 열려 있는 동안만 동작하며, 시세는 참고용입니다(지연 시세일 수 있음).
  본 보고서는 공개 데이터 기반 정보 정리이며 투자 권유가 아닙니다.</p>
</footer>
</div>
<script>{body_js}</script>
</body></html>
"""
    funnel_html = "".join("<dt>%s</dt><dd>%s</dd>" % (escape(a), format(b, ",d")) for a, b in funnel)
    fx_item = fx.get("CNY") or {}
    fx2_item = fx.get("HKD") or {}
    fx_src = fx_item.get("source") or fx2_item.get("source") or "—"
    fx_date = fx_item.get("date") or fx2_item.get("date") or "—"
    doc = html_doc.format(
        title=escape(report["title"]), date=report["run_date"], css=CSS,
        head_js=HEAD_JS, body_js=BODY_JS,
        run_at=escape(report["run_at"]), price_a=escape(price_a), price_hk=escape(price_hk),
        xlsx=escape(report["file_names"]["xlsx"]), pdf=escape(report["file_names"]["pdf"]),
        total=format(a_cnt + hk_cnt, ",d"), universe=format(s["universe"]["A"] + s["universe"]["HK"], ",d"),
        a_cnt=a_cnt, a_fin=a_fin, a_non=a_non, hk_cnt=hk_cnt, hk_fin=hk_fin, hk_non=hk_non,
        fx1=escape(rate("CNY")), fx2=escape(rate("HKD")),
        fx_src=escape(str(fx_src)), fx_date=escape(str(fx_date)),
        sections=sections_html, funnel=funnel_html, funnel_last=format(a_cnt + hk_cnt, ",d"),
        reasons=reason_items, missing=missing_items, name_summary=name_summary, warn_panel=warn_html,
        a_period=escape(str(report["meta"].get("a_period") or "")),
        a_fy=escape(str(report["meta"].get("a_fy") or "")),
    )
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)
    return out_path
