MINIAPP = """
<div id=app>در حال بارگذاری…</div>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script>
const tg = window.Telegram.WebApp; tg.ready(); tg.expand();
let S = {};
const MODULES = [
 ['profile','پروفایل و فونت'],['access','دسترسی'],
 ['reply','جواب خودکار'],['relations','دوست / دشمن'],
 ['locks','قفل‌ها'],['quick','پاسخ سریع'],['tasks','تسک‌ها'],
 ['ai','هوش مصنوعی'],['settings','تنظیمات'],['commands','دستورها']];
const SWITCHES = {
 access:[['enabled','سلف'],['always_online','همیشه آنلاین'],
  ['clock_in_name','ساعت زنده در نام'],['clock_in_bio','ساعت زنده در بیو'],
  ['auto_seen','سین خودکار'],['auto_seen_pv','سین خودکار پی‌وی'],
  ['auto_seen_group','سین خودکار گروه'],['auto_seen_channel','سین خودکار کانال'],
  ['save_deleted','ذخیره پیام‌های پاک‌شده'],
  ['save_edited','ذخیره پیام‌های ویرایش‌شده'],
  ['save_timed','ذخیره خودکار زمان‌دارها'],['save_stories','ذخیره استوری مخاطبین'],
  ['anti_profanity','ضد فحش'],['bold_mode','بولد خودکار'],
  ['quote_mode','نقل‌قول خودکار'],['spell_fix','تصحیح خودکار غلط املایی']],
 reply:[['offline_reply_enabled','پاسخ هنگام آفلاین'],
  ['manual_reply_enabled','جواب دستی'],['tag_reply_enabled','پاسخ به تگ و ریپلای'],
  ['ai_enabled','پاسخ با هوش مصنوعی']],
 relations:[['friend_reaction','ری‌اکشن خودکار دوست'],
  ['enemy_reaction','ری‌اکشن خودکار دشمن'],
  ['buddy_reaction','ری‌اکشن خودکار رفیق صمیمی']],
 locks:[['lock_notify','خبر دادن به فرستنده']]};
const TEXTS = {
 profile:[['base_first_name','نام'],['base_last_name','نام خانوادگی'],
  ['base_bio','بیوگرافی']],
 reply:[['offline_reply_text','متن پاسخ آفلاین'],
  ['tag_reply_text','متن پاسخ به تگ']],
 relations:[['friend_reply','جواب خودکار دوست'],
  ['enemy_reply','جواب خودکار دشمن'],['buddy_reply','جواب خودکار رفیق']],
 ai:[['ai_model','مدل هوش مصنوعی']],
 settings:[['prefix','پیشوند دستورها'],['channel_footer','فوتر کانال']]};
async function api(action, key, value){
  const r = await fetch('/api/settings',{method:'POST',
    headers:{'Content-Type':'application/x-www-form-urlencoded'},
    body:new URLSearchParams({initData:tg.initData,action,key:key||'',
      value:value===undefined?'':JSON.stringify(value)})});
  if(!r.ok) throw new Error(r.status); S = await r.json(); return S;
}
function esc(x){return String(x??'').replace(/[&<>"]/g,
  c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function dashboard(){
  document.getElementById('app').innerHTML =
   '<p><b>پنل مدیریت Miki Self</b></p>' +
   MODULES.map(m=>`<button onclick="openModule('${m[0]}')">${m[1]}</button>`).join('');
}
async function openModule(name){
  await api('get');
  let h = `<p><b>${MODULES.find(m=>m[0]===name)[1]}</b></p>`;
  (SWITCHES[name]||[]).forEach(([k,label])=>{
    h += `<button onclick="toggleKey('${k}','${name}')">${S[k]?'✅':'⬜'} ${label}</button>`;});
  (TEXTS[name]||[]).forEach(([k,label])=>{
    h += `<label>${label}</label><input id="t_${k}" value="${esc(S[k])}">` +
         `<button onclick="saveText('${k}','${name}')">ذخیره</button>`;});
  if(name==='locks'){
    ['sticker','gif','voice','music','video_note','video','photo','link']
    .forEach(k=>{const on=(S.locks||{})[k];
      h+=`<button onclick="toggleLock('${k}')">${on?'🔒':'🔓'} قفل ${k}</button>`;});
  }
  if(name==='quick'){
    h += '<p class=note>جواب‌های دستی (کلمه = متن):</p>' +
      Object.entries(S.manual_replies||{}).map(([k,v])=>
        `<p>${esc(k)} = ${esc(v)}</p>`).join('') +
      '<input id=qk placeholder="کلمه"><input id=qv placeholder="متن جواب">' +
      '<button onclick="addQuick()">افزودن</button>';
  }
  if(name==='tasks'){
    h += (S.scheduled_tasks||[]).map(t=>
      `<p>${esc(t.text||t.command||'')} — ${esc(t.at||'')}</p>`).join('') ||
      '<p class=note>تسکی ثبت نشده.</p>';
  }
  if(name==='relations'){
    ['friends','enemies','buddies'].forEach(k=>{
      h+=`<p>${k}: ${(S[k]||[]).length} نفر</p>`;});
    h+='<p class=note>افزودن با ریپلای روی پیام شخص و دستور .setfriend / .setenemy / .setbuddy</p>';
  }
  if(name==='commands'){
    h += '<p class=note>دستورها با پیشوند . شروع می‌شن؛ فهرست کامل با .منو در هر چت.</p>';
  }
  if(name==='ai'){
    h += '<p class=note>کلید با دستور .setaikey در چت ثبت می‌شه.</p>';
  }
  h += '<div class=alt><a href="#" onclick="dashboard();return false">→ بازگشت</a></div>';
  document.getElementById('app').innerHTML = h;
}
async function toggleKey(k,mod){await api('toggle',k);openModule(mod);}
async function saveText(k,mod){
  await api('set',k,document.getElementById('t_'+k).value);openModule(mod);}
async function toggleLock(k){
  const locks={...(S.locks||{})}; locks[k]=!locks[k];
  await api('set','locks',locks);openModule('locks');}
async function addQuick(){
  const replies={...(S.manual_replies||{})};
  replies[document.getElementById('qk').value]=
    document.getElementById('qv').value;
  await api('set','manual_replies',replies);
  await api('set','manual_reply_enabled',true);openModule('quick');}
api('get').then(dashboard).catch(e=>{
  document.getElementById('app').innerHTML =
   '<p class=err>اتصال به پنل برقرار نشد. از داخل ربات مدیریت دوباره بازش کن.</p>';});
</script>
"""
