const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)],esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
const paths={gear:'M9 2h6l1 3 3 1 3 5-2 3 1 3-4 4-3-1-3 2-5-2v-3l-4-2V9l4-2V4ZM16 12a4 4 0 1 0-8 0 4 4 0 1 0 8 0',more:'M4 12h.5M12 12h.5M20 12h.5',logo:'M4 7H20L22 22H2Z M8 10V6a4 4 0 0 1 8 0V10 M9 15l2 2 4-4',box:'M3 6 12 2 21 6V18L12 22 3 18Z M3 6 12 11 21 6 M12 11V22 M7 4 16 9',orders:'M5 3H19V22L15 20 12 22 8 20 5 22Z M9 8H15 M9 12H15 M9 16H12',cash:'M20 8V5H3V20H21V8H3 M21 12H15V16H21',chart:'M4 3V21H22 M9 17V12 M14 17V6 M19 17V10',shop:'M3 10 5 3H19L21 10Q19 15 15 10Q12 15 9 10Q6 15 3 10 M5 13V21H19V13 M10 21V16H14V21',settings:'M12 2A10 10 0 1 0 12 22A10 10 0 1 0 12 2 M12 6A3 3 0 1 0 12 12A3 3 0 1 0 12 6 M5 19Q12 9 19 19',plus:'M12 4V20M4 12H20',search:'M10 3A7 7 0 1 0 10 17A7 7 0 1 0 10 3 M15 15L21 21',clock:'M12 2A10 10 0 1 0 12 22A10 10 0 1 0 12 2 M12 6V12L16 14',van:'M2 17V5H15V17H8 M15 10H19L22 14V17H21 M17 17H15 M4 17A2 2 0 1 0 8 17A2 2 0 1 0 4 17 M17 17A2 2 0 1 0 21 17A2 2 0 1 0 17 17',warn:'M12 3 22 21H2Z M12 10V14M12 17V17.3',scan:'M3 8V3H8M16 3H21V8M3 16V21H8M21 16V21H16M7 8V16M12 8V16M16 8V16',edit:'M4 16 17 3 21 7 8 20 3 21Z M14 6 18 10',copy:'M9 9H21V21H9Z M15 9V3H3V15H9',download:'M12 3V15 M7 10L12 15 17 10 M4 16V21H20V16',close:'M5 5 19 19 M5 19 19 5',sidebar:'M3 4H21V20H3Z M9 4V20 M15 8L12 12 15 16'}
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
place(d,{[d.items[4].id]:1},{ship:'自取',customer:'@sample.02',hours:12,method:'待確認'},true);if(typeof location!=='undefined'&&location.pathname==='/demo'){d.methods=[{id:uid(),type:'FPS',label:'示範轉數快',ref:'DEMO-FPS'},{id:uid(),type:'銀行轉帳',label:'示範銀行',ref:'DEMO-BANK'},{id:uid(),type:'AlipayHK',label:'示範錢包',ref:'DEMO-ALIPAY'}];const names=['日系斜孭袋','純棉恤衫','格仔托特袋','復古冷帽','輕便銀包','帆布化妝袋','旅行收納袋','小花髮夾','簡約耳環','珍珠手鏈','不鏽鋼水樽','便攜餐具','桌面收納盒','毛絨掛飾','手機掛繩','迷你卡片套','磨砂筆袋','間條長袖衫','百搭背心','闊腳長褲','針織外套','工裝短褲','輕便風褸','休閒襪','復古腰帶','旅行頸枕','手帳收納包','便攜鏡','木紋杯墊','玻璃飲管杯','摺疊購物袋','日系漁夫帽','香氛小袋','環保便當袋'];const colors=['奶白','炭灰','霧綠'];for(let j=0;j<names.length;j++)for(let k=0;k<3;k++)upsert(d,{id:uid(),sku:'DEMO-'+j+'-'+k,name:names[j],color:colors[k],size:'均碼',price:(68+(j%9)*20)*100,cost:(25+(j%9)*8)*100,stock:45,low:5,img:'',art:[sample[j%6][1],['#c8b9a4','#505563','#388373'][k],['#f4eee5','#e5e6eb','#dfefea'][k]],supplier:'示範供應商'},true);for(let j=0;j<148;j++){let item=d.items[19+j%102];let o=place(d,{[item.id]:1},{ship:'自取',customer:'@demo.customer'+String(j%65+1).padStart(2,'0'),hours:24,method:'現金'},true);if(j%7===0){o.until=Date.now()-1000;expire(d)}else if(j%7===1){transition(d,o.id,'cancel')}else if(j%7!==2){transition(d,o.id,'pay','現金');if(j%7===3)transition(d,o.id,'refund');else if(j%7!==4)transition(d,o.id,'send','自取')}let at=Date.now()-(j%90)*86400000;if(o.state!=='hold'){o.at=at;for(let m of d.money.filter(m=>m.order===o.id)){m.date=day(at);m.at=at}}}upsert(d,{id:uid(),sku:'DEMO-LAST-1',name:'示範限定帆布袋',color:'奶油',size:'均碼',price:12800,cost:5000,stock:1,low:1,img:'',art:['bag','#d1a26e','#f9efdc'],supplier:'示範供應商'},true);place(d,{[d.items[5].id]:1},{mode:'direct',directState:'paid',ship:'順豐送貨',customer:'@demo.shipping',receiver:'示範收件人',tel:'00000000',where:'示範地址（不可寄件）',method:'FPS'},true)}return d}
const isHttp=()=>location.protocol==='https:'||location.protocol==='http:'
const newOpId=()=>crypto.randomUUID?crypto.randomUUID():'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g,c=>{const r=Math.random()*16|0,v=c==='x'?r:(r&3|8);return v.toString(16)})
let d=demoShop(),session=null,pro=null,demoMeta=null,tab=5,cart={},selected={},q='',filter='all',stage='all',stockView='grid',catalogSort='recent',busy=false,dirty=false,toastTimer,period=day().slice(0,7),timer,videoStream,docTab=true
let orderQuery='',customerQuery='',checkoutDraft={},modalOpener=null,submittingForm=null,reportRange=null,orderSort='recent';
const demoPlan=()=>location.pathname==='/demo'?{plan:'demo',until:Number.MAX_SAFE_INTEGER,limits:{items:10000,orders:-1}}:null;
if(!session)pro=demoPlan();
const roleName={owner:'店主',editor:'編輯',viewer:'唯讀'}
const isStaff=()=>session?.role==='viewer'||session?.role==='editor'
const ownerOnly=new Set(['onboarding','onboardingPractice','reversePayment','groupManager','newGroup','editGroup','retireGroup','suppliersCsv','emailPreferences','emailChange','billing','newBilling','billingRequests','uploadProof','cancelBilling','viewReceipt','redeemCode','couponQuote','commercialAccount','imageUsage','password','backup','customerExport','shopResetPassword','sessions','imageUsage','deleteAccount','rename','profile','method','delmethod','mfa','staffNew','staffManage','staffPause','staffResume','staffRemove','staffReset','buy','activate','portal','restore'])
const writes=new Set(['stockCount','receiveStock','discardCount','copyProduct','variantGrid','batchNew','batchOrder','batchReceive','batchAllocate','batchDelay','batchComplete','crmEdit','crmArchive','crmRestore','crmFromOrder','clearCustomer','memo','batchTags','repeatBasket','extendHold','correctAddress','amendOrder','bulkListing','bulkPrices','bulkDispatch','return','convert','new','edit','variant','plus','minus','checkout','basket','import','manual','allocate','drop','pre','pay','cancel','refund','send','erase','publishOrder','revokeOrder'])
function allowed(action){
 const key=action.split(':')[0]
 if(key==='sidebarToggle')return true
 if(['handoffBoard','handoffOrder'].includes(key))return handoffAvailable();
 if(['catalogueDesk','catalogueRevoke'].includes(key))return catalogueAvailable();
 if(session?.staff&&['workspaces','switch'].includes(key))return false
 if(key==='staffPassword'&&!session?.staff)return false
 if(session?.role==='viewer')return key==='tab'?['tab:0','tab:4'].includes(action):new Set(['close','out','workspaces','switch','staffPassword','filter','stockView','stockReset','scan','camera','detail','choose','photo']).has(key)
 return !(isStaff()&&ownerOnly.has(key)||session?.role==='viewer'&&writes.has(key))
}
const btn=(a,label,c='',attrs='')=>!allowed(a)?'':'<button type="button" class="'+c+'" data-do="'+esc(a)+'" '+attrs+'>'+label+'</button>',row=(s,c='')=>'<div class="row '+c+'">'+s+'</div>',grow=s=>'<div class="grow wrap">'+s+'</div>',line=(s,c='')=>'<div class="line '+c+'">'+s+'</div>',sub=s=>'<small>'+s+'</small>',pill=(s,c='')=>'<span class="pill '+c+'">'+s+'</span>',panel=(s,c='')=>'<section class="panel '+c+'">'+s+'</section>',empty=s=>'<div class="empty">'+icon('box')+s+'</div>',input=(n,label,v='',t='text',attrs='required maxlength="80"')=>'<label>'+label+'<input name="'+n+'" type="'+t+'" value="'+esc(v)+'" '+attrs+'></label>',price=(n,l,v='')=>input(n,l,v,'number','required min="0" max="999999.99" step="0.01" inputmode="decimal"'),pair=s=>'<div class="pair">'+s+'</div>',select=(n,l,opts,v='')=>'<label>'+l+'<select name="'+n+'">'+opts.map(x=>'<option '+(x===v?'selected':'')+'>'+esc(x)+'</option>').join('')+'</select></label>',submit=l=>'<button class="primary wide" type="submit">'+l+'</button>'
const policyLink='<a href="/privacy" target="_blank" rel="noopener noreferrer">Privacy Policy</a>'
const termsLink='<a href="/terms" target="_blank" rel="noopener noreferrer">Terms of Use</a>'
const legalLinks='<div class="legal-links" lang="en">'+policyLink+' · '+termsLink+'</div>'
const registrationNotice='<p class="agreement" lang="en">By creating an account, you confirm that you have read and agree to the '+termsLink+' and the '+policyLink+'.</p>'
const imageObjectUrls=new Map(),transparentPixel='data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs=';
const img=i=>/^data:image\/(jpeg|png|webp);base64,/.test(i.img)?'<img loading="lazy" data-fallback="1" alt="'+esc(itemText(i))+'" src="'+esc(i.img)+'">':/^\/api\/images\/[a-z0-9_.-]+\/[a-f0-9]{64}$/.test(i.img)?'<img loading="lazy" data-fallback="1" data-cloud-image="'+esc(i.img)+'" alt="'+esc(itemText(i))+'" src="'+transparentPixel+'">':i.art?art(...i.art):'<div style="height:100%;display:grid;place-items:center;background:#e4f4e9;color:#26775d">'+icon('box')+'</div>',thumb=i=>'<div class="thumb">'+img(i)+'</div>'
async function readImageCache(user,path){let db=await vault();return new Promise((ok,no)=>{let r=db.transaction('images').objectStore('images').get(user+'|'+path);r.onsuccess=()=>ok(r.result||null);r.onerror=()=>no(r.error);db.close()})}
async function writeImageCache(user,path,blob){if(!crypto.subtle||!session?.key)return;let iv=random(12),cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:enc.encode(user+'|'+path)},session.key,await blob.arrayBuffer()),entry={iv:b64(iv),data:b64(new Uint8Array(cipher)),type:blob.type||'image/jpeg'};let db=await vault();return new Promise((ok,no)=>{let tx=db.transaction('images','readwrite');tx.objectStore('images').put(entry,user+'|'+path);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error);db.close()})}
async function cachedImage(user,path){if(!crypto.subtle||!session?.key)return null;let entry=await readImageCache(user,path);if(!entry)return null;try{let raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:bin(entry.iv),additionalData:enc.encode(user+'|'+path)},session.key,bin(entry.data));return new Blob([raw],{type:entry.type})}catch{return null}}
async function localImageUrl(user,path){let current=session,key=user+'|'+path;if(imageObjectUrls.has(key))return imageObjectUrls.get(key);let blob=await cachedImage(user,path);if(!blob){let r=await fetch(path,{credentials:'same-origin',cache:'no-store'});if(!r.ok)throw Error('圖片載入失敗');blob=await r.blob();if(current!==session)return;try{await writeImageCache(user,path,blob)}catch{}}if(current!==session)return;let url=URL.createObjectURL(blob);imageObjectUrls.set(key,url);return url}
async function hydrateImages(root){if(!session||!root)return;let nodes=[];if(root.matches?.('img[data-cloud-image]'))nodes.push(root);root.querySelectorAll?.('img[data-cloud-image]').forEach(x=>nodes.push(x));for(let el of nodes){if(!session)break;if(!el.isConnected)continue;let user=session.user,path=el.dataset.cloudImage;if(el.dataset.loadedFor===user||el.dataset.loading==='1')continue;el.dataset.loading='1';try{let url=await localImageUrl(user,path);if(url&&session?.user===user&&el.isConnected){el.src=url;el.dataset.loadedFor=user}}catch{}finally{delete el.dataset.loading}}}
async function clearImageCache(user){let prefix=user+'|';let db=await vault();await new Promise((ok,no)=>{let tx=db.transaction('images','readwrite'),store=tx.objectStore('images'),r=store.getAllKeys();r.onsuccess=()=>r.result.filter(k=>String(k).startsWith(prefix)).forEach(k=>store.delete(k));r.onerror=()=>no(r.error);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error)});db.close();for(let [k,url] of imageObjectUrls)if(k.startsWith(prefix)){URL.revokeObjectURL(url);imageObjectUrls.delete(k)}}
async function deleteLocalAccount(user){let prefix=user+'|',db=await vault();await new Promise((ok,no)=>{let tx=db.transaction(['shops','pending','images'],'readwrite');tx.objectStore('shops').delete(user);tx.objectStore('pending').delete(user);let store=tx.objectStore('images'),r=store.getAllKeys();r.onsuccess=()=>r.result.filter(k=>String(k).startsWith(prefix)).forEach(k=>store.delete(k));r.onerror=()=>no(r.error);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error)});db.close();for(let [k,url] of imageObjectUrls)if(k.startsWith(prefix)){URL.revokeObjectURL(url);imageObjectUrls.delete(k)}}

function toast(s){clearTimeout(toastTimer);$('.toast').textContent=s;toastTimer=setTimeout(()=>$('.toast').textContent='',3500)}
function fail(e){let el=$('#error');let m=e.name==='QuotaExceededError'?'裝置空間不足。請先備份，再縮減圖片。':e.message||String(e);if(el&&$('dialog').open){el.textContent=m;if(pendingMarker())el.insertAdjacentHTML?.('beforeend',pendingControls());el.focus?.({preventScroll:true});el.scrollIntoView?.({block:'nearest'});}else{if(pendingMarker())render();toast(m)}}
function modal(title,html,fn,{registration=false}={}){
 const box=$('dialog'),isAuth=isHttp()&&!session&&location.pathname!=='/demo';
 if(!box.open)modalOpener=document.activeElement;
 box.classList?.toggle('auth-screen',isAuth);box.classList?.toggle('registration',registration);stopScan();box.setAttribute?.('aria-labelledby','modal-title');
 box.innerHTML=(isAuth?loginBanner():'')+'<div class="head line"><h2 id="modal-title" tabindex="-1">'+esc(title)+'</h2>'+btn('close',icon('close'),'ghost small','aria-label="關閉"')+'</div><form class="content stack">'+html+'<div role="alert" id="error" tabindex="-1" class="error"></div></form>';
 const form=box.querySelector('form');
 form.onsubmit=async e=>{
  e.preventDefault();if(!fn||busy||submittingForm===form)return;
  const button=e.submitter,original=button?.textContent;
  submittingForm=form;form.setAttribute?.('aria-busy','true');$('#error').textContent='';
  if(button){button.disabled=true;button.textContent='處理中…'}
  try{await fn(Object.fromEntries(new FormData(e.target)),button)}catch(x){fail(x)}
  finally{if(submittingForm===form)submittingForm=null;form.removeAttribute?.('aria-busy');if(button){button.disabled=false;button.textContent=original}}
 };
 if(!box.open)box.showModal();box.scrollTop=0;box.querySelector('#modal-title').focus?.({preventScroll:true});
}
function closeBox(){
 const box=$('dialog'),opener=modalOpener;modalOpener=null;
 if(box.open)box.close();box.innerHTML='';stopScan();
 if(opener?.isConnected)opener.focus?.({preventScroll:true});
 else if(opener?.dataset?.do){const replacement=$$('[data-do]').find(el=>el.dataset?.do===opener.dataset.do&&el.getClientRects?.().length);replacement?.focus?.({preventScroll:true})}
}
function download(name,s,mime='text/plain'){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([s],{type:mime+';charset=utf-8'}));a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000)}
async function copy(s,close=true,successMessage='已複製'){try{await navigator.clipboard.writeText(s)}catch{modal('請手動複製','<p role="status">未能自動複製。請長按文字或使用全選，再複製。</p><textarea aria-label="待手動複製的文字" rows="8" readonly>'+esc(s)+'</textarea>');const field=$('dialog textarea');field.focus();field.select();return false}if(close&&$('dialog').open)closeBox();toast(successMessage);if(isDemo())demoEvent('copy_reply');return true}
async function vault(){return new Promise((ok,no)=>{let r=indexedDB.open('TallymintShop1',3);r.onupgradeneeded=()=>{let db=r.result;if(!db.objectStoreNames.contains('shops'))db.createObjectStore('shops');if(!db.objectStoreNames.contains('pending'))db.createObjectStore('pending');if(!db.objectStoreNames.contains('images'))db.createObjectStore('images')};r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function readUser(user){let db=await vault();return new Promise((ok,no)=>{let r=db.transaction('shops').objectStore('shops').get(user);r.onsuccess=()=>{let x=r.result;ok(x?.file?x:{file:x||null,revision:0})};r.onerror=()=>no(r.error);db.close()})}
const memoryPending=new Map();let writeIntent=null;let signupOptions={managed_accounts:false,open_signup:false,pilot_days:14};
const isManaged=file=>file?.format==='Tallymint-2';
const pack=state=>session.managed?Promise.resolve({format:'Tallymint-2',user:session.user,data:state}):seal(state,session.key,session.salt,session.user);
async function openDocument(file){check(isManaged(file)===session.managed,'資料格式已更新，請重新登入');return isManaged(file)?structuredClone(file.data):openSealed(file,session.key)}
async function cacheUser(file,revision){if(isManaged(file))return;let db=await vault();return new Promise((ok,no)=>{let tx=db.transaction('shops','readwrite');tx.objectStore('shops').put({file,revision},file.user);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error);db.close()})}
async function savePending(user,file){if(isManaged(file)){memoryPending.set(user,structuredClone(file));return;}let db=await vault();return new Promise((ok,no)=>{let tx=db.transaction('pending','readwrite');tx.objectStore('pending').put(file,user);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error);db.close()})}
async function readPending(user){if(session?.managed)return memoryPending.get(user)||null;let db=await vault();return new Promise((ok,no)=>{let r=db.transaction('pending').objectStore('pending').get(user);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);db.close()})}
async function clearPending(user){memoryPending.delete(user);let db=await vault();return new Promise((ok,no)=>{let tx=db.transaction('pending','readwrite');tx.objectStore('pending').delete(user);tx.oncomplete=()=>ok();tx.onerror=()=>no(tx.error);db.close()})}
async function cloud(path,method='GET',body=null,workspace=session?.managed?session.user:null){
let headers=body?{'Content-Type':'application/json'}:{}
if(workspace&&['/api/customers/export','/api/staff','/api/staff/password','/api/shop','/api/shop/reconcile','/api/shop/intents','/api/entitlement','/api/auth/session','/api/auth/password/change','/api/auth/mfa','/api/auth/sessions','/api/auth/sessions/revoke','/api/images','/api/images/usage','/api/email/preferences','/api/onboarding','/api/handoff','/api/catalogue'].includes(path.split('?')[0]))headers['X-Tally-Workspace']=workspace
let r=await fetch(path,{method,credentials:'same-origin',headers,body:body?JSON.stringify(body):undefined});let data={};try{data=await r.json()}catch{}if(!r.ok){let e=Error(data.error||'雲端服務暫時不可用');e.status=r.status;e.data=data;throw e}return data}
async function uploadImages(n){
 const cache=new Map();
 async function upload(url){
  if(typeof url!=='string'||!url.startsWith('data:image/'))return url;
  if(!cache.has(url))cache.set(url,(await cloud('/api/images','POST',{data:url})).url);
  return cache.get(url);
 }
 for(const item of n.items||[]){
  if(item.img)item.img=await upload(item.img);
  if(item.extraImages){
   const urls=new Set([item.img]);
   for(const url of item.extraImages)urls.add(await upload(url));
   item.extraImages=[...urls].slice(1);
  }
 }
}
// Only an opaque operation marker survives reload. Never persist managed customer
// data or the request body in browser storage. One unresolved write per tab/shop.
function intentKey(){return 'tallymint:write:'+session.user}
function pendingMarker(){
 if(!session||session.role==='viewer')return null;
 if(writeIntent?.user===session.user)return writeIntent.marker;
 if(session.sharedPending)return session.sharedPending;
 try{return JSON.parse(sessionStorage.getItem(intentKey())||'null')}catch{return null}
}
function rememberIntent(intent){
 try{sessionStorage.setItem(intentKey(),JSON.stringify(intent.marker))}
 catch{throw Error('無法安全保留提交識別碼，未有送出資料。請允許本分頁的工作階段儲存空間。')}
 writeIntent=intent
}
function forgetIntent(){
 sessionStorage.removeItem(intentKey());writeIntent=null
}
function checkoutDraftKey(user=session?.user){return user?'tallymint:checkout:'+user:''}
function stashCheckoutDraft(){
 if(!session)return;
 try{
  const key=checkoutDraftKey(),vals={};
  for(const [id,qty] of Object.entries(cart))if(Number.isSafeInteger(qty)&&qty>0)vals[id]=qty;
  if(Object.keys(vals).length)sessionStorage.setItem(key,JSON.stringify({cart:vals,draftId:checkoutDraft?.draftId||''}));
  else sessionStorage.removeItem(key);
 }catch{}
}
function forgetCheckoutDraft(user=session?.user){
 const key=checkoutDraftKey(user);if(key)try{sessionStorage.removeItem(key)}catch{}
}
function restoreCheckoutDraft(){
 if(!session||session.role==='viewer'||session.entitlement?.email_verified===false||Object.keys(cart).length||pendingMarker())return;
 const key=checkoutDraftKey(),dropped=[];
 try{
  const saved=JSON.parse(sessionStorage.getItem(key)||'null');
  if(!saved||!saved.cart||typeof saved.cart!=='object'||Array.isArray(saved.cart))return;
  const restored={};
  for(const [id,qty] of Object.entries(saved.cart)){
   const item=d.items.find(i=>i.id===id);
   if(!item||item.archived||!Number.isSafeInteger(qty)||qty<1||qty>Math.min(free(d,item),9999)){dropped.push(id);continue}
   restored[id]=qty;
  }
  sessionStorage.removeItem(key);
  if(!Object.keys(restored).length)return;
  cart=restored;checkoutDraft=saved.draftId?{draftId:String(saved.draftId).slice(0,80)}:{};tab=0;render();
  toast('已恢復未提交購物籃'+(dropped.length?'（部分已下架或可售不足的貨品已移除）':'')+'，請重新核對現價、可售及付款');
 }catch{try{sessionStorage.removeItem(key)}catch{}}
}
function sharedIntents(owner=session){return !!(signupOptions.shared_write_intents&&owner?.managed&&owner.role!=='viewer'&&owner.entitlement?.email_verified!==false)}
function showSharedIntent(owner,pending){
 if(session!==owner)return;
 owner.sharedPending=pending?{op:pending.operation_id,at:pending.started*1000,order:pending.order_id,shared:true}:null;
}
async function refreshSharedIntent(owner=session){
 if(!sharedIntents(owner))return;
 const {pending}=await cloud('/api/shop/intents','GET',null,owner.user);
 showSharedIntent(owner,pending);
}
async function beginSharedIntent(intent){
 const owner=session;
 if(!sharedIntents(owner))return;
 try{await cloud('/api/shop/intents','POST',{action:'begin',operation_id:intent.marker.op},owner.user)}
 catch(error){
  if(error.data?.pending&&session===owner){forgetIntent();showSharedIntent(owner,error.data.pending);render()}
  throw error
 }
}
async function acknowledgeIntent(marker,owner){
 if(!sharedIntents(owner))return;
 await cloud('/api/shop/intents','POST',{action:'acknowledge',operation_id:marker.op},owner.user);
 showSharedIntent(owner,null);
}
async function discardRejectedIntent(intent){
 const owner=session;
 if(sharedIntents(owner)){
  const found=await receipt(intent.marker,true);
  if(found.state!=='abandoned')throw pendingError();
  await acknowledgeIntent(intent.marker,owner);
 }
 if(session===owner)forgetIntent();
}
function pendingError(){return Error('上次提交結果未確認。重試只會使用原資料及識別碼（修改表格不會套用），請先核對，避免重複開單或入帳。')}
function pendingControls(){
 return sub('上次提交可能已儲存。先核對原結果，請勿重新開單。')+(writeIntent?btn('recoverWrite','核對及重試原提交','primary wide'):'')+btn('abandonWrite','核對原結果（未儲存則取消）','wide');
}
async function receipt(marker,abandon=false){
 const x=await cloud('/api/shop/reconcile','POST',{operation_id:marker.op,abandon});
 check(['committed','unknown','abandoned','unverifiable'].includes(x.state),'未能核對提交結果，請稍後再試');
 return x
}
async function finishIntent(intent,revision,recovered=false,actorStamp=null){
 const owner=session;
 if(recovered){
  const latest=await cloud('/api/shop');
  intent.serverTime=latest.server_time;
  check(session===owner&&latest.file?.user===owner.user&&latest.revision>=revision&&latest.role!=='viewer','未能安全載入已提交資料，請重新登入核對');
  d=await openDocument(latest.file);session.revision=latest.revision;session.iv=latest.file.iv;
  await cacheUser(latest.file,latest.revision)
 }else{
  let file=intent.body.file;
  if(actorStamp&&isManaged(file)){file=structuredClone(file);applyMerchantStamp(file.data,actorStamp)}
  session.revision=revision;session.iv=file.iv;await cacheUser(file,revision);d=actorStamp&&isManaged(file)?file.data:intent.data
 }
 try{if(intent.marker)await acknowledgeIntent(intent.marker,owner)}
 catch{if(session===owner)owner.sharedPending={...intent.marker,shared:true}}
 check(session===owner,'請重新登入核對原提交');
 forgetIntent();
 noteSynced(intent.serverTime,revision);
 if(intent.dismiss)closeBox();render();if(intent.msg)toast(intent.msg+' · 已同步');
 return intent.result
}
async function sendIntent(intent){
 const saved=await cloud('/api/shop','PUT',intent.body);
 intent.acknowledged=true;
 check(saved.ok===true&&Number.isSafeInteger(saved.revision)&&saved.revision===intent.body.revision+1,'未能確認雲端提交結果');
 intent.serverTime=saved.server_time;return finishIntent(intent,saved.revision,saved.duplicate===true,saved.actor_stamp)
}
async function resumeIntent(intent){
 check(Date.now()-intent.marker.at>=0&&Date.now()-intent.marker.at<86400000,'提交已超過安全自動核對時限，請聯絡支援');
 // The receipt check also works when the first request committed but its
 // response never arrived. A retry must use the exact frozen payload.
 const found=await receipt(intent.marker);
 if(found.state==='committed'){intent.acknowledged=true;return finishIntent(intent,found.revision,true)}
 if(found.state!=='unknown')throw pendingError();
 await beginSharedIntent(intent);
 return sendIntent(intent)
}
async function recoverIntent(abandon=false){
 const marker=pendingMarker();check(marker,'沒有待核對的提交');
 check(!busy,'處理中，請稍候');
 check(marker.shared||Number.isFinite(marker.at)&&Date.now()-marker.at>=0&&Date.now()-marker.at<86400000,'提交已超過安全自動核對時限。請保留識別碼，聯絡店主或支援核對歷史訂單及收支。');
 busy=true;
 try{
  const intent=writeIntent?.user===session.user?writeIntent:null;
  if(!abandon&&intent){
   await resumeIntent(intent)
  }else{
   // Reload has only the marker, not the request. Atomically fence an
   // uncommitted operation rather than invent a replacement submission.
   const found=await receipt(marker,true);
   check(found.state==='committed'||found.state==='abandoned','未能確認舊提交，請聯絡支援');
   await finishIntent({marker,dismiss:true,msg:'',result:null},found.revision||0,true);
   if(found.state==='abandoned'){toast('上次提交未儲存，已取消原操作。請重新核對再開單。');return}
  }
  if(marker.order){const order=d.orders.find(o=>o.id===marker.order);check(order,'已儲存，請在訂單及收支紀錄核對');cart={};checkoutDraft={};stashCheckoutDraft();orderQuery='';stage='all';tab=1;render();orderView(order)}
  toast('已確認上次提交成功，沒有新增重複紀錄')
 }finally{busy=false}
}
const isDemo=()=>!session&&typeof location!=='undefined'&&location.pathname==='/demo'
function demoEvent(step){if(isDemo()&&location.protocol!=='file:'&&typeof fetch==='function')fetch('/api/demo/events',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({step})}).catch(()=>{})}
async function initDemo(){
 if(!isDemo()||location.protocol==='file:')return
 try{
  const x=await cloud('/api/demo/session')
  d=x.data;if(!Array.isArray(d.pre))d.pre=[];if(!Array.isArray(d.moves))d.moves=[]
  demoMeta={revision:x.revision,expires:x.expires,seedVersion:x.seed_version,events:x.events||[]}
  render();demoEvent('start')
 }catch(e){toast(e.message||'示範店暫時未能載入');render()}
}
function demoLastState(shop,basket){
 const item=shop.items.find(i=>i.sku==='DEMO-LAST-1'&&!i.archived);
 if(!item)return {state:'missing'};
 const available=free(shop,item),keys=Object.keys(basket).filter(k=>basket[k]>0);
 if(keys.some(k=>k!==item.id)||Number(basket[item.id]||0)>1)return {state:'draft',item,available};
 return {state:available<1?'unavailable':'ready',item,available};
}
function demoLastItem(){
 check(isDemo(),'只可在示範店練習');
 if(!demoMeta&&location.protocol!=='file:')return modal('未能載入示範店',sub('請重新連線。未建立示範工作階段前，不會建立任何留貨。')+btn('demoRetry','重新載入','primary wide')+btn('close','稍後再試','wide ghost'));
 const current=demoLastState(d,cart);
 if(current.state==='missing')return modal('示範貨品未找到',sub('可以重設虛構示範資料，再試一次。')+btn('reset','重設示範資料','wide')+btn('close','返回','wide ghost'));
 if(current.state==='draft')return modal('已有一張未完成的草稿',sub('請先處理原有草稿；系統不會清除已選貨品。')+btn('basket','查看本張訂單','primary wide')+btn('close','返回','wide ghost'));
 if(current.state==='unavailable')return modal('最後一件貨已被預留或售出',sub('目前可售 '+current.available+' 件。請查看示範訂單，或重設示範資料後再練習。')+btn('tab:1','查看示範訂單','primary wide')+btn('reset','重設示範資料','wide ghost'));
 const item=current.item;demoEvent('search_last');
 return modal('試留最後一件貨',row(thumb(item)+grow('<b>'+esc(item.name)+'</b><br>'+sub(esc(specText(item))))+dollars(item.price))+sub('目前可售 '+current.available+' 件。試為虛構客人預留一件貨，不需付款。確認留貨前不會建立訂單。')+submit('開始留貨')+btn('close','稍後再試','wide ghost'),()=>{
  check(isDemo()&&(demoMeta||location.protocol==='file:'),'示範工作階段已變更');
  const latest=demoLastState(d,cart);check(latest.state==='ready'&&latest.item.id===item.id,'貨品或草稿已變更，請重新開啟練習');
  if(!Object.keys(cart).some(k=>cart[k]>0))checkoutDraft={customer:'示範客人',ship:'自取',hours:'24'};
  cart={[item.id]:1};tab=0;render();checkout('hold');
 });
}
function demoBanner(){
 if(!isDemo())return ''
 return '<section class="demo-notice" aria-label="示範店">'+grow('<b>示範店｜請勿輸入真實客戶資料</b>'+sub(demoMeta?'自動保存至 '+dt(demoMeta.expires*1000)+' HKT':'示範資料會在此瀏覽器保留'))+row((demoMeta?btn('demoLastItem','試留最後一件貨','small primary')+btn('demoGuide','練習指引','small'):'')+btn('reset','重設示範資料','small ghost')+btn('register','申請試用','small')+btn('leaveDemo','退出示範','small ghost'))+'</section>'
}
function demoGuide(){
 check(isDemo(),'請在示範店開啟練習指引');
 const orders=d.orders.filter(order=>!/^ORD[0-9]+$/.test(order.id));
 const practice=[
  ['直接開單',orders.some(order=>order.kind==='direct'),'揀貨加入購物籃，選擇直接開單，用虛構稱呼完成。','tab:0','前往揀貨'],
  ['留貨',orders.some(order=>order.kind==='reservation'),'另外揀一件貨品，選擇限時留貨，查看預留後嘅可售數量。','tab:0','前往留貨'],
  ['記錄收款',orders.some(order=>paymentSummary(d,order).received>0),'開啟練習訂單，確認示範款項後記錄收款。','tab:1','查看訂單'],
  ['完成交收',orders.some(order=>order.state==='sent'),'開啟已收款嘅練習訂單，完成自取或填寫示範運單號碼。','tab:7','前往交收']
 ];
 return modal('示範店練習指引',sub('用虛構資料練習，所有操作只會保存喺示範店。')+
  '<ol class="onboarding-checklist">'+practice.map(([title,done,hint,action,label])=>
   '<li><b>'+title+'</b> '+pill(done?'已完成':'待練習',done?'':'quiet')+sub(hint)+btn(action,label,'small')+'</li>').join('')+'</ol>'+
  btn('close','稍後再練習','ghost wide'));
}
const localDemoUpdate=(fn,msg,dismiss,allowRebase)=>{let n=structuredClone(d);expire(n);let result=fn(n);validateMergedShop(n);d=n;if(dismiss)closeBox();render();if(msg)toast(msg+' · 示範資料');return result}
async function update(fn,msg='已儲存',dismiss=true,allowRebase=true){
 check(session?.role!=='viewer','唯讀權限不能修改店舖資料');check(!busy,'處理中，請稍候');
 if(!session&&location.pathname==='/demo'){
  if(location.protocol==='file:')return localDemoUpdate(fn,msg,dismiss,allowRebase)
  check(!busy,'處理中，請稍候');busy=true
  try{
   let n=structuredClone(d);expire(n);const result=fn(n);validateMergedShop(n);const op=newOpId()
   let x
   try{x=await cloud('/api/demo/session','PUT',{data:n,revision:demoMeta?.revision||1,operation_id:op})}
   catch(err){
    if(err.status===409&&err.data?.data){d=err.data.data;if(!Array.isArray(d.pre))d.pre=[];if(!Array.isArray(d.moves))d.moves=[];demoMeta={...(demoMeta||{}),revision:err.data.revision};closeBox();render();throw Error('示範店已在其他視窗更新，已載入最新資料，請重新提交')}
    if(err.data?.expired){await initDemo();throw Error('示範工作階段已過期，已重新載入示範資料')}
    throw err
   }
   d=n;demoMeta={...(demoMeta||{}),revision:x.revision}
   if(result&&result.id){const added=n.orders?.find(o=>o.id===result.id);if(added?.state==='hold'&&added.lines?.some(l=>l.sku==='DEMO-LAST-1'))demoEvent('hold_last');else if(added?.kind==='direct')demoEvent('direct_order')}
   if(dismiss)closeBox();render();if(msg)toast(msg+' · 已保存至示範資料庫');return result
  }finally{busy=false}
 }
 if(session&&navigator.onLine===false)session.offline=true;check(session&&!session.offline,'請連接網絡後登入，雲端離線時暫不接受資料修改');
 const prior=pendingMarker();
 if(prior){
  // Only the very same form may resume its own original submission.
  // Other mutations must explicitly recover; their callbacks never run.
  if(!writeIntent||!submittingForm||writeIntent.form!==submittingForm)throw pendingError();
  busy=true;try{return await resumeIntent(writeIntent)}catch{throw pendingError()}finally{busy=false}
 }
 check(session.entitlement?.active,'店舖授權已到期或未生效，請先續期');busy=true
 try{
  const base=structuredClone(d);let n=structuredClone(d);if(!session.managed)expire(n);if(pro&&pro.until<=Date.now())pro=null;
  const result=fn(n);validateMergedShop(n);await uploadImages(n);
  const op=newOpId(),marker={op,at:Date.now(),order:n.orders.find(o=>!base.orders.some(old=>old.id===o.id))?.id||null};
  const intent={user:session.user,marker,form:submittingForm,data:n,result,msg,dismiss,body:{file:await pack(n),revision:session.revision,operation_id:op,public_orders:publicOrders(n)}};
  rememberIntent(intent);
  await beginSharedIntent(intent);
  try{return await sendIntent(intent)}
  catch(err){
   if(!intent.acknowledged&&err.status===409&&err.data?.file){
    if(!allowRebase){await discardRejectedIntent(intent);throw Error('店舖資料已在其他裝置更新，本次修改未儲存。請關閉視窗、重新載入並核對後再試。')}
    try{
     const remote=await openDocument(err.data.file),rebased=merge3(base,n,remote);validateMergedShop(rebased);
     await uploadImages(rebased);intent.data=rebased;intent.body={file:await pack(rebased),revision:err.data.revision,operation_id:op,public_orders:publicOrders(rebased)}
    }catch(rebaseError){
     await discardRejectedIntent(intent);try{await savePending(session.user,intent.body.file)}catch{}
     throw Error('另一部裝置同時修改相同資料，雲端版本未被覆蓋。請在關閉頁面前下載未同步的草稿，核對後再修改。 '+(rebaseError.message||'資料衝突'))
    }
    try{return await sendIntent(intent)}catch(e){
     if(!intent.acknowledged&&[400,401,402,403,413].includes(e.status)&&e.data?.error){await discardRejectedIntent(intent);throw e}
     throw pendingError()
    }
   }
   if(!intent.acknowledged&&[400,401,402,403,413].includes(err.status)&&err.data?.error){await discardRejectedIntent(intent);throw err}
   throw pendingError()
  }
 }finally{busy=false}
}
// Order numbers can change during a successful three-way merge. Always open
// the committed record by stable ID, not the pre-merge object from the draft.
async function createOrder(fn,msg){
 const id=await update(n=>fn(n).id,msg);
 const order=d.orders.find(o=>o.id===id);
 check(order,'找不到已儲存的訂單，請重新載入核對');
 return order;
}
function applyEntitlement(ent){if(!session)return;session.entitlement=ent;pro=ent.active&&(ent.plan!=='trial'||session.managed)?{until:ent.until,plan:ent.plan,limits:ent.limits}:null}
function syncStatusText(){if(!session)return '';if(session.offline||navigator.onLine===false)return '離線 · 未同步';return (session.syncFailed?'未能更新 · ':'')+(Number.isFinite(session.syncAt)?'最後同步 '+dt(session.syncAt)+' HKT':'等待同步')}
function noteSynced(serverTime,revision){if(!session)return;sampleShopClock(session,serverTime);if(Number.isSafeInteger(serverTime)&&serverTime>0)session.syncAt=serverTime;session.syncFailed=false;session.syncRevision=revision||session.revision;const el=$('#syncState');if(el)el.textContent=syncStatusText()}
async function enter(file,key,data,meta={}){session={user:file.user,role:meta.role||'owner',staff:!!meta.staff,actor:meta.actor,displayName:meta.display_name,key,salt:file.salt,iv:file.iv,managed:isManaged(file),revision:meta.revision||1,offline:navigator.onLine===false,syncAt:Number.isSafeInteger(meta.server_time)&&meta.server_time>0?meta.server_time:null,syncRevision:meta.revision||1};sampleShopClock(session,meta.server_time);data.pre??=[];d=data;let ent=meta.entitlement||await cloud('/api/entitlement');applyEntitlement(ent);await cacheUser(file,session.revision);let pending=await readPending(session.user);if(session.managed&&typeof history!=='undefined')history.replaceState(null,'',isStaff()?'/app':'/shop/'+session.user);reset();activity();try{await refreshSharedIntent();if(session?.sharedPending)render()}catch{}restoreCheckoutDraft();if(ent.email_verified===false)showEmailVerification(meta.verification_mail_sent===false);if(pending)toast('偵測到尚未同步的草稿，請到「店舖」下載核對');if(!session.managed&&!pendingMarker()&&session.role!=='viewer'&&session.entitlement.active&&session.entitlement.email_verified!==false&&d.orders.some(o=>o.state==='hold'&&o.until<=Date.now()))await update(()=>{},'已解除過期留貨')}
function verificationCooldown(owner,seconds){
 owner.verifyRetryAt=Date.now()+seconds*1000;
 const button=$('dialog [data-do=verifyEmail]'),status=$('#verifyStatus');
 if(!button||!status)return;
 const label=button.textContent;
 const tick=()=>{
  if(session!==owner||!button.isConnected)return;
  const remaining=Math.max(0,Math.ceil((owner.verifyRetryAt-Date.now())/1000));
  button.disabled=remaining>0;
  button.textContent=remaining?'稍後再試（'+remaining+' 秒）':label;
  if(!remaining){status.textContent='現在可以再次要求驗證郵件。';return}
  setTimeout(tick,Math.min(1000,remaining*1000));
 };
 tick();
}
function verificationToken(raw){
 const value=String(raw||'').trim();if(!value)return '';
 try{const u=new URL(value,location.origin),hash=new URLSearchParams(u.hash.replace(/^#/,''));const token=u.searchParams.get('verify')||hash.get('verify');if(token)return token;if(u.protocol==='http:'||u.protocol==='https:')return ''}catch{}
 return value.replace(/^#?verify=/,'').split('&')[0].trim();
}
function verifyTokenDialog(){
 const owner=session;
 modal('輸入電郵驗證連結或代碼',sub('貼上電郵內的完整驗證連結，或連結中 verify= 後面的代碼。連結 24 小時內有效，只可使用一次。')+
  input('verifyToken','驗證連結或代碼','','text','required maxlength="500" autocomplete="off" autocapitalize="none" spellcheck="false"')+
  submit('確認電郵'),async f=>{
   const token=verificationToken(f.verifyToken);check(token,'請貼上有效的驗證連結或代碼');
   const result=await cloud('/api/auth/verify/confirm','POST',{token});
   if(session!==owner)return;
   const ent=await cloud('/api/entitlement');if(session!==owner)return;applyEntitlement(ent);
   if(ent.email_verified){closeBox();render();toast(result.trial_used?'電郵已驗證，此信箱已使用免費試用。請聯絡管理員開通付費方案。':result.email_changed?'登入電郵已更新':'店舖電郵已驗證')}
  });
}
async function emailChangeDialog(){
 const owner=session;
 let meta;
 try{meta=await cloud('/api/auth/session')}catch(e){fail(e);return}
 if(session!==owner)return;
 if(owner.role!=='owner'||meta.user!==owner.user){fail(Error('只有店主可更改登入電郵'));return}
 modal('更改登入電郵',sub('目前登入電郵：'+esc(meta.account_email||'未設定'))+
  sub(meta.email_verified?'新電郵會收到 24 小時有效的確認連結。確認前，舊登入電郵仍然有效。':'如果註冊時輸入錯誤電郵，可以更正地址。新電郵驗證前仍不可使用店務功能，試用期不會重新計算。')+
  input('email','新登入電郵','','email','required maxlength="254" autocomplete="email" autocapitalize="none" spellcheck="false"')+
  input('password','目前密碼','','password','required maxlength="200" autocomplete="current-password"')+
  (meta.email_verified?input('code','雙重認證碼或復原碼（已啟用才需填寫）','','text','maxlength="64" autocomplete="one-time-code" autocapitalize="none"'):'')+
  submit('寄出確認連結'),async f=>{
   const result=await cloud('/api/auth/email/change/request','POST',{email:f.email.trim(),password:f.password,code:(f.code||'').trim()});
   if(session!==owner)return;
   modal('確認新登入電郵',sub('已寄出確認連結到 '+esc(result.pending_email)+(meta.email_verified?'。確認前，舊登入電郵仍然有效。':'。確認新電郵後才可開始使用店務功能。'))+
    sub(signupOptions.preview_mail?'開發模式：請在 server 終端或 .tallymint-local/dev-server.out.log 查看 [TEST MAIL] 連結。':'請查看新電郵的收件箱及垃圾郵件。')+
    btn('verifyPaste','貼上確認連結／代碼','primary wide')+btn('close','關閉','wide'));
  });
}
function showEmailVerification(deliveryFailed=false){
 const message=deliveryFailed?'帳戶已建立。驗證郵件暫時未能寄出，可以在這裡重試。':signupOptions.preview_mail
  ?'請在執行 python main.py 的終端機或 .tallymint-local/dev-server.out.log 查看 [TEST MAIL] 驗證連結（開發模式不會寄出真郵件）。'
  :'請在登入電郵的收件箱開啟驗證連結。未收到時，可先查看垃圾郵件。'
 modal('請先驗證店舖電郵',sub(message)+sub('驗證連結有效期為 24 小時。')+
  '<p id="verifyStatus" role="status"></p>'+btn('verifyEmail',signupOptions.preview_mail?'重新產生驗證連結':'重新寄出驗證郵件','primary wide')+
  btn('verifyPaste','貼上驗證連結／代碼','wide')+
  (session?.managed&&session.role==='owner'&&!session.staff?btn('emailChange','電郵地址填錯？更正電郵','wide'):'')+
  btn('supportDesk','使用協助','ghost wide')+btn('out','登出','ghost wide'));
 if(session?.verifyRetryAt>Date.now())verificationCooldown(session,Math.ceil((session.verifyRetryAt-Date.now())/1000));
}
let pageScroll={};
function reset(){sidebarCollapsed=false;crmReturn=null;groupFilters=[];catalogSort='recent';pageScroll={};writeIntent=null;orderQuery=customerQuery=ordersFrom=ordersUntil='';orderPage=1;orderSort='recent';checkoutDraft={};if(!session)pro=demoPlan();closeBox();tab=session?.role==='viewer'?0:5;stockView=session?.role==='viewer'?'list':'grid';cart={};selected={};q=shippingQuery='';shippingFilter='pending';filter=stage='all';period=day().slice(0,7);reportRange=null;render();window.scrollTo(0,0)}
function auth(mode='login'){
if(document.body?.classList)document.body.classList.toggle('auth-only',isHttp()&&!session&&location.pathname!=='/demo');
let reg=mode==='register';if(signupOptions.managed_accounts||!reg&&isHttp())return modernAuth(mode);modal(reg?'建立店舖帳戶':'登入 Tallymint','<div class="info">登入後，Windows、網站及手機會共用同一間店舖的雲端資料庫。貨品圖片會獨立儲存並快取於裝置。</div><div class="info">登入密碼亦用於加密店舖資料。系統不設忘記密碼重設；請使用密碼管理器保存，並定期下載加密備份。'+(reg?'試用註冊需要管理員邀請碼。':'')+'</div>'+(reg?input('name','店舖名稱')+input('email','聯絡電郵（必須用於驗證及帳戶通知）','','email','required maxlength="254" autocomplete="email"')+input('invite','試用邀請碼','','text','required maxlength="100" autocomplete="off"'):'')+input('user','店舖帳號 · 3–40 個英文字母、數字或 . _ -','','text','required autocomplete="username" maxlength="40"')+input('pw','密碼 · 最少 10 個字元','','password','minlength="10" required maxlength="200" autocomplete="'+(reg?'new':'current')+'-password"')+(reg?input('again','再次輸入密碼','','password','required maxlength="200" autocomplete="new-password"'):'')+(reg?registrationNotice:'')+submit(reg?'建立店舖帳戶':'登入')+btn(reg?'login':'register',reg?'已有帳號？登入':'首次使用？建立店舖')+btn('restore','匯入舊版加密備份','ghost small'),async f=>{
check(crypto.subtle&&window.indexedDB&&location.protocol==='https:','請使用 HTTPS 網站或安全瀏覽器')
let user=f.user.trim().toLowerCase();check(/^[a-z0-9_.-]{2,40}$/.test(user),'帳號格式不符')
if(reg){check(f.pw.length>=10,'密碼至少 10 個字元');check(f.pw===f.again,'兩次密碼不相同')
let data=blank(clean(f.name)),salt=b64(random(16)),key=await keyFor(f.pw,salt),file=await seal(data,key,salt,user)
let r=await cloud('/api/register','POST',{user,password:f.pw,email:f.email.trim(),invite:f.invite.trim(),file});await enter(file,key,data,r)
}else{let r=await cloud('/api/login','POST',{user,password:f.pw});await enterLogin(r,f.pw)}
})}
async function enterLogin(r,pw){if(r.staff)check(r.actor&&['viewer','editor'].includes(r.role),'無法確認員工權限');if(isManaged(r.file)){let key=crypto.subtle?await crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']):null;return enter(r.file,key,r.file.data,r)}let opened=await decrypt(r.file,pw);return enter(r.file,opened.key,opened.data,r)}
function storefront(){
 return '<svg class="storefront" viewBox="0 0 620 520" aria-hidden="true"><use href="#tm-store"/></svg>'
}
function loginBanner(){
 return '<div class="login-banner">'+brand+storefront()+'<p>香港小店管家</p></div>'
}
function emailChoices(prefs={}){
 const option=(key,label)=>'<label><input type="checkbox" autocomplete="off" name="'+key+'"'+(prefs[key]===true?' checked':'')+'>'+label+'</label>'
 return '<fieldset class="email-choices"><legend>電郵通知（選填）</legend>'+
  option('marketing_email','我想收到 Tallymint 優惠及推廣電郵')+
  option('update_email','我想收到新功能及產品更新電郵')+
  sub('寄往登入電郵，可隨時在店舖設定取消。驗證、密碼重設及安全通知不受影響。')+'</fieldset>'
}
function selectedEmails(f){
 return {marketing_email:f.marketing_email==='on',update_email:f.update_email==='on'}
}
function passwordField(name,label,attrs){
 return '<div class="login-password">'+input(name,label,'','password',attrs)+btn('reveal','顯示','ghost small','aria-pressed="false" aria-label="顯示'+esc(label)+'" data-password-field="'+esc(name)+'" data-password-label="'+esc(label)+'"')+'</div>';
}
function modernAuth(mode='login'){
 const reg=mode==='register',slug=(location.pathname||'').startsWith('/shop/')?location.pathname.slice(6):''
 const invite=reg&&!signupOptions.open_signup?input('invite','試用邀請碼','','text','required maxlength="100" autocomplete="off"'):''
 const account=reg?input('owner','店主名稱','','text','required maxlength="80" autocomplete="name"')+input('email','店舖帳戶電郵','','email','required maxlength="254" autocomplete="username" autocapitalize="none" spellcheck="false"')+input('name','店舖名稱','','text','required maxlength="80" autocomplete="organization"'):
 input('user','登入電郵、店舖或員工帳號',slug,'text','required maxlength="254" autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="name@example.com 或 mystore_alex"')
 const password=passwordField('pw',reg?'密碼（最少 10 個字元）':'密碼','required minlength="10" maxlength="200" autocomplete="'+(reg?'new':'current')+'-password"')
 const security=reg?passwordField('again','再次輸入密碼','required maxlength="200" autocomplete="new-password"'):
 '<div class="login-factor" hidden>'+input('code','認證碼或一次性復原碼','','text','maxlength="80" autocomplete="one-time-code" autocapitalize="none"')+btn('accountRecovery','遺失認證器及復原碼？','ghost small')+'</div>'
 modal(reg?'建立免費帳戶':'登入 Tallymint',
 (reg?sub(signupOptions.open_signup?('免費試用 '+(signupOptions.policy?.trial_days||signupOptions.pilot_days||14)+' 日，毋須信用卡。每個信箱每 365 日可試用一次。'):'請輸入管理員提供的邀請碼，試用期限以邀請為準。')+invite+
  '<div class="registration-fields">'+account+password+security+'</div>'+(signupOptions.open_signup&&signupOptions.partner_promos?input('partner_code','合作推廣碼（選填）','','text','maxlength="40" autocomplete="off"')+sub('僅記錄推廣來源，不影響試用或價格。'):'')+sub('店舖網址會自動建立，之後用登入電郵登入。'):account+password+security)+
 (reg?emailChoices()+registrationNotice:'')+submit(reg?'建立免費帳戶':'登入')+line(btn(reg?'login':'register',reg?'返回登入':'免費註冊','ghost small')+(!reg?btn('forgot','忘記密碼？','ghost small')+btn('accountRecovery','帳戶復原協助','ghost small'):''),'login-links')+(!reg?legalLinks:''),async f=>{
  let r
  if(reg){
   check(f.pw===f.again&&f.pw.length>=10,'兩次密碼必須一致，最少 10 個字元')
   let data=blank(clean(f.name));data.ownerName=clean(f.owner)
   try{r=await cloud('/api/register','POST',{password:f.pw,email:f.email.trim(),invite:(f.invite||'').trim(),partner_code:(f.partner_code||'').trim(),...selectedEmails(f),file:{format:'Tallymint-2',data}})}
   catch(err){if(err.status===409&&(err.data?.code==='shop_name_taken'||err.message.includes('店舖名稱已被使用'))){const name=$('dialog [name=name]');name?.setAttribute('aria-invalid','true');name?.addEventListener('input',()=>name.removeAttribute('aria-invalid'),{once:true});throw Error('此店舖名稱已被使用。請修改「店舖名稱」後再提交；其他資料已保留。')}throw err}
  }else{
   try{r=await cloud('/api/login','POST',{user:f.user.trim().toLowerCase(),password:f.pw,code:(f.code||'').trim()})}
   catch(err){
    if(err.data?.mfa_required){
     const factor=$('.login-factor')
     if(!factor)return
     const first=factor.hidden
     factor.hidden=false
     const code=$('dialog [name=code]')
     code.focus();code.select()
     if(first)return
    }
    throw err
   }
  }
  await enterLogin(r,f.pw)
 },{registration:reg})
 if(!reg){
  $('dialog [name=user]').oninput=()=>{
   $('.login-factor').hidden=true
   $('dialog [name=code]').value=''
  }
 }
}
function recoveryProgress(stage,requiresMfa=false){
 const labels=requiresMfa?['電郵驗證','雙重認證','新密碼','完成']:['電郵驗證','新密碼','完成'];
 const active=stage==='email'?0:stage==='mfa'?1:stage==='password'?labels.length-2:labels.length-1;
 return '<ol class="recovery-progress" aria-label="重設密碼進度">'+labels.map((label,i)=>{
  const done=i<active||stage==='complete',current=i===active&&!done;
  return '<li class="'+(done?'passed':current?'current':'')+'"'+(current?' aria-current="step"':'')+'><span class="recovery-dot" aria-hidden="true">'+(done?'✓':i+1)+'</span><span>'+label+(done?'<span class="recovery-sr"> 已完成</span>':'')+'</span></li>';
 }).join('')+'</ol>';
}
function recoveryPassed(label){
 return '<p class="recovery-passed" role="status"><span aria-hidden="true">✓</span> <span class="recovery-label">'+label+'</span></p>';
}
function recoveryHelp(){
 const email=signupOptions.support_email;
 const contact=typeof email==='string'&&email?'<p class="wrap"><a href="mailto:'+esc(encodeURIComponent(email))+'">'+esc(email)+'</a></p>':sub('客服電郵暫未設定，請使用你原有的 Tallymint 客服電郵渠道。');
 return modal('帳戶復原協助',sub('如已無法使用登入電郵，或遺失認證器及所有復原碼，請電郵聯絡客服。員工請聯絡店主。')+contact+
  sub('請提供店舖名稱或帳號及問題描述，不要傳送密碼、驗證碼、復原碼或客戶資料。客服需核實身分，並不保證可復原帳戶。')+btn('forgot','返回重設密碼','primary wide')+btn('login','返回登入','ghost wide'));
}
function forgot(prefill=''){
 return modal('忘記密碼？',recoveryProgress('email')+
  sub('請輸入已驗證的店舖登入電郵。員工請聯絡店主；舊版未升級帳戶不支援重設密碼。')+
  input('email','登入電郵',prefill,'email','required maxlength="254" autocomplete="email" autocapitalize="none" spellcheck="false"')+
  submit('發送驗證碼')+btn('accountRecovery','無法使用登入電郵？電郵聯絡客服','ghost wide')+btn('login','返回登入','ghost wide'),async f=>{
   const form=$('dialog form'),email=f.email.trim(),result=await cloud('/api/auth/password/reset/request','POST',{email});
   if($('dialog form')!==form)return;
   check(result.ok&&typeof result.challenge==='string'&&result.challenge.length===43,'未能開啟重設密碼程序，請重試');
   resetEmailCode(result.challenge,email);
  });
}
function resetEmailCode(challenge,email){
 return modal('驗證電郵',recoveryProgress('email')+
  sub(signupOptions.preview_mail?'本機測試：請在伺服器 [TEST MAIL] 輸出查看驗證碼。':'如帳戶符合資格，驗證碼會寄到 '+esc(email)+'。請查看收件箱及垃圾郵件。')+
  sub('驗證碼為 8 位數字，10 分鐘內有效，只可使用一次。')+
  '<div class="recovery-code">'+input('email_code','電郵驗證碼','','text','required maxlength="8" pattern="[0-9]{8}" inputmode="numeric" autocomplete="one-time-code" spellcheck="false"')+'</div>'+
  submit('驗證電郵')+btn('forgot','重新索取驗證碼','ghost wide')+btn('accountRecovery','收不到驗證碼？電郵聯絡客服','ghost wide'),async f=>{
   const form=$('dialog form'),result=await cloud('/api/auth/password/reset/verify','POST',{challenge,code:f.email_code.trim()});
   if($('dialog form')!==form)return;
   check(result.ok&&typeof result.mfa_required==='boolean'&&typeof result.token==='string'&&result.token.length===43,'未能確認驗證結果，請重新索取驗證碼');
   if(result.mfa_required)resetMfaCode(result.token);
   else resetNewPassword(result.token,false);
  });
}
function resetMfaCode(token){
 return modal('雙重身分驗證',recoveryProgress('mfa',true)+recoveryPassed('電郵驗證成功')+
  sub('請輸入認證器的驗證碼，或一個未使用的一次性復原碼。請於 5 分鐘內完成。')+
  input('mfa_code','認證碼／復原碼','','text','required maxlength="64" autocomplete="one-time-code" autocapitalize="none" spellcheck="false"')+
  submit('確認雙重認證')+btn('accountRecovery','遺失認證器及復原碼？電郵聯絡客服','ghost wide')+btn('forgot','重新開始','ghost wide'),async f=>{
   const form=$('dialog form'),result=await cloud('/api/auth/password/reset/mfa','POST',{token,code:f.mfa_code.trim()});
   if($('dialog form')!==form)return;
   check(result.ok&&typeof result.token==='string'&&result.token.length===43,'未能確認驗證結果，請重新開始');
   resetNewPassword(result.token,true);
  });
}
function resetNewPassword(token,requiresMfa){
 return modal('設定新密碼',recoveryProgress('password',requiresMfa)+recoveryPassed('電郵驗證成功')+(requiresMfa?recoveryPassed('雙重認證成功'):'')+
  sub('身分已核實。請於 5 分鐘內設定新密碼。')+
  passwordField('pw','新密碼（至少 10 個字元）','required minlength="10" maxlength="200" autocomplete="new-password"')+
  passwordField('again','再次輸入新密碼','required minlength="10" maxlength="200" autocomplete="new-password"')+
  submit('重設密碼')+btn('forgot','重新開始','ghost wide'),async f=>{
   check(f.pw===f.again&&f.pw.length>=10,'兩次密碼必須一致，最少 10 個字元');
   const result=await cloud('/api/auth/password/reset/confirm','POST',{token,new_password:f.pw});
   check(result.ok===true,'未能確認密碼重設結果，請重新登入核對');
   session=null;memoryPending.clear();d=demoShop();reset();
   return modal('密碼已成功重設',recoveryProgress('complete',requiresMfa)+recoveryPassed('新密碼設定成功')+
    sub('店舖資料保持不變，原有店主登入已登出。請使用新密碼重新登入。')+
    btn('login','返回登入','primary wide'));
  });
}
async function resumeSession(){let meta=await cloud('/api/auth/session');if(!meta.managed||!meta.email_verified)return false;const slug=(location.pathname||'').startsWith('/shop/')?location.pathname.slice(6):'';if(slug&&slug!==meta.user)return false;let r=await cloud('/api/shop');if(r.file.user!==meta.user||!isManaged(r.file))return false;await enterLogin({...r,entitlement:meta.entitlement},'');return true}
function restore(){modal('匯入舊版店舖至雲端','<p class="info">選擇舊版 Tallymint 加密備份，解密後上傳至新雲端帳號。舊裝置資料不會自動刪除，請完成後只使用雲端帳號接單。</p><label>舊版加密備份 JSON<input type="file" required name="file" accept=".json"></label>'+input('pw','舊版密碼','','password','required maxlength="200"')+input('user','新的雲端帳號')+input('email','聯絡電郵（必須用於驗證及帳戶通知）','','email','required maxlength="254"')+input('invite','試用邀請碼','','text','required maxlength="100"')+registrationNotice+submit('匯入並建立雲端帳號'),async f=>{
check(f.file.size<100000000,'備份檔案過大');let old=JSON.parse(await f.file.text()),opened=await decrypt(old,f.pw),user=f.user.trim().toLowerCase()
check(/^[a-z0-9_.-]{2,40}$/.test(user),'帳號格式不符');for(const o of opened.data.orders)delete o.portal;let file=await seal(opened.data,opened.key,old.salt,user)
let r=await cloud('/api/register','POST',{user,password:f.pw,email:f.email.trim(),invite:f.invite.trim(),file});await enter(file,opened.key,opened.data,r)
})}
let sidebarCollapsed=false;
const sidebarGroups=[
 ['工作',[5,0,1,7]],
 ['貨品',[8]],
 ['管理',[6,2,3,4]]
];
function sidebarMarkup(){
 const viewer=session?.role==='viewer',secondary=viewer?[]:[1,4,6,7,3,2];
 const groups=sidebarGroups.map(([name,tabs])=>{
  const links=tabs.filter(j=>allowed('tab:'+j)).map(j=>{
   const label=viewer?(j===4?'我的帳號':j===0?'庫存':labels[j]):j===5?'今日':labels[j];
   return btn('tab:'+j,icon(['box','orders','cash','chart','gear','shop','settings','van','box'][j])+'<span class="nav-label">'+esc(label)+'</span>',(tab===j?'active ':'')+(secondary.includes(j)?'nav-secondary':''),'title="'+esc(label)+'" aria-label="'+esc(label)+'"'+(tab===j?' aria-current="page"':''));
  }).join('');
  return links?'<span class="nav-group" aria-hidden="true">'+name+'</span>'+links:'';
 }).join('');
 const more=btn('more',icon('more')+'<span class="nav-label">更多</span>','nav-more '+(secondary.includes(tab)?'active':''),secondary.includes(tab)?'aria-current="true" aria-label="更多店務功能，目前：'+labels[tab]+'"':'aria-label="更多店務功能"');
 const collapseLabel=sidebarCollapsed?'展開側欄':'收合側欄';
 const account=esc(merchantDisplayName());
 return brand+'<div class="sidebar-shop">'+esc(d.name)+'</div><nav aria-label="主要店務導覽">'+groups+more+'</nav><div class="asideEnd"><div class="sidebar-account">'+sub(account)+'</div>'+pill(session?(pro?pro.plan.toUpperCase()+' 方案':'雲端試用'):'互動示範')+sub(session?'手機、電腦同步':isDemo()?'獨立示範資料 · 自動保存':'示範模式')+btn(session?'backup':'register',icon(session?'download':'plus')+'<span class="nav-label">'+(session?'下載備份':'建立我的店舖')+'</span>','small sidebar-backup','title="'+(session?'下載備份':'建立我的店舖')+'" aria-label="'+(session?'下載備份':'建立我的店舖')+'"')+btn('sidebarToggle',icon('sidebar')+'<span class="nav-label">'+collapseLabel+'</span>','small sidebar-toggle','aria-label="'+collapseLabel+'" title="'+collapseLabel+'" aria-expanded="'+(!sidebarCollapsed)+'" aria-controls="merchantSidebar"')+'</div>';
}
function nameChangeValue(value,original){
 const next=clean(value);
 check(next!==original,'名稱未有變更');
 return next;
}
function displayNameEditor(field,heading,label,extra=''){
 check(allowed(field==='name'?'rename':'profile'),'目前權限無法修改名稱');
 const owner=session,shopId=d.id,original=d[field]||'',inputName=field==='name'?'name':'owner';
 modal(heading,input(inputName,label,original)+extra+
  '<p id="nameDirty" role="status">尚未修改</p><button class="primary wide" type="submit" id="nameSave" disabled>儲存</button>'+btn('close','取消','ghost wide'),async f=>{
   check(session===owner&&d.id===shopId,'店舖已切換，請重新開啟設定');
   const next=nameChangeValue(f[inputName],original);
   return update(n=>{check(n.id===shopId&&(n[field]||'')===original,'名稱已在其他裝置更新，請重新核對');n[field]=next},'名稱已儲存');
  });
 const fieldNode=$('dialog [name='+inputName+']'),save=$('#nameSave'),status=$('#nameDirty');
 fieldNode.oninput=()=>{let changed=false;try{changed=!!nameChangeValue(fieldNode.value,original)}catch{}save.disabled=!changed;status.textContent=changed?'尚未儲存':fieldNode.value.trim()===original?'尚未修改':'請輸入有效名稱'};
}
function merchantDisplayName(){
 return session?.role==='owner'?(d.ownerName||session.displayName||session.user||'店主'):(session?.displayName||session?.actor||session?.user||'示範店主');
}
function renderSidebar(){
 const aside=$('aside'),scroll=aside.querySelector?.('nav')?.scrollTop||0;
 document.body?.classList?.toggle('sidebar-collapsed',sidebarCollapsed);
 aside.innerHTML=sidebarMarkup();
 const nav=aside.querySelector?.('nav');if(nav)nav.scrollTop=scroll;
}
const labels=['開單','訂單','收支','報表','設定','總覽','客戶','寄件','庫存'],states={hold:'留貨中',unpaid:'待付款',paid:'已付款待交收',sent:'已寄出／交收',expired:'已逾期',cancelled:'已取消',refunded:'已退款'}
function render(){
const focused=document.activeElement,focusId=['find','orderFind','customerFind','shippingFind','period'].includes(focused?.id)?focused.id:null;
const caret=focusId&&focused.type==='search'?[focused.selectionStart,focused.selectionEnd]:null;
if(session?.role==='viewer'&&tab!==0&&tab!==4)tab=0;
if(document.body?.classList)document.body.classList.toggle('auth-only',isHttp()&&!session&&location.pathname!=='/demo');
renderSidebar()
$('header').innerHTML=brand+row('<div class="avatar">'+esc(Array.from(d.name)[0])+'</div><div class="who wrap"><b>'+esc(d.name)+'</b><br>'+sub(session?esc(merchantDisplayName())+' · <span id="syncState">'+esc(syncStatusText())+'</span>':'示範店舖 · 虛構資料')+'</div>','desk')+row(pill(session?(pro?pro.plan.toUpperCase():'雲端試用 '+d.serial+'/30'):'示範模式')+btn(session?'out':'login',icon('settings')+(session?'登出':'登入'),'small'))
$('main').innerHTML=(isStaff()?line(grow('<b>'+esc(d.name)+'</b> · '+roleName[session.role])+btn('workspaces','切換店舖','small'),'workspace'):'')+demoBanner()+subscriptionReminder()+(session&&session.offline?'<section id="offlineBanner" class="panel stack" role="alert"><b>離線 · 未連接到伺服器</b><br>'+sub('目前不接受交易修改。重新連線後請先核對未確認提交；系統唔會當已經同步。')+'</section>':'')+(pendingMarker()?panel('<b>有一筆提交需要核對</b>'+pendingControls(),'stack'):'')+(tab!==0&&Object.keys(cart).length?panel(line(grow('<b>尚有未完成的訂單</b><br>'+sub(sum(cartList(),i=>i.qty)+' 件 · '+dollars(cartTotal())))+btn('tab:0','返回開單','small primary'),'draft-banner'),'draft-panel'):'')+[catalog,orders,money,report,settings,overview,customers,shipping,catalog][tab]()+(tab===4?legalLinks:'')
if(tab===5)void refreshHomeOnboarding();
if(tab===0||tab===8){showTiles();$('#find').oninput=e=>{q=e.target.value;showTiles()};const sortSelect=$('#catalogSort');if(sortSelect)sortSelect.onchange=e=>{catalogSort=e.target.value;showTiles()}}
if(tab===1){
 $('#orderFind').oninput=e=>{orderPage=1;showOrders(orderQuery=e.target.value)};
 const sortSelect=$('#orderSort');if(sortSelect)sortSelect.onchange=e=>{orderSort=e.target.value;orderPage=1;showOrders(orderQuery)};
 $('#ordersFrom').onchange=e=>{ordersFrom=e.target.value;orderPage=1;showOrders(orderQuery)};
 $('#ordersUntil').onchange=e=>{ordersUntil=e.target.value;orderPage=1;showOrders(orderQuery)};
 showOrders(orderQuery);
}
if(tab===6){$('#customerFind').oninput=e=>showCustomers(customerQuery=e.target.value);const reset=$('#customerReset');if(reset)reset.onclick=()=>{customerQuery='';$('#customerFind').value='';showCustomers('');$('#customerFind').focus()};showCustomers(customerQuery)}
if(tab===7){$('#shippingFind').oninput=e=>showShipping(shippingQuery=e.target.value);const reset=$('#shippingReset');if(reset)reset.onclick=()=>{shippingQuery='';$('#shippingFind').value='';showShipping('');$('#shippingFind').focus()};showShipping(shippingQuery)}
if(tab===2||tab===3)$('#period').onchange=e=>{period=e.target.value||day().slice(0,7);reportRange=null;render()}
if(focusId){const field=$('#'+focusId);field?.focus?.({preventScroll:true});if(caret&&field?.type==='search')field.setSelectionRange?.(...caret)}
}
function title(t,desc,actions=''){
 const heading='<div class="section-name"><h1>'+t+'</h1>'+(desc?'<p class="muted">'+desc+'</p>':'')+'</div>'
 return '<div class="title page-'+tab+'">'+heading+(actions?row(actions,'page-actions'):'')+'</div>'
}
function stats(list){return '<div class="stats">'+list.map(([i,l,v,a],j)=>btn(a,'<span class="glyph" style="background:'+['#dcf5e7','#fff1cc','#def2f0','#ffe7d8'][j]+';color:'+['#126247','#98580f','#18665c','#a44427'][j]+'">'+icon(i)+'</span><div>'+sub(l)+'<b>'+v+'</b></div>','stat')).join('')+'</div>'}
const sum=(a,fn)=>a.reduce((v,x)=>v+fn(x),0),cartList=()=>Object.entries(cart).map(([k,n])=>({...d.items.find(x=>x.id===k),qty:n})),cartTotal=()=>sum(cartList(),i=>i.qty*i.price)
function customerSummary(shop){const groups=new Map(),paid=new Set(shop.orders.filter(o=>['paid','sent'].includes(o.state)).map(o=>o.id));for(const o of shop.orders){if(!o.customer||o.customer==='已刪除')continue;let key=o.customer.trim().toLowerCase(),g=groups.get(key);if(!g){g={key,name:o.customer,orders:[],latest:0,received:0,waiting:0};groups.set(key,g)}g.orders.push(o);g.latest=Math.max(g.latest,o.at);if(paid.has(o.id))g.received+=o.total;if(['hold','unpaid'].includes(o.state))g.waiting++}return [...groups.values()].sort((a,b)=>b.latest-a.latest)}
function crmEnabled(){return session?.role!=='viewer'&&!!((!session&&location.pathname==='/demo')||(session?.managed&&signupOptions.customers))}
function crmVisible(){return crmEnabled()||!!(session?.managed&&d.customers?.length)}
function customerMatches(c,query){
 const hay=[c.name,c.instagram,c.phone,c.email,c.id,...(c.tags||[])].join(' ').toLowerCase(),digits=String(c.phone||'').replace(/\D/g,'');
 return query.trim().toLowerCase().split(/\s+/).filter(Boolean).every(w=>hay.includes(w)||(w.length>1&&w.startsWith('@')&&hay.includes(w.slice(1)))||(/^\+?[\d()-]+$/.test(w)&&/\d/.test(w)&&digits.includes(w.replace(/\D/g,''))));
}
function customerOptions(query='',selected=''){
 const rows=(d.customers||[]).filter(c=>!c.archived&&(c.id===selected||customerMatches(c,query))).sort((a,b)=>a.name.localeCompare(b.name,'zh-HK'));
 const visible=rows.slice(0,100);const chosen=rows.find(c=>c.id===selected);if(chosen&&!visible.includes(chosen))visible.push(chosen);
 return '<option value="">散客（不建立客戶）</option><option value="__new__">＋ 新增客戶</option>'+visible.map(c=>'<option value="'+esc(c.id)+'">'+esc([c.name,c.instagram,c.phone].filter(Boolean).join(' · ')+' · '+c.id)+'</option>').join('');
}
function customerPicker(direct=false){
 if(!crmEnabled())return input('customer','客人稱呼或帳號',direct?'散客':'');
 return '<section class="panel stack"><h3>客戶資料</h3>'+input('customerSearch','搜尋客戶（姓名、IG 或電話）','','search','maxlength="164" autocomplete="off"')+
 '<label>選擇客戶<select name="customerPick">'+customerOptions()+'</select></label>'+input('customer','客戶姓名／稱呼',direct?'散客':'')+
 '<div id="newCustomerFields" class="stack" hidden>'+
 input('newInstagram','IG 帳號（選填）','','text','maxlength="80"')+input('newPhone','電話／WhatsApp（選填）','','tel','maxlength="24"')+
 input('newEmail','電郵（選填）','','email','maxlength="254"')+input('newShippingName','常用收件人（選填）','','text','maxlength="80"')+
 input('newShippingAddress','常用寄件地址／取件點（選填）','','text','maxlength="240"')+input('newNote','客戶備註（選填）','','text','maxlength="500"')+
 '<div id="customerMatchWarning" role="status"></div>'+sub('確認開單時一併建立客戶；未填的常用寄件資料會採用本單資料。')+'</div>'+
 sub('搜尋或選擇客戶會帶入寄件資料；本單可以獨立修改。最多顯示 100 位相符客戶。')+'</section>';
}
function checkoutCustomer(n,f){
 if(!crmEnabled()||!f.customerPick)return null;
 if(f.customerPick==='__new__'){
  const near=similarCustomers(n,{name:f.customer,instagram:f.newInstagram,phone:f.newPhone||f.tel,email:f.newEmail});
  if(near.length)check(f.keepDistinct,'同店有相似客戶，請先核對並確認保留獨立客戶檔案');
  return saveCustomer(n,null,{name:f.customer,instagram:f.newInstagram,phone:f.newPhone||f.tel,email:f.newEmail,note:f.newNote,shippingName:f.newShippingName||f.receiver,shippingAddress:f.newShippingAddress||f.where}).id;
 }
 const customer=(n.customers||[]).find(c=>!c.archived&&c.id===f.customerPick);
 check(customer,'客戶已更改或封存，請重新選擇');return customer.id;
}
function bindCustomerPicker(form,defaultName=''){
 const picker=form.querySelector('[name=customerPick]');if(!picker||!crmEnabled())return ()=>{};
 const search=form.querySelector('[name=customerSearch]'),newFields=form.querySelector('#newCustomerFields'),name=form.querySelector('[name=customer]');
 const field=n=>form.querySelector('[name='+n+']'),warning=form.querySelector('#customerMatchWarning');
 const profile=()=> (d.customers||[]).find(c=>!c.archived&&c.id===picker.value);
 const automatic={};
 function clearShipping(){for(const k of ['receiver','tel','where']){const el=field(k);if(el){el.value='';delete automatic[k]}}}
 function shipping(overwrite=false){
  if(field('ship')?.value==='自取')return;
  const c=profile(),isNew=picker.value==='__new__';if(!c&&!isNew)return;
  const values=c?{receiver:c.shippingName||c.name,tel:c.phone,where:c.shippingAddress}:{receiver:field('newShippingName').value||name.value,tel:field('newPhone').value,where:field('newShippingAddress').value};
  for(const [k,v] of Object.entries(values)){const el=field(k);if(el&&!el.disabled&&(overwrite||!el.value||el.value===automatic[k])){el.value=v||'';automatic[k]=el.value}}
 }
 function refresh(){const chosen=picker.value;picker.innerHTML=customerOptions(search.value,chosen);picker.value=chosen}
 function mode(){const isNew=picker.value==='__new__',c=profile();newFields.hidden=!isNew;newFields.querySelectorAll('input').forEach(x=>x.disabled=!isNew);name.readOnly=!!c}
 function matches(){if(!warning)return;if(picker.value!=='__new__'){warning.innerHTML='';return}const near=similarCustomers(d,{name:name.value,instagram:field('newInstagram')?.value||'',phone:field('newPhone')?.value||field('tel')?.value||'',email:field('newEmail')?.value||''},null);warning.innerHTML=near.length?sub('同店有 '+near.length+' 個相似檔案：'+near.slice(0,3).map(c=>esc(c.name)).join('、'))+'<label><input type="checkbox" name="keepDistinct" required> 已核對，保留建立獨立客戶檔案</label>':''}
 search.addEventListener('input',refresh);
 let previous=picker.value;
 picker.addEventListener('change',()=>{
  if(previous!==picker.value){
   if(previous){name.value='';clearShipping()}
   if(picker.value==='__new__'&&name.value===defaultName)name.value='';
   if(!picker.value&&!name.value)name.value=defaultName;
   if(previous==='__new__')newFields.querySelectorAll('input').forEach(x=>x.value='');
   const c=profile();if(c){name.value=c.name;shipping(true)}
  }
  previous=picker.value;mode();matches();
 });
 newFields.addEventListener('input',()=>{shipping(false);matches()});name.addEventListener('input',()=>{shipping(false);matches()});
 field('tel')?.addEventListener('input',matches);
 refresh();mode();matches();return shipping;
}

function crmDialog(id,orderId){
 check(crmEnabled(),'目前未開放客戶修改');
 const order=orderId?d.orders.find(o=>o.id===orderId):null;
 check(!orderId||(order&&!order.customerId&&order.customer!=='已刪除'),'此訂單已連結客戶或已清除客戶資料');
 const c=id?(d.customers||[]).find(x=>x.id===id):order?{name:order.customer,instagram:order.customer.startsWith('@')?order.customer:'',phone:order.address?.tel||'',shippingName:order.address?.name||'',shippingAddress:order.address?.where||''}:null;check(!id||c,'找不到客戶');
 const original=c?structuredClone(c):null,owner=session,shopId=d.id;
 let body=(order?sub('由訂單 '+esc(orderNo(order))+' 建立客戶檔案。請確認資料；只連結這張訂單，不會合併其他同名客戶。'):'')+input('name','客戶名稱',c?.name||'')+
 input('instagram','Instagram 帳號（選填）',c?.instagram||'','text','maxlength="80"')+
 input('phone','WhatsApp／電話（選填）',c?.phone||'','tel','maxlength="24"')+
 input('email','電郵（選填）',c?.email||'','email','maxlength="254"')+
 input('shippingName','常用收件人（選填）',c?.shippingName||'','text','maxlength="80"')+
 input('shippingAddress','常用寄件地址／取件點（選填）',c?.shippingAddress||'','text','maxlength="240"')+
 input('tags','客戶標籤（逗號分隔）',(c?.tags||[]).join('，'),'text','maxlength="249"')+
 '<div id="customerMatchWarning" role="status"></div>'+
 input('note','備註（選填）',c?.note||'','text','maxlength="500"')+
 (order?'':select('status','狀態',['使用中','已封存'],c?.archived?'已封存':'使用中'))+
 sub('只保存店務所需資料。修改不會重寫歷史訂單的收件人或稱呼。封存後不能用於新訂單。')+submit('儲存客戶');
 modal(id?'修改客戶':'新增客戶',body,async f=>{
  if(similarCustomers(d,f,id).length)check(f.keepDistinct,'請確認同名或聯絡資料相似的客戶仍需保留獨立檔案');
  check(owner===session&&d.id===shopId,'店舖已切換，請重新開啟客戶資料');
  await update(n=>{check(n.id===shopId&&(!id||mergeEqual((n.customers||[]).find(x=>x.id===id),original)),'客戶資料已更新，請重新開啟核對');return orderId?customerFromOrder(n,orderId,f):saveCustomer(n,id,{...f,archived:f.status==='已封存'})},'已儲存客戶');});
 const form=$('dialog form'),warning=$('#customerMatchWarning');
 function matches(){
  const near=similarCustomers(d,Object.fromEntries(new FormData(form)),id);
  warning.innerHTML=near.length?sub('同店有 '+near.length+' 個相似檔案：'+near.slice(0,3).map(c=>esc(c.name)).join('、'))+
   '<label><input type="checkbox" name="keepDistinct" required> 已核對，保留獨立客戶檔案</label>':'';
 }
 form.addEventListener('input',e=>{if(['name','instagram','phone','email'].includes(e.target.name))matches()});
 matches();
}
function crmDetail(key,page=1){
 check(crmVisible()&&session?.role!=='viewer','目前權限無法查看客戶紀錄');
 const g=crmGroups(d).find(row=>row.key===key);check(g,'找不到客戶');
 const c=g.profile;
 let body=c?sub('客戶編號：'+esc(c.id)+(c.archived?' · 已封存':''))+panel(line('IG 帳號'+grow(esc(c.instagram||'未填寫')))+line('電話／WhatsApp'+grow(esc(c.phone||'未填寫')))+line('電郵'+grow(esc(c.email||'未填寫')))+line('常用收件人'+grow(esc(c.shippingName||'未填寫')))+line('常用寄件地址'+grow(esc(c.shippingAddress||'未填寫')))+line('備註'+grow(esc(c.note||'未填寫'))),'stack')+(crmEnabled()?btn('crmEdit:'+c.id,'修改資料','primary small')+(c.archived?btn('crmRestore:'+c.id,'恢復使用','small'):btn('crmArchive:'+c.id,'封存客戶','small warn'))+btn('clearCustomer:'+c.id,'清除客戶檔案資料','small warn'):''):sub('未建立客戶檔案，只顯示這張訂單。')+(crmEnabled()?btn('crmFromOrder:'+g.orders[0].id,'建立客戶檔案','primary small'):'');
 if(c&&!c.archived&&crmEnabled()&&(c.shippingName||c.phone||c.shippingAddress))body+=btn('crmShippingCopy:'+c.id,icon('copy')+' 複製常用交收資料','small');
 if(c?.tags?.length)body+=sub(c.tags.map(t=>'#'+esc(t)).join(' '));
 body+=line('最後收齊款項日（香港）<b>'+esc(g.lastPurchase||'未有購買')+'</b>')+
  sub('已收齊款項且未全額退款 '+g.paidCount+' 張'+(c&&g.paidCount>=2?' · 回頭客':''))+
  line('待收尾數<b>'+dollars(g.due)+'</b>');
 const dueByOrder=new Map(g.outstanding.map(({o,due})=>[o.id,due]));
 body+=line('累計實收<b>'+dollars(g.received)+'</b>')+line('淨實收<b>'+dollars(g.net)+'</b>')+line('已交付淨消費<b>'+dollars(g.spent)+'</b>');
 body+=sub('待收款 '+g.waiting+' 張 · 已付款待交收 '+g.delivery+' 張');
 const history=[...g.orders].sort((a,b)=>b.at-a.at||a.id.localeCompare(b.id)),pageSize=25,pages=Math.max(1,Math.ceil(history.length/pageSize));
 page=Math.min(pages,Math.max(1,Number.isSafeInteger(page)?page:1));
 const start=(page-1)*pageSize,visible=history.slice(start,start+pageSize);
 body+='<h3 id="crmOrderHistory" tabindex="-1">歷史訂單（'+history.length+' 張）</h3>'+sub(history.length?'最新訂單優先 · 顯示第 '+(start+1)+'–'+(start+visible.length)+' 張':'');
 body+=visible.map(o=>line(grow(esc(orderNo(o))+' · '+day(o.at)+'<br>'+sub(esc(orderStatus(o))+(dueByOrder.has(o.id)?' · 待收 '+dollars(dueByOrder.get(o.id)):'')))+dollars(o.total)+btn('crmOrder:'+o.id,'查看訂單','small','data-customer="'+esc(key)+'" data-page="'+page+'"'))).join('')||empty('未有訂單');
 if(pages>1)body+=row(btn('crmHistory:'+key,'上一頁','small',page===1?'disabled':'data-page="'+(page-1)+'"')+sub('第 '+page+' / '+pages+' 頁')+btn('crmHistory:'+key,'下一頁','small',page===pages?'disabled':'data-page="'+(page+1)+'"'));
 modal(g.name,body);
}
function crmShippingCopy(id){
 check(crmEnabled(),'目前未開放客戶資料複製');
 const customer=(d.customers||[]).find(c=>c.id===id&&!c.archived);
 check(customer,'找不到使用中的客戶');
 check(customer.shippingName||customer.phone||customer.shippingAddress,'未有常用交收資料');
 const owner=session,shopId=d.id;
 const shippingText=c=>['收件人：'+(c.shippingName||c.name),c.phone?'電話：'+c.phone:'',c.shippingAddress?'地址／取件點：'+c.shippingAddress:''].filter(Boolean).join('\n');
 const value=shippingText(customer);
 modal('複製常用交收資料',sub('請先核對收件人、電話及地址。只複製至剪貼簿，不會自動發送。')+'<label>交收資料<textarea rows="5" readonly>'+esc(value)+'</textarea></label>'+submit('確認複製')+btn('crmDetail:'+id,'返回客戶','ghost wide'),async()=>{
  const latest=(d.customers||[]).find(c=>c.id===id&&!c.archived);
  check(session===owner&&d.id===shopId&&crmEnabled()&&latest&&shippingText(latest)===value,'客戶資料已更新，請重新核對');
  await copy(value,false);
 });
}
function customerArchiveDialog(id,archived){
 check(crmEnabled(),'目前未開放客戶修改');const c=(d.customers||[]).find(x=>x.id===id);check(c,'找不到客戶');
 const pendingCount=d.orders.filter(o=>o.customerId===id&&pending(o)).length;
 if(archived&&pendingCount)return modal('封存客戶',sub('此客戶仍有 '+pendingCount+' 張未完成訂單（留貨、待付款或已付款待交收），請先完成或取消訂單再封存。')+btn('crmDetail:'+id,'返回客戶','wide'));
 modal(archived?'封存客戶':'恢復客戶',sub(archived?'封存後不能用於新訂單；舊訂單、交易紀錄及送貨資料會保留，可日後恢復。':'恢復後可再次用於新訂單及查詢；歷史訂單不會改變。')+submit(archived?'確認封存':'確認恢復'),async()=>{
  await update(n=>{check(mergeEqual((n.customers||[]).find(x=>x.id===id),c),'客戶檔案已更新，請重新核對');return setCustomerArchived(n,id,archived)},archived?'已封存客戶':'已恢復客戶',true,false);
 });
}
function clearCustomerDialog(id){
 check(crmEnabled(),'目前未開放客戶修改');const c=(d.customers||[]).find(x=>x.id===id);check(c,'找不到客戶');
 check(!d.orders.some(o=>o.customerId===id&&pending(o)),'此客戶仍有未完成訂單，請先處理');
 modal('清除客戶檔案資料',sub('此操作會清除姓名、聯絡、常用地址及備註，並封存客戶檔案。保留客戶編號及歷史交易關聯；原訂單寄件資料需另行清除，舊備份亦需分開處理。')+
 input('confirm','請輸入「清除」確認')+submit('確認清除'),f=>{check(f.confirm==='清除','請輸入「清除」確認');return update(n=>{check(mergeEqual((n.customers||[]).find(x=>x.id===id),c),'客戶檔案已更新，請重新核對');return clearCustomerProfile(n,id)},'已清除客戶檔案資料',true,false)});
}
const customerColumns={name:'名稱',instagram:'Instagram',phone:'電話',email:'電郵',shippingName:'常用收件人',shippingAddress:'常用寄件地址',note:'備註',tags:'標籤'};
function customerImport(){
 check(session?.managed&&session.role==='owner'&&crmEnabled(),'只有店主可匯入客戶');
 const shop=d.id;
 modal('匯入客戶 CSV',sub('只新增獨立檔案，不覆蓋現有客戶或連結歷史訂單。請確認有權使用這些資料。')+
  '<label>UTF-8 CSV<input name="file" type="file" accept=".csv,text/csv" required></label>'+submit('下一步：對應客戶欄位'),async f=>{
   check(f.file.size<2000000,'檔案過大');
   const source=parseImportCSV(await f.file.text());
   modal('對應客戶欄位',Object.entries(customerColumns).map(([key,label])=>'<label>'+label+
    '<select name="'+key+'" '+(key==='name'?'required':'')+'><option value="">不匯入</option>'+
    source.columns.map((c,j)=>'<option value="'+j+'" '+(c===label?'selected':'')+'>'+esc(c)+'</option>').join('')+'</select></label>').join('')+
    submit('預覽客戶'),mapping=>{
     check(shop===d.id&&session?.role==='owner','店舖已變更');
     const columns=Object.values(mapping).filter(v=>v!=='');
     check(columns.length===new Set(columns).size,'每欄只可對應一次');
     const base=d.customers||[],preview=previewCustomerCSV(d,source,mapping);
     modal('確認匯入客戶',sub('新增 '+preview.customers.length+' 位 · 疑似重複 '+preview.duplicates+' 位 · 錯誤 '+preview.errors+' 筆')+
      '<div style="max-height:45vh;overflow:auto">'+preview.lines.map(lineText=>sub(esc(lineText))).join('')+'</div>'+
      (preview.errors?sub('請修正原檔後再試。本批不會匯入。'):
       '<label><input type="checkbox" required name="consent"> 我獲授權使用這些資料，並已核對相似檔案，確認全部建立為獨立客戶。</label>'+submit('確認新增客戶')),
      values=>update(n=>{
       check(!preview.errors&&values.consent&&shop===n.id&&session?.role==='owner'&&crmEnabled()&&mergeEqual(n.customers||[],base),'客戶資料或權限有變，請重新預覽');
       n.customers=[...base,...preview.customers];
      },'已新增客戶',true,false));
    });
  });
}
function crmPage(){
 return title('客戶管理','',(crmEnabled()?btn('crmEdit','新增客戶','primary small'):'')+(session?.role==='owner'&&crmEnabled()?btn('customerImport','匯入客戶 CSV','small'):'')+(session?.role==='owner'&&d.customers?.length?btn('customerExport','匯出客戶 CSV','small'):''))+panel(sub(crmEnabled()?'可直接修改客戶資料；未連結的舊訂單可建立客戶檔案，不會自動合併同名客人。':'目前只可查看客戶資料。完整 CRM 尚未啟用。')+'<input type="search" id="customerFind" aria-label="搜尋客戶" value="'+esc(customerQuery)+'" placeholder="搜尋名稱、IG、電話或客戶 ID"><button type="button" id="customerReset" class="small ghost">清除搜尋</button><small id="customerCount" role="status"></small><div id="customerRows" class="stack"></div>','stack');
}
function showCrm(q){
 const needle=q.trim().toLowerCase(),allCrm=crmGroups(d),groups=allCrm.filter(g=>g.profile?customerMatches(g.profile,needle):[g.key,g.name].join(' ').toLowerCase().includes(needle));
 $('#customerCount').textContent=groups.length+' 項紀錄';
 $('#customerRows').innerHTML=groups.map(g=>line(grow('<b>'+esc(g.name)+'</b>'+(g.profile&&g.paidCount>=2?pill('回頭客'):'')+'<br>'+sub((g.profile?(g.profile.archived?'已封存':'已建立客戶'):'未建立客戶檔案')+' · '+g.orders.length+' 張訂單')+(g.profile?'<br>'+sub(esc([g.profile.instagram,g.profile.phone].filter(Boolean).join(' · '))):''))+grow(dollars(g.net))+('<div class="stack">'+btn('crmDetail:'+g.key,'查看紀錄','small')+(crmEnabled()?(g.profile?btn('crmEdit:'+g.profile.id,'修改資料','small primary'):btn('crmFromOrder:'+g.orders[0].id,'建立客戶檔案','small primary')):'')+'</div>'),'pad')).join('')||empty(allCrm.length?'未有符合搜尋的客戶紀錄。請清除搜尋或再試另一個關鍵字。':'未有客戶紀錄。'+(crmEnabled()?'可按「新增客戶」建立客戶檔案。':'請先建立客戶資料。'))+(allCrm.length?btn('customerReset','清除搜尋','primary'):crmEnabled()?btn('crmEdit','新增客戶','primary')+(session?.role==='owner'?btn('customerImport','匯入客戶 CSV','small'):''):btn('tab:0','查看可售貨品','small'));
}
function customers(){if(crmVisible())return crmPage();return title('客戶管理','')+panel(line('<h3>客戶紀錄</h3>'+pill(customerSummary(d).length+' 組'))+sub('按訂單上的稱呼或帳號分組，並非已核實的客戶身分。同名客人可能不同，請查看原單核對。'+(session?.managed?' 完整 CRM 尚未啟用，暫不可修改客戶檔案。':''))+'<input type="search" id="customerFind" aria-label="搜尋客戶" value="'+esc(customerQuery)+'" placeholder="搜尋客人稱呼或帳號"><button type="button" id="customerReset" class="small ghost">清除搜尋</button><small id="customerCount" role="status"></small><div id="customerRows" class="stack"></div>','stack')}
function showCustomers(q){if(crmVisible())return showCrm(q);let groups=customerSummary(d).filter(g=>g.key.includes(q.trim().toLowerCase()));$('#customerCount').textContent=groups.length+' 組相符稱呼或帳號';$('#customerRows').innerHTML=groups.map(g=>line(grow('<b>'+esc(g.name)+'</b><br>'+sub(g.orders.length+' 張訂單 · 最近 '+day(g.latest)))+grow('<b>'+dollars(g.received)+'</b><br>'+sub('此稱呼下的已收款未退款訂單'))+btn('customer:'+g.orders[0].id,'查看紀錄','small'),'pad')).join('')||empty(customerSummary(d).length?'未有符合搜尋的客戶紀錄。請清除搜尋或再試另一個關鍵字。':'未有客戶紀錄。')}
function shipping(){let paid=d.orders.filter(readyToDispatch),sent=d.orders.filter(o=>o.state==='sent');return title('寄件及交收','',btn('pickList:'+(['shipping','pickup'].includes(shippingFilter)?shippingFilter:'all'),'備貨清單','primary small')+((session?.managed||!session&&location.pathname==='/demo')&&shippingFilter!=='sent'&&paid.length?btn('bulkDispatch','批量登記交收','small'):''))+stats([['van','已付款待交收（寄件）',paid.filter(o=>o.ship!=='自取').length,'shipfilter:shipping'],['clock','已付款待交收（自取）',paid.filter(o=>o.ship==='自取').length,'shipfilter:pickup'],['box','已交收',sent.length,'shipfilter:sent'],['orders','全部待處理',paid.length,'shipfilter:pending']])+panel('<div class="filters">'+[['pending','待處理'],['shipping','已付款待交收（寄件）'],['pickup','已付款待交收（自取）'],['sent','已寄出／交收']].map(([k,l])=>btn('shipfilter:'+k,l,shippingFilter===k?'active small':'small','aria-pressed="'+(shippingFilter===k)+'"')).join('')+'</div><input id="shippingFind" type="search" aria-label="搜尋交收訂單" value="'+esc(shippingQuery)+'" placeholder="搜尋訂單編號、客人、電話、運單或貨號"><button type="button" id="shippingReset" class="small ghost">清除搜尋</button><small role="status" id="shippingCount"></small><div id="shippingRows" class="stack"></div>','stack')}
let shippingFilter='pending',shippingQuery='';
function trackingCopyButton(o){return o.ship!=='自取'&&o.tracking&&o.state==='sent'?btn('copyTracking:'+o.id,icon('copy')+' 複製運單','small'):''}
function shippingRows(q){let needle=q.trim().toLowerCase();return d.orders.filter(o=>(shippingFilter==='sent'?o.state==='sent':readyToDispatch(o)&&(shippingFilter==='pending'||(shippingFilter==='pickup'?o.ship==='自取':o.ship!=='自取')))&&[orderNo(o),o.customer,o.tracking,o.ship,o.address?.name,o.address?.tel,...o.lines.flatMap(l=>[itemText(l),l.sku])].join(' ').toLowerCase().includes(needle)).sort((a,b)=>shippingFilter==='sent'?b.at-a.at:a.at-b.at)}
function showShipping(q){let rows=shippingRows(q),baseEmpty=shippingRows('').length===0;$('#shippingCount').textContent=rows.length+' 張 · '+(shippingFilter==='sent'?'最近開單優先':'最早開單優先');$('#shippingRows').innerHTML=rows.map(o=>line(grow('<b>'+esc(orderNo(o))+' · '+esc(o.customer)+'</b><br>'+sub(day(o.at)+' · '+esc(o.ship)+(o.tracking?' · '+esc(o.tracking):''))+'<br>'+sub(o.lines.reduce((s,l)=>s+l.qty,0)+' 件貨品'))+btn('order:'+o.id,'詳情','small')+trackingCopyButton(o)+(o.state==='paid'?btn('send:'+o.id,o.ship==='自取'?'確認交收':'登記寄件','primary small'):''),'pad')).join('')||empty(q.trim()?'未有符合搜尋的訂單。請清除搜尋或切換篩選。':baseEmpty?(shippingFilter==='pending'?'目前沒有待處理訂單。':'目前沒有此篩選的訂單。'):'未有符合條件的訂單。')+(baseEmpty?btn('tab:0',session?.role==='viewer'?'查看可售貨品':'選擇貨品開單','wide primary'):q.trim()?btn('shippingReset','清除搜尋及篩選','primary'):btn('shipfilter:pending','查看待處理','primary'))}
function bulkDispatch(){
 check(session?.managed||!session&&location.pathname==='/demo','目前店舖未支援批量交收');
 const matches=shippingRows(shippingQuery).filter(readyToDispatch),rows=matches.slice(0,100);
 check(rows.length,'未有可交付的訂單，請核對付款及到貨狀態');
 modal('批量登記交收',sub('只包括目前搜尋及篩選的已付款待交收訂單。請只勾選已實際寄出或交收的訂單。')+
 (matches.length>100?sub('只顯示首 100 張，完成後可處理下一批。'):'')+
 '<p id="dispatchSelected" role="status">已選 0 / '+rows.length+' 張</p>'+'<label class="line"><input type="checkbox" id="dispatchAll"> 全選本表 '+rows.length+' 張（只限目前搜尋及篩選結果）</label>'+
 '<div class="stack" style="max-height:48vh;overflow:auto">'+rows.map(o=>panel('<label class="line"><input type="checkbox" name="dispatch_'+esc(o.id)+'" value="yes">'+grow('<b>'+esc(orderNo(o)+' · '+o.customer)+'</b><br>'+sub(esc(o.ship)) )+'</label>'+sub(orderLines(o))+
 (o.address?sub(esc(o.address.name+' · '+o.address.tel)+'<br>'+esc(o.address.where)):'')+
 (o.ship==='自取'?sub('已自取／面交'):input('tracking_'+o.id,'運單編號','','text','maxlength="80" autocomplete="off"')),'stack')).join('')+'</div>'+
 submit('預覽確認'),f=>{
  const chosen=rows.filter(o=>f['dispatch_'+o.id]==='yes');check(chosen.length,'請至少選擇一張訂單');
  const entries=chosen.map(o=>({id:o.id,tracking:o.ship==='自取'?'':clean(f['tracking_'+o.id],80)}));
  modal('確認批量交收',sub('將一次過登記 '+entries.length+' 張訂單及扣減相應現貨；不會代辦寄件或再次收款。')+
  chosen.map((o,j)=>line(grow(esc(orderNo(o)+' · '+o.customer))+sub(esc(entries[j].tracking||'已自取')),'pad')).join('')+submit('確認已交收'),async()=>{
   await update(n=>{for(const o of chosen)check(mergeEqual(n.orders.find(x=>x.id===o.id),o),'部分訂單已更新，請重新核對');return dispatchBatch(n,entries)},'已登記 '+entries.length+' 張交收',true,false);
  });
 });
 $('#dispatchAll').onchange=e=>$$('dialog input[name^=dispatch_]').forEach(x=>x.checked=e.target.checked);
 const dispatchCount=()=>{const n=$$('dialog input[name^=dispatch_]:checked').length;const out=$('#dispatchSelected'),all=$('#dispatchAll');if(out)out.textContent='已選 '+n+' / '+rows.length+' 張';if(all)all.checked=!!rows.length&&n===rows.length};
 $('dialog form')?.addEventListener('change',dispatchCount);dispatchCount();
}
let lastFollowUpTimeKey='';
function followUpOrders(work){
 const byId=new Map();
 const add=(orders,reason,next)=>{
  for(const order of orders){
   let row=byId.get(order.id);
   if(!row){row={order,reasons:[],next};byId.set(order.id,row)}
   if(!row.reasons.includes(reason))row.reasons.push(reason);
  }
 };
 add(work.expired,'留貨已到期','查看留貨');
 add(work.urgent,'留貨快到期','核對留貨');
 add(work.undated||[],'未有到期時間','查看留貨');
 add(work.due,'留貨待付款','核對收款');
 add(work.unpaid.filter(o=>o.paymentVersion!==1),'待付款','核對收款');
 add(work.unpaid.filter(o=>o.paymentVersion===1),'訂金尾數待收','核對收款');
 add(work.shipping,'已付款待寄件','安排寄件');
 add(work.pickup,'已付款待交收','安排交收');
 return [...byId.values()];
}
function followUpRow({order:o,reasons,next}){
 const due=o.state==='hold'||o.state==='expired';
 const amount=o.state==='unpaid'&&o.paymentVersion===1?paymentSummary(d,o).due:o.total;
 return btn('order:'+o.id,'<span class="work-name"><b>'+esc(orderNo(o))+'</b>'+
  (o.customer?sub(esc(o.customer)):'')+'<span class="follow-reasons">'+reasons.map(reason=>pill(esc(reason),'quiet')).join('')+'</span>'+
  (due&&knownHoldDeadline(o)?sub(dt(o.until)+' HKT'):'')+'</span>'+
  '<span class="work-value"><b>'+dollars(amount)+'</b>'+sub(esc(next))+'</span>','work-item');
}
function followUpDesk(){
 const rows=followUpOrders(dailyWork(d,shopClockNow(session)));
 return modal('今日要跟進',sub('按單據計算，共 '+rows.length+' 張；同一張單可以有多個跟進原因。')+
  (rows.map(followUpRow).join('')||empty('暫時沒有要跟進的單據。')));
}
function dailyDesk(){
 const now=shopClockNow(session),w=dailyWork(d,now),issues=w.discrepancies.length+w.orphan.length;
 lastFollowUpTimeKey=followUpTimeKey(d,now);
 const products=d.items.filter(i=>!i.archived).map(i=>({id:i.id,name:itemText(i),available:free(d,i),low:i.low})).sort((a,b)=>a.available-b.available||a.name.localeCompare(b.name,'zh-HK')||a.id.localeCompare(b.id));
 const stockItem=i=>['detail:'+i.id,i.name,'','可售 '+i.available+' 件'];
 const group=(label,items,action,tone='')=>!items.length?'':'<section class="work-group '+tone+'"><div class="work-label"><h3>'+label+'</h3>'+pill(items.length,'quiet')+(items.length>3?btn(action,'查看全部','small ghost','aria-label="查看全部'+label+'"'):'')+'</div>'+
  items.slice(0,3).map(([id,name,hint,detail])=>btn(id,'<span class="work-name"><b>'+esc(name)+'</b>'+(hint?sub(esc(hint)):'')+'</span><span class="work-value">'+esc(detail)+'</span>','work-item')).join('')+'</section>';
 const follow=followUpOrders(w);
 const stockGroups=group('缺貨',products.filter(i=>i.available<=0).map(stockItem),'filter:sold','work-attention')+
  group('低庫存',products.filter(i=>i.available>0&&i.available<=i.low).map(stockItem),'filter:low');
 const summary=(label,count,action)=>btn(action,'<b>'+count+'</b><span>'+label+'</span>','follow-summary','aria-label="'+label+'，'+count+' 張"');
 return '<section class="panel daily-workbench"><div class="work-header"><h2>今日工作台</h2>'+sub(w.today+' · 香港時間')+'</div>'+
  '<div class="follow-heading">'+line('<h3>今日要跟進</h3>'+btn('followUpDesk',follow.length+' 張單據','small ghost','aria-label="查看全部'+follow.length+'張待跟進單據"'))+
  (session?.offline||session?.syncFailed?sub('未能更新 · 以下為上次同步資料，請重新連線核對') :session?.managed&&!session.shopClock?sub('尚未取得伺服器時間 · 日期及到期提示暫供參考'):'')+
  '<div class="follow-summaries">'+summary('待收款',new Set([...w.due,...w.unpaid].map(o=>o.id)).size,'dueDesk')+
  summary('已到期',w.expired.length,'dueDesk:expired')+summary('快到期',w.urgent.length,'dueDesk:urgent')+
  summary('待寄件',w.shipping.length,'shipfilter:shipping')+summary('待交收',w.pickup.length,'shipfilter:pickup')+'</div>'+
  sub('分類可重疊；總數按單據計算。')+'</div>'+
  (follow.length?'<div class="follow-rows">'+follow.slice(0,6).map(followUpRow).join('')+'</div>':'<p class="work-empty">'+(issues||pendingMarker()?'暫時沒有要跟進的單據，請先核對未確認提交或收支。':'今日暫無待跟進單據。')+'</p>')+
  (stockGroups?'<div class="work-groups">'+stockGroups+'</div>':'')+
  row((handoffAvailable()?btn('handoffBoard','員工工作交接','small primary'):'')+btn('todayOrders','今日新單 '+w.newOrders+' 張','small ghost','aria-label="今日新單，'+w.newOrders+' 張"')+
  (w.shipping.length||w.pickup.length?btn('pickList:all','查看備貨清單','small'):'')+
  btn('reconcileDesk',issues?'收支核對 · '+issues+' 項':'訂單收支核對','small ghost'),'work-footer')+'</section>';
}
function dueDesk(mode='all'){
 const now=shopClockNow(session),w=dailyWork(d,now),views={urgent:['快到期留貨',w.urgent],expired:['已過付款期限',w.expired],unpaid:['待付款',w.unpaid.filter(o=>o.paymentVersion!==1)],balance:['訂金尾數待收',w.unpaid.filter(o=>o.paymentVersion===1)]};
 const [heading,rows]=views[mode]||['待收款跟進',[...w.unpaid,...w.due]];
 return modal(heading,sub('正式訂單不設留貨期限；暫時留貨按到期時間排列。')+(rows.length?rows.map(o=>line(grow('<b>'+esc(orderNo(o))+' · '+esc(o.customer)+'</b><br>'+sub(o.state==='unpaid'?'正式訂單 · '+dollars(o.paymentVersion===1?paymentSummary(d,o).due:o.total):(knownHoldDeadline(o)?dt(o.until)+' HKT · '+(o.until<=now?'已過期限':dollars(o.total)):'未有到期時間 · 請核對原單')))+btn('order:'+o.id,'詳情','small')+(o.state==='unpaid'||knownHoldDeadline(o)&&o.until>now?btn('pay:'+o.id,'確認付款','primary small')+btn('dm:'+o.id,'預覽訊息','small'):'') ,'pad')).join(''):empty('未有待收款訂單。')));
}
function todayCash(mode){
 const today=day(shopClockNow(session));
 const rows=effectiveMoney(d).filter(m=>m.date===today&&(mode==='all'||(mode==='in'?m.amount>0:m.amount<0)));
 return modal(mode==='in'?'今日入帳':mode==='out'?'今日支出':'今日淨現金流',sub(today+' · 香港時間 · 只反映已記錄款項')+line('合計 <b>'+dollars(sum(rows,m=>m.amount))+'</b>')+(rows.map(m=>line(grow(esc(m.note)+'<br>'+sub(esc(m.method)))+'<b>'+dollars(m.amount)+'</b>','pad')).join('')||empty('今日沒有相關紀錄。'))+btn('tab:2','查看收支帳簿','wide'));
}
function todayOrders(){
 const today=day(shopClockNow(session));
 const rows=d.orders.filter(o=>day(o.at)===today);
 return modal('今日新單',sub(today+' · 香港時間')+(rows.map(o=>line(grow('<b>'+esc(orderNo(o))+' · '+esc(o.customer)+'</b><br>'+sub(orderStatus(o)))+btn('order:'+o.id,'查看訂單','small'),'pad')).join('')||empty('今日沒有新單。')));
}
function reconcileDesk(){
 const w=dailyWork(d,shopClockNow(session));return modal('訂單收支核對',sub('比較訂單和帳簿內的收款及退款紀錄。請自行核對銀行入帳，系統不會連接銀行或更改帳簿。')+(w.discrepancies.length?w.discrepancies.map(x=>panel(grow('<b>'+esc(x.number)+'</b><br>'+sub('收款：'+dollars(x.received)+' / 應有 '+dollars(x.expectIn))+'<br>'+sub('退款：'+dollars(x.refunded)+' / 應有 '+dollars(x.expectOut)))+btn('order:'+x.id,'查看訂單','small'),'stack')).join(''):'<p class="info">訂單與帳簿的紀錄相符。</p>')+(w.orphan.length?'<p class="error">另有 '+w.orphan.length+' 筆收支找不到對應訂單，請匯出帳簿核對。</p>':'')+btn('tab:2','查看收支帳簿','wide')+btn('allcsv','匯出全部收支 CSV','wide ghost'));
}
function pickDesk(mode){
 const x=pickingList(d,mode);return modal('備貨清單',sub('只包含已收款、未交付的訂單。共 '+x.orderCount+' 張訂單 · '+x.units+' 件貨品。按落單時的貨號及規格合併。')+'<div class="filters">'+[['all','全部'],['shipping','寄件'],['pickup','自取']].map(([k,l])=>btn('pickList:'+k,l,'small '+(mode===k?'active':''),'aria-pressed="'+(mode===k)+'"')).join('')+'</div>'+(x.rows.length?x.rows.map(r=>line(grow('<b>'+esc([r.name,visibleCode(r)].filter(Boolean).join(' · '))+'</b><br>'+sub(esc(specText(r)))+'<br>'+sub('訂單 '+esc(r.orders.join('、'))))+'<b>'+r.qty+' 件</b>','pad')).join('')+btn('pickCsv:'+mode,'下載備貨清單 CSV','primary wide'):empty('沒有需要準備貨品的訂單。'))+sub('清單不包含客人姓名、地址、電話、收款帳戶或成本。下載後如有新訂單，請重新生成。'));
}

let chartDays=7
function cashSeries(shop,count,now=Date.now()){
 const series=Array.from({length:count},(_,i)=>({date:day(now-(count-i-1)*86400000),income:0,expense:0}))
 const byDate=new Map(series.map(x=>[x.date,x]))
 for(const entry of effectiveMoney(shop)){
  const point=byDate.get(entry.date)
  if(point)point[entry.amount>0?'income':'expense']+=Math.abs(entry.amount)
 }
 return series
}
function cashChart(){
 const data=cashSeries(d,chartDays,shopClockNow(session)),top=Math.max(1,...data.flatMap(x=>[x.income,x.expense]))
 const scale=10**Math.floor(Math.log10(top)),max=Math.max(4,Math.ceil(top/scale)*scale)
 const coords=(v,i)=>[i*580/(chartDays-1),176-164*v/max]
 const shape=(key,color)=>{
  const points=data.map((v,i)=>coords(v[key],i))
  const path=points.map(([x,y],i)=>(i?'L':'M')+x+','+y).join(' ')
  return (key==='income'?'<path d="'+path+' L580,176 H0 Z" fill="url(#cashShade)"/>':'')+
   '<path d="'+path+'" fill="none" stroke="'+color+'" stroke-linejoin="round" stroke-width="2.6" vector-effect="non-scaling-stroke"/>'+
   (chartDays===7?points.map(([x,y])=>'<circle cx="'+x+'" cy="'+y+'" r="4" fill="white" stroke="'+color+'" stroke-width="2.5"/>').join(''):'')
 }
 const ticks=[0,1,2,3,4].map(n=>'<span>'+dollars(Math.round(max*(4-n)/4)).replace('HK$','')+'</span>').join('')
 const controls=[7,14,30].map(n=>btn('range:'+n,n+' 日','small '+(chartDays===n?'active':''),'aria-pressed="'+(chartDays===n)+'"')).join('')
 const dates=data.filter((x,i)=>i===chartDays-1||(chartDays===7||i<chartDays-3&&i%(chartDays===14?3:6)===0)).map(x=>'<span style="left:'+data.indexOf(x)*100/(chartDays-1)+'%">'+x.date.slice(5).replace('-','/')+'</span>').join('')
 return panel(line('<h2>收支走勢</h2><div class="ranges">'+controls+'</div>')+
 '<div class="keyline"><span>入帳 <b>'+dollars(sum(data,x=>x.income))+'</b></span><span>支出 <b>'+dollars(sum(data,x=>x.expense))+'</b></span></div>'+
 '<div class="plot"><div class="ticks">'+ticks+'</div><div class="graph"><svg viewBox="0 0 580 180" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="cashShade" x2="0" y2="1"><stop stop-color="#20b38c" stop-opacity=".24"/><stop offset="1" stop-color="#20b38c" stop-opacity=".02"/></linearGradient></defs>'+
 [12,53,94,135,176].map(y=>'<path d="M0 '+y+' H580" stroke="#dbe6e1" stroke-dasharray="4 4"/>').join('')+shape('income','#00866c')+shape('expense','#d98736')+'</svg>'+
 '<div class="dates">'+dates+'</div><div class="probes">'+data.map((x,i)=>'<button type="button" aria-label="'+x.date+' 入帳 '+dollars(x.income)+' 支出 '+dollars(x.expense)+'" style="--x:'+i*100/(chartDays-1)+'%;--offset:'+Math.min(100,Math.max(0,i*200/(chartDays-1)-50))+'%"><span>'+x.date+'<br>入帳 '+dollars(x.income)+'<br>支出 '+dollars(x.expense)+'</span></button>').join('')+'</div></div></div>'+sub('支出包括退款'),'stack cash-chart')
}
function stockChart(low,sold){
 const count=d.items.filter(i=>!i.archived).length,normal=count-low
 const categories=[['庫存充足',normal,'#00866c'],['需要補貨',low-sold,'#efab59'],['已售罄',sold,'#c46264']]
 const stop=count?normal*100/count:0
 const ring=count?'conic-gradient(#00866c '+stop+'%,#efab59 '+stop+'% '+(100-sold*100/count)+'%,#c46264 0)':'#edf3f0'
 return panel(line('<h2>庫存概況</h2>'+btn('filter:low','查看低庫存','small ghost'))+
 '<div class="stock-chart"><div class="ring" style="background:'+ring+'"><div><b>'+count+'</b>款式</div></div><div class="breakdown">'+
 categories.map(([label,n,color])=>'<div style="--dot:'+color+'">'+label+'<b>'+n+'</b></div>').join('')+'</div></div>'+sub('可售庫存已扣除留貨及已付款待交收數量。'),'stack')
}
const dailyMoney=n=>(n<0n?'−':'')+'HK$'+channelAmount(n<0n?-n:n);
function dailySalesDialog(date=day(shopClockNow(session))){
 const x=merchantDay(d,date);
 const items=[['有效正式單（按開單日）',x.created+' 張'],['已收清貨品銷售額',dailyMoney(x.revenue)],['已收清貨品數量',x.units+' 件'],['訂單收款',dailyMoney(x.received)],['訂單退款',dailyMoney(x.refunds)],['手動收入',dailyMoney(x.manualIn)],['手動支出',dailyMoney(x.manualOut)],['淨現金流',dailyMoney(x.received-x.refunds+x.manualIn-x.manualOut)]];
 modal('每日銷售及日結',sub(esc(date)+' · 香港時間')+panel(items.map(([k,v])=>line(esc(k)+'<b>'+esc(v)+'</b>')).join(''),'stack')+
  '<h3>按經手人</h3>'+(x.groups.length?x.groups.map(g=>panel('<b>'+esc(g.names.join('／'))+'</b>'+sub(g.id==='unknown'?'歷史未記錄':esc(g.id.slice(-8)))+line('有效開單<b>'+g.created+' 張</b>')+line('已收清貨品銷售額<b>'+dailyMoney(g.revenue)+'</b>')+line('貨品數量<b>'+g.units+' 件</b>')+line('經手收款<b>'+dailyMoney(g.received)+'</b>')+line('經手退款<b>'+dailyMoney(g.refunds)+'</b>')+line('手動收入／支出<b>'+dailyMoney(g.manualIn)+' / '+dailyMoney(g.manualOut)+'</b>'),'stack')).join(''):empty('當日未有銷售或收支'))+
  sub('銷售額按收齊款項日及目前有效狀態，排除運費、全額退款單；部分退款前金額。收款、退款及手動收支按帳簿交易日及現行沖銷口徑，與開單人分開歸屬。舊紀錄不補造經手人。')+
  btn('dailySalesCsv:'+date,'匯出日結 CSV','wide')+input('date','查閱其他日期',date,'date','required max="'+day(shopClockNow(session))+'"')+submit('查閱日期'),f=>dailySalesDialog(reportDateRange(f.date,f.date).from));
}
function dailySalesExport(date){
 const x=merchantDay(d,date),row=g=>[g.created,g.sales,g.units,g.revenue,g.received,g.refunds,g.manualIn,g.manualOut,g.received-g.refunds+g.manualIn-g.manualOut];
 download('daily-sales-'+date+'.csv',csv([['香港日期','身份識別碼','經手人','有效開單數','已收清單數','貨品件數','貨品銷售額（港仙）','訂單收款（港仙）','訂單退款（港仙）','手動收入（港仙）','手動支出（港仙）','淨現金流（港仙）'],[date,'','合計',...row(x)],...x.groups.map(g=>[date,g.id,g.names.join('／'),...row(g)])]),'text/csv');
}

function homeOnboardingMarkup(progress){
 if(!progress?.v2_checklist)return panel(sub('開店進度暫未能載入。')+btn('onboarding','查看開店指引','small'),'stack');
 const data=progress.v2_checklist,keys=['shop_name','has_products','practice'],count=keys.filter(k=>data[k]===true).length;
 if(count===3||progress.tutorial?.state==='skipped')return panel(line(grow('<b>開店指引</b>'+sub(count===3?'三項任務已完成':'已收合 · 可隨時繼續'))+btn('onboarding',count===3?'重溫':'繼續','small ghost')),'stack');
 return panel(line('<h2>開始管理你的店舖</h2>'+pill(count+' / 3'))+
 '<progress value="'+count+'" max="3" aria-label="開店任務完成進度"></progress>'+
 '<ol class="onboarding-checklist onboard-tasks">'+keys.map((key,index)=>{
 const done=data[key]===true,[label,hint,action]=onboardingSteps[key];
 const next=progress.checklist?.email_verified&&keys.find(k=>data[k]!==true)===key;
 return '<li class="onboard-task"><span class="onboard-step" aria-hidden="true">'+(done?'✓':index+1)+'</span><div class="grow"><b>'+esc(label)+'</b>'+sub(esc(hint))+'</div>'+pill(done?'已完成':'待完成',done?'':'quiet')+(next?btn(action,key==='practice'?'開始練習':'開始','primary small'):'')+'</li>';
 }).join('')+'</ol>'+btn('onboarding','查看完整指引／稍後再做','small ghost'),'stack');
}
function homeOnboardingSlot(){
 return session?.managed&&session.role==='owner'&&!isStaff()&&session.entitlement?.active&&session.entitlement.email_verified!==false?
 '<div id="homeOnboarding" aria-busy="true">'+panel(sub('正在載入開店進度…'),'stack')+'</div>':'';
}
function showHomeOnboarding(progress,owner,node=$('#homeOnboarding')){
 if(session!==owner||tab!==5||!node||node!==$('#homeOnboarding'))return;
 const action=node.contains(document.activeElement)?document.activeElement?.dataset?.do:null;
 node.innerHTML=homeOnboardingMarkup(progress);node.setAttribute('aria-busy','false');
 if(action)Array.from(node.querySelectorAll('[data-do]')).find(b=>b.dataset.do===action)?.focus?.({preventScroll:true});
}
async function refreshHomeOnboarding(){
 const node=$('#homeOnboarding'),owner=session,revision=owner?.revision;
 if(!node||!owner)return;
 try{const result=await cloud('/api/onboarding');if(owner.revision===revision)showHomeOnboarding(result,owner,node)}
 catch{if(owner.revision===revision)showHomeOnboarding(null,owner,node)}
}
function overview(){
 if(session&&!isStaff()&&session.entitlement?.active&&session.entitlement.email_verified!==false&&!d.orders.length&&!d.items.length&&!d.money.length){
  return title('營運總覽','')+homeOnboardingSlot()+panel(
   icon('box')+'<h2>開始營運</h2><p>先加入第一件貨品</p>'+
   btn('new',icon('plus')+'新增貨品','primary')+btn('import','已有 Excel？匯入貨品 CSV','ghost')+
   (session.managed?btn('onboarding','查看開店指引','ghost'):'') ,'first-product')
 }
 const today=day(shopClockNow(session)),month=today.slice(0,7),flows=effectiveMoney(d).filter(m=>m.date.startsWith(month))
 const income=sum(flows.filter(m=>m.amount>0),m=>m.amount),net=sum(flows,m=>m.amount)
 const w=dailyWork(d,shopClockNow(session))
 let low=0,sold=0
 for(const i of d.items){if(i.archived)continue;const available=free(d,i);if(available<=i.low)low++;if(available<=0)sold++}
 const latest=d.orders.slice().sort((a,b)=>b.at-a.at).slice(0,5)
 return title('營運總覽',session?today+' · 香港時間':'示範資料 · 請勿填寫個人資料',row((session?.role==='viewer'?'':btn('tab:0',icon('plus')+'開始開單','primary'))+btn('new','新增貨品')))+
 homeOnboardingSlot()+'<div class="operations"><div>'+dailyDesk()+'</div>'+panel(line('<h2>最近訂單</h2>'+btn('tab:1','全部訂單','small ghost'))+
 (latest.map(o=>btn('order:'+o.id,'<span class="work-name"><b>'+esc(orderNo(o))+'</b>'+sub(esc(o.customer))+'</span>'+pill(esc(orderStatus(o)),orderTone(o))+'<b>'+dollars(o.total)+'</b>','recent-order work-item')).join('')||empty('未有訂單，開第一張單啦。')),'stack recent-orders')+'</div>'+
 '<section class="overview-cash">'+line('<h2>收支概況</h2>'+btn('dailySales','每日銷售及日結','small primary'))+stats([['cash','今日入帳',dollars(w.received),'cashToday:in'],['cash','今日支出',dollars(w.spent),'cashToday:out'],['chart','本月入帳',dollars(income),'tab:2'],['chart','本月現金淨額',dollars(net),'tab:2']])+'</section><div class="analytics">'+cashChart()+stockChart(low,sold)+'</div>'
}
function inventoryMode(){return tab===8||session?.role==='viewer'}
let groupFilters=[];
const groupTypes={category:'分類',tag:'標籤',supplier:'供應商'};
function groupsFor(item){
 return (d.catalogGroups||[]).filter(g=>item.groupIds?.includes(g.id));
}
function groupFiltersPanel(){
 const entries=(d.catalogGroups||[]).filter(g=>!g.archived);
 if(!entries.length)return '';
 return '<details class="product-details"><summary>分類、標籤及供應商篩選（'+groupFilters.length+'）</summary>'+
  entries.map(g=>btn('groupFilter:'+g.id,esc(groupTypes[g.type]+' · '+g.name),'small '+(groupFilters.includes(g.id)?'active':''),'aria-pressed="'+groupFilters.includes(g.id)+'"')).join('')+'</details>';
}
function groupFields(item){
 const entries=d.catalogGroups||[];
 if(!entries.length)return '';
 const pick=type=>'<label>'+groupTypes[type]+'<select name="group_'+type+'"><option value="">未指定</option>'+
  entries.filter(g=>g.type===type&&(!g.archived||item.groupIds?.includes(g.id))).map(g=>
   '<option value="'+esc(g.id)+'" '+(item.groupIds?.includes(g.id)?'selected':'')+'>'+esc(g.name)+(g.archived?'（已封存）':'')+'</option>').join('')+'</select></label>';
 return '<details class="product-details"><summary>分類、標籤及供應商</summary>'+pick('category')+pick('supplier')+
  entries.filter(g=>g.type==='tag'&&(!g.archived||item.groupIds?.includes(g.id))).map(g=>
   '<label><input type="checkbox" name="tag_'+esc(g.id)+'" '+(item.groupIds?.includes(g.id)?'checked':'')+'> '+esc(g.name)+(g.archived?'（已封存）':'')+'</label>').join('')+'</details>';
}
function groupManager(){
 const entries=d.catalogGroups||[];
 modal('分類、標籤及供應商',Object.entries(groupTypes).map(([type,label])=>panel('<h3>'+label+'</h3>'+
  btn('newGroup:'+type,'新增'+label,'small')+
  entries.filter(g=>g.type===type).map(g=>line(grow(esc(g.name)+' · '+d.items.filter(i=>i.groupIds?.includes(g.id)).length+' 款'+(g.contact?sub(esc(g.contact)):''))+
   (g.archived?pill('已封存'):btn('editGroup:'+g.id,'修改','small')+btn('retireGroup:'+g.id,'封存','small')))).join(''))).join('')+
  btn('suppliersCsv','匯出供應商 CSV','wide'));
}
function editGroup(type,old){
 const label=groupTypes[type];
 modal((old?'修改':'新增')+label,input('name',label+'名稱',old?.name||'','text','required maxlength="60"')+
  (type==='supplier'?input('contact','聯絡方法（選填）',old?.contact||'','text','maxlength="120"'):'')+submit('儲存'),
  f=>update(n=>{
   const groups=n.catalogGroups??=[],name=clean(f.name,60);
   check(!groups.some(g=>g.type===type&&!g.archived&&g.id!==old?.id&&g.name.toLowerCase()===name.toLowerCase()),'已有同名'+label);
   const fields={name,contact:f.contact?.trim()?clean(f.contact,120):''};
   if(old){
    const current=groups.find(g=>g.id===old.id);check(mergeEqual(current,old),'資料已更改，請重新核對');Object.assign(current,fields);
   }else groups.push({id:uid(),type,archived:false,...fields});
  },'已儲存'+label,true,false));
}
function movementLog(i){
 const rows=d.moves.filter(m=>m.itemId===i.id);
 const link=m=>d.orders.find(o=>m.reason==='交付 '+orderNo(o)||m.reason==='退貨 '+o.id);
 const pageSize=30;
 function page(index){
  modal('庫存異動 · '+i.sku,sub('香港時間 · 共 '+rows.length+' 筆')+
   rows.slice(index,index+pageSize).map(m=>{
    const o=link(m);
    return panel(sub(dt(m.at)+' · '+esc(m.sku))+
     line(esc(m.reason)+' · '+(m.after-m.delta)+' → '+m.after)+sub(esc(m.merchantActorV1?.name||m.actor||'未記錄'))+
     (o?btn('order:'+o.id,'查看原單 '+esc(orderNo(o)),'small'):''));
   }).join('')+
   row('<button type="button" id="olderMoves" '+(index+pageSize>=rows.length?'disabled':'')+'>較早紀錄</button><button type="button" id="newerMoves" '+(!index?'disabled':'')+'>較新紀錄</button>')+
   submit('匯出全部異動 CSV'),()=>download('movements-'+day()+'.csv',csv([['香港時間','SKU','原因','調整前','變動','調整後','批次','操作人','訂單'],...rows.map(m=>[dt(m.at),m.sku,m.reason,m.after-m.delta,m.delta,m.after,m.batch||'',m.merchantActorV1?.name||m.actor||'未記錄',link(m)?orderNo(link(m)):''])]),'text/csv'));
  $('#olderMoves').onclick=()=>page(index+pageSize);$('#newerMoves').onclick=()=>page(index-pageSize);
 }
 page(0);
}
function shortcutItems(){
 const active=new Map(d.items.filter(i=>!i.archived).map(i=>[i.id,i]));
 const frequent=new Map(),recent=[];
 for(const o of [...(d.orders||[])].sort((a,b)=>b.at-a.at)){if(o.state==='cancelled')continue;for(const l of o.lines||[]){if(!active.has(l.id))continue;frequent.set(l.id,(frequent.get(l.id)||0)+(l.qty||0));if(!recent.includes(l.id))recent.push(l.id)}}
 const chip=id=>btn('detail:'+id,esc(active.get(id).name),'small');
 const top=[...frequent].sort((a,b)=>b[1]-a[1]).slice(0,3).map(([id])=>chip(id)).join('');
 const last=recent.slice(0,3).map(chip).join('');
 return top||last?'<div class="filters shortcut-items" role="group" aria-label="常用及最近貨品">'+(top?'<span class="sub">常用</span>'+top:'')+(last?'<span class="sub">最近</span>'+last:'')+'</div>':''
}
function catalog(){
 const stock=inventoryMode(),qty=sum(cartList(),x=>x.qty);
 const filters=[['all',stock?'全部款式':'全部上架款式'],...(stock?[['active','上架中']]:[]),['low','低庫存'],['sold','已售罄'],['held','已預留'],['noImage','未有相片'],...(stock?[['archived','已下架']]:[])];
 const tools='<div class="catalogue-tools"><div class="search">'+icon('search')+
  '<input id="find" type="search" aria-label="搜尋庫存" placeholder="搜尋貨品、規格、貨號或條碼" value="'+esc(q)+'"></div>'+btn('scan',icon('search')+'掃描條碼','small')+shortcutItems()+
  '<div class="filters" role="group" aria-label="篩選貨品">'+filters.map(([k,l])=>btn('filter:'+k,l,'small '+(filter===k?'active':''),'aria-pressed="'+(filter===k)+'"')).join('')+'</div>'+
  groupFiltersPanel()+'<div class="line stock-summary"><small id="stockCount" role="status"></small><label class="small">排序<select id="catalogSort" aria-label="排序貨品" style="width:auto;display:inline-block;min-height:44px;margin-left:8px">'+[['recent','最近更新'],['name','名稱'],['stock','庫存（多至少）'],['price','價格（高至低）'],['created','建立日期']].map(([k,l])=>'<option value="'+k+'"'+(catalogSort===k?' selected':'')+'>'+l+'</option>').join('')+'</select></label>'+btn('stockReset','清除搜尋及篩選','ghost small')+
  '<div class="filters" role="group" aria-label="庫存顯示方式">'+[['list','清單'],['grid','相片']].map(([k,l])=>btn('stockView:'+k,l,'small '+(stockView===k?'active':''),'aria-pressed="'+(stockView===k)+'"')).join('')+'</div></div></div>';
 return title(stock?'庫存管理':'快速開單',session?.role==='viewer'?'唯讀 · 只可查貨':'',
  stock?btn('new',icon('plus')+'新增貨品','primary small')+btn('import','匯入 CSV / Excel','small')+btn('bulkListing','批量上下架','small')+btn('bulkPrices','批量改價','small')+(session?.managed?btn('groupManager','分類及供應商','small'):'')+(session?.managed?btn('receiveStock','批量到貨','small')+btn('stockCount',d.stockCount?'繼續盤點':'盤點','small'):''):'')+
  '<div class="catalogue '+(stock?'catalogue-viewer':'')+'"><div class="stack">'+tools+'<div id="tiles" class="'+(stockView==='list'?'stock-list':'tiles')+'"></div></div>'+
  (stock?'':'<div class="basket">'+panel(basket(),'stack')+'</div>')+'</div>'+
  (!stock&&qty?'<div class="mobile cart-strip">'+btn('basket','<span>購物籃 · '+qty+' 件</span><strong>合計 '+dollars(cartTotal())+'</strong>','cart-summary','aria-label="查看購物籃，'+qty+' 件，合計 '+dollars(cartTotal())+'"')+
   btn('checkout:direct','直接開單','primary cart-checkout')+'</div>':'');
}
function bulkListing(){
 const rows=stockRows();check(rows.length,'沒有符合條件的貨品，請先搜尋或清除篩選');
 modal('批量上下架',sub('只列出目前搜尋及篩選結果。下架不會刪除庫存或舊訂單。')+
 '<p id="listingSelected" role="status">已選 0 / '+rows.length+' 款</p>'+'<label><input type="checkbox" id="listingAll"> 全選本表 '+rows.length+' 款（只限目前搜尋及篩選結果）</label>'+
 '<div class="stack" style="max-height:45vh;overflow:auto">'+rows.map(({i})=>'<label class="line pad"><input type="checkbox" name="listing_'+esc(i.id)+'" value="yes">'+grow(esc(itemText(i))+'<br>'+sub(esc(i.sku)+' · '+(i.archived?'已下架':'上架中')) )+'</label>').join('')+'</div>'+
 select('listingStatus','新狀態',['已下架','上架中'],'已下架')+submit('確認更新'),async f=>{
  const ids=rows.filter(({i})=>f['listing_'+i.id]==='yes').map(({i})=>i.id),archived=f.listingStatus==='已下架';
  check(ids.length,'請選擇至少一款貨品');check(!archived||ids.every(id=>!cart[id]),'請先從本張訂單移除要下架的貨品');
  await update(n=>{for(const {i} of rows.filter(({i})=>ids.includes(i.id)))check(mergeEqual(n.items.find(x=>x.id===i.id),i),'貨品資料已更新，請重新選擇');return setProductListing(n,ids,archived)},'已更新 '+ids.length+' 款貨品',true,false);
  filter='all';render();
 });
 $('#listingAll').onchange=e=>$$('dialog input[name^=listing_]').forEach(x=>x.checked=e.target.checked);
 const listingCount=()=>{const n=$$('dialog input[name^=listing_]:checked').length;const out=$('#listingSelected'),all=$('#listingAll');if(out)out.textContent='已選 '+n+' / '+rows.length+' 款';if(all)all.checked=!!rows.length&&n===rows.length};
 $('dialog form')?.addEventListener('change',listingCount);listingCount();
}
function bulkPrices(){
 const rows=stockRows().map(r=>r.i);
 check(rows.length,'請先搜尋貨品');
 modal('批量修改售價及成本',sub('留空表示不更改。成本填 0 表示未確認，舊訂單不會更改。')+
  select('adjustMode','售價調整方式',['指定新價','固定差額','百分比'],'指定新價')+input('adjustValue','調整幅度（固定差額 HK$／百分比；可負，例如 -5 或 10）','','text','maxlength="16" placeholder="指定新價模式請填下面各款新售價"')+
  rows.map((i,j)=>panel('<b>'+esc(itemText(i))+'</b> · '+esc(i.sku)+pair(
   input('p'+j,'新售價 HK$（指定新價模式）','','number','min="0.01" max="999999.99" step="0.01" placeholder="'+i.price/100+'"')+
   input('c'+j,'成本 HK$','','number','min="0" max="999999.99" step="0.01" placeholder="'+(i.cost?i.cost/100:'未確認')+'"')))).join('')+
  submit('預覽改價'),f=>{
   const mode=f.adjustMode||'指定新價';
   const changed=rows.map((i,j)=>({i,price:mode==='指定新價'?(f['p'+j]?cents(f['p'+j]):i.price):(String(f.adjustValue||'').trim()?bulkPriceAfter(i.price,mode,f.adjustValue):i.price),cost:f['c'+j]?cents(f['c'+j],true):i.cost}))
    .filter(x=>x.price!==x.i.price||x.cost!==x.i.cost);
   check(changed.every(x=>Number.isSafeInteger(x.price)&&x.price>0&&x.price<=99999999),'調整後售價必須為正整數港仙且不超過上限');
   check(changed.length,'請先輸入新的售價或成本');
   const costText=v=>v?dollars(v):'未確認';
   modal('確認批量改價',changed.map(({i,price,cost})=>panel(esc(itemText(i))+' · '+esc(i.sku)+
    sub('售價 '+dollars(i.price)+' → '+dollars(price))+sub('成本 '+costText(i.cost)+' → '+costText(cost)))).join('')+
    submit('確認更新 '+changed.length+' 款'),()=>update(n=>{
     for(const {i,price,cost} of changed){
      const item=n.items.find(x=>x.id===i.id);
      check(mergeEqual(item,i),'貨品已更新，請重新預覽');
      if(cost!==item.cost)delete item.costKnown;
      Object.assign(item,{price,cost,updatedAt:Math.max(Date.now(),item.updatedAt||0,item.createdAt||0)});
     }
    },'售價及成本已更新',true,false));
  });
}
function countDialog(receive=false){
 const prior=receive?null:d.stockCount;
 const rows=prior?prior.rows.map(r=>d.items.find(i=>i.id===r.id)):stockRows().map(r=>r.i);
 check(rows.length&&rows.length<=100,'請先篩選 1 至 100 款貨品');
 const batch=prior?.id||uid(),mode=receive?'批量到貨':'盤點';
 modal(mode,sub('批次 '+batch+' · '+(receive?'只增加實物庫存，留空略過。':'填寫實際數量，可填 0。留空略過。草稿由店內共用。'))+
  input('reason','原因或送貨單號',prior?.reason||'','text','required maxlength="56"')+
  (receive?'':select('action','處理方式',['儲存草稿','預覽差異']))+
  rows.map((i,j)=>{
   const saved=prior?.rows[j],changed=saved&&(saved.before!==i.stock||saved.sku!==i.sku);
   return panel(esc(itemText(i))+' · '+esc(i.sku)+sub('現貨 '+i.stock+' · 已預留 '+held(d,i.id))+
    (changed?sub('原現貨 '+saved.before+'，上次點算 '+saved.after+'。資料已變更，請重新點算。'):'')+
    input('qty'+j,receive?'新增件數':'實際件數',changed?'':saved?.after??'','number','min="'+(receive?1:0)+'" max="999999" step="1"'+(changed?' required':'')));
  }).join('')+submit(receive?'預覽入庫':'繼續')+(prior?btn('discardCount','放棄草稿','ghost wide'):''),
  f=>{
   const reason=clean(f.reason,56),entries=[];
   rows.forEach((i,j)=>{
    if(f['qty'+j]==='')return;
    const after=integer(f['qty'+j],receive?1:0)+(receive?i.stock:0);
    check(after<=999999&&after>=held(d,i.id)+(cart[i.id]||0),'請核對 '+i.sku+' 的預留、購物籃及數量上限');
    entries.push({id:i.id,sku:i.sku,before:i.stock,after});
   });
   check(entries.length,'請輸入至少一款貨品的數量');
   function current(n){
    if(!receive)check(mergeEqual(n.stockCount,prior),'盤點草稿已更新');
    for(const r of entries){
     const item=n.items.find(i=>i.id===r.id);
     check(item&&item.sku===r.sku&&item.stock===r.before,'貨品已變更，請重新核對');
    }
   }
   if(f.action==='儲存草稿')return update(n=>{
    current(n);n.stockCount={id:batch,reason,rows:entries};
   },'下次開啟盤點即可繼續',true,false);
   modal('確認'+mode,sub(esc(reason)+' · '+batch)+entries.map(r=>line(esc(r.sku)+' · '+r.before+' → '+r.after+'（差額 '+(r.after-r.before)+'）')).join('')+
    submit('確認'+mode),()=>update(n=>{
     current(n);
     for(const r of entries){
      if(r.before===r.after)continue;
      const item=n.items.find(i=>i.id===r.id);
      item.stock=r.after;
      movement(n,item,r.after-r.before,stockAdjustmentReason((receive?'到貨':'盤點')+' '+batch+' '+reason));
      Object.assign(n.moves[0],{batch,actor:session?.actor||session?.user||'示範店主',before:r.before});
     }
     if(!receive)delete n.stockCount;
    },mode+'已確認',true,false));
  });
}
function stockRows(){const reserved=new Map();for(const o of d.orders){if(!pending(o))continue;for(const l of o.lines)reserved.set(l.id,(reserved.get(l.id)||0)+(o.kind==='preorder'?o.preorderAllocated:l.qty))}
for(const b of d.preorderBatches||[])if(!b.completed)reserved.set(b.itemId,(reserved.get(b.itemId)||0)+batchAvailable(d,b));
const normalized=s=>String(s??'').normalize('NFKC').trim().toLowerCase();
const needle=normalized(q),words=needle.split(/\s+/).filter(Boolean);
const exact=i=>[i.sku,...(Array.isArray(i.skuHistory)?i.skuHistory:[]),i.barcode].some(code=>normalized(code)===needle);
const rows=d.items.map(i=>{const hold=d.viewerInventory?held(d,i.id):reserved.get(i.id)||0;return {i,hold,available:i.archived?0:i.stock-hold}}).filter(({i,hold,available})=>{
if(groupFilters.length&&!groupFilters.every(id=>i.groupIds?.includes(id)))return false;
if(filter==='archived'&&!i.archived)return false;
if(i.archived&&(!inventoryMode()||['active','low','sold'].includes(filter)))return false;
if(filter==='low'&&available>i.low||filter==='sold'&&available>0||filter==='held'&&!hold||filter==='noImage'&&(i.img||i.art))return false;
const key=normalized([i.name,i.sku,...(Array.isArray(i.skuHistory)?i.skuHistory:[]),i.barcode||'',i.color,i.size,i.supplier,...(i.groupIds?groupsFor(i).map(g=>g.name):[]),...attributeRows(i).flatMap(a=>[a.label,a.value])].join(' '));return words.every(w=>key.includes(w))});const by=({recent:(a,b)=>(b.i.updatedAt??b.i.createdAt??0)-(a.i.updatedAt??a.i.createdAt??0)||String(a.i.sku).localeCompare(String(b.i.sku)),name:(a,b)=>String(itemText(a.i)).localeCompare(String(itemText(b.i)),'zh-HK')||String(a.i.sku).localeCompare(String(b.i.sku)),stock:(a,b)=>b.available-a.available||String(a.i.sku).localeCompare(String(b.i.sku)),price:(a,b)=>b.i.price-a.i.price||String(a.i.sku).localeCompare(String(b.i.sku)),created:(a,b)=>(b.i.createdAt??0)-(a.i.createdAt??0)||String(a.i.sku).localeCompare(String(b.i.sku))})[catalogSort]||(()=>0);return rows.sort((a,b)=>needle?Number(exact(b.i))-Number(exact(a.i))||by(a,b):by(a,b))}
function stockList(rows){return rows.map(({i,hold,available})=>'<article class="stock-row">'+btn('detail:'+i.id,thumb(i)+'<span class="stock-name-text"><strong>'+esc(i.name)+(i.archived?' · 已下架':'')+'</strong>'+sub(esc([visibleCode(i),specText(i)].filter(Boolean).join(' · ')))+'<b class="amount">'+dollars(i.price)+'</b></span>','stock-name')+'<dl class="stock-counts"><div class="stock-available'+(available<=i.low?' stock-low':'')+'"><dt>可售</dt><dd>'+available+'</dd></div><div><dt>已預留</dt><dd>'+hold+'</dd></div><div><dt>現貨</dt><dd>'+i.stock+'</dd></div></dl><div class="stock-actions">'+(inventoryMode()?btn('edit:'+i.id,'補貨／修改','small'):btn('plus:'+i.id,icon('plus')+'加入訂單','primary small',(available<=(cart[i.id]||0)?'disabled ':'')+'aria-label="加入訂單"'))+'</div></article>').join('')}
function variantChoice(x,current,rows){
 const label=esc((specText(x)||visibleCode(x)||'標準款')+(x.archived?' · 已下架':''))
 const textOnly=!x.img&&!x.art
 const values=attributeRows(x).filter(a=>rows.some(({i})=>!attributeRows(i).some(b=>b.label===a.label&&b.value===a.value)))
 const content=textOnly?esc(values.map(a=>a.value).join(' · ')||visibleCode(x)||'標準款')+(x.archived?'（已下架）':''):img(x)
 return btn('choose:'+x.id,content,'choice '+(textOnly?'spec-choice ':'')+(current===x?'active':''),'aria-pressed="'+(current===x)+'" aria-label="'+label+'" title="'+label+'"')
}
// Keep the current variant visible even when it is outside the first four.
function visibleVariants(arr,current){const first=arr.slice(0,4);return first.some(x=>x.i===current)?first:[...first.slice(0,3),...arr.filter(x=>x.i===current).slice(0,1)]}
function stockEmptyActions(){if(d.items.length)return btn('stockReset','清除搜尋及篩選','wide primary');if(session?.role==='viewer')return btn('tab:0','查看可售貨品','wide primary');if(!inventoryMode())return btn('tab:8','前往庫存管理','wide primary');return btn('new','新增貨品','wide primary')+btn('import','匯入 CSV / Excel','wide')}
function showTiles(){const rows=stockRows();
$('#stockCount').textContent=rows.length+' 款 · 可售 '+sum(rows,row=>row.available)+' 件'+(inventoryMode()?' · 已預留 '+sum(rows,row=>row.hold)+' 件 · 現貨 '+sum(rows,row=>row.i.stock)+' 件':'')+(filter==='sold'?' · 現貨為零 '+rows.filter(row=>row.i.stock===0).length+' 款；仍有現貨但暫無可售 '+rows.filter(row=>row.i.stock>0).length+' 款':'')+(inventoryMode()?' · 已下架 '+rows.filter(row=>row.i.archived).length+' 款':'')
if(stockView==='list'){$('#tiles').innerHTML=stockList(rows)||panel(empty(d.items.length?'找不到符合條件的貨品。':session?.role==='viewer'?'未有貨品可供查閱。':'新增一件貨品，或到「店舖」匯入 CSV。')+stockEmptyActions());void hydrateImages($('#tiles'));return}
let groups=new Map();for(const {i,available} of rows){if(!groups.has(i.name))groups.set(i.name,[]);groups.get(i.name).push({i,available})}
$('#tiles').innerHTML=[...groups].map(([name,arr])=>{let {i,available:n}=arr.find(x=>selected[name]===x.i.id)||arr[0]
return '<article class="tile">'+btn('detail:'+i.id,img(i)+pill(i.archived?'已下架':n?'可售 '+n:'已售罄',i.archived||n<=i.low?'amber':''),'photo','aria-label="查看 '+esc(name)+'"')+'<div class="tilebody">'+line('<h3 class="grow" title="'+esc(name)+'">'+esc(name)+'</h3>'+(inventoryMode()?btn('edit:'+i.id,icon('edit'),'ghost qty','aria-label="修改款式"'):''))+sub(esc([specText(i),visibleCode(i)].filter(Boolean).join(' · ')))+'<div class="choices">'+visibleVariants(arr,i).map(({i:x})=>variantChoice(x,i,arr)).join('')+(arr.length>4?btn('detail:'+i.id,'全部 '+arr.length+' 款','small','aria-label="查看 '+esc(name)+' 全部 '+arr.length+' 款"'):'')+'</div>'+line('<b class="amount">'+dollars(i.price)+'</b>'+(inventoryMode()?'':btn('plus:'+i.id,icon('plus'),'plus',(n<=(cart[i.id]||0)?'disabled ':'')+'aria-label="加入訂單"')))+'</div></article>'}).join('')||'<div style="grid-column:1/-1">'+panel(empty(d.items.length?'找不到符合條件的貨品。':'新增一件貨品，或到「店舖」匯入 CSV。')+stockEmptyActions())+'</div>';void hydrateImages($('#tiles'))}
function productPhotos(i){return [...new Set([i.img,...(i.extraImages||[])].filter(Boolean))]}
function photoDialog(i,index=0){
 const urls=productPhotos(i),at=Number.isSafeInteger(index)&&index>=0&&index<urls.length?index:0,url=urls[at];
 modal('商品大圖',(url?'<div class="hero hero-large">'+img({...i,img:url})+'</div>':img(i))+
  sub(esc(itemText(i))+(urls.length?' · 第 '+(at+1)+' / '+urls.length+' 張':''))+
  (urls.length>1?row(btn('photo:'+i.id,'上一張','small','data-index="'+(at-1)+'" '+(at===0?'disabled':''))+btn('photo:'+i.id,'下一張','small','data-index="'+(at+1)+'" '+(at===urls.length-1?'disabled':''))):'')+
  btn('detail:'+i.id,'返回商品詳情','wide primary'));
}
function detail(i){let a=d.items.filter(x=>x.name===i.name&&(inventoryMode()||!x.archived))
 const moves=(d.moves||[]).filter(m=>m.itemId===i.id).slice(0,10)
modal(session?.role==='viewer'?'貨品資料':'選擇款式',(productPhotos(i).length?productPhotos(i).map((url,j)=>'<div class="hero">'+btn('photo:'+i.id,img({...i,img:url}),'hero zoom','data-index="'+j+'" aria-label="查看大圖，第 '+(j+1)+' 張"')+'</div>').join(''):'<div class="hero">'+img(i)+sub('未有相片')+'</div>')+line('<h2 class="wrap">'+esc(i.name)+'</h2><b class="amount">'+dollars(i.price)+'</b>')+sub(esc([visibleCode(i),i.barcode?'條碼 '+i.barcode:'',i.supplier].filter(Boolean).join(' · ')))+sub(esc(['狀態：'+(i.archived?'已下架':'上架中'),'低庫存提示線：'+(i.low??0),...(session?.role==='viewer'?[]:['成本：'+(i.costKnown?'HK$0（已核實）':i.cost?dollars(i.cost):'未確認')])].join(' · ')))+'<div class="stack">'+a.map(x=>btn('detail:'+x.id,thumb(x)+grow(esc(specText(x)||visibleCode(x)||'標準款'))+(x.archived?'已下架':'可售 '+free(d,x)),'wide '+(x===i?'active':''))).join('')+'</div>'+line('現貨 '+i.stock+'　已預留 '+held(d,i.id)+'　可售 '+(i.archived?0:free(d,i)))+sub(groupsFor(i).map(g=>esc(g.name)).join(' · '))+(moves.length?btn('movementLog:'+i.id,'全部庫存異動','small')+'<details class="product-details"><summary>庫存移動歷史（最近 '+moves.length+' 筆）</summary><div class="stack">'+moves.map(m=>sub(esc(new Date(m.at).toLocaleString('zh-HK',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})+' · '+esc(m.sku)+' · 現貨 '+(m.after-m.delta)+' → '+m.after+'（'+(m.delta>0?'+':'')+m.delta+'）· '+esc(m.reason)+(m.batch?' · '+esc(m.actor):'')))).join('')+'</div></details>':sub('未有庫存移動紀錄。'))+(session?.role==='viewer'?sub('只可查閱貨品及庫存，不能修改或開單。'):inventoryMode()?pair(btn('edit:'+i.id,'修改／補貨')+btn('variant:'+i.id,'新增同款規格'))+pair(btn('copyProduct:'+i.id,'複製貨品')+btn('variantGrid:'+i.id,'批量建立規格')):btn('plus:'+i.id,'加入訂單','primary',i.archived||free(d,i)<=(cart[i.id]||0)?'disabled':'')+btn('pre:'+i.id,'登記到貨候補')))}
function basket(){let ls=cartList(),blocked=ls.some(i=>i.archived||!i.id||i.qty>free(d,i));return line('<h3>本張訂單</h3>'+pill(sum(ls,l=>l.qty)+' 件'))+(ls.length?ls.map(i=>row(thumb(i)+grow('<b>'+esc(i.name)+'</b><br>'+sub(esc([specText(i),dollars(i.price),i.archived?'已下架':i.qty>free(d,i)?'可售數量不足':''].filter(Boolean).join(' · '))))+line(btn('minus:'+i.id,'−','qty','aria-label="減少 '+esc(itemText(i))+' 數量"')+btn('cartQty:'+i.id,i.qty,'qty cart-qty','aria-label="輸入 '+esc(itemText(i))+' 數量，目前 '+i.qty+' 件"')+btn('plus:'+i.id,'+','qty',(i.archived||i.qty>=Math.min(free(d,i),9999)?'disabled ':'')+'aria-label="增加 '+esc(itemText(i))+' 數量"')),'pad')).join(''):empty('點選貨品相片揀款，<br>按 ＋ 加入訂單。'))+line('貨品小計<b class="amount">'+dollars(cartTotal())+'</b>')+(blocked?sub('有貨品已下架或庫存不足，請先調整本單數量。'):'')+'<div class="checkout-choices">'+btn('checkout:direct','直接開單','primary wide',ls.length&&!blocked?'':'disabled')+sub('建立正式訂單，按實際情況記錄付款。')+btn('checkout','建立留貨單','wide',ls.length&&!blocked?'':'disabled')+sub('毋須先付款；暫時預留可售庫存。交付時才扣現貨。')+'</div>'+(ls.length?btn('clear','清空本單','ghost small'):'')}
function editCartQuantity(item){
 const available=item.archived?0:Math.min(free(d,item),9999)
 modal('更改訂單數量',row(thumb(item)+grow(esc(itemText(item))))+
  sub('目前可售 '+available+' 件。輸入 0 可從本單移除。')+
  input('qty','數量',cart[item.id],'number','required min="0" max="'+available+'" step="1" inputmode="numeric"')+
  submit('確認數量')+btn('basket','返回本張訂單','wide ghost'),form=>{
   check(allowed('cartQty')&&!pendingMarker(),'請先核對權限及上次提交')
   const current=d.items.find(i=>i.id===item.id)
   check(current&&cart[item.id],'本單貨品已改變，請返回訂單重新選擇')
   const qty=integer(form.qty,0,9999)
   check(qty===0||!current.archived&&qty<=free(d,current),'貨品已下架或可售庫存不足，請減少數量')
   if(qty)cart[item.id]=qty
   else delete cart[item.id]
   if(!Object.keys(cart).length)checkoutDraft={}
   render()
   modal('本張訂單',basket())
  })
}

async function resize(file,square=false){
 check(file&&/^image\/(png|jpeg|webp)$/.test(file.type)&&file.size<=12e6,'請使用 12 MB 內的 JPG、PNG 或 WebP。HEIC 請先轉為 JPG。');
 let bmp;
 try{bmp=await createImageBitmap(file,{imageOrientation:'from-image'})}
 catch{throw Error('未能讀取相片，請另存為 JPG 後再試')}
 try{
  const side=Math.min(bmp.width,bmp.height),w=square?side:bmp.width,h=square?side:bmp.height;
  const scale=Math.min(1,560/Math.max(w,h)),can=document.createElement('canvas');
  can.width=Math.max(1,Math.round(w*scale));can.height=Math.max(1,Math.round(h*scale));
  const g=can.getContext('2d');g.fillStyle='white';g.fillRect(0,0,can.width,can.height);
  g.drawImage(bmp,(bmp.width-w)/2,(bmp.height-h)/2,w,h,0,0,can.width,can.height);
  return can.toDataURL('image/jpeg',.72);
 }finally{bmp.close()}
}
// Keep assigned barcodes searchable and exportable while hiding automatic codes in daily use.
function visibleCode(item){
 const code=item.sku||''
 return /^TM-[0-9A-F]{10}$/.test(code)&&(!item.id||code==='TM-'+item.id.slice(0,10))?'':code
}
function productCaption(item){return [itemText(item),visibleCode(item)].filter(Boolean).join(' · ')}
function specText(item){return [item.color,item.size].filter(Boolean).join(' · ')}
function itemText(item){return [item.name,specText(item)].filter(Boolean).join(' · ')}
function gridDialog(i){
 const axes=['顏色','尺碼',''];
 modal('批量建立規格',sub(esc(i.name)+' · 每批最多 50 款。用逗號分隔選項，清空不用的規格。')+
  input('prefix','貨號前綴','','text','required maxlength="36" placeholder="例如 BAG"')+
  axes.map((label,k)=>pair(input('label'+k,'規格 '+(k+1),label,'text','maxlength="16"')+
   input('values'+k,'選項','','text','maxlength="500" placeholder="'+['黑色，白色','S，M，L','例如 長袖，短袖'][k]+'"'))).join('')+
  submit('預覽組合'),f=>{
   const items=variantGrid(i,f.prefix,axes.map((_,k)=>({label:f['label'+k],values:f['values'+k]})));
   modal('確認新增 '+items.length+' 款',sub('現貨預設為零，成本未確認可填 0。所有款式會一併儲存。')+
    items.map((item,j)=>panel('<h3>'+esc(specText(item))+'</h3>'+
     input('sku'+j,'貨號',item.sku,'text','required maxlength="40"')+
     pair(price('price'+j,'售價 HK$',item.price/100)+price('cost'+j,'成本 HK$',item.cost/100))+
     input('qty'+j,'現貨',0,'number','required min="0" max="999999"'))).join('')+submit('確認建立全部款式'),
    values=>update(n=>{
     check(mergeEqual(n.items.find(v=>v.id===i.id),i),'原貨品已更新，請重新預覽');
     for(const [j,item] of items.entries())upsert(n,{...item,sku:values['sku'+j],price:cents(values['price'+j]),
      cost:cents(values['cost'+j],true),stock:integer(values['qty'+j])},pro);
    },'已建立全部款式',true,false));
  });
}
function edit(i,variant=false,duplicate=false){
 const x=i?structuredClone(i):{id:uid(),name:'',sku:'',specs:[],stock:0,low:3,cost:0,price:0,img:''}
 if(variant){if(!duplicate){delete x.extraImages;delete x.groupIds;delete x.art;x.img=''}delete x.skuHistory;delete x.stockAdjustmentReason;x.id=uid();x.sku='';x.archived=false;x.stock=0;x.inbound=0;delete x.barcode}
 if(duplicate)delete x.barcode
 let promise=Promise.resolve()
 const reserved=held(d,x.id),minimum=reserved+(cart[x.id]||0)
 const existing=i&&!variant&&d.orders.some(o=>o.lines.some(l=>l.id===x.id))
 const locked=minimum>0,initial=attributeRows(x)
 const suggestions=new Set(d.items.slice(-100).flatMap(item=>attributeRows(item).map(a=>a.label)))
 const details=input('sku','貨號',x.sku,'text','maxlength="40" placeholder="留空自動產生"'+(locked?' readonly':''))+input('barcode','條碼（選填）',x.barcode||'','text','maxlength="64" autocomplete="off" placeholder="獨立於貨號；店內不可重複"')+
 '<label><input type="checkbox" name="zeroCost" '+(x.costKnown===true?'checked':'')+'> 已核實成本為零（例如贈品）</label>'+
 pair(price('cost','每件成本 HK$',x.cost/100)+input('low','低庫存提示線',x.low,'number','required min="0" max="999999"'))+
 input('supplier','供應商',x.supplier,'text','maxlength="80"')+
 pair(input('leadDays','補貨交期（日）',x.leadDays??7,'number','required min="1" max="180"')+input('bufferDays','安全庫存（日）',x.bufferDays??3,'number','required min="0" max="90"'))+
 input('inbound','已訂購未到貨',x.inbound??0,'number','required min="0" max="999999"')
 const photo='<label class="photo-input"><span id="preview">'+img(x)+'</span><span>選擇貨品相片</span><input type="file" id="photo" '+(session?.managed?'multiple':'')+' accept="image/jpeg,image/webp,image/png"></label>'
 modal(duplicate?'複製貨品':!i?'新增貨品':variant?'新增同款規格':'修改貨品及補貨',
  (duplicate?sub('請修改名稱或規格並確認新現貨。貨號留空會自動產生，不會複製舊庫存及交易。'):'')+row(photo+btn('removeImage','移除相片','small ghost'))+
  (session?.managed?'<label><input type="checkbox" id="squareCrop"> 新相片置中裁成正方形</label>'+sub('最多 6 張。第一張為主圖，儲存款式後才上載。移除只解除貨品連結。')+'<div id="photoList"></div>':'')+
  groupFields(x)+input('name','貨品名稱',x.name,'text','required maxlength="60"')+
  pair(price('price','售價 HK$',x.price/100||'')+input('stock','現貨數量',duplicate?'':x.stock,'number','required min="'+minimum+'" max="999999"'))+
  (i&&!variant?select('stockReasonType','庫存調整類別',['盤點','補貨','損壞','遺失','退貨','其他'],'盤點')+input('stockReason','原因說明（現貨有變時必填）',x.stockAdjustmentReason||'','text','maxlength="80" placeholder="例如：盤點發現少兩件"'):'')+
  '<small id="availableStock" role="status"></small>'+select('listingStatus','上架狀態',['上架中','已下架'],x.archived?'已下架':'上架中')+sub('下架不會刪除庫存或歷史訂單，已開立的訂單仍可完成。')+
  '<div class="spec-editor"><div id="specRows"></div><datalist id="specLabels">'+[...suggestions].map(s=>'<option value="'+esc(s)+'"></option>').join('')+'</datalist>'+
  (locked?sub('已預留或已加入本張訂單，暫時不能更改規格及貨號；名稱修正仍可儲存。'):'<button type="button" id="addSpec" class="small">'+icon('plus')+'新增規格</button>')+'</div>'+
  '<details class="product-details"><summary>貨號、成本及補貨設定</summary><div class="stack">'+details+'</div></details>'+
  submit('儲存款式'),async f=>{
   await promise
   const stock=integer(f.stock),archived=f.listingStatus==='已下架';
   check(!archived||!cart[x.id],'請先從未完成訂單移除此貨品');
   check(stock>=held(d,x.id)+(cart[x.id]||0),'請先移除本張訂單內超額的貨品')
   const reason=(f.stockReason||'').trim(),reasonType=f.stockReasonType||'盤點'
   if(i&&!variant&&stock!==x.stock)check(reason,'現貨數量有變，請填寫庫存調整原因')
   check([...reason].length<=80&&!/[\x00-\x1f\x7f-\x9f]/.test(reason),'庫存調整原因最多 80 字，且不可包含控制字元')
   stockAdjustmentReason(reason,reasonType)
   const pairs=$$('#specRows .spec-row').map(el=>({label:el.querySelector('.spec-label').value.trim(),value:el.querySelector('.spec-value').value.trim()}))
   const unchanged=!variant&&!x.specs&&JSON.stringify(pairs)===JSON.stringify(initial)
   const fields=unchanged?{}:specFields(pairs)
   const sku=f.sku.trim()||x.sku||'TM-'+x.id.slice(0,10)
   if(d.catalogGroups?.length)x.groupIds=d.catalogGroups.filter(g=>g.type==='tag'?f['tag_'+g.id]:f['group_'+g.type]===g.id).map(g=>g.id);
   delete x.costKnown;
   if(f.zeroCost){check(cents(f.cost||'0',true)===0,'已勾選零成本，請將成本填為 0');x.costKnown=true}
   const skuHistory=Array.isArray(x.skuHistory)?[...x.skuHistory]:[]
   if(i&&x.sku&&sku!==x.sku&&!skuHistory.includes(x.sku))skuHistory.push(x.sku)
   await update(n=>upsert(n,{...x,...fields,archived,sku,skuHistory,name:f.name,price:cents(f.price),cost:cents(f.cost||'0',true),stock,low:integer(f.low),barcode:f.barcode||'',supplier:f.supplier.trim(),leadDays:integer(f.leadDays,1,180),bufferDays:integer(f.bufferDays,0,90),inbound:integer(f.inbound)},pro,reason,reasonType),'貨品已儲存')
   q='';filter=archived?'archived':'all';selected[f.name.trim()]=x.id;if(tab===0)tab=8;render()
  })
 const list=$('#specRows'),add=$('#addSpec')
 function appendSpec(label='',value=''){
  if(list.children.length>=6)return
  const el=document.createElement('div')
  el.className='spec-row'
  const attrs='required '+(locked?'readonly ':'')
  el.innerHTML=input('specLabel','規格名稱',label,'text',attrs+'class="spec-label" maxlength="16" list="specLabels" placeholder="例如容量"')+
   input('specValue','內容',value,'text',attrs+'class="spec-value" maxlength="40" placeholder="例如 500 ml"')+
   (locked?'':'<button type="button" aria-label="移除此規格" class="ghost small">'+icon('close')+'</button>')
  list.append(el)
  if(add){
   add.hidden=list.children.length>=6
   el.querySelector('button').onclick=()=>{el.remove();add.hidden=false;add.focus()}
  }
  return el
 }
 initial.forEach(a=>appendSpec(a.label,a.value))
 if(add)add.onclick=()=>appendSpec()?.querySelector('input').focus()
 if(variant&&!initial.length)add.click()
 $('.product-details').addEventListener('invalid',()=>$('.product-details').open=true,true)
 const stockInput=$('[name=stock]')
 stockInput.oninput=()=>{let t=minimum?'預留及本單 '+minimum+' 件 · '+(stockInput.value>=minimum?'可售 '+(stockInput.value-minimum)+' 件':'現貨最少 '+minimum+' 件'):'';const n=Number(stockInput.value);if(i&&!variant&&Number.isInteger(n)&&n!==x.stock)t+=(t?' · ':'')+'由 '+x.stock+' 調整為 '+n+'（'+(n>x.stock?'+':'')+(n-x.stock)+'），請填寫原因';$('#availableStock').textContent=t}
 stockInput.oninput()
 const remove=$('[data-do=removeImage]'),picker=$('#photo'),gallery=$('#photoList');
 const pictures=()=>[x.img,...(x.extraImages||[])].filter(Boolean);
 function refreshPhotos(images){
  x.img=images[0]||'';
  if(images.length>1)x.extraImages=images.slice(1);else delete x.extraImages;
  remove.hidden=!(x.img||x.art);$('#preview').innerHTML=img(x);
  if(gallery){
   gallery.innerHTML=images.map((url,j)=>line(thumb({...x,img:url})+grow(j?'相片 '+(j+1):'主圖')+
    (j?'<button type="button" class="small" data-cover="'+j+'">設為主圖</button><button type="button" class="small" data-up="'+j+'">前移</button>':'')+
    '<button type="button" class="small" data-remove="'+j+'">移除</button>')).join('');
   hydrateImages(gallery);
  }
  hydrateImages($('#preview'));
 }
 if(gallery)gallery.onclick=e=>{
  const b=e.target.closest('button');if(!b||picker.disabled)return;
  const images=pictures(),j=Number(b.dataset.up??b.dataset.cover??b.dataset.remove);
  const [selected]=images.splice(j,1);
  if(b.dataset.up)images.splice(j-1,0,selected);
  if(b.dataset.cover)images.unshift(selected);
  refreshPhotos(images);
 };
 refreshPhotos(pictures());
 picker.onchange=e=>{
  const files=Array.from(e.target.files);if(!files.length)return;
  picker.value='';picker.disabled=remove.disabled=true;
  const pending=(async()=>{
   const images=gallery?pictures():[];
   check(images.length+files.length<=6,'每款最多 6 張相片，請先移除部分相片');
   const square=!!$('#squareCrop')?.checked;
   for(const file of files){
    const image=await resize(file,square);
    if(!remove.isConnected)return;
    check(!images.includes(image),'相片重複，請重新選擇');images.push(image);
   }
   delete x.art;refreshPhotos(images);$('#error').textContent='';
  })().finally(()=>{picker.disabled=remove.disabled=false});
  promise=pending;
  pending.catch(err=>{if(promise===pending&&remove.isConnected){promise=Promise.resolve();fail(err)}});
 };
 remove.onclick=()=>{delete x.art;refreshPhotos(pictures().slice(1))};

}
function methodList(){return ['現金',...d.methods.map(m=>m.type+' · '+m.label),'其他']}
function salesChannelsEnabled(){return !!(session?.managed&&signupOptions.sales_channels)}
function canManageSalesChannels(){return salesChannelsEnabled()&&session.role==='owner'&&session.entitlement?.active&&session.entitlement.email_verified!==false}
function channelPicker(){
 if(!salesChannelsEnabled())return '';
 const active=salesChannels(d).filter(channel=>!channel.archived),byId=new Map(active.map(channel=>[channel.id,channel]));
 const recent=[...new Set([...d.orders].sort((a,b)=>b.at-a.at||a.id.localeCompare(b.id)).map(o=>o.salesChannel?.id).filter(id=>byId.has(id)))].slice(0,3);
 const option=channel=>'<option value="'+esc(channel.id)+'">'+esc(channel.name)+'</option>';
 return '<label>銷售渠道<select name="salesChannel"><option value="">未指定</option>'+
  (recent.length?'<optgroup label="最近使用">'+recent.map(id=>option(byId.get(id))).join('')+'</optgroup>':'')+
  '<optgroup label="其他渠道">'+active.filter(channel=>!recent.includes(channel.id)).map(option).join('')+'</optgroup></select></label>';
}
function channelManagement(){
 check(canManageSalesChannels(),'此帳戶沒有管理銷售渠道的權限');
 const custom=d.salesChannels||[];
 modal('管理銷售渠道',sub('預設：'+builtInSalesChannels.map(channel=>esc(channel.name)).join('、'))+
  (custom.length?custom.map(channel=>line(grow(esc(channel.name))+(channel.archived?pill('已封存','quiet'):
   row(btn('editChannel:'+channel.id,'改名','small')+btn('archiveChannel:'+channel.id,'封存','small warn'))),'pad')).join(''):
   empty('未有自訂渠道'))+btn('editChannel','新增自訂渠道','primary wide'));
}
function editSalesChannel(id){
 check(canManageSalesChannels(),'此帳戶沒有管理銷售渠道的權限');
 const existing=id?d.salesChannels?.find(channel=>channel.id===id&&!channel.archived):null;
 check(!id||existing,'找不到可更改的渠道');
 modal(existing?'更改渠道名稱':'新增自訂渠道',
  input('channelName','渠道名稱',existing?.name||'','text','required maxlength="40"')+
  sub('已開立的訂單會保留當時的渠道名稱。')+submit('儲存渠道'),async form=>{
   await update(n=>saveSalesChannel(n,id,form.channelName),'已儲存渠道');
   channelManagement();
  });
}
function confirmArchiveChannel(id){
 check(canManageSalesChannels(),'此帳戶沒有管理銷售渠道的權限');
 const existing=d.salesChannels?.find(channel=>channel.id===id&&!channel.archived);
 check(existing,'找不到可封存的渠道');
 modal('封存渠道',sub('封存「'+esc(existing.name)+'」後，新訂單不能選擇此渠道。舊單及報表仍可查閱。')+submit('確認封存'),async()=>{
  await update(n=>archiveSalesChannel(n,id),'已封存渠道');
  channelManagement();
 });
}
function orderDiscountsEnabled(){return !!(session?.managed&&signupOptions.order_discounts&&session.role!=='viewer')}
function checkoutPricingFields(){
 return '<details class="shop-details"><summary>折扣及指定成交價（選填）</summary><div class="stack">'+
 pair(select('pricingMode','折扣方式',['不減單','固定金額 HK$','百分比 %'])+input('pricingValue','折扣金額／百分比',0,'number','min="0" max="999999.99" step="0.01" inputmode="decimal"'))+
 sub('百分比填 10 即減 10%；運費不參與折扣。留空成交單價即使用原價。')+
 cartList().map(i=>input('unit_'+i.id,esc(itemText(i))+' · 原價 '+dollars(i.price),'','number','min="0" max="999999.99" step="0.01" inputmode="decimal"')).join('')+
 input('pricingReason','調整原因','','text','maxlength="160"')+'</div></details>';
}
function checkoutPricing(f,lines,fee,requireReason=false){
 const mode=({'不減單':'none','固定金額 HK$':'fixed','百分比 %':'percent'})[f.pricingMode];
 check(mode,'請選擇折扣方式');
 const value=mode==='none'?0:cents(f.pricingValue||'0',true),overrides=Object.fromEntries(lines.filter(i=>f['unit_'+i.id]!=null&&f['unit_'+i.id]!=='').map(i=>[i.id,cents(f['unit_'+i.id],true)]));
 const q=quoteOrderPricing(lines,fee,mode,value,overrides);
 const changed=q.discount||q.lines.some(l=>l.originalPrice!==l.unitPrice);
 const pricing=changed?{mode,value,overrides,reason:(f.pricingReason||'').trim()}:null;
 if(requireReason&&pricing)pricingSnapshot(lines,fee,pricing);
 return {q,pricing};
}
function orderPricingDetails(o){
 if(!o.pricing)return '';
 const p=o.pricing;
 return '<details class="shop-details"><summary>成交價及折扣</summary><div class="stack">'+
 p.lines.map((l,i)=>line(grow(esc(itemText(o.lines[i]))+' × '+l.qty+'<br>'+sub('原價 '+dollars(l.originalPrice)+' · 成交單價 '+dollars(l.unitPrice)+' · 分攤折扣 '+dollars(l.discount)))+'<b>'+dollars(l.net)+'</b>')).join('')+
 line('原價貨品小計<b>'+dollars(p.originalSubtotal)+'</b>')+line('指定單價後小計<b>'+dollars(p.subtotal)+'</b>')+
 line('全單折扣<b>'+dollars(p.discount)+'</b>')+sub('原因：'+esc(p.reason))+'</div></details>';
}
function checkout(mode='hold'){
const direct=mode==='direct';
check(cartList().length&&cartList().every(i=>i.id&&!i.archived&&i.qty<=free(d,i)),'請先調整已下架或庫存不足的貨品');
modal(direct?'直接開單':'建立留貨單','<div class="checkout-mode">'+pill(direct?'正式訂單':'限時留貨',direct?'':'amber')+sub(direct?'按客人的實際付款情況開單。':'毋須付款，先為客人預留貨品。')+'</div>'+cartList().map(i=>row(thumb(i)+grow(esc(i.name)+' × '+i.qty+'<br>'+sub(esc(specText(i))))+dollars(i.qty*i.price))).join('')+customerPicker(direct)+channelPicker()+pair(select('ship','交收方式',['自取','順豐送貨','順豐自提點','順豐智能櫃','香港郵政','其他速遞'])+ (direct?select('payment','付款及交付',['待付款','已付款','已付款及已自取']):input('hours','留貨時數',24,'number','required min="1" max="720"')))+'<div class="stack" id="delivery" hidden>'+pair(input('receiver','收件人')+input('tel','聯絡電話','','tel','required maxlength="24" autocomplete="off"'))+input('where','地址／取件點編號','','text','required maxlength="240"')+sub('只收集寄件所需資料。交付後可清除。')+'</div>'+'<details class="shop-details"'+(direct?' open':'')+'><summary>'+(direct?'付款方式及運費':'預設付款方式及運費（留貨不用付款）')+'</summary>'+pair(select('method',direct?'客人付款方式':'日後付款方式',methodList())+price('fee','向客人收取運費',0))+'</details>'+(orderDiscountsEnabled()?checkoutPricingFields():'')+'<small id="holdUntil" role="status"></small><b id="due" role="status" class="amount"></b>'+sub(direct?'請先核對實際收款及交付情況；Tallymint 只記錄，不代收款。返回本張訂單後須重新確認付款狀態。':'留貨不會向客人扣款。確認購買後可轉正式訂單。')+submit(direct?'確認開單':'確認留貨')+btn('basket','返回本張訂單','ghost wide'),async f=>{const pricing=orderDiscountsEnabled()?checkoutPricing(f,cartList(),cents(f.fee||'0',true),true).pricing:null;let o=await createOrder(n=>place(n,cart,{...f,customerId:checkoutCustomer(n,f),pricing,mode,directState:{待付款:'unpaid',已付款:'paid',已付款及已自取:'sent'}[f.payment]},pro),direct?'已建立正式訂單':'已建立留貨');cart={};checkoutDraft={};stashCheckoutDraft();orderQuery=ordersFrom=ordersUntil='';orderPage=1;stage='all';tab=1;render();orderView(o,true)})
// Restore this cart's non-payment details only; always reconfirm payment.
for(const field of $$('dialog input[name],dialog select[name]'))if(field.name!=='payment'&&Object.hasOwn(checkoutDraft,field.name))field.value=checkoutDraft[field.name];
const capture=()=>{
 for(const field of $$('dialog input[name],dialog select[name]'))if(field.name!=='payment'){
  if(field.disabled)delete checkoutDraft[field.name];else checkoutDraft[field.name]=field.value;
 }
};
const form=$('dialog').querySelector('form');const fillCustomerShipping=bindCustomerPicker(form,direct?'散客':'');form.addEventListener?.('input',capture);form.addEventListener?.('change',capture);
let toggle=()=>{let off=$('[name=ship]').value==='自取';$('#delivery').hidden=off;$$('#delivery input').forEach(x=>x.disabled=off);if(direct){const payment=$('[name=payment]');const opt=payment.options[2];opt.disabled=!off;if(!off&&payment.selectedIndex===2)payment.selectedIndex=1}if(off){for(const field of $$('#delivery input'))field.value=''}else fillCustomerShipping();capture()}
const hours=$('[name=hours]')
if(hours){hours.oninput=()=>$('#holdUntil').textContent=hours.value>=1&&hours.value<=720?'預計留貨至 '+dt(Date.now()+Number(hours.value)*3600000)+'（香港時間）':'請填寫 1 至 720 小時';hours.oninput()}
toggle();$('[name=ship]').onchange=toggle;let total=()=>{if(!orderDiscountsEnabled()){$('#due').textContent='合計 '+dollars(cartTotal()+Math.round((Number($('[name=fee]').value)||0)*100));return}try{const f=Object.fromEntries($$('dialog input[name],dialog select[name]').map(x=>[x.name,x.value]));const {q}=checkoutPricing(f,cartList(),cents(f.fee||'0',true));$('#due').textContent='合計 '+dollars(q.total)+' · 貨品 '+dollars(q.total-q.fee)+' · 運費 '+dollars(q.fee)}catch(e){$('#due').textContent=e.message||'請核對折扣'}};total();$('[name=fee]').oninput=total;if(orderDiscountsEnabled()){form.addEventListener('input',total);form.addEventListener('change',total)}}
const orderLines=o=>o.lines.map(x=>esc(itemText(x)+' × '+x.qty)).join('<br>')
function orderTone(o){return ['hold','unpaid'].includes(o.state)?'amber':['paid','sent'].includes(o.state)?'green':'quiet'}
function orderStatus(o){
 if(o.state==='paid'&&o.kind==='preorder'&&!readyToDispatch(o))return '已付款 · 等到貨';
 if(o.state==='paid')return '已付款待交收'
 if(o.state==='sent')return o.ship==='自取'?'已自取':'已寄出'
 return states[o.state]
}
function preorderEnabled(){return !!(session?.managed&&signupOptions.preorders)}
function preorderVisible(){return !!(session?.managed&&(signupOptions.preorders||d.preorderBatches?.length))}
function batchStatus(b){return b.completed?'已完成':Date.now()<b.opensAt?'未開始':batchOpen(b)?'接受預訂':'已截單'}
function preorderWorkbench(){
 const body=(d.preorderBatches||[]).map(b=>{
  const i=d.items.find(x=>x.id===b.itemId),c=batchCounts(d,b);
  return panel(row(thumb(i)+grow('<b>'+esc(b.name)+'</b><br>'+sub(esc(itemText(i))))+pill(batchStatus(b)))+
  sub('截單 '+dt(b.closesAt)+' · 預計到貨 '+dt(b.expectedAt))+
  line('預訂件數<b>'+c.booked+' / '+b.capacity+'</b>')+line('實際到貨<b>'+b.received+'</b>')+
  line('已到貨待分配<b>'+batchAvailable(d,b)+'</b>')+line('未到貨（批次上限）<b>'+(b.capacity-b.received)+'</b>')+
  btn('batchView:'+b.id,'查看批次','wide'),'stack');
 }).join('');
 modal('預訂及代購批次',(preorderEnabled()?btn('batchNew','建立預訂批次','primary wide'):'')+sub('未到貨不計現貨；到貨後先保留給批次，分配才連結訂單。')+(body||empty('未有預訂批次。')));
}
function hkInput(ms){return dt(ms).replace(' ','T')}
function hkDate(s){const t=Date.parse(s+'+08:00');check(Number.isSafeInteger(t),'請核對香港時間');return t}
function batchNew(){
 check(preorderEnabled()&&d.items.some(i=>!i.archived),'請先建立上架貨品');
 const opts=d.items.filter(i=>!i.archived).map(i=>'<option value="'+esc(i.id)+'">'+esc(i.sku+' · '+itemText(i))+'</option>').join('');
 modal('建立預訂批次',input('name','批次名稱')+'<label>貨品及規格<select name="itemId">'+opts+'</select></label>'+
 input('capacity','預訂上限',10,'number','required min="1" max="999999" step="1"')+
 input('opensAt','開始時間（香港）',hkInput(Date.now()),'datetime-local','required')+
 input('closesAt','截單時間（香港）',hkInput(Date.now()+7*86400000),'datetime-local','required')+
 input('expectedAt','預計到貨時間（香港）',hkInput(Date.now()+14*86400000),'datetime-local','required')+submit('建立批次'),async f=>{
  await update(n=>addPreorderBatch(n,{...f,opensAt:hkDate(f.opensAt),closesAt:hkDate(f.closesAt),expectedAt:hkDate(f.expectedAt)}),'已建立預訂批次');preorderWorkbench();
 });
}
function batchView(id){
 const b=(d.preorderBatches||[]).find(x=>x.id===id);check(b,'找不到預訂批次');
 const c=batchCounts(d,b),i=d.items.find(x=>x.id===b.itemId),edit=preorderEnabled()&&!b.completed;
 let body=row(thumb(i)+grow('<b>'+esc(itemText(i))+'</b><br>'+sub(esc(i.sku)))+pill(batchStatus(b)))+
 line('已預訂<b>'+c.booked+' / '+b.capacity+'</b>')+line('到貨／待分配<b>'+b.received+' / '+batchAvailable(d,b)+'</b>')+
 sub('截單 '+dt(b.closesAt)+' · 預計到貨 '+dt(b.expectedAt))+
 (edit&&batchOpen(b)&&!i.archived?btn('batchOrder:'+id,'建立預訂單','primary wide'):'')+
 (edit&&b.received<b.capacity?btn('batchReceive:'+id,'登記實際到貨','wide'):'')+
 (edit?btn('batchDelay:'+id,'更新預計到貨','wide ghost'):'')+
 (edit&&Date.now()>=b.closesAt&&!c.pending.length?btn('batchComplete:'+id,'完成批次','wide'):'');
 body+=c.orders.map(o=>panel(line(grow(esc(orderNo(o)+' · '+o.customer))+pill(orderStatus(o)))+sub('已分配 '+o.preorderAllocated+' / '+o.lines[0].qty+' 件')+
 btn('order:'+o.id,'查看訂單','small')+(edit&&['paid','unpaid'].includes(o.state)&&o.preorderAllocated<o.lines[0].qty&&batchAvailable(d,b)>0?btn('batchAllocate:'+o.id,'分配到貨','small primary'):'') ,'stack')).join('')||empty('未有預訂單。');
 modal(b.name,body+btn('batchDesk','返回批次','wide ghost'));
}
function batchOrder(id){
 const b=(d.preorderBatches||[]).find(x=>x.id===id);check(preorderEnabled()&&b&&batchOpen(b),'批次未開放或已截單');
 const i=d.items.find(x=>x.id===b.itemId),left=Math.min(9999,b.capacity-batchCounts(d,b).booked);check(left>0,'批次已額滿');
 const discounts=orderDiscountsEnabled()?'<details class="shop-details"><summary>折扣及指定成交價</summary>'+select('pricingMode','折扣方式',['不減單','固定金額 HK$','百分比 %'])+
 input('pricingValue','折扣金額／百分比',0,'number','min="0" max="999999.99" step="0.01"')+
 input('unit_'+i.id,'指定成交單價 HK$','','number','min="0" max="999999.99" step="0.01"')+
 input('pricingReason','調整原因','','text','maxlength="160"')+'</details>':'';
 modal('建立預訂單',row(thumb(i)+grow(esc(itemText(i)))+dollars(i.price))+input('qty','預訂數量',1,'number','required min="1" max="'+left+'" step="1"')+
 customerPicker()+channelPicker()+select('ship','交收方式',['自取','順豐送貨','順豐自提點','順豐智能櫃','香港郵政','其他速遞'])+
 input('receiver','收件人（寄件時必填）','','text','maxlength="80"')+input('tel','電話（寄件時必填）','','tel','maxlength="24"')+input('where','地址／取件點（寄件時必填）','','text','maxlength="240"')+
 select('method','付款方式',methodList())+price('fee','向客人收取運費',0)+discounts+
 '<b id="preorderDue" role="status"></b>'+sub('先建立待付款單，再登記訂金或尾數。未到貨不會扣減現貨。')+submit('建立預訂單'),async f=>{
  const qty=integer(f.qty,1,left),pricing=orderDiscountsEnabled()?checkoutPricing(f,[{...i,qty}],cents(f.fee||'0',true),true).pricing:null;
  const o=await createOrder(n=>place(n,{[i.id]:qty},{...f,customerId:checkoutCustomer(n,f),pricing,mode:'direct',directState:'unpaid',preorderBatchId:id},pro),'已建立預訂單');
  orderView(o);
 });
 const form=$('dialog').querySelector('form'),fillCustomerShipping=bindCustomerPicker(form),preview=()=>{try{const f=Object.fromEntries(new FormData(form)),qty=integer(f.qty,1,left),fee=cents(f.fee||'0',true);$('#preorderDue').textContent='應收 '+dollars(orderDiscountsEnabled()?checkoutPricing(f,[{...i,qty}],fee).q.total:i.price*qty+fee)}catch(e){$('#preorderDue').textContent=e.message}};
 form.addEventListener('input',preview);form.addEventListener('change',preview);form.querySelector('[name=ship]').addEventListener('change',()=>fillCustomerShipping());preview();
}
function batchMutation(a,id){
 check(preorderEnabled(),'目前未開放批次修改');
 const o=a==='batchAllocate'?d.orders.find(x=>x.id===id):null,b=(d.preorderBatches||[]).find(x=>x.id===(o?o.preorderBatchId:id));check(b&&!b.completed,'找不到可修改批次');
 if(a==='batchReceive'||a==='batchAllocate'){
  const max=o?Math.min(batchAvailable(d,b),o.lines[0].qty-o.preorderAllocated):b.capacity-b.received;check(max>0,'沒有可處理數量');
  modal(o?'分配到貨':'登記實際到貨',sub(esc(b.name))+
  input('qty','今次數量',max,'number','required min="1" max="'+max+'" step="1"')+
  sub(o?'只將已到貨貨品連結訂單，現貨總數不變。':'只登記實際收到的數量，現貨增加，未分配數仍不可售。')+submit('確認'),async f=>{
   await update(n=>o?allocatePreorder(n,id,f.qty):receivePreorder(n,id,f.qty),'已更新批次',true,false);batchView(b.id);
  });return;
 }
 if(a==='batchDelay'){modal('更新預計到貨',input('expectedAt','預計到貨（香港時間）',hkInput(b.expectedAt),'datetime-local','required')+submit('儲存'),async f=>{
  await update(n=>{const row=n.preorderBatches.find(x=>x.id===id);row.expectedAt=hkDate(f.expectedAt);check(row.expectedAt>=row.closesAt,'到貨不可早於截單時間')},'已更新預計到貨',true,false);batchView(b.id);
 });return}
 modal('完成批次',sub('截單後及全部訂單已交付或結束才可完成。未分配的實際現貨將恢復可售。')+submit('確認完成'),async()=>{
  await update(n=>{const row=n.preorderBatches.find(x=>x.id===id);check(Date.now()>=row.closesAt&&!batchCounts(n,row).pending.length,'仍有未完成訂單或未截單');row.completed=true},'已完成批次',true,false);preorderWorkbench();
 });
}
function preorderOrderDetails(o){
 if(o.kind!=='preorder')return '';
 const b=(d.preorderBatches||[]).find(x=>x.id===o.preorderBatchId);
 return panel('<h3>預訂／代購</h3>'+sub(esc(b?.name||'批次'))+line('已分配到貨<b>'+o.preorderAllocated+' / '+o.lines[0].qty+' 件</b>')+(b?sub('預計到貨 '+dt(b.expectedAt))+btn('batchView:'+b.id,'查看批次','small'):''),'stack');
}
let ordersFrom='',ordersUntil='',orderPage=1;
const orderSortOptions=[['recent','最近開單優先'],['oldest','最早開單優先'],['amount','金額高至低'],['amountAsc','金額低至高']];
function orders(){
 return title('訂單管理','',(canManageSalesChannels()?btn('channelManagement','渠道管理','small'):'')+
  btn('prelist','到貨候補 '+d.pre.length,'small')+(preorderVisible()?btn('batchDesk','預訂批次','small'):'')+
  btn('tab:0',icon('plus')+'揀貨開單','primary small'))+'<div class="stack"><section class="catalogue-tools" aria-label="訂單搜尋及篩選">'+
  '<div class="order-search"><div class="search">'+icon('search')+'<input type="search" id="orderFind" aria-label="搜尋訂單" value="'+esc(orderQuery)+'" placeholder="單號、客人、經手人、貨品或運單"></div>'+
  '<label>開單日期由<input id="ordersFrom" type="date" value="'+esc(ordersFrom)+'"></label><label>至<input id="ordersUntil" type="date" value="'+esc(ordersUntil)+'"></label></div>'+
  '<div class="filters" role="group" aria-label="訂單狀態">'+Object.entries({all:'全部',...states}).map(([k,v])=>btn('stage:'+k,v,'small '+(stage===k?'active':''),'aria-pressed="'+(stage===k)+'"')).join('')+'</div>'+
  '<div class="line"><small id="orderCount" role="status"></small><label class="small">排序<select id="orderSort" aria-label="訂單排序">'+orderSortOptions.map(([k,l])=>'<option value="'+k+'"'+(orderSort===k?' selected':'')+'>'+l+'</option>').join('')+'</select></label>'+btn('orderReset','清除搜尋及篩選','ghost small')+'</div></section>'+
  '<div id="orders" class="order-list"></div><div id="orderPages" class="order-pages"></div></div>';
}
function showOrders(s){
 const sorters={recent:(a,b)=>b.at-a.at||a.id.localeCompare(b.id),oldest:(a,b)=>a.at-b.at||a.id.localeCompare(b.id),amount:(a,b)=>b.total-a.total||b.at-a.at,amountAsc:(a,b)=>a.total-b.total||b.at-a.at};
 const words=s.trim().toLowerCase().split(/\s+/).filter(Boolean);
 const channelNames=salesChannelsEnabled()?new Map(salesChannels(d).map(channel=>[channel.id,channel.name])):null;
 const rows=d.orders.filter(o=>{
  if(stage!=='all'&&stage!==o.state)return false;
  const date=day(o.at);
  if((ordersFrom&&date<ordersFrom)||(ordersUntil&&date>ordersUntil))return false;
  if(!words.length)return true;
  const channel=channelNames?(o.salesChannel?o.salesChannel.name+' '+(channelNames.get(o.salesChannel.id)||''):'未指定'):'';
  const searchable=[orderNo(o),...orderMemo(o).tags,o.id,o.tracking,o.customer,merchantActorLabel(o),o.address?.name,o.address?.tel,channel,...o.lines.flatMap(i=>[itemText(i),i.sku])].join(' ').toLowerCase();
  return words.every(word=>searchable.includes(word));
 }).sort(sorters[orderSort]||sorters.recent);
 const pageSize=25,totalPages=Math.max(1,Math.ceil(rows.length/pageSize));
 orderPage=Math.min(orderPage,totalPages);
 const dateError=ordersFrom&&ordersUntil&&ordersFrom>ordersUntil;
 const sortLabel=orderSortOptions.find(([k])=>k===orderSort)?.[1]||'最近開單優先';
 $('#orderCount').textContent=dateError?'請將開始日期設於結束日期或之前。':rows.length+' 張訂單 · '+sortLabel;
 const visibleOrders=rows.slice((orderPage-1)*pageSize,orderPage*pageSize);
 $('#orders').innerHTML=(session?.managed&&visibleOrders.length?btn('batchTags','批量加標籤','small'):'')+visibleOrders.map(o=>
  '<article class="order-list-row" data-order-open="'+o.id+'" tabindex="0" role="link" aria-label="打開訂單 '+esc(orderNo(o))+'"><div class="order-identity">'+btn('order:'+o.id,esc(orderNo(o)),'order-number','aria-label="查看訂單 '+esc(orderNo(o))+'"')+
  sub(esc(o.customer)+' · '+day(o.at))+sub('開單人：'+esc(merchantActorLabel(o)))+sub(orderMemo(o).tags.map(t=>'#'+esc(t)).join(' '))+'</div><div class="order-items">'+orderLines(o)+'<br>'+sub(esc(o.ship)+(o.state==='hold'?' · 留貨至 '+dt(o.until)+' HKT':''))+'</div>'+
  '<div class="order-total">'+pill(orderStatus(o),orderTone(o))+'<b>'+dollars(o.total)+'</b></div></article>').join('')||
  panel(empty(d.orders.length?'未有符合條件的訂單':'未有訂單，先選擇貨品開單。')+(d.orders.length?'':btn('tab:0','選擇貨品','primary wide')));
 const orderList=$('#orders');
 if(orderList){
  orderList.onclick=e=>{if(e.target.closest?.('button,a,input,select,label'))return;const row=e.target.closest?.('[data-order-open]');if(row)dispatch('order:'+row.dataset.orderOpen,e.target)};
  orderList.onkeydown=e=>{if(e.key==='Enter'&&e.target.matches?.('[data-order-open]')){e.preventDefault();dispatch('order:'+e.target.dataset.orderOpen,e.target)}}
 }
 const pager=$('#orderPages');
 if(pager)pager.innerHTML=totalPages>1?btn('orderPage:'+(orderPage-1),'上一頁','small',orderPage===1?'disabled':'')+
  sub('第 '+orderPage+' / '+totalPages+' 頁')+btn('orderPage:'+(orderPage+1),'下一頁','small',orderPage===totalPages?'disabled':''):'';
}
const dt=t=>new Date(t+28800000).toISOString().slice(0,16).replace('T',' ')
function correctAddressDialog(o){
 check((session?.managed||!session&&location.pathname==='/demo')&&canCorrectAddress(o),'此訂單不能修改寄件資料');
 const a=o.address||{};
 modal('修改寄件資料',sub('訂單 '+esc(orderNo(o))+' · 只修改本單收件資料，不改客戶檔案、金額或庫存。已交付的訂單不可修改。')+
 input('receiver','收件人',a.name||'')+input('tel','聯絡電話',a.tel||'','tel','required maxlength="24"')+
 input('where','地址／取件點編號',a.where||'','text','required maxlength="240"')+
 select('reason','修改原因',addressReasons,addressReasons[0])+submit('儲存寄件資料'),async f=>{
  await update(n=>{check(mergeEqual(n.orders.find(x=>x.id===o.id),o),'此訂單已更新，請重新查看後再修改');return correctOrderAddress(n,o.id,f,session?.actor||session?.user||'示範店主')},'已更新寄件資料',true,false);
  orderView(d.orders.find(x=>x.id===o.id));
 });
}
function cancelLinesDialog(o){
 check(canAmendOrder(d,o),'只可部分取消未收款的普通訂單');
 modal('部分取消',sub('輸入今次取消的件數。運費不變，確認後釋放預留庫存。')+
  o.lines.map((l,j)=>panel(line(esc(itemText(l))+' · 原有 '+l.qty+' 件')+
   input('cancel'+j,'取消件數',0,'number','required min="0" max="'+l.qty+'" step="1"'))).join('')+
  submit('預覽部分取消'),f=>{
   const quantities=Object.fromEntries(o.lines.map((l,j)=>[l.id,l.qty-integer(f['cancel'+j],0,l.qty)]));
   const preview=structuredClone(d);
   const changed=amendOrder(preview,o.id,quantities,String(o.fee/100),'部分取消',session?.actor||session?.user||'示範店主');
   modal('確認部分取消',o.lines.filter(l=>quantities[l.id]<l.qty).map(l=>line(esc(l.sku)+' · '+l.qty+' → '+quantities[l.id])).join('')+
    line('訂單金額 '+dollars(o.total)+' → '+dollars(changed.total))+submit('確認取消所選件數'),
    ()=>update(n=>{
     check(mergeEqual(n.orders.find(x=>x.id===o.id),o),'訂單已變更，請重新核對');
     amendOrder(n,o.id,quantities,String(o.fee/100),'部分取消',session?.actor||session?.user||'示範店主');
    },'已釋放取消的件數',true,false));
  });
}
function amendOrderDialog(o){
 check((session?.managed||!session&&location.pathname==='/demo')&&canAmendOrder(d,o),'此訂單暫不可修改貨品或運費');
 const oldIds=new Set(o.lines.map(l=>l.id)),available=d.items.filter(i=>!oldIds.has(i.id)&&!i.archived&&free(d,i)>0);
 const added=new Map();let currentSearch='';
 const rowFor=(item,qty,max)=>panel(line(grow('<b>'+esc(itemText(item))+'</b><br>'+sub(esc(item.sku)+(item.archived?' · 已下架':'')))+dollars(item.price))+input('qty_'+item.id,'數量',qty,'number','required min="0" max="'+max+'" step="1" inputmode="numeric"')+sub('最多 '+max+' 件；輸入 0 移除'),'stack');
 modal('修改訂單貨品及運費',sub('只限未收款的普通訂單。原貨品保留成交價；新加入貨品按目前售價。更改規格可先將舊款數量設為 0，再加入新款。')+
 o.lines.map(l=>{const item=d.items.find(i=>i.id===l.id);return rowFor({...l,archived:item?.archived},l.qty,item?.archived?l.qty:Math.min(9999,free(d,item)+l.qty))}).join('')+
 '<div id="amendAdded" class="stack"></div>'+
 '<details class="shop-details"><summary>加入其他貨品／規格</summary>'+input('amendSearch','搜尋貨品或貨號','','search','maxlength="80"')+
 '<label>選擇貨品<select id="amendPick"><option value="">請選擇</option></select></label><button type="button" id="amendAdd" class="small">加入貨品</button></details>'+
 price('fee','運費 HK$',o.fee/100)+select('reason','修改原因',amendmentReasons.filter(v=>v!=='部分取消'),amendmentReasons[0])+
 '<b id="amendTotal" role="status" class="amount"></b>'+submit('確認修改'),async f=>{
  const quantities=Object.fromEntries([...o.lines.map(l=>l.id),...added.keys()].map(id=>[id,f['qty_'+id]]));
  await update(n=>{check(mergeEqual(n.orders.find(x=>x.id===o.id),o),'此訂單已更新，請重新查看後再修改');for(const item of added.values()){const current=n.items.find(x=>x.id===item.id);check(current&&mergeEqual(orderLineSnapshot({...current,qty:1}),orderLineSnapshot({...item,qty:1}))&&!current.archived,'新加入貨品資料已更新，請重新選擇')}return amendOrder(n,o.id,quantities,f.fee,f.reason,session?.actor||session?.user||'示範店主')},'已修改訂單',true,false);orderView(d.orders.find(x=>x.id===o.id));
 });
 const form=$('dialog').querySelector('form'),picker=$('#amendPick'),search=$('[name=amendSearch]');
 const refresh=()=>{const needle=currentSearch.trim().toLowerCase();picker.innerHTML='<option value="">請選擇</option>'+available.filter(i=>!added.has(i.id)&&[itemText(i),i.sku].join(' ').toLowerCase().includes(needle)).slice(0,100).map(i=>'<option value="'+esc(i.id)+'">'+esc(itemText(i)+' · '+i.sku+' · '+dollars(i.price))+'</option>').join('')};
 const oldQty=new Map(o.lines.map(l=>[l.id,l.qty]));
 const total=()=>{try{const rows=[...o.lines,...added.values()];const sum=rows.reduce((n,l)=>n+integer(form.querySelector('[name="qty_'+l.id+'"]').value,0,9999)*l.price,cents(form.querySelector('[name=fee]').value||'0',true));const delta=sum-o.total;const stock=rows.map(l=>{const q=integer(form.querySelector('[name="qty_'+l.id+'"]').value,0,9999),old=oldQty.get(l.id)||0;return q===old?null:itemText(l)+' '+old+'→'+q+' 件（'+(q>old?'本單預留 +'+(q-old):'釋放 '+(old-q))+'）'}).filter(Boolean);$('#amendTotal').textContent='原合計 '+dollars(o.total)+' → 修改後 '+dollars(sum)+'（'+(delta>=0?'+':'-')+dollars(Math.abs(delta))+'）'+(stock.length?'；庫存影響：'+stock.join('、'):'')}catch(e){$('#amendTotal').textContent='請核對數量及金額'}};
 search.oninput=()=>{currentSearch=search.value;refresh()};
 $('#amendAdd').onclick=()=>{const i=available.find(x=>x.id===picker.value);if(!i||added.has(i.id))return;added.set(i.id,i);$('#amendAdded').insertAdjacentHTML('beforeend',rowFor(i,1,Math.min(9999,free(d,i))));refresh();total()};
 form.addEventListener('input',total);refresh();total();
}
function memoDialog(o){
 const previous=orderMemo(o);
 modal('內部備註及標籤',sub('只供店內使用。請勿填寫敏感資料。修改紀錄會保留至刪除客戶資料。')+
  input('note','備註（最多 300 字）',previous.note,'text','maxlength="300"')+
  input('tags','標籤（用逗號分隔）',previous.tags.join('，'),'text','maxlength="249"')+
  submit('儲存備註及標籤'),f=>update(n=>{
   const current=n.orders.find(x=>x.id===o.id);
   check(mergeEqual(current,o),'訂單已更新，請重新核對');
   check(recordMemo(current,f.note,f.tags,session?.actor||session?.user||'示範店主'),'資料未有改動');
  },'已儲存內部紀錄',true,false));
}
function batchTagsDialog(){
 const ids=$$('#orders .order-number').map(b=>b.dataset.do.slice(6));
 const orders=ids.map(id=>d.orders.find(o=>o.id===id)).filter(o=>o&&o.customer!=='已刪除');
 check(orders.length,'本頁沒有可加標籤的訂單');
 modal('批量加標籤',sub('只包括目前訂單清單本頁 '+orders.length+' 張；切換頁面或篩選後請重新核對。')+'<label class="line"><input type="checkbox" id="tagAll"> 全選本頁 '+orders.length+' 張</label>'+input('tag','新標籤','','text','required maxlength="24"')+
  orders.map((o,i)=>'<label><input type="checkbox" name="pick'+i+'"> '+esc(orderNo(o))+' · '+esc(o.customer)+'</label>').join('')+
  '<p id="tagSelected" role="status">已選 0 / '+orders.length+' 張</p>'+submit('加入所選訂單'),f=>update(n=>{
   const tag=clean(f.tag,24);check(!/[,，]/.test(tag),'每次請加一個標籤');
   let count=0;
   orders.forEach((o,i)=>{
    if(!f['pick'+i])return;
    const current=n.orders.find(x=>x.id===o.id);
    check(mergeEqual(current,o),'訂單已更新，請重新核對');
    const {note,tags}=orderMemo(current);
    if(tags.some(t=>t.toLowerCase()===tag.toLowerCase()))return;
    recordMemo(current,note,[...tags,tag].join(','),session?.actor||session?.user||'示範店主');count++;
   });
   check(count,'請選擇未有此標籤的訂單');
  },'已加入標籤',true,false));
 const tagCount=()=>{const n=$$('dialog input[name^=pick]:checked').length;const out=$('#tagSelected'),all=$('#tagAll');if(out)out.textContent='已選 '+n+' / '+orders.length+' 張';if(all)all.checked=!!orders.length&&n===orders.length};
 $('#tagAll').onchange=e=>$$('dialog input[name^=pick]').forEach(x=>x.checked=e.target.checked);
 $('dialog form')?.addEventListener('change',tagCount);tagCount();
}
function orderEvents(o){
 const events=[];
 const add=(at,label)=>{if(Number.isSafeInteger(at)&&at>0)events.push({at,label})};
 add(o.at,'開單 · '+merchantActorLabel(o));
 for(const e of o.internalHistory||[])add(e.at,e.actor+' · 內部紀錄 · '+(e.note||'無備註')+' '+e.tags.map(t=>'#'+t).join(' '));
 for(const e of o.holdExtensions||[])add(e.at,'延長留貨 · '+e.reason+' · '+(e.actor||'未記錄'));
 for(const e of o.itemChanges||[])add(e.at,'修改貨品及運費 · '+e.reason+' · '+(e.actor||'未記錄'));
 for(const e of o.addressChanges||[])add(e.at,'更改交收資料 · '+(e.reason||'未記錄')+' · '+(e.actor||'未記錄'));
 for(const m of d.money)if(m.order===o.id)add(m.at,(m.paymentEvent==='reversal'?'沖銷 ':m.amount>0?'收款 ':'退款 ')+dollars(Math.abs(m.amount))+' · '+(m.merchantActorV1?.name||m.actor||'未記錄')+' · '+m.id);
 for(const m of d.moves||[])if(m.reason==='交付 '+orderNo(o)||m.reason==='退貨 '+o.id)add(m.at,m.reason.slice(0,2)+' · '+m.sku+' · '+(m.delta>0?'+':'')+m.delta+' · '+(m.merchantActorV1?.name||m.actor||'未記錄'));
 return '<details class="shop-details"><summary>訂單時間線（香港時間）</summary>'+
  events.sort((a,b)=>b.at-a.at).map(e=>sub(dt(e.at)+' · '+esc(e.label))).join('')+sub('只列有時間紀錄的事件。')+'</details>';
}
function repeatDialog(o){
 check(!Object.keys(cart).length,'請先處理購物籃內的貨品');
 const draft=repeatBasket(d,o),shop=d.id;
 const customer=crmEnabled()&&d.customers?.find(c=>c.id===o.customerId&&!c.archived);
 modal('複製為新草稿',sub('按現價重新計算。請重新確認客戶、地址、運費及收款。')+
  Object.entries(draft.cart).map(([id,qty])=>line(esc(itemText(d.items.find(i=>i.id===id)))+' × '+qty)).join('')+
  line('現價小計 '+dollars(draft.total))+
  (customer?'<label><input type="checkbox" name="keepCustomer"> 沿用客戶 '+esc(customer.name)+'</label>':'')+submit('加入購物籃'),f=>{
   check(d.id===shop&&!Object.keys(cart).length&&repeatBasket(d,o).total===draft.total,'購物籃或價格已變更，請重新核對');
   if(f.keepCustomer)check(customer&&crmEnabled()&&d.customers.some(c=>c.id===customer.id&&!c.archived&&c.name===customer.name),'客戶已更新，請重新核對');
   cart=draft.cart;checkoutDraft={draftId:draft.id,...(f.keepCustomer?{customerPick:customer.id,customer:customer.name}:{})};stashCheckoutDraft();tab=0;closeBox();render();modal('本張訂單',basket());
  });
}
function extendHoldDialog(o){
 const max=Math.floor((o.at+720*3600000-o.until)/3600000);
 modal('延長留貨',sub('原期限 '+dt(o.until)+'（香港時間）')+
  input('hours','延長時數（最多 '+max+' 小時）',1,'number','required min="1" max="'+max+'" step="1"')+
  '<p id="extendedUntil" role="status"></p>'+select('reason','延長原因',holdReasons)+submit('確認延長'),
  f=>update(n=>{
   const current=n.orders.find(x=>x.id===o.id);
   check(mergeEqual(current,o),'留貨已更新，請重新核對');
   extendHold(current,f.hours,f.reason,session?.actor||session?.user||'示範店主');
  },'已延長留貨',true,false));
 const hours=$('dialog [name=hours]');
 hours.oninput=()=>{$('#extendedUntil').textContent=hours.checkValidity()?'新期限 '+dt(o.until+Number(hours.value)*3600000)+'（香港時間）':'請輸入有效時數'};
 hours.oninput();
}
function extensionPanel(o){
 const rows=o.holdExtensions||[];
 const eligible=session?.managed&&o.state==='hold'&&o.until>Date.now()&&o.customer!=='已刪除'&&rows.length<50&&o.until+3600000<=o.at+720*3600000;
 return (eligible?btn('extendHold:'+o.id,'延長留貨','small'):'')+
  (rows.length?'<details class="shop-details"><summary>延長留貨紀錄（'+rows.length+'）</summary>'+
   rows.map(r=>sub(dt(r.at)+' · '+esc(r.reason)+' · '+dt(r.before)+' → '+dt(r.until))).join('')+'</details>':'');
}
function orderQuickActions(o,created){
 const availability=created?panel('<h3>可售更新</h3>'+o.lines.map(l=>{const item=d.items.find(x=>x.id===l.id);return line(grow(esc(itemText(l))+' × '+l.qty)+'<b>可售 '+(item?free(d,item):'—')+'</b>')}).join(''),'stack'):'';
 return (created?'<p class="order-saved" role="status">'+(o.state==='hold'?'留貨單已儲存':'訂單已儲存')+'</p>':'')+availability+
  row(btn('copyOrderNumber:'+o.id,'複製單號','small')+
  (created&&orderMessageOptions(o).length?btn('dm:'+o.id,icon('copy')+' 預覽及複製回覆','small'):'')+
  (created?btn('tab:0','開下一張單','small primary'):''),'order-quick-actions');
}
let crmReturn=null;
function orderView(o,created=false,crmOrigin=null){if(crmOrigin)crmReturn={id:o.id,key:crmOrigin.key,page:crmOrigin.page};crmOrigin=crmOrigin||(crmReturn&&crmReturn.id===o.id?crmReturn:null);const amendReason=orderAmendmentBlockReason(d,o);let a=o.address
modal(orderNo(o)+' · '+orderStatus(o),(crmOrigin?btn('crmHistory:'+crmOrigin.key,'返回客戶紀錄','ghost wide','data-page="'+crmOrigin.page+'"'):'')+orderQuickActions(o,created)+(handoffAvailable()?btn('handoffOrder:'+o.id,'工作交接','small'):'')+panel(line('<h3 class="wrap">'+esc(o.customer)+'</h3><b class="amount">'+dollars(o.total)+'</b>')+sub('建立於 '+dt(o.at)+' 香港時間 · 開單人：'+esc(merchantActorLabel(o)))+sub(esc(o.ship)+' · '+esc(orderStatus(o))),'stack')+(salesChannelsEnabled()?sub('銷售渠道 · '+esc(o.salesChannel?.name||'未指定')):'')+'<div>'+orderLines(o)+'</div>'+orderPricingDetails(o)+paymentPanel(o)+preorderOrderDetails(o)+((session?.managed||!session&&location.pathname==='/demo')&&canAmendOrder(d,o)?btn('amendOrder:'+o.id,'修改貨品及運費','small')+btn('cancelLines:'+o.id,'部分取消','small'):(session?.managed||!session&&location.pathname==='/demo')&&amendReason?sub('不可改單：'+esc(amendReason)):'')+(o.itemChanges?.length?'<details class="shop-details"><summary>貨品及運費修改紀錄（'+o.itemChanges.length+'）</summary>'+o.itemChanges.map(x=>panel(sub(esc(dt(x.at)+' · '+x.reason))+x.lines.map(l=>line(grow(esc(itemText(l)+' × '+l.qty))+dollars(l.price*l.qty))).join('')+line('原運費 '+dollars(x.fee)+'<b>'+dollars(x.total)+'</b>'),'stack')).join('')+'</details>':'')+line('運費 '+dollars(o.fee)+'<b class="amount">'+dollars(o.total)+'</b>')+'<div class="info wrap">'+esc(o.ship)+(a?'<details><summary>查看收件人、電話及地址</summary>'+esc(a.name+' · '+a.tel)+'<br>'+esc(a.where)+'</details>':'')+(o.tracking?'<br>'+esc(o.tracking):'')+'<br>'+esc(o.method)+'</div>'+trackingCopyButton(o)+((session?.managed||!session&&location.pathname==='/demo')&&canCorrectAddress(o)?btn('correctAddress:'+o.id,'修改寄件資料','small'):'')+(o.addressChanges?.length?'<details class="shop-details"><summary>寄件資料修改紀錄（'+o.addressChanges.length+'）</summary>'+o.addressChanges.map(x=>sub(esc(dt(x.at)+' · '+x.reason+' · '+x.fields.map(k=>({name:'收件人',tel:'電話',where:'地址'})[k]).join('、')))).join('<br>')+'</details>':'')+sub('類型：'+(o.state==='hold'?'暫時留貨':o.kind==='direct'?'直接訂單':o.state==='expired'?'已過期留貨':'留貨來源／舊單')+' · 付款：'+(o.paymentVersion===1?(o.state==='unpaid'?(paymentSummary(d,o).net?'部分付款':'未收款'):paymentSummary(d,o).refunded?(paymentSummary(d,o).net?'部分退款':'已退款'):'已付款'):['hold','unpaid','cancelled','expired'].includes(o.state)?'未收款':o.state==='refunded'?'已退款':'已付款')+' · 交付：'+(o.state==='sent'?(o.ship==='自取'?'已自取':'已寄出'):o.state==='refunded'?'請查庫存異動紀錄':'未交付'))+(o.state==='hold'?sub('留貨至 '+dt(o.until)+' 香港時間')+btn('convert:'+o.id,'轉正式訂單（待付款）','primary')+btn('pay:'+o.id,'確認付款並轉訂單'):o.state==='unpaid'?btn('pay:'+o.id,eventPaymentEnabled(o)?'登記收款':'確認付款','primary'):'')+(readyToDispatch(o)?btn('send:'+o.id,o.ship==='自取'?'確認已交收':'登記寄件','primary'):'')+(orderMessageOptions(o).length?btn('dm:'+o.id,'預覽給客人的訊息'):sub(o.customer==='已刪除'?'客戶資料已清除，沒有可用回覆。':'暫未有適用的訊息範本，請先核對訂單及收款狀態。'))+(!pending(o)&&o.customer!=='已刪除'?btn('erase:'+o.id,'清除客戶及寄件資料','small ghost'):'')+(o.state==='refunded'?returnPanel(o):'')+extensionPanel(o)+'<details class="shop-details"><summary>更多操作及歷史紀錄</summary>'+(o.state==='hold'?btn('cancel:'+o.id,'取消留貨','warn'):o.state==='unpaid'?btn('cancel:'+o.id,o.paymentVersion===1&&paymentSummary(d,o).net?'退款並取消訂單':'取消訂單','warn'):'')+(['paid','sent'].includes(o.state)?btn('refund:'+o.id,o.paymentVersion===1?'登記退款':'記錄全額退款','warn'):'')+(session?.managed&&o.customer!=='已刪除'?btn('memo:'+o.id,'內部備註及標籤','small')+sub(esc(orderMemo(o).note)):'')+btn('orderDocument:'+o.id,'訂單／收據 PDF','small')+btn('repeatBasket:'+o.id,'複製為新草稿','small')+orderEvents(o)+'</details>'+(session&&o.customer!=='已刪除'?panel('<h3>客戶自助查單</h3>'+(o.portal?.expires>Date.now()?sub('連結有效至 '+dt(o.portal.expires))+btn('copyOrderLink:'+o.id,'複製查單連結','primary wide')+btn('revokeOrder:'+o.id,'撤銷連結','small warn'):btn('publishOrder:'+o.id,'建立30日查單連結','primary wide'))):''))
}
function returnPanel(o){
 const rows=returnSummary(d,o);
 if(!rows)return panel('<h3>退貨入庫</h3>'+sub('未有可核對的交付紀錄（可能未交付或舊資料不足）；不能自動回補庫存。請先人工核對。'),'stack');
 const pending=rows.reduce((n,l)=>n+l.remaining,0);
 return panel(line('<h3>退貨入庫</h3>'+pill(pending?'尚有 '+pending+' 件未回補':'已全數回補',pending?'amber':'green'))+
 rows.map(l=>line(grow('<b>'+esc(l.name)+'</b><br>'+sub(esc(l.sku)))+sub('已回補 '+l.returned+' / '+l.qty),'pad')).join('')+
 sub('只記錄已實際收到、確認可再次出售的貨品。不會再次退款。')+(pending?btn('return:'+o.id,'確認收到退貨','primary wide'):''),'stack');
}
function returnDialog(o){
 const rows=returnSummary(d,o);check(rows&&rows.some(l=>l.remaining),'沒有可回補的退貨');
 modal('確認收到退貨',sub('原訂單 '+esc(orderNo(o))+' · 已退款。請只填寫今次實際收到且可再次出售的件數。')+
 rows.filter(l=>l.remaining>0).map((l)=>panel('<b>'+esc(l.name)+'</b>'+sub(esc(l.sku)+' · 已回補 '+l.returned+' / '+l.qty)+input('return_'+l.id,'今次回補數量',0,'number','required min="0" max="'+l.remaining+'" step="1"'),'stack')).join('')+
 sub('確認後現貨增加，庫存異動會連結原單；收支帳簿不會更改。')+submit('確認退貨入庫'),async form=>{
  const quantities=Object.fromEntries(rows.map(l=>[l.id,form['return_'+l.id]??0]));
  await update(n=>transition(n,o.id,'return',quantities),'已確認退貨入庫');
  orderView(d.orders.find(x=>x.id===o.id))
 });
}
function eventPaymentEnabled(o){return !!(session?.managed&&(o.paymentVersion===1||signupOptions.order_payments&&o.state==='unpaid'&&paymentCashClear(d,o)))}
function reverseDialog(id){
 const m=effectiveMoney(d).find(x=>x.id===id&&x.paymentEvent==='payment');
 check(m&&session?.managed&&session.role==='owner','只有店主可沖銷有效收款');
 const order=d.orders.find(o=>o.id===m.order);
 modal('沖銷錯誤收款',line(esc(orderNo(order))+' · '+esc(m.date)+' · '+dollars(m.amount))+
  sub('只用於誤記收款，不會轉帳或退款。原紀錄及更正原因會保留，報表會排除原款及沖銷。正確款項請另行登記。')+
  input('reason','更正原因','','text','required maxlength="120"')+submit('確認沖銷'),f=>update(n=>{
   check(mergeEqual(n.orders.find(o=>o.id===order.id),order)&&session.role==='owner','訂單或權限已更改');
   reverseReceipt(n,id,f.reason,session.user);
  },'已沖銷，請核對尚欠金額',true,false));
}
function paymentPanel(o){
 if(o.paymentVersion!==1)return '';
 const s=paymentSummary(d,o),active=new Set(effectiveMoney({money:s.rows}).map(r=>r.id));
 const canReverse=session?.managed&&session.role==='owner'&&!o.preorderBatchId&&['paid','unpaid'].includes(o.state);
 return panel('<h3>付款紀錄</h3>'+line('累計實收<b>'+dollars(s.received)+'</b>')+line('累計退款<b>'+dollars(s.refunded)+'</b>')+
 line('淨實收<b>'+dollars(s.net)+'</b>')+line('尚欠尾數<b>'+dollars(s.due)+'</b>')+
 sub(o.state==='unpaid'?(s.received?'已收訂金，待尾數':'未收款'):s.refunded?(s.net?'已部分退款':'已全數退款'):orderStatus(o))+
 s.rows.map(row=>line(grow(esc(row.date+' · '+row.method)+(row.reference?'<br>'+sub(esc(row.reference)):'')+
  (row.paymentEvent==='reversal'?sub(esc('沖銷 '+row.reverses+' · '+row.actor+' · '+row.reason)):
   !active.has(row.id)?sub('已沖銷'):''))+'<b>'+dollars(row.amount)+'</b>'+
  (canReverse&&active.has(row.id)&&row.paymentEvent==='payment'?btn('reversePayment:'+row.id,'沖銷','small'):''))).join(''),'stack');
}
function paymentDialog(o,kind){
 const s=paymentSummary(d,o),pay=kind==='payment',max=pay?s.due:s.net,opts=methodList();
 check(max>0,'沒有可處理的金額');if(!opts.includes(o.method))opts.push(o.method);
 const fullOnly=!pay&&o.state!=='sent';
 modal(pay?'登記收款':'登記退款',sub(esc(orderNo(o))+' · 原單 '+dollars(o.total))+
 line((pay?'尚欠尾數':'可退款上限')+'<b>'+dollars(max)+'</b>')+
 (fullOnly?sub('交付前只可退回全部已收款並結束訂單。'):price('amount','今次金額 HK$',max/100))+
 select('method','實際付款方式',opts,o.method)+input('date','交易日期',day(),'date','required max="'+day()+'"')+
 input('reference','付款參考編號（建議填寫）','','text','maxlength="120"')+
 sub('請先核對實際入帳／退款。Tallymint 只記帳，不能代收款或轉帳；退款不會自動補庫。')+submit(pay?'確認已收款':'確認已退款'),
 async f=>{await update(n=>recordOrderPayment(n,o.id,kind,fullOnly?max:cents(f.amount),f.method,f.date,f.reference),'已登記交易',true,false);orderView(d.orders.find(row=>row.id===o.id))});
}
function action(o,a){
if(a==='pay'&&eventPaymentEnabled(o))return paymentDialog(o,'payment');
if(a==='cancel'&&o.paymentVersion===1&&o.state==='unpaid'&&!paymentSummary(d,o).net){
 return modal('取消未收款訂單',submit('確認取消'),()=>update(n=>{
  const current=n.orders.find(x=>x.id===o.id);
  check(mergeEqual(o,current)&&!paymentSummary(n,current).net,'請重新核對收款');
  current.state='cancelled';
 },'已取消訂單',true,false));
}
if(o.paymentVersion===1&&['refund','cancel'].includes(a))return paymentDialog(o,'refund');
if(a==='pay'&&!paymentCashClear(d,o))return modal('請先核對訂單收支',sub('此訂單已有關聯收支紀錄。請先核對實際入帳及退款，不要再次向客人收款。')+btn('reconcileDesk','查看訂單收支核對','wide'))
if(a==='refund'&&!refundCashMatches(d,o))return modal('請先核對訂單收支',sub('帳簿內的實收餘額與訂單金額不符，或已有退款紀錄。請先核對實際入帳及已退款項，切勿重複退款。')+btn('reconcileDesk','查看訂單收支核對','wide'))
let opts=methodList();if(!opts.includes(o.method))opts.push(o.method)
let copyMap={convert:['轉正式訂單','保留原單號、貨品及客戶資料；待付款正式訂單不會因原留貨期限而失效。'],cancel:[o.state==='hold'?'取消留貨':'取消訂單','可售數量將恢復，不會修改現貨。'],erase:['清除客戶資料','此訂單的客戶代號、地址、電話及運單號會永久刪除，查單連結亦會撤銷。舊備份需分開處理。'],pay:['確認已入帳',select('value','實際收款方式',opts,o.method)+'<p>請先點收現金或核對銀行入帳。確認後只會記帳，不會代收款項或查核轉帳。</p>'],send:[o.ship==='自取'?'確認已交收':'登記已寄出',o.ship==='自取'?'確認後將扣減現貨並標記為已交收。':input('value','運單編號')+sub('寄出包裹後才登記。確認後會扣減現貨，不會安排速遞。')]}
if(a==='refund'){
 let stock='預留貨品將自動釋放。'
 if(o.state==='sent')stock=immediateRefundRestock(d,o)?
  select('value','貨品已退回且可再次出售？（也可稍後獨立確認退貨）',['不回補','回補庫存']):
  sub('今次只會記錄退款。請另外核對交付及庫存紀錄，再處理退貨。')
 copyMap.refund=['確認已退款','<p>請先自行全額退款。確認後只會記帳，不會轉錢給客人。</p>'+stock]
}
let [title,explain]=copyMap[a];if(a==='send')explain='<div class="info wrap">'+esc(o.customer)+' · '+esc(o.ship)+'<br>'+orderLines(o)+(o.address?'<br><b>收件資料</b><br>'+esc(o.address.name+' · '+o.address.tel)+'<br>'+esc(o.address.where):'')+'</div>'+explain;modal(title,'<h3>'+esc(orderNo(o))+'　'+dollars(o.total)+'</h3>'+explain+submit(title),f=>update(n=>transition(n,o.id,a,f.value==='回補庫存'?'yes':f.value)))}
const orderTemplateIds={
 '留貨確認':'hold','留貨到期提醒':'hold_expiry','留貨已到期':'hold_released','訂單確認':'order',
 '付款通知':'payment','收款確認':'receipt','自取通知':'pickup','交收完成':'collected',
 '寄件通知':'dispatch','運單號碼通知':'tracking','取消訂單通知':'cancelled','退款通知':'refunded','訂金通知':'deposit','尾數提醒':'balance','部分退款通知':'partial_refund','預訂確認':'preorder','到貨通知':'arrival','等待到貨通知':'preorder_wait'
}
const orderTemplateFields=['shop','order','items','customer','total','deadline','payment_method','tracking','received','refunded','due','allocated','expected','batch']
function orderMessageOptions(o){
 if(!o||o.customer==='已刪除')return []
 if(o.state==='hold'&&(!knownHoldDeadline(o)||o.until<=shopClockNow(session)))return [];
 const paidEvidence=()=>{const s=paymentSummary(d,o);return s.received===o.total&&s.refunded===0};
 if(o.kind==='preorder'&&['paid','unpaid'].includes(o.state)){
  const arrived=o.preorderAllocated===o.lines[0].qty,options=['預訂確認',arrived?'到貨通知':'等待到貨通知'];
  if(o.state==='unpaid')options.push(...(paymentSummary(d,o).received?['訂金通知','尾數提醒']:['付款通知']));
  else if(paidEvidence())options.push('收款確認',...(arrived&&o.ship==='自取'?['自取通知']:[]));return options;
 }
 if(o.paymentVersion===1&&o.state==='unpaid')return ['訂金通知','尾數提醒'];
 if(o.paymentVersion===1&&o.state==='sent'&&paymentSummary(d,o).refunded)return ['部分退款通知',...(o.ship==='自取'?['交收完成']:['寄件通知'])];
 switch(o.state){
  case 'hold': return ['留貨確認','留貨到期提醒']
  case 'unpaid': return ['訂單確認','付款通知']
  case 'paid': return !paidEvidence()?[]:o.ship==='自取'?['收款確認','自取通知']:['收款確認']
  case 'sent': return o.ship==='自取'?['交收完成']:o.tracking?['寄件通知','運單號碼通知']:['寄件通知']
  case 'expired': return ['留貨已到期']
  case 'cancelled': return ['取消訂單通知']
  case 'refunded': return ['退款通知']
  default: return []
 }
}
function customOrderMessages(){return !!(session?.managed&&signupOptions.custom_order_messages)}
function canEditOrderTemplates(){return customOrderMessages()&&session.role==='owner'&&session.entitlement?.active&&session.entitlement.email_verified!==false}
function checkOrderTemplate(template){
 check(template.length<=1200&&!/[\x00-\x09\x0b-\x1f\x7f]/.test(template),'範本最多 1,200 字，只可包含一般文字及換行')
 const literal=template.replace(/\{\{([a-z_]+)\}\}/g,(_,key)=>{
  check(orderTemplateFields.includes(key),'範本含有不支援的變數：'+key)
  return ''
 })
 check(!/[{}]/.test(literal),'請用 {{變數名稱}} 的格式')
 return template
}
function recordedDeliveryTime(o){
 if(o.state!=='sent'||!o.lines.length||d.orders.filter(row=>orderNo(row)===orderNo(o)).length!==1)return null;
 const rows=o.lines.map(l=>{
  const matches=(d.moves||[]).filter(m=>m.itemId===l.id&&m.reason==='交付 '+orderNo(o));
  return matches.length===1&&matches[0].sku===l.sku&&matches[0].delta===-l.qty&&Number.isSafeInteger(matches[0].at)&&matches[0].at>=o.at&&matches[0].at<=Date.now()?matches[0].at:null;
 });
 return rows.every(at=>at!==null)?Math.max(...rows):null;
}
function orderMessage(o,type,useCustom=true){
 check(orderMessageOptions(o).includes(type),'此訂單狀態不適用該訊息');
 const s=paymentSummary(d,o),batch=(d.preorderBatches||[]).find(b=>b.id===o.preorderBatchId);
 const until=o.state==='hold'?dt(o.until)+'（香港時間）':''
 const tracking=o.state==='sent'&&o.ship!=='自取'?o.tracking||'':''
 const deliveryAt=recordedDeliveryTime(o),deliveryNote=deliveryAt===null?'\n交付登記時間未能核實，請向店舖查詢。':'\n店舖登記交付時間：'+dt(deliveryAt)+'（香港時間）';
 const fields={shop:d.name,order:orderNo(o),items:o.lines.map(l=>itemText(l)+' × '+l.qty).join('\n'),
  customer:o.customer,total:dollars(o.total),deadline:until,payment_method:o.method,tracking,received:dollars(s.received),refunded:dollars(s.refunded),due:dollars(s.due),allocated:o.kind==='preorder'?o.preorderAllocated+' / '+o.lines[0].qty:'',expected:batch?dt(batch.expectedAt)+'（香港時間）':'',batch:batch?.name||''}
 const template=useCustom&&customOrderMessages()?d.orderMessageTemplates?.[orderTemplateIds[type]]:null
 if(template)return template.replace(/\{\{([a-z_]+)\}\}/g,(_,key)=>Object.hasOwn(fields,key)?fields[key]:'')
 const method=type==='付款通知'?d.methods.find(m=>m.type+' · '+m.label===o.method):null
 const body={
  留貨確認:'已為你留貨至 '+until+'。如確認購買，請在期限前回覆。',
  留貨到期提醒:'提提你，留貨將於 '+until+'屆滿。如仍想購買，請在期限前回覆。',
  訂單確認:'已為你開單。確認付款後，我哋會再安排交收。',
  付款通知:'應付 '+dollars(o.total)+'。'+(method?'\n'+[method.type,method.holder,method.ref].filter(Boolean).join(' · '):'請先向店舖確認收款資料。'),
  收款確認:o.kind==='preorder'&&!readyToDispatch(o)?'已確認收清款項，待貨品到齊後再安排交收。':'已確認收款，稍後安排交收。',
  訂金通知:'已登記收款 '+fields.received+'，尚欠 '+fields.due+'。',
  尾數提醒:'目前尚欠尾數 '+fields.due+'，請核對後聯絡店舖。',
  部分退款通知:'店舖已登記累計退款 '+fields.refunded+'，請核對到帳紀錄。',
  預訂確認:'已建立預訂 '+fields.batch+'。預計到貨 '+fields.expected+'；實際到貨以通知為準。',
  到貨通知:'貨品已分配齊全（'+fields.allocated+'）。'+(s.due>0?'尚欠 '+fields.due+'，收清後安排交收。':s.received===o.total&&s.refunded===0?'請回覆確認交收安排。':'請先與店舖核對付款狀態及交收安排。'),
  等待到貨通知:'目前分配 '+fields.allocated+'。預計到貨 '+fields.expected+'，有更新會再通知。',
  自取通知:'已確認收款。請回覆確認自取時間及地點。',
  交收完成:'已完成交收。'+deliveryNote,
  寄件通知:'包裹已寄出（'+o.ship+'）。'+(o.tracking?'\n運單號碼：'+o.tracking:'\n運單號碼暫未提供，請向店舖查詢。')+deliveryNote,
  運單號碼通知:o.ship+'運單號碼：'+tracking+deliveryNote,
  留貨已到期:'留貨已到期。如仍想購買，請回覆查詢現貨。',
  取消訂單通知:'訂單已取消。如有疑問，請回覆查詢。',
  退款通知:'店舖已記錄退款。如需核對退款方式或到帳時間，請回覆查詢。'
 }[type]
 return [fields.shop+' ｜ '+fields.order,fields.items,
  '運費 '+dollars(o.fee)+'，合計 '+fields.total,body,'多謝支持！'].join('\n')
}
function replySnapshot(o){
 return {order:structuredClone(o),payment:structuredClone(paymentSummary(d,o)),shop:d.name,methods:structuredClone(d.methods),templates:structuredClone(d.orderMessageTemplates||{}),custom:customOrderMessages()};
}
function dm(o){
 const options=orderMessageOptions(o);
 check(options.length&&o.customer!=='已刪除','此訂單沒有可用的訊息範本');
 const owner=session,shopId=d.id,original=replySnapshot(o);
 const messages=Object.fromEntries(options.map(type=>[type,orderMessage(o,type)]));
 modal('覆核後複製',select('messageType','訊息範本',options)+
  '<textarea rows="9" name="msg" aria-label="待複製訊息">'+esc(messages[options[0]])+'</textarea>'+
  sub('請核對內容及收件人，再自行貼上 Instagram 或 WhatsApp。複製不代表已發送。只有預設的「付款通知」會帶入收款帳號。')+
  submit('複製訊息')+(canEditOrderTemplates()?btn('editOrderTemplate:'+o.id,'自訂店舖範本','wide ghost'):''),f=>{
   const latest=d.orders.find(row=>row.id===o.id);
   check(allowed('dm')&&session===owner&&d.id===shopId&&latest&&mergeEqual(replySnapshot(latest),original)&&orderMessageOptions(latest).includes(f.messageType)&&orderMessage(latest,f.messageType)===messages[f.messageType],'訂單或收款狀態已更新，請重新開啟訊息核對');
   check(typeof f.msg==='string'&&f.msg.trim().length>0,'請先填寫要複製的訊息');
   return copy(f.msg,true,'已複製，請在原對話貼上');
  });
 const type=$('dialog [name=messageType]');
 type.onchange=()=>{$('dialog [name=msg]').value=messages[type.value]||''};
}
function editOrderTemplate(o){
 check(canEditOrderTemplates(),'此帳戶沒有修改範本的權限')
 const options=orderMessageOptions(o),current=$('dialog [name=messageType]').value
 check(options.includes(current)&&orderTemplateIds[current],'此訂單狀態不適用該範本')
 const id=orderTemplateIds[current]
 modal('自訂範本 · '+current,
  '<label>範本內容<textarea name="template" rows="6" maxlength="1200">'+esc(d.orderMessageTemplates?.[id]||'')+'</textarea></label>'+
  sub('留空會恢復預設範本。可用變數：'+orderTemplateFields.map(field=>'{{'+field+'}}').join(' '))+
  '<details><summary>查看目前訂單的預設訊息</summary><pre class="wrap" style="white-space:pre-wrap">'+esc(orderMessage(o,current,false))+'</pre></details>'+
  submit('儲存店舖範本')+btn('dm:'+o.id,'返回訊息預覽','wide ghost'),async form=>{
   check(canEditOrderTemplates(),'此帳戶沒有修改範本的權限')
   const template=checkOrderTemplate((form.template||'').trim())
   await update(n=>{
    const templates={...n.orderMessageTemplates}
    if(template)templates[id]=template
    else delete templates[id]
    if(Object.keys(templates).length)n.orderMessageTemplates=templates
    else delete n.orderMessageTemplates
   },'已儲存店舖範本')
   dm(d.orders.find(order=>order.id===o.id))
   const type=$('dialog [name=messageType]')
   type.value=current
   type.onchange()
  })
}
const activePeriod=()=>reportRange||period;
const periodLabel=()=>reportRange?reportRange.from+' 至 '+reportRange.to:period;
const periodFile=()=>reportRange?reportRange.from+'_'+reportRange.to:period;
function shiftMonth(ym,delta){const [y,m]=String(ym).split('-').map(Number);return new Date(Date.UTC(y,m-1+delta,1)).toISOString().slice(0,7)}
function month(){return '<div class="row report-period"><input id="period" style="width:165px;margin:0" type="month" value="'+esc(period)+'" aria-label="月份">'+btn('dateRange','自訂日期','small '+(reportRange?'active':''))+(reportRange?btn('monthOnly','返回月報','small')+sub(esc(periodLabel())):'')+btn('monthNow','本月','small')+btn('monthPrev','上月','small')+'</div>'}
function dateRangeDialog(){
 modal('選擇報表日期',sub('開始及結束日期均包括在內，以香港日期計算。適用於收支帳簿、營運報表及其 CSV。')+
 pair(input('from','開始日期',reportRange?.from||period+'-01','date','required')+input('to','結束日期',reportRange?.to||day(),'date','required'))+
 submit('套用日期'),f=>{reportRange=reportDateRange(f.from,f.to);closeBox();render()});
}
const monthFlows=()=>effectiveMoney(d).filter(m=>dateInPeriod(m.date,activePeriod()))
function channelReport(){
 check(salesChannelsEnabled(),'目前未開放銷售渠道');
 const rows=salesChannelStats(d,activePeriod());
 const amount=value=>value<0n?'−HK$'+channelAmount(-value):'HK$'+channelAmount(value);
 modal('按銷售渠道',sub(esc(periodLabel())+' · 香港時間。自訂渠道按開單時的名稱分列。訂單數、預訂及待收按開單日，貨品銷售額按收齊款項日，實收及退款按交易日。')+
  (rows.length?rows.map(channel=>panel('<h3>'+esc(channel.name)+'</h3>'+
   line('正式訂單數<b>'+channel.orders+'</b>')+line('已收款貨品銷售額<b>'+amount(channel.revenue)+'</b>')+
   line('實收<b>'+amount(channel.received)+'</b>')+line('退款<b>'+amount(channel.refunds)+'</b>')+line('淨收款<b>'+amount(channel.received-channel.refunds)+'</b>')+line('較原價減免<b>'+amount(channel.discount)+'</b>')+line('期間開單尚欠尾數<b>'+amount(channel.due)+'</b>')+line('期間預訂單<b>'+channel.preorders+'</b>')+
   line('貨品毛利<b>'+((channel.unknownCostUnits||channel.unallocatedRefund)?'未能計算':amount(channel.margin))+'</b>')+
   (channel.unknownCostUnits?sub(channel.unknownCostUnits+' 件成交成本未確認。'):''),'stack')).join(''):
   empty('期間未有正式訂單或收支'))+
  sub('實收及退款包括運費。貨品銷售額排除運費及全額退款單；部分退款尚未分攤，貨品銷售額為退款前金額，毛利未能計算。')+
  (rows.length?btn('channelExport','匯出渠道 CSV','wide'):''));
}
function exportSalesChannels(){
 check(salesChannelsEnabled(),'目前未開放銷售渠道');
 const rows=salesChannelStats(d,activePeriod()).map(channel=>[periodLabel(),channel.id,channel.name,channel.orders,
  channel.revenue,channel.received,channel.refunds,(channel.unknownCostUnits||channel.unallocatedRefund)?'':channel.margin,channel.unknownCostUnits,channel.received-channel.refunds,channel.discount,channel.due,channel.preorders]);
 download('sales-channels-'+periodFile()+'.csv',csv([['香港日期範圍','渠道識別碼','渠道','正式訂單數','已收款貨品銷售額（港仙）','實收（港仙）','退款（港仙）','貨品毛利（港仙）','成本未確認件數','淨收款（港仙）','減免（港仙）','期間開單待收（港仙）','預訂單'],...rows]),'text/csv');
}
function money(){let all=monthFlows(),inc=sum(all.filter(m=>m.amount>0),m=>m.amount),exp=inc-sum(all,m=>m.amount)
return title('收支帳簿','',btn('manual',icon('plus')+'記一筆','primary'))+'<div class="stack">'+line(month()+btn('cashcsv','匯出所選日期 CSV','small'))+panel('<div class="triple">'+[['流入',inc],['流出',exp],['淨現金流',inc-exp]].map(([k,v])=>'<div>'+sub(k)+'<h3 class="wrap">'+dollars(v)+'</h3></div>').join('')+'</div>')+sub('在訂單登記收款或退款後，帳簿會同步更新，毋須再記一次。這裏不會連接銀行或核對入帳。')+panel(all.sort((a,b)=>b.date.localeCompare(a.date)).map(m=>line(grow('<b>'+esc(m.note)+'</b><br>'+sub(esc([m.date,m.method,m.order?(d.orders.find(o=>o.id===m.order)?orderNo(d.orders.find(o=>o.id===m.order)):'找不到訂單'):'手動'].join(' · '))))+'<b class="'+(m.amount>0?'good':'warn')+'">'+(m.amount>0?'+':'−')+dollars(Math.abs(m.amount))+'</b>','pad')).join('')||empty('所選日期沒有收支'))+'</div>'}
function manual(){modal('新增手動收支',pair(select('side','類別',['支出','收入'])+price('amount','金額 HK$'))+input('expenseCategory','支出分類（收入不適用）','','text','maxlength="40" placeholder="例如 租金、運費、廣告"')+input('note','用途／原因（可自訂）')+pair(input('date','交易日期',day(),'date','required max="'+day()+'"')+select('method','帳戶',methodList()))+sub('只記帳，不會轉帳或更改庫存。如要更正，請記一筆相反金額並註明原因。')+submit('確認記帳'),f=>update(n=>{check(f.date<=day());n.money.unshift({id:uid(),date:f.date,at:Date.now(),note:clean(f.note),...(f.side==='支出'&&f.expenseCategory.trim()?{expenseCategory:clean(f.expenseCategory,40)}:{}),amount:cents(f.amount)*(f.side==='支出'?-1:1),method:f.method,methodId:methodId(n,f.method)});period=f.date.slice(0,7);reportRange=null}))}
function intelligence(){let a=inventoryInsights(d),known=a.filter(x=>x.forecast!==null);return modal('智能補貨與銷售預測',sub('近 28 日已收款且未全額退款的銷售；少於 14 日或 3 個有銷售的日子時，只使用低庫存線。交期及在途數量由你在貨品設定更新。預測未調整缺貨日、季節性或促銷。')+panel(line('可預測款式的未來 7 日件數<b>'+sum(known,x=>x.forecast)+'</b>','pad')+line('建議補貨款式<b>'+a.filter(x=>x.suggested>0).length+'</b>','pad')+line('估算採購成本<b>'+(a.some(x=>x.cost===null)?'成本未齊':dollars(sum(a,x=>x.cost)))+'</b>','pad'))+a.map(x=>{let i=d.items.find(y=>y.id===x.id);return panel(line(grow('<b>'+esc(itemText(i))+'</b><br>'+sub(esc(visibleCode(i))))+btn('edit:'+i.id,'設定','small'))+sub('近28日售出 '+x.sold+' 件 · 可售 '+x.available+' · 在途 '+x.inbound)+line(x.forecast===null?'預測樣本不足':'7日預測 '+x.forecast+' 件 · 庫存約 '+(x.cover??0).toFixed(1)+' 日','pad')+line(x.slow?'近28日無銷售 · 檢查滯銷':'目標庫存 '+x.target+' 件','pad')+line('建議補貨 <b>'+x.suggested+' 件 · '+(x.cost===null?'成本未確認':dollars(x.cost))+'</b>'))}).join('')+btn('forecastCsv','匯出補貨建議 CSV','wide'))}
function analyticsRows(s){return [['實收（訂單）',s.received],['退款（訂單）',s.refunds],['淨收款',s.received-s.refunds],['手動收入',s.manualIn],['手動支出',s.manualOut],['貨品收入（部分退款前）',s.revenue],['較原價減免',s.discount],['已知成交成本',s.knownCost],['貨品毛利',s.unknownCostUnits||s.unallocatedRefund?null:s.revenue-s.knownCost],['目前待收尾數（全部月份）',s.due]]}
function orderDocument(o){
 const cash=paymentSummary(d,o);
 const receipt=['paid','sent'].includes(o.state)&&cash.received===o.total&&cash.refunded===0;
 const title=receipt?'收款收據':o.state==='unpaid'?'待付款訂單':o.state==='hold'?'留貨紀錄':'訂單紀錄';
 const lines=o.lines.map((l,j)=>{
  const price=o.pricing?.lines[j];
  return panel('<h3>'+esc(itemText(l))+'</h3>'+sub(esc(l.sku))+
   line(dollars(price?.unitPrice??l.price)+' × '+l.qty+'<b>'+dollars(price?.net??l.price*l.qty)+'</b>')+
   (price?.discount?sub('已扣折扣 '+dollars(price.discount)):''));
 }).join('');
 modal(title,line('<b>'+esc(orderNo(o))+'</b>'+esc(orderStatus(o)))+sub('開單 '+dt(o.at)+' · 香港時間 · HKD')+lines+
  panel(line('運費 '+dollars(o.fee))+line('訂單總額 '+dollars(o.total))+
   line('已收 '+dollars(cash.received))+line('已退款 '+dollars(cash.refunded))+
   (o.state==='unpaid'?line('尚欠 '+dollars(cash.due)):'')+
   effectiveMoney({money:cash.rows}).map(m=>sub(esc(m.date)+' · '+(m.amount>0?'收款 ':'退款 ')+dollars(Math.abs(m.amount)))).join(''))+
  sub(receipt?'按店舖已登記的收款紀錄發出，未經銀行核實。':'此文件不代表已收齊款項。')+
  btn('printReport','列印／儲存 PDF','wide')+btn('order:'+o.id,'返回訂單','wide'));
}
function reportAmount(v){return v===null?'未能計算':'HK$'+channelAmount(v)}
function reportTools(){
 return pair(btn('printReport','列印／儲存 PDF','small')+btn('analyticsExport','匯出分析 CSV','small'));
}
function comparisonReport(){
 const current=day().slice(0,7),prior=new Date(Date.parse(current+'-01T00:00:00Z')-86400000).toISOString().slice(0,7);
 const latest=analyticsRows(advancedStats(d,current)),previous=analyticsRows(advancedStats(d,prior));
 modal('本月與上月比較',sub('香港時間 · 本月至今天對比上月全月，未完月份未必可直接比較。')+
  latest.slice(0,-1).map(([name,value],idx)=>{
   const prev=previous[idx][1],change=value===null||prev===null?null:value-prev;
   return panel('<h3>'+esc(name)+'</h3>'+line(current+' '+reportAmount(value))+line(prior+' '+reportAmount(prev))+
    sub('差額 '+reportAmount(change)+(prev>0n&&change!==null?' · '+channelAmount(change*10000n/prev)+'%':' · 未有可比較基數')));
  }).join('')+btn('printReport','列印／儲存 PDF','wide'));
}
function yearReport(){
 const year=(reportRange?.to||period).slice(0,4),rows=annualSummary(d,year);
 const summary=advancedStats(d,year);
 modal(year+' 年營運總結',sub('香港時間 · 訂單按收齊款項月份，實收及退款按交易月份，排除已全額退款單的貨品收入。')+
  panel(analyticsRows(summary).slice(0,-1).map(([label,v])=>line(esc(label)+'<b>'+reportAmount(v)+'</b>')).join(''))+
  rows.map(r=>panel('<h3>'+r.month+'</h3>'+line('貨品收入 '+reportAmount(r.revenue))+
   line('實收 '+reportAmount(r.received))+line('退款 '+reportAmount(r.refunds))+line('手動支出 '+reportAmount(r.expenses)))).join('')+
  btn('printReport','列印／儲存 PDF','wide')+submit('匯出全年 CSV'),()=>download('annual-'+year+'.csv',csv([
   ['香港月份','貨品收入（港仙）','實收（港仙）','退款（港仙）','手動收入（港仙）','手動支出（港仙）'],
   ...rows.map(r=>[r.month,r.revenue,r.received,r.refunds,r.manualIn,r.expenses])]),'text/csv'));
}
function valuationReport(){
 const v=currentValuation(d);
 modal('目前庫存價值',sub(dt(Date.now())+' 香港時間 · 按目前單位成本及實物數量計算，包括下架存貨。已預留不會重複計算。')+
  panel(line('實物 '+v.physical+' · 已預留 '+v.reserved+' · 可售 '+v.available)+line('已確認成本小計 '+reportAmount(v.value))+
   sub(v.unknown?'另有 '+v.unknown+' 件成本未確認，未能計算總值。':'全部現貨已有成本資料。'))+
  v.rows.map(r=>line(grow(esc(r.sku)+' · '+esc(r.name)+sub('現貨 '+r.stock+' · 可售 '+r.sellable))+reportAmount(r.amount))).join('')+
  btn('printReport','列印／儲存 PDF','wide')+submit('匯出庫存估值 CSV'),()=>download('valuation-'+day()+'.csv',csv([
   ['SKU','貨品','實物','已預留','可售','現貨成本（港仙）'],...v.rows.map(r=>[r.sku,r.name,r.stock,r.hold,r.sellable,r.amount??''])]),'text/csv'));
}
function printReport(){
 const box=$('dialog'),out=document.createElement('section');
 out.className='print-report';
 const clone=box.cloneNode(true);
 clone.querySelectorAll('button,input,select,textarea,video,img,svg,#error').forEach(el=>el.remove());
 out.textContent=d.name+' · '+dt(Date.now())+' 香港時間 · HKD';
 const content=document.createElement('div');
 while(clone.firstChild)content.append(clone.firstChild);
 out.append(content);
 document.body.append(out);document.body.classList.add('printing');
 try{window.print()}finally{out.remove();document.body.classList.remove('printing')}
}
function analyticsReport(){
 const s=advancedStats(d,activePeriod()),amt=x=>x===null?'未能計算':'HK$'+channelAmount(x);
 modal('進階營運分析',pair(btn('compareMonths','本月與上月','small')+btn('annual','年度總結','small'))+btn('valuation','目前庫存價值','wide')+sub(esc(periodLabel())+' · 香港時間。現金按交易日期；貨品按收清日期，已全額退款單不計收入。')+panel(analyticsRows(s).map(([k,v])=>line(esc(k)+'<b>'+amt(v)+'</b>')).join(''),'stack')+panel('<h3>客戶與回購</h3>'+line('已識別買家<b>'+s.knownCustomers+'</b>')+line('期間買家中購買多於一次<b>'+s.repeatCustomers+'</b>')+line('未識別訂單<b>'+s.unknownCustomerOrders+'</b>')+sub('僅以獨立客戶 ID 計算，不按姓名合併。'),'stack')+panel('<h3>銷量排行</h3>'+s.products.slice(0,20).map(p=>line(grow(esc(p.sku)+' · '+esc(p.name)+' · '+esc(p.spec))+'<b>'+p.units+' 件</b>')).join(''),'stack')+panel('<h3>預訂批次（目前累計）</h3>'+s.batches.map(b=>line(grow(esc(b.name)+' · 到貨 '+b.arrived+'/'+b.capacity+' · 分配 '+b.allocated+'/'+b.units)+'<b>'+amt(b.received-b.refunded)+'</b>')).join(''),'stack')+panel('<h3>支出分類</h3>'+([...s.expenses].map(([k,v])=>line(esc(k)+' '+amt(v))).join('')||sub('未有支出'))) +
 panel('<h3>期間未售出</h3>'+sub('現時有貨及上架中，期間沒有收齊款項的有效銷售。共 '+s.unsold.length+' 款，最多顯示 20 款。')+s.unsold.slice(0,20).map(i=>line(esc(i.sku)+' · '+esc(i.name))).join(''))+
 sub('回購率 '+(s.knownCustomers?(100*s.repeatCustomers/s.knownCustomers).toFixed(1)+'%':'未有已識別買家'))+reportTools());
}
function analyticsExport(){const s=advancedStats(d,activePeriod());download('analytics-'+periodFile()+'.csv',csv([['香港日期範圍','指標','金額（港仙）'],...analyticsRows(s).map(([k,v])=>[periodLabel(),k,v===null?'':v]),[],['已識別買家',s.knownCustomers],['重複購買買家',s.repeatCustomers],['未識別訂單',s.unknownCustomerOrders],[],['SKU','貨品','規格','銷量','已知成交成本（港仙）','成本未確認件數'],...s.products.map(p=>[p.sku,p.name,p.spec,p.units,p.knownCost,p.unknownCostUnits]),[],['未售出 SKU','貨品'],...s.unsold.map(i=>[i.sku,i.name]),[],['支出分類','金額（港仙）'],...s.expenses,[],['批次','累計訂單','訂購件數','到貨','分配','實收（港仙）','退款（港仙）'],...s.batches.map(b=>[b.name,b.orders,b.units,b.arrived,b.allocated,b.received,b.refunded])]),'text/csv')}
function report(){
const flows=monthFlows(),sales=reportableOrders(d,activePeriod()),refundedIds=new Set(effectiveMoney(d).filter(m=>m.amount<0).map(m=>m.order))
const unallocatedRefund=sales.some(o=>o.paymentVersion===1&&refundedIds.has(o.id))
const lines=sales.flatMap(o=>o.lines),rev=sum(sales,x=>x.total-x.fee)
const hasCost=confirmedCost
const cost=sum(lines,i=>hasCost(i)?i.qty*i.cost:0)
const unknownSales=sum(lines,i=>hasCost(i)?0:i.qty)
const unknownStock=sum(d.items,i=>hasCost(i)?0:i.stock),inventoryCost=sum(d.items,i=>hasCost(i)?i.stock*i.cost:0)
const costs=unallocatedRefund?line('貨品毛利<b>未能計算</b>','pad')+sub('有部分退款尚未分攤至貨品；營業額為退款前金額，實際退款見收支帳簿。'):unknownSales?line('已知貨品成本<b>'+dollars(cost)+'</b>','pad')+
 line('貨品毛利<b>未能計算</b>','pad')+sub('有 '+unknownSales+' 件已售貨品的成交成本未確認。'):
 line('貨品成本<b>'+dollars(cost)+'</b>','pad')+line('貨品毛利<b class="amount">'+dollars(rev-cost)+'</b>','pad')
const stockValue=unknownStock?line('已知現貨成本<b>'+dollars(inventoryCost)+'</b>')+
 sub('另外 '+unknownStock+' 件現貨的成本未確認。'):
 line('目前現貨成本<b>'+dollars(inventoryCost)+'</b>')+sub('按現有數量及最新成本估算，包含已付款未出貨。')
const a=new Map(),m=new Map()
const names=new Map(d.items.map(i=>[i.id,productCaption(i)])),soldNames=new Map()
lines.forEach(i=>{soldNames.set(i.sku,productCaption(i));a.set(i.sku,(a.get(i.sku)||0)+i.qty)});flows.forEach(i=>m.set(i.method,(m.get(i.method)||0)+i.amount))
return title('營運報表','',month()+btn('dailySales','每日銷售及日結','small')+(salesChannelsEnabled()?btn('channelReport','渠道分析','small'):'') +btn('analyticsReport','進階分析','small')+btn('intelligence','智能補貨','primary small'))+'<div class="stack">'+panel(line('已收款貨品銷售額<b>'+dollars(rev)+'</b>','pad')+(sales.some(o=>o.pricing)?line('較原價減免（可為負數）<b>'+dollars(sum(sales,o=>o.pricing?o.pricing.originalSubtotal-(o.total-o.fee):0))+'</b>','pad'):'')+costs+sub('全額付款按收款日期，分次付款按最後一筆收款日期統計，排除已全額退款訂單、運費及手動收支。舊單沿用原價及成本。退款會重算原收款期間毛利，現金流則按實際退款日期入帳。'))+'<div class="split">'+panel('<h3>銷售件數</h3>'+([...a].sort((x,y)=>y[1]-x[1]).slice(0,10).map(([k,v])=>line(grow(esc(soldNames.get(k)))+'<b>'+v+' 件</b>','pad')).join('')||empty('未有已付款訂單')))+panel('<h3>按付款方式計算的淨收支</h3>'+([...m].map(([k,v])=>line(esc(k)+'<b>'+dollars(v)+'</b>','pad')).join('')||empty('未有收支')) )+'</div>'+panel(stockValue+'<h3 style="margin-top:20px">近期庫存變動</h3>'+d.moves.slice(0,15).map(m=>line(grow(esc(names.get(m.itemId)||visibleCode(m)||'舊款貨品')+'<br>'+sub(dt(m.at)+' · '+esc(m.reason)))+'<b>'+(m.delta>0?'+':'')+m.delta+'　餘 '+m.after+'</b>','pad')).join(''))+'</div>'}
function staffRoles(role='viewer'){
 return '<fieldset class="staff-roles"><legend>權限</legend><div>'+
 [['viewer','只可查貨'],['editor','可處理訂單、庫存及收支']].map(([key,description])=>
  '<label><input type="radio" name="role" value="'+key+'" '+(key===role?'checked':'')+'><span>'+roleName[key]+'<small>'+description+'</small></span></label>'
 ).join('')+'</div></fieldset>'+sub('唯讀只可查貨品、售價及庫存；編輯可查看客戶、成本及收支，請只授權可信任的員工。')
}
function staffSecret(label){
 return '<div class="login-password">'+input('new_password',label+'（最少 10 個字元）','','password','required minlength="10" maxlength="200" autocomplete="new-password"')+
  btn('reveal','顯示','ghost small','aria-label="顯示密碼" aria-pressed="false"')+'</div>'
}
function staffLogin(user){
 return '<div class="staff-id">'+sub('員工登入帳號')+'<b class="wrap">'+esc(user)+'</b></div>'
}
async function saveStaff(payload,message){
 const current=session
 await cloud('/api/staff','POST',payload)
 if(current!==session)return
 closeBox()
 toast(message)
 await workspaces(message)
}
function staffNew(){
 const prefix=session.user+'_'
 modal('新增員工',
  input('display_name','員工顯示名稱','','text','required maxlength="80" placeholder="例如 阿明"')+input('username','員工登入名稱','','text','required maxlength="24" placeholder="alex" autocomplete="off" autocapitalize="none" spellcheck="false" aria-describedby="staffPreview"')+
  '<div class="staff-id">'+sub('完整登入帳號')+'<output id="staffPreview" class="wrap" aria-live="polite">'+esc(prefix)+'<span>alex</span></output></div>'+
  staffSecret('初始密碼')+staffRoles()+submit('建立員工帳號'),async f=>{
   const username=f.username.trim().toLowerCase()
   check(/^[a-z0-9][a-z0-9_.-]{0,23}$/.test(username),'員工名稱須以英文字母或數字開頭，可包含點、底線或連字號。')
   await saveStaff({action:'create',username,display_name:f.display_name,new_password:f.new_password,role:f.role},'已建立 '+prefix+username+'。請私下交給員工，登入後可自行更改密碼。')
  })
 const field=$('dialog [name=username]')
 field.oninput=()=>{$('#staffPreview').textContent=prefix+field.value.trim().toLowerCase()}
}
function staffManage(user,role,paused,displayName=user){
 modal('管理員工',staffLogin(user)+input('display_name','員工顯示名稱',displayName)+staffRoles(role)+submit('儲存名稱及權限')+
  pair(btn('staffReset:'+user,'重設密碼')+btn((paused?'staffResume:':'staffPause:')+user,paused?'恢復登入':'暫停登入'))+
  btn('staffRemove:'+user,'移除員工','warn ghost')+btn('workspaces','返回員工列表','small ghost'),
  f=>saveStaff({action:'role',user,role:f.role,display_name:f.display_name},'已更新員工名稱及權限。'))
}
function staffAction(user,action){
 const [label,description]={
  pause:['暫停登入','立即登出所有裝置，帳號及權限會保留。'],
  resume:['恢復登入','員工可再次使用原有密碼及權限登入。'],
  remove:['移除員工','立即登出所有裝置並永久移除員工帳號。店舖紀錄會保留，已下載的資料無法收回。'],
  reset:['重設密碼','舊密碼會立即失效，員工須重新登入。']
 }[action]
 modal(label,staffLogin(user)+sub(description)+(action==='reset'?staffSecret('新密碼'):'')+
  (action==='remove'?'<button type="submit" class="warn wide">確認移除員工</button>':submit('確認'+label))+
  btn('workspaces','取消','ghost'),f=>saveStaff({action,user,new_password:f.new_password},user+' 已'+label+'。'))
}
function staffPassword(){
 modal('更改我的密碼',staffLogin(session.actor)+
  input('password','目前密碼','','password','required maxlength="200" autocomplete="current-password"')+
  staffSecret('新密碼')+input('again','確認新密碼','','password','required maxlength="200" autocomplete="new-password"')+
  submit('更改密碼'),async f=>{
   check(f.again===f.new_password,'兩次輸入的新密碼不一致')
   await cloud('/api/staff/password','POST',{password:f.password,new_password:f.new_password})
   closeBox();toast('密碼已更新')
  })
}
function staffList(staff){
 return line('<h3>員工帳號 · '+staff.length+'</h3>'+btn('staffNew',icon('plus')+'新增員工','primary small'))+
  (!staff.length?'<div class="staff-id">'+sub('尚未加入員工。用名稱和密碼就可以開戶，員工毋須另外註冊。')+'</div>':
  '<div>'+staff.map(m=>line(grow('<b>'+esc(m.display_name||m.user)+'</b> '+pill(m.paused?'已暫停':roleName[m.role],m.paused?'amber':'')+
   '<br>'+sub(esc(m.user))+'<br>'+sub(m.last_login?'上次登入 '+dt(m.last_login*1000):'尚未登入'))+
   btn('staffManage:'+m.user,'管理','small','aria-label="管理 '+esc(m.user)+'" data-role="'+esc(m.role)+'" data-paused="'+!!m.paused+'" data-name="'+esc(m.display_name||m.user)+'"'),'pad')).join('')+'</div>')
}
async function workspaces(message=''){
 const current=session
 let list
 try{list=await cloud('/api/workspaces')}catch(e){if(e.status===404)throw Error('此伺服器尚未提供工作空間管理');throw e}
 if(current!==session)return
 const own=list.user===session.user&&!isStaff()
 modal('店舖與成員',(message?'<div role="status" class="staff-id wrap">'+esc(message)+'</div>':'')+
 (own&&Array.isArray(list.staff)?staffList(list.staff):'')+
 '<h3>我的店舖</h3>'+
 list.workspaces.map(w=>line(grow('<b>'+esc(w.user)+'</b> '+pill(roleName[w.role]))+(w.user===session.user?sub('目前店舖'):btn('switch:'+w.user,'切換','small')),'pad')).join('')+
 (list.workspaces.length>1?sub('切換只適用於此分頁。重新載入後會返回自己的店舖。'):'')+
 '')
}
async function switchShop(user){
 check(!pendingMarker(),'請先核對上次提交');
 check(!Object.keys(cart).length,'請先完成或清空本張訂單')
 check(!busy,'處理中，請稍候')
 busy=true
 try{
  const result=await cloud('/api/shop','GET',null,user)
  check(isManaged(result.file)&&result.file.user===user&&['owner','editor','viewer'].includes(result.role),'無法確認店舖權限')
  try{await clearImageCache(session.user)}catch{toast('本機圖片快取未能完全清除')}
  busy=false
  await enterLogin(result,'')
 }finally{busy=false}
}
async function mfaSettings(){
 const current=session,{enabled}=await cloud('/api/auth/mfa')
 if(current!==session)return
 const password=input('password','登入密碼','','password','required autocomplete="current-password"')
 const code=input('code',enabled?'認證碼或復原碼':'認證碼','','text','required maxlength="80" autocomplete="one-time-code"')
 const send=body=>cloud('/api/auth/mfa','POST',body)
 if(enabled)return modal('雙重認證管理',sub('重新產生復原碼會立即令所有舊復原碼失效，不會停用雙重認證。')+
  '<label>安全操作<select name="action"><option value="rotate_recovery">重新產生復原碼</option><option value="disable">停用雙重認證</option></select></label>'+
  password+code+submit('確認安全操作'),async f=>{
   const result=await send({action:f.action,password:f.password,code:f.code.trim()});if(current!==session)return;
   if(f.action==='rotate_recovery')return modal('新的復原碼',sub('所有舊復原碼已失效。請離線安全保存以下一次性復原碼。')+'<pre>'+result.codes.map(esc).join('\n')+'</pre>'+btn('close','已安全保存','primary'));
   closeBox();toast('雙重認證已停用')
 })
 modal('啟用雙重認證',sub('請準備支援一次性密碼的認證器應用程式。')+password+submit('顯示 QR Code'),async f=>{
  const {secret}=await send({action:'start',...f})
  if(current!==session||!$('dialog').open)return
  modal('連結認證器',sub('使用認證器掃描 QR Code，於五分鐘內輸入驗證碼。請勿分享 QR Code 或密鑰。')+'<div id="merchantQr"></div><details class="product-details"><summary>無法掃描？手動輸入密鑰</summary><code class="wrap">'+esc(secret)+'</code></details>'+code+submit('確認啟用'),async result=>{
   const {codes}=await send({action:'confirm',password:f.password,code:result.code.trim()})
   if(current!==session)return
   modal('已啟用雙重認證',sub('請立即將以下一次性復原碼存放於安全位置。關閉後無法再次查看。')+'<pre>'+codes.map(esc).join('\n')+'</pre>'+btn('close','已安全保存','primary'))
  })
  window.renderTotpQR?.(document.getElementById('merchantQr'),secret,session.user)
 })
}
function supportDesk(){
 const email=signupOptions.support_email;
 const contact=typeof email==='string'&&email?'<a class="primary wide" href="mailto:'+esc(encodeURIComponent(email))+'">電郵聯絡支援</a>':sub('客服電郵暫未設定。請使用你原有的 Tallymint 聯絡渠道。');
 return modal('使用協助',sub('請先記下問題發生時間及操作步驟。切勿提供密碼、驗證連結、復原碼或客戶資料。')+
  contact+(session?btn('supportCopy','複製支援資料','wide'):'')+
  row('<a href="/terms" target="_blank" rel="noopener noreferrer">使用條款</a> · <a href="/privacy" target="_blank" rel="noopener noreferrer">私隱政策</a>')+btn('close','關閉','wide'));
}
function supportSummary(){
 return ['Tallymint 支援資料','店舖識別：'+(session?.user||'未登入'),'角色：'+(session?.role||'未登入'),'時間：'+new Date().toISOString()].join('\n');
}
function subscriptionReminder(){
 const ent=session?.entitlement;
 if(!session||session.role!=='owner'||session.staff||!ent?.email_verified||!Number.isFinite(ent.until))return '';
 const days=Math.ceil((ent.until-Date.now())/86400000);
 if(ent.active&&days>7)return '';
 const message=ent.active?'訂閱或試用尚餘 '+Math.max(0,days)+' 日':'訂閱或試用已到期';
 return panel(line(grow('<b>'+esc(message)+'</b><br>'+sub('請查看目前授權及續期安排。'))+btn('tab:4','查看訂閱','small'),'pad'),'stack');
}
function settings(){
 if(session?.staff)return title('我的帳號',esc(d.name))+panel(
  line(grow('<b>'+esc(session.actor)+'</b>')+pill(roleName[session.role]))+
  btn('staffPassword','更改我的密碼','wide primary')+sub('忘記密碼或需要其他權限？請聯絡店主。')+
  (session.role==='editor'?btn('pending','下載未同步的草稿','small ghost'):''),'stack')
 const team=session?.managed?panel(line('<h3>店舖與員工</h3>'+pill(roleName[session.role]))+sub('目前店舖：'+esc(session.user))+
  btn('staffNew',icon('plus')+'新增員工','primary wide')+
  btn('workspaces',isStaff()?'切換店舖':'管理員工及切換店舖','wide'),'stack'):''
 if(isStaff())return title('店舖設定',esc(d.name))+team+sub('前往自己的店舖管理個人登入及安全設定。')+btn('pending','下載未同步的草稿','small ghost')
 const section=(id,heading,body)=>'<section class="panel stack settings-section" id="settings-'+id+'"><h2>'+heading+'</h2>'+body+'</section>';
 const sections=[
  ['shop','店舖資料',line(grow('<b>'+esc(d.name)+'</b>')+btn('rename','改名','small'))+
   sub(session?(session.managed?'店舖網址 /shop/':'店舖帳號 ')+esc(session.user):'示範資料會獨立保存，到期或重設時清除。')+
   (session?.managed&&session.entitlement?.email_verified!==false?btn('onboarding','查看開店指引','small'):'')+
   (!session?btn('register','建立店舖帳戶','small'):'')],
  ...(session?.managed?[['personal','我的資料',line(grow('<b>'+esc(merchantDisplayName())+'</b>'+sub('店主顯示名稱'))+btn('profile','查看及修改帳戶資料','small'))]]:[]),
  ...(team?[['staff','員工及權限',line(grow(esc(session.user))+pill(roleName[session.role]))+
   row(btn('staffNew',icon('plus')+'新增員工','small')+btn('workspaces','管理員工及切換店舖','small'))]]:[]),
  ...(session?.managed&&session.role==='owner'&&!isStaff()&&session.entitlement?.email_verified===false?[['account-email','帳戶電郵',
   pill('未驗證','amber')+sub('驗證電郵後才可使用店舖功能。系統會寄出 24 小時有效的驗證連結（不是短碼）。')+
   row(btn('verifyGuide','重新寄出驗證電郵','primary small')+btn('verifyPaste','貼上驗證連結／代碼','small')+btn('emailChange','更正電郵地址','small'))]]:[]),
  ...(catalogueAvailable()?[['catalogue','公開貨品目錄',sub('預設不公開。由店主選擇貨品及欄位，確認後才產生有限期唯讀連結。')+btn('catalogueDesk','管理貨品目錄','small')]]:[]),
  ['customer-payments','給客人的收款資料',sub('用於記帳和複製付款訊息。只收現金可略過。')+
   (d.methods.length?d.methods.map(m=>line(grow('<b>'+esc(m.type+' · '+m.label)+'</b><br>'+sub('•••• '+esc(m.ref.slice(-4))))+
    btn('method:'+m.id,'修改','small')+btn('delmethod:'+m.id,'刪除','small warn'),'pad')).join(''):sub('未有收款資料。'))+
   btn('method','新增','small')],
  ['subscription','Tallymint 訂閱及付款',
   pill(session?.entitlement?.active?session.entitlement.plan.toUpperCase()+' · '+dt(session.entitlement.until)+' 到期':session?'授權已到期 · 只讀':'示範版')+
   sub('貨品款式 '+d.items.length+' / '+(pro?.limits?.items===-1?'不限':pro?.limits?.items||30)+' · 累計開單 '+d.serial+' / '+(pro?.limits?.orders===-1?'不限':pro?.limits?.orders||30))+
   (session?.entitlement?.document_storage?sub('資料容量 '+(session.entitlement.document_storage.encoded_bytes/1048576).toFixed(2)+' / '+(session.entitlement.document_storage.limit_bytes/1048576).toFixed(0)+' MiB'):'')+
   (session?row(btn('newBilling','付款／續期','primary')+btn('redeemCode','輸入兌換碼')+btn('billingRequests','付款記錄')+btn('commercialAccount','我的兌換及權益','wide')):sub('請先建立店舖帳戶。'))],
  ['security','帳戶安全',session?row((session.managed?btn('mfa','雙重認證（MFA）','small'):'')+btn('password','更改店舖密碼','small')+
   (session.managed?btn('shopResetPassword','透過電郵重設密碼','small'):'')+(session.role==='owner'&&!session.staff&&session.entitlement?.email_verified!==false?btn('emailChange','更改登入電郵','small'):'')+btn('sessions','登入裝置管理','small')+
   (!session.managed&&signupOptions.managed_accounts?btn('migrate','升級帳戶資料','small'):''))+sub('閒置 15 分鐘會自動登出。'):'請先登入店舖。'],
  ['data','資料匯入、匯出及備份','<details class="shop-details"><summary>匯入、匯出及備份</summary><div class="stack">'+
   sub('貨品 CSV 會按貨號比對現有記錄。訂單匯出不含收件人資料。')+
   row(btn('template','貨品範本')+btn('import','匯入貨品')+btn('stockcsv','貨品 CSV')+btn('ordercsv','訂單 CSV')+btn('movecsv','庫存變動')+btn('allcsv','所有收支'))+
   row((session?btn('backup',session.managed?'匯出完整店舖資料':'下載加密備份')+btn('pending','下載未同步的草稿','small ghost'):'')+btn('restore','還原到新帳號','small'))+
   sub(session?.managed?'完整匯出檔未加密，包含客戶及收款資料。圖片保留連結。':'加密備份包含已同步記錄，圖片保留連結。請分開保存備份密碼。')+'</div></details>'+
   (session?btn('imageUsage','查看雲端圖片用量','ghost small'):'')],
  ['support','使用協助',sub('有疑問或遇到錯誤？先核對安全提示及支援資料。')+btn('supportDesk','使用協助及聯絡支援','small')],
  ['privacy','通知及私隱',(session?.managed?btn('emailPreferences','電郵通知設定','small'):'')+sub('訂單完成後，可在原單清除客戶資料。')+
   (!session?btn('reset','重設示範店舖','small'):'<details class="shop-details"><summary>刪除店舖</summary>'+btn('deleteAccount','永久刪除店舖','small warn')+'</details>')]
 ];
 return title('店舖設定','')+'<div class="settings-layout"><nav aria-label="設定分類" class="settings-index">'+
  sections.map(([id,heading])=>'<a href="#settings-'+id+'">'+heading+'</a>').join('')+'</nav><div class="stack settings-content">'+
  sections.map(([id,heading,body])=>section(id,heading,body)).join('')+'</div></div>';
}
const onboardingSteps={
 shop_name:['確認店舖名稱','註冊時已儲存名稱即可完成；可在設定修改。','rename'],
 practice:['練習開單或留貨','使用虛構貨品練習，不會建立正式訂單。','onboardingPractice'],
 email_verified:['驗證帳戶電郵','驗證電郵後可使用店務功能。','verifyGuide'],
 profile_complete:['填寫店舖資料','填寫店主名稱，方便核對店舖帳戶。','profile'],
 has_products:['加入貨品','新增款式，或匯入現有貨品 CSV。','new'],
 first_order:['開第一張正式訂單','按真實交易建立訂單，亦可稍後完成。','tab:0'],
};
function simulateOnboardingOrder(mode){
 check(['hold','direct'].includes(mode),'請選擇練習方式');
 const sample=blank('Tallymint 練習店');
 const item={id:'practice-item',sku:'PRACTICE-1',name:'示範帆布袋',color:'標準',size:'均碼',price:12800,cost:0,stock:1,low:0,img:''};
 upsert(sample,item,true);
 const order=place(sample,{[item.id]:1},{mode,directState:'unpaid',customer:'示範客人',ship:'自取',method:'現金',hours:24,fee:'0'},true);
 check(free(sample,item)===0&&sample.money.length===0&&sample.orders.length===1,'未能完成練習');
 return {state:order.state,available:free(sample,item),reserved:held(sample,item.id),total:order.total};
}
async function onboardingPractice(){
 const owner=session;
 check(owner?.managed&&owner.role==='owner'&&!isStaff(),'只有店主可完成開店練習');
 const progress=await cloud('/api/onboarding');
 if(owner!==session)return;
 const tasks=progress.v2_checklist;
 check(tasks?.shop_name&&tasks.has_products,'請先完成店舖名稱及第一件貨品');
 modal('練習開單或留貨',panel('<b>示範帆布袋</b>'+sub('虛構貨品 · 可售 1 件 · HK$128'),'stack')+
  sub('練習在獨立記憶體中進行，不會使用你的貨品、正式單號、庫存或收款。')+
  select('mode','練習方式',['留貨（毋須付款）','直接開單（待付款）'])+submit('預覽練習')+btn('onboarding','返回開店指引','ghost wide'),f=>{
   check(owner===session,'店舖已切換，請重新開始');
   const mode=f.mode==='留貨（毋須付款）'?'hold':f.mode==='直接開單（待付款）'?'direct':'';
   const result=simulateOnboardingOrder(mode);
   modal('確認模擬'+(mode==='hold'?'留貨':'開單'),panel('<b>'+dollars(result.total)+'</b>'+sub('示範可售 1 → '+result.available+' 件 · 已預留 '+result.reserved+' 件 · 未收款'),'stack')+
    sub('確認後只保存開店練習進度，並不建立正式交易。')+submit('完成練習')+btn('onboardingPractice','重新練習','ghost wide'),async()=>{
     check(owner===session,'店舖已切換，請重新開始');
     try{const next=await cloud('/api/onboarding','PUT',{version:progress.version,revision:progress.revision,action:'practice'});if(owner!==session)return;check(next.v2_checklist?.practice===true,'未能確認練習進度');showOnboarding(next,owner)}
     catch(e){if(e.status!==409||!e.data?.tutorial)throw e;showOnboarding(e.data,owner);fail(e)}
    });
  });
}
async function onboardingGuide(){
 check(session?.managed&&!isStaff(),'只有店主可使用開店指引');
 const owner=session;
 await showOnboarding(await cloud('/api/onboarding'),owner);
}
function showOnboarding(progress,owner){
 if(session!==owner)return;
 showHomeOnboarding(progress,owner);
 const {version,revision,tutorial,checklist,next_step}=progress;
 const v2=progress.v2_checklist;
 const tasksData=v2||checklist;
 const keys=v2?['shop_name','has_products','practice']:['profile_complete','has_products','first_order'];
 const next=checklist.email_verified?keys.find(key=>tasksData[key]!==true):'email_verified';
 const count=keys.filter(key=>tasksData[key]===true).length;
 const active=tutorial.state!=='skipped';
 const actions=tutorial.state==='active'?[['advance','下一步指引'],['skip','稍後再看']]:
  tutorial.state==='skipped'?[['resume','繼續指引'],['restart','重新播放']]:[['restart','重新播放']];
 const tasks=keys.map((key,index)=>{
  const [label,hint,action]=onboardingSteps[key],done=tasksData[key]===true;
  const isNext=active&&next===key;
  return '<li class="onboard-task"><span class="onboard-step" aria-hidden="true">'+(done?'✓':index+1)+'</span><div class="grow"><b>'+esc(label)+'</b>'+sub(esc(hint))+'</div>'+pill(done?'已完成':'待完成',done?'':'quiet')+
   (isNext?'<div class="onboard-action">'+btn(action,key==='first_order'?'開始開單':key==='practice'?'開始練習':'前往'+label,'primary small')+'</div>':'')+'</li>';
 }).join('');
 modal('開店指引','<section class="onboard-progress"><div class="line"><b>開始管理你的店舖</b><b>'+count+' / 3</b></div><progress value="'+count+'" max="3" aria-label="開店任務完成進度"></progress>'+
  sub('完成並儲存實際資料才會更新進度。你可以稍後繼續。')+'</section>'+
  (checklist.email_verified?'':panel('<h3>先驗證帳戶電郵</h3>'+sub(onboardingSteps.email_verified[1])+btn('verifyGuide','前往驗證電郵','primary'),'stack'))+
  '<ol class="onboarding-checklist onboard-tasks">'+tasks+'</ol>'+
  (count===3?'<p class="info" role="status">三項開店任務已完成。你可以返回今日工作台。</p>':'')+
  '<div class="onboard-practice"><b>想先練習？</b>'+sub('示範店與正式店舖分開；另開示範店不會計入正式訂單或上述完成進度。')+(v2&&count===3?btn('onboardingPractice','再練習一次','small'):'')+
  '<a href="/demo" target="_blank" rel="noopener noreferrer">先喺示範店練習開單、留貨、收款同交收</a></div>'+
  row(actions.map(([key,label])=>'<button type="submit" name="tutorialAction" value="'+key+'">'+label+'</button>').join('')),async (fields,button)=>{
   const action=button?.value;
   if(!actions.some(([key])=>key===action))return;
   try{showOnboarding(await cloud('/api/onboarding','PUT',{version,revision,action}),owner)}
   catch(e){
    if(e.status!==409||!e.data?.tutorial)throw e;
    showOnboarding(e.data,owner);
    fail(e);
   }
  });
}
function method(x){
modal('給客人的收款資料',select('type','收款渠道',['銀行轉帳','轉數快 FPS','AlipayHK','支付寶','PayMe','微信支付','八達通','其他'],x?.type)+input('label','識別名稱（例：滙豐港元）',x?.label)+input('holder','收款人／商戶名稱',x?.holder)+input('ref','可公開的收款號碼或付款連結',x?.ref,'text','required maxlength="200" autocomplete="off"')+sub('編輯員工可查看，亦會用於客人的付款訊息。唯讀員工不可查看。請勿填寫網銀密碼、卡片安全碼或驗證碼。修改後請核對未付款訂單。')+submit('儲存收款資料'),f=>update(n=>{
let m={id:x?.id||uid(),label:clean(f.label,36),type:f.type,holder:clean(f.holder),ref:clean(f.ref,200)}
check(!n.methods.some(a=>a.id!==m.id&&a.label===m.label&&a.type===m.type),'名稱重複')
if(x){for(let o of n.orders)if(['hold','unpaid'].includes(o.state)&&o.method===x.type+' · '+x.label)o.method=m.type+' · '+m.label}n.methods=[...n.methods.filter(a=>a.id!==m.id),m]}))}

let scanRequest=0;
function stopScan(){
 scanRequest++;
 if(videoStream){videoStream.getTracks().forEach(t=>t.stop());videoStream=null}
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopScan()});
async function scan(){
 const enabled=typeof window.BarcodeDetector==='function'&&navigator.mediaDevices?.getUserMedia;
 modal('搜尋條碼',input('sku','輸入貨號或掃描條碼')+submit('搜尋')+
  (enabled?btn('camera','用相機掃描')+'<video playsinline muted class="wide"></video>':
  sub('此瀏覽器未支援相機辨識。請手動輸入貨號，或使用外接條碼掃描器。')),f=>{
   q=clean(f.sku,80);groupFilters=[];filter='all';closeBox();render();
  });
 $('[name=sku]').focus();
}
async function camera(){
 stopScan();
 const request=scanRequest,el=$('dialog video');
 try{
  const detector=new BarcodeDetector(),stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});
  if(request!==scanRequest||!el.isConnected||document.hidden){stream.getTracks().forEach(t=>t.stop());return}
  videoStream=stream;el.srcObject=stream;await el.play();
  while(request===scanRequest&&el.isConnected){
   const hits=await detector.detect(el);
   if(request!==scanRequest)return;
   if(hits.length){$('[name=sku]').value=clean(hits[0].rawValue,80);break}
   await new Promise(resolve=>setTimeout(resolve,220));
  }
 }catch(e){
  if(request===scanRequest)throw Error(e.name==='NotAllowedError'?'未獲相機權限，請手動輸入條碼。':'未能使用相機，請手動輸入條碼。');
 }finally{if(request===scanRequest)stopScan()}
}
// Read only worksheet values. No paths are extracted, and no links or formulas are evaluated.
async function parseProductWorkbook(file){
 const invalid='請使用未加密、只有一頁的標準 XLSX，或另存為 UTF-8 CSV';
 check(file.size<2000000&&file.size>=22,invalid);
 const bytes=new Uint8Array(await file.arrayBuffer()),view=new DataView(bytes.buffer);
 const u16=i=>view.getUint16(i,true),u32=i=>view.getUint32(i,true);
 const decoder=new TextDecoder('utf-8',{fatal:true});
 const end=bytes.length-22,entries=new Map();
 check(u32(end)===0x06054b50&&!u16(end+4)&&!u16(end+6)&&u16(end+10)<=128,invalid);
 let pos=u32(end+16),total=0;
 for(let n=0;n<u16(end+10);n++){
  check(pos+46<=end&&u32(pos)===0x02014b50,invalid);
  const length=u16(pos+28),name=decoder.decode(bytes.subarray(pos+46,pos+46+length));
  const method=u16(pos+10),compressed=u32(pos+20),size=u32(pos+24),offset=u32(pos+42);
  check(!entries.has(name)&&!name.includes('..')&&!/vbaProject|externalLinks|embeddings|macrosheets/i.test(name),invalid);
  check(!(u16(pos+8)&1)&&[0,8].includes(method)&&offset+30<=pos&&u32(offset)===0x04034b50,invalid);
  const start=offset+30+u16(offset+26)+u16(offset+28);
  check(start+compressed<=u32(end+16)&&size<=Math.max(1024,compressed*150)&&(total+=size)<=10000000,'試算表解壓後過大，請分批匯入');
  entries.set(name,{method,size,start,compressed,crc:u32(pos+16)});
  pos+=46+length+u16(pos+30)+u16(pos+32);
 }
 check(pos===end&&entries.has('xl/workbook.xml')&&entries.has('xl/worksheets/sheet1.xml'),invalid);
 async function xml(name){
  const e=entries.get(name);check(e,invalid);
  let stream=new Blob([bytes.subarray(e.start,e.start+e.compressed)]).stream();
  if(e.method===8){
   check(typeof DecompressionStream==='function','瀏覽器未支援 Excel 解壓，請另存 CSV');
   stream=stream.pipeThrough(new DecompressionStream('deflate-raw'));
  }
  const reader=stream.getReader(),out=new Uint8Array(e.size);let at=0;
  for(;;){
   const {value,done}=await reader.read();if(done)break;
   if(at+value.length>out.length){await reader.cancel();throw Error(invalid)}
   out.set(value,at);at+=value.length;
  }
  let crc=-1;for(const byte of out){crc^=byte;for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)}
  check(at===e.size&&((~crc)>>>0)===e.crc,invalid);
  const text=decoder.decode(out);
  check(!/<!DOCTYPE|<!ENTITY|<\?xml-stylesheet/i.test(text),invalid);
  const doc=new DOMParser().parseFromString(text,'application/xml');
  check(!doc.getElementsByTagName('parsererror').length,invalid);return doc;
 }
 const nodes=(el,tag)=>Array.from(el.getElementsByTagNameNS('*',tag));
 const book=await xml('xl/workbook.xml'),sheets=nodes(book,'sheet');
 check(sheets.length===1&&(!sheets[0].hasAttribute('state')||sheets[0].getAttribute('state')==='visible'),invalid);
 const links=nodes(await xml('xl/_rels/workbook.xml.rels'),'Relationship');
 const ref=sheets[0].getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships','id');
 check(ref&&links.some(l=>l.getAttribute('Id')===ref&&['worksheets/sheet1.xml','/xl/worksheets/sheet1.xml'].includes(l.getAttribute('Target'))&&!l.hasAttribute('TargetMode')),invalid);
 const strings=entries.has('xl/sharedStrings.xml')?nodes(await xml('xl/sharedStrings.xml'),'si').map(si=>nodes(si,'t').map(t=>t.textContent).join('')):[];
 const sheet=await xml('xl/worksheets/sheet1.xml'),rows=[],lineNumbers=[];
 check(!nodes(sheet,'f').length,'試算表有公式，請先貼上為純值再匯入');
 let last=0,chars=0;
 for(const r of nodes(sheet,'row')){
  const line=Number(r.getAttribute('r'));check(Number.isInteger(line)&&line>last&&line<=1048576,invalid);last=line;
  const row=[];
  for(const c of nodes(r,'c')){
   const match=/^([A-Z]{1,2})([0-9]+)$/.exec(c.getAttribute('r'));
   check(match&&Number(match[2])===line,invalid);
   const col=[...match[1]].reduce((n,ch)=>n*26+ch.charCodeAt(0)-64,0);
   check(col<=100&&col>row.length,'欄位重複或超過 100 欄');
   const type=c.getAttribute('t')||'n',raw=nodes(c,'v')[0]?.textContent||'';
   check(['n','s','inlineStr','str'].includes(type),'請把日期、布林值及錯誤儲存格改為文字或數字');
   if(type==='s')check(/^\d+$/.test(raw)&&Number(raw)<strings.length,invalid);
   const value=type==='s'?strings[Number(raw)]:type==='inlineStr'?nodes(c,'t').map(t=>t.textContent).join(''):raw;
   check(value.length<=4096&&(chars+=value.length)<=2000000,'資料過長，請分批匯入');
   while(row.length<col-1)row.push('');row.push(value);
  }
  if(!row.some(x=>x.trim()))continue;
  if(rows.length)while(row.length<rows[0].length)row.push('');
  rows.push(row);lineNumbers.push(line);check(rows.length<=1001,'每次最多匯入 1,000 筆');
 }
 check(rows.length>1,'請提供標題和貨品資料');
 lineNumbers.shift();return {columns:rows.shift(),rows,lineNumbers};
}
function importItems(){
 modal('匯入貨品 CSV 或 Excel',sub('Excel 請保留一頁並將公式貼上為純值，含前置零的貨號請設為文字。先對應欄位，再逐行檢查新增及更新。確認前不會改動庫存。')+'<label>UTF-8 CSV 或 XLSX（最多 1,000 筆）<input type="file" name="file" required accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"></label>'+submit('下一步：對應欄位'),async f=>{
  check(f.file.size<2e6,'檔案過大');check(!Object.keys(cart).length,'請先處理本張訂單');
  const source=/[.]xlsx$/i.test(f.file.name)?await parseProductWorkbook(f.file):parseImportCSV(await f.file.text());
  if(session?.managed&&crypto.subtle){
   const bytes=new TextEncoder().encode(JSON.stringify([source.columns,source.rows]));
   source.digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
  }
  importMapping(source,guessImportMapping(source.columns));
 });
}
function importMapping(source,mapping,stockMode='replace'){
 const field=(label,i)=>'<label>'+esc(label)+(importRequired.includes(i)?'（必填）':'（選填）')+'<select name="column'+i+'" '+(importRequired.includes(i)?'required':'')+'><option value="">不匯入此欄</option>'+source.columns.map((c,j)=>'<option value="'+j+'" '+(mapping[i]===j?'selected':'')+'>'+esc((j+1)+'. '+(c||'未命名欄位'))+'</option>').join('')+'</select></label>';
 const stockOptions='<label>現有貨號的庫存更新方式<select name="stockMode"><option value="replace" '+(stockMode==='replace'?'selected':'')+'>覆蓋現貨至 CSV 數量</option><option value="add" '+(stockMode==='add'?'selected':'')+'>在現有庫存加上 CSV 數量</option></select></label>';
 modal('對應 CSV 欄位',sub('找到 '+source.rows.length+' 筆資料。未對應的成本及低庫存線會保留現有資料（新貨品預設 0）。如對應規格欄，將以 CSV 全組規格取代原有規格，請核對預覽；不對應任何規格欄則保留原有規格。')+
 [0,1,4,6].map(i=>field(i===6?'庫存數量':specHeader[i],i)).join('')+stockOptions+sub('新貨品一律以 CSV 數量作為起始現貨。')+[5,7].map(i=>field(specHeader[i],i)).join('')+field(listingHeader,specHeader.length)+sub('上架狀態可填「上架中」或「已下架」；空白或不匯入會保留原有狀態，新貨品預設上架。')+field(costKnownHeader,importHeader.length-1)+sub('成本已核實只可填「是」或「否」；「是」只適用於成本 0。空白或舊 CSV 冇呢欄時，成本 0 會視為未確認。')+'<details class="shop-details"><summary>顏色、尺碼及其他規格</summary>'+[2,3,...Array.from({length:specHeader.length-8},(_,i)=>i+8)].map(i=>field(specHeader[i],i)).join('')+'</details>'+submit('預覽匯入'),form=>{
  const chosen=importHeader.map((_,i)=>form['column'+i]===''||form['column'+i]===undefined?-1:Number(form['column'+i]));
  importPreview(source,chosen,form.stockMode);
 });
}
function importPreview(source,mapping,stockMode='replace'){
 const result=previewImport(d,source,mapping,pro,stockMode),t=result.totals,valid=!!result.data;
 const diff=(label,from,to,fmt=String)=>esc(label)+' '+(from===null?'新增':esc(fmt(from)))+' → '+esc(fmt(to));
 const stockLabel=x=>x.status==='new'?'起始現貨':stockMode==='add'?'現貨（增加 '+x.inputStock+' 件）':'現貨（覆蓋）';
 const rows=result.rows.map(x=>panel(line(grow('<b>第 '+x.row+' 筆'+(source.lineNumbers?.[x.row-1]?'（CSV 第 '+source.lineNumbers[x.row-1]+' 行）':'')+' · '+esc(x.sku||'沒有貨號')+'</b><br>'+esc(x.name))+pill({new:'新增',update:'更新',duplicate:'重複 SKU',error:'錯誤'}[x.status]))+(x.error?'<p class="error">'+esc(x.error)+'</p>':sub([diff(stockLabel(x),x.beforeStock,x.afterStock),diff('售價',x.beforePrice,x.afterPrice,dollars),diff('成本',x.beforeCost,x.afterCost,dollars),diff('低庫存線',x.beforeLow,x.afterLow),diff('名稱',x.beforeName,x.afterName),diff('規格',x.beforeSpec,x.afterSpec),diff('上架狀態',x.beforeArchived,x.afterArchived,listingValue)].join('<br>'))),'stack')).join('');
 const repeated=source.digest&&d.importReceipts?.some(r=>r.digest===source.digest);
 modal('預覽匯入',(repeated?'<label class="info"><input type="checkbox" name="repeatBatch" required> 此檔案曾經匯入。確認這是另一批貨，仍要再次套用。</label>':'')+line(grow('<b>新增 '+t.new+' · 更新 '+t.update+' · 重複 '+t.duplicate+' · 錯誤 '+t.error+'</b>'))+
 (stockMode==='add'?sub('現有貨號會增加 CSV 數量。每次確認都會再增加庫存，請先核對這批貨是否已入庫。'):sub('現有貨號的現貨會覆蓋為 CSV 數量。'))+
 sub(valid?'確認後才會更新現貨及貨品資料。原有相片保留。':'請更正重複貨號或錯誤資料，再預覽；不會套用任何一筆。')+
 '<div class="stack" style="max-height:45vh;overflow:auto">'+rows+'</div>'+
 (!valid?'<button type="button" id="downloadImportErrors">'+icon('download')+' 下載錯誤資料 CSV</button>':'')+
 '<button type="button" id="changeImportMapping">返回欄位對應</button><button type="button" id="changeImportFile">重新選擇 CSV</button>'+
 '<button class="primary wide" type="submit" '+(valid?'':'disabled')+'>確認套用</button>',async f=>{
  check(valid,'請先修正所有錯誤');check(!Object.keys(cart).length,'請先處理本張訂單');
  await update(n=>{
   if(source.digest){
    const seen=n.importReceipts||[];
    check(!seen.some(r=>r.digest===source.digest)||(repeated&&f.repeatBatch),'此批資料已匯入，請重新預覽及核對');
    n.importReceipts=[...seen.slice(-499),{id:uid(),digest:source.digest,confirmed:!!(repeated&&f.repeatBatch),at:Date.now(),actor:session?.actor||session?.user||'示範店主'}];
   }
   const fresh=previewImport(n,source,mapping,pro,stockMode);
   check(fresh.data&&mergeEqual(fresh.rows,result.rows),'資料已變更，請重新預覽');
   n.items=fresh.data.items;n.moves=fresh.data.moves;
  },'已匯入 '+(t.new+t.update)+' 款',true,false);
 });
 const errorButton=$('#downloadImportErrors');
 if(errorButton)errorButton.onclick=()=>download('Tallymint-import-errors-'+day()+'.csv',csv(importErrorCSV(source,result)),'text/csv');
 $('#changeImportMapping').onclick=()=>importMapping(source,mapping,stockMode);
 $('#changeImportFile').onclick=importItems;
}
function csvOut(k){let r
if(k==='template')r=productCSV([{sku:'A-01',name:'手挽袋',specs:[{label:'物料',value:'帆布'}],price:16800,cost:6700,stock:10,low:2}])
if(k==='stockcsv')r=productCSV(d.items)
if(k==='ordercsv')r=[['訂單','建立 HKT','狀態','SKU','款式','數量','原單價','原成本','成交行淨額','運費（首行）','交收','成交單價','分攤折扣','原價行小計','調整原因','開單人','開單人識別碼'],...d.orders.flatMap(o=>o.lines.map((i,j)=>{const p=o.pricing?.lines[j];return [orderNo(o),dt(o.at),orderStatus(o),i.sku,itemText(i),i.qty,i.price/100,i.cost/100,(p?.net??i.price*i.qty)/100,j?0:o.fee/100,o.ship,(p?.unitPrice??i.price)/100,(p?.discount??0)/100,i.price*i.qty/100,j?'':o.pricing?.reason||'',merchantActorLabel(o),o.merchantActorV1?.id||'']}))]
if(k==='allcsv'||k==='cashcsv')r=[['日期','訂單','金額 HKD','用途','方式','流水號','交易類型','付款參考編號','經手人','經手人識別碼'],...(k==='cashcsv'?monthFlows():d.money).map(m=>[m.date,m.order?(d.orders.find(o=>o.id===m.order)?orderNo(d.orders.find(o=>o.id===m.order)):m.order):'',m.amount/100,m.note,m.method,m.id,m.paymentEvent||'',m.reference||'',merchantActorLabel(m),m.merchantActorV1?.id||''])]
if(k==='movecsv')r=[['日期 HKT','SKU','增減','結餘','原因','操作人','操作人識別碼'],...d.moves.map(m=>[dt(m.at),m.sku,m.delta,m.after,m.reason,m.merchantActorV1?.name||m.actor||'未記錄',m.merchantActorV1?.id||''])]
download(k+'-'+(k==='cashcsv'?periodFile():day())+'.csv',csv(r),'text/csv')}
async function signout(){if(busy){timer=setTimeout(signout,5000);return}memoryPending.clear();let user=session?.user;if(user)forgetCheckoutDraft(user);try{await cloud('/api/logout','POST',{})}catch{}if(user){try{await clearImageCache(user)}catch(e){toast('本機圖片快取未能完全清除')}}session=null;pro=null;d=demoShop();reset();auth()}
function billingStatusText(status){return {quoted:'待確認',awaiting_payment:'待付款',submitted:'已提交，等待審核',reviewing:'審核中',approved:'已批准',rejected:'已拒絕',expired:'已過期',manual_exception:'需人工處理',cancelled:'已取消'}[status]||status}
function billingPaymentPage(req,policy){
 const canUpload=['awaiting_payment','submitted'].includes(req.status)
 const snap=req.payment_snapshot||null
 const instructions=((snap&&snap.instructions)||(policy&&policy.payment_instructions)||'').trim()
 const methodName=req.method==='FPS'?'轉數快 FPS':req.method==='ALIPAYHK'?'AlipayHK':req.method==='BANK'?'銀行轉帳':req.method
 const configured=(snap&&snap.config)||((policy&&policy.payment_methods)||{})[req.method]||{}
 const payLabel=configured.label||methodName,payRef=(configured.ref||'').trim(),payQr=configured.qr||''
 const payInfo='<b>'+esc(payLabel)+'</b>'+(payRef?'<br><span class="pay-ref">'+esc(payRef)+'</span>':'')+(payQr?'<br><img alt="'+esc(payLabel)+' 收款二維碼" src="'+esc(payQr)+'" style="max-width:220px;width:100%">':'')+'<br>'+sub(instructions?esc(instructions).replace(/\n/g,'<br>'):(payRef||payQr?'請按以上資料付款，並在下方提交付款證明。':'收款資料尚未提供，請先確認收款方式。'))
 const detail=panel(line(grow('<b>'+esc(req.plan.toUpperCase())+' 訂閱</b><br>'+sub('付款要求 '+esc(req.request_id)))+pill(billingStatusText(req.status))),'stack')+
  line('原價 '+dollars(req.base_minor))+(req.discount_minor?line('優惠（'+esc(req.coupon_code||'優惠碼')+'） −'+dollars(req.discount_minor)):'')+
  line('<b>應付 <span class="amount">'+dollars(req.payable_minor)+'</span></b>')+
  (canUpload?sub('請於 '+dt(req.quoted_until*1000)+' HKT 前付款及提交證明。'):'')+
  (canUpload?panel(payInfo,'stack'):'')
 if(!canUpload){
  return modal('付款詳情',detail+(req.reject_reason?panel('<b>拒絕原因</b><br>'+esc(req.reject_reason),'stack'):'')+(req.receipt_no?btn('viewReceipt:'+req.request_id,'查看收據','primary wide'):'')+(req.status==='rejected'?btn('newBilling','重新申請付款','primary wide'):'')+btn('billingRequests','返回付款記錄','ghost wide'))
 }
 return modal('付款及上載證明',detail+'<label>付款證明圖片（JPG／PNG／WebP，最多 8 MB）<input type="file" name="proof" accept="image/jpeg,image/png,image/webp" required></label>'+input('ref','付款參考（選填）','','text','maxlength="120" autocomplete="off"')+sub('核對實際到帳後會開通訂閱。')+submit('上載並提交審核')+row((req.status==='awaiting_payment'?btn('cancelBilling:'+req.request_id,'取消付款要求','ghost small'):'')+btn('billingRequests','返回付款記錄','ghost small')),async f=>{
  const file=f.proof&&typeof File!=='undefined'&&f.proof instanceof File?f.proof:document.querySelector('dialog input[name=proof]')?.files?.[0]
  check(file,'請選擇付款證明圖片');check(file.size<=8*1024*1024,'圖片不可超過 8 MB')
  const data=await new Promise((ok,no)=>{const fr=new FileReader();fr.onload=()=>ok(fr.result);fr.onerror=()=>no(new Error('未能讀取付款證明'));fr.readAsDataURL(file)})
  await cloud('/api/billing/requests/proof','POST',{request_id:req.request_id,data,filename:file.name,declared_reference:(f.ref||'').trim(),declared_amount_minor:req.payable_minor})
  closeBox();render();toast('已提交付款證明，等待管理員核對實際到帳')
  return modal('已提交，等待審核',panel(line(grow('<b>付款證明已提交</b><br>'+sub('應付 '+dollars(req.payable_minor)+' · 付款要求 '+esc(req.request_id)))+pill('待審核')),'stack')+sub('管理員核對實際到帳後會批准並自動開通訂閱，毋須重複提交。')+btn('billingRequests','我的付款記錄','primary wide')+btn('billing','返回訂閱','ghost wide'))
 })
}
function handoffAvailable(){
 return !!(signupOptions.v2_handoff&&session?.managed&&(session.role==='owner'&&!isStaff()||session.role==='editor'&&session.staff));
}
function catalogueAvailable(){return !!(signupOptions.v2_catalogue&&session?.managed&&session.role==='owner'&&!isStaff())}
function handoffPerson(people,id){return !id?'未分配':people.find(p=>p.id===id)?.name||'已停用／歷史身份 '+id}
function handoffTaskStatus(t,now){
 return t.state==='done'?'已完成':t.due_at&&t.due_at<=now?'已到期':t.assignee?'待跟進':'未分配';
}
async function handoffBoard(mode='open'){
 check(handoffAvailable(),'目前未開放工作交接');
 const owner=session,shopId=d.id;
 const data=await cloud('/api/handoff');if(owner!==session||shopId!==d.id)return;
 const actor=owner.actor||owner.user,now=shopClockNow(owner);
 const modes=[['open','待跟進'],['mine','我的工作'],['unassigned','未分配'],['done','已完成']];
 const tasks=data.tasks.filter(t=>mode==='done'?t.state==='done':t.state==='open'&&(mode==='mine'?t.assignee===actor:mode==='unassigned'?!t.assignee:true));
 const rows=tasks.map(t=>{
 const o=d.orders.find(x=>x.id===t.order_id),status=handoffTaskStatus(t,now);
 return panel(line(grow('<b>'+esc(o?orderNo(o):'歷史訂單 '+t.order_id)+'</b>')+pill(status,status==='已到期'?'amber':'quiet'))+
 sub('負責人：'+esc(handoffPerson(data.people,t.assignee))+(t.due_at?' · '+dt(t.due_at)+' HKT':''))+
 (o?row(btn('handoffOrder:'+o.id,'查看交接','small primary')+btn('order:'+o.id,'查看訂單','small')):''),'stack');
 }).join('');
 modal('員工工作交接',sub('交接只記錄內部工作，不會改變訂單、庫存、付款或交收狀態。')+
 '<div class="filters">'+modes.map(([key,label])=>btn('handoffBoard:'+key,label,'small '+(key===mode?'active':''),'aria-pressed="'+(key===mode)+'"')).join('')+'</div>'+
 (data.truncated?sub('只顯示最近 500 項工作；可在原訂單查閱其他交接紀錄。'):'')+
 (rows||empty('此分類未有工作。'))+btn('tab:1','從訂單建立交接','wide'));
}
async function handoffOrder(o){
 check(handoffAvailable(),'目前未開放工作交接');
 const owner=session,shopId=d.id,orderId=o.id;
 const result=await cloud('/api/handoff?order='+encodeURIComponent(orderId));
 if(owner!==session||shopId!==d.id)return;
 const task=result.task,actor=owner.actor||owner.user;
 const canEdit=owner.entitlement?.active&&(owner.role==='owner'||!task?.assignee||task.assignee===actor);
 const choices=owner.role==='editor'&&!task?.assignee?result.people.filter(p=>p.id===actor):[{id:'',name:'未分配'},...result.people];
 const current=task?.assignee||(owner.role==='editor'?actor:'');
 const history=(result.history||[]).map(h=>panel(sub(dt(h.at*1000)+' HKT · '+esc(handoffPerson(result.people,h.actor)))+
 line(esc(handoffPerson(result.people,h.assignee))+pill(h.state==='done'?'已完成':'待跟進','quiet'))+
 (h.due_at?sub('到期：'+dt(h.due_at)+' HKT'):''),'stack')).join('');
 modal('工作交接 · '+orderNo(o),sub('內部工作與訂單狀態獨立。完成交接不代表已收款或已交付。')+
 (task?line('目前狀態'+pill(handoffTaskStatus(task,shopClockNow(owner))))+sub('負責人：'+esc(handoffPerson(result.people,task.assignee))):sub('尚未建立工作。'))+
 (canEdit?'<label>負責人<select name="assignee">'+choices.map(p=>'<option value="'+esc(p.id)+'" '+(p.id===current?'selected':'')+'>'+esc(p.name)+'</option>').join('')+'</select></label>'+
 input('due','到期時間（香港，選填）',task?.due_at?hkInput(task.due_at):'','datetime-local','')+
 '<label>工作狀態<select name="state"><option value="open" '+(task?.state!=='done'?'selected':'')+'>待跟進</option>'+
 (task?'<option value="done" '+(task.state==='done'?'selected':'')+'>已完成</option>':'')+'</select></label>'+submit('儲存交接'):
 sub('目前只可查看；請由負責人或店主修改。'))+
 btn('handoffBoard','返回工作清單','wide ghost')+btn('order:'+orderId,'返回訂單','wide ghost')+
 '<details class="shop-details"><summary>最近交接紀錄（'+(result.history||[]).length+'）</summary>'+(history||sub('未有紀錄'))+'</details>',async fields=>{
 check(canEdit&&owner===session&&shopId===d.id,'身份或店舖已變更');
 const payload={order_id:orderId,assignee:fields.assignee||'',state:fields.state,due_at:fields.due?hkDate(fields.due):0,revision:task?.revision||0};
 await cloud('/api/handoff','PUT',payload);
 if(owner!==session||shopId!==d.id)return;
 toast('已儲存工作交接');await handoffOrder(o);
 });
}
function cataloguePreviewMarkup(preview){
 return '<h3>'+esc(preview.title)+'</h3>'+(preview.items.map(i=>panel(line(grow('<b>'+esc(i.name)+'</b><br>'+sub(esc([i.color,i.size].filter(Boolean).join(' · '))))+'<b>'+dollars(i.price)+'</b>'),'stack')).join('')||empty('未有可公開貨品'));
}
async function catalogueDesk(){
 check(catalogueAvailable(),'目前未開放貨品目錄');
 const owner=session,shopId=d.id,revision=owner.revision;
 const status=await cloud('/api/catalogue');if(owner!==session||shopId!==d.id)return;
 const items=d.items.filter(i=>!i.archived),chosen=new Set(status.ids.filter(id=>items.some(i=>i.id===id)));
 modal('公開貨品目錄',sub('任何取得連結的人均可查看已選貨品。預設只公開名稱、顏色、尺寸及售價；不公開圖片、貨號、成本、庫存或客戶資料。')+
 (status.published?panel(pill('已公開')+sub('連結有效至 '+dt(status.expires*1000)+' HKT；重新發布會撤回舊連結。')+btn('catalogueRevoke','撤回公開目錄','small warn'),'stack'):panel(pill('未公開','quiet')+sub('未確認發布前，任何人都不可查閱。'),'stack'))+
 '<label><input type="checkbox" name="showShop" value="yes" '+(status.show_shop_name?'checked':'')+'> 同時公開目前店舖名稱（選填）</label>'+
 '<label>搜尋貨品<input id="publicProductSearch" type="search" placeholder="名稱、貨號或規格"></label>'+
 '<p id="publicProductCount" role="status"></p><div id="publicProductRows" class="stack" style="max-height:42vh;overflow:auto"></div>'+
 (owner.entitlement?.active?submit('預覽所選貨品')+sub('最多選擇 100 款。連結為期 7 日；修改或下架已公開貨品會永久撤下該款，須重新確認發布。'):sub('方案已到期，仍可撤回已公開目錄。')),
 async fields=>{
 check(owner===session&&shopId===d.id&&owner.revision===revision,'貨品資料已更新，請重新開啟');
 check(chosen.size>0&&chosen.size<=100,'請選擇 1 至 100 款貨品');
 const request={revision:status.revision,shop_revision:revision,ids:[...chosen],show_shop_name:fields.showShop==='yes'};
 const preview=await cloud('/api/catalogue','POST',{...request,action:'preview'});
 if(owner!==session||shopId!==d.id)return;
 modal('公開前預覽',sub('以下是買家將看到的所有資料。任何取得連結的人都可以轉發；連結 '+preview.ttl_days+' 日有效。')+
 cataloguePreviewMarkup(preview.preview)+
 '<label><input type="checkbox" name="confirm" value="yes" required> 我已核對並同意公開以上欄位，明白重新發布會撤回舊連結。</label>'+
 submit('確認發布')+btn('catalogueDesk','返回／取消','wide ghost'),async form=>{
 check(owner===session&&shopId===d.id&&form.confirm==='yes','請確認公開資料');
 const published=await cloud('/api/catalogue','POST',{...request,action:'publish',preview_hash:preview.preview_hash,confirm:true});
 if(owner!==session||shopId!==d.id)return;
 const url=location.origin+'/catalogue#'+published.token;
 modal('貨品目錄已發布',sub('有效至 '+dt(published.expires*1000)+' HKT。連結只在此次顯示，請自行妥善保存；可隨時撤回。')+
 input('publicUrl','公開連結',url,'text','readonly')+
 '<a class="wide" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">開啟唯讀目錄</a>'+submit('複製連結')+btn('catalogueDesk','返回目錄管理','wide ghost'),()=>copy(url,false,'已複製公開連結'));
 });
 });
 const rows=$('#publicProductRows'),search=$('#publicProductSearch'),count=$('#publicProductCount');
 const renderChoices=()=>{
 const needle=search.value.trim().normalize('NFKC').toLowerCase();
 const matches=items.filter(i=>[i.name,i.sku,i.color,i.size].join(' ').normalize('NFKC').toLowerCase().includes(needle));
 count.textContent='已選 '+chosen.size+' / 100 款 · 顯示 '+Math.min(matches.length,100)+' / '+matches.length+' 款';
 rows.innerHTML=matches.slice(0,100).map(i=>'<label class="line pad"><input type="checkbox" data-public-product="'+esc(i.id)+'" '+(chosen.has(i.id)?'checked':'')+'>'+
 grow(esc(itemText(i))+'<br>'+sub(esc(i.sku)))+'<b>'+dollars(i.price)+'</b></label>').join('')||empty('找不到上架貨品。');
 };
 search.oninput=renderChoices;
 rows.onchange=e=>{const id=e.target.dataset.publicProduct;if(!id||!items.some(i=>i.id===id))return;
 if(e.target.checked){if(chosen.size>=100){e.target.checked=false;toast('最多選擇 100 款');return}chosen.add(id)}else chosen.delete(id);
 const total=count.textContent.split(' · ')[1];count.textContent='已選 '+chosen.size+' / 100 款 · '+total;
 };
 renderChoices();
}
async function catalogueRevoke(){
 check(catalogueAvailable(),'目前未開放貨品目錄');
 const owner=session,shopId=d.id,status=await cloud('/api/catalogue');if(owner!==session||shopId!==d.id)return;
 if(!status.published)return catalogueDesk();
 modal('撤回公開貨品目錄',sub('確認後，已發出的連結不再提供資料。內部貨品及訂單不受影響。')+submit('確認撤回')+btn('catalogueDesk','取消','wide ghost'),async()=>{
 check(owner===session&&shopId===d.id,'店舖已變更');
 await cloud('/api/catalogue','POST',{action:'revoke',revision:status.revision});
 if(owner!==session||shopId!==d.id)return;toast('已撤回公開貨品目錄');await catalogueDesk();
 });
}

async function dispatch(id,b){
let [a,k]=id.split(':'),i=d.items.find(x=>x.id===k),o=d.orders.find(x=>x.id===k),m=d.methods.find(x=>x.id===k)
check(allowed(id),'目前權限無法使用此功能')
if(a==='sidebarToggle'){sidebarCollapsed=!sidebarCollapsed;renderSidebar();$('[data-do="sidebarToggle"]')?.focus?.({preventScroll:true});return}
if(pendingMarker()&&['plus','minus','cartQty','clear','checkout','allocate','repeatBasket'].includes(a))throw pendingError();
if(a==='range'&&['7','14','30'].includes(k)){
 chartDays=Number(k);$('.cash-chart').outerHTML=cashChart();$('.ranges .active').focus({preventScroll:true});return
}
if(a==='reveal'){
 const field=b.dataset.passwordField?Array.from($$('dialog input')).find(el=>el.name===b.dataset.passwordField):$('dialog [name=pw],dialog [name=new_password]');
 if(!field)return;
 const show=field.type==='password';field.type=show?'text':'password';b.textContent=show?'隱藏':'顯示';
 b.setAttribute('aria-pressed',String(show));b.setAttribute('aria-label',b.textContent+(b.dataset.passwordLabel||'密碼'));return
}
if(a==='staffPassword'&&session?.staff)return staffPassword()
if(a==='staffNew'&&session?.managed)return staffNew()
if(a==='staffManage'&&session?.managed)return staffManage(k,b.dataset.role,b.dataset.paused==='true',b.dataset.name||k)
if(['staffPause','staffResume','staffRemove','staffReset'].includes(a)&&session?.managed)return staffAction(k,a.slice(5).toLowerCase())
if(a==='supportDesk')return supportDesk()
if(a==='supportCopy'&&session)return copy(supportSummary(),false)
if(a==='onboarding')return onboardingGuide()
if(a==='onboardingPractice')return onboardingPractice()
if(a==='demoGuide')return demoGuide()
if(a==='demoLastItem')return demoLastItem()
if(a==='demoRetry'&&isDemo()){await initDemo();return demoLastItem()}
if(a==='verifyGuide'&&session?.managed&&!isStaff())return showEmailVerification()
 if(a==='verifyPaste'&&session?.managed&&!isStaff())return verifyTokenDialog()
 if(a==='emailChange'&&session?.managed&&!isStaff())return emailChangeDialog()
if(a==='workspaces'&&session?.managed)return workspaces()
if(a==='switch'&&session?.managed)return switchShop(k)
if(a==='mfa'&&session?.managed)return mfaSettings()
if(a==='close'){if(isHttp()&&!session&&location.pathname!=='/demo'){location.href='/';return}return closeBox()}
if(a==='handoffBoard')return handoffBoard(k||'open')
if(a==='handoffOrder'&&o)return handoffOrder(o)
if(a==='catalogueDesk')return catalogueDesk()
if(a==='catalogueRevoke')return catalogueRevoke()
if(a==='followUpDesk')return followUpDesk()
if(a==='dueDesk')return dueDesk(k||'all')
if(a==='cashToday'&&['in','out','all'].includes(k))return todayCash(k)
if(a==='todayOrders')return todayOrders()
if(a==='dailySales')return dailySalesDialog()
if(a==='dailySalesCsv')return dailySalesExport(reportDateRange(k,k).from)
if(a==='reconcileDesk')return reconcileDesk()
if(a==='channelManagement')return channelManagement()
if(a==='editChannel')return editSalesChannel(k)
if(a==='archiveChannel')return confirmArchiveChannel(k)
if(a==='orderDocument')return orderDocument(o)
if(a==='compareMonths')return comparisonReport()
if(a==='annual')return yearReport()
if(a==='valuation')return valuationReport()
if(a==='printReport')return printReport()
if(a==='analyticsReport')return analyticsReport()
if(a==='analyticsExport')return analyticsExport()
if(a==='channelReport')return channelReport()
if(a==='channelExport')return exportSalesChannels()
if(a==='pickList'&&['all','shipping','pickup'].includes(k))return pickDesk(k)
if(a==='pickCsv'&&['all','shipping','pickup'].includes(k)){let x=pickingList(d,k);return download('Tallymint-pick-'+day()+'-'+k+'.csv',csv([['SKU','貨名','貨品規格','數量','訂單編號'],...x.rows.map(r=>[r.sku,r.name,specText(r),r.qty,r.orders.join('、')])]),'text/csv')}
if(a==='intelligence')return intelligence()
if(a==='publishOrder'&&session&&o){return modal('建立客戶專屬查單連結',sub('任何取得連結的人皆可查閱貨品、金額、訂單狀態及出貨運單號。連結30日有效；有效授權期間可撤銷。不會分享客人姓名、地址、電話、收款帳戶或成本。')+submit('確認分享'),async()=>{await update(n=>{let x=n.orders.find(v=>v.id===o.id);check(x&&x.customer!=='已刪除');x.portal={token:Array.from(random(32),b=>b.toString(16).padStart(2,'0')).join(''),expires:Date.now()+30*86400000}},'查單連結已建立');orderView(d.orders.find(v=>v.id===o.id))})}
if(a==='copyTracking'){check(o&&o.state==='sent'&&o.ship!=='自取'&&o.tracking,'此訂單未有可複製的運單號碼');return copy(o.tracking,false)}
if(a==='copyOrderNumber'&&o)return copy(orderNo(o),false)
if(a==='copyOrderLink'&&session&&o?.portal&&o.portal.expires>Date.now())return copy(location.origin+'/track#'+o.portal.token)
if(a==='revokeOrder'&&session&&o){return modal('撤銷查單連結',sub('撤銷後客戶不能再使用舊連結。')+submit('確認撤銷'),()=>update(n=>{delete n.orders.find(v=>v.id===o.id).portal},'查單連結已撤銷'))}
if(a==='forecastCsv'){let a=inventoryInsights(d);return download('Tallymint-reorder-'+day()+'.csv',csv([['SKU','近28日已收款銷量','樣本日數','可售','在途','預測7日','建議補貨','成本 HKD'],...a.map(x=>[d.items.find(i=>i.id===x.id).sku,x.sold,x.observed,x.available,x.inbound,x.forecast??'樣本不足',x.suggested,x.cost===null?'':x.cost/100])]),'text/csv')}
if(a==='login'||a==='register')return auth(a)
if(a==='forgot')return forgot()
if(a==='accountRecovery')return recoveryHelp()
if(a==='profile'&&session?.managed){const current=session,meta=await cloud('/api/auth/session');check(current===session&&meta.user===current.user&&current.role==='owner','店舖已切換或沒有權限');return displayNameEditor('ownerName','店舖帳戶資料','店主名稱',sub('店舖帳戶電郵：'+esc(meta.account_email||'未設定'))+sub('用於登入、電郵驗證及重設密碼。'))}
if(a==='verifyMigration'&&session&&!session.managed){await cloud('/api/auth/verify/request','POST',{force:true});return toast('請開啟驗證電郵，再返回店舖設定升級')}
if(a==='migrate'&&session&&!session.managed)return modal('升級帳戶資料',sub('請先完成電郵驗證及備份。升級後登入密碼不再加密店舖資料，其他裝置會登出。')+btn('verifyMigration','重新驗證電郵','small')+input('pw','目前密碼','','password','required autocomplete="current-password"')+submit('確認升級'),async f=>{let r=await cloud('/api/auth/migrate','POST',{password:f.pw,revision:session.revision});let key=await crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']);await enter(r.file,key,r.file.data,{revision:r.revision});toast('帳戶已升級')})
if(a==='out')return signout()
if(a==='emailPreferences'&&session?.managed&&session.role==='owner'){
 const owner=session,prefs=await cloud('/api/email/preferences')
 if(owner!==session)return
 return modal('電郵通知設定',emailChoices(prefs)+submit('儲存通知設定'),async f=>{
  if(owner!==session)return
  await cloud('/api/email/preferences','PUT',selectedEmails(f))
  if(owner===session){closeBox();toast('已儲存電郵通知設定')}
 })
}
if(a==='sessions'&&session){let result=await cloud('/api/auth/sessions');let list=result.sessions.map(s=>line(grow('<b>'+esc(s.device)+'</b>'+sub((s.created?'登入：'+new Date(s.created*1000).toLocaleString('zh-HK')+' · ':'')+'到期：'+new Date(s.expires*1000).toLocaleString('zh-HK')))+(s.current?pill('目前裝置'):btn('revokeSession:'+s.id,'登出','small warn')),'pad')).join('');return modal('登入裝置管理',sub('只顯示未過期的登入。裝置名稱由瀏覽器提供，僅供辨識；登出其他裝置不會清除對方已下載的檔案。')+list+(result.truncated?sub('只顯示最近 50 個登入；仍可登出全部其他裝置。'):'')+btn('revokeOtherSessions','登出所有其他裝置','wide warn'))}
if((a==='revokeSession'||a==='revokeOtherSessions')&&session){return modal('確認登出裝置',sub('將撤銷指定登入的伺服器 Session，目前裝置保持登入。')+submit('確認登出'),async()=>{await cloud('/api/auth/sessions/revoke','POST',a==='revokeSession'?{id:k}:{all_others:true});await dispatch('sessions');toast('已撤銷登入')})}
if(a==='verifyEmail'&&session){
 const owner=session,button=$('dialog [data-do=verifyEmail]'),status=$('#verifyStatus');
 if(button?.disabled||owner.verifyRetryAt>Date.now())return;
 if(button)button.disabled=true;
 if(status)status.textContent='正在要求驗證郵件…';
 let cooldown=0;
 try{
  const result=await cloud('/api/auth/verify/request','POST',{})
  if(session!==owner)return;
  if(result.verified){
   const ent=await cloud('/api/entitlement')
   if(session===owner&&ent.email_verified){applyEntitlement(ent);closeBox();render();toast('店舖電郵已驗證')}
  }else{
   const message=signupOptions.preview_mail?'已在本機產生新驗證連結':'驗證郵件已重新寄出';
   if(status?.isConnected)status.textContent=message;
   toast(message);cooldown=60;
  }
 }catch(err){
  if(session===owner&&status?.isConnected)status.textContent=err.message;
  if(err.status===429)cooldown=Math.max(1,Math.min(900,Number(err.data?.retry_after)||60));
  throw err;
 }finally{if(session===owner&&cooldown)verificationCooldown(owner,cooldown);else if(button?.isConnected)button.disabled=false}
}
if(a==='deleteAccount'&&session){return modal('永久刪除雲端店舖',sub('提交後，店舖及員工會即時失去存取權限，資料及商品圖片會按保存期限排程清除。加密備份一般保留 30 日；刪除帳戶資料會保留 90 日後不可逆清除。防止重複試用的電郵識別碼會從驗證日起保留 365 日。請先下載備份。')+input('pw','目前登入密碼','','password','required autocomplete="current-password"')+input('confirm','輸入 DELETE 確認','','text','required autocomplete="off"')+submit('永久刪除店舖'),async f=>{check(f.confirm==='DELETE','請輸入 DELETE 確認');let user=session.user;const deletion=await cloud('/api/account/delete','POST',{password:f.pw});await deleteLocalAccount(user);session=null;pro=null;d=demoShop();reset();auth();toast('已安排於 '+dt(deletion.purge_after*1000)+' HKT 起清除店舖資料')})}
if(a==='restore'){if(signupOptions.managed_accounts)return modal('資料匯入',sub('新版帳戶可以匯入商品 CSV。舊版店舖請登入原帳戶，在店舖設定使用安全升級功能。')+btn('import','匯入商品 CSV','wide'));return restore()}
if(a==='backup'&&session){
 const owner=session,save=async()=>{let latest=await cloud('/api/shop');if(session!==owner)return;check(latest.file.user===owner.user,'店舖已切換，請重新登入');download('TM-'+d.id+'-'+day()+'.json',JSON.stringify(latest.file),'application/json');closeBox()}
 if(owner.managed)return modal('匯出完整店舖資料',sub('未加密檔案包含客戶及收款資料，圖片只包含網址。請勿存放於共用裝置或傳送給未授權的人。')+submit('確認下載'),save)
 return save()
}
if(a==='pending'&&session){let file=await readPending(session.user);check(file,'沒有待處理的草稿');return download('TM-'+d.id+'-conflict-'+day()+'.json',JSON.stringify(file),'application/json')}
if(a==='recoverWrite'||a==='abandonWrite')return recoverIntent(a==='abandonWrite')
if(a==='refresh'&&session){check(!pendingMarker(),'請先核對上次提交');let latest=await cloud('/api/shop'),data=await openDocument(latest.file);d=data;session.iv=latest.file.iv;session.revision=latest.revision;noteSynced(latest.server_time,latest.revision);await cacheUser(latest.file,latest.revision);await clearPending(session.user);closeBox();render();return toast('已載入最新雲端資料')}
if(a==='imageUsage'&&session){let owner=session;let x=await cloud('/api/images/usage');if(session!==owner)return;let mib=n=>(n/1048576).toFixed(2);let pct=Math.min(100,Math.round(100*x.used_bytes/x.limit_bytes));return modal('雲端圖片用量','<p>已使用 <b>'+mib(x.used_bytes)+' / '+mib(x.limit_bytes)+' MiB</b>（'+pct+'%）</p><progress aria-label="圖片容量使用比例" value="'+pct+'" max="100" style="width:100%"></progress>'+sub('圖片數量 '+x.objects+' / '+x.limit_objects)+sub('相同圖片只計一次。已儲存的圖片即使超出新方案額度仍可查閱；新增圖片需有足夠容量。圖片用量獨立於店舖資料容量。')+btn('billing','查看授權及續期','wide ghost'))}
if(a==='newBilling'&&session){
 const owner=session,x=await cloud('/api/commercial/account');
 if(session!==owner)return;
 const pol=x.policy,plans=pol.plans||{},keys=Object.keys(plans).filter(k=>k!=='trial');
 if(!pol.pricing_approved)return modal('付款／續期',sub('暫停提供新報價及付款要求。你仍可查閱以往嘅付款紀錄。')+btn('billingRequests','查看付款記錄','wide')+btn('billing','返回訂閱','ghost wide'));

 const enabled=Object.entries(pol.payment_methods||{}).filter(([,m])=>m&&m.enabled&&((String(m.ref||'')).trim()||(String(m.qr||'')).trim()));
 const methodEntries=enabled;
 const planOptions=keys.map(k=>{const p=plans[k]||{},price=p.contact_sales?'聯絡銷售':dollars(p.price_minor||0);return '<option value="'+esc(k)+'">'+esc(p.name||k.toUpperCase())+' · '+price+' / '+pol.billing_period_days+' 日'+(p.products===null||p.products===undefined?' · 貨品不限':' · '+p.products+' 貨品')+'</option>'}).join('');
 const methodSelect=methodEntries.length?'<label>付款方式<select name="method">'+methodEntries.map(([key,m])=>'<option value="'+esc(key)+'">'+esc((m&&m.label)||key)+'</option>').join('')+'</select></label>':'<p class="info" role="status">收款方式尚未由管理員設定，暫未能提交付款。請聯絡 Tallymint 管理員。</p>';
 const initialKey=keys.find(k=>plans[k]&&!plans[k].contact_sales)||keys[0]||'pro';
 let quoteTimer=0,quoteVersion=0;
 modal('付款／續期','<label>選擇方案<select name="plan">'+planOptions+'</select></label>'+methodSelect+'<p id="ultraContact" class="info" hidden>Ultra 方案不設自助付款，請<a href="mailto:info@tallymint.store">電郵聯絡銷售</a>。</p>'+input('code','優惠碼（選填）','','text','maxlength="40" autocomplete="off" autocapitalize="characters"')+'<button type="button" id="couponClear" class="small">移除優惠碼</button>'+'<p id="couponQuote" class="muted" role="status"></p>'+submit('前往付款'),async f=>{
  const created=await cloud('/api/billing/requests','POST',{plan:f.plan,code:(f.code||'').trim(),method:f.method})
  if(session!==owner)return;
  return billingPaymentPage(created.request,pol)
 })
 const planSelect=document.querySelector('dialog [name=plan]'),codeInput=document.querySelector('dialog [name=code]'),msg=document.getElementById('couponQuote'),submitBtn=document.querySelector('dialog button[type=submit]')
 if(planSelect)planSelect.value=initialKey;
 const selected=()=>{const key=planSelect?planSelect.value:initialKey;const p=plans[key]||{};return {key,p}}
 const summary=()=>{const {p}=selected();return p.contact_sales?'Ultra 方案請聯絡銷售人員開通，不設自助付款。':'應付 '+dollars(p.price_minor||0)+' · '+pol.billing_period_days+' 日'+(p.products===null||p.products===undefined?' · 貨品不限':' · '+p.products+' 個貨品名額')}
 const sync=()=>{const {p}=selected(),contact=!!p.contact_sales;const ultra=document.getElementById('ultraContact');if(ultra)ultra.hidden=!contact;if(submitBtn)submitBtn.disabled=contact||!methodEntries.length;if(msg)msg.textContent='目前：'+summary()}
 if(planSelect)planSelect.addEventListener('change',()=>{quoteVersion++;clearTimeout(quoteTimer);if(codeInput)codeInput.value='';sync()})
 const clearBtn=document.getElementById('couponClear')
 if(clearBtn&&codeInput&&msg)clearBtn.onclick=()=>{codeInput.value='';quoteVersion++;clearTimeout(quoteTimer);msg.textContent='目前：'+summary();codeInput.focus()}
 sync()
 if(codeInput&&msg){codeInput.addEventListener('input',()=>{
  clearTimeout(quoteTimer);
  const code=codeInput.value.trim(),attempt=++quoteVersion,{key,p}=selected(),contact=!!p.contact_sales;
  msg.textContent=!code?summary():contact?'此方案不設自助付款。':'正在核對優惠碼…';
  if(!code||contact)return;
  const current=()=>attempt===quoteVersion&&codeInput.isConnected&&session===owner;
  quoteTimer=setTimeout(async()=>{
   try{const {quote}=await cloud('/api/commercial/coupon/quote','POST',{code,plan:key});if(current())msg.textContent='減免 '+dollars(quote.discount_minor)+' · 應付 '+dollars(quote.payable_minor)+' · 有效至 '+dt(quote.valid_until*1000)+' HKT · 之後正常價 '+dollars(quote.normal_price_minor)+' · 可用次數 '+(quote.remaining_total??'—')+(quote.remaining_shop!==undefined?'（本店剩 '+quote.remaining_shop+'）':'')}
   catch(e){if(current())msg.textContent=(e.status===400||e.status===409?'優惠碼未能套用。可以清除優惠碼後按正常價繼續。 ':'暫時未能核對優惠碼，請再試。 ')+summary()}
  },350)
 })}
 return
}
 if(a==='billingRequests'&&session){
  const x=await cloud('/api/billing/requests')
  const rows=(x.requests||[]).map(r=>panel(line(grow('<b>'+esc(r.plan.toUpperCase())+' · '+esc(billingStatusText(r.status))+' · '+dollars(r.payable_minor)+'</b><br>'+sub(dt(r.created*1000)+' · '+(r.coupon_code?'優惠碼 '+esc(r.coupon_code)+' · ':'')+(r.reject_reason?'拒絕原因：'+esc(r.reject_reason):r.receipt_no?'收據 '+esc(r.receipt_no):'報價有效至 '+dt(r.quoted_until*1000))))+pill(billingStatusText(r.status)))+(r.status==='awaiting_payment'?btn('uploadProof:'+r.request_id,'前往付款／上載證明','small primary'):r.status==='submitted'||r.status==='reviewing'?btn('uploadProof:'+r.request_id,'查看付款詳情','small'):r.status==='rejected'?btn('uploadProof:'+r.request_id,'查看拒絕原因','small'):'')+(r.receipt_no?btn('viewReceipt:'+r.request_id,'查看收據','small'):''),'stack')).join('')
  return modal('我的付款記錄',(rows||sub('未有付款記錄。'))+sub('訂閱付款與商戶買家訂單款項完全分開。')+btn('newBilling','申請月費付款','primary wide')+btn('billing','返回訂閱','ghost wide'))
 }
 if(a==='uploadProof'&&session){
  const [x,list]=await Promise.all([cloud('/api/billing/requests/'+k),cloud('/api/billing/requests')])
  return billingPaymentPage(x.request,list.policy)
 }
 if(a==='cancelBilling'&&session){await cloud('/api/billing/requests/cancel','POST',{request_id:k});toast('已取消付款要求');return dispatch('billingRequests')}
 if(a==='viewReceipt'&&session){
  const x=await cloud('/api/billing/requests/'+k),r=x.request.receipt
  check(r,'未有收據')
  return modal('付款收據',panel(line(grow('<b>'+esc(r.receipt_no)+'</b><br>'+sub(dt(r.created*1000)+' HKT'))+pill('已批准')),'stack')+line('方案 '+esc(r.plan.toUpperCase()))+line('原價 HK$'+(r.original_minor/100))+line('優惠 -HK$'+(r.discount_minor/100))+line('實收 <b>HK$'+(r.amount_minor/100)+'</b>')+line('方式 '+esc(r.method)+' · 參考 '+esc(r.verified_reference))+line('授權期 '+r.period_days+' 日 · 至 '+dt(r.grant_until*1000)+' HKT')+((x.request.adjustments||[]).map(a=>line((a.kind==='refund'?'退款':'調整')+' HK$'+(Math.abs(a.amount_minor)/100)+' · '+esc(a.reason)+' · '+dt(a.created*1000)+' HKT')).join(''))+sub('此收據由已批准付款產生，不可重複開通；退款及調整以獨立追加紀錄保存，不改寫原收據。')+btn('billingRequests','返回付款記錄','ghost wide'))
 }
 if(a==='couponQuote'&&session){
  const account=await cloud('/api/commercial/account'),plans=account.policy?.plans||{},priced=Object.keys(plans).filter(k=>!plans[k].contact_sales&&plans[k].price_minor>0)
  if(!account.policy?.pricing_approved)return modal('套用優惠碼查價',sub('暫停提供新報價。')+btn('billing','返回訂閱','ghost wide'));

  return modal('套用優惠碼查價',input('code','優惠碼','','text','required maxlength="40" autocomplete="off" autocapitalize="characters"')+'<label>方案<select name="plan">'+priced.map(k=>'<option value="'+esc(k)+'">'+esc(plans[k].name||k.toUpperCase())+' · '+dollars(plans[k].price_minor)+'</option>').join('')+'</select></label>'+sub('優惠碼只改變 Tallymint 訂閱應付價格，不會自動開通服務；實際付款仍須人工核對。')+submit('計算優惠價')+btn('billing','返回訂閱','ghost wide'),async f=>{
   const r=await cloud('/api/commercial/coupon/quote','POST',{code:f.code.trim(),plan:f.plan}),q=r.quote
   modal('優惠報價',panel(line(grow('<b>'+esc(q.name)+'</b><br>'+sub('優惠碼 '+esc(q.code)))+dollars(q.payable_minor)),'stack')+line('原價 '+dollars(q.original_minor))+line('優惠減免 '+dollars(q.discount_minor))+line('應付 <b>'+dollars(q.payable_minor)+'</b>')+sub('優惠有效至 '+dt(q.valid_until*1000)+' HKT；優惠期後正常價 '+dollars(q.normal_price_minor)+'；本店餘額 '+q.remaining_shop+' 次。')+(r.pricing_approved?'':'<p class="info">目前為測試價，尚未開放正式付款。</p>')+sub('此報價只供核對，未扣減名額、未開通服務。')+btn('billing','返回訂閱','ghost wide'))
  })
 }
 if(a==='redeemCode'&&session){
  return modal('輸入兌換碼',input('code','兌換碼','','text','required maxlength="100" autocomplete="off" autocapitalize="characters" placeholder="TMRD-… 或 TM-…"')+sub('輸入服務兌換碼或一次性授權碼。服務兌換碼會先顯示權益再確認；授權碼會直接開通訂閱。兌換碼不是折扣碼／優惠碼，唔會改訂閱應付價；折扣請用「輸入優惠碼查價」。')+submit('下一步')+btn('billing','返回訂閱','ghost wide'),async f=>{
   const code=f.code.trim()
   if(!code)throw Error('請輸入兌換碼')
   if(/^TMRD-/i.test(code)){
    const r=await cloud('/api/commercial/redemption/preview','POST',{code}),v=r.preview,desc=v.benefit_type==='plan_days'?('方案 '+v.plan.toUpperCase()+' '+v.duration_days+' 日'):('服務 '+v.service_key+' × '+v.units)
    return modal('確認兌換',panel(line(grow('<b>'+esc(desc)+'</b><br>'+sub('兌換碼結尾 '+esc(v.hint)))+pill(v.benefit_type==='plan_days'?'方案權益':'服務權益')),'stack')+(v.benefit_type==='plan_days'?sub('目前 '+esc(v.current_plan)+' 至 '+dt(v.current_until*1000)+' HKT；兌換後至 '+dt(v.new_until*1000)+' HKT。'):sub('此為服務權益，不更改現有訂閱到期日。'))+sub('確認後即時核銷，重試不會重複授予。')+submit('確認兌換')+btn('billing','返回訂閱','ghost wide'),async g=>{
     const done=await cloud('/api/commercial/redemption/redeem','POST',{code,operation_id:newOpId()});applyEntitlement(done.entitlement);closeBox();render();toast('已兌換 '+(done.result.benefit_type==='plan_days'?'方案日數':'服務權益'));return dispatch('commercialAccount')
    })
   }
   const done=await cloud('/api/licenses/redeem','POST',{code});applyEntitlement(done.entitlement);closeBox();render();toast('兌換碼已開通訂閱');return dispatch('commercialAccount')
  })
 }
 if(a==='commercialAccount'&&session){
  const x=await cloud('/api/commercial/account'),rows=(x.grants||[]).map(g=>line(grow('<b>'+esc(g.source_type==='redemption'?'服務兌換':g.source_type)+' · '+esc(g.plan||g.benefit)+'</b><br>'+sub(dt(g.created*1000)+' · '+(g.units?('已用 '+g.used_units+' / '+g.units):('至 '+dt((g.effective_end||g.created)*1000)))))+pill(g.state))).join('')
  return modal('我的兌換及權益',(rows||sub('未有兌換或權益紀錄。'))+sub('目前方案：'+esc(x.entitlement.plan)+'，到期 '+dt(x.entitlement.until)+' HKT')+btn('billing','返回訂閱','ghost wide'))
 }
 if(a==='billing'&&session){let ent=await cloud('/api/entitlement');applyEntitlement(ent);return modal('訂閱與付款',pill(ent.active?ent.plan.toUpperCase()+' · '+dt(ent.until)+' 到期':'授權已到期 · 只讀')+sub('貨品款式 '+d.items.length+' / '+(ent.limits?.items===-1?'不限':ent.limits?.items||30)+'　累計開單 '+d.serial+' / '+(ent.limits?.orders===-1?'不限':ent.limits?.orders||30))+btn('newBilling','付款／續期','primary wide')+btn('redeemCode','輸入兌換碼','wide')+btn('billingRequests','付款記錄','wide')+btn('commercialAccount','我的兌換及權益','wide'))}
if(a==='copyAccount'&&session)return copy(session.user)
if(a==='reloadLicense'&&session){applyEntitlement(await cloud('/api/entitlement'));closeBox();render();return toast('授權已重新整理')}
if(a==='shopResetPassword'&&session?.managed){const current=session;check(current.role==='owner','只有店主可重設店舖密碼');const meta=await cloud('/api/auth/session');check(current===session&&meta.user===current.user&&meta.account_email&&meta.email_verified,'請先確認店舖帳戶電郵');return forgot(meta.account_email)}
if(a==='password'&&session&&session.managed)return modal('更改店舖密碼',input('current','目前密碼','','password','required autocomplete="current-password"')+input('next','新密碼','','password','required minlength="10" maxlength="200" autocomplete="new-password"')+input('again','確認新密碼','','password','required minlength="10" maxlength="200" autocomplete="new-password"')+submit('確認更改'),async f=>{check(f.next===f.again&&f.next.length>=10,'請輸入一致的新密碼');await cloud('/api/auth/password/change','POST',{current_password:f.current,new_password:f.next});closeBox();toast('密碼已更新，其他裝置已登出')})
if(a==='password'&&session){return modal('更改店舖密碼',input('current','目前密碼','','password','required autocomplete="current-password"')+input('next','新密碼 · 最少 10 個字元','','password','required minlength="10" maxlength="200" autocomplete="new-password"')+input('again','再次輸入新密碼','','password','required minlength="10" maxlength="200" autocomplete="new-password"')+sub('更改後會保留目前裝置登入，並登出其他所有裝置。請更新密碼管理器及加密備份。')+submit('確認更改'),async f=>{check(f.next.length>=10&&f.next===f.again,'新密碼至少 10 個字元，並須輸入一致');let salt=b64(random(16)),key=await keyFor(f.next,salt),file=await seal(d,key,salt,session.user),saved=await cloud('/api/auth/password/change','POST',{current_password:f.current,new_password:f.next,file,revision:session.revision});session.key=key;session.salt=salt;session.iv=file.iv;session.revision=saved.revision;await cacheUser(file,saved.revision);closeBox();render();toast('密碼已更新，其他裝置已登出')})}
if(a==='buy'&&session){let r=await cloud('/api/billing/checkout','POST',{plan:k});location.href=r.url;return}
if(a==='portal'&&session){let r=await cloud('/api/billing/portal','POST',{});location.href=r.url;return}
if(a==='leaveDemo'){location.href='/';return}
if(a==='reset'&&!session){
 if(!isDemo()||location.protocol==='file:'){d=demoShop();return reset()}
 check(!busy,'處理中，請稍候');busy=true
 try{const x=await cloud('/api/demo/session/reset','POST',{});d=x.data;if(!Array.isArray(d.pre))d.pre=[];if(!Array.isArray(d.moves))d.moves=[];demoMeta={...(demoMeta||{}),revision:x.revision,expires:x.expires};reset();toast('示範資料已重設')}
 finally{busy=false}
 return
}
if(a==='rename')return displayNameEditor('name','店舖名稱','店名',sub('只會更改顯示名稱，原有店舖網址及交易紀錄不變。'))
if(a==='activate'&&session)return modal('兌換店舖授權碼',input('token','管理員提供的授權碼','','text','required maxlength="100" autocomplete="off"')+sub('授權碼只能使用一次，並限於指定店舖。成功後所有裝置會共用新的授權。')+submit('確認開通'),async f=>{let r=await cloud('/api/licenses/redeem','POST',{code:f.token.trim()});applyEntitlement(r.entitlement);closeBox();render();toast('店舖授權已開通')})
if(a==='copyid')return copy(d.id)
if(a==='dateRange')return dateRangeDialog()
if(a==='monthOnly'){reportRange=null;render();return}
 if(a==='monthNow'){period=day().slice(0,7);reportRange=null;render();return}
 if(a==='monthPrev'){period=shiftMonth(period||day().slice(0,7),-1);reportRange=null;render();return}
if(a==='bulkDispatch')return bulkDispatch()
if(a==='stockCount'||a==='receiveStock')return countDialog(a==='receiveStock')
if(a==='discardCount')return modal('放棄盤點草稿',sub('不會更改現貨。')+submit('確認放棄'),()=>update(n=>{delete n.stockCount},'已放棄草稿',true,false))
if(a==='groupFilter'){
 groupFilters=groupFilters.includes(k)?groupFilters.filter(id=>id!==k):[...groupFilters,k];
 render();const panel=$('.catalogue-tools details');if(panel)panel.open=true;return
}
if(a==='movementLog')return movementLog(i)
if(a==='groupManager')return groupManager()
if(a==='newGroup')return editGroup(k)
if(a==='editGroup'||a==='retireGroup'){
 const entry=d.catalogGroups.find(g=>g.id===k);
 if(a==='editGroup')return editGroup(entry.type,entry);
 return modal('封存'+groupTypes[entry.type],sub(esc(entry.name)+' · 已連結的貨品會保留紀錄。')+submit('確認封存'),()=>update(n=>{
  const current=n.catalogGroups.find(g=>g.id===k);check(mergeEqual(current,entry),'資料已更新');current.archived=true;
  groupFilters=groupFilters.filter(id=>id!==k);
 },'已封存',true,false))
}
if(a==='suppliersCsv')return download('suppliers-'+day()+'.csv',csv([['識別碼','供應商','聯絡','狀態','SKU'],...(d.catalogGroups||[]).filter(g=>g.type==='supplier').map(g=>[g.id,g.name,g.contact,g.archived?'封存':'使用中',d.items.filter(i=>i.groupIds?.includes(g.id)).map(i=>i.sku).join('、')])]),'text/csv')
if(a==='bulkPrices')return bulkPrices()
if(a==='bulkListing')return bulkListing()
if(a==='customerImport')return customerImport()
if(a==='customerExport'){
 check(session?.role==='owner'&&session.managed,'只有店主可匯出客戶資料');
 const owner=session;
 return modal('匯出客戶資料',sub('預設只匯出客戶編號、名稱及狀態。CSV 沒有加密，請限制分享。')+
  '<label><input type="checkbox" name="contact"> 加入 IG、電話及電郵</label>'+submit('確認下載'),async f=>{
   check(owner===session&&session.role==='owner','店舖或權限已變更');
   const {rows}=await cloud('/api/customers/export','POST',{contact:!!f.contact});
   check(owner===session,'店舖已變更');
   download('customers-'+day()+'.csv',csv(rows),'text/csv');closeBox();
  });
}
if(a==='import')return importItems()
if(a.endsWith('csv')||a==='template')return csvOut(a)
if(a==='method'){if(!session)return modal('示範收款方式','為保護私隱，示範區不接受真實收款資料。'+btn('register','建立店舖','primary')+btn('login','登入'));return method(m)}
if(a==='delmethod'){check(!d.orders.some(o=>['hold','unpaid'].includes(o.state)&&o.method===m.type+' · '+m.label),'仍有待收款單使用此帳戶');return modal('刪除收款資料','舊帳簿仍會保留收款方式名稱。'+submit('確認刪除'),()=>update(n=>n.methods=n.methods.filter(x=>x.id!==k)))}
if(a==='manual')return manual()
if(a==='pre')return modal('到貨候補',row(thumb(i)+grow(esc(itemText(i))))+input('customer','客人稱呼或帳號')+input('qty','數量',1,'number','required min="1" max="9999"')+input('batch','批次或預計到貨日')+sub('候補未佔用現貨。到貨後可轉為 24 小時自取留貨單，按當時售價計。')+submit('登記候補'),f=>update(n=>n.pre.push({id:uid(),item:i.id,customer:clean(f.customer),qty:integer(f.qty,1,9999),batch:clean(f.batch)})))
if(a==='batchDesk')return preorderWorkbench();
if(a==='batchNew')return batchNew();
if(a==='batchView')return batchView(k);
if(a==='batchOrder')return batchOrder(k);
if(['batchReceive','batchAllocate','batchDelay','batchComplete'].includes(a))return batchMutation(a,k);
if(a==='prelist')return modal('到貨候補',sub('先在貨品頁更新實際入庫數，再按批次分配給客人。')+(d.pre.map(p=>{let t=d.items.find(v=>v.id===p.item);return panel(row(thumb(t)+grow(esc(itemText(t)+' × '+p.qty)))+esc(p.customer+' · '+p.batch)+sub('可售 '+free(d,t)) +row(btn('allocate:'+p.id,'轉自取留貨','primary small',free(d,t)<p.qty?'disabled':'')+btn('drop:'+p.id,'移除','small')),'stack')}).join('')||empty('點選貨品相片，再選「登記到貨候補」。')))
if(a==='drop')return modal('移除候補紀錄',submit('確認移除'),()=>update(n=>n.pre=n.pre.filter(p=>p.id!==k)))
if(a==='allocate'){check(!Object.keys(cart).length,'請先處理本張訂單');let x=await createOrder(n=>{let order=allocate(n,k,pro);n.pre=n.pre.filter(p=>p.id!==k);return order});orderView(x);return}
if(a==='more')return modal('更多店務功能',[1,7,6,2,3,4].map(j=>btn('tab:'+j,icon(['box','orders','cash','chart','gear','shop','settings','van'][j])+labels[j],'wide',tab===j?'aria-current="page"':'')).join(''))
if(a==='crmEdit')return crmDialog(k);
if(a==='crmFromOrder')return crmDialog(null,k);
if(a==='clearCustomer')return clearCustomerDialog(k);
 if(a==='crmArchive')return customerArchiveDialog(k,true);
 if(a==='crmRestore')return customerArchiveDialog(k,false);
if(a==='crmDetail')return crmDetail(k);
if(a==='crmHistory'){crmDetail(k,Number(b?.dataset.page)||1);$('#crmOrderHistory')?.focus();return}
if(a==='crmOrder'){
 check(crmVisible()&&session?.role!=='viewer','目前權限無法查看客戶紀錄');
 const key=b?.dataset.customer,group=crmGroups(d).find(g=>g.key===key);
 check(o&&group?.orders.some(row=>row.id===o.id),'找不到相關訂單，請返回客戶紀錄核對');
 return orderView(o,false,{key,page:Math.max(1,Math.min(Math.ceil(group.orders.length/25),Number(b.dataset.page)||1))});
}
if(a==='crmShippingCopy')return crmShippingCopy(k);
if(a==='customer'){let order=d.orders.find(x=>x.id===k),g=order&&customerSummary(d).find(x=>x.key===order.customer.trim().toLowerCase());if(g)return modal(g.name,sub('按稱呼或帳號分組，並不代表同一人。請核對原單。')+sub('此組已收款未退款訂單合計 '+dollars(g.received))+g.orders.map(o=>line(grow('<b>'+esc(orderNo(o))+'</b><br>'+sub(day(o.at)+' · '+orderStatus(o)))+dollars(o.total)+btn('order:'+o.id,'詳情','small'),'pad')).join(''))}
if(a==='shipfilter'){const entering=tab!==7;closeBox();if(entering)shippingQuery='';shippingFilter=k;tab=7;render();if(entering){window.scrollTo(0,0);$('main').focus?.({preventScroll:true})}else $('[data-do="shipfilter:'+k+'"].small')?.focus();return}
if(a==='tab'){if(!Number.isInteger(+k)||+k<0||+k>8)return;closeBox();if(+k===0&&['archived','active'].includes(filter))filter='all';if(+k===8&&tab!==8)stockView='list';if(+k===0&&tab===8)stockView='grid';pageScroll[tab]=window.scrollY||0;tab=+k;render();window.scrollTo(0,pageScroll[tab]||0);$('main').focus?.({preventScroll:true});return}
if(a==='orderReset'){orderQuery=ordersFrom=ordersUntil='';orderPage=1;stage='all';render();$('#orderFind').focus?.();return}
if(a==='orderPage'&&tab===1&&/^[1-9][0-9]*$/.test(k)){orderPage=Number(k);showOrders(orderQuery);$('#orders button')?.focus();return}
if(a==='stage'){const entering=tab!==1;closeBox();if(entering)orderQuery=ordersFrom=ordersUntil='';orderPage=1;stage=k;tab=1;render();if(entering){window.scrollTo(0,0);$('main').focus?.({preventScroll:true})}else $('[data-do="stage:'+k+'"].active')?.focus();return}
if(a==='filter'){const entering=tab!==0&&tab!==8;filter=k;if(entering){q='';tab=session?.role==='viewer'?0:8;}render();if(entering)window.scrollTo(0,0);$('[data-do="filter:'+k+'"].small')?.focus()}
if(a==='stockReset'){groupFilters=[];q='';filter='all';render();$('#find').focus?.();return}
if(a==='stockView'&&(k==='list'||k==='grid')){stockView=k;render();$('[data-do="stockView:'+k+'"]').focus()}
if(a==='copyProduct')return edit(copyProduct(i),true,true)
if(a==='variantGrid')return gridDialog(i)
if(a==='new'||a==='edit'||a==='variant')return edit(i,a==='variant')
if(a==='scan')return scan()
if(a==='camera')return camera()
if(a==='photo')return photoDialog(i,Number(b?.dataset?.index)||0)
 if(a==='choose'||a==='detail'){if(!i)return toast('找不到這件貨品');selected[i.name]=i.id;if(a==='detail'){b?.focus?.({preventScroll:true});return detail(i)}if(tab===0||tab===8)showTiles();return}
if(a==='plus'||a==='minus'||a==='clear'){
let box=$('dialog').open&&$('dialog h2').textContent==='本張訂單',sy=scrollY
if(a==='clear'){cart={};checkoutDraft={}}
else{let qty=(cart[k]||0)+(a==='plus'?1:-1);if(a==='plus')check(i&&!i.archived&&qty<=Math.min(free(d,i),9999),'貨品已下架或庫存不足');if(qty>0)cart[k]=qty;else delete cart[k]}
if(!Object.keys(cart).length)checkoutDraft={};
if(box)modal('本張訂單',basket());else closeBox();render();scrollTo(0,sy);if(a==='plus'&&!box)toast(itemText(i)+' 已加入');stashCheckoutDraft();return}
if(a==='cartQty'&&i&&cart[k])return editCartQuantity(i)
if(a==='basket')return modal('本張訂單',basket())
if(a==='checkout')return checkout(k==='direct'?'direct':'hold')
if(a==='reversePayment')return reverseDialog(k)
if(a==='memo')return memoDialog(o)
if(a==='batchTags')return batchTagsDialog()
if(a==='repeatBasket')return repeatDialog(o)
if(a==='extendHold')return extendHoldDialog(o)
if(a==='cancelLines')return cancelLinesDialog(o)
if(a==='amendOrder')return amendOrderDialog(o)
if(a==='correctAddress')return correctAddressDialog(o)
if(a==='order'){b?.focus?.({preventScroll:true});crmReturn=null;return orderView(o)}
if(a==='dm')return dm(o)
if(a==='editOrderTemplate')return editOrderTemplate(o)
if(a==='return')return returnDialog(o)
if(['convert','pay','cancel','refund','send','erase'].includes(a))return action(o,a)}
document.addEventListener('click',async e=>{let b=e.target.closest('[data-do]');if(!b||b.disabled||busy||submittingForm?.isConnected)return
try{if(!['close','out','workspaces','switch'].includes(b.dataset.do.split(':')[0])&& !session?.managed&&!pendingMarker()&&session?.role!=='viewer'&&session?.entitlement?.active&&session.entitlement.email_verified!==false&&d.orders.some(o=>o.state==='hold'&&o.until<=Date.now()))await update(()=>{},'已解除逾期留貨',false);await dispatch(b.dataset.do,b)}catch(err){fail(err)}})
$('dialog').onclose=()=>{if(!$('dialog').open)closeBox()};$('dialog').oncancel=e=>{e.preventDefault();if(busy||submittingForm?.isConnected)return;if(isHttp()&&!session&&location.pathname!=='/demo'){location.href='/';return}closeBox()}
function activity(){clearTimeout(timer);if(session)timer=setTimeout(signout,900000)}
for(let t of ['keydown','pointerdown','input'])document.addEventListener(t,activity)
setInterval(async()=>{if(busy||navigator.onLine===false)return;const uncertain=pendingMarker();if(uncertain&&!isStaff())return;try{if(!uncertain&&!session?.managed&&!isStaff()&&session?.entitlement?.active&&session.entitlement.email_verified!==false&&d.orders.some(o=>o.state==='hold'&&o.until<=Date.now()))await update(()=>{},'已解除逾期留貨',false)
if(session&&(!$('dialog').open&&!Object.keys(cart).length||isStaff()||session.managed&&d.orders.some(o=>o.state==='hold'&&knownHoldDeadline(o)&&o.until<=shopClockNow(session)))){
 const current=session
 let latest,ent
 try{
  ent=await cloud('/api/entitlement')
  if(current!==session||busy)return
  latest=await cloud('/api/shop')
  if(current!==session||busy)return
  check(latest.file.user===current.user,'登入店舖已改變，請重新登入');if(current===session){var recovered=current.syncFailed||!current.shopClock;noteSynced(latest.server_time,latest.revision)}
 }catch(e){
  if(current!==session||busy)return
  if(isStaff()&&[401,403,404].includes(e.status)){
   memoryPending.clear()
   session=null;pro=null;d=demoShop();reset();auth();toast('登入或店舖權限已失效，請重新登入')
   await clearImageCache(current.user)
   return
  }
  current.syncFailed=true;const syncEl=$('#syncState');if(syncEl)syncEl.textContent=syncStatusText();
  if(tab===5&&!$('dialog').open&&!Object.keys(cart).length)render();
  throw e
 }
 const roleChanged=isStaff()&&latest.role!==session.role
 if(roleChanged){
  check(['viewer','editor'].includes(latest.role),'無法確認店舖權限')
  const remote=await openDocument(latest.file)
  if(current!==session||busy)return
  memoryPending.delete(session.user)
  d=remote;session.role=latest.role;session.revision=latest.revision;session.iv=latest.file.iv
  closeBox();writeIntent=null;cart={};checkoutDraft={};stashCheckoutDraft();orderQuery=customerQuery=q=shippingQuery='';tab=latest.role==='viewer'?0:5;render();toast('店舖權限已變更')
 }
 if(uncertain)return;
 if($('dialog').open||Object.keys(cart).length){
  // Keep checkout form intact; authoritative server state is rechecked on PUT.
  return
 }
 const changed=!mergeEqual(ent,session.entitlement)
 applyEntitlement(ent)
 if(changed||recovered||tab===5&&lastFollowUpTimeKey!==followUpTimeKey(d,shopClockNow(session)))render()
 if(latest.revision>session.revision){
  const remote=await openDocument(latest.file)
  if(current!==session||busy)return
  d=remote;session.revision=latest.revision;session.iv=latest.file.iv;await cacheUser(latest.file,latest.revision)
  render();toast('已同步其他裝置的最新更新')
 }
}
if(pro&&pro.until<=Date.now()){pro=null;render()}}catch(e){fail(e)}},30000)
if(location.protocol!=='file:'&&'serviceWorker'in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>toast('離線快取未啟用'))
document.addEventListener('error',e=>{const el=e.target;if(el?.tagName==='IMG'&&el.dataset?.fallback){el.hidden=true;const box=el.closest?.('.hero,.thumb,.photo');if(box)box.classList.add('img-broken')}},true)
if(typeof MutationObserver!=='undefined'){const imageObserver=new MutationObserver(records=>{for(let m of records)for(let n of m.addedNodes)if(n.nodeType===1)hydrateImages(n)});imageObserver.observe(document.body,{childList:true,subtree:true})}
function updateConnectivity(online){if(session){session.offline=!online;session.syncFailed=true;}render();toast(online?'已重新連線。請先核對未確認提交，系統會重新同步。':'已離線。現時不接受交易修改；重新連線後再核對原提交。')}
if(typeof window!=='undefined'&&typeof window.addEventListener==='function'){window.addEventListener('online',()=>updateConnectivity(true));window.addEventListener('offline',()=>updateConnectivity(false))}
render()
function invalidVerifyLink(message){
 modal('未能驗證電郵',sub(esc(message))+sub('請登入帳戶，按「重新寄出驗證郵件」取得新連結。')+
  btn('login','返回登入','primary wide'))
}
let hostedNavigation=0
async function startHostedApp(initial=false){
 const hash=new URLSearchParams(location.hash.slice(1))
 const query=new URLSearchParams(location.search)
 const mode=location.hash
 const verify=hash.get('verify')??query.get('verify')
 const resetToken=hash.get('reset')
 const authRoute=['#login','#register'].includes(mode),reserveRoute=location.pathname==='/demo'&&mode==='#reserve'
 if(!initial&&verify===null&&resetToken===null&&!authRoute&&!reserveRoute)return
 const navigation=++hostedNavigation
 if(verify!==null||resetToken!==null)history.replaceState(null,'',location.pathname)
 try{signupOptions=await cloud('/api/signup/options')}
 catch(error){
  if(navigation!==hostedNavigation)return
  if(mode==='#register'){
   modal('暫時未能開啟註冊',sub('請檢查網絡連線，然後重新載入此頁。')+btn('login','返回登入','ghost wide'))
   return
  }
 }
 if(navigation!==hostedNavigation)return
 if(verify!==null){
  if(!verify){invalidVerifyLink('驗證連結不完整。');return}
  try{
   const result=await cloud('/api/auth/verify/confirm','POST',{token:verify})
   if(navigation!==hostedNavigation)return
   if(session){
    const owner=session,ent=await cloud('/api/entitlement')
    if(navigation!==hostedNavigation||owner!==session)return
    applyEntitlement(ent)
    if(ent.email_verified){closeBox();render()}
   }else auth('login')
   toast(result.trial_used?'電郵已驗證，此信箱已使用免費試用。請聯絡管理員開通付費方案。':result.email_changed?'登入電郵已更新':'店舖電郵已驗證，現在可以登入')
  }catch(error){if(navigation===hostedNavigation)invalidVerifyLink(error.message)}
 }else if(resetToken!==null){
  modal('舊重設連結已失效',sub('為保障帳戶安全，請使用新的電郵驗證碼流程。')+btn('forgot','索取驗證碼','primary wide')+btn('accountRecovery','帳戶復原協助','ghost wide'))
 }else if(authRoute){
  history.replaceState(null,'',location.pathname+location.search)
  auth(mode.slice(1))
 }else if(location.pathname!=='/demo'){
  try{if(!await resumeSession()&&navigation===hostedNavigation)auth('login')}catch{if(navigation===hostedNavigation)auth('login')}
 }else{
  if(initial||!demoMeta)await initDemo();
  if(reserveRoute&&navigation===hostedNavigation&&isDemo()){history.replaceState(null,'',location.pathname+location.search);demoLastItem()}
 }
}
if(isHttp()&&typeof fetch==='function'){
 window.addEventListener?.('hashchange',()=>startHostedApp())
 startHostedApp(true)
}
else if(typeof location.hash==='string'&&['#login','#register'].includes(location.hash))auth(location.hash.slice(1))
if(typeof window!=='undefined'&&window.addEventListener)window.addEventListener('pagehide',stashCheckoutDraft);
