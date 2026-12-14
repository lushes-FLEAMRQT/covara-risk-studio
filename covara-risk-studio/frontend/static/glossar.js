/* Glossar: eine zentrale Begriffsliste und die Erklärung per Hover (Desktop), Tippen (Handy) oder Tastatur.
   Markiert wird sparsam: nur das erste Vorkommen eines Begriffs je Seite, Karte oder Detailbereich,
   nie in Überschriften, Buttons, Badges, Tabellen oder unter „Für Profis“. */
(()=>{
const GL=[
 {k:'var',t:'Schlechter Tag (VaR)',a:['Schlechter Tag \\(VaR\\)','Value at Risk','VaR','Schlechter Tag'],
  d:'Der Betrag, den du an einem schlechten Tag verlieren kannst. Beispiel: Ein VaR von 1.200 € bei 99 % Sicherheit heißt: An 99 von 100 Tagen verlierst du weniger als 1.200 €. An einem Tag von 100 kann es mehr sein.'},
 {k:'es',t:'Wenn es so kommt (Expected Shortfall)',a:['Expected Shortfall'],
  d:'Der durchschnittliche Verlust an den Tagen, die noch schlimmer sind als der schlechte Tag. Beispiel: VaR 1.200 €, Expected Shortfall 1.700 €. Kommt der seltene schlimme Tag, verlierst du im Schnitt etwa 1.700 €.'},
 {k:'conf',t:'Sicherheit',a:['Sicherheit'],
  d:'Wie oft die Risikozahl halten soll. 99 % Sicherheit heißt: An 99 von 100 Tagen bleibt der Verlust kleiner als der schlechte Tag. Je höher die Sicherheit, desto größer der Betrag.'},
 {k:'aus',t:'Ausreißer',a:['Ausreißer'],
  d:'Ein Tag, an dem der echte Verlust größer war als der vorher geschätzte schlechte Tag. Bei 99 % Sicherheit sind etwa 2 bis 3 solcher Tage im Jahr normal.'},
 {k:'vol',t:'Schwankung (Volatilität)',a:['Volatilität','Schwankungen','Schwankung'],
  d:'Wie stark der Wert deines Depots üblicherweise hin- und herschwankt. 20 % Schwankung im Jahr heißt bei 10.000 €: 2.000 € mehr oder weniger als erwartet am Jahresende sind ganz normal.'},
 {k:'beta',t:'Beta',a:['Beta'],
  d:'Wie stark dein Depot auf den Gesamtmarkt reagiert. Beta 1,2: Fällt der Markt um 10 %, fällt dein Depot im Schnitt um 12 %. Unter 1 heißt ruhiger als der Markt.'},
 {k:'fak',t:'Faktoren',a:['Faktor-Beta','Faktoren','Faktor'],
  d:'Gemeinsame Kräfte, die viele Aktien zugleich bewegen, etwa der Gesamtmarkt, kleine Firmen oder günstig bewertete Aktien. Covara misst, wie stark dein Depot an jeder davon hängt. So siehst du, worauf du vielleicht ungewollt setzt.'},
 {k:'value',t:'Value-Aktien',a:['Value-Aktien','Value'],
  d:'Aktien von Firmen, die gemessen an Gewinn oder Vermögen günstig bewertet sind, etwa Banken oder Industrie. Ihr Gegenstück sind Wachstumsaktien. Beide Gruppen laufen oft abwechselnd besser.'},
 {k:'growth',t:'Wachstumsaktien',a:['Wachstumsaktien'],
  d:'Aktien von Firmen, deren Gewinne schnell wachsen sollen, etwa aus der Technologie. Sie sind oft teuer bewertet und reagieren stark auf Zinsen und Erwartungen.'},
 {k:'mom',t:'Momentum',a:['Momentum'],
  d:'Aktien, die zuletzt stark gestiegen sind, steigen oft noch eine Weile weiter. Ein Depot mit viel Momentum kann bei einer Trendwende schnell verlieren.'},
 {k:'qual',t:'Qualität',a:['Qualität'],
  d:'Firmen mit stabilen Gewinnen und wenig Schulden. Sie halten sich in Krisen oft besser als der Durchschnitt.'},
 {k:'sp',t:'S&P 500',a:['S&P-500-ETF','S&P 500'],
  d:'Ein Aktienindex der 500 größten US-Firmen. Ein S&P-500-ETF bildet ihn günstig nach und dient in Covara als Vergleich: Er steht für „einfach den Markt kaufen“.'},
 {k:'etf',t:'ETF',a:['ETFs','ETF'],
  d:'Ein börsengehandelter Fonds, der einen Index nachbildet. Mit einem Kauf besitzt du viele Aktien auf einmal, zum Beispiel alle 500 aus dem S&P 500.'},
 {k:'sek',t:'Sektor',a:['Sektoren','Sektor'],
  d:'Die Branche einer Firma, etwa Technologie, Gesundheit oder Finanzen. Firmen derselben Branche fallen oft gemeinsam, wenn ihre Branche unter Druck gerät.'},
 {k:'zyk',t:'Zyklischer Konsum',a:['Zyklischer Konsum','Zykl\\. Konsum'],
  d:'Dinge, auf die man in schlechten Zeiten verzichten kann: Autos, Reisen, Restaurants, Mode. Diese Firmen leiden stark, wenn die Wirtschaft schwächelt.'},
 {k:'bas',t:'Basiskonsum',a:['Basiskonsum'],
  d:'Dinge, die man immer braucht: Lebensmittel, Getränke, Drogerieartikel. Diese Firmen laufen in Krisen meist ruhiger.'},
 {k:'div',t:'Streuung (Diversifikation)',a:['Diversifikation','Streuung'],
  d:'Geld auf viele verschiedene Aktien und Branchen verteilen. Fällt eine Aktie um 50 %, verlierst du bei 20 gleich großen Positionen nur 2,5 % des Depots.'},
 {k:'klu',t:'Klumpenrisiko',a:['Klumpenrisiken','Klumpenrisiko'],
  d:'Wenn viel Geld an einer Aktie, einer Branche oder einem Land hängt. Geht dort etwas schief, trifft es einen großen Teil des Depots auf einmal.'},
 {k:'kor',t:'Korrelation',a:['Korrelationen','Korrelation'],
  d:'Wie sehr sich zwei Aktien im Gleichschritt bewegen. Bewegen sie sich unabhängig, gleichen sich Verluste teilweise aus. Das senkt das Risiko.'},
 {k:'ra',t:'Anteil am Risiko',a:['Anteil am Risiko','Risikoanteil'],
  d:'Wie viel eine Aktie zur Schwankung des ganzen Depots beiträgt. Eine Aktie mit 10 % Gewicht kann 20 % des Risikos ausmachen, wenn sie stark schwankt oder mit den anderen mitläuft.'},
 {k:'gew',t:'Gewicht',a:['Gewichte','Gewicht'],
  d:'Der Anteil einer Aktie am Depotwert. Bei 10.000 € im Depot und 1.500 € in einer Aktie ist ihr Gewicht 15 %.'},
 {k:'dd',t:'Rückschlag vom Höchststand (Drawdown)',a:['Rückschläge vom Höchststand','Rückschlag vom Höchststand','Drawdown'],
  d:'Wie weit dein Depot unter seinem bisher höchsten Stand liegt. War es 10.000 € wert und steht jetzt bei 8.500 €, beträgt der Rückschlag 15 %.'},
 {k:'sri',t:'Risikoklasse',a:['Risikoklasse'],
  d:'Eine Einstufung von 1 (sehr niedrig) bis 7 (sehr hoch), nach der Schwankung pro Jahr. So stehen sie auch im Basisinformationsblatt von Fonds und ETFs.'},
 {k:'wx',t:'Risiko-Wetter',a:['Risiko-Wetter'],
  d:'Covaras Vorhersage, wie unruhig die nächsten Wochen für dein Depot werden: ruhig, wechselhaft, unruhig oder Sturm. Grundlage sind die Schwankungen der letzten Zeit und bekannte Termine wie Quartalszahlen.'},
 {k:'hist',t:'Rückblick (Historische Simulation)',a:['Historische Simulation','Rückblick'],
  d:'Nimmt die echten Tagesverluste der letzten zwei Jahre und schaut, wie schlimm zum Beispiel der schlimmste von 100 Tagen war. Einfach und ehrlich, reagiert aber langsam, wenn sich die Lage ändert. Covara nutzt sie als Standard auf der Risiko-Seite.'},
 {k:'param',t:'Glockenkurve (Normalverteilung)',a:['Normalverteilung','Glockenkurve'],
  d:'Nimmt an, dass Gewinne und Verluste einer Glockenkurve folgen: meist kleine Bewegungen, sehr große kaum. In Wirklichkeit kommen extreme Tage häufiger vor, deshalb unterschätzt die Methode das Risiko oft.'},
 {k:'mc',t:'Zufallssimulation (Monte Carlo)',a:['Zufallssimulation','Monte Carlo'],
  d:'Würfelt tausende mögliche Tage für dein Depot aus, passend zu den bisherigen Schwankungen der Aktien. Der schlimmste von 100 gewürfelten Tagen ergibt den schlechten Tag. Sie würfelt mit der Glockenkurve und erbt deren Schwäche.'},
 {k:'cf',t:'Glockenkurve+ (Cornish-Fisher)',a:['Glockenkurve\\+','Cornish-Fisher'],
  d:'Ausführlich: Glockenkurve mit Korrektur. Sie berücksichtigt, dass Verluste schief verteilt sind und extreme Tage häufiger vorkommen, als die einfache Glockenkurve annimmt.'},
 {k:'garch',t:'Mitlernend (GARCH)',a:['Mitlernend','GARCH'],
  d:'Passt den Puffer täglich an die aktuelle Unruhe an. Nach stürmischen Tagen rechnet die Methode mit größeren Verlusten, in ruhigen Zeiten mit kleineren. Wie ein Wetterbericht, der auf den heutigen Himmel schaut.'},
 {k:'bt',t:'Modell-Check (Backtest)',a:['Backtesting','Backtest'],
  d:'Prüft die Risikozahlen an der Vergangenheit: Für jeden Tag wird nur mit den damals bekannten Kursen geschätzt und dann mit dem echten Verlust verglichen. So sieht man, ob eine Methode hält, was sie verspricht.'},
 {k:'ht',t:'Handelstag',a:['Handelstagen','Handelstage','Handelstag'],
  d:'Ein Tag, an dem die Börse geöffnet hat, also meist Montag bis Freitag ohne Feiertage. Ein Jahr hat etwa 250 Handelstage.'},
 {k:'cl',t:'Häufung (Christoffersen-Test)',a:['Christoffersen','Häufung'],
  d:'Prüft, ob Ausreißer einzeln kommen oder kurz hintereinander. Kommen sie gehäuft, reagiert die Methode zu langsam auf Stürme. Das zählt nicht ins Urteil, ist aber ein Warnsignal.'},
 {k:'kup',t:'Kupiec-Test',a:['Kupiec'],
  d:'Ein Statistiktest, ob eine Methode ungefähr so viele Ausreißer hatte wie versprochen. Kleine Abweichungen gelten als Zufall. Danach richtet sich Covaras Urteil „verlässlich“.'},
 {k:'amp',t:'Ampel',a:['Ampel'],
  d:'So prüfen Bankenaufseher Risikomodelle: Grün ist unauffällig, Gelb heißt auffällig viele Ausreißer, Rot heißt zu viele. Bei 250 Tagen und 99 % Sicherheit sind bis zu 4 Ausreißer grün, ab 10 rot.'},
 {k:'puf',t:'Puffer',a:['Puffer'],
  d:'Der Betrag, den eine Methode im Schnitt als schlechten Tag eingeplant hat. Ein größerer Puffer ist vorsichtiger. Gut ist ein Puffer, der gerade so reicht.'},
 {k:'st',t:'Stresstest',a:['Stresstests','Stresstest'],
  d:'Spielt durch, was mit deinem Depot in einer Krise passieren würde, etwa bei einem Börsencrash. Beispiel: Fällt der Markt um 20 %, zeigt Covara, wie viel Euro jede deiner Aktien ungefähr verliert.'},
 {k:'tief',t:'Tiefpunkt',a:['Tiefpunkt','Tief des Marktes'],
  d:'Der niedrigste Stand während einer Krise. Bei 10.000 € vor der Krise und 7.000 € am Tiefpunkt hast du dort 3.000 € verloren, solange du nicht verkaufst nur auf dem Papier.'},
 {k:'erh',t:'Erholungszeit',a:['Erholungszeit'],
  d:'Gezählt ab Beginn der Krise, bis der Wert nach dem Tiefpunkt zum ersten Mal wieder so hoch ist wie vor der Krise. Beispiel: Krise ab Februar, wieder auf altem Stand im November: Erholungszeit 9 Monate. „Noch nicht erholt“ heißt: Bis heute ist dieser Stand nicht erreicht.'},
 {k:'kuh',t:'Kaufen und halten',a:['kaufen und halten'],
  d:'Covara verteilt das Geld zu Beginn der Krise mit deinen heutigen Gewichten und schichtet danach nichts mehr um. So, als hättest du dein heutiges Depot damals gekauft und liegen lassen.'},
 {k:'sz',t:'Szenario',a:['Szenarien','Szenario'],
  d:'Eine angenommene Entwicklung, etwa „Technologieaktien fallen um 15 %“. Covara rechnet aus, was das für dein Depot bedeuten würde. Es ist keine Vorhersage.'},
 {k:'ren',t:'Rendite',a:['Renditen','Rendite'],
  d:'Der Gewinn oder Verlust in Prozent. Werden aus 10.000 € nach einem Jahr 10.700 €, beträgt die Rendite 7 %.'},
 {k:'vix',t:'VIX',a:['VIX'],
  d:'Das „Angstbarometer“ der Börse: wie stark Profis den S&P 500 in den nächsten 30 Tagen schwanken sehen. Werte um 15 gelten als ruhig, über 30 herrscht Nervosität.'},
 {k:'qz',t:'Quartalszahlen',a:['Quartalszahlen'],
  d:'Alle drei Monate legen Firmen ihre Ergebnisse vor. An solchen Tagen springt der Kurs oft stark, nach oben oder unten. Das Risiko-Wetter rechnet diese Sprünge mit ein.'},
 {k:'zins',t:'Zinsentscheid',a:['Zinsentscheide','Zinsentscheid'],
  d:'Die Notenbank, in den USA die Fed, legt fest, wie teuer Geld ist. Überraschende Entscheidungen bewegen oft den ganzen Markt an einem Tag.'},
 {k:'sturm',t:'Sturmtreiber',a:['Sturmtreiber'],
  d:'Die Aktien, die in der kommenden Woche am meisten Unruhe in dein Depot bringen dürften, etwa wegen anstehender Quartalszahlen.'},
 {k:'jv',t:'Jahr mit Verlust',a:['Jahr mit Verlust'],
  d:'Wie wahrscheinlich es ist, dass dein Depot in zwölf Monaten weniger wert ist als heute. 33 % heißt: Etwa jedes dritte Jahr endet im Minus.'},
 {k:'isin',t:'ISIN',a:['ISIN'],
  d:'Eine weltweit eindeutige Wertpapiernummer aus 12 Zeichen, zum Beispiel US0378331005 für Apple. Sie steht auf jedem Depotauszug.'},
 {k:'tick',t:'Ticker',a:['Ticker'],
  d:'Das Börsenkürzel einer Aktie, zum Beispiel AAPL für Apple. Covara ruft damit die Kurse bei Yahoo Finance ab.'}
];
const BY={};GL.forEach(g=>BY[g.k]=g);
/* alle Schreibweisen in einem Ausdruck, längste zuerst; Gruppe → Begriff */
const AL=GL.flatMap(g=>g.a.map(a=>({a,k:g.k}))).sort((x,y)=>y.a.replace(/\\/g,'').length-x.a.replace(/\\/g,'').length);
const RX=new RegExp('(?<![\\p{L}\\d])(?:'+AL.map(x=>'('+x.a+')').join('|')+')(?![\\p{L}\\d])','gu');
/* nicht markieren: Überschriften, Bedienelemente, Badges, Tabellen, Legenden, Kartentitel */
const SKIP='h1,h2,h3,h4,button,a,summary,label,select,option,input,textarea,svg,table,code,.seg,.lbl,.vb,.amp,.cm-r,.cm-n,.ans-t,.ans-q,.tag,.badge,.wb,.lv-t,.lgd,.ctip,.gl,.gl-tip,.dlg,.q,.kpi b,[data-nogl]';
/* je Begriff einmal pro Seite; Karten und aufgeklappte Details zählen als eigener Abschnitt */
const SCOPE='.cms:not(.sk) .cm,.card,.prof-b';   /* Krisenkarten (.sk) zählen zur Seite, sonst dreimal dieselben Begriffe */
const profi=el=>{const d=el.closest('details.prof');return!!d&&/^Für Profis/.test(d.querySelector('summary')?.textContent||'')};

let busy=false;
function mark(root){
 const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:n=>{const p=n.parentElement;
  if(!p||!n.nodeValue.trim()||p.closest(SKIP)||profi(p))return NodeFilter.FILTER_REJECT;return NodeFilter.FILTER_ACCEPT}});
 const nodes=[];while(w.nextNode())nodes.push(w.currentNode);
 const seen=new Map(),has=(sc,k)=>{if(!seen.has(sc))seen.set(sc,new Set([...sc.querySelectorAll('.gl')].filter(x=>sc!==root||!x.closest('.prof-b')).map(x=>x.dataset.g)));return seen.get(sc).has(k)};
 for(const n of nodes){const s=n.nodeValue,sc=n.parentElement.closest(SCOPE)||root;RX.lastIndex=0;let m,last=0,frag=null;
  while((m=RX.exec(s))){const k=AL[m.slice(1).findIndex(x=>x!==undefined)].k;if(has(sc,k))continue;seen.get(sc).add(k);if(sc!==root&&!sc.matches('.prof-b')){has(root,k);seen.get(root).add(k)}
   frag=frag||document.createDocumentFragment();frag.append(s.slice(last,m.index));
   const e=document.createElement('span');e.className='gl';e.dataset.g=k;e.tabIndex=0;e.setAttribute('role','button');e.setAttribute('aria-expanded','false');
   e.textContent=m[0];frag.append(e);last=m.index+m[0].length}
  if(frag){frag.append(s.slice(last));n.replaceWith(frag)}}
}

/* ---------- Erklärung anzeigen ---------- */
let tip,cur=null,pin=false,hT=0;
function show(e,pinned){clearTimeout(hT);const g=BY[e.dataset.g];if(!g)return;
 if(cur&&cur!==e)cur.setAttribute('aria-expanded','false');cur=e;pin=!!pinned;
 tip.innerHTML=`<b>${g.t}</b><span>${g.d.replace(/&/g,'&amp;').replace(/</g,'&lt;')}</span>`;tip.hidden=false;
 e.setAttribute('aria-expanded','true');e.setAttribute('aria-describedby','gl-tip');
 place()}
function place(){if(!cur)return;const e=cur;
 const r=e.getBoundingClientRect(),tw=tip.offsetWidth,th=tip.offsetHeight,vw=innerWidth,vh=innerHeight;
 let x=Math.min(Math.max(8,r.left+r.width/2-tw/2),vw-tw-8),y=r.bottom+8;if(y+th>vh-8&&r.top-th-8>8)y=r.top-th-8;
 tip.style.left=x+'px';tip.style.top=y+'px'}
function hide(){clearTimeout(hT);if(!tip||tip.hidden)return;tip.hidden=true;pin=false;
 if(cur){cur.setAttribute('aria-expanded','false');cur.removeAttribute('aria-describedby')}cur=null}
const later=()=>{clearTimeout(hT);hT=setTimeout(()=>{if(!pin)hide()},120)};

function init(){
 tip=document.createElement('div');tip.id='gl-tip';tip.className='gl-tip';tip.setAttribute('role','tooltip');tip.hidden=true;document.body.append(tip);
 const main=document.querySelector('main.content');if(!main)return;
 const run=()=>{busy=false;main.querySelectorAll('.page:not([hidden])').forEach(mark);ob.takeRecords()};
 const ob=new MutationObserver(()=>{if(busy)return;busy=true;requestAnimationFrame(run)});
 ob.observe(main,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['hidden']});run();
 main.addEventListener('pointerover',e=>{const g=e.target.closest('.gl');if(g&&e.pointerType==='mouse'&&!pin)show(g)});
 main.addEventListener('pointerout',e=>{const g=e.target.closest('.gl');if(g&&e.pointerType==='mouse')later()});
 main.addEventListener('click',e=>{const g=e.target.closest('.gl');if(!g)return;e.preventDefault();e.stopPropagation();
  if(cur===g&&pin)hide();else show(g,true)},true);
 main.addEventListener('focusin',e=>{const g=e.target.closest('.gl');if(g&&g.matches(':focus-visible'))show(g)});
 main.addEventListener('focusout',e=>{if(e.target.closest('.gl'))later()});
 main.addEventListener('keydown',e=>{const g=e.target.closest('.gl');if(g&&(e.key==='Enter'||e.key===' ')){e.preventDefault();if(cur===g&&pin)hide();else show(g,true)}});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&cur)hide()});
 document.addEventListener('pointerdown',e=>{if(cur&&!e.target.closest('.gl'))hide()});
 addEventListener('scroll',()=>{if(cur&&!pin)hide();else place()},{passive:true});addEventListener('resize',hide);
 addEventListener('hashchange',hide)}
window.CV=window.CV||{};CV.GL=GL;
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
