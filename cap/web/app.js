const $ = id => document.getElementById(id);
const form = document.querySelector('form');
const session = fetch('/session').then(r => r.json());
let speaking = false;
let busy = false;
function language(fa) {
  $('lang').textContent = fa ? 'فارسی → EN' : 'EN → فارسی';
  $('message').placeholder = fa ? 'از کپ بپرس…' : 'Ask CAP anything…';
}
session.then(s => { $('mode').textContent = s.mode; language(s.fa); });
function line(name, text) {
  const box = document.createElement('article');
  const label = document.createElement('strong');
  label.textContent = name;
  box.dir = 'auto';
  box.append(label, document.createTextNode(text));
  $('chat').append(box);
  form.scrollIntoView({block:'nearest'});
}
async function ask(text) {
  if (busy || !text.trim()) return;
  busy = true;
  $('home').hidden = true;
  $('message').value = '';
  line('YOU', text);
  $('status').textContent = 'Thinking…';
  try {
    const s = await session;
    const r = await fetch('/ask', {method:'POST', headers:{'X-CAP':s.token,'Content-Type':'application/json'},body:JSON.stringify({text})});
    if (!r.ok) throw Error();
    const result = await r.json();
    s.fa = result.fa;
    language(s.fa);
    line('CAP', result.reply);
    if (speaking) {
      speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(result.reply);
      utterance.lang = s.fa ? 'fa-IR' : 'en-US';
      speechSynthesis.speak(utterance);
    }
    $('status').textContent = 'Ready';
  } catch { $('status').textContent = 'Connection lost. Restart CAP and reload.'; }
  finally { busy = false; $('message').focus(); }
}
form.onsubmit = e => { e.preventDefault(); ask($('message').value); };
$('message').onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); }};
document.querySelectorAll('[data-prompt]').forEach(b => b.onclick = () => { $('message').value = b.dataset.prompt; $('message').focus(); });
$('lang').onclick = async () => ask((await session).fa ? 'EnglishCap' : 'farsiCap');
$('voice').disabled = !('speechSynthesis' in window);
$('voice').onclick = () => { speaking = !speaking; $('voice').setAttribute('aria-pressed', speaking); $('voice').textContent = speaking ? 'Voice on' : 'Read replies aloud'; $('stop').hidden = !speaking; if (!speaking) speechSynthesis.cancel(); };
$('stop').onclick = () => speechSynthesis.cancel();
