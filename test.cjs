const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
let script=fs.readFileSync('Tallymint.html','utf8').split('<script>')[1].split('</script>')[0]
let nodes={},events={}
function el(){return {value:'',disabled:false,innerHTML:'',open:false,textContent:'',querySelector:s=>nodes[s]??=el(),showModal(){this.open=true},close(){this.open=false},focus(){},select(){}}}
const document={...el(),querySelectorAll:()=>[],addEventListener(k,f){events[k]=f}}
let context={scrollY:0,crypto,console,TextEncoder,TextDecoder,structuredClone,Uint8Array,btoa,atob,document,location:{protocol:'file:'},window:{scrollTo(){}},scrollTo(){},navigator:{},setInterval(){},setTimeout(){},clearTimeout(){},assert}
vm.createContext(context)
vm.runInContext(script,context)
let checks=0
async function test(name,fn){await vm.runInContext('('+fn.toString()+')()',context);console.log('PASS',name);checks++}
;(async()=>{

await test('three-way multi-device merge and conflict preservation',()=>{
 const base={name:'Shop',items:[{id:'p1',name:'Mug',price:100,stock:5},{id:'p2',name:'Cap',price:200,stock:3}],orders:[],serial:0};
 const local=structuredClone(base),remote=structuredClone(base);
 local.items[0].name='Cup';remote.items[0].price=120;
 local.items.push({id:'p3',name:'Bag',price:300,stock:2});remote.items.push({id:'p4',name:'Bottle',price:400,stock:4});
 const merged=merge3(base,local,remote);
 assert.equal(merged.items.find(x=>x.id==='p1').name,'Cup');assert.equal(merged.items.find(x=>x.id==='p1').price,120);
 assert.ok(merged.items.some(x=>x.id==='p3')&&merged.items.some(x=>x.id==='p4'));
 const conflict=structuredClone(remote);conflict.items[0].name='Thermos';
 assert.throws(()=>merge3(base,local,conflict),/同一欄位/);
 const deletion=structuredClone(base);deletion.items=deletion.items.filter(x=>x.id!=='p1');
 const edited=structuredClone(base);edited.items[0].price=111;
 assert.throws(()=>merge3(base,deletion,edited),/同一資料/);
 assert.throws(()=>merge3({address:null},{address:{where:'A'}},{address:{where:'B'}}),/同一欄位/);
});


await test('simultaneous order creation keeps unique serials',()=>{
 const base={serial:0,orders:[]};
 const shop=demoShop(),item=shop.items[0],f={ship:'自取',customer:'demo',hours:24,method:'現金'};const first=place(shop,{[item.id]:1},f,true),second=place(shop,{[item.id]:1},f,true);assert.notEqual(first.id,second.id);assert.notEqual(first.number,second.number);
 const local={serial:1,orders:[{id:'local-order',number:'TM-00001',total:100}]};
 const remote={serial:1,orders:[{id:'remote-order',number:'TM-00001',total:200}]};
 const merged=merge3(base,local,remote);
 assert.equal(merged.orders.length,2);
 assert.equal(new Set(merged.orders.map(orderNo)).size,2);
 assert.equal(merged.serial,2);
});
await test('forecast uses paid demand, excludes refunds and accounts for inbound stock',()=>{
 const s=blank('Forecast'),now=Date.now(),item={id:'x',sku:'X',name:'X',color:'Black',size:'M',stock:5,cost:100,price:300,low:2,createdAt:now-28*86400000,leadDays:7,bufferDays:3,inbound:2};s.items.push(item);
 for(let j=1;j<=28;j++){let id='o'+j,t=now-(j-1)*86400000;s.orders.push({id,at:t,state:j===28?'refunded':'sent',lines:[{id:'x',qty:2}]});s.money.push({order:id,amount:600,date:day(t)})}
 let x=inventoryInsights(s,now)[0];assert.equal(x.sold,54);assert.equal(x.forecast,14);assert.equal(x.suggested,13);assert.equal(x.cost,1300);
 s.money=[];x=inventoryInsights(s,now)[0];assert.equal(x.forecast,null);assert.equal(x.suggested,0);
});
await test('merge validation rejects overselling',()=>{
 const s=blank('Shop');s.items=[{id:'x',sku:'X',stock:1}];s.orders=[{id:'a',state:'hold',lines:[{id:'x',qty:1}]},{id:'b',state:'hold',lines:[{id:'x',qty:1}]}];assert.throws(()=>validateMergedShop(s),/庫存不足/);
});
await test('public projection excludes customer and internal fields',()=>{
 let s=demoShop(),o=s.orders[0];o.portal={token:'a'.repeat(64),expires:Date.now()+86400000};let x=publicOrders(s)[0];assert.equal(x.token,'a'.repeat(64));assert.ok(!('customer' in x)&&!('address' in x)&&!('cost' in x.lines[0]));o.portal.expires=0;assert.equal(publicOrders(s).length,0)
});
await test('sample, catalogue and variant illustrations',async()=>{
await dispatch('tab:0');assert.equal(d.items.length,19);assert.equal(d.orders.length,2);assert.equal($('#tiles').innerHTML.match(/<article/g).length,6)
assert.ok($('#tiles').innerHTML.includes('落肩棉質短袖'))
assert.equal(free(d,d.items[0]),10)
for(let x=0;x<8;x++){await dispatch('tab:'+x);assert.ok($('main').innerHTML.length>100)}
await dispatch('tab:0')
await dispatch('plus:'+d.items[1].id);assert.equal(cartTotal(),16800);await dispatch('minus:'+d.items[1].id);assert.equal(cartTotal(),0)})
await test('products, settings, reports and modal rendering',async()=>{
for(let a of ['new','login','register','restore','scan','manual','prelist','import','basket','activate','rename','method','edit:'+d.items[0].id,'variant:'+d.items[1].id,'detail:'+d.items[3].id,'order:'+d.orders[0].id,'dm:'+d.orders[0].id,'pay:'+d.orders[0].id,'refund:'+d.orders[0].id,'send:'+d.orders[0].id]){await dispatch(a)}
assert.ok($('dialog').innerHTML.length>0);closeBox()})
await test('hold, shortage, charge once, history, shipment, restock',()=>{
let s=blank('A'),x={id:'b',name:'Mug',sku:'m-1',color:'red',size:'M',stock:2,cost:100,price:1550,low:3}
upsert(s,x);let f={customer:'@cat',hours:24,ship:'自取',method:'銀行轉帳',fee:'0.50'}
let o=place(s,{b:2},f);assert.equal(free(s,x),0);assert.equal(o.address,null);assert.equal(o.total,3150)
assert.throws(()=>place(s,{b:1},f));assert.throws(()=>upsert(s,{...x,stock:1}))
transition(s,o.id,'pay','FPS');assert.equal(s.money.length,1);assert.throws(()=>transition(s,o.id,'pay','FPS'));upsert(s,{...x,price:1700});assert.equal(o.lines[0].price,1550)
transition(s,o.id,'send');assert.equal(x.stock,0);assert.equal(free(s,x),0)
transition(s,o.id,'refund','yes');assert.equal(x.stock,2);assert.equal(sum(s.money,x=>x.amount),0);assert.throws(()=>transition(s,o.id,'refund','yes'))
transition(s,o.id,'erase');assert.equal(o.customer,'已刪除')})
await test('shipping address, tracking, cancellation and timeout',()=>{
let s=demoShop(),i=s.items[0];let f={customer:'demo',hours:1,ship:'順豐送貨',method:'其他'}
assert.throws(()=>place(s,{[i.id]:1},f));f.receiver='sample';f.tel='00000000';f.where='demo pickup location';let a=place(s,{[i.id]:1},f);assert.equal(a.address.where,f.where)
transition(s,a.id,'pay','其他');assert.throws(()=>transition(s,a.id,'send',''));transition(s,a.id,'send','tracking');assert.equal(a.tracking,'tracking')
let b=place(s,{[i.id]:1},f);transition(s,b.id,'cancel');assert.equal(b.state,'cancelled')
let c=place(s,{[i.id]:1},f);expire(s,c.until+1);assert.equal(c.state,'expired');assert.throws(()=>transition(s,c.id,'pay','其他'))})
await test('CSV quotes, duplicates, formula escape and caps',()=>{
let s=blank('X');let r=csv([header,['a','=SUM(1,2)','藍"色','M',12.25,7,1,0]])
assert.ok(r.includes("'=SUM"));loadCSV(s,r);assert.equal(s.items[0].name,'=SUM(1,2)');assert.equal(s.items[0].price,1225);assert.equal(s.items[0].color,'藍"色')
assert.throws(()=>loadCSV(s,r+'\n'+r.split('\n')[1]));assert.throws(()=>cents('0.001'))
for(let j=1;j<30;j++)upsert(s,{...s.items[0],id:uid(),sku:'sku'+j,name:'sku'+j})
assert.throws(()=>upsert(s,{...s.items[0],id:uid(),sku:'Z',name:'z'}));s.serial=30;assert.throws(()=>place(s,{[s.items[0].id]:1},{customer:'x',ship:'自取',hours:1}))
upsert(s,{...s.items[0],id:uid(),sku:'Z',name:'z'},true);assert.equal(s.items.length,31)})
await test('batch waitlist allocation',()=>{
let s=demoShop();s.pre=[{id:'1',item:s.items[0].id,qty:4,customer:'@abc'}];let o=allocate(s,'1');assert.equal(free(s,s.items[0]),6);assert.throws(()=>allocate(s,'1'));assert.equal(o.state,'hold')})
await test('encrypted backup, bad password and tampering',async()=>{
let s=demoShop();s.items[0].img='data:image/jpeg;base64,AABB';s.methods=[{ref:'DEMO999'}];s.orders[0].address={where:'sample street'}
let salt=b64(random(16)),password='TEST ONLY - 1234',key=await keyFor(password,salt),file=await seal(s,key,salt,'test')
assert.ok(!JSON.stringify(file).includes('DEMO999'));let r=await decrypt(file,password);assert.equal(JSON.stringify(r.data),JSON.stringify(s))
await assert.rejects(decrypt(file,password+'!'));await assert.rejects(decrypt({...file,user:'other'},password))
await assert.rejects(decrypt({...file,blob:file.blob.slice(1)},password))})
let pair=await crypto.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},true,['sign','verify'])
context.testJwk=await crypto.subtle.exportKey('jwk',pair.publicKey);context.testSign=pair.privateKey
await test('license validation and expiry',async()=>{
Object.assign(publicJwk,testJwk);let sign=async until=>{let p=btoa(JSON.stringify({id:'aaa',until}));let sig=await crypto.subtle.sign({name:'ECDSA',hash:'SHA-256'},testSign,enc.encode(p));return 'TM1.'+p+'.'+b64(sig)}
let good=await sign(Date.now()+86400000);assert.ok(await license(good,'aaa'));assert.equal(await license(good,'bbb'),null);assert.equal(await license(good+'x','aaa'),null);assert.equal(await license(await sign(Date.now()-1),'aaa'),null)})
await test('rich dedicated demo supports local mutations without server',async()=>{location.pathname='/demo';d=demoShop();reset();assert.ok(d.items.length>=100);assert.ok(d.orders.length>=150);assert.ok(new Set(d.orders.map(o=>o.state)).size>=6);validateMergedShop(d);assert.ok(pro&&pro.limits.orders===-1);const before=d.orders.length;let i=d.items[0];await update(n=>place(n,{[i.id]:1},{ship:'自取',customer:'@demo.test',hours:24,method:'現金'},pro),'',false);assert.equal(d.orders.length,before+1);assert.equal(session,null);location.pathname='/app';d=demoShop();reset();assert.equal(pro,null);await assert.rejects(update(()=>{},'',false));delete location.pathname});
await test('customer grouping and shipping queues derive from existing orders',async()=>{let s=demoShop();let a=s.orders[0];a.customer='@Test';s.orders[1].customer='@test';let g=customerSummary(s);assert.equal(g.length,1);assert.equal(g[0].orders.length,2);assert.equal(g[0].received,a.state==='paid'?a.total:s.orders[1].total);s.orders[0].customer='已刪除';assert.equal(customerSummary(s)[0].orders.length,1);await dispatch('tab:6');assert.ok($('main').innerHTML.includes('客戶管理'));await dispatch('tab:7');assert.ok($('main').innerHTML.includes('寄件及交收'))});
await test('merge treats prototype-like keys as ordinary own properties',()=>{const base=JSON.parse('{"name":"x"}'),local=JSON.parse('{"name":"x","__proto__":{"polluted":true}}'),remote={name:'y'};const m=merge3(base,local,remote);assert.equal(m.name,'y');assert.ok(Object.prototype.hasOwnProperty.call(m,'__proto__'));assert.equal({}.polluted,undefined)});
await test('stock list and image grid are both available',async()=>{await dispatch('tab:0');q='';await dispatch('filter:all');await dispatch('stockView:list');assert.ok($('#tiles').innerHTML.includes('已預留'));assert.equal(stockRows().length,d.items.length);q='M SD-01-1';showTiles();assert.equal(stockRows().length,1);await dispatch('filter:held');assert.equal(q,'M SD-01-1');await dispatch('stockView:grid');q='';await dispatch('filter:all')});
console.log(checks+' test groups passed')
})().catch(e=>{console.error(e);process.exitCode=1})
