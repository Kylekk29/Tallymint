const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const core=fs.readFileSync('core.js','utf8').replace('__PUBLIC__','{}')
const context={crypto,TextEncoder,TextDecoder,structuredClone}
vm.runInNewContext(core,context)
const {blank,upsert,place,transition,validateMergedShop,merge3,csv,productCSV,loadCSV,specFields,orderAmendmentBlockReason,saveCustomer,setCustomerArchived}=context
const pair=(label,value)=>({label,value})
const json=x=>JSON.parse(JSON.stringify(x))
const legacy={id:'a',sku:'A',name:'茶',color:'紅',size:'M',price:2200,cost:430,stock:8,low:2,img:''}
const named={...legacy,id:'b',sku:'B',specs:[pair('口味','桂花'),pair('Weight','25g')]}
const basic={...legacy,id:'c',sku:'C',specs:[]}
const order={ship:'自取',customer:'sample',method:'FPS',hours:1}

assert.deepEqual(json(specFields([])),{color:'',size:'',specs:[]})
assert.equal(specFields([pair(' 茶種 ',' 烏龍 ')]).color,'茶種：烏龍')
const max=Array.from({length:6},(_,i)=>pair('A'.repeat(15)+i,'茶'.repeat(40)))
const full=specFields(max)
assert.equal(full.color.length,177)
assert.equal(full.size.length,177)
assert.equal(full.size.split(' · ')[0],max[3].label+'：'+max[3].value)
for(const bad of [null,{},[...max,pair('a','b')],[null],[{}],[pair(' ','a')],[pair('a','')],
 [pair('a',false)],[pair('a','b\n')],[pair('a','\x7f')],[pair('a','\x9f')],
 [pair('a'.repeat(17),'b')],[pair('a','b'.repeat(41))],[pair('Kg','1'),pair('kg','2')],
 [{label:'Unit',value:'Box',extra:'x'}]])assert.throws(()=>specFields(bad))

const d=blank('Test')
for(const item of [legacy,named,basic])upsert(d,structuredClone(item))
const duplicate=specs=>upsert(d,{...legacy,id:'x',sku:'X',specs})
assert.throws(()=>duplicate([]),/相同規格/)
assert.throws(()=>duplicate([pair('尺碼','M'),pair('顏色','紅')]),/相同規格/)
assert.throws(()=>duplicate([pair('WEIGHT','25g'),pair('口味','桂花')]),/相同規格/)
assert.throws(()=>upsert(d,{...legacy,size:''}))

const o=place(d,{a:1,b:1,c:1},order)
assert.equal(Object.hasOwn(o.lines[0],'specs'),false)
assert.deepEqual(json(o.lines[2].specs),[])
assert.notEqual(d.items[1].specs[0],o.lines[1].specs[0])
const edit=()=>upsert(d,{...named,specs:[...named.specs].reverse()})
assert.throws(edit,/未完成/)
transition(d,o.id,'pay','FPS')
assert.throws(edit,/未完成/)
transition(d,o.id,'send')
edit()
assert.deepEqual(json(o.lines[1].specs),named.specs)
const oldSku=o.lines[1].sku;assert.throws(()=>upsert(d,{...named,sku:'X'}),/不可修改/);assert.equal(d.items[1].sku,'B');assert.equal(o.lines[1].sku,oldSku);assert.match(orderAmendmentBlockReason(d,o),/已收款/);
validateMergedShop(d)

const local=structuredClone(d),remote=structuredClone(d)
place(local,{b:1},order)
upsert(remote,structuredClone(named))
assert.throws(()=>validateMergedShop(merge3(d,local,remote)),/規格/)
const corrupt=structuredClone(d)
corrupt.orders[0].lines[1].color='invalid'
assert.throws(()=>validateMergedShop(corrupt),/規格/)
const doubled=structuredClone(d)
doubled.items.push({...doubled.items[1],id:'new',sku:'NEW'})
assert.throws(()=>validateMergedShop(doubled),/重複貨品/)

const legacyRows=productCSV([legacy])
assert.equal(legacyRows[0].length,9)
const imported=blank('Import')
loadCSV(imported,csv(legacyRows))
assert.equal(Object.hasOwn(imported.items[0],'specs'),false)
upsert(d,{...legacy,id:'d',sku:'D',specs:[pair('=標籤',"'=SUM(1,2)"),pair('圖案','花"朵'),...max.slice(2)]})
const rows=productCSV(d.items)
assert.equal(rows[0].length,21)
assert.match(csv(rows),/"'=標籤"/)
loadCSV(imported,csv(rows))
assert.deepEqual(json(productCSV(imported.items)),json(rows))
assert.deepEqual(json(imported.items.map(i=>i.specs)),json(d.items.map(i=>i.specs)))
const bad=structuredClone(rows)
bad[2][2]='紅'
assert.throws(()=>loadCSV(blank('Test'),csv(bad)),/同時填寫/)
bad[2][2]=bad[2][9]=''
assert.throws(()=>loadCSV(blank('Test'),csv(bad)))
const listings=blank('Listings');
const archived={...legacy,archived:true},active={...named,archived:false};
const listingRows=productCSV([archived,active]);
assert.equal(listingRows[0].at(-2),'上架狀態');
loadCSV(listings,csv(listingRows));
assert.equal(listings.items[0].archived,true);assert.equal(listings.items[1].archived,false);
assert.deepEqual(json(productCSV(listings.items)),json(listingRows));
const onlyLegacy=blank('Legacy listings');loadCSV(onlyLegacy,csv(productCSV([archived])));
assert.equal(onlyLegacy.items[0].archived,true);assert.equal(Object.hasOwn(onlyLegacy.items[0],'specs'),false);
loadCSV(onlyLegacy,csv(productCSV([legacy])));assert.equal(onlyLegacy.items[0].archived,true);
const crm=blank('CRM');const cProfile=saveCustomer(crm,null,{name:'May'});crm.orders.push({id:'CO',customerId:cProfile.id,customer:'May',state:'unpaid',lines:[]});
assert.throws(()=>setCustomerArchived(crm,cProfile.id,true),/未完成訂單/);crm.orders[0].state='sent';setCustomerArchived(crm,cProfile.id,true);assert.equal(crm.customers[0].archived,true);setCustomerArchived(crm,cProfile.id,false);assert.equal(crm.customers[0].archived,false);
console.log('PASS customer archive guard and restore');
const reasoned=blank('Reasoned');upsert(reasoned,{id:'r',sku:'R',name:'Bag',specs:[],price:100,cost:0,stock:5,low:1,img:''});
upsert(reasoned,{...structuredClone(reasoned.items[0]),stock:3},undefined,'盤點發現少兩件');
assert.equal(reasoned.moves[0].reason,'盤點調整：盤點發現少兩件');assert.equal(reasoned.moves[0].delta,-2);assert.equal(reasoned.moves[0].after,3);
assert.throws(()=>upsert(reasoned,{...structuredClone(reasoned.items[0]),stock:4},undefined,'x'.repeat(81)),/原因/);
assert.throws(()=>upsert(reasoned,{...structuredClone(reasoned.items[0]),stock:4},undefined,'bad\nreason'),/原因/);
console.log('PASS stock adjustment reason and before/after movement log');
console.log('PASS archived status CSV round trips and legacy compatibility');
console.log('PASS custom specs, duplicate identities, history locks, merged snapshots and mixed CSV round trips')
