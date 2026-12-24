MINIAPP = """
<style>
.mod{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.mod button{margin:0}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.tabs button{width:auto;margin:0;padding:8px 12px}
.row{display:flex;gap:6px}.row input{flex:1}.row button{width:auto;margin:0}
</style>
<div id=app>در حال بارگذاری…</div>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script>
const tg = window.Telegram.WebApp; tg.ready(); tg.expand();
let S = {};
const MODULES = [
 ['profile','پروفایل و فونت'],['access','دسترسی'],['reply','جواب خودکار'],
 ['commenter','کامنت‌گذار'],['relations','دوست / دشمن'],['locks','قفل‌ها'],
 ['anon','ربات ناشناس'],['groupbot','ربات مدیریت گروه'],['quick','پاسخ سریع'],
 ['tasks','تسک (خودکار)'],['cleanup','پاکسازی اکانت'],['ai','هوش مصنوعی'],
 ['settings','تنظیمات'],['commands','دستورها']];
const SWITCHES = {
 access:[['enabled','سلف'],['always_online','همیشه آنلاین'],
  ['clock_in_name','ساعت زنده در نام'],['clock_in_bio','ساعت زنده در بیو'],
  ['random_profile_channel','کانال تصادفی پروفایل'],
  ['auto_seen','سین خودکار'],['auto_seen_pv','سین خودکار پی‌وی'],
  ['auto_seen_group','سین خودکار گروه'],['auto_seen_channel','سین خودکار کانال'],
  ['seen_selective_only','سین فقط چت‌های انتخابی'],
  ['manual_reply_enabled','پاسخ خودکار دستی'],
  ['offline_reply_enabled','پاسخ هنگام آفلاین'],
  ['tag_reply_enabled','پاسخ به تگ و ریپلای'],['ai_enabled','پاسخ با هوش مصنوعی'],
  ['commenter_on','کامنت‌گذار خودکار (کانال خودت)'],
  ['save_deleted','ذخیره پیام‌های پاک‌شده'],
  ['save_edited','ذخیره پیام‌های ویرایش‌شده'],
  ['save_timed','ذخیره خودکار زمان‌دارها'],['anti_profanity','ضد فحش'],
  ['save_stories','ذخیره استوری مخاطبین'],['spell_fix','تصحیح خودکار غلط املایی'],
  ['bold_mode','بولد خودکار'],['quote_mode','نقل‌قول خودکار']],
 reply:[['manual_reply_enabled','جواب دستی'],['offline_reply_enabled','پاسخ آفلاین'],
  ['offline_contacts_only','فقط مخاطبین'],['tag_reply_enabled','پاسخ به تگ'],
  ['ai_enabled','هوش مصنوعی فروشگاه'],['ai_only_offline','AI فقط هنگام آفلاین']],
 relations:[['friend_reaction','ری‌اکشن دوست'],['enemy_reaction','ری‌اکشن دشمن'],
  ['buddy_reaction','ری‌اکشن رفیق صمیمی']],
 locks:[['lock_notify','خبر دادن به فرستنده']],
 profile:[['clock_in_name','ساعت در نام'],['clock_in_bio','ساعت در بیو'],
  ['bold_mode','بولد'],['quote_mode','نقل‌قول'],['spell_fix','تصحیح غلط املایی']],
 groupbot:[['group_captcha','کپچا'],['group_antispam','ضد اسپم لینک']],
 anon:[['anon_enabled','ربات ناشناس فعال']],
 settings:[['auto_footer','فوتر خودکار کانال']]};
const TEXTS = {
 profile:[['base_first_name','نام'],['base_last_name','نام خانوادگی'],
  ['base_bio','بیوگرافی'],['font_digits','فونت ارقام (normal/fa/bold/mono)'],
  ['spell_intensity','شدت تصحیح (low/high)']],
 reply:[['offline_reply_text','متن پاسخ آفلاین'],['offline_window','بازه فعال (مثل 22-7)'],
  ['tag_reply_text','متن پاسخ به تگ'],['human_button_text','متن ارتباط با ادمین'],
  ['ai_knowledge_channel','کانال دانش AI'],['ai_handoff_text','متن تحویل به انسان']],
 relations:[['friend_reply','جواب دوست'],['enemy_reply','جواب دشمن'],
  ['buddy_reply','جواب رفیق']],
 commenter:[['comment_text','متن کامنت']],
 locks:[['forced_text','متن عضویت اجباری']],
 ai:[['ai_model','مدل'],['ai_provider','ارائه‌دهنده']],
 groupbot:[['group_welcome','متن خوش‌آمد']],
 settings:[['prefix','پیشوند دستورها'],['channel_footer','فوتر کانال'],
  ['channel_target','کانال مقصد'],['theme','تم پنل'],['timezone','منطقه زمانی'],
  ['device_model','مدل دستگاه سلف']]};
const LISTS = {
 access:[['mute_list','لیست سکوت پی‌وی (آیدی چت)'],
  ['seen_selective','چت‌های سین انتخابی']],
 locks:[['lock_whitelist','وایت‌لیست قفل‌ها'],['forced_channels','کانال‌های عضویت اجباری']],
 commenter:[['comment_channels','کانال‌های خودت (آیدی)']],
 settings:[['profile_channels','کانال‌های پروفایل'],['wallets','ولت‌ها'],
  ['optin_mentions','لیست منشن داوطلبانه']],
 groupbot:[['group_filters','کلمات فیلتر گروه']]};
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
  const on = Object.values(S).filter(v=>v===true).length;
  document.getElementById('app').innerHTML =
   '<p><b>پنل مدیریت Miki Self</b></p>' +
   `<p class=note>وضعیت اتصال: ${S.enabled?'فعال':'خاموش'} | سوییچ‌های روشن: ${on} | دستگاه: ${esc(S.device_model||'')}</p>` +
   '<div class=mod>' + MODULES.map(m=>
     `<button onclick="openModule('${m[0]}')">${m[1]}</button>`).join('') + '</div>';
}
async function openModule(name){
  await api('get');
  let h = `<p><b>${MODULES.find(m=>m[0]===name)[1]}</b></p>`;
  (SWITCHES[name]||[]).forEach(([k,label])=>{
    h += `<button onclick="toggleKey('${k}','${name}')">${S[k]?'✅':'⬜'} ${label}</button>`;});
  (TEXTS[name]||[]).forEach(([k,label])=>{
    h += `<label>${label}</label><div class=row><input id="t_${k}" value="${esc(S[k])}">` +
         `<button onclick="saveText('${k}','${name}')">ذخیره</button></div>`;});
  (LISTS[name]||[]).forEach(([k,label])=>{
    h += `<p class=note>${label}:</p>` +
      (S[k]||[]).map((v,i)=>`<p>${esc(v)} <a href="#" onclick="delItem('${k}',${i},'${name}');return false">حذف</a></p>`).join('') +
      `<div class=row><input id="l_${k}" placeholder="افزودن"><button onclick="addItem('${k}','${name}')">افزودن</button></div>`;});
  if(name==='locks'){
    ['sticker','gif','voice','music','video_note','video','photo','link']
    .forEach(k=>{const on=(S.locks||{})[k];
      h+=`<button onclick="toggleLock('${k}')">${on?'🔒':'🔓'} قفل ${k}</button>`;});
  }
  if(name==='quick'){
    h += '<p class=note>پاسخ سریع (کلمه = متن):</p>' +
      Object.entries(S.quick_replies||{}).map(([k,v])=>
        `<p>${esc(k)} = ${esc(v)}</p>`).join('') +
      '<p class=note>جواب دستی:</p>' +
      Object.entries(S.manual_replies||{}).map(([k,v])=>
        `<p>${esc(k)} = ${esc(v)}</p>`).join('') +
      '<input id=qk placeholder="کلمه"><input id=qv placeholder="متن">' +
      '<button onclick="addQuick()">افزودن جواب دستی</button>';
  }
  if(name==='tasks'){
    h += (S.scheduled_tasks||[]).map(t=>
      `<p>${esc(t.text||'')} → ${esc(t.chat||'')} (${esc(t.at_iso||'')})</p>`).join('') ||
      '<p class=note>تسکی ثبت نشده.</p>';
    h += '<input id=tm placeholder="دقیقه از الان" inputmode="numeric">' +
      '<input id=tc placeholder="چت"><input id=tt placeholder="متن">' +
      '<button onclick="addTask()">افزودن تسک</button>';
  }
  if(name==='relations'){
    ['friends','enemies','buddies'].forEach(k=>{
      h+=`<p>${k}: ${(S[k]||[]).length} نفر</p>`;});
    h+='<p class=note>افزودن با ریپلای: .setfriend / .setenemy / .setbuddy</p>';
  }
  if(name==='cleanup'){
    h += '<p class=note>پاکسازی برگشت‌ناپذیره و با تأیید در چت انجام می‌شه:</p>' +
      '<p>.پاکسازی اکانت کانال|گروه|ربات بعد .تایید</p>' +
      '<p>.حذف پیام های ارسالی &lt;ساعت&gt;</p>' +
      `<label>حذف خودکار پیام‌های ارسالی (ساعت، ۰=خاموش)</label>` +
      `<div class=row><input id="t_auto_delete_hours" value="${esc(S.auto_delete_hours||0)}">` +
      `<button onclick="saveNum('auto_delete_hours','cleanup')">ذخیره</button></div>`;
  }
  if(name==='anon'||name==='groupbot'){
    const key = name==='anon' ? 'anon_bot_token' : 'group_bot_token';
    h += `<label>توکن ربات (از BotFather)</label>` +
      `<div class=row><input id=bt type=password placeholder="توکن">` +
      `<button onclick="saveSecret('${key}','${name}')">ذخیره</button></div>`;
  }
  if(name==='ai'){
    h += '<p class=note>کلید با .setaikey در چت ثبت می‌شه؛ تا ۵ کلید.</p>';
  }
  if(name==='commands'){
    h += '<input id=cs placeholder="جستجوی دستور" oninput="filterCmds()">' +
      '<div id=clist></div>' +
      '<p class=note>نام مستعار: جدید = دستور</p>' +
      '<div class=row><input id=ak placeholder="جدید"><input id=av placeholder="دستور">' +
      '<button onclick="addAlias()">افزودن</button></div>';
  }
  h += '<div class=alt><a href="#" onclick="dashboard();return false">→ بازگشت</a></div>';
  document.getElementById('app').innerHTML = h;
  if(name==='commands') filterCmds();
}
const COMMANDS = ['ping','alive','منو','وضعیت','خاموش','روشن','calc','time','تقویم',
 'کیوار','اسکن','رمزنگاری','ترجمه','weather','wiki','قیمت','استیکر','فیلتر',
 'واترمارک','گرد','مربع','dl','music','ذخیره','id','whois','setfriend','setenemy',
 'mute','ban','block','قفل','ضد فحش','سین همه','جواب','offline','فوتر','dice',
 'dooz','kalame','hokm','ai','setaikey','پاکسازی','بکاپ','ابشاری','تایپی','موجی','قلبی'];
function filterCmds(){
  const q = (document.getElementById('cs')||{}).value || '';
  document.getElementById('clist').innerHTML = COMMANDS
    .filter(c=>c.includes(q)).map(c=>`<p>.${c}</p>`).join('');
}
async function toggleKey(k,mod){await api('toggle',k);openModule(mod);}
async function saveText(k,mod){
  await api('set',k,document.getElementById('t_'+k).value);openModule(mod);}
async function saveNum(k,mod){
  await api('set',k,parseInt(document.getElementById('t_'+k).value)||0);
  openModule(mod);}
async function toggleLock(k){
  const locks={...(S.locks||{})}; locks[k]=!locks[k];
  await api('set','locks',locks);openModule('locks');}
async function addItem(k,mod){
  const list=[...(S[k]||[])];
  const v=document.getElementById('l_'+k).value.trim();
  if(v) list.push(isNaN(v)?v:parseInt(v));
  await api('set',k,list);openModule(mod);}
async function delItem(k,i,mod){
  const list=[...(S[k]||[])]; list.splice(i,1);
  await api('set',k,list);openModule(mod);}
async function addQuick(){
  const replies={...(S.manual_replies||{})};
  replies[document.getElementById('qk').value]=
    document.getElementById('qv').value;
  await api('set','manual_replies',replies);
  await api('set','manual_reply_enabled',true);openModule('quick');}
async function addTask(){
  const tasks=[...(S.scheduled_tasks||[])];
  const mins=parseInt(document.getElementById('tm').value)||1;
  tasks.push({id:Date.now(),text:document.getElementById('tt').value,
    chat:document.getElementById('tc').value,
    at_iso:new Date(Date.now()+mins*60000).toISOString(),every_min:null});
  await api('set','scheduled_tasks',tasks);openModule('tasks');}
async function addAlias(){
  const aliases={...(S.aliases||{})};
  aliases[document.getElementById('ak').value]=
    document.getElementById('av').value;
  await api('set','aliases',aliases);openModule('commands');}
async function saveSecret(k,mod){
  await api('secret',k,document.getElementById('bt').value);openModule(mod);}
api('get').then(dashboard).catch(e=>{
  document.getElementById('app').innerHTML =
   '<p class=err>اتصال به پنل برقرار نشد. از داخل ربات مدیریت دوباره بازش کن.</p>';});
</script>
"""
