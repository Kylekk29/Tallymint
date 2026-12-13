const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)],esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
const paths={logo:'M4 7H20L22 22H2Z M8 10V6a4 4 0 0 1 8 0V10 M9 15l2 2 4-4',box:'M3 6 12 2 21 6V18L12 22 3 18Z M3 6 12 11 21 6 M12 11V22 M7 4 16 9',orders:'M5 3H19V22L15 20 12 22 8 20 5 22Z M9 8H15 M9 12H15 M9 16H12',cash:'M20 8V5H3V20H21V8H3 M21 12H15V16H21',chart:'M4 3V21H22 M9 17V12 M14 17V6 M19 17V10',shop:'M3 10 5 3H19L21 10Q19 15 15 10Q12 15 9 10Q6 15 3 10 M5 13V21H19V13 M10 21V16H14V21',settings:'M12 2A10 10 0 1 0 12 22A10 10 0 1 0 12 2 M12 6A3 3 0 1 0 12 12A3 3 0 1 0 12 6 M5 19Q12 9 19 19',plus:'M12 4V20M4 12H20',search:'M10 3A7 7 0 1 0 10 17A7 7 0 1 0 10 3 M15 15L21 21',clock:'M12 2A10 10 0 1 0 12 22A10 10 0 1 0 12 2 M12 6V12L16 14',van:'M2 17V5H15V17H8 M15 10H19L22 14V17H21 M17 17H15 M4 17A2 2 0 1 0 8 17A2 2 0 1 0 4 17 M17 17A2 2 0 1 0 21 17A2 2 0 1 0 17 17',warn:'M12 3 22 21H2Z M12 10V14M12 17V17.3',scan:'M3 8V3H8M16 3H21V8M3 16V21H8M21 16V21H16M7 8V16M12 8V16M16 8V16',edit:'M4 16 17 3 21 7 8 20 3 21Z M14 6 18 10',close:'M5 5 19 19 M5 19 19 5'}
const icon=k=>'<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[k]+'"/></svg>'
const brand='<div class="brand"><span>'+icon('logo')+'</span>Tallymint</div>'
const art=(key,c,b)=>{if(!/^[#][a-fA-F0-9]{6}$/.test(c)||!/^[#][a-fA-F0-9]{6}$/.test(b))return '';let p={
tee:'<path d="M77 35 109 23Q130 45 151 23L183 35 213 79 184 97 173 80 176 161Q130 167 84 161L87 80 76 97 47 79Z"/><path d="M105 25Q130 61 155 25M87 80 88 53M173 80 172 53M84 154Q130 160 176 154M51 73 80 91M180 91 209 73" fill="none"/><path d="M145 64h19v20l-10 5-9-5z" fill="white" fill-opacity=".18"/>',
bag:'<path d="M92 79Q89 22 130 22T168 79" fill="none" stroke="currentColor" stroke-width="10"/><path d="M69 64 191 64 202 157Q130 171 58 157Z"/><path d="M71 72H189 M94 67V100M166 67V100 M65 150Q130 162 195 150" fill="none" stroke-dasharray="4 3"/><path fill="#fff8dc" stroke="none" d="M103 101h54v27h-54z"/><path d="M119 116q5-12 11-1t12-4" fill="none" stroke-width="3"/>',
cap:'<path d="M64 112Q62 45 126 41T197 112Z"/><path d="M64 109Q96 94 146 106L211 134Q214 151 171 150T64 109Z"/><path d="M65 109Q120 119 145 106M128 42Q100 54 106 102M128 42Q166 58 157 106" fill="none"/><ellipse cx="127" cy="41" rx="9" ry="4"/><path d="M75 79q14-13 23 0" stroke="#fff8e7" fill="none" stroke-width="5"/>',
mug:'<path d="M162 71Q221 53 203 113Q192 137 162 128" fill="none" stroke="currentColor" stroke-width="17"/><path d="M73 52H177L170 139Q169 159 125 159T80 139Z"/><ellipse cx="125" cy="52" rx="52" ry="15" fill="#fbf8ec"/><ellipse cx="125" cy="54" rx="45" ry="10" fill="currentColor" opacity=".4"/><path d="M95 79V135" stroke="white" opacity=".3" stroke-width="6"/><path d="M118 106q5-12 12 0t13 0" stroke="#fff" stroke-width="4" fill="none"/>',
pack:'<rect x="76" y="35" width="108" height="126" rx="37"/><rect x="91" y="89" width="78" height="60" rx="14"/><path d="M109 35Q130 4 151 35M94 108H166" stroke-width="6" fill="none"/><rect x="119" y="53" width="22" height="17" rx="3" fill="#ffda9f"/>',
scarf:'<path d="M66 71Q80 18 153 44L196 54 184 88 156 91 188 142 144 159 119 106 113 161 66 152 83 91Z"/><path d="M83 91 153 44M119 106 186 75 M72 130 114 138M135 139 179 121" stroke="#fff" opacity=".6" stroke-width="9"/>'}
return '<svg class="art" viewBox="0 0 260 190" style="background:'+b+';color:'+c+'" aria-hidden="true"><ellipse cx="131" cy="164" rx="68" ry="7" fill="#292137" opacity=".08"/><g fill="currentColor" stroke="#23203a" stroke-opacity=".29" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" transform="rotate(-6 130 98)">'+p[key]+'</g></svg>'}
const sample=[['落肩棉質短袖','tee',168,'霧紫','M','#9684d9','#eeeafa'],['帆布手提袋','bag',128,'奶油','均碼','#d1a26e','#f9efdc'],['刺繡棒球帽','cap',138,'松綠','均碼','#388373','#dfefea'],['陶瓷咖啡杯','mug',98,'珊瑚','350ml','#df8065','#fbe6df'],['輕便背囊','pack',268,'天空藍','均碼','#6a91c6','#e1ecf9'],['針織圍巾','scarf',158,'杏桃','均碼','#e2a060','#fbefde']]
function demoShop(){let d=blank('晴日選物');sample.forEach(([name,key,p,color,size,c,b],j)=>{
let variants=[[color,size,c,b],['炭灰',size,'#505563','#e5e6eb'],['粉紅',size,'#d884a2','#f9e6ee']];if(!j)variants.push([color,'L',c,b])
variants.forEach(([co,sz,x,y],n)=>upsert(d,{id:uid(),sku:'SD-0'+(j+1)+'-'+(n+1),name,color:co,size:sz,price:p*100,cost:p*40,stock:n?5+j:[12,9,2,6,10,3][j],low:3,img:'',art:[key,x,y],supplier:'示範供應商'},true))})
let o=place(d,{[d.items[0].id]:2},{ship:'自取',customer:'@sample.01',hours:24,method:'現金'},true);transition(d,o.id,'pay','現金')
place(d,{[d.items[4].id]:1},{ship:'自取',customer:'@sample.02',hours:12,method:'待確認'},true);return d}
let d=demoShop(),session=null,pro=null,tab=0,cart={},selected={},q='',filter='all',stage='all',busy=false,dirty=false,toastTimer,period=day().slice(0,7),timer,videoStream,docTab=true
const btn=(a,label,c='',attrs='')=>'<button type="button" class="'+c+'" data-do="'+esc(a)+'" '+attrs+'>'+label+'</button>',row=(s,c='')=>'<div class="row '+c+'">'+s+'</div>',grow=s=>'<div class="grow wrap">'+s+'</div>',line=(s,c='')=>'<div class="line '+c+'">'+s+'</div>',sub=s=>'<small>'+s+'</small>',pill=(s,c='')=>'<span class="pill '+c+'">'+s+'</span>',panel=(s,c='')=>'<section class="panel '+c+'">'+s+'</section>',empty=s=>'<div class="empty">'+icon('box')+s+'</div>',input=(n,label,v='',t='text',attrs='required maxlength="80"')=>'<label>'+label+'<input name="'+n+'" type="'+t+'" value="'+esc(v)+'" '+attrs+'></label>',price=(n,l,v='')=>input(n,l,v,'number','required min="0" max="999999.99" step="0.01" inputmode="decimal"'),pair=s=>'<div class="pair">'+s+'</div>',select=(n,l,opts,v='')=>'<label>'+l+'<select name="'+n+'">'+opts.map(x=>'<option '+(x===v?'selected':'')+'>'+esc(x)+'</option>').join('')+'</select></label>',submit=l=>'<button class="primary wide" type="submit">'+l+'</button>'
const imageObjectUrls=new Map(),transparentPixel='data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs=';
const img=i=>/^data:image\/(jpeg|png|webp);base64,/.test(i.img)?'<img loading="lazy" alt="'+esc(i.name+' '+i.color)+'" src="'+esc(i.img)+'">':/^\/api\/images\/[a-z0-9_.-]+\/[a-f0-9]{64}$/.test(i.img)?'<img loading="lazy" data-cloud-image="'+esc(i.img)+'" alt="'+esc(i.name+' '+i.color)+'" src="'+transparentPixel+'">':i.art?art(...i.art):'<div style="height:100%;display:grid;place-items:center;background:#eeebff;color:#7568bb">'+icon('box')+'</div>',thumb=i=>'<div class="thumb">'+img(i)+'</div>'
async function readImageCache(user,path){let db=await vault();return new Promise((ok,no)=>{let r=db.transaction('images').objectStore('images').get(user+'|'+path);r.onsuccess=()=>ok(r.result||null);r.onerror=()=>no(r.error);db.close()})}
async function writeImageCache(user,path,blob){let iv=random(12),cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:enc.encode(user+'|'+path)},session.key,await blob.arrayBuffer()),entry={iv:b64(iv),data:b64(new Uint8Array(cipher)),type:blob.type||'image/jpeg'};let db=await vault();return new Promise((ok,no)=>{let tx=db.transaction('images','readwrite');tx.objectStore('images').put(entry,user+'|'+path);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error);db.close()})}
async function cachedImage(user,path){let entry=await readImageCache(user,path);if(!entry)return null;try{let raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:bin(entry.iv),additionalData:enc.encode(user+'|'+path)},session.key,bin(entry.data));return new Blob([raw],{type:entry.type})}catch{return null}}
async function localImageUrl(user,path){let key=user+'|'+path;if(imageObjectUrls.has(key))return imageObjectUrls.get(key);let blob=await cachedImage(user,path);if(!blob){let r=await fetch(path,{credentials:'same-origin',cache:'no-store'});if(!r.ok)throw Error('圖片載入失敗');blob=await r.blob();try{await writeImageCache(user,path,blob)}catch{}}let url=URL.createObjectURL(blob);imageObjectUrls.set(key,url);return url}
async function hydrateImages(root){if(!session||!root)return;let nodes=[];if(root.matches?.('img[data-cloud-image]'))nodes.push(root);root.querySelectorAll?.('img[data-cloud-image]').forEach(x=>nodes.push(x));for(let el of nodes){let user=session.user,path=el.dataset.cloudImage;if(el.dataset.loadedFor===user||el.dataset.loading==='1')continue;el.dataset.loading='1';try{let url=await localImageUrl(user,path);if(session?.user===user&&el.isConnected){el.src=url;el.dataset.loadedFor=user}}catch{}finally{delete el.dataset.loading}}}
async function clearImageCache(user){let prefix=user+'|';let db=await vault();await new Promise((ok,no)=>{let tx=db.transaction('images','readwrite'),store=tx.objectStore('images'),r=store.getAllKeys();r.onsuccess=()=>r.result.filter(k=>String(k).startsWith(prefix)).forEach(k=>store.delete(k));r.onerror=()=>no(r.error);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error)});db.close();for(let [k,url] of imageObjectUrls)if(k.startsWith(prefix)){URL.revokeObjectURL(url);imageObjectUrls.delete(k)}}

function toast(s){clearTimeout(toastTimer);$('.toast').textContent=s;toastTimer=setTimeout(()=>$('.toast').textContent='',3500)}
function fail(e){let el=$('#error');let m=e.name==='QuotaExceededError'?'裝置空間不足。請先備份，再縮減圖片。':e.message||String(e);if(el&&$('dialog').open)el.textContent=m;else toast(m)}
function modal(title,html,fn){let box=$('dialog');stopScan();box.innerHTML='<div class="head line"><h2>'+esc(title)+'</h2>'+btn('close',icon('close'),'ghost small','aria-label="關閉"')+'</div><form class="content stack">'+html+'<div role="alert" id="error" class="error"></div></form>';box.querySelector('form').onsubmit=async e=>{e.preventDefault();if(!fn||busy)return;let b=e.submitter;if(b)b.disabled=true;try{await fn(Object.fromEntries(new FormData(e.target)))}catch(x){fail(x)}finally{if(b)b.disabled=false}};if(!box.open)box.showModal();box.scrollTop=0}
function closeBox(){if($('dialog').open)$('dialog').close();$('dialog').innerHTML='';stopScan()}
function download(name,s,mime='text/plain'){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([s],{type:mime+';charset=utf-8'}));a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000)}
async function copy(s){try{await navigator.clipboard.writeText(s);if($('dialog').open)closeBox();toast('已複製')}catch{modal('請手動複製','<textarea rows="8" readonly>'+esc(s)+'</textarea>');$('textarea').select()}}
async function vault(){return new Promise((ok,no)=>{let r=indexedDB.open('TallymintShop1',3);r.onupgradeneeded=()=>{let db=r.result;if(!db.objectStoreNames.contains('shops'))db.createObjectStore('shops');if(!db.objectStoreNames.contains('pending'))db.createObjectStore('pending');if(!db.objectStoreNames.contains('images'))db.createObjectStore('images')};r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function readUser(user){let db=await vault();return new Promise((ok,no)=>{let r=db.transaction('shops').objectStore('shops').get(user);r.onsuccess=()=>{let x=r.result;ok(x?.file?x:{file:x||null,revision:0})};r.onerror=()=>no(r.error);db.close()})}
async function cacheUser(file,revision){let db=await vault();return new Promise((ok,no)=>{let tx=db.transaction('shops','readwrite');tx.objectStore('shops').put({file,revision},file.user);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error);db.close()})}
async function savePending(user,file){let db=await vault();return new Promise((ok,no)=>{let tx=db.transaction('pending','readwrite');tx.objectStore('pending').put(file,user);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error);db.close()})}
async function readPending(user){let db=await vault();return new Promise((ok,no)=>{let r=db.transaction('pending').objectStore('pending').get(user);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);db.close()})}
async function clearPending(user){let db=await vault();return new Promise((ok,no)=>{let tx=db.transaction('pending','readwrite');tx.objectStore('pending').delete(user);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error);db.close()})}
async function cloud(path,method='GET',body=null){let r=await fetch(path,{method,credentials:'same-origin',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined});let data={};try{data=await r.json()}catch{}if(!r.ok){let e=Error(data.error||'雲端服務暫時不可用');e.status=r.status;e.data=data;throw e}return data}
async function uploadImages(n){let cache=new Map();for(let i of n.items||[])if(typeof i.img==='string'&&i.img.startsWith('data:image/')){if(!cache.has(i.img)){let x=await cloud('/api/images','POST',{data:i.img});cache.set(i.img,x.url)}i.img=cache.get(i.img)}}
async function update(fn,msg='已儲存',dismiss=true){
check(!busy,'處理中，請稍候');check(session&&!session.offline,'請連接網絡後登入，雲端離線時暫不接受資料修改');busy=true
try{
let n=structuredClone(d);expire(n);if(pro&&pro.until<=Date.now())pro=null
let result=fn(n);await uploadImages(n)
let sealed=await seal(n,session.key,session.salt,session.user),op=crypto.randomUUID(),saved
try{saved=await cloud('/api/shop','PUT',{file:sealed,revision:session.revision,operation_id:op})}
catch(err){
 if(err.status!==409||!err.data?.file)throw err
 try{
  let remote=await openSealed(err.data.file,session.key),rebased=structuredClone(remote),rr=fn(rebased)
  await uploadImages(rebased);sealed=await seal(rebased,session.key,session.salt,session.user)
  saved=await cloud('/api/shop','PUT',{file:sealed,revision:err.data.revision,operation_id:op})
  n=rebased;result=rr
 }catch(rebaseError){
  try{await savePending(session.user,sealed)}catch{}
  throw Error('另一部裝置同時修改相同資料，雲端版本未被覆蓋。本次變更已加密暫存在此裝置，請下載衝突草稿並核對。 '+(rebaseError.message||'資料衝突'))
 }
}
session.revision=saved.revision;session.iv=sealed.iv;await cacheUser(sealed,session.revision);d=n
if(dismiss)closeBox();render();if(msg)toast(msg+' · 已同步所有裝置');return result
}finally{busy=false}}
async function enter(file,key,data,meta={}){session={user:file.user,key,salt:file.salt,iv:file.iv,revision:meta.revision||1,offline:false};data.pre??=[];d=data;let ent=meta.entitlement||await cloud('/api/entitlement');pro=ent.active&&ent.plan!=='trial'?{until:ent.until,plan:ent.plan,limits:ent.limits}:null;await cacheUser(file,session.revision);let pending=await readPending(session.user);reset();activity();if(pending)toast('偵測到尚未同步的加密草稿，請到「店舖」下載核對');if(expire(d))await update(()=>{},'已解除過期留貨')}
function reset(){closeBox();tab=0;cart={};selected={};q='';filter=stage='all';period=day().slice(0,7);render();window.scrollTo(0,0)}
function auth(mode='login'){
let reg=mode==='register';modal(reg?'建立雲端店舖':'登入 Tallymint','<div class="info">登入後，Windows、網站及手機會共用同一間店舖的雲端資料庫。商品圖片會獨立儲存並快取於裝置。'+(reg?'試用註冊需要管理員邀請碼。':'')+'</div>'+(reg?input('name','店舖名稱')+input('email','聯絡電郵（選填）','','email','maxlength="254" autocomplete="email"')+input('invite','試用邀請碼','','text','required maxlength="100" autocomplete="off"'):'')+input('user','店舖帳號 · 3–40 個英文字母、數字或 . _ -','','text','required autocomplete="username" maxlength="40"')+input('pw','密碼 · 最少 10 個字元','','password','minlength="10" required maxlength="200" autocomplete="'+(reg?'new':'current')+'-password"')+(reg?input('again','再次輸入密碼','','password','required maxlength="200" autocomplete="new-password"'):'')+submit(reg?'建立雲端店舖':'登入並同步')+btn(reg?'login':'register',reg?'已有帳號？登入':'首次使用？建立店舖')+btn('restore','匯入舊版加密備份','ghost small'),async f=>{
check(crypto.subtle&&window.indexedDB&&location.protocol==='https:','請使用 HTTPS 網站或安全瀏覽器')
let user=f.user.trim().toLowerCase();check(/^[a-z0-9_.-]{3,40}$/.test(user),'帳號格式不符')
if(reg){check(f.pw.length>=10,'密碼至少 10 個字元');check(f.pw===f.again,'兩次密碼不相同')
let data=blank(clean(f.name)),salt=b64(random(16)),key=await keyFor(f.pw,salt),file=await seal(data,key,salt,user)
let r=await cloud('/api/register','POST',{user,password:f.pw,email:f.email.trim(),invite:f.invite.trim(),file});await enter(file,key,data,{revision:r.revision,entitlement:r.entitlement})
}else{let r=await cloud('/api/login','POST',{user,password:f.pw}),opened=await decrypt(r.file,f.pw);await enter(r.file,opened.key,opened.data,{revision:r.revision,entitlement:r.entitlement})}
})}
function restore(){modal('匯入舊版店舖至雲端','<p class="info">選擇舊版 Tallymint 加密備份，解密後上傳至新雲端帳號。舊裝置資料不會自動刪除，請完成後只使用雲端帳號接單。</p><label>舊版加密備份 JSON<input type="file" required name="file" accept=".json"></label>'+input('pw','舊版密碼','','password','required maxlength="200"')+input('user','新的雲端帳號')+input('email','聯絡電郵（選填）','','email','maxlength="254"')+input('invite','試用邀請碼','','text','required maxlength="100"')+submit('匯入並建立雲端帳號'),async f=>{
check(f.file.size<100000000,'備份檔案過大');let old=JSON.parse(await f.file.text()),opened=await decrypt(old,f.pw),user=f.user.trim().toLowerCase()
check(/^[a-z0-9_.-]{3,40}$/.test(user),'帳號格式不符');let file=await seal(opened.data,opened.key,old.salt,user)
let r=await cloud('/api/register','POST',{user,password:f.pw,email:f.email.trim(),invite:f.invite.trim(),file});await enter(file,opened.key,opened.data,{revision:r.revision,entitlement:r.entitlement})
})}
const labels=['貨品','訂單','收支','報表','店舖'],states={hold:'待付款',paid:'待出貨',sent:'已交付',expired:'已逾期',cancelled:'已取消',refunded:'已退款'}
function render(){
$('aside').innerHTML=brand+'<nav>'+labels.map((v,j)=>btn('tab:'+j,icon(['box','orders','cash','chart','shop'][j])+v,tab===j?'active':'')).join('')+'</nav><div class="asideEnd">'+pill(session?(pro?pro.plan.toUpperCase()+' 方案':'雲端試用'):'互動示範')+sub(session?'中央資料庫 · 多裝置同步':'示範內容不會保存')+btn(session?'backup':'register',session?'下載備份':'建立我的店舖','small')+'</div>'
$('header').innerHTML=brand+row('<div class="avatar">'+esc(Array.from(d.name)[0])+'</div><div class="who wrap"><b>'+esc(d.name)+'</b><br>'+sub(session?esc(session.user)+' · 雲端同步':'示範店舖 · 虛構資料')+'</div>','desk')+row(pill(session?(pro?pro.plan.toUpperCase():'雲端試用 '+d.serial+'/30'):'示範模式')+btn(session?'out':'login',icon('settings')+(session?'登出':'登入'),'small'))
$('main').innerHTML=[catalog,orders,money,report,settings][tab]()
if(tab===0){showTiles();$('#find').oninput=e=>{q=e.target.value;showTiles()}}
if(tab===1){$('#orderFind').oninput=e=>showOrders(e.target.value);showOrders('')}
if(tab===2||tab===3)$('#period').onchange=e=>{period=e.target.value||day().slice(0,7);render()}}
function title(t,desc,actions=''){return line('<div><h1>'+t+'</h1>'+(desc?'<p class="muted">'+desc+'</p>':'')+'</div>'+actions,'title')}
function stats(list){return '<div class="stats">'+list.map(([i,l,v,a],j)=>btn(a,'<span class="glyph" style="background:'+['#edeaff','#ffefdc','#e0f4ed','#fbe5e9'][j]+';color:'+['#6851d4','#b06723','#198066','#b64960'][j]+'">'+icon(i)+'</span><div>'+sub(l)+'<b>'+v+'</b></div>','stat')).join('')+'</div>'}
const sum=(a,fn)=>a.reduce((v,x)=>v+fn(x),0),cartList=()=>Object.entries(cart).map(([k,n])=>({...d.items.find(x=>x.id===k),qty:n})),cartTotal=()=>sum(cartList(),i=>i.qty*i.price)
function catalog(){return title('貨品庫存','',row(btn('scan',icon('scan'),'small','aria-label="掃描條碼"')+btn('new',icon('plus')+'新增貨品','primary small')))+stats([['box','可售件數',sum(d.items,x=>free(d,x)),'filter:all'],['clock','待付款',d.orders.filter(x=>x.state==='hold').length,'stage:hold'],['van','待出貨',d.orders.filter(x=>x.state==='paid').length,'stage:paid'],['warn','低庫存款式',d.items.filter(i=>free(d,i)<=i.low).length,'filter:low']])+
'<div class="catalogue"><div class="stack"><div class="search">'+icon('search')+'<input id="find" type="search" placeholder="搜尋貨品、款式、供應商或 SKU" value="'+esc(q)+'"></div><div class="filters">'+[['all','全部款式'],['low','低庫存'],['sold','已售罄'],['held','有留貨']].map(([k,l])=>btn('filter:'+k,l,'small '+(filter===k?'active':''))).join('')+'</div><div id="tiles" class="tiles"></div></div><div class="basket">'+panel(basket(),'stack')+'</div></div>'+btn('basket',icon('logo')+'本張訂單 · '+sum(cartList(),x=>x.qty)+' 件　'+dollars(cartTotal()),'mobile primary')}
function showTiles(){let groups=new Map();for(let i of d.items){let n=free(d,i);if(filter==='low'&&n>i.low||filter==='sold'&&n>0||filter==='held'&&!held(d,i.id)||![i.name,i.sku,i.color,i.size,i.supplier].join(' ').toLowerCase().includes(q.toLowerCase()))continue;if(!groups.has(i.name))groups.set(i.name,[]);groups.get(i.name).push(i)}
$('#tiles').innerHTML=[...groups].map(([name,arr])=>{let i=arr.find(x=>selected[name]===x.id)||arr[0],n=free(d,i)
return '<article class="tile">'+btn('detail:'+i.id,img(i)+pill(n?'可售 '+n:'已售罄',n<=i.low?'amber':''),'photo','aria-label="查看 '+esc(name)+'"')+'<div class="tilebody">'+line('<h3 class="grow" title="'+esc(name)+'">'+esc(name)+'</h3>'+btn('edit:'+i.id,icon('edit'),'ghost qty','aria-label="修改款式"'))+sub(esc(i.color)+' · '+esc(i.size))+'<div class="choices">'+arr.slice(0,4).map(x=>btn('choose:'+x.id,img(x),'choice '+(i===x?'active':''),'aria-label="'+esc(x.color+' '+x.size)+'"')).join('')+(arr.length>4?btn('detail:'+i.id,'+'+(arr.length-4),'small'):'')+'</div>'+line('<b class="amount">'+dollars(i.price)+'</b>'+btn('plus:'+i.id,icon('plus'),'plus',(n<=(cart[i.id]||0)?'disabled ':'')+'aria-label="加入訂單"'))+'</div></article>'}).join('')||'<div style="grid-column:1/-1">'+panel(empty(d.items.length?'找不到符合條件的貨品。':'新增一件貨品，或到「店舖」匯入 CSV。')+btn('new','新增貨品','wide primary'))+'</div>'}
function detail(i){let a=d.items.filter(x=>x.name===i.name)
modal('選擇款式','<div class="hero">'+img(i)+'</div>'+line('<h2 class="wrap">'+esc(i.name)+'</h2><b class="amount">'+dollars(i.price)+'</b>')+sub(esc(i.sku)+' · '+esc(i.supplier||'未填供應商'))+'<div class="stack">'+a.map(x=>btn('detail:'+x.id,thumb(x)+grow(esc(x.color)+' · '+esc(x.size))+'可售 '+free(d,x),'wide '+(x===i?'active':''))).join('')+'</div>'+line('現貨 '+i.stock+'　已預留 '+held(d,i.id)+'　可售 '+free(d,i))+pair(btn('edit:'+i.id,'修改／補貨')+btn('variant:'+i.id,'新增同款色碼'))+btn('plus:'+i.id,'加入訂單','primary',free(d,i)<=(cart[i.id]||0)?'disabled':'')+btn('pre:'+i.id,'登記到貨候補'))}
function basket(){let ls=cartList();return line('<h3>本張訂單</h3>'+pill(sum(ls,l=>l.qty)+' 件'))+(ls.length?ls.map(i=>row(thumb(i)+grow('<b>'+esc(i.name)+'</b><br>'+sub(esc(i.color+' · '+i.size)+' · '+dollars(i.price)))+line(btn('minus:'+i.id,'−','qty')+'<b>'+i.qty+'</b>'+btn('plus:'+i.id,'+','qty',i.qty>=free(d,i)?'disabled':'')),'pad')).join(''):empty('點選貨品相片揀款，<br>按 ＋ 加入訂單。'))+line('貨品小計<b class="amount">'+dollars(cartTotal())+'</b>')+btn('checkout','建立留貨單','primary wide',ls.length?'':'disabled')+sub('確認留貨後才扣減可售數量。')+(ls.length?btn('clear','清空本單','ghost small'):'')}

async function resize(file){check(file&&/^image\/(png|jpeg|webp)$/.test(file.type)&&file.size<=12e6,'請用 12 MB 內的 JPG、PNG 或 WebP');let bmp=await createImageBitmap(file),scale=Math.min(1,560/Math.max(bmp.width,bmp.height)),can=document.createElement('canvas');can.width=Math.max(1,Math.round(bmp.width*scale));can.height=Math.max(1,Math.round(bmp.height*scale));let g=can.getContext('2d');g.fillStyle='white';g.fillRect(0,0,can.width,can.height);g.drawImage(bmp,0,0,can.width,can.height);bmp.close();return can.toDataURL('image/jpeg',.72)}
function edit(i,variant=false){
let x=i?structuredClone(i):{id:uid(),name:'',sku:'',color:'',size:'均碼',stock:0,low:3,cost:0,price:0,img:''};if(variant){x.id=uid();x.sku='';x.stock=0;x.color='';x.img='';delete x.art}
let promise=Promise.resolve()
modal(!i?'新增貨品':variant?'新增同款色碼':'修改款式及補貨',row('<div id="preview">'+img(x)+'</div>'+grow('<label>此色碼的相片<input type="file" id="photo" accept="image/jpeg,image/webp,image/png"></label>'+btn('removeImage','移除圖片','small ghost')))+input('name','商品名稱 · 同名歸入同一組',x.name)+pair(input('color','顏色／款式',x.color)+input('size','尺碼／規格',x.size))+input('sku','SKU／條碼',x.sku)+pair(price('price','售價 HK$',x.price/100||'')+price('cost','每件成本 HK$',x.cost/100))+pair(input('stock','盤點後現貨總數',x.stock,'number','required min="0" max="999999"')+input('low','低庫存提示線',x.low,'number','required min="0" max="999999"'))+input('supplier','供應商（選填）',x.supplier,'text','maxlength="80"')+submit('儲存款式'),async f=>{
await promise;let stock=integer(f.stock);check(stock>=held(d,x.id)+(cart[x.id]||0),'請先移除本張訂單內超額的貨品')
await update(n=>upsert(n,{...x,sku:f.sku,name:f.name,color:f.color,size:f.size,price:cents(f.price),cost:cents(f.cost,true),stock,low:integer(f.low),supplier:f.supplier.trim()},pro),'款式已儲存');q='';filter='all';selected[f.name.trim()]=x.id;render()})
$('#photo').onchange=e=>{let file=e.target.files[0];if(!file)return;promise=resize(file).then(s=>{x.img=s;delete x.art;$('#preview').innerHTML=img(x);$('#error').textContent=''});promise.catch(fail)}
$('[data-do=removeImage]').onclick=()=>{x.img='';delete x.art;$('#photo').value='';$('#preview').innerHTML=img(x);promise=Promise.resolve()}}
function methodList(){return ['現金',...d.methods.map(m=>m.type+' · '+m.label),'其他']}
function checkout(){
modal('建立留貨單',cartList().map(i=>row(thumb(i)+grow(esc(i.name)+' × '+i.qty+'<br>'+sub(esc(i.color+' · '+i.size)))+dollars(i.qty*i.price))).join('')+input('customer','IG 帳號或客人代號')+pair(select('ship','交收方式',['自取','順豐送貨','順豐自提點','順豐智能櫃','香港郵政','其他速遞'])+input('hours','留貨時數',24,'number','required min="1" max="720"'))+'<div class="stack" id="delivery" hidden>'+pair(input('receiver','收件人')+input('tel','聯絡電話','','tel'))+input('where','地址／取件點編號','','text','required maxlength="240"')+sub('只收集寄件所需資料。交付後可清除。')+'</div>'+pair(select('method','預計收款方式',methodList())+price('fee','向客人收取運費',0))+'<b id="due" class="amount"></b>'+submit('確認留貨'),async f=>{let o=await update(n=>place(n,cart,f,pro),'已建立訂單');cart={};stage='all';tab=1;render();orderView(o)})
let toggle=()=>{let off=$('[name=ship]').value==='自取';$('#delivery').hidden=off;$$('#delivery input').forEach(x=>x.disabled=off)}
toggle();$('[name=ship]').onchange=toggle;let total=()=>$('#due').textContent='合計 '+dollars(cartTotal()+Math.round((Number($('[name=fee]').value)||0)*100));total();$('[name=fee]').oninput=total}
const orderLines=o=>o.lines.map(x=>esc(x.name+' · '+x.color+' '+x.size+' × '+x.qty)).join('<br>')
function orders(){return title('訂單管理','',row(btn('prelist','到貨候補 '+d.pre.length,'small')+btn('tab:0',icon('plus')+'揀貨開單','primary small')))+'<div class="stack"><input id="orderFind" placeholder="搜尋訂單、IG 帳號、商品或追蹤編號"><div class="filters">'+Object.entries({all:'全部',...states}).map(([k,v])=>btn('stage:'+k,v,stage===k?'active':'')).join('')+'</div><div id="orders" class="stack"></div></div>'}
function showOrders(s){$('#orders').innerHTML=d.orders.filter(o=>(stage==='all'||stage===o.state)&&[o.id,o.tracking,o.customer,...o.lines.flatMap(i=>[i.name,i.sku])].join(' ').toLowerCase().includes(s.toLowerCase())).map(o=>panel(line(grow('<b>'+esc(o.customer)+'</b>　'+sub(o.id+' · '+day(o.at)))+pill(states[o.state],o.state==='hold'?'amber':'green'))+line(grow(orderLines(o)+'<br>'+sub(esc(o.ship)+(o.state==='hold'?' · '+dt(o.until)+' 前付款':'')))+'<b>'+dollars(o.total)+'</b>'+btn('order:'+o.id,'查看訂單','small'),'pad'))).join('')||panel(empty('未有符合條件的訂單'))}
const dt=t=>new Date(t+28800000).toISOString().slice(0,16).replace('T',' ')
function orderView(o){let a=o.address
modal(o.id+' · '+states[o.state],'<h3 class="wrap">'+esc(o.customer)+'</h3>'+sub('建立於 '+dt(o.at)+' HKT')+'<div>'+orderLines(o)+'</div>'+line('運費 '+dollars(o.fee)+'<b class="amount">'+dollars(o.total)+'</b>')+'<div class="info wrap">'+esc(o.ship)+(a?'<br>'+esc(a.name+' · '+a.tel)+'<br>'+esc(a.where):'')+(o.tracking?'<br>'+esc(o.tracking):'')+'<br>'+esc(o.method)+'</div>'+(o.state==='hold'?sub('留貨至 '+dt(o.until)+' HKT')+btn('pay:'+o.id,'登記已收款','primary')+btn('cancel:'+o.id,'取消留貨','warn'):'')+(o.state==='paid'?btn('send:'+o.id,o.ship==='自取'?'確認已交收':'登記出貨','primary'):'')+(['hold','paid','sent'].includes(o.state)?btn('dm:'+o.id,'預覽 IG 訊息'):'')+(['paid','sent'].includes(o.state)?btn('refund:'+o.id,'記錄全額退款','warn'):'')+(!pending(o)&&o.customer!=='已刪除'?btn('erase:'+o.id,'清除客戶及寄件資料','small ghost'):''))
}
function action(o,a){
let opts=methodList();if(!opts.includes(o.method))opts.push(o.method)
let copyMap={cancel:['取消留貨','可售數量將恢復。'],erase:['清除客戶資料','本機訂單的客戶代號、地址、電話及運單號將永久刪除。舊備份需分開處理。'],pay:['確認已到賬',select('value','實際收款方式',opts,o.method)+'<p>請先核對商戶帳戶實際到賬。此操作只記錄收入，不會扣款。</p>'],refund:['確認已退款','<p>請先完成實際退款。此處只記錄全額支出。</p>'+(o.state==='sent'?select('value','已退回且可重新出售？',['不回補','回補庫存']):'預留貨品將自動釋放。')],send:['確認已交付',o.ship==='自取'?'已交收並扣減現貨。':input('value','物流追蹤編號')]}
let [title,explain]=copyMap[a];modal(title,'<h3>'+o.id+'　'+dollars(o.total)+'</h3>'+explain+submit('確認'),f=>update(n=>transition(n,o.id,a,f.value==='回補庫存'?'yes':f.value)))}
function dm(o){let m=d.methods.find(m=>m.type+' · '+m.label===o.method)
let s=d.name+' ｜ '+o.id+'\n'+o.lines.map(l=>l.name+' '+l.color+' '+l.size+' × '+l.qty).join('\n')+'\n運費 '+dollars(o.fee)+'，合計 '+dollars(o.total)+'\n'+(o.state==='hold'?'請於 '+dt(o.until)+' 香港時間前付款。\n'+(m?m.type+' '+m.holder+' '+m.ref:o.method):o.state==='paid'?'已確認收款，稍後安排交收。':'已完成交收。'+(o.tracking?o.ship+' '+o.tracking:''))+'\n多謝支持！'
modal('覆核後複製','<textarea rows="9" name="msg">'+esc(s)+'</textarea>'+sub('訊息或含完整收款號碼。請核對收件人與帳號，再自行貼上。')+submit('複製訊息'),f=>copy(f.msg))}
function month(){return '<input id="period" style="width:165px;margin:0" type="month" value="'+period+'" aria-label="月份">'}
const monthFlows=()=>d.money.filter(m=>m.date.startsWith(period))
function money(){let all=monthFlows(),inc=sum(all.filter(m=>m.amount>0),m=>m.amount),exp=inc-sum(all,m=>m.amount)
return title('收支帳簿','',btn('manual',icon('plus')+'記一筆','primary'))+'<div class="stack">'+line(month()+btn('cashcsv','匯出本月 CSV','small'))+panel('<div class="triple">'+[['流入',inc],['流出',exp],['淨現金流',inc-exp]].map(([k,v])=>'<div>'+sub(k)+'<h3 class="wrap">'+dollars(v)+'</h3></div>').join('')+'</div>')+sub('包含訂單自動記帳及手動收支。請勿重複登記訂單。更正錯帳請新增相反金額並註明原因。')+panel(all.sort((a,b)=>b.date.localeCompare(a.date)).map(m=>line(grow('<b>'+esc(m.note)+'</b><br>'+sub(esc([m.date,m.method,m.order||'手動'].join(' · '))))+'<b class="'+(m.amount>0?'good':'warn')+'">'+(m.amount>0?'+':'−')+dollars(Math.abs(m.amount))+'</b>','pad')).join('')||empty('本月沒有收支'))+'</div>'}
function manual(){modal('新增手動收支',pair(select('side','類別',['支出','收入'])+price('amount','金額 HK$'))+input('note','用途／原因（可自訂）')+pair(input('date','交易日期',day(),'date','required max="'+day()+'"')+select('method','帳戶',methodList()))+sub('只影響收支帳簿，不移動資金或改動現貨。')+submit('確認記帳'),f=>update(n=>{check(f.date<=day());n.money.unshift({id:uid(),date:f.date,at:Date.now(),note:clean(f.note),amount:cents(f.amount)*(f.side==='支出'?-1:1),method:f.method,methodId:methodId(n,f.method)});period=f.date.slice(0,7)}))}
function report(){let sales=d.orders.filter(o=>['paid','sent'].includes(o.state)&&d.money.some(m=>m.order===o.id&&m.amount>0&&m.date.startsWith(period))),rev=sum(sales,x=>x.total-x.fee),cost=sum(sales,x=>sum(x.lines,y=>y.qty*y.cost)),a=new Map(),m=new Map()
sales.flatMap(o=>o.lines).forEach(i=>a.set(i.sku,(a.get(i.sku)||0)+i.qty));monthFlows().forEach(i=>m.set(i.method,(m.get(i.method)||0)+i.amount))
return title('營運報表','',month())+'<div class="stack">'+panel(line('已收款貨品銷售額<b>'+dollars(rev)+'</b>','pad')+line('貨品成本<b>'+dollars(cost)+'</b>','pad')+line('貨品毛利<b class="amount">'+dollars(rev-cost)+'</b>','pad')+sub('按收款月份統計，排除已退款訂單、運費及手動收支。舊單沿用原價及成本。退款會重算原月毛利，現金流則按實際退款月份入帳。'))+'<div class="split">'+panel('<h3>銷售件數</h3>'+([...a].sort((x,y)=>y[1]-x[1]).slice(0,10).map(([k,v])=>line(esc(k)+'<b>'+v+' 件</b>','pad')).join('')||empty('未有已付款訂單')))+panel('<h3>各帳戶淨流量</h3>'+([...m].map(([k,v])=>line(esc(k)+'<b>'+dollars(v)+'</b>','pad')).join('')||empty('未有收支')) )+'</div>'+panel(line('目前現貨成本<b>'+dollars(sum(d.items,i=>i.stock*i.cost))+'</b>')+sub('按現有數量及最新成本估算，包含已付款未出貨。')+'<h3 style="margin-top:20px">近期庫存變動</h3>'+d.moves.slice(0,15).map(m=>line(grow(esc(m.sku)+'<br>'+sub(dt(m.at)+' · '+esc(m.reason)))+'<b>'+(m.delta>0?'+':'')+m.delta+'　餘 '+m.after+'</b>','pad')).join(''))+'</div>'}
function settings(){return title('店舖設定','',btn(session?'out':'login',session?'登出':'登入','small'))+'<div class="split"><div class="stack">'+panel(line('<h2 class="wrap">'+esc(d.name)+'</h2>'+btn('rename','改名','small'))+sub(session?'雲端店舖帳號 '+esc(session.user):'示範資料會在重新載入後清空。')+(!session?btn('register','建立雲端店舖','primary wide'):''),'stack')+panel(line('<h3>收款方式</h3>'+btn('method','新增','small primary'))+sub('只填可分享的收款資料。禁止輸入網銀登入資料、密碼、卡片安全碼或驗證碼。此處沒有銀行連線。')+d.methods.map(m=>line(grow('<b>'+esc(m.type+' · '+m.label)+'</b><br>'+sub('•••• '+esc(m.ref.slice(-4))))+btn('method:'+m.id,'修改','small')+btn('delmethod:'+m.id,'刪除','small warn'),'pad')).join(''),'stack')+panel((session?btn('billing','訂閱／管理方案','wide primary'):'')+'<h3>授權及用量</h3>'+pill(pro?pro.plan.toUpperCase()+' · '+dt(pro.until)+' 到期':session?'試用版':'示範版')+sub('款式 '+d.items.length+' / '+(pro?.limits?.items||30)+'　累計開單 '+d.serial+' / '+(pro?.limits?.orders===-1?'不限':30))+(session?'<div>店舖編號　<b class="barcode">'+d.id+'</b></div>'+row(btn('copyid','複製編號','small')+btn('billing','訂閱及授權','small primary'))+sub('每個色碼計一款。試用額度包括已取消的單。超額或到期仍可處理舊單和匯出。'):'請先建立本機店舖。'),'stack')+'</div><div class="stack">'+panel('<h3>資料匯入及匯出</h3>'+sub('CSV 為未加密檔案。商品匯入按 SKU 更新數量及價格。訂單匯出不含收件人資料。')+pair(btn('template','商品範本')+btn('import','匯入商品'))+pair(btn('stockcsv','商品 CSV')+btn('ordercsv','訂單 CSV'))+pair(btn('movecsv','庫存流水')+btn('allcsv','所有收支'))+(session?btn('backup','下載加密備份','primary'):'')+(session?btn('pending','下載衝突草稿','small ghost'):'')+btn('restore','還原到新帳號')+sub('加密備份保留圖片、客戶資料及收款設定。請分開保存密碼，切勿分享備份。'),'stack')+panel('<h3>雲端同步與私隱</h3><p>所有已登入裝置共用同一份雲端店舖資料。商品圖片存放於私有雲端物件儲存，瀏覽器會快取已瀏覽圖片。請使用 HTTPS，並定期下載加密備份。</p>'+sub('只在獲授權時記錄寄件資料。訂單完成後，可在單內清除客戶資料。閒置 15 分鐘會自動登出。')+(!session?btn('reset','重設示範店舖'):'') ,'stack')+'</div></div>'}
function method(x){
modal('商戶收款資料',select('type','收款渠道',['銀行轉帳','轉數快 FPS','AlipayHK','支付寶','PayMe','微信支付','八達通','其他'],x?.type)+input('label','識別名稱（例：滙豐港元）',x?.label)+input('holder','收款人／商戶名稱',x?.holder)+input('ref','可公開的收款號碼或付款連結',x?.ref,'text','required maxlength="200" autocomplete="off"')+sub('用於客人付款訊息。只輸入對外收款資料。更改帳戶後，未付款訂單請重新核對。')+submit('儲存收款資料'),f=>update(n=>{
let m={id:x?.id||uid(),label:clean(f.label,36),type:f.type,holder:clean(f.holder),ref:clean(f.ref,200)}
check(!n.methods.some(a=>a.id!==m.id&&a.label===m.label&&a.type===m.type),'名稱重複')
if(x){for(let o of n.orders)if(o.state==='hold'&&o.method===x.type+' · '+x.label)o.method=m.type+' · '+m.label}n.methods=[...n.methods.filter(a=>a.id!==m.id),m]}))}

function stopScan(){if(videoStream){videoStream.getTracks().forEach(t=>t.stop());videoStream=null}}
async function scan(){
modal('搜尋條碼',input('sku','輸入 SKU、掃描器或條碼')+submit('搜尋')+('BarcodeDetector'in window?btn('camera','用相機掃描')+'<video playsinline muted class="wide"></video>':sub('此瀏覽器未支援相機條碼辨識，可手動輸入或用 USB 掃描器。')),f=>{q=f.sku;filter='all';closeBox();render()});$('[name=sku]').focus()}
async function camera(){let el=$('video'),detector=new BarcodeDetector();stopScan();let stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}})
if(!$('dialog').open||!el.isConnected){stream.getTracks().forEach(t=>t.stop());return}
videoStream=stream;el.srcObject=stream;await el.play()
while(stream===videoStream){let a=await detector.detect(el);if(a.length&&videoStream===stream){$('[name=sku]').value=a[0].rawValue;stopScan();break}await new Promise(r=>setTimeout(r,220))}}
function importItems(){modal('匯入商品 CSV','<p>相同 SKU 的資料及現貨總數會更新，原相片保留。請先下載備份。</p><label>UTF-8 CSV<input type="file" name="file" required accept=".csv"></label>'+submit('檢查檔案'),async f=>{check(f.file.size<2e6,'檔案過大');let text=await f.file.text(),temp=structuredClone(d),count=loadCSV(temp,text,pro)
check(!Object.keys(cart).length,'請先處理本張訂單');modal('確認匯入','<p>共 '+count+' 款。新增 '+(temp.items.length-d.items.length)+' 款，更新 '+(count-temp.items.length+d.items.length)+' 款。匯入後共有 '+temp.items.length+' 款。</p>'+submit('確認套用'),()=>update(n=>loadCSV(n,text,pro)))})}
function csvOut(k){let r
if(k==='template'||k==='stockcsv')r=[header,...(k==='template'?[['TS-01','棉質上衣','白','M',168,67,10,2]]:d.items.map(i=>[i.sku,i.name,i.color,i.size,i.price/100,i.cost/100,i.stock,i.low]))]
if(k==='ordercsv')r=[['訂單','建立 HKT','狀態','SKU','款式','數量','原單價','原成本','行小計','運費（首行）','交收'],...d.orders.flatMap(o=>o.lines.map((i,j)=>[o.id,dt(o.at),states[o.state],i.sku,i.name+' '+i.color+' '+i.size,i.qty,i.price/100,i.cost/100,i.price*i.qty/100,j?0:o.fee/100,o.ship]))]
if(k==='allcsv'||k==='cashcsv')r=[['日期','訂單','金額 HKD','用途','方式','流水號'],...(k==='cashcsv'?monthFlows():d.money).map(m=>[m.date,m.order||'',m.amount/100,m.note,m.method,m.id])]
if(k==='movecsv')r=[['日期 HKT','SKU','增減','結餘','原因'],...d.moves.map(m=>[dt(m.at),m.sku,m.delta,m.after,m.reason])]
download(k+'-'+day()+'.csv',csv(r),'text/csv')}
async function signout(){if(busy){timer=setTimeout(signout,5000);return}let user=session?.user;try{await cloud('/api/logout','POST',{})}catch{}if(user){try{await clearImageCache(user)}catch(e){toast('本機圖片快取未能完全清除')}}session=null;pro=null;d=demoShop();reset();auth()}
async function dispatch(id,b){
let [a,k]=id.split(':'),i=d.items.find(x=>x.id===k),o=d.orders.find(x=>x.id===k),m=d.methods.find(x=>x.id===k)
if(a==='close')return closeBox()
if(a==='login'||a==='register')return auth(a)
if(a==='out')return signout()
if(a==='restore')return restore()
if(a==='backup'&&session){let latest=await cloud('/api/shop');return download('TM-'+d.id+'-'+day()+'.json',JSON.stringify(latest.file),'application/json')}
if(a==='pending'&&session){let file=await readPending(session.user);check(file,'沒有待處理的草稿');return download('TM-'+d.id+'-conflict-'+day()+'.json',JSON.stringify(file),'application/json')}
if(a==='refresh'&&session){let latest=await cloud('/api/shop'),data=await openSealed(latest.file,session.key);d=data;session.iv=latest.file.iv;session.revision=latest.revision;await cacheUser(latest.file,latest.revision);await clearPending(session.user);closeBox();render();return toast('已載入最新雲端資料')}
if(a==='billing'&&session){return modal('選擇訂閱方案','<p class="info">付款由 Stripe 安全處理。實際方案及價格以付款頁顯示為準。</p>'+['starter','pro','business'].map(p=>btn('buy:'+p,p==='starter'?'Starter 方案':p==='pro'?'Pro 方案':'Business 方案','wide')).join('')+btn('portal','管理現有訂閱','ghost small'))}
if(a==='buy'&&session){let r=await cloud('/api/billing/checkout','POST',{plan:k});location.href=r.url;return}
if(a==='portal'&&session){let r=await cloud('/api/billing/portal','POST',{});location.href=r.url;return}
if(a==='reset'){d=demoShop();return reset()}
if(a==='rename')return modal('店舖名稱',input('name','店名',d.name)+submit('儲存'),f=>update(n=>{n.name=clean(f.name)}))
if(a==='activate'&&session)return modal('啟用 Pro','<label>授權碼<textarea name="token" rows="5" required></textarea></label>'+submit('驗證並啟用'),async f=>{let v=await license(f.token,d.id);check(v,'授權碼無效、已過期或屬於其他店舖。');check(!pro||v.until>=pro.until,'現有授權更長');await update(n=>n.lic=f.token.trim());pro=v;render()})
if(a==='copyid')return copy(d.id)
if(a==='import')return importItems()
if(a.endsWith('csv')||a==='template')return csvOut(a)
if(a==='method'){if(!session)return modal('請使用本機帳號','示範區請勿填寫真實收款資料。'+btn('register','建立店舖','primary')+btn('login','登入'));return method(m)}
if(a==='delmethod'){check(!d.orders.some(o=>o.state==='hold'&&o.method===m.type+' · '+m.label),'仍有待付款單使用此帳戶');return modal('刪除收款資料','舊帳簿仍會保留收款方式名稱。'+submit('確認刪除'),()=>update(n=>n.methods=n.methods.filter(x=>x.id!==k)))}
if(a==='manual')return manual()
if(a==='pre')return modal('到貨候補',row(thumb(i)+grow(esc(i.name+' · '+i.color+' '+i.size)))+input('customer','IG 帳號或客人代號')+input('qty','數量',1,'number','required min="1" max="9999"')+input('batch','批次或預計到貨日')+sub('候補未佔用現貨。到貨後可轉為 24 小時自取留貨單，按當時售價計。')+submit('登記候補'),f=>update(n=>n.pre.push({id:uid(),item:i.id,customer:clean(f.customer),qty:integer(f.qty,1,9999),batch:clean(f.batch)})))
if(a==='prelist')return modal('到貨候補',sub('先在貨品頁更新實際入庫數，再按批次分配給客人。')+(d.pre.map(p=>{let t=d.items.find(v=>v.id===p.item);return panel(row(thumb(t)+grow(esc(t.name+' '+t.color+' '+t.size+' × '+p.qty)))+esc(p.customer+' · '+p.batch)+sub('可售 '+free(d,t)) +row(btn('allocate:'+p.id,'轉自取留貨','primary small',free(d,t)<p.qty?'disabled':'')+btn('drop:'+p.id,'移除','small')),'stack')}).join('')||empty('點選貨品相片，再選「登記到貨候補」。')))
if(a==='drop')return modal('移除候補紀錄',submit('確認移除'),()=>update(n=>n.pre=n.pre.filter(p=>p.id!==k)))
if(a==='allocate'){check(!Object.keys(cart).length,'請先處理本張訂單');let x=await update(n=>{let order=allocate(n,k,pro);n.pre=n.pre.filter(p=>p.id!==k);return order});orderView(x);return}
if(a==='tab'){tab=+k;render();window.scrollTo(0,0);return}
if(a==='stage'){stage=k;tab=1;return render()}
if(a==='filter'){filter=k;q='';return render()}
if(a==='new'||a==='edit'||a==='variant')return edit(i,a==='variant')
if(a==='scan')return scan()
if(a==='camera')return camera()
if(a==='choose'||a==='detail'){selected[i.name]=i.id;showTiles();if(a==='detail')detail(i);return}
if(a==='plus'||a==='minus'||a==='clear'){
let box=$('dialog').open&&$('dialog h2').textContent==='本張訂單',sy=scrollY
if(a==='clear')cart={}
else{let qty=(cart[k]||0)+(a==='plus'?1:-1);check(qty<=Math.min(free(d,i),9999),'庫存不足');if(qty>0)cart[k]=qty;else delete cart[k]}
if(box)modal('本張訂單',basket());else closeBox();render();scrollTo(0,sy);if(a==='plus'&&!box)toast(i.name+' · '+i.color+' 已加入');return}
if(a==='basket')return modal('本張訂單',basket())
if(a==='checkout')return checkout()
if(a==='order')return orderView(o)
if(a==='dm')return dm(o)
if(['pay','cancel','refund','send','erase'].includes(a))return action(o,a)}
document.addEventListener('click',async e=>{let b=e.target.closest('[data-do]');if(!b||b.disabled||busy)return
try{if(d.orders.some(o=>o.state==='hold'&&o.until<=Date.now()))await update(()=>{},'已解除逾期留貨',false);await dispatch(b.dataset.do,b)}catch(err){fail(err)}})
$('dialog').onclose=()=>{if(!$('dialog').open)stopScan()}
function activity(){clearTimeout(timer);if(session)timer=setTimeout(signout,900000)}
for(let t of ['keydown','pointerdown','input'])document.addEventListener(t,activity)
setInterval(async()=>{if(busy)return;try{if(d.orders.some(o=>o.state==='hold'&&o.until<=Date.now()))await update(()=>{},'已解除逾期留貨',false)
if(session&&!$('dialog').open&&!Object.keys(cart).length){let latest=await cloud('/api/shop');if(latest.revision>session.revision){let remote=await openSealed(latest.file,session.key);d=remote;session.revision=latest.revision;session.iv=latest.file.iv;await cacheUser(latest.file,latest.revision);render();toast('已同步其他裝置的最新更新')}}
if(pro&&pro.until<=Date.now()){pro=null;render()}}catch(e){fail(e)}},30000)
if(location.protocol!=='file:'&&'serviceWorker'in navigator)navigator.serviceWorker.register('./sw.js').catch(()=>toast('離線快取未啟用'))
if(typeof MutationObserver!=='undefined'){const imageObserver=new MutationObserver(records=>{for(let m of records)for(let n of m.addedNodes)if(n.nodeType===1)hydrateImages(n)});imageObserver.observe(document.body,{childList:true,subtree:true})}
render()

