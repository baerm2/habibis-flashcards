# Builds the GitHub Pages version from the tool's source page (kept outside this repository).
# Usage: python3 build.py path/to/app.html PASSWORD
# Adds the web-app manifest, icons, safe-area padding and offline support, keeps the site out of
# search engines, and encrypts the built-in deck so the cards can only be read with the password.
import sys, json, base64, hashlib, os, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

src_path, password = sys.argv[1], sys.argv[2]
src = open(src_path, encoding='utf-8').read()

# 1) Encrypt the built-in deck (AES-GCM, key from PBKDF2-SHA256).
m = re.search(r'<script type="application/json" id="builtin">(.*?)</script>', src, re.S)
assert m, 'built-in deck not found'
plain = m.group(1).replace('\\u003c', '<').encode('utf-8')
ITER = 600000
salt, iv = os.urandom(16), os.urandom(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(password.strip().lower().encode('utf-8'))
ct = AESGCM(key).encrypt(iv, plain, None)
b64 = lambda b: base64.b64encode(b).decode()
locked = json.dumps({'salt': b64(salt), 'iv': b64(iv), 'iter': ITER, 'ct': b64(ct)})
src = src.replace(m.group(0), '<script type="application/json" id="locked">' + locked + '</script>')

UNLOCK = r"""
const LK='flashpiles.unlockKey';
async function decryptDeck(raw){
  const L=JSON.parse(document.getElementById('locked').textContent),u=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
  const key=await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['decrypt']);
  const pt=await crypto.subtle.decrypt({name:'AES-GCM',iv:u(L.iv)},key,u(L.ct));
  return JSON.parse(new TextDecoder().decode(pt));
}
async function deriveRaw(pw){
  const L=JSON.parse(document.getElementById('locked').textContent),u=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
  const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(pw),'PBKDF2',false,['deriveBits']);
  return new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',salt:u(L.salt),iterations:L.iter,hash:'SHA-256'},base,256));
}
function unlocked(data){
  BUILTIN=data;$('#lockDlg').hidden=true;addBuiltins();
  if(!cur||!decks[cur])cur=Object.keys(decks)[0]||null;lsSave();render();maybeAsk();
}
(async()=>{
  try{const s=localStorage.getItem(LK);if(s){const raw=Uint8Array.from(atob(s),c=>c.charCodeAt(0));unlocked(await decryptDeck(raw));return}}catch(e){}
  $('#lockDlg').hidden=false;$('#lockPw').focus();
})();
$('#lockForm').addEventListener('submit',async e=>{
  e.preventDefault();const pw=$('#lockPw').value.trim().toLowerCase();if(!pw)return;
  const b=$('#lockGo');b.disabled=true;$('#lockMsg').textContent='Checking…';
  try{const raw=await deriveRaw(pw),data=await decryptDeck(raw);try{localStorage.setItem(LK,btoa(String.fromCharCode(...raw)))}catch(err){}$('#lockMsg').textContent='';unlocked(data)}
  catch(err){$('#lockMsg').textContent='That’s not it. Try again.';$('#lockPw').select()}
  b.disabled=false;
});
"""

LOCK_HTML = """<style>
.modal.lock{background:var(--ground);z-index:20}
.lock .dlg{border:0;text-align:left}
.lock .mark{margin:0 0 18px}
.lock .inp{width:100%;margin:4px 0 8px}
</style>
<div class="modal lock" id="lockDlg" hidden><form class="dlg" id="lockForm" role="dialog" aria-modal="true" aria-labelledby="lockT">
  <h1 class="mark" aria-label="Habibi's flashcards">HABIBI'S<br>FLASHCARDS</h1>
  <h2 id="lockT">Enter the password</h2><p>The cards open once the password is right. This phone remembers it afterwards.</p>
  <label class="flab" for="lockPw">Password</label><input class="inp" id="lockPw" type="password" autocomplete="current-password" autocapitalize="none" spellcheck="false">
  <p class="small" id="lockMsg" aria-live="polite"></p>
  <div class="row"><button class="btn solid" id="lockGo" type="submit">Unlock</button></div>
</form></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>"""

R = [
 ("const BUILTIN=(()=>{try{return JSON.parse(document.getElementById('builtin').textContent)}catch(e){return[]}})();",
  "let BUILTIN=[];"),
 ("setStatus();render();\n", "setStatus();render();\n" + UNLOCK),
 ('<div class="toast" id="toast" role="status" aria-live="polite"></div>', LOCK_HTML),
 ('<meta name="viewport" content="width=device-width,initial-scale=1">',
  '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
  '<meta name="robots" content="noindex,nofollow,noarchive">\n'
  '<link rel="manifest" href="manifest.webmanifest">\n'
  '<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">\n'
  '<link rel="icon" type="image/png" sizes="192x192" href="icons/icon-192.png">\n'
  '<meta name="apple-mobile-web-app-capable" content="yes">\n'
  '<meta name="mobile-web-app-capable" content="yes">\n'
  '<meta name="apple-mobile-web-app-title" content="Flashcards">\n'
  '<meta name="apple-mobile-web-app-status-bar-style" content="default">\n'
  '<meta name="theme-color" content="#f4f1e0" media="(prefers-color-scheme: light)">\n'
  '<meta name="theme-color" content="#181713" media="(prefers-color-scheme: dark)">'),
 ('.top{padding:28px max(4vw,16px) 0}',
  '.top{padding:max(28px,calc(env(safe-area-inset-top) + 14px)) max(4vw,16px,env(safe-area-inset-right)) 0 max(4vw,16px,env(safe-area-inset-left))}'),
 ('.band{padding:26px max(4vw,16px) 56px}',
  '.band{padding:26px max(4vw,16px,env(safe-area-inset-right)) max(56px,calc(env(safe-area-inset-bottom) + 24px)) max(4vw,16px,env(safe-area-inset-left))}'),
 ("local:['warn','Saved in this browser only']", "local:['ok','Saved on this device']"),
 ('</body>', "<script>if('serviceWorker' in navigator&&location.protocol==='https:')addEventListener('load',()=>navigator.serviceWorker.register('./sw.js').catch(()=>{}))</script>\n</body>"),
]
for a, b in R:
    assert src.count(a) == 1, ('MISSING', a[:60])
    src = src.replace(a, b)
# The search description must not reveal the deck's subject.
src = re.sub(r'<meta name="claude:search" content="[^"]*">\n', '', src)
open('index.html', 'w', encoding='utf-8').write(src)

ver = hashlib.sha256(src.encode()).hexdigest()[:10]
open('sw.js', 'w').write(f"""// Offline support: keeps a copy of the app on the device. The version changes with every new build, so phones pick up updates.
const CACHE='habibis-flashcards-{ver}';
const FILES=['./','./index.html','./manifest.webmanifest','./icons/icon-192.png','./icons/icon-512.png','./icons/apple-touch-icon.png'];
self.addEventListener('install',e=>{{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))}});
self.addEventListener('activate',e=>{{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))}});
self.addEventListener('fetch',e=>{{
  const r=e.request;if(r.method!=='GET')return;
  if(r.mode==='navigate'){{
    // Online: get the newest page and keep it. Offline: use the saved copy.
    e.respondWith(fetch(r).then(res=>{{const cp=res.clone();caches.open(CACHE).then(c=>c.put('./index.html',cp));return res}}).catch(()=>caches.match('./index.html')));
    return;
  }}
  e.respondWith(caches.match(r).then(hit=>hit||fetch(r)));
}});
""")
print('built', ver, len(src))
