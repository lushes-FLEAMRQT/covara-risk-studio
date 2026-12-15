/* Covara – Trailer auf der Startseite.
   Läuft ohne Login mit einem festen Beispielportfolio (simulierte Kurse, grob geschätzte Volatilität und Beta). */
(() => {
const {$,$$,esc,RM,rng,gen,qu,covM,risk,SC,shock,eur,pc,histSvg,rowsHtml}=CV;

/* Ticker, Name, Sektor, Volatilität p.a., Beta */
const S10=[['NVDA','Nvidia','Technologie',.5,1.8],['F','Ford','Zykl. Konsum',.4,1.5],['AAPL','Apple','Technologie',.28,1.2],['MSFT','Microsoft','Technologie',.26,1.1],['JPM','JPMorgan','Finanzen',.25,1.1],
 ['KO','Coca-Cola','Basiskonsum',.15,.55],['PG','Procter & Gamble','Basiskonsum',.16,.4],['JNJ','Johnson & Johnson','Gesundheit',.16,.5],['XOM','ExxonMobil','Energie',.28,.9],['AMZN','Amazon','Zykl. Konsum',.33,1.2]];
const T=504,SQ=Math.sqrt(252);
const R=(()=>{const g=gen(rng(19)),td=nu=>{let c=0;for(let q=0;q<nu;q++){const e=g();c+=e*e}return Math.max(-4,Math.min(4,g()/Math.sqrt(c/nu)*Math.sqrt((nu-2)/nu)))};
 const sm=.17/SQ,M=new Float64Array(T);for(let t=0;t<T;t++){let v=sm,d=.09/252;if(t>=300&&t<332){v=sm*2.4;d=-.0065}else if(t>=332&&t<380){v=sm*1.5;d=.003}M[t]=d+v*td(5)}
 const ss=.09/SQ,SF={};for(const s of new Set(S10.map(u=>u[2]))){SF[s]=new Float64Array(T);for(let t=0;t<T;t++)SF[s][t]=ss*td(5)*(t>=300&&t<332?1.7:1)}
 return S10.map(([,,sec,vol,b])=>{const v2=(vol/SQ)**2-b*b*sm*sm-ss*ss,si=Math.sqrt(Math.max(v2,(.1/SQ)**2)),al=(.03+b*.05-b*.09)/252,r=new Float64Array(T);for(let t=0;t<T;t++)r[t]=al+b*M[t]+SF[sec][t]+si*td(5);return r})})();
const C0=covM(R).C,BETA=S10.map(u=>u[4]),SECT=S10.map(u=>u[2]);
const sampW=x=>S10.map((_,k)=>k===0?x:(1-x)/(S10.length-1));
const PV=10000,TS=risk(sampW(.1),C0).sd*PV;
const T1=(()=>{const g=gen(rng(3)),a=new Float64Array(10000);for(let i=0;i<a.length;i++)a[i]=TS*g()-.8;return a.sort()})();
const TR={s:0,t0:0,hold:false,idle:0,conf:.99,nv:.1,sc:0};

/* „Was heißt das für dich?“: wie oft so ein schlechter Tag vorkommt (rund 252 Handelstage im Jahr) */
const often=c=>{const n=252*(1-c);return n<=1.5?'etwa einmal im Jahr':n<=3.5?'etwa zwei- bis dreimal im Jahr':n<=8?`etwa ${Math.round(n)}-mal im Jahr`:n<=16?'etwa einmal im Monat':'etwa zweimal im Monat'};
/* Erholung des S&P 500 nach der Krise, gezählt ab Krisenbeginn */
/* Überschrift von Frage 3 passend zur gewählten Krise */
const QH={'2008':'Was, wenn 2008 wiederkommt?','2000':'Was, wenn der Dotcom-Crash wiederkommt?','2020':'Was, wenn ein Corona-Crash kommt?','2022':'Was, wenn ein Zinsschock kommt?'};
const REC={'2008':'rund fünfeinhalb Jahre','2000':'rund sieben Jahre','2020':'rund sechs Monate','2022':'rund zwei Jahre'};
function s1(){const v=qu(T1,TR.conf),N=Math.round(1/(1-TR.conf));$('#s1v').innerHTML=`${eur(-v)}<small> oder mehr</small>`;$('#s1c').textContent=`${N-1} von ${N}`;
 $('#s1t').textContent=`So ein schlechter Tag kommt ${often(TR.conf)} vor. Danach erholt sich der Kurs meistens wieder.`;histSvg($('#s1g'),T1,v,null,false)}
function s2(){const w=sampW(TR.nv),r=risk(w,C0),ord=S10.map((_,k)=>k).sort((a,b)=>r.share[b]-r.share[a]),top=ord.slice(0,3),rest=ord.slice(3),
  sum=(a,ks)=>ks.reduce((s,k)=>s+Math.max(0,a[k]),0),rows=top.map(k=>({n:esc(S10[k][1]),v:Math.max(0,r.share[k]),w:w[k],c:k===0?'neg':'',t:`<b>${pc(r.share[k],0)}</b>`}));
 rows.push({n:`${rest.length} andere`,v:sum(r.share,rest),w:sum(w,rest),t:`<b>${pc(sum(r.share,rest),0)}</b>`});
 $('#s2w').textContent=pc(TR.nv,0);$('#s2v').textContent=pc(r.share[0],0);
 $('#s2t').textContent=TR.nv<.005?'Ohne Nvidia verteilt sich das Risiko auf die übrigen Aktien.':`Nvidia ist nur ${pc(TR.nv,0)} deines Geldes, trägt aber ${pc(r.share[0],0)} des Risikos. Geht es bei Nvidia bergab, spürst du das im ganzen Depot.`;
 $('#s2g').innerHTML=rowsHtml(rows,Math.max(...rows.map(x=>Math.max(x.v,x.w)),.01))}
function s3(){const sc=SC[TR.sc],r=shock(BETA,SECT,sampW(.1),sc.m,sc.s);$('#s3q').textContent=QH[sc.k]||`Was, wenn ${sc.k} wiederkommt?`;$('#s3v').textContent=eur(r.p*PV);
 $$('#s3s button').forEach((b,i)=>b.setAttribute('aria-pressed',i===TR.sc));
 $('#s3t').textContent=`In dieser Krise hätte das Muster-Portfolio etwa ${pc(-r.p,0)} verloren, der Markt ${pc(-sc.m,0)}. Danach ging es wieder aufwärts: Der S&P 500 war ${REC[sc.k]} nach Krisenbeginn wieder auf dem alten Stand (in Dollar gerechnet).`;
 $('#s3g').innerHTML=rowsHtml([{n:'Muster-Portfolio',v:-r.p,c:'neg',t:`<b>${pc(r.p,0)}</b>`},{n:'Markt (S&amp;P 500)',v:-sc.m,t:`<b>${pc(sc.m,0)}</b>`}],Math.max(-r.p,-sc.m,.01))}
$('#s3s').innerHTML=SC.map((s,i)=>`<button data-i="${i}" aria-pressed="false">${s.k}</button>`).join('');
/* Schritt für Schritt: keine automatischen Wechsel, Weiter und Zurück, Fortschritt „Frage 1 von 3“ */
function showScene(i){TR.s=i;$$('.chap>[role=tab]').forEach(b=>b.setAttribute('aria-selected',+b.dataset.s===i));
 $$('[data-scene]').forEach(s=>s.hidden=+s.dataset.scene!==i);[s1,s2,s3][i]();
 $('#st-p').textContent=`Frage ${i+1} von 3`;$('#st-b').disabled=i===0;$('#st-n').hidden=i===2;$('#st-d').hidden=i!==2}
$$('.chap>[role=tab]').forEach(b=>b.addEventListener('click',()=>showScene(+b.dataset.s)));
$('#st-n').addEventListener('click',()=>showScene(Math.min(2,TR.s+1)));
$('#st-b').addEventListener('click',()=>showScene(Math.max(0,TR.s-1)));
/* Regler rastet ein wie in den Einstellungen: 9 von 10, 19 von 20, 39 von 40, 99 von 100, 199 von 200 */
const CF=[.9,.95,.975,.99,.995];
$('#s1r').addEventListener('input',e=>{TR.conf=CF[+e.target.value];const N=Math.round(1/(1-TR.conf));e.target.setAttribute('aria-valuetext',`${N-1} von ${N}`);s1()});
$('#s2r').addEventListener('input',e=>{TR.nv=+e.target.value;s2()});
$('#s3s').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;TR.sc=+b.dataset.i;s3()});
new ResizeObserver(()=>{if(TR.s===0)s1()}).observe($('#s1g'));

CV.initMode();
showScene(0);

/* Demo direkt starten (ohne Umweg über die Anmeldeseite); ohne Konten auf dem Server die Konto-Knöpfe ausblenden */
$$('[data-demo]').forEach(b=>b.addEventListener('click',async()=>{const t=b.textContent,err=$$('[data-demo-err]');b.disabled=true;b.textContent='Wird geöffnet …';err.forEach(x=>x.textContent='');
 try{const r=await CV.call('/api/demo-login',{method:'POST'},()=>{b.textContent='Server wacht auf …';err.forEach(x=>x.textContent=CV.WAKE)});
  if(!r.ok)throw new Error(CV.httpMsg(r.status));try{sessionStorage.setItem('covara-demo','1');sessionStorage.setItem('covara-demo-fix','1')}catch(e){}location.href='/app'}
 catch(e){b.disabled=false;b.textContent=t;err.forEach(x=>x.textContent=e.message)}}));
fetch('/api/config').then(r=>r.json()).then(d=>{if(!d.auth)$$('[data-acc]').forEach(x=>x.hidden=true)}).catch(()=>{});
})();
