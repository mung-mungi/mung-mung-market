// 오늘의 데스크 바로 가기(사용자 2026-12-27) — 메인 맨 위 '📊 오늘의 데스크 ›' + 핵심 숫자 한 줄. 자료 d/desk.json
(function(){try{
if(window.__mmdesk)return;window.__mmdesk=1;
var card=null;
function mount(){var hd=document.querySelector('header.bn');if(!hd||!hd.parentNode)return;
 if(!card){card=document.createElement('a');card.className='mm-dk-card';card.href='p-desk.html';
  card.innerHTML='<span class="ic">📊</span><span class="t"><b>오늘의 데스크</b><span class="s">시장 전체를 한 화면에 · 금리 3D · 사슬 온도 · 돈줄</span></span><span class="go">열기 ›</span>';}
 var ib=document.querySelector('.mm-ib-wrap'),ref=ib&&ib.parentNode===hd.parentNode?ib:hd;
 if(card.previousElementSibling!==ref)ref.parentNode.insertBefore(card,ref.nextSibling)}
function load(){fetch('d/desk.json?t='+Math.floor(Date.now()/6e5),{cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(D){if(!D||!card)return;
 var L=D.lights||{},y=D.surf&&D.surf.length?D.surf[D.surf.length-1][1][7]:null,f=D.fng&&D.fng.score;
 var p=[];if(L.score!=null)p.push('경고등 '+L.score.toFixed(1)+' '+(L.stage||''));if(y!=null)p.push('10년물 '+y.toFixed(2)+'%');if(f!=null)p.push('공포·탐욕 '+Math.round(f));
 if(D.theme&&D.theme.name)p.unshift('테마 '+D.theme.name);
 var s=card.querySelector('.s');if(s&&p.length)s.textContent=p.join(' · ')}).catch(function(){})}
function go(){mount();load();setTimeout(mount,1500);setTimeout(mount,4000)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();
}catch(e){}})();
