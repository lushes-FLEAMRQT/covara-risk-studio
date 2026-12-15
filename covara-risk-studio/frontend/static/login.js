/* Covara – Anmeldung: Konto über Supabase (E-Mail + Passwort) oder Demo-Zugang */
(() => {
const {$,$$,supa,authMsg}=CV;
CV.initMode();CV.pwToggles();

/* Was steht in der Adresse? Links aus den Mails von Supabase landen hier (#access_token=…&type=signup|recovery) */
const H=new URLSearchParams(location.hash.slice(1)),Q=new URLSearchParams(location.search);
const linkType=H.get('type')||'';
const linkErr=H.get('error_code')||Q.get('error_code')||(H.get('error')||Q.get('error')?'link':'');
let mode='in',sb=null;

const err=t=>{$('#lf-err').textContent=t||''};
const ok=t=>{$('#lf-ok').textContent=t||'';$('#lf-ok').hidden=!t};
const busy=(b,t)=>{const g=$('#lf-go');g.disabled=b;g.textContent=b?t:LABEL[mode]};
const LABEL={in:'Anmelden',up:'Konto anlegen',forgot:'Link schicken',reset:'Passwort speichern'};
const TITLE={in:'Anmelden',up:'Registrieren',forgot:'Passwort vergessen',reset:'Neues Passwort'};

function setMode(m){mode=m;err('');ok('');
 $('#lg-h').textContent=TITLE[m];
 $$('.lg-tabs button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===m));
 $('.lg-tabs').hidden=m==='forgot'||m==='reset';
 $('#lf-mail-w').hidden=m==='reset';
 $('#lf-pw-w').hidden=m==='forgot';
 $('#lf-pw-l').textContent=m==='reset'?'Neues Passwort':'Passwort';
 $('#lf-pw').autocomplete=m==='in'?'current-password':'new-password';
 const hint={up:'Mindestens 8 Zeichen. Danach bekommst du eine Mail mit einem Bestätigungslink.',
  forgot:'Wir schicken dir einen Link, mit dem du ein neues Passwort setzt.',reset:'Mindestens 8 Zeichen.'}[m];
 $('#lf-hint').textContent=hint||'';$('#lf-hint').hidden=!hint;
 $('#lf-forgot').hidden=m!=='in';$('#lf-back').hidden=m==='in'||m==='up';
 busy(false)}

/* Anmelde-Token beim eigenen Server abgeben, dann ins Studio */
async function enter(session){
 const r=await fetch('/api/session',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({access_token:session.access_token})});
 if(!r.ok){let d=null;try{d=await r.json()}catch(e){}const x=new Error(d&&d.detail||'Der Server antwortet nicht. Bitte gleich noch einmal versuchen.');x.own=true;throw x}
 try{sessionStorage.removeItem('covara-demo')}catch(e){}
 location.replace('/app')}

async function submit(e){e.preventDefault();err('');ok('');CV.pwHide();
 const mail=$('#lf-mail').value.trim(),pw=$('#lf-pw').value;
 if(mode!=='reset'&&!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(mail)){err('Bitte eine gültige E-Mail-Adresse eingeben.');$('#lf-mail').focus();return}
 if(mode!=='forgot'&&!pw){err('Bitte das Passwort eingeben.');$('#lf-pw').focus();return}
 if((mode==='up'||mode==='reset')&&pw.length<8){err('Das Passwort braucht mindestens 8 Zeichen.');$('#lf-pw').focus();return}
 busy(true,{in:'Wird angemeldet …',up:'Konto wird angelegt …',forgot:'Wird geschickt …',reset:'Wird gespeichert …'}[mode]);
 try{
  if(mode==='in'){const {data,error}=await sb.auth.signInWithPassword({email:mail,password:pw});if(error)throw error;await enter(data.session);return}
  if(mode==='up'){const {data,error}=await sb.auth.signUp({email:mail,password:pw,options:{emailRedirectTo:location.origin+'/login'}});if(error)throw error;
   if(data.session){await enter(data.session);return}   /* Bestätigung abgeschaltet: direkt drin */
   $('#lf-pw').value='';ok(`Fast geschafft: Wir haben eine Mail an ${mail} geschickt. Klick auf den Link darin, dann bist du angemeldet. Keine Mail da? Auch im Spam-Ordner nachsehen. Hast du schon ein Konto, melde dich einfach an.`)}
  if(mode==='forgot'){const {error}=await sb.auth.resetPasswordForEmail(mail,{redirectTo:location.origin+'/login'});if(error)throw error;
   ok(`Wenn es für ${mail} ein Konto gibt, kommt gleich eine Mail mit einem Link zum Zurücksetzen. Auch im Spam-Ordner nachsehen.`)}
  if(mode==='reset'){const {data,error}=await sb.auth.updateUser({password:pw});if(error)throw error;
   const {data:{session}}=await sb.auth.getSession();if(!session)throw {code:'session_not_found'};
   ok('Passwort gespeichert.');await enter(session);return}
 }catch(x){err(x&&x.own?x.message:authMsg(x))}
 busy(false)}

/* Demo-Zugang wie bisher */
const demo=$('#demo');
demo.addEventListener('click',async e=>{const fix=e.isTrusted; /* echter Klick: festes Demo-Depot; automatische Rückkehr nach dem Einschlafen: Depot behalten */
 demo.disabled=true;demo.textContent='Wird geöffnet …';$('#lerr').textContent='';
 try{const r=await CV.call('/api/demo-login',{method:'POST'},()=>{demo.textContent='Server wacht auf …';$('#lerr').textContent=CV.WAKE});if(!r.ok)throw new Error(CV.httpMsg(r.status));
  try{sessionStorage.setItem('covara-demo','1');if(fix)sessionStorage.setItem('covara-demo-fix','1')}catch(e){}
  if(sb)await sb.auth.signOut({scope:'local'}).catch(()=>{});location.href='/app'}
 catch(e){$('#lerr').textContent=e.message;demo.disabled=false;demo.textContent='Mit Demo-Zugang ansehen'}});

async function init(){
 /* Demo lief in diesem Tab und der Server hat die Sitzung vergessen (Neuladen nach dem Einschlafen): direkt zurück in die Demo */
 let dm=false;try{dm=sessionStorage.getItem('covara-demo')==='1'}catch(e){}
 if(dm&&!H.has('access_token')&&!H.has('error')&&!Q.has('registrieren')&&!Q.has('code')&&!Q.has('error')){demo.click();return}
 try{sb=await supa()}catch(e){$('#lerr').textContent=e.message}
 if(!sb){ /* Konten auf diesem Server nicht eingerichtet: nur Demo */
  $('#lg-intro').textContent='Covara ist ein Uni-Prototyp. Der Demo-Zugang öffnet das ganze Studio.';$('#lg-fact').textContent='Der Demo-Zugang speichert nichts.';
  demo.classList.remove('gh');
  const me=await fetch('/api/me').catch(()=>null);if(me&&me.ok)location.replace('/app');return}
 $('#acc').hidden=false;
 $$('.lg-tabs button').forEach(b=>b.addEventListener('click',()=>setMode(b.dataset.v)));
 $('#lf-forgot').addEventListener('click',()=>{setMode('forgot');$('#lf-mail').focus()});
 $('#lf-back').addEventListener('click',()=>setMode('in'));
 $('#lf').addEventListener('submit',submit);
 setMode(Q.has('registrieren')?'up':'in');
 const {data:{session}}=await sb.auth.getSession(); /* wartet, bis Supabase ein Token aus dem Link gelesen hat */
 if(location.hash||Q.has('code')||Q.has('error'))history.replaceState(null,'',location.pathname); /* Token nicht in der Adresszeile stehen lassen */
 if(linkErr&&!session){err(linkErr==='otp_expired'?authMsg({code:'otp_expired'}):'Der Link funktioniert nicht (mehr). Bitte neu anfordern.');return}
 if(linkType==='recovery'&&session){setMode('reset');$('#lf-pw').focus();return}
 if(session){
  if(linkType==='signup'||linkType==='email')ok('E-Mail bestätigt. Du wirst angemeldet …');
  try{await enter(session);return}catch(x){err(x.message);await sb.auth.signOut({scope:'local'}).catch(()=>{});return}}
}
init();
})();
