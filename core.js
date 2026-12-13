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
const pending=o=>o.state==='hold'||o.state==='paid'
const methodId=(d,label)=>d.methods.find(m=>m.type+' · '+m.label===label)?.id||null
function held(d,id){return d.orders.reduce((n,o)=>n+(pending(o)?o.lines.reduce((a,l)=>a+(l.id===id?l.qty:0),0):0),0)}
const free=(d,i)=>i.stock-held(d,i.id)
function movement(d,i,delta,reason){d.moves.unshift({at:Date.now(),itemId:i.id,sku:i.sku,delta,after:i.stock,reason})}
function upsert(d,i,pro){
let old=d.items.find(v=>v.id===i.id)
i.sku=clean(i.sku,40).toUpperCase();i.name=clean(i.name,60);i.color=clean(i.color,40);i.size=clean(i.size,30)
check(!d.items.some(v=>v.id!==i.id&&v.sku===i.sku),'SKU 已有記錄')
check(!d.items.some(v=>v.id!==i.id&&v.name===i.name&&v.color===i.color&&v.size===i.size),'同款同色同尺碼已存在，請修改原貨品')
check(Number.isSafeInteger(i.price)&&i.price>0&&Number.isSafeInteger(i.cost)&&i.cost>=0);integer(i.stock);integer(i.low)
check(i.stock>=held(d,i.id),'現貨不可少於留貨及待出貨數量')
if(old){check(!d.orders.some(o=>o.lines.some(l=>l.id===i.id))||old.sku===i.sku,'已有歷史訂單的 SKU 不可修改');check(!held(d,i.id)||['sku','name','color','size'].every(k=>old[k]===i[k]),'未完成訂單的款式不可更名');if(i.stock!==old.stock)movement(d,i,i.stock-old.stock,'盤點調整');Object.assign(old,i)}
else{let limit=pro&&typeof pro==='object'?(pro.limits?.items||500):pro?500:30;check(d.items.length<limit,'已達款式上限，請到授權頁查看');movement(d,i,i.stock,'初始庫存');d.items.push(i)}}
function expire(d,now=Date.now()){let n=0;for(let o of d.orders)if(o.state==='hold'&&o.until<=now){o.state='expired';n++}return n}
function place(d,cart,f,pro){
check(pro||d.serial<30,'試用版已達 30 張訂單，仍可完成舊單及匯出資料')
let lines=Object.entries(cart).map(([id,q])=>{let i=d.items.find(v=>v.id===id);let qty=integer(q,1,9999);check(i&&free(d,i)>=qty,'可售庫存不足');return {id,qty,sku:i.sku,name:i.name,color:i.color,size:i.size,price:i.price,cost:i.cost}})
check(lines.length>0,'請先選擇貨品')
let address=null
if(f.ship!=='自取'){address={name:clean(f.receiver),tel:clean(f.tel,24),where:clean(f.where,240)}
check(/^\+?[\d() -]{8,24}$/.test(address.tel)&&address.tel.replace(/\D/g,'').length>=8,'請核對電話號碼')}
let fee=cents(f.fee||'0',true),total=lines.reduce((a,l)=>a+l.qty*l.price,fee);check(Number.isSafeInteger(total)&&total<=99999999999,'請拆分為較小訂單')
let o={id:'TM-'+String(++d.serial).padStart(5,'0'),at:Date.now(),customer:clean(f.customer),ship:f.ship,address,fee,total,until:Date.now()+integer(f.hours,1,720)*3600000,state:'hold',lines,method:f.method,methodId:d.methods.find(m=>m.type+' · '+m.label===f.method)?.id||null,tracking:''}
d.orders.unshift(o);return o}
function transition(d,id,action,value=''){
let o=d.orders.find(v=>v.id===id);check(o,'找不到訂單')
let add=(n,note)=>d.money.unshift({id:uid(),order:id,date:day(),amount:n,note,method:o.method,methodId:o.methodId||null,at:Date.now()})
if(action==='pay'){check(o.state==='hold'&&o.until>Date.now(),'留貨已失效或已收款');o.method=clean(value,120);o.methodId=d.methods.find(m=>m.type+' · '+m.label===o.method)?.id||null;o.state='paid';add(o.total,'訂單收款')}
else if(action==='cancel'){check(o.state==='hold');o.state='cancelled'}
else if(action==='send'){check(o.state==='paid');if(o.ship!=='自取')o.tracking=clean(value,80)
for(let l of o.lines){let i=d.items.find(x=>x.id===l.id);check(i&&i.stock>=l.qty,'庫存不足');i.stock-=l.qty;movement(d,i,-l.qty,'交付 '+id)}
o.state='sent'}
else if(action==='refund'){check(['sent','paid'].includes(o.state));if(o.state==='sent'&&value==='yes'){for(let l of o.lines){let i=d.items.find(v=>v.id===l.id);check(i&&i.stock+l.qty<=999999,'退貨後庫存超出上限')}
for(let l of o.lines){let i=d.items.find(v=>v.id===l.id);i.stock+=l.qty;movement(d,i,l.qty,'退貨 '+id)}}o.state='refunded';add(-o.total,'全額退款')}
else if(action==='erase'){check(!pending(o));o.address=null;o.customer='已刪除';o.tracking=''}
else throw Error('未知操作')}
function csv(rows){return '\ufeff'+rows.map(row=>row.map(v=>'"'+(typeof v==='string'&&/^[\s\uFEFF]*[=+\-@]/.test(v)?"'":'')+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')}
function readCSV(s){
let rows=[],r=[],v='',mode='start';s=s.replace(/^\uFEFF/,'')
function field(){r.push(v);v='';mode='start'}
function row(){field();if(r.some(x=>x.trim()))rows.push(r);r=[]}
for(let j=0;j<s.length;j++){let ch=s[j]
if(mode==='quoted'){if(ch==='"'){if(s[j+1]==='"'){v+='"';j++}else mode='closed'}else v+=ch;continue}
if(ch===','){field();continue}
if(ch==='\r'||ch==='\n'){row();if(ch==='\r'&&s[j+1]==='\n')j++;continue}
if(ch==='"'){check(mode==='start','CSV 引號位置不正確');mode='quoted';continue}
check(mode!=='closed','CSV 引號後有不正確字元');mode='plain';v+=ch}
check(mode!=='quoted','CSV 引號不完整');if(r.length||v||mode!=='start')row();return rows}
const header=['SKU','名稱','顏色','尺碼','售價','成本','現貨','低庫存線']
function loadCSV(d,text,pro){
let rows=readCSV(text);check(rows.shift()?.join(',')===header.join(',')&&rows.length,'請使用下載的商品 CSV 格式')
let used=new Set()
for(let r of rows){check(r.length===8,'每行須有八欄');let [sku,name,color,size,price,cost,stock,low]=r.map(v=>v.replace(/^'(?=\s*[=+@-])/,'').trim())
sku=sku.toUpperCase();check(!used.has(sku),'CSV 有重複 SKU');used.add(sku)
let old=d.items.find(i=>i.sku===sku);upsert(d,{id:old?.id||uid(),sku,name,color,size,price:cents(price),cost:cents(cost,true),stock:integer(stock),low:integer(low),img:old?.img||''},pro)}return rows.length}

function allocate(n,id,pro){
 let p=n.pre.find(x=>x.id===id)
 check(p&&!p.order,'這筆預訂已處理')
 let o=place(n,{[p.item]:p.qty},{ship:'自取',customer:p.customer,method:'待確認',hours:24,fee:0},pro)
 p.order=o.id;return o
}
