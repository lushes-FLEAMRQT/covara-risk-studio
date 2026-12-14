// Rechenkern im Browser (frontend/static/core.js) ohne Browser prüfen: node tests/core_check.mjs
import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const src=fs.readFileSync(new URL('../frontend/static/core.js',import.meta.url),'utf8');
const doc={documentElement:{dataset:{}},querySelector:()=>null,querySelectorAll:()=>[]};
const ctx={window:{},document:doc,localStorage:{getItem:()=>null,setItem(){}},matchMedia:()=>({matches:false,addEventListener(){}}),Intl,Math,console};
vm.createContext(ctx);vm.runInContext(src,ctx);const C=ctx.window.CV;
const near=(a,b,eps=1e-3)=>assert.ok(Math.abs(a-b)<eps,`${a} ≠ ${b}`);
// Normalverteilung
near(C.Pinv(.99),2.3263);near(C.Pinv(.95),1.6449);near(C.Phi(1.6449),.95);near(C.Pinv(.5),0);
// Quantil und Expected Shortfall auf sortierten Verlusten 1..100
const L=Array.from({length:100},(_,i)=>i+1);assert.equal(C.qu(L,.95),96);near(C.es(L,.95),98);
// Mittelwert, Standardabweichung (Stichprobe)
near(C.mean([1,2,3,4]),2.5);near(C.sd([2,4,4,4,5,5,7,9]),2.138,1e-3);
// Cholesky: L·Lᵀ = A
const A=[[4,2],[2,3]],Ch=C.chol(A);near(Ch[0][0]*Ch[0][0],4);near(Ch[1][0]*Ch[0][0],2);near(Ch[1][0]**2+Ch[1][1]**2,3);
assert.equal(C.chol([[1,2],[2,1]]),null); // nicht positiv definit
// Euler-Zerlegung: Anteile ergeben 100 %
const r=C.risk([.6,.4],[[.04,.01],[.01,.09]]);near(r.share[0]+r.share[1],1,1e-9);near(r.v,.6*.6*.04+2*.6*.4*.01+.4*.4*.09,1e-12);
// Zufallszahlen reproduzierbar
const g1=C.rng(5),g2=C.rng(5);assert.equal(g1(),g2());
console.log('core.js ok');
