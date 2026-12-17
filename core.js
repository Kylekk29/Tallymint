'use strict'
const publicJwk=__PUBLIC__, enc=new TextEncoder(), dec=new TextDecoder()
const b64=arr=>{let s='',u=new Uint8Array(arr);for(let j=0;j<u.length;j+=16384)s+=String.fromCharCode(...u.subarray(j,j+16384));return btoa(s)}
const bin=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),random=n=>crypto.getRandomValues(new Uint8Array(n)),uid=()=>Array.from(random(8),x=>x.toString(16).padStart(2,'0')).join('').toUpperCase()
const day=(t=Date.now())=>new Date(t+28800000).toISOString().slice(0,10)
const dollars=n=>'HK$'+(n/100).toLocaleString('en-US',{minimumFractionDigits:n%100?2:0,maximumFractionDigits:2})
const check=(condition,message='資料格式有誤')=>{if(!condition)throw Error(message)}
function integer(n,lo=0,hi=999999){check(/^\d{1,9}$/.test(String(n))&&+n>=lo&&+n<=hi,'請檢查數量');return +n}
function cents(n,zero=false){check(/^\d{1,6}(\.\d\d?)?$/.test(String(n))&&(zero||+n>0),'請輸入有效港元金額，最多兩位小數');return Math.round(+n*100)}
function clean(s,n=80){check(typeof s==='string'&&s.trim().length>0&&s.trim().length<=n&&!/[\x00-\x1F]/.test(s),'請檢查必填欄位、長度及換行符號');return s.trim()}
function blank(name){return {v:1,id:uid(),name,lic:'',items:[],orders:[],money:[],methods:[],pre:[],moves:[],serial:0}}
async function license(token,id){
try{let [tm,p,s,...r]=token.trim().split('.')
check(tm==='TM1'&&!r.length);let k=await crypto.subtle.importKey('jwk',publicJwk,{name:'ECDSA',namedCurve:'P-256'},false,['verify'])
check(await crypto.subtle.verify({name:'ECDSA',hash:'SHA-256'},k,bin(s),enc.encode(p)))
let v=JSON.parse(dec.decode(bin(p)));check(v.id===id&&Number.isSafeInteger(v.until)&&v.until>Date.now());return v
}catch{return null}}
async function keyFor(password,salt){
let k=await crypto.subtle.importKey('raw',enc.encode(password),'PBKDF2',false,['deriveKey'])
return crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:bin(salt),iterations:600000},k,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])}
async function seal(state,key,salt,user){
let iv=random(12);return {format:'Tallymint-1',user,salt,iv:b64(iv),blob:b64(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:enc.encode(user)},key,enc.encode(JSON.stringify(state))))}}
async function openSealed(file,key){
check(file&&file.format==='Tallymint-1'&&/^[a-z0-9_.-]{3,40}$/.test(file.user)&&typeof file.salt==='string'&&typeof file.iv==='string'&&typeof file.blob==='string','備份格式不符')
let str=dec.decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:bin(file.iv),additionalData:enc.encode(file.user)},key,bin(file.blob)))
let data=JSON.parse(str);check(data.v===1&&/^[0-9A-F]{16}$/.test(data.id)&&Array.isArray(data.items)&&Array.isArray(data.orders),'店舖資料結構不符');return data}
async function decrypt(file,password){
check(file.format==='Tallymint-1'&&/^[a-z0-9_.-]{3,40}$/.test(file.user),'備份格式不符')
let key=await keyFor(password,file.salt)
try{let data=await openSealed(file,key);return {data,key}}
catch{throw Error('密碼不符或備份已損壞')}}

const MERGE_MISSING=Symbol('missing');
function mergeEqual(a,b){
 if(a===MERGE_MISSING||b===MERGE_MISSING)return a===b;
 if(Object.is(a,b))return true;
 if(!a||!b||typeof a!=='object'||typeof b!=='object')return false;
 if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>mergeEqual(v,b[i]));
 const ak=Object.keys(a).sort(),bk=Object.keys(b).sort();
 return ak.length===bk.length&&ak.every((k,i)=>k===bk[i]&&mergeEqual(a[k],b[k]));
}
function merge3(base,local,remote,path='店舖資料'){
 if(mergeEqual(local,base))return remote===MERGE_MISSING?MERGE_MISSING:structuredClone(remote);
 if(mergeEqual(remote,base))return local===MERGE_MISSING?MERGE_MISSING:structuredClone(local);
 if(mergeEqual(local,remote))return local===MERGE_MISSING?MERGE_MISSING:structuredClone(local);
 if(base===MERGE_MISSING||local===MERGE_MISSING||remote===MERGE_MISSING)throw Error('同一資料「'+path+'」在另一裝置同時被刪除或修改，請核對後重試。');
 if(Array.isArray(base)&&Array.isArray(local)&&Array.isArray(remote)){
  const keyed=a=>a.every(x=>x&&typeof x==='object'&&!Array.isArray(x)&&typeof x.id==='string')&&new Set(a.map(x=>x.id)).size===a.length;
  if(!keyed(base)||!keyed(local)||!keyed(remote))throw Error('清單「'+path+'」在兩部裝置同時被修改，請核對後重試。');
  const bm=new Map(base.map(x=>[x.id,x])),lm=new Map(local.map(x=>[x.id,x])),rm=new Map(remote.map(x=>[x.id,x]));
  const common=base.map(x=>x.id).filter(id=>lm.has(id)&&rm.has(id));
  const order=a=>a.filter(x=>common.includes(x.id)).map(x=>x.id),bo=order(base),lo=order(local),ro=order(remote);
  if(!mergeEqual(lo,bo)&&!mergeEqual(ro,bo)&&!mergeEqual(lo,ro))throw Error('清單「'+path+'」的排序在兩部裝置同時改變，請核對後重試。');
  const ids=[...remote.map(x=>x.id),...local.map(x=>x.id).filter(id=>!rm.has(id))],out=[];
  for(const id of ids){const v=merge3(bm.has(id)?bm.get(id):MERGE_MISSING,lm.has(id)?lm.get(id):MERGE_MISSING,rm.has(id)?rm.get(id):MERGE_MISSING,path+'['+id+']');if(v!==MERGE_MISSING)out.push(v)}
  return out;
 }
 if(base!==null&&local!==null&&remote!==null&&!Array.isArray(base)&&!Array.isArray(local)&&!Array.isArray(remote)&&typeof base==='object'&&typeof local==='object'&&typeof remote==='object'){
  const out={},keys=new Set([...Object.keys(base),...Object.keys(local),...Object.keys(remote)]);
  for(const k of keys){const v=merge3(Object.prototype.hasOwnProperty.call(base,k)?base[k]:MERGE_MISSING,Object.prototype.hasOwnProperty.call(local,k)?local[k]:MERGE_MISSING,Object.prototype.hasOwnProperty.call(remote,k)?remote[k]:MERGE_MISSING,path+'.'+k);if(v!==MERGE_MISSING)Object.defineProperty(out,k,{value:v,enumerable:true,writable:true,configurable:true})}
  if(path==='店舖資料')normalizeOrderNumbers(base,local,remote,out)
  return out;
 }
 throw Error('同一欄位「'+path+'」在另一裝置也被修改，雲端版本未被覆蓋。請核對後重試。');
}

const pending=o=>['hold','unpaid','paid'].includes(o.state)
const methodId=(d,label)=>d.methods.find(m=>m.type+' · '+m.label===label)?.id||null
const orderNo=o=>o.number||o.id
function normalizeOrderNumbers(base,local,remote,out){
 if(!Array.isArray(base.orders)||!Array.isArray(local.orders)||!Array.isArray(remote.orders)||!Array.isArray(out.orders))return
 const baseIds=new Set(base.orders.map(o=>o.id)),used=new Set(base.orders.map(orderNo));let serial=Math.max(base.serial||0,local.serial||0,remote.serial||0)
 for(const o of out.orders){
  let number=orderNo(o);
  if(!baseIds.has(o.id)&&used.has(number)){
   // The remote record is already committed. Only a new local order may be renumbered.
   const oldNumber=number;
   do{o.number='TM-'+String(++serial).padStart(5,'0')}while(used.has(o.number));
   number=o.number;
   for(const m of out.money||[])if(m.order===o.id&&m.note==='訂單收款 '+oldNumber)m.note='訂單收款 '+number;
   // Stock movements are not ID-keyed and concurrent movements may conflict.
   // Only the local newly created direct pickup has this movement.
   if(o.kind==='direct'&&o.state==='sent'&&!remote.orders.some(x=>x.id===o.id)){
    for(const l of o.lines){const matches=(out.moves||[]).filter(m=>m.itemId===l.id&&m.reason==='交付 '+oldNumber&&m.delta===-l.qty);
     check(matches.length===1,'交付紀錄有衝突，請核對後重試');matches[0].reason='交付 '+number;}
   }
  }
  used.add(number)
 }
 out.serial=Math.max(out.serial||0,serial)
}
function batchCounts(shop,batch){
 const orders=shop.orders.filter(o=>o.kind==='preorder'&&o.preorderBatchId===batch.id);
 return {orders,booked:orders.reduce((n,o)=>n+(o.state==='cancelled'?0:o.lines[0].qty),0),allocated:orders.reduce((n,o)=>n+o.preorderAllocated,0),pending:orders.filter(o=>['unpaid','paid'].includes(o.state))};
}
function batchAvailable(shop,batch){return batch.received-batchCounts(shop,batch).allocated}
function batchOpen(batch,now=Date.now()){return !batch.completed&&batch.opensAt<=now&&now<batch.closesAt}
function readyToDispatch(o){return o.state==='paid'&&(o.kind!=='preorder'||o.preorderAllocated===o.lines[0].qty)}
function addPreorderBatch(shop,f){
 const item=shop.items.find(i=>i.id===f.itemId);check(item&&!item.archived,'找不到可上架貨品');
 const row={id:uid(),name:clean(f.name),itemId:item.id,opensAt:f.opensAt,closesAt:f.closesAt,expectedAt:f.expectedAt,capacity:integer(f.capacity,1,999999),received:0,completed:false};
 check([row.opensAt,row.closesAt,row.expectedAt].every(Number.isSafeInteger)&&row.opensAt<row.closesAt&&row.closesAt<=row.expectedAt&&row.closesAt>Date.now(),'請核對開始、截單及到貨日期');
 shop.preorderBatches??=[];check(shop.preorderBatches.length<5000,'批次數量已達上限');shop.preorderBatches.push(row);return row;
}
function receivePreorder(shop,id,qty){
 const b=(shop.preorderBatches||[]).find(x=>x.id===id);check(b&&!b.completed,'批次已完成');
 qty=integer(qty,1,b.capacity-b.received);const item=shop.items.find(i=>i.id===b.itemId);check(item&&item.stock+qty<=999999,'現貨數量超出上限');
 b.received+=qty;item.stock+=qty;movement(shop,item,qty,'預訂到貨 '+id);
}
function allocatePreorder(shop,id,qty){
 const o=shop.orders.find(x=>x.id===id);check(o?.kind==='preorder'&&['paid','unpaid'].includes(o.state),'訂單已結束');
 const b=(shop.preorderBatches||[]).find(x=>x.id===o.preorderBatchId);check(b&&!b.completed,'批次已完成');
 qty=integer(qty,1,Math.min(batchAvailable(shop,b),o.lines[0].qty-o.preorderAllocated));
 o.preorderAllocated+=qty;
}
function held(d,id){if(d.viewerInventory)return d.items.find(i=>i.id===id)?.reserved||0;const orders=d.orders.reduce((n,o)=>n+(pending(o)?o.lines.reduce((a,l)=>a+(l.id===id?(o.kind==='preorder'?o.preorderAllocated:l.qty):0),0):0),0);return orders+(d.preorderBatches||[]).filter(b=>b.itemId===id&&!b.completed).reduce((n,b)=>n+batchAvailable(d,b),0)}
const free=(d,i)=>i.stock-held(d,i.id)
function movement(d,i,delta,reason){d.moves.unshift({at:Date.now(),itemId:i.id,sku:i.sku,delta,after:i.stock,reason})}
function stockAdjustmentReason(reason,category='盤點調整'){const c=typeof category==='string'&&category.trim()?category.trim():'盤點調整';check(['盤點調整','補貨','盤點','損壞','遺失','退貨','其他'].includes(c),'請選擇有效的庫存調整原因類別');const r=typeof reason==='string'?reason.trim():'';check([...r].length<=80&&!/[\x00-\x1f\x7f-\x9f]/.test(r),'請填寫有效的庫存調整原因（最多 80 字）');return r?c+'：'+r:c}
function specFields(specs){
 check(Array.isArray(specs)&&specs.length<=6,'每款貨品最多可設定 6 項規格')
 const seen=new Set(),pairs=[],display=[]
 function field(text,max){
  check(typeof text==='string'&&!/[\x00-\x1f\x7f-\x9f]/.test(text)&&text.trim()&&[...text.trim()].length<=max,'規格名稱及內容不可留空，名稱最多 16 字，內容最多 40 字')
  return text.trim()
 }
 for(const pair of specs){
  check(pair&&typeof pair==='object'&&!Array.isArray(pair)&&Object.keys(pair).length===2&&Object.hasOwn(pair,'label')&&Object.hasOwn(pair,'value'),'請檢查規格格式')
  const label=field(pair.label,16),value=field(pair.value,40),key=label.toLowerCase()
  check(!seen.has(key),'規格名稱不可重複');seen.add(key)
  pairs.push({label,value});display.push(label+'：'+value)
 }
 return {color:display.slice(0,3).join(' · '),size:display.slice(3).join(' · '),specs:pairs}
}
function variantKey(i){
 const pairs=Object.hasOwn(i,'specs')?i.specs.map(s=>[s.label.toLowerCase(),s.value]):[['顏色',i.color],['尺碼',i.size]]
 pairs.sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0)
 return JSON.stringify([i.name,pairs])
}
function validateVariant(i){
 if(Object.hasOwn(i,'specs')){
  const f=specFields(i.specs)
  check(mergeEqual(f.specs,i.specs)&&f.color===i.color&&f.size===i.size,'規格與顯示資料不一致，請核對後重試')
 }else{clean(i.color,40);clean(i.size,30)}
}
function cleanSkuHistory(value){if(value===undefined)return undefined;check(Array.isArray(value),'舊貨號紀錄格式有誤');const list=value.map(v=>clean(v,40).toUpperCase());check(new Set(list).size===list.length,'舊貨號紀錄不可重複');return list}
function skuCodeSet(item){return [item.sku,...(Array.isArray(item.skuHistory)?item.skuHistory:[]),item.barcode].filter(Boolean).map(code=>String(code).toUpperCase())}
function sameVariant(a,b){return ['sku','color','size'].every(k=>a[k]===b[k])&&mergeEqual(a.specs,b.specs)}
function attributeRows(item){
 return item.specs??[{label:'顏色',value:item.color},{label:'尺碼',value:item.size}]
}
function copyProduct(source){
 return {id:uid(),sku:'',name:source.name,price:source.price,cost:source.cost,low:source.low,
  supplier:source.supplier||'',leadDays:source.leadDays??7,bufferDays:source.bufferDays??0,
  stock:0,inbound:0,img:source.img||'',
  ...(Array.isArray(source.extraImages)&&source.extraImages.length?{extraImages:[...source.extraImages]}:{}),
  ...(source.art?{art:[...source.art]}:{}),
  ...(Array.isArray(source.groupIds)?{groupIds:[...source.groupIds]}:{}),
  ...(source.costKnown===true?{costKnown:true}:{}),
  ...specFields(attributeRows(source).filter(row=>row.value))};
}
function variantGrid(source,prefix,axes){
 const base=clean(prefix,36).toUpperCase();
 let grid=[[]];
 for(const {label,values} of axes){
  if(!label.trim()&&!values.trim())continue;
  const parts=values.split(/[,，]/).map(v=>clean(v,40));
  check(new Set(parts.map(v=>v.toLowerCase())).size===parts.length,'同一規格的選項不可重複');
  check(grid.length*parts.length<=50,'每批最多 50 款，請分批建立');
  grid=grid.flatMap(row=>parts.map(value=>[...row,{label,value}]));
 }
 check(grid[0].length,'請至少填寫一項規格');
 return grid.map((specs,index)=>({...copyProduct(source),...specFields(specs),sku:base+'-'+String(index+1).padStart(2,'0')}));
}
function upsert(d,i,pro,stockReason,stockReasonType){
let old=d.items.find(v=>v.id===i.id)
check(!Object.hasOwn(i,'archived')||typeof i.archived==='boolean','貨品上架狀態有誤');
i.sku=clean(i.sku,40).toUpperCase();i.customCode=typeof i.customCode==='string'?i.customCode.trim():'';check(!i.customCode||i.customCode.length<=40&&!/[\x00-\x1f\x7f]/.test(i.customCode),'店舖自訂代碼最多 40 字，且不可包含控制字元');i.name=clean(i.name,60);i.barcode=typeof i.barcode==='string'?i.barcode.trim().toUpperCase():'';check(!i.barcode||/^[A-Z0-9._-]{1,64}$/.test(i.barcode),'請輸入有效條碼（英文字母、數字、._-，最多64字）');i.skuHistory=cleanSkuHistory(i.skuHistory);const ownCodes=skuCodeSet(i);check(new Set(ownCodes).size===ownCodes.length,'貨號、條碼及舊貨號紀錄不可重複');const usedCodes=new Set(d.items.filter(v=>v.id!==i.id).flatMap(skuCodeSet));check(!ownCodes.some(code=>usedCodes.has(code)),'此貨號、條碼或舊貨號與其他貨品重複')
if(old)check(i.sku===old.sku,'貨號建立後不可修改；請使用條碼或店舖自訂代碼')
if(Object.hasOwn(i,'specs'))Object.assign(i,specFields(i.specs))
else{i.color=clean(i.color,40);i.size=clean(i.size,30)}
check(!d.items.some(v=>v.id!==i.id&&(v.sku===i.sku||v.barcode===i.sku)),'此貨號已使用')
const key=variantKey(i)
check(!d.items.some(v=>v.id!==i.id&&v.name===i.name&&variantKey(v)===key),'同名及相同規格的貨品已存在，請修改原貨品')
check(Number.isSafeInteger(i.price)&&i.price>0&&Number.isSafeInteger(i.cost)&&i.cost>=0);integer(i.stock);integer(i.low)
check(i.stock>=held(d,i.id),'現貨不可少於留貨及待出貨數量')
if(old){if(held(d,i.id)){check(sameVariant(old,i),'未完成訂單的貨號及規格不可修改；名稱修正仍可儲存')}if(i.stock!==old.stock)movement(d,i,i.stock-old.stock,stockAdjustmentReason(stockReason,stockReasonType));if(!Object.hasOwn(i,'specs'))delete old.specs;i.createdAt=old.createdAt??i.createdAt;i.updatedAt=Math.max(Date.now(),old.updatedAt||0,i.createdAt||0);Object.assign(old,i)}
else{let rawLimit=pro&&typeof pro==='object'?pro.limits?.items:(pro?500:30);let limit=rawLimit===-1?Infinity:(rawLimit||(pro&&typeof pro==='object'?500:30));check(d.items.length<limit,'已達款式上限，請到授權頁查看');i.createdAt??=Date.now();i.updatedAt=i.createdAt;movement(d,i,i.stock,'初始庫存');d.items.push(i)}}
function expire(d,now=Date.now()){let n=0;for(let o of d.orders)if(o.state==='hold'&&o.until<=now){o.state='expired';n++}return n}
function bulkPriceAfter(price,mode,value){check(price>0&&mode,'請核對原售價及調價方式');const raw=String(value??'').trim();if(mode==='指定新價')return cents(raw);if(mode==='固定差額'){check(/^-?\d{1,6}(\.\d\d?)?$/.test(raw)&&Number(raw)!==0,'請輸入非零港元差額，最多兩位小數');return price+Math.round(Number(raw)*100)}if(mode==='百分比'){check(/^-?\d{1,4}(\.\d+)?$/.test(raw)&&Number(raw)>-100&&Number(raw)!==0,'請輸入有效百分比（大於 -100）');return Math.round(price*(100+Number(raw))/100)}check(false,'請選擇調價方式')}
const builtInSalesChannels=[
 {id:'instagram',name:'Instagram'},{id:'whatsapp',name:'WhatsApp'},{id:'market',name:'市集'},
 {id:'facebook',name:'Facebook'},{id:'webstore',name:'自家網店'},{id:'retail',name:'實體店'},{id:'other',name:'其他'}
];
function salesChannels(data){return [...builtInSalesChannels,...(data.salesChannels||[])]}
function saveSalesChannel(data,id,name){
 const value=clean(name,40),custom=data.salesChannels||[];
 const previous=id?custom.find(channel=>channel.id===id):null;
 check(!id||previous&&!previous.archived,'渠道已封存或不存在');
 check(previous||custom.length<50,'自訂渠道已達 50 個');
 check(!salesChannels(data).some(channel=>!channel.archived&&channel.id!==id&&channel.name.toLowerCase()===value.toLowerCase()),'已有同名銷售渠道');
 if(previous)previous.name=value;
 else data.salesChannels=[...custom,{id:uid(),name:value,archived:false}];
}
function archiveSalesChannel(data,id){
 const channel=data.salesChannels?.find(entry=>entry.id===id);
 check(channel&&!channel.archived,'渠道已封存或不存在');
 channel.archived=true;
}
function reportDateRange(from,to){
 const valid=value=>typeof value==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(value)&&Number.isFinite(Date.parse(value+'T00:00:00Z'))&&new Date(value+'T00:00:00Z').toISOString().slice(0,10)===value;
 check(valid(from)&&valid(to)&&from<=to,'請選擇有效日期，開始日期不可遲於結束日期');
 return {from,to};
}
function dateInPeriod(date,period){
 return typeof date==='string'&&(typeof period==='string'?date.startsWith(period):date>=period.from&&date<=period.to);
}
function salesChannelStats(data,month){
 const names=new Map(builtInSalesChannels.map(channel=>[channel.id,channel.name]));
 const orders=new Map(data.orders.map(order=>[order.id,order])),groups=new Map(),paidOrders=new Set(reportableOrders(data,month).map(o=>o.id)),partiallyRefunded=new Set(effectiveMoney(data).filter(m=>m.amount<0).map(m=>m.order));
 const group=order=>{
  const id=order.salesChannel?.id||'';
  // Keep each custom name as recorded at checkout, including later refunds.
  const name=names.get(id)||order.salesChannel?.name||'未指定',key=JSON.stringify([id,name]);
  if(!groups.has(key))groups.set(key,{id,name,orders:0,revenue:0n,received:0n,refunds:0n,margin:0n,unknownCostUnits:0,unallocatedRefund:false,discount:0n,due:0n,preorders:0});
  return groups.get(key);
 };
 for(const entry of effectiveMoney(data)){
  const order=orders.get(entry.order);
  if(!order||!dateInPeriod(entry.date,month)||!entry.amount)continue;
  const row=group(order);
  if(entry.amount>0){row.received+=BigInt(entry.amount)}
  else row.refunds-=BigInt(entry.amount);
 }
 for(const order of data.orders){
  if(['hold','expired','cancelled'].includes(order.state))continue;
  if(dateInPeriod(day(order.at),month)){group(order).orders++;if(order.kind==='preorder')group(order).preorders++;}
  if(!paidOrders.has(order.id)||!['paid','sent'].includes(order.state))continue;
  const row=group(order),revenue=BigInt(order.total)-BigInt(order.fee);
  row.revenue+=revenue;
  if(order.pricing)row.discount+=BigInt(order.pricing.originalSubtotal)-revenue;
  row.margin+=revenue;
  if(order.paymentVersion===1&&partiallyRefunded.has(order.id))row.unallocatedRefund=true;
  for(const line of order.lines){
   if(confirmedCost(line))row.margin-=BigInt(line.cost)*BigInt(line.qty);
   else row.unknownCostUnits+=line.qty;
  }
 }
 const paid=new Map();for(const m of effectiveMoney(data))if(m.order&&m.amount>0)paid.set(m.order,(paid.get(m.order)||0n)+BigInt(m.amount));for(const o of data.orders)if(o.state==='unpaid'&&dateInPeriod(day(o.at),month)){const due=BigInt(o.total)-(paid.get(o.id)||0n);if(due>0n)group(o).due+=due;}
 return [...groups.values()].sort((a,b)=>a.name.localeCompare(b.name,'zh-HK'));
}
function confirmedCost(item){
 return Number.isSafeInteger(item.cost)&&(item.cost>0||item.cost===0&&item.costKnown===true);
}
function currentValuation(shop){
 const heldById=new Map();
 for(const o of shop.orders)if(pending(o))for(const line of o.lines)
  heldById.set(line.id,(heldById.get(line.id)||0)+(o.kind==='preorder'?o.preorderAllocated:line.qty));
 for(const b of shop.preorderBatches||[])if(!b.completed)heldById.set(b.itemId,(heldById.get(b.itemId)||0)+batchAvailable(shop,b));
 let physical=0,reserved=0,available=0,unknown=0,value=0n;
 const rows=shop.items.map(i=>{
  const hold=heldById.get(i.id)||0,sellable=i.archived?0:i.stock-hold;
  const amount=confirmedCost(i)?BigInt(i.cost)*BigInt(i.stock):null;
  physical+=i.stock;reserved+=hold;available+=sellable;
  if(amount===null)unknown+=i.stock;else value+=amount;
  return {sku:i.sku,name:i.name,stock:i.stock,hold,sellable,amount};
 });
 return {rows,physical,reserved,available,unknown,value};
}
function annualSummary(shop,year){
 check(/^\d{4}$/.test(year),'請選擇年份');
 const months=Array.from({length:12},(_,i)=>year+'-'+String(i+1).padStart(2,'0'));
 const rows=months.map(month=>({month,received:0n,refunds:0n,revenue:0n,expenses:0n,manualIn:0n}));
 const byMonth=new Map(rows.map(row=>[row.month,row])),dates=recognitionDates(shop);
 for(const m of effectiveMoney(shop)){
  const row=byMonth.get(m.date.slice(0,7));if(!row)continue;
  const amount=BigInt(m.amount);
  if(m.order){if(amount>0n)row.received+=amount;else row.refunds-=amount}
  else if(amount<0n)row.expenses-=amount;else row.manualIn+=amount;
 }
 for(const o of shop.orders){
  const row=byMonth.get(dates.get(o.id)?.slice(0,7));
  if(row&&['paid','sent'].includes(o.state))row.revenue+=BigInt(o.total)-BigInt(o.fee);
 }
 return rows;
}
function advancedStats(shop,month){
 const orders=new Map(shop.orders.map(o=>[o.id,o])),payments=new Map(),products=new Map(),customers=new Map(),batches=new Map();
 let received=0n,refunds=0n,manualIn=0n,manualOut=0n,discount=0n,revenue=0n,knownCost=0n,unknownCostUnits=0,unallocatedRefund=false,unknownCustomerOrders=0,recognized=0,due=0n;
 for(const m of effectiveMoney(shop)){
  if(m.order&&orders.has(m.order)){let p=payments.get(m.order)||{in:0n,out:0n};if(m.amount>0)p.in+=BigInt(m.amount);else p.out-=BigInt(m.amount);payments.set(m.order,p);}
  if(!dateInPeriod(m.date,month))continue;
  const amount=BigInt(m.amount);
  if(m.order&&orders.has(m.order)){if(amount>0n)received+=amount;else refunds-=amount}
  else if(!m.order){if(amount>0n)manualIn+=amount;else manualOut-=amount}
 }
 const selected=new Set(reportableOrders(shop,month).map(o=>o.id));
 for(const o of shop.orders){
  const p=payments.get(o.id)||{in:0n,out:0n};
  if(o.state==='unpaid'&&BigInt(o.total)>p.in)due+=BigInt(o.total)-p.in;
  if(o.kind==='preorder'){const row=batches.get(o.preorderBatchId)||{orders:0,units:0,allocated:0,received:0n,refunded:0n};if(!['cancelled','expired','refunded'].includes(o.state)){row.orders++;row.units+=o.lines.reduce((n,l)=>n+l.qty,0);row.allocated+=o.preorderAllocated||0}row.received+=p.in;row.refunded+=p.out;batches.set(o.preorderBatchId,row)}
  if(!selected.has(o.id))continue;
  recognized++;revenue+=BigInt(o.total)-BigInt(o.fee);
  if(o.customerId&&o.customer!=='已刪除')customers.set(o.customerId,(customers.get(o.customerId)||0)+1);else unknownCustomerOrders++;
  if(o.pricing)discount+=BigInt(o.pricing.originalSubtotal)-(BigInt(o.total)-BigInt(o.fee));
  if(p.out>0n)unallocatedRefund=true;
  for(const l of o.lines){const key=JSON.stringify([l.id,l.sku,l.color,l.size,l.specs]),row=products.get(key)||{id:l.id,sku:l.sku,name:l.name,spec:[l.color,l.size].filter(Boolean).join(' · '),units:0,knownCost:0n,unknownCostUnits:0};row.units+=l.qty;if(confirmedCost(l)){const cost=BigInt(l.cost)*BigInt(l.qty);row.knownCost+=cost;knownCost+=cost}else{row.unknownCostUnits+=l.qty;unknownCostUnits+=l.qty}products.set(key,row)}
 }
 const soldIds=new Set([...products.values()].map(row=>row.id));
 const unsold=(shop.items||[]).filter(i=>!i.archived&&i.stock>0&&!soldIds.has(i.id));
 const expenses=new Map();
 for(const m of effectiveMoney(shop))if(!m.order&&m.amount<0&&dateInPeriod(m.date,month)){
  const key=m.expenseCategory||'未分類';expenses.set(key,(expenses.get(key)||0n)-BigInt(m.amount));
 }
 return {unsold,expenses,received,refunds,manualIn,manualOut,discount,revenue,knownCost,unknownCostUnits,unallocatedRefund,unknownCustomerOrders,recognized,due,knownCustomers:customers.size,repeatCustomers:[...customers.values()].filter(n=>n>1).length,products:[...products.values()].sort((a,b)=>b.units-a.units||a.sku.localeCompare(b.sku)),batches:[...(shop.preorderBatches||[])].map(b=>({id:b.id,name:b.name,arrived:b.received,capacity:b.capacity,...(batches.get(b.id)||{orders:0,units:0,allocated:0,received:0n,refunded:0n})}))};
}
function channelAmount(cents){
 const amount=cents<0n?-cents:cents;
 return (cents<0n?'-':'')+(amount/100n).toString()+'.'+String(amount%100n).padStart(2,'0');
}
// Mirror server/order_pricing.py with integer arithmetic, including tie order.
function quoteOrderPricing(lines,fee=0,mode='none',value=0,overrides={}){
 const limit=99999999999,amount=(x,min=0,max=limit)=>{check(Number.isSafeInteger(x)&&x>=min&&x<=max,'請核對成交金額或折扣');return x};
 amount(fee);check(Array.isArray(lines)&&lines.length&&overrides&&typeof overrides==='object'&&!Array.isArray(overrides),'折扣資料不符');
 const seen=new Set();let subtotal=0n,originalSubtotal=0n;
 const rows=lines.map(l=>{
  check(l&&typeof l.id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(l.id)&&!seen.has(l.id),'貨品識別碼不符');seen.add(l.id);
  const qty=amount(l.qty,1,9999),originalPrice=amount(l.price,1),unitPrice=amount(Object.hasOwn(overrides,l.id)?overrides[l.id]:originalPrice);
  const gross=BigInt(qty)*BigInt(unitPrice);subtotal+=gross;originalSubtotal+=BigInt(qty)*BigInt(originalPrice);
  return {id:l.id,qty,originalPrice,unitPrice,gross,discount:0n,net:gross};
 });
 check(Object.keys(overrides).every(id=>seen.has(id)),'找不到指定成交價貨品');
 amount(Number(subtotal));amount(Number(originalSubtotal));
 let discount=0n;
 if(mode==='none')amount(value,0,0);
 else if(mode==='fixed')discount=BigInt(amount(value,0,Number(subtotal)));
 else if(mode==='percent')discount=(subtotal*BigInt(amount(value,0,10000))+5000n)/10000n;
 else throw Error('折扣方式不符');
 const total=amount(Number(subtotal-discount+BigInt(fee)),1);
 if(discount){
  const remainders=rows.map(row=>{let product=row.gross*discount;row.discount=product/subtotal;return {row,rem:product%subtotal}});
  let remaining=Number(discount-rows.reduce((n,row)=>n+row.discount,0n));
  remainders.sort((a,b)=>a.rem>b.rem?-1:a.rem<b.rem?1:a.row.id<b.row.id?-1:a.row.id>b.row.id?1:0);
  for(let j=0;j<remaining;j++)remainders[j].row.discount++;
  for(const row of rows)row.net-=row.discount;
 }
 return {originalSubtotal:Number(originalSubtotal),subtotal:Number(subtotal),fee,mode,value,discount:Number(discount),total,lines:rows.map(row=>({...row,gross:Number(row.gross),discount:Number(row.discount),net:Number(row.net)}))};
}
function pricingSnapshot(lines,fee,{mode,value,overrides,reason}){
 check(typeof reason==='string'&&reason===reason.trim()&&[...reason].length>=1&&[...reason].length<=160&&!/[\x00-\x1f\x7f-\x9f]/.test(reason),'請填寫折扣或指定成交價原因（最多160字）');
 const q=quoteOrderPricing(lines,fee,mode,value,overrides);
 check(q.discount||q.lines.some(l=>l.originalPrice!==l.unitPrice),'未有價格調整');
 return {...q,version:1,reason,overrides:{...overrides}};
}
function setCustomerArchived(shop,id,archived){
 const prior=(shop.customers||[]).find(c=>c.id===id);check(prior,'找不到客戶');
 const pendingCount=shop.orders.filter(o=>o.customerId===id&&pending(o)).length;
 check(!archived||!pendingCount,'此客戶仍有 '+pendingCount+' 張未完成訂單，請先完成或取消訂單再封存');
 const row={...prior,archived:archived===true,updatedAt:Math.max(Date.now(),prior.updatedAt??0)};
 shop.customers[shop.customers.indexOf(prior)]=row;return row;
}
function customerKeys(c){
 const norm=s=>(s||'').trim().normalize('NFKC').toLowerCase();
 return [norm(c.name),norm(c.instagram).replace(/^@/,''),norm(c.phone).replace(/[^0-9]/g,''),norm(c.email)]
  .map((v,i)=>v?i+'-'+v:'').filter(Boolean);
}
function similarCustomers(shop,fields,id){
 const keys=new Set(customerKeys(fields));
 return (shop.customers||[]).filter(c=>c.id!==id&&c.name!=='已清除客戶'&&customerKeys(c).some(k=>keys.has(k)));
}
function saveCustomer(shop,id,fields){
 const prior=id?(shop.customers||[]).find(c=>c.id===id):null;check(!id||prior,'找不到客戶');
 const str=(k,max,required=false)=>{const value=String(fields[k]??prior?.[k]??'').trim();check([...value].length<=max&&(!required||value)&&!/[\x00-\x1f\x7f-\x9f]/.test(value),'請核對客戶資料');return value};
 const name=str('name',80,true),instagram=str('instagram',80),phone=str('phone',24),email=str('email',254),note=str('note',500),shippingName=str('shippingName',80),shippingAddress=str('shippingAddress',240);
 check(!email||/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email),'請核對電郵');
 check(!phone||/^\+?[\d() -]{8,24}$/.test(phone),'請核對電話');
 const now=Date.now(),row={id:prior?.id||uid(),shopId:shop.id,name,instagram,phone,email,note,shippingName,shippingAddress,createdAt:prior?.createdAt??now,updatedAt:Math.max(now,prior?.updatedAt??0),archived:(fields.archived??prior?.archived)===true};
 if(fields.tags!==undefined||prior?.tags){
  const tags=fields.tags===undefined?prior.tags:fields.tags.split(/[,，]/).map(t=>t.trim()).filter(Boolean).map(t=>clean(t,24));
  check(tags.length<=10&&new Set(tags.map(t=>t.toLowerCase())).size===tags.length,'最多 10 個客戶標籤，請勿重複');
  row.tags=tags;
 }
 shop.customers??=[];if(prior)shop.customers[shop.customers.indexOf(prior)]=row;else{check(shop.customers.length<10000,'客戶數量已達上限');shop.customers.push(row)}return row;
}
function customerFromOrder(shop,orderId,fields){
 const order=shop.orders.find(o=>o.id===orderId);
 check(order&&!order.customerId&&order.customer!=='已刪除','此訂單已連結客戶或已清除客戶資料，請重新載入');
 check(fields.archived!==true,'新客戶必須為使用中');
 const customer=saveCustomer(shop,null,fields);
 order.customerId=customer.id;
 return customer;
}
function crmGroups(shop){
 const paidDates=recognitionDates(shop);
 const groups=new Map((shop.customers||[]).map(c=>[c.id,{key:c.id,name:c.name,profile:c,orders:[],latest:c.updatedAt,received:0,net:0,spent:0,waiting:0,delivery:0,paidCount:0,lastPurchase:null,due:0,outstanding:[],purchaseDates:[]}]));
 const money=new Map();for(const m of effectiveMoney(shop)){if(!m.order)continue;const s=money.get(m.order)||{received:0,net:0};if(m.amount>0)s.received+=m.amount;s.net+=m.amount;money.set(m.order,s)}
 for(const o of shop.orders){
  if(o.customer==='已刪除')continue;
  const key=o.customerId||'unknown-'+o.id;let g=groups.get(key);
  if(!g){g={key,name:o.customer,profile:null,orders:[],latest:0,received:0,net:0,spent:0,waiting:0,delivery:0,paidCount:0,lastPurchase:null,due:0,outstanding:[],purchaseDates:[]};groups.set(key,g)}
  const cash=money.get(o.id)||{received:0,net:0};
  g.orders.push(o);g.latest=Math.max(g.latest,o.at);g.received+=cash.received;g.net+=cash.net;
  if(o.state==='unpaid'&&o.total>cash.received){
   const due=o.total-cash.received;g.due+=due;g.outstanding.push({o,due});
  }
  if(['paid','sent'].includes(o.state)&&cash.net>0&&cash.received>=o.total){
   const when=paidDates.get(o.id);
   if(when){g.purchaseDates.push(when);if(!g.lastPurchase||when>g.lastPurchase)g.lastPurchase=when}
   if(o.state==='sent')g.spent+=cash.net;
   g.paidCount++;
  }
  if(['hold','unpaid'].includes(o.state))g.waiting++;if(o.state==='paid')g.delivery++;
 }
 return [...groups.values()].sort((a,b)=>b.latest-a.latest);
}
function place(d,cart,f,pro){
const batch=f.preorderBatchId?(d.preorderBatches||[]).find(b=>b.id===f.preorderBatchId):null;
check(!f.preorderBatchId||batch&&batchOpen(batch)&&Object.keys(cart).length===1&&Object.hasOwn(cart,batch.itemId)&&f.mode==='direct'&&f.directState==='unpaid','預訂已截單或資料有誤');
if(batch)check(integer(cart[batch.itemId],1,9999)+batchCounts(d,batch).booked<=batch.capacity,'預訂數量超出批次上限');
check(pro||d.serial<30,'試用版已達 30 張訂單，仍可完成舊單及匯出資料')
let lines=Object.entries(cart).map(([id,q])=>{let i=d.items.find(v=>v.id===id);let qty=integer(q,1,9999);check(i&&!i.archived,'貨品已下架，請重新選擇');check(batch||free(d,i)>=qty,'可售庫存不足');validateVariant(i);return {id,qty,sku:i.sku,name:i.name,color:i.color,size:i.size,price:i.price,cost:i.cost,...(i.costKnown===true?{costKnown:true}:{}),...(Object.hasOwn(i,'specs')?{specs:structuredClone(i.specs)}:{})}})
check(lines.length>0,'請先選擇貨品')
let address=null
if(f.ship!=='自取'){address={name:clean(f.receiver),tel:clean(f.tel,24),where:clean(f.where,240)}
check(/^\+?[\d() -]{8,24}$/.test(address.tel)&&address.tel.replace(/\D/g,'').length>=8,'請核對電話號碼')}
let fee=cents(f.fee||'0',true),pricing=f.pricing?pricingSnapshot(lines,fee,f.pricing):null,total=pricing?pricing.total:lines.reduce((a,l)=>a+l.qty*l.price,fee);check(Number.isSafeInteger(total)&&total<=99999999999,'請拆分為較小訂單')
const direct=f.mode==='direct',desired=direct?f.directState:'hold';
check(!direct||['unpaid','paid','sent'].includes(desired),'請選擇付款及交付狀態');
check(desired!=='sent'||f.ship==='自取','只限即場自取可同時確認交付');
const profile=f.customerId?(d.customers||[]).find(c=>c.id===f.customerId&&!c.archived):null;
check(!f.customerId||profile,'客戶已更改或封存，請重新選擇');
const customer=clean(profile?profile.name:f.customer),method=clean(f.method,120),at=Date.now(),until=direct?0:at+integer(f.hours,1,720)*3600000;
const channel=f.salesChannel&&salesChannels(d).find(entry=>entry.id===f.salesChannel&&!entry.archived);
check(!f.salesChannel||channel,'銷售渠道已更改，請重新選擇');
let number='TM-'+String(++d.serial).padStart(5,'0'),o={id:uid(),number,at,customer,ship:f.ship,address,fee,total,until,kind:direct?'direct':'reservation',state:direct?'unpaid':'hold',lines,method,methodId:methodId(d,method),tracking:''}
if(channel)o.salesChannel={id:channel.id,name:channel.name}
if(pricing)o.pricing=pricing;
if(profile)o.customerId=profile.id;
if(batch){o.kind='preorder';o.preorderBatchId=batch.id;o.preorderAllocated=0;}
d.orders.unshift(o);
if(direct&&desired!=='unpaid'){transition(d,o.id,'pay',method);if(desired==='sent')transition(d,o.id,'send')}
return o}
// Historical, linked stock moves are the source of truth. Refunded but
// unshipped orders never qualify; unverifiable legacy history fails closed.
function deliveryReturnSummary(d,o){
 const rows=[];
 for(const l of o.lines){
  const deliveries=d.moves.filter(m=>m.itemId===l.id&&m.reason==='交付 '+orderNo(o));
  if(deliveries.length!==1||deliveries[0].sku!==l.sku||deliveries[0].delta!==-l.qty)return null;
  const returns=d.moves.filter(m=>m.itemId===l.id&&m.reason==='退貨 '+o.id);
  if(returns.some(m=>m.sku!==l.sku||!Number.isSafeInteger(m.delta)||m.delta<=0))return null;
  const returned=returns.reduce((n,m)=>n+m.delta,0);
  if(returned>l.qty)return null;
  rows.push({id:l.id,sku:l.sku,name:itemText(l),qty:l.qty,returned,remaining:l.qty-returned});
 }
 return rows;
}
function returnSummary(d,o){
 return o.state==='refunded'?deliveryReturnSummary(d,o):null;
}
// Actual money is recorded once in the existing cashbook.
function effectiveMoney(shop){
 const reversed=new Set(shop.money.filter(m=>m.paymentEvent==='reversal').map(m=>m.reverses));
 return reversed.size?shop.money.filter(m=>m.paymentEvent!=='reversal'&&!reversed.has(m.id)):shop.money;
}
function reverseReceipt(shop,id,reason,actor){
 const target=effectiveMoney(shop).find(r=>r.id===id&&r.paymentEvent==='payment');
 check(target,'原款已沖銷或找不到');
 const o=shop.orders.find(x=>x.id===target.order);
 check(o?.paymentVersion===1&&['unpaid','paid'].includes(o.state)&&!o.preorderBatchId,'只可沖銷未交付的普通訂單收款');
 const at=Date.now();check(at>=target.at,'請核對裝置時間');
 const row={id:uid(),order:o.id,at,date:day(at),paymentEvent:'reversal',reverses:id,amount:-target.amount,
  method:target.method,methodId:target.methodId??null,reference:'',actor:clean(actor,128),reason:clean(reason,120),note:'沖銷收款 '+orderNo(o)};
 shop.money.unshift(row);o.state='unpaid';return row;
}
function paymentSummary(shop,o){
 const rows=shop.money.filter(row=>row.order===o.id);
 let received=0,refunded=0;
 for(const row of effectiveMoney({money:rows})){if(row.amount>0)received+=row.amount;else refunded-=row.amount}
 return {rows,received,refunded,net:received-refunded,due:o.state==='unpaid'?Math.max(0,o.total-received):0};
}
function recordOrderPayment(shop,id,kind,amount,method,date,reference=''){
 const o=shop.orders.find(row=>row.id===id);check(o,'找不到訂單');
 const s=paymentSummary(shop,o),version=o.paymentVersion===1;
 check(Number.isSafeInteger(amount)&&amount>0&&amount<=99999999999,'請核對金額');
 method=clean(method,120);reference=reference.trim();
 check(reference.length<=120&&!/[\x00-\x1f\x7f-\x9f]/.test(reference),'付款參考編號不符');
 check(/^\d{4}-\d{2}-\d{2}$/.test(date)&&date<=day(),'請核對付款日期');
 check(!reference||!s.rows.some(row=>row.paymentEvent===kind&&row.method===method&&row.reference===reference),'此付款參考編號已有紀錄');
 let state=o.state;
 if(kind==='payment'){
  check(state==='unpaid'&&(version||!s.rows.length)&&!s.refunded&&amount<=s.due,'請核對尚欠金額及歷史收款');
  if(amount===s.due)state='paid';
 }else{
  check(kind==='refund'&&version&&['unpaid','paid','sent'].includes(state)&&amount<=s.net,'退款超出實收或訂單狀態不符');
  check(state==='sent'||amount===s.net,'交付前只可退回全部已收款並取消訂單');
  if(amount===s.net)state=state==='unpaid'?'cancelled':'refunded';
 }
 const event={id:uid(),order:id,amount:kind==='payment'?amount:-amount,date,at:Date.now(),method,methodId:methodId(shop,method),paymentEvent:kind,reference,note:(kind==='payment'?'訂單收款 ':'訂單退款 ')+orderNo(o)};
 o.paymentVersion=1;o.state=state;shop.money.unshift(event);
 return event;
}
function recognitionDates(shop){
 const dates=new Map();
 for(const row of effectiveMoney(shop))if(row.order&&row.amount>0&&(!dates.has(row.order)||row.date>dates.get(row.order)))dates.set(row.order,row.date);
 return dates;
}
function reportableOrders(shop,month){
 const dates=recognitionDates(shop),received=new Set(effectiveMoney(shop).filter(row=>row.amount>0&&dateInPeriod(row.date,month)).map(row=>row.order));
 return shop.orders.filter(o=>['paid','sent'].includes(o.state)&&(o.paymentVersion===1?dateInPeriod(dates.get(o.id),month):received.has(o.id)));
}
function paymentCashClear(d,o){
 return !d.money.some(row=>row.order===o.id);
}
function refundCashMatches(d,o){
 if(!Number.isSafeInteger(o.total)||o.total<=0)return false;
 let balance=0n;
 for(const row of effectiveMoney(d)){
  if(row.order!==o.id)continue;
  if(!Number.isSafeInteger(row.amount)||row.amount<0)return false;
  balance+=BigInt(row.amount);
 }
 return balance===BigInt(o.total);
}
function immediateRefundRestock(d,o){
 if(o.state!=='sent')return false;
 const rows=deliveryReturnSummary(d,o);
 return !!rows?.length&&rows.every(row=>row.remaining===row.qty&&
  d.items.some(i=>i.id===row.id&&i.sku===row.sku&&i.stock+row.qty<=999999));
}
function restockReturn(d,o,quantities){
 const rows=returnSummary(d,o);check(rows,'未能核對原訂單交付紀錄，不能自動退貨入庫');
 check(quantities&&typeof quantities==='object'&&!Array.isArray(quantities),'請填寫退貨數量');
 check(Object.keys(quantities).every(k=>rows.some(l=>l.id===k)),'退貨貨品不屬於原訂單');
 const selected=rows.map(l=>({l,qty:integer(quantities[l.id]??0,0,l.remaining),item:d.items.find(i=>i.id===l.id&&i.sku===l.sku)})).filter(x=>x.qty>0);
 check(selected.length,'請填寫至少一件退貨');
 for(const x of selected)check(x.item&&x.item.stock+x.qty<=999999,'貨品不存在或退貨後庫存超出上限');
 for(const x of selected){x.item.stock+=x.qty;movement(d,x.item,x.qty,'退貨 '+o.id)}
}
const addressReasons=['客人要求更改','修正輸入錯誤'];
function canCorrectAddress(o,now=Date.now()){
 return !!(o&&pending(o)&&o.customer!=='已刪除'&&o.ship!=='自取'&&(o.state!=='hold'||o.until>now));
}
function correctOrderAddress(shop,id,fields,actor='',now=Date.now()){
 const o=shop.orders.find(x=>x.id===id);check(canCorrectAddress(o,now),'訂單已交付、取消或逾期，不能修改寄件資料');
 const address={name:clean(fields.receiver,80),tel:clean(fields.tel,24),where:clean(fields.where,240)};
 check(/^\+?[\d() -]{8,24}$/.test(address.tel)&&address.tel.replace(/\D/g,'').length>=8,'請核對電話號碼');
 check(addressReasons.includes(fields.reason),'請選擇修改原因');
 const changed=Object.keys(address).filter(k=>address[k]!==o.address?.[k]);
 check(changed.length,'寄件資料沒有變更');
 const history=o.addressChanges||[];check(history.length<100,'修改紀錄已達上限，請聯絡支援');
 o.address=address;o.addressChanges=[...history,{at:Math.max(now,history.at(-1)?.at||0),reason:fields.reason,fields:changed,actor}];
 return o;
}
const amendmentReasons=['客人要求更改','修正輸入錯誤','貨品缺貨','部分取消'];
function orderMemo(o){return o.internalHistory?.at(-1)||{note:'',tags:[]}}
function recordMemo(o,note,labels,actor,at=Date.now()){
 check(o&&o.customer!=='已刪除'&&(o.internalHistory||[]).length<100,'訂單不可再加備註或標籤');
 const tags=labels.split(/[,，]/).map(s=>s.trim()).filter(Boolean).map(t=>clean(t,24));
 check(tags.length<=10&&new Set(tags.map(t=>t.toLowerCase())).size===tags.length,'最多 10 個標籤，請移除重複項目');
 const entry={at,actor,note:note.trim()?clean(note,300):'',tags};
 const prior=orderMemo(o);
 if(prior.note===entry.note&&mergeEqual(prior.tags,tags))return false;
 o.internalHistory=[...(o.internalHistory||[]),entry];return true;
}
function repeatBasket(shop,order){
 const draft={id:uid(),cart:Object.create(null),total:0};
 for(const line of order.lines){
  const i=shop.items.find(item=>item.id===line.id);
  check(i&&!i.archived&&i.price>0,'部分貨品已下架或未定價，請重新揀貨');
  const qty=(draft.cart[i.id]||0)+line.qty;
  check(qty<=free(shop,i)&&qty<=9999,'現貨不足，請重新揀貨');
  draft.cart[i.id]=qty;draft.total+=i.price*line.qty;
 }
 check(Number.isSafeInteger(draft.total)&&draft.total>0,'請核對貨品金額');
 return draft;
}
const holdReasons=['客人要求','等待確認交收','店舖安排'];
function extendHold(o,hours,reason,actor='',now=Date.now()){
 check(o?.state==='hold'&&o.until>now&&o.customer!=='已刪除','留貨已失效，請重新核對庫存');
 const rows=o.holdExtensions||[],until=o.until+integer(hours,1,720)*3600000;
 check(until<=o.at+720*3600000,'由開單起計，留貨不可超過 720 小時');
 check(rows.length<50&&now>=(rows.at(-1)?.at||0)&&holdReasons.includes(reason),'請核對延長原因、次數及裝置時間');
 o.holdExtensions=[...rows,{at:now,before:o.until,until,reason,actor}];
 o.until=until;
}
function orderAmendmentBlockReason(shop,o,now=Date.now()){
 if(!o)return '找不到訂單'; 
 if(o.kind==='preorder')return '預訂單不能修改貨品或運費；請取消後重新開單。';
 if(o.state==='hold'&&o.until<=now)return '留貨已逾期，不能再修改；請取消此單後重新開單。';
 if(!['hold','unpaid'].includes(o.state))return ['paid','sent'].includes(o.state)?'已收款訂單不可直接改單；請用付款／退款或退貨流程，或另開更正訂單。':'此訂單已結束，不可修改；請另開新訂單。';
 if(o.customer==='已刪除')return '客戶資料已刪除，不能修改此訂單。';
 if(o.pricing||Object.hasOwn(o,'paymentVersion')||!paymentCashClear(shop,o))return '此訂單已有優惠定價或付款紀錄；請用付款／退款流程，或另開更正訂單。';
 if(o.lines.length>100)return '貨品款式超過 100 款，請分開訂單處理。';
 if((o.itemChanges||[]).length>=50)return '修改紀錄已達 50 次上限，請另開新訂單。';
 return '';
}
function canAmendOrder(shop,o,now=Date.now()){
 return !!(o&&['hold','unpaid'].includes(o.state)&&!orderAmendmentBlockReason(shop,o,now));
}
function orderLineSnapshot(line){
 const {id,qty,sku,name,color,size,price,cost}=line;
 return {id,qty,sku,name,color,size,price,cost,...(line.costKnown===true?{costKnown:true}:{}),...(Object.hasOwn(line,'specs')?{specs:structuredClone(line.specs)}:{})};
}
function amendOrder(shop,id,quantities,feeValue,reason,actor='',now=Date.now()){
 const o=shop.orders.find(x=>x.id===id);check(canAmendOrder(shop,o,now),'只可修改未收款、未逾期且沒有折扣或預訂的訂單');
 check(quantities&&typeof quantities==='object'&&!Array.isArray(quantities)&&amendmentReasons.includes(reason),'請核對貨品及修改原因');
 const old=new Map(o.lines.map(l=>[l.id,l])),lines=[];
 for(const [itemId,value] of Object.entries(quantities)){
  const qty=integer(value,0,9999);if(!qty)continue;
  const item=shop.items.find(i=>i.id===itemId),prior=old.get(itemId);check(item,'找不到貨品');
  check(!item.archived||prior&&qty<=prior.qty,'已下架貨品只可減少原有數量');
  check(qty<=free(shop,item)+(prior?.qty||0),'貨品「'+item.name+'」可售數量不足');
  lines.push(prior?{...structuredClone(prior),qty}:orderLineSnapshot({...item,qty}));
 }
 check(lines.length>0&&lines.length<=100,'至少保留一款貨品（最多100款）；如不再購買請取消訂單');
 const fee=cents(feeValue||'0',true),total=lines.reduce((n,l)=>n+l.qty*l.price,fee);
 check(Number.isSafeInteger(total)&&total>0&&total<=99999999999,'請核對訂單金額');
 if(reason==='部分取消')check(fee===o.fee&&lines.length<=o.lines.length&&lines.every(l=>old.has(l.id)&&l.qty<=old.get(l.id).qty)&&total<o.total,'請減少至少一件貨品並保留原運費');
 check(fee!==o.fee||!mergeEqual(lines,o.lines),'訂單沒有變更');
 const history=o.itemChanges||[];
 o.itemChanges=[...history,{at:Math.max(now,history.at(-1)?.at||0),reason,lines:o.lines.map(orderLineSnapshot),fee:o.fee,total:o.total,actor}];
 o.lines=lines;o.fee=fee;o.total=total;return o;
}
function setProductListing(shop,ids,archived){
 check(Array.isArray(ids)&&ids.length>0&&new Set(ids).size===ids.length&&typeof archived==='boolean','請選擇貨品及上架狀態');
 const rows=ids.map(id=>shop.items.find(i=>i.id===id));check(rows.every(Boolean),'部分貨品已變更，請重新選擇');
 for(const item of rows)item.archived=archived;
 return rows.length;
}
function clearCustomerProfile(shop,id){
 const customer=(shop.customers||[]).find(c=>c.id===id);check(customer,'找不到客戶');
 check(!shop.orders.some(o=>o.customerId===id&&pending(o)),'此客戶仍有未完成訂單，請先處理');
 return saveCustomer(shop,id,{name:'已清除客戶',tags:'',instagram:'',phone:'',email:'',note:'',shippingName:'',shippingAddress:'',archived:true});
}
function setProductPrices(shop,prices){
 const rows=Object.entries(prices);check(rows.length,'請輸入至少一款貨品的售價');
 const items=rows.map(([id,value])=>({item:shop.items.find(i=>i.id===id),price:cents(value)}));check(items.every(x=>x.item),'部分貨品已變更，請重新選擇');
 for(const x of items)x.item.price=x.price;
 return items.length;
}
function previewCustomerCSV(shop,source,mapping){
 const stage={id:shop.id,customers:[]},seen=new Set(),lines=[];
 let errors=0,duplicates=0;
 for(const c of shop.customers||[])for(const key of customerKeys(c))seen.add(key);
 source.rows.forEach((row,i)=>{
  const prefix='第 '+source.lineNumbers[i]+' 行 · ';
  try{
   check(row.length===source.columns.length,'欄數與標題不符');
   const fields=Object.fromEntries(Object.entries(mapping).filter(([,v])=>v!=='').map(([k,v])=>[k,row[Number(v)].replace(/^'(?='*\s*[=+@-])/,'')]));
   check((shop.customers||[]).length+stage.customers.length<10000,'客戶數量已達上限');
   const c=saveCustomer(stage,null,fields),keys=customerKeys(c),similar=keys.some(key=>seen.has(key));
   if(similar)duplicates++;
   for(const key of keys)seen.add(key);
   lines.push(prefix+c.name+(similar?' · 疑似重複，請核對':''));
  }catch(e){errors++;lines.push(prefix+e.message)}
 });
 return {customers:stage.customers,lines,errors,duplicates};
}
function customerCSV(shop){
 return [['客戶編號','名稱','Instagram','電話','電郵','常用收件人','常用寄件地址','備註','狀態'],...(shop.customers||[]).map(x=>[x.id,x.name,x.instagram,x.phone,x.email,x.shippingName||'',x.shippingAddress||'',x.note,x.archived?'已封存':'使用中'])];
}
function dispatchBatch(shop,entries){
 check(Array.isArray(entries)&&entries.length>=1&&entries.length<=100&&new Set(entries.map(e=>e.id)).size===entries.length,'請選擇 1 至 100 張不同訂單');
 const totals=new Map();
 const rows=entries.map(e=>{
  const o=shop.orders.find(x=>x.id===e.id);check(o&&readyToDispatch(o),'部分訂單未能交付，請重新核對');
  const tracking=o.ship==='自取'?'':clean(e.tracking,80);
  for(const line of o.lines)totals.set(line.id,(totals.get(line.id)||0)+line.qty);
  return {id:o.id,tracking};
 });
 for(const [id,qty] of totals){const item=shop.items.find(i=>i.id===id);check(item&&item.stock>=qty,'現貨不足，未有交付任何訂單')}
 for(const row of rows)transition(shop,row.id,'send',row.tracking);
 return rows.length;
}
function transition(d,id,action,value=''){
let o=d.orders.find(v=>v.id===id);check(o,'找不到訂單')
check(o.paymentVersion!==1||!['pay','refund','cancel'].includes(action),'此訂單須透過付款事件處理');
let add=(n,note)=>d.money.unshift({id:uid(),order:id,date:day(),amount:n,note,method:o.method,methodId:o.methodId||null,at:Date.now()})
if(action==='pay'){check(o.state==='unpaid'||o.state==='hold'&&o.until>Date.now(),'留貨已失效或已收款');check(paymentCashClear(d,o),'此訂單已有關聯收支，請先核對帳簿，切勿重複收款');o.method=clean(value,120);o.methodId=d.methods.find(m=>m.type+' · '+m.label===o.method)?.id||null;o.state='paid';add(o.total,'訂單收款 '+orderNo(o))}
else if(action==='convert'){check(o.state==='hold'&&o.until>Date.now(),'留貨已失效');o.state='unpaid'}
else if(action==='cancel'){check(['hold','unpaid'].includes(o.state));o.state='cancelled'}
else if(action==='send'){check(readyToDispatch(o),'尚未收清款項或貨品未分配齊全');if(o.ship!=='自取')o.tracking=clean(value,80)
for(let l of o.lines){let i=d.items.find(x=>x.id===l.id);check(i&&i.stock>=l.qty,'庫存不足');i.stock-=l.qty;movement(d,i,-l.qty,'交付 '+orderNo(o))}
o.state='sent'}
else if(action==='refund'){check(['sent','paid'].includes(o.state));check(refundCashMatches(d,o),'此訂單的帳簿實收餘額與訂單金額不符，請先核對入帳及退款紀錄');if(o.state==='sent'&&value==='yes'){check(immediateRefundRestock(d,o),'未能核對交付及可回補數量，請選擇只記錄退款')
for(let l of o.lines){let i=d.items.find(v=>v.id===l.id);i.stock+=l.qty;movement(d,i,l.qty,'退貨 '+id)}}o.state='refunded';add(-o.total,'全額退款 '+orderNo(o))}
else if(action==='return')restockReturn(d,o,value)
else if(action==='erase'){check(!pending(o));o.address=null;o.customer='已刪除';delete o.internalHistory;o.tracking='';delete o.customerId;delete o.portal}
else throw Error('未知操作')}
function csv(rows){return '\ufeff'+rows.map(row=>row.map(v=>'"'+(typeof v==='string'&&/^'*\s*[=+\-@]/.test(v)?"'":'')+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')}
function readCSV(s,lineNumbers=null){
let rows=[],r=[],v='',mode='start',line=1,startLine=1;s=s.replace(/^\uFEFF/,'')
function field(){r.push(v);v='';mode='start'}
function row(){field();if(r.some(x=>x.trim())){rows.push(r);if(lineNumbers)lineNumbers.push(startLine)}r=[]}
for(let j=0;j<s.length;j++){let ch=s[j]
if(mode==='quoted'){if(ch==='"'){if(s[j+1]==='"'){v+='"';j++}else mode='closed'}else{v+=ch;if(ch==='\r'||ch==='\n'&&s[j-1]!=='\r')line++}continue}
if(ch===','){field();continue}
if(ch==='\r'||ch==='\n'){row();if(ch==='\r'&&s[j+1]==='\n')j++;line++;startLine=line;continue}
if(ch==='"'){check(mode==='start','CSV 引號位置不正確');mode='quoted';continue}
check(mode!=='closed','CSV 引號後有不正確字元');mode='plain';v+=ch}
check(mode!=='quoted','CSV 引號不完整');if(r.length||v||mode!=='start')row();return rows}
const header=['SKU','名稱','顏色','尺碼','售價','成本','現貨','低庫存線']
const specHeader=[...header,...Array.from({length:6},(_,n)=>['規格'+(n+1)+'名稱','規格'+(n+1)+'內容']).flat()]
const listingHeader='上架狀態';
const costKnownHeader='成本已核實';
function parseCostKnownFlag(value){const v=String(value??'').trim();check(!v||v==='是'||v==='否','成本已核實只可填「是」或「否」');return v==='是'?true:v==='否'?false:undefined}
const importHeader=[...specHeader,listingHeader,costKnownHeader];
const listingValue=archived=>archived?'已下架':'上架中';
function parseListing(value){check(value==='上架中'||value==='已下架','上架狀態只可填「上架中」或「已下架」');return value==='已下架'}
function productCSV(items){
 const base=items.some(i=>Object.hasOwn(i,'specs'))?specHeader:header;
 const hasListing=items.some(i=>Object.hasOwn(i,'archived'));
 const columns=[...base,...(hasListing?[listingHeader]:[]),costKnownHeader]
 return [columns,...items.map(i=>{
  const named=Object.hasOwn(i,'specs')
  const row=[i.sku,i.name,named?'':i.color,named?'':i.size,i.price/100,i.cost/100,i.stock,i.low]
  if(named)for(const pair of i.specs)row.push(pair.label,pair.value)
  while(row.length<base.length)row.push('')
  if(hasListing)row.push(listingValue(i.archived));
 row.push(i.costKnown===true?'是':'否');
  return row
 })]
}
function loadCSV(d,text,pro){
 let rows=readCSV(text),columns=rows.shift();
 const hasCostKnown=columns?.at(-1)===costKnownHeader,deck=hasCostKnown?columns.slice(0,-1):columns;
 const hasListing=deck?.at(-1)===listingHeader,base=hasListing?deck.slice(0,-1):deck;
 check((mergeEqual(base,header)||mergeEqual(base,specHeader))&&rows.length,'請使用下載的貨品 CSV 格式')
 let used=new Set()
 for(let r of rows){
  check(r.length===columns.length,'每行欄數須與標題相同')
  const cells=r.map(v=>v.replace(/^'(?='*\s*[=+@-])/,''))
  let [sku,name,color,size,price,cost,stock,low]=cells.slice(0,8).map(v=>v.trim())
  const variant={color,size}
  if(base.length>8){
   if(color||size)check(cells.slice(8,base.length).every(v=>!v.trim()),'顏色及尺碼欄不可與自訂規格同時填寫')
   else{
    variant.specs=[]
    for(let j=8;j<base.length;j+=2){
     const label=cells[j],value=cells[j+1]
     if(label||value)variant.specs.push({label,value})
    }
   }
  }
  let listing='',flag;
  if(hasListing)listing=cells[base.length].trim();
  if(hasCostKnown)flag=parseCostKnownFlag(cells[base.length+(hasListing?1:0)]);
  sku=sku.toUpperCase();check(!used.has(sku),'匯入檔案有重複貨號');used.add(sku)
  let old=d.items.find(i=>i.sku===sku),costVal=cents(cost,true),itemId=old?.id||uid();
  if(flag===true)check(costVal===0,'「成本已核實」只適用於成本 0');
  upsert(d,{id:itemId,sku,name,...variant,price:cents(price),cost:costVal,stock:integer(stock),low:integer(low),img:old?.img||'',...(listing?{archived:parseListing(listing)}:{})},pro)
  const saved=d.items.find(i=>i.id===itemId);
  if(flag===true)saved.costKnown=true;else delete saved.costKnown;
 }
 return rows.length
}


// Map merchant CSV headers without mutating the shop until confirmation.
const importRequired=[0,1,4,6];
const importAliases=[
 ['貨號','商品編號','sku','code','product code','item code'],
 ['貨名','商品名稱','產品名稱','name','product','product name','item'],
 ['顏色','颜色','colour','color'],['尺寸','尺碼','size'],
 ['價格','價錢','單價','price','selling price','sale price','售價hk$'],
 ['入貨價','成本價','cost','unit cost'],['庫存','數量','stock','quantity','qty','on hand'],
 ['低庫存','補貨線','reorder level','low stock','min stock']
];
function parseImportCSV(text){
 const lineNumbers=[],rows=readCSV(text,lineNumbers),columns=rows.shift();lineNumbers.shift();
 check(columns?.length&&columns.length<=100&&rows.length>0&&rows.length<=1000,'CSV 須有標題及 1–1000 筆資料，最多 100 欄');
 return {columns,rows,lineNumbers};
}
function importErrorCSV(source,result){
 const rejected=result.rows.filter(row=>row.status==='error'||row.status==='duplicate');
 const width=Math.max(source.columns.length,...rejected.map(row=>source.rows[row.row-1].length));
 return [['原 CSV 起始行','資料筆數','錯誤原因',...Array.from({length:width},(_,i)=>'原欄位 '+(i+1)+'：'+(source.columns[i]||'未命名'))],...rejected.map(row=>[source.lineNumbers?.[row.row-1]??'',row.row,row.error,...Array.from({length:width},(_,i)=>source.rows[row.row-1][i]??'')])];
}
function guessImportMapping(columns){
 const norm=s=>s.normalize('NFKC').trim().toLowerCase();
 const used=new Set();
 return importHeader.map((label,i)=>{
  const options=[label,...(importAliases[i]||[])].map(norm);
  const found=columns.findIndex((c,j)=>!used.has(j)&&options.includes(norm(c)));
  if(found>=0)used.add(found);return found;
 });
}
function previewImport(d,source,mapping,pro,stockMode='replace'){
 check(stockMode==='replace'||stockMode==='add','請選擇現有貨號的庫存更新方式');
 check(Array.isArray(mapping)&&mapping.length>=specHeader.length&&mapping.length<=importHeader.length&&mapping.every(i=>Number.isInteger(i)&&i>=-1&&i<source.columns.length),'請檢查欄位對應');
 mapping=[...mapping];while(mapping.length<importHeader.length)mapping.push(-1);
 check(importRequired.every(i=>mapping[i]>=0),'貨號、名稱、售價及現貨必須對應欄位');
 const selected=mapping.filter(i=>i>=0);check(new Set(selected).size===selected.length,'同一 CSV 欄不可對應兩個欄位');
 check(mapping[21]<0||mapping[5]>=0,'「成本已核實」須同時對應成本欄');
 check((mapping[2]>=0)===(mapping[3]>=0),'顏色與尺碼須一起對應');
 for(let i=8;i<specHeader.length;i+=2)check((mapping[i]>=0)===(mapping[i+1]>=0),'自訂規格名稱與內容須一起對應');
 const stage=structuredClone(d),results=[],counts=new Map();
 const decode=v=>(v??'').replace(/^'(?='*\s*[=+@-])/,'').trim();
 const value=(row,i)=>mapping[i]<0?undefined:decode(row[mapping[i]]);
 for(const row of source.rows){const sku=(value(row,0)||'').toUpperCase();if(sku)counts.set(sku,(counts.get(sku)||0)+1)}
 for(const [index,row] of source.rows.entries()){
  const sku=(value(row,0)||'').toUpperCase(),name=value(row,1)||'',before=d.items.find(i=>i.sku===sku);
  const result={row:index+1,sku,name,beforeId:before?.id??null,status:'error',error:''};results.push(result);
  try{
   check(row.length===source.columns.length,'欄數與標題不同');check(sku,'貨號不可留空');
   if(counts.get(sku)>1){result.status='duplicate';result.error='匯入檔案內重複貨號；請保留一筆';continue}
   const numberField=(index,parse,fallback)=>{
    try{return parse(value(row,index)??fallback)}
    catch(e){throw Error(header[index]+'（第 '+(mapping[index]+1)+' 欄）：'+e.message)}
   };
   const inputStock=numberField(6,integer);
   const stock=before&&stockMode==='add'?before.stock+inputStock:inputStock;
   check(stock<=999999,'匯入後的現貨不可超過 999,999 件');
   const costValue=numberField(5,v=>cents(v,true),String((before?.cost||0)/100));
   const item={...(before||{}),id:before?.id||uid(),sku,name,price:numberField(4,cents),stock,
    cost:costValue,low:numberField(7,integer,String(before?.low||0)),img:before?.img||''};
   const flag=parseCostKnownFlag(value(row,21));
   if(flag===true)check(item.cost===0,'「成本已核實」只適用於成本 0');
   if(mapping[5]>=0||item.cost!==0){if(flag===true)item.costKnown=true;else delete item.costKnown}
   const listing=value(row,specHeader.length);
   if(listing)item.archived=parseListing(listing);
   const variantMapped=mapping[2]>=0||mapping[3]>=0||mapping.slice(8,specHeader.length).some(i=>i>=0);
   if(variantMapped||!before){
    const color=value(row,2)||'',size=value(row,3)||'',specs=[];
    for(let i=8;i<specHeader.length;i+=2){const label=value(row,i)||'',v=value(row,i+1)||'';if(label||v)specs.push({label,value:v})}
    if(color||size){check(!specs.length,'顏色及尺碼不可與自訂規格同時填寫');item.color=color;item.size=size;delete item.specs}
    else Object.assign(item,specFields(specs));
   }
   upsert(stage,item,pro);
   result.status=before?'update':'new';result.beforeStock=before?.stock??null;result.inputStock=inputStock;result.afterStock=item.stock;
   result.beforePrice=before?.price??null;result.afterPrice=item.price;
   result.beforeCost=before?.cost??null;result.afterCost=item.cost;
   result.beforeLow=before?.low??null;result.afterLow=item.low;
   result.beforeName=before?.name??null;result.afterName=item.name;
   result.beforeArchived=before?!!before.archived:null;result.afterArchived=!!item.archived;
   result.beforeSpec=before?[before.color,before.size].filter(Boolean).join(' · '):null;
   result.afterSpec=[item.color,item.size].filter(Boolean).join(' · ');
  }catch(e){result.error=e.message||'資料格式有誤'}
 }
 const totals={new:0,update:0,duplicate:0,error:0};for(const row of results)totals[row.status]++;
 return {data:totals.duplicate||totals.error?null:stage,rows:results,totals};
}

function publicOrders(d,now=Date.now()){
 return d.orders.filter(o=>o.portal&&o.portal.expires>now&&o.customer!=='已刪除').map(o=>({token:o.portal.token,expires:Math.floor(o.portal.expires/1000),order:orderNo(o),shop:d.name,state:o.state,until:Math.floor(o.until/1000),ship:o.ship,total:o.total,tracking:o.state==='sent'?o.tracking||'':'',lines:o.lines.map(l=>({name:l.name,color:l.color,size:l.size,qty:l.qty,price:l.price}))}));
}
function inventoryInsights(d,now=Date.now()){
 const dates=Array.from({length:28},(_,i)=>day(now-(27-i)*86400000)),idx=new Map(dates.map((x,i)=>[x,i])),series=new Map(),paid=recognitionDates(d);
 for(const o of d.orders)if(['paid','sent'].includes(o.state)&&idx.has(paid.get(o.id)))for(const l of o.lines){let a=series.get(l.id);if(!a)series.set(l.id,a=Array(28).fill(0));a[idx.get(paid.get(o.id))]+=l.qty;}
 const shopStart=d.orders.reduce((v,o)=>Math.min(v,o.at||now),now);
 return d.items.filter(i=>!i.archived).map(i=>{
  const a=series.get(i.id)||Array(28).fill(0),observed=Math.max(1,Math.min(28,Math.floor((now-(i.createdAt||shopStart))/86400000)+1)),sold=a.reduce((x,y)=>x+y,0),daysSold=a.filter(x=>x>0).length;
  const lead=i.leadDays??7,buffer=i.bufferDays??3,inbound=i.inbound??0,available=Math.max(0,free(d,i)),reliable=observed>=14&&daysSold>=3;
  const daily=reliable?sold/observed:null,forecast=daily===null?null:Math.ceil(daily*7),target=Math.max(i.low||0,daily===null?0:Math.ceil(daily*(lead+buffer))),suggested=Math.max(0,target-available-inbound),cover=daily>0?available/daily:null;
  return {id:i.id,sold,observed,daysSold,daily,forecast,target,suggested,cover,available,inbound,lead,buffer,cost:suggested&&!confirmedCost(i)?null:suggested*i.cost,confidence:reliable?'rule-based':'insufficient',slow:observed>=28&&sold===0&&available>0};
 }).sort((a,b)=>Number(b.suggested>0)-Number(a.suggested>0)||(a.cover??Infinity)-(b.cover??Infinity)||b.cost-a.cost);
}
const merchantActorLabel=row=>row.merchantActorV1?.name||'未記錄';
function applyMerchantStamp(data,stamp){
 check(stamp.actor&&typeof stamp.actor.id==='string'&&typeof stamp.actor.name==='string','未能核對經手人紀錄');
 for(const key of ['orders','money']){
  const ids=new Set(stamp[key]);let count=0;
  for(const row of data[key])if(ids.has(row.id)){row.merchantActorV1={...stamp.actor};count++}
  check(count===ids.size,'未能核對經手人紀錄');
 }
 check(Number.isSafeInteger(stamp.moves)&&stamp.moves>=0&&stamp.moves<=data.moves.length,'未能核對庫存經手人');
 for(const row of data.moves.slice(0,stamp.moves))row.merchantActorV1={...stamp.actor};
 return data;
}
function merchantDay(shop,date){
 const range=reportDateRange(date,date),groups=new Map();
 const blank=()=>({created:0,sales:0,units:0,revenue:0n,received:0n,refunds:0n,manualIn:0n,manualOut:0n});
 const totals=blank();
 const group=row=>{
  const id=row.merchantActorV1?.id||'unknown';
  if(!groups.has(id))groups.set(id,{id,names:new Set(),...blank()});
  const g=groups.get(id);g.names.add(merchantActorLabel(row));return g;
 };
 const add=(row,key,value)=>{group(row)[key]+=value;totals[key]+=value};
 for(const o of shop.orders)if(day(o.at)===date&&['unpaid','paid','sent'].includes(o.state))add(o,'created',1);
 for(const o of reportableOrders(shop,range)){
  add(o,'sales',1);add(o,'units',o.lines.reduce((n,l)=>n+l.qty,0));add(o,'revenue',BigInt(o.total-o.fee));
 }
 for(const m of effectiveMoney(shop))if(m.date===date){
  const value=BigInt(m.amount);
  add(m,m.order?(value>0n?'received':'refunds'):(value>0n?'manualIn':'manualOut'),value>0n?value:-value);
 }
 return {date,...totals,groups:[...groups.values()].map(g=>({...g,names:[...g.names]}))};
}

// Presentation clock only: authoritative trade validation remains server-side.
function sampleShopClock(owner,serverTime,mono=globalThis.performance?.now?.()){
 if(owner&&Number.isSafeInteger(serverTime)&&serverTime>0&&Number.isFinite(mono))
  owner.shopClock={serverTime,mono};
}
function shopClockNow(owner,mono=globalThis.performance?.now?.(),wall=Date.now()){
 const anchor=owner?.shopClock;
 return anchor&&Number.isFinite(mono)&&mono>=anchor.mono?anchor.serverTime+Math.floor(mono-anchor.mono):wall;
}
const knownHoldDeadline=o=>Number.isSafeInteger(o.until)&&o.until>0;
function followUpTimeKey(shop,now){
 return day(now)+'|'+shop.orders.filter(o=>o.state==='hold').map(o=>o.id+':'+(!knownHoldDeadline(o)?'unknown':o.until<=now?'expired':o.until<=now+86400000?'urgent':'due')).join('|');
}
function dailyWork(shop,now=Date.now()){
 const today=day(now),deadline=now+24*3600000;
 const byCreated=(a,b)=>a.at-b.at||a.id.localeCompare(b.id);
 const holds=shop.orders.filter(o=>o.state==='hold').sort((a,b)=>(knownHoldDeadline(a)?a.until:Infinity)-(knownHoldDeadline(b)?b.until:Infinity)||byCreated(a,b));
 const undated=holds.filter(o=>!knownHoldDeadline(o)),due=holds.filter(o=>!knownHoldDeadline(o)||o.until>now),expired=shop.orders.filter(o=>o.state==='expired'||o.state==='hold'&&knownHoldDeadline(o)&&o.until<=now).sort((a,b)=>(b.until||0)-(a.until||0)||byCreated(a,b)),unpaid=shop.orders.filter(o=>o.state==='unpaid').sort(byCreated);
 const paid=shop.orders.filter(readyToDispatch).sort(byCreated);
 const shipping=paid.filter(o=>o.ship!=='自取'),pickup=paid.filter(o=>o.ship==='自取');
 const cash=effectiveMoney(shop).filter(m=>m.date===today),total=(a,f)=>a.reduce((n,x)=>n+f(x),0);
 const received=total(cash,m=>Math.max(0,m.amount)),spent=total(cash,m=>Math.max(0,-m.amount));
 const ledger=new Map(),known=new Set(shop.orders.map(o=>o.id)),orphan=[];
 for(const m of effectiveMoney(shop))if(m.order){if(!known.has(m.order)){orphan.push(m.id);continue}let x=ledger.get(m.order)||{in:0,out:0};if(m.amount>0)x.in+=m.amount;else x.out-=m.amount;ledger.set(m.order,x)}
 const reversedOrders=new Set(shop.money.filter(m=>m.paymentEvent==="reversal").map(m=>m.order));
 const discrepancies=shop.orders.flatMap(o=>{let x=ledger.get(o.id)||{in:0,out:0};if(o.paymentVersion===1){const valid=(x.in>0||reversedOrders.has(o.id))&&x.in<=o.total&&x.out>=0&&x.out<=x.in&&({unpaid:x.in<o.total&&!x.out,paid:x.in===o.total&&!x.out,sent:x.in===o.total&&x.out<x.in,refunded:x.in===o.total&&x.out===x.in,cancelled:x.in<o.total&&x.out===x.in}[o.state]);return valid?[]:[{id:o.id,number:orderNo(o),received:x.in,refunded:x.out,expectIn:o.total,expectOut:0}]}let expectIn=['paid','sent','refunded'].includes(o.state)?o.total:0,expectOut=o.state==='refunded'?o.total:0;return x.in!==expectIn||x.out!==expectOut?[{id:o.id,number:orderNo(o),received:x.in,refunded:x.out,expectIn,expectOut}]:[]});
 return {today,due,undated,expired,unpaid,urgent:due.filter(o=>knownHoldDeadline(o)&&o.until<=deadline),shipping,pickup,received,spent,net:received-spent,awaiting:total([...due,...unpaid],o=>o.paymentVersion===1?Math.max(0,o.total-(ledger.get(o.id)?.in||0)):o.total),newOrders:shop.orders.filter(o=>day(o.at)===today).length,discrepancies,orphan};
}
function pickingList(shop,mode='all'){
 const rows=new Map(),orders=shop.orders.filter(o=>readyToDispatch(o)&&(mode==='all'||(mode==='pickup'?o.ship==='自取':o.ship!=='自取')));
 for(const o of orders)for(const l of o.lines){
  // Group by historical SKU and variant fields, not display name alone.
  const key=JSON.stringify([l.id,l.sku,l.name,l.color,l.size]);
  let x=rows.get(key);if(!x){x={sku:l.sku,name:l.name,color:l.color,size:l.size,qty:0,orders:[]};rows.set(key,x)}
  x.qty+=l.qty;x.orders.push(orderNo(o));
 }
 return {orderCount:orders.length,rows:[...rows.values()].sort((a,b)=>a.sku.localeCompare(b.sku)||a.name.localeCompare(b.name)),units:[...rows.values()].reduce((n,x)=>n+x.qty,0)};
}

function validateMergedShop(d){
 const items=new Map(),skus=new Set(),variants=new Set(),orders=new Set(),numbers=new Set(),codes=new Set();
 for(const i of d.items){
  check(Number.isSafeInteger(i.stock)&&i.stock>=held(d,i.id)&&i.stock<=999999,'合併後庫存不足或超出上限')
  validateVariant(i)
  const key=variantKey(i)
  check(!items.has(i.id)&&!skus.has(i.sku)&&!variants.has(key),'合併後出現重複貨品')
  cleanSkuHistory(i.skuHistory)
  const ownCodes=skuCodeSet(i)
  check(new Set(ownCodes).size===ownCodes.length&&!ownCodes.some(code=>codes.has(code)),'合併後出現重複貨號或條碼')
  ownCodes.forEach(code=>codes.add(code))
  items.set(i.id,i);skus.add(i.sku);variants.add(key)
 }
 for(const o of d.orders){
  check(!orders.has(o.id)&&!numbers.has(orderNo(o)),'合併後訂單重複');orders.add(o.id);numbers.add(orderNo(o))
  for(const l of o.lines){
   validateVariant(l)
   const item=items.get(l.id)
   if(pending(o))check(item&&sameVariant(item,l),'合併後未完成訂單的貨品或規格有變，請核對後重試')
  }
 }
}

function allocate(n,id,pro){
 let p=n.pre.find(x=>x.id===id)
 check(p&&!p.order,'這筆預訂已處理')
 let o=place(n,{[p.item]:p.qty},{ship:'自取',customer:p.customer,method:'待確認',hours:24,fee:0},pro)
 p.order=o.id;return o
}
