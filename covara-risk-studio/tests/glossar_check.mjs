// Glossar (frontend/static/glossar.js) ohne Browser prüfen: node tests/glossar_check.mjs
import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const src=fs.readFileSync(new URL('../frontend/static/glossar.js',import.meta.url),'utf8');
const ctx={window:{},document:{readyState:'loading',addEventListener(){}},console};ctx.window=ctx;
vm.createContext(ctx);vm.runInContext(src,ctx);const GL=ctx.CV.GL;
assert.ok(GL.length>=40,`nur ${GL.length} Begriffe`);
const keys=new Set(),aliases=new Map();
for(const g of GL){
 assert.ok(!keys.has(g.k),`Schlüssel doppelt: ${g.k}`);keys.add(g.k);
 assert.ok(g.t&&g.d&&g.a.length,`unvollständig: ${g.k}`);
 // höchstens drei Sätze (Dezimalzahlen und „z. B.“ zählen nicht als Satzende)
 const n=g.d.replace(/\d[.,]\d/g,'').replace(/z\. B\./g,'').split(/[.!?](?:\s|$)/).filter(x=>x.trim()).length;
 assert.ok(n<=3,`${g.t}: ${n} Sätze`);
 for(const a of g.a){new RegExp(a,'u');const p=a.replace(/\\/g,'');assert.ok(!aliases.has(p),`Schreibweise doppelt: ${p}`);aliases.set(p,g.k)}}
// die fünf abgestimmten Texte wörtlich
const by=k=>GL.find(g=>g.k===k).d;
assert.ok(by('var').startsWith('Der Betrag, den du an einem schlechten Tag verlieren kannst.'));
assert.ok(by('aus').startsWith('Ein Tag, an dem der echte Verlust größer war'));
assert.ok(by('vol').includes('20 % Schwankung im Jahr'));
assert.ok(by('beta').startsWith('Wie stark dein Depot auf den Gesamtmarkt reagiert.'));
assert.ok(by('garch').endsWith('Wie ein Wetterbericht, der auf den heutigen Himmel schaut.'));
console.log(`glossar.js ok (${GL.length} Begriffe)`);
