async function cloud(path,method='GET',body=null,workspace=session?.managed?session.user:null){
let headers=body?{'Content-Type':'application/json'}:{}
if(workspace&&['/api/staff','/api/staff/password','/api/shop','/api/shop/reconcile','/api/entitlement','/api/auth/session','/api/images','/api/images/usage'].includes(path))headers['X-Tally-Workspace']=workspace
let r=await fetch(path,{method,credentials:'same-origin',headers,body:body?JSON.stringify(body):undefined});let data={};try{data=await r.json()}catch{}if(!r.ok){let e=Error(data.error||'雲端服務暫時不可用');e.status=r.status;e.data=data;throw e}return data}
async function uploadImages(n){let cache=new Map();for(let i of n.items||[])if(typeof i.img==='string'&&i.img.startsWith('data:image/')){if(!cache.has(i.img)){let x=await cloud('/api/images','POST',{data:i.img});cache.set(i.img,x.url)}i.img=cache.get(i.img)}}
// Only an opaque operation marker survives reload. Never persist managed customer
// data or the request body in browser storage. One unresolved write per tab/shop.
function intentKey(){return 'tallymint:write:'+session.user}
function pendingMarker(){
 if(!session||session.role==='viewer')return null;
 if(writeIntent?.user===session.user)return writeIntent.marker;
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
function pendingError(){return Error('上次提交結果未確認。重試只會使用原資料及識別碼（修改表格不會套用），請先核對，避免重複開單或入帳。')}
function pendingControls(){
 return sub('上次提交可能已儲存。先核對原結果，請勿重新開單。')+(writeIntent?btn('recoverWrite','核對及重試原提交','primary wide'):'')+btn('abandonWrite','核對原結果（未儲存則取消）','wide');
}
async function receipt(marker,abandon=false){
 const x=await cloud('/api/shop/reconcile','POST',{operation_id:marker.op,abandon});
 check(['committed','unknown','abandoned','unverifiable'].includes(x.state),'未能核對提交結果，請稍後再試');
 return x
}
async function finishIntent(intent,revision,recovered=false){
 const owner=session;
 if(recovered){
  const latest=await cloud('/api/shop');
  check(session===owner&&latest.file?.user===owner.user&&latest.revision>=revision&&latest.role!=='viewer','未能安全載入已提交資料，請重新登入核對');
  d=await openDocument(latest.file);session.revision=latest.revision;session.iv=latest.file.iv;
  await cacheUser(latest.file,latest.revision)
 }else{
  session.revision=revision;session.iv=intent.body.file.iv;await cacheUser(intent.body.file,revision);d=intent.data
 }
 forgetIntent();
 if(intent.dismiss)closeBox();render();if(intent.msg)toast(intent.msg+' · 已同步');
 return intent.result
}
async function sendIntent(intent){
 const saved=await cloud('/api/shop','PUT',intent.body);
 intent.acknowledged=true;
 check(saved.ok===true&&Number.isSafeInteger(saved.revision)&&saved.revision===intent.body.revision+1,'未能確認雲端提交結果');
 return finishIntent(intent,saved.revision,saved.duplicate===true)
}
async function resumeIntent(intent){
 check(Date.now()-intent.marker.at>=0&&Date.now()-intent.marker.at<86400000,'提交已超過安全自動核對時限，請聯絡支援');
 // The receipt check also works when the first request committed but its
 // response never arrived. A retry must use the exact frozen payload.
 const found=await receipt(intent.marker);
 if(found.state==='committed'){intent.acknowledged=true;return finishIntent(intent,found.revision,true)}
 if(found.state!=='unknown')throw pendingError();
 return sendIntent(intent)
}
async function recoverIntent(abandon=false){
 const marker=pendingMarker();check(marker,'沒有待核對的提交');
 check(!busy,'處理中，請稍候');
 check(Number.isFinite(marker.at)&&Date.now()-marker.at>=0&&Date.now()-marker.at<86400000,'提交已超過安全自動核對時限。請保留識別碼，聯絡店主或支援核對歷史訂單及收支。');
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
   await finishIntent({dismiss:true,msg:'',result:null},found.revision||0,true);
   if(found.state==='abandoned'){toast('上次提交未儲存，已取消原操作。請重新核對再開單。');return}
  }
  if(marker.order){const order=d.orders.find(o=>o.id===marker.order);check(order,'已儲存，請在訂單及收支紀錄核對');cart={};checkoutDraft={};orderQuery='';stage='all';tab=1;render();orderView(order)}
  toast('已確認上次提交成功，沒有新增重複紀錄')
 }finally{busy=false}
}
async function update(fn,msg='已儲存',dismiss=true,allowRebase=true){
 check(session?.role!=='viewer','唯讀權限不能修改店舖資料');check(!busy,'處理中，請稍候');
 if(!session&&location.pathname==='/demo'){let n=structuredClone(d);expire(n);let result=fn(n);validateMergedShop(n);d=n;if(dismiss)closeBox();render();if(msg)toast(msg+' · 示範資料');return result}
 check(session&&!session.offline,'請連接網絡後登入，雲端離線時暫不接受資料修改');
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
  const op=crypto.randomUUID(),marker={op,at:Date.now(),order:n.orders.find(o=>!base.orders.some(old=>old.id===o.id))?.id||null};
  const intent={user:session.user,marker,form:submittingForm,data:n,result,msg,dismiss,body:{file:await pack(n),revision:session.revision,operation_id:op,public_orders:publicOrders(n)}};
  rememberIntent(intent);
  try{return await sendIntent(intent)}
  catch(err){
   if(!intent.acknowledged&&err.status===409&&err.data?.file){
    if(!allowRebase){forgetIntent();throw Error('店舖資料已在其他裝置更新，匯入未有套用。請重新載入後再預覽。')}
    try{
     const remote=await openDocument(err.data.file),rebased=merge3(base,n,remote);validateMergedShop(rebased);
     await uploadImages(rebased);intent.data=rebased;intent.body={file:await pack(rebased),revision:err.data.revision,operation_id:op,public_orders:publicOrders(rebased)}
    }catch(rebaseError){
     forgetIntent();try{await savePending(session.user,intent.body.file)}catch{}
     throw Error('另一部裝置同時修改相同資料，雲端版本未被覆蓋。請在關閉頁面前下載未同步的草稿，核對後再修改。 '+(rebaseError.message||'資料衝突'))
    }
    try{return await sendIntent(intent)}catch(e){
     if(!intent.acknowledged&&[400,401,402,403,413].includes(e.status)&&e.data?.error){forgetIntent();throw e}
     throw pendingError()
    }
   }
   if(!intent.acknowledged&&[400,401,402,403,413].includes(err.status)&&err.data?.error){forgetIntent();throw err}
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
