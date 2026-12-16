const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
let script=fs.readFileSync('Tallymint.html','utf8').split('<script>')[1].split('</script>')[0]
let nodes={},events={}
function el(){return {addEventListener(){},children:[],append(child){this.children.push(child)},value:'',disabled:false,innerHTML:'',open:false,textContent:'',querySelector:s=>nodes[s]??=el(),showModal(){this.open=true},close(){this.open=false},focus(){},select(){}}}
const document={...el(),createElement:el,querySelectorAll:()=>[],addEventListener(k,f){events[k]=f}}
let context={scrollY:0,crypto,console,TextEncoder,TextDecoder,structuredClone,Uint8Array,btoa,atob,document,location:{protocol:'file:'},window:{scrollTo(){}},scrollTo(){},navigator:{},setInterval(){},setTimeout(){},clearTimeout(){},assert}
vm.createContext(context)
vm.runInContext(script,context)
let checks=0
async function test(name,fn){await vm.runInContext('('+fn.toString()+')()',context);console.log('PASS',name);checks++}
;(async()=>{
await test('preorder arrivals reserve physical stock and require allocation before delivery',()=>{
 const shop=blank('Batch');upsert(shop,{id:'a',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:0,low:1,img:''},true);
 const now=Date.now(),b=addPreorderBatch(shop,{name:'Batch',itemId:'a',opensAt:now-1000,closesAt:now+100000,expectedAt:now+200000,capacity:5});
 const o=place(shop,{a:2},{ship:'自取',customer:'Guest',mode:'direct',directState:'unpaid',method:'現金',preorderBatchId:b.id},true);
 assert.equal(shop.items[0].stock,0);assert.equal(free(shop,shop.items[0]),0);assert.equal(o.preorderAllocated,0);
 recordOrderPayment(shop,o.id,'payment',1000,'FPS',day(),'A');receivePreorder(shop,b.id,1);assert.equal(shop.items[0].stock,1);assert.equal(free(shop,shop.items[0]),0);
 allocatePreorder(shop,o.id,1);assert.equal(free(shop,shop.items[0]),0);assert.throws(()=>allocatePreorder(shop,o.id,1));
 recordOrderPayment(shop,o.id,'payment',1000,'現金',day(),'B');assert.equal(readyToDispatch(o),false);assert.throws(()=>transition(shop,o.id,'send'));
 receivePreorder(shop,b.id,1);allocatePreorder(shop,o.id,1);assert.equal(readyToDispatch(o),true);transition(shop,o.id,'send');assert.equal(shop.items[0].stock,0);assert.equal(free(shop,shop.items[0]),0);
});
await test('CSV listing status survives imports without changing physical stock or specs',()=>{
 const shop=blank('Listings');upsert(shop,{id:'a',sku:'A',name:'Bag',specs:[{label:'Size',value:'M'}],price:1000,cost:200,stock:5,low:1,img:'',archived:true},true);
 const source=parseImportCSV('SKU,Product,Price,Stock,上架狀態\nA,Bag,10,5,上架中\nB,New,20,4,已下架'),mapping=guessImportMapping(source.columns);
 const result=previewImport(shop,source,mapping,true);assert.ok(result.data);assert.equal(shop.items[0].archived,true);assert.equal(result.data.items[0].archived,false);assert.equal(result.data.items[1].archived,true);assert.equal(result.data.items[0].stock,5);assert.equal(result.data.items[0].specs[0].value,'M');assert.equal(result.rows[0].beforeArchived,true);assert.equal(result.rows[0].afterArchived,false);
 const blankStatus=parseImportCSV('SKU,Product,Price,Stock,上架狀態\nA,Bag,10,5,');assert.equal(previewImport(shop,blankStatus,guessImportMapping(blankStatus.columns),true).data.items[0].archived,true);
 const invalid=parseImportCSV('SKU,Product,Price,Stock,上架狀態\nA,Bag,10,5,unknown');assert.equal(previewImport(shop,invalid,guessImportMapping(invalid.columns),true).data,null);
});
await test('pending shipment correction, bulk listing and customer CSV preserve business data',()=>{
 const shop=blank('Fixture'),item={id:'A',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:3,low:1,img:''};upsert(shop,item,true);
 const o=place(shop,{A:1},{ship:'順豐送貨',customer:'Old',receiver:'Name',tel:'91234567',where:'Old address',mode:'direct',directState:'unpaid',method:'現金'},true);
 const before=JSON.stringify([o.lines,o.total,shop.money,shop.moves,shop.items]);
 correctOrderAddress(shop,o.id,{receiver:'Name',tel:'91234567',where:'New address',reason:'客人要求更改'},'Owner Test');
 assert.equal(o.address.where,'New address');assert.deepEqual(o.addressChanges[0].fields,['where']);assert.equal(o.addressChanges[0].actor,'Owner Test');assert.equal(JSON.stringify([o.lines,o.total,shop.money,shop.moves,shop.items]),before);
 assert.throws(()=>correctOrderAddress(shop,o.id,{receiver:'Name',tel:'91234567',where:'New address',reason:'客人要求更改'}),/沒有變更/);
 assert.throws(()=>setProductListing(shop,['A','missing'],true));assert.equal(shop.items[0].archived,undefined);
 setProductListing(shop,['A'],true);assert.equal(shop.items[0].archived,true);assert.equal(shop.items[0].stock,3);assert.equal(o.state,'unpaid');
 setProductListing(shop,['A'],false);assert.equal(shop.items[0].archived,false);
 transition(shop,o.id,'cancel');assert.throws(()=>correctOrderAddress(shop,o.id,{receiver:'Name',tel:'91234567',where:'Other',reason:'客人要求更改'}));
 saveCustomer(shop,null,{name:'=formula',shippingAddress:'Locker'});assert.match(csv(customerCSV(shop)),/'=formula/);
});
await test('custom dates, bulk price changes and customer profile cleanup',()=>{
 const range=reportDateRange('2026-11-30','2026-12-01');assert.ok(dateInPeriod('2026-11-30',range)&&dateInPeriod('2026-12-01',range));assert.equal(dateInPeriod('2026-12-02',range),false);assert.throws(()=>reportDateRange('2026-02-30','2026-03-01'));assert.throws(()=>reportDateRange('2026-12-02','2026-12-01'));
 const crossYear=reportDateRange('2025-12-31','2026-01-01');assert.ok(dateInPeriod('2025-12-31',crossYear)&&dateInPeriod('2026-01-01',crossYear));assert.equal(dateInPeriod('2025-12-30',crossYear),false);assert.equal(dateInPeriod('2026-01-02',crossYear),false);assert.throws(()=>reportDateRange('2026-1-1','2026-01-02'));
 assert.equal(day(Date.UTC(2026,11,31,15,59,59)),'2026-12-31');assert.equal(day(Date.UTC(2026,11,31,16,0,0)),'2027-01-01');
 const stats=blank('Stats');stats.orders=[{id:'a',at:Date.UTC(2026,10,30),state:'paid',paymentVersion:1,total:1000,fee:0,customerId:'x',lines:[{sku:'S',name:'A',qty:1,cost:100}]}];stats.money=[{order:'a',date:'2026-11-30',amount:300},{order:'a',date:'2026-12-01',amount:700},{date:'2026-12-02',amount:900}];assert.equal(advancedStats(stats,range).received,1000n);assert.equal(advancedStats(stats,range).revenue,1000n);assert.equal(advancedStats(stats,range).manualIn,0n);assert.equal(salesChannelStats(stats,range)[0].received,1000n);
 const shop=blank('Fixture');upsert(shop,{id:'A',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:3,low:1,img:''},true);const c=saveCustomer(shop,null,{name:'Guest',phone:'91234567',shippingAddress:'Private'});
 const o=place(shop,{A:1},{customer:c.name,customerId:c.id,ship:'自取',mode:'direct',directState:'unpaid',method:'現金'},true);
 assert.throws(()=>setProductPrices(shop,{A:'20',missing:'15'}));assert.equal(shop.items[0].price,1000);setProductPrices(shop,{A:'20'});assert.equal(shop.items[0].price,2000);assert.equal(o.lines[0].price,1000);
 assert.throws(()=>clearCustomerProfile(shop,c.id),/未完成/);transition(shop,o.id,'cancel');const cleared=clearCustomerProfile(shop,c.id);assert.equal(cleared.id,c.id);assert.equal(cleared.phone,'');assert.equal(cleared.shippingAddress,'');assert.equal(cleared.archived,true);assert.equal(o.customer,'Guest');assert.equal(o.customerId,c.id);
});
await test('unpaid order amendments preserve prices, reserve stock and reject paid changes',()=>{
 const shop=blank('Fixture');for(const id of ['A','B'])upsert(shop,{id,sku:id,name:'Bag '+id,specs:[],price:1000,cost:200,stock:3,low:1,img:''},true);
 const o=place(shop,{A:2},{customer:'Guest',ship:'自取',mode:'direct',directState:'unpaid',method:'現金'},true);shop.items[0].price=2000;
 const before=JSON.stringify([shop.items,shop.moves,shop.money]);amendOrder(shop,o.id,{A:1,B:2},'5','客人要求更改','Owner Test');
 assert.equal(o.total,3500);assert.equal(o.lines[0].price,1000);assert.equal(o.itemChanges[0].lines[0].qty,2);assert.equal(o.itemChanges[0].actor,'Owner Test');assert.equal(free(shop,shop.items[0]),2);assert.equal(free(shop,shop.items[1]),1);assert.equal(JSON.stringify([shop.items,shop.moves,shop.money]),before);
 assert.throws(()=>amendOrder(shop,o.id,{A:4},'0','客人要求更改'),/可售/);assert.throws(()=>amendOrder(shop,o.id,{A:0,B:0},'0','客人要求更改'),/至少/);
 transition(shop,o.id,'pay','現金');assert.throws(()=>amendOrder(shop,o.id,{A:1},'0','客人要求更改'),/未收款/);
});
await test('atomic batch delivery with repeated SKU and invalid tracking rejection',()=>{
 const shop=blank('Fixture');upsert(shop,{id:'A',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:5,low:1,img:''},true);
 const a=place(shop,{A:2},{customer:'Guest',ship:'順豐送貨',receiver:'Guest',tel:'91234567',where:'Fixture',mode:'direct',directState:'paid',method:'現金'},true);
 const b=place(shop,{A:1},{customer:'Guest B',ship:'自取',mode:'direct',directState:'paid',method:'現金'},true);
 const before=JSON.stringify(shop),money=JSON.stringify(shop.money);
 assert.throws(()=>dispatchBatch(shop,[{id:b.id},{id:a.id,tracking:''}]));assert.equal(JSON.stringify(shop),before);
 dispatchBatch(shop,[{id:b.id},{id:a.id,tracking:'TRACK'}]);
 assert.equal(shop.items[0].stock,2);assert.equal(a.state,'sent');assert.equal(b.state,'sent');assert.equal(shop.moves[0].after,2);assert.equal(shop.moves[1].after,4);assert.equal(JSON.stringify(shop.money),money);
});
await test('CRM same names stay distinct and historical snapshots do not follow profile changes',()=>{
 const shop=blank('CRM');upsert(shop,{id:'a',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:5,low:1,img:''},true);
 const a=saveCustomer(shop,null,{name:'Same',instagram:'same'}),b=saveCustomer(shop,null,{name:'Same',instagram:'same'});assert.notEqual(a.id,b.id);
 const base={ship:'自取',customer:'Same',mode:'direct',directState:'unpaid',method:'現金'};
 saveCustomer(shop,a.id,{name:'Same',phone:'91234567',shippingName:'Receiver',shippingAddress:'Locker A',note:'Original'});const first=place(shop,{a:1},{...base,ship:'順豐送貨',receiver:'Receiver',tel:'91234567',where:'Locker A',customerId:a.id},true);place(shop,{a:1},{...base,customerId:b.id},true);place(shop,{a:1},base,true);
 saveCustomer(shop,a.id,{name:'New name',shippingAddress:'Locker B'});assert.equal(shop.customers[0].note,'Original');assert.equal(first.address.where,'Locker A');assert.equal(first.customer,'Same');assert.equal(first.customerId,a.id);assert.equal(crmGroups(shop).length,3);
 saveCustomer(shop,b.id,{name:'Same',archived:true});assert.throws(()=>place(shop,{a:1},{...base,customerId:b.id},true),/封存/);
});
await test('IG and WhatsApp fields stay optional, validated, exportable and cleared without external linkage',()=>{
 const shop=blank('Contact fields');assert.throws(()=>saveCustomer(shop,null,{name:'Bad IG',instagram:'x'.repeat(81)}),/請核對客戶資料/);assert.throws(()=>saveCustomer(shop,null,{name:'Bad phone',phone:'abc'}),/請核對電話/);assert.throws(()=>saveCustomer(shop,null,{name:'Bad newline',instagram:'line\nbreak'}),/請核對客戶資料/);assert.throws(()=>saveCustomer(shop,null,{name:'Bad email',email:'not-an-email'}),/請核對電郵/);
 const c=saveCustomer(shop,null,{name:'Contact OK',instagram:'@valid',phone:'+852 9123 4567'}),minimal=saveCustomer(shop,null,{name:'No contacts'});assert.equal(c.instagram,'@valid');assert.equal(c.phone,'+852 9123 4567');assert.equal(minimal.instagram,'');assert.equal(minimal.phone,'');const csvRows=customerCSV(shop),cc=csvRows.find(r=>r[0]===c.id);assert.equal(cc[2],'@valid');assert.equal(cc[3],'+852 9123 4567');
 const cleared=clearCustomerProfile(shop,c.id);assert.equal(cleared.id,c.id);assert.equal(cleared.name,'已清除客戶');assert.equal(cleared.instagram,'');assert.equal(cleared.phone,'');assert.equal(cleared.email,'');assert.equal(cleared.note,'');assert.equal(cleared.shippingName,'');assert.equal(cleared.shippingAddress,'');assert.equal((cleared.tags||[]).length,0);assert.equal(cleared.archived,true);
 const old=session;try{session={role:'viewer'};assert.equal(crmEnabled(),false);assert.equal(allowed('crmEdit'),false)}finally{session=old}
});
await test('CSV exports neutralize spreadsheet formulas without altering stored source data',()=>{
 const dangerous=['=1+1','+1','-1','@SUM(A1)','  =cmd','\t=cmd','\n=cmd',"'=safe"];
 const safe=['plain','a,b','say "hi"','line1\nline2','中文 = ok'];const rows=[...dangerous,...safe].map(v=>[v]),before=JSON.stringify(rows),out=csv(rows);
 assert.equal(JSON.stringify(rows),before);assert.ok(out.startsWith('\ufeff'));
 assert.deepEqual(readCSV(out).flat(),[...dangerous.map(v=>"'"+v),...safe]);for(const v of dangerous)assert.ok(out.includes('"' + ("'"+v).replaceAll('"','""') + '"'));
 assert.ok(csv([[-5]]).includes('"-5"'));
});
await test('event-based deposits, balance, refunds and monthly recognition',()=>{
 const shop=blank('Payments');upsert(shop,{id:'a',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:5,low:1,img:''},true);
 const o=place(shop,{a:1},{ship:'自取',customer:'Guest',mode:'direct',directState:'unpaid',method:'現金'},true);
 recordOrderPayment(shop,o.id,'payment',400,'FPS','2026-10-01','A');
 assert.equal(o.state,'unpaid');assert.equal(paymentSummary(shop,o).due,600);assert.equal(dailyWork(shop).awaiting,600);
 assert.throws(()=>recordOrderPayment(shop,o.id,'payment',600,'FPS','2026-10-01','A'),/已有紀錄/);
 assert.throws(()=>recordOrderPayment(shop,o.id,'payment',601,'FPS','2026-11-01','B'),/尚欠/);
 recordOrderPayment(shop,o.id,'payment',600,'現金','2026-11-01','B');
 assert.equal(o.state,'paid');assert.equal(reportableOrders(shop,'2026-10').length,0);assert.equal(reportableOrders(shop,'2026-11').length,1);
 transition(shop,o.id,'send');assert.equal(shop.items[0].stock,4);
 recordOrderPayment(shop,o.id,'refund',100,'FPS','2026-11-02','C');assert.equal(o.state,'sent');assert.equal(paymentSummary(shop,o).net,900);
 recordOrderPayment(shop,o.id,'refund',900,'FPS','2026-11-03','D');assert.equal(o.state,'refunded');assert.equal(shop.items[0].stock,4);
});
await test('discount integer quote parity and immutable checkout cash',()=>{
 const lines=[{id:'b',qty:1,price:240},{id:'a',qty:1,price:760}];
 const q=quoteOrderPricing(lines,50,'fixed',101,{});
 assert.equal(q.total,949);assert.equal(q.lines[0].discount,24);assert.equal(q.lines[1].discount,77);
 assert.equal(quoteOrderPricing([{id:'z',qty:1,price:1},{id:'a',qty:1,price:1}],1,'fixed',1).lines[1].discount,1);
 assert.equal(quoteOrderPricing([{id:'x',qty:1,price:99999999899}],0,'percent',3333).discount,33329999966);
 assert.throws(()=>quoteOrderPricing(lines,0,'percent',10001),/核對/);
 assert.throws(()=>quoteOrderPricing(lines,0,'fixed',1001),/核對/);
 assert.throws(()=>quoteOrderPricing(lines,0,'none',0,{bad:1}),/找不到/);
 const shop=blank('Discounts');upsert(shop,{id:'a',sku:'A',name:'Bag',specs:[],price:760,cost:200,stock:5,low:1,img:''},true);
 const o=place(shop,{a:1},{ship:'自取',customer:'Guest',mode:'direct',directState:'paid',method:'現金',fee:'0.5',pricing:{mode:'fixed',value:101,overrides:{a:600},reason:'熟客'}},true);
 assert.equal(o.total,549);assert.equal(o.lines[0].price,760);assert.equal(o.pricing.lines[0].net,499);
 assert.equal(shop.money[0].amount,549);shop.items[0].price=999;assert.equal(o.pricing.originalSubtotal,760);
 transition(shop,o.id,'refund');assert.equal(shop.money[0].amount,-549);assert.equal(shop.items[0].stock,5);
});

await test('pending balance recomputes after deposits, reversed receipts, refunds and cancellation without other-shop money',()=>{
 const shop=blank('Due correction'),item={id:'d',sku:'DUE',name:'Due item',specs:[],price:1000,cost:100,stock:2,low:0};upsert(shop,item,true);
 const o=place(shop,{d:1},{customer:'C',ship:'自取',mode:'direct',directState:'unpaid',method:'現金',fee:0},true);assert.equal(paymentSummary(shop,o).due,1000);
 const p1=recordOrderPayment(shop,o.id,'payment',300,'現金',day());assert.equal(paymentSummary(shop,o).due,700);assert.equal(o.state,'unpaid');
 const p2=recordOrderPayment(shop,o.id,'payment',200,'現金',day());assert.equal(paymentSummary(shop,o).due,500);
 const other=blank('Other shop');other.orders=[o];other.money=[{order:o.id,date:day(),amount:999}];assert.equal(paymentSummary(shop,o).due,500);
 reverseReceipt(shop,p1.id,'更正入帳','owner');assert.equal(paymentSummary(shop,o).due,800);assert.equal(o.state,'unpaid');
 reverseReceipt(shop,p2.id,'更正入帳','owner');assert.equal(paymentSummary(shop,o).due,1000);
 recordOrderPayment(shop,o.id,'payment',1000,'現金',day());assert.equal(paymentSummary(shop,o).due,0);assert.equal(o.state,'paid');transition(shop,o.id,'send');
 recordOrderPayment(shop,o.id,'refund',200,'現金',day());assert.equal(o.state,'sent');assert.equal(paymentSummary(shop,o).due,0);
 recordOrderPayment(shop,o.id,'refund',800,'現金',day());assert.equal(o.state,'refunded');assert.equal(paymentSummary(shop,o).due,0);
 const s2=blank('Due cancellation'),i2={id:'e',sku:'DUE2',name:'Cancel deposit',specs:[],price:500,cost:100,stock:1,low:0};upsert(s2,i2,true);const o2=place(s2,{e:1},{customer:'D',ship:'自取',mode:'direct',directState:'unpaid',method:'現金',fee:0},true);recordOrderPayment(s2,o2.id,'payment',300,'現金',day());assert.equal(paymentSummary(s2,o2).due,200);recordOrderPayment(s2,o2.id,'refund',300,'現金',day());assert.equal(o2.state,'cancelled');assert.equal(paymentSummary(s2,o2).due,0);
});
await test('daily desk uses HKT, excludes expired holds, separates cash and checks ledger',()=>{
 let now=Date.UTC(2026,11,13,16,30),s=blank('Test');
 let o=(id,state,total,until,ship='自取')=>({id,number:'TM-'+id,state,total,at:now-1000,until,ship});
 s.orders=[o('1','hold',1000,now+3600000),o('2','hold',2000,now-1),o('3','paid',3000,now-1,'順豐送貨'),o('4','paid',4000,now-1),o('5','refunded',5000,now-1),o('6','sent',6000,now-1)];
 s.money=[{id:'m1',order:'3',amount:3000,date:'2026-12-14'},{id:'m2',order:'4',amount:4000,date:'2026-12-13'},{id:'m3',order:'5',amount:5000,date:'2026-12-13'},{id:'m4',order:'5',amount:-5000,date:'2026-12-14'},{id:'m5',amount:200,date:'2026-12-14'},{id:'m6',order:'missing',amount:100,date:'2026-12-14'}];
 let w=dailyWork(s,now);assert.equal(w.today,'2026-12-14');assert.equal(w.awaiting,1000);assert.equal(w.urgent.length,1);assert.equal(w.expired.length,1);assert.equal(w.shipping.length,1);assert.equal(w.pickup.length,1);assert.equal(w.received,3300);assert.equal(w.spent,5000);assert.equal(w.net,-1700);assert.equal(w.discrepancies.length,1);assert.equal(w.discrepancies[0].id,'6');assert.equal(w.orphan.length,1);assert.equal(w.newOrders,6);
});
await test('sales channels keep order snapshots, reject archived selection and preserve unspecified legacy orders',()=>{
 const shop=blank('Channels');
 upsert(shop,{id:'item',sku:'SKU',name:'Bag',specs:[],price:5000,cost:2000,stock:12,low:1,img:''},true);
 saveSalesChannel(shop,null,'假日市集');
 const custom=shop.salesChannels[0].id,cart={item:1},base={ship:'自取',customer:'Alias',mode:'direct',directState:'unpaid',method:'現金'};
 assert.throws(()=>saveSalesChannel(shop,null,'instagram'),/同名/);
 const legacy=place(shop,cart,base,true),order=place(shop,cart,{...base,salesChannel:custom},true);
 assert.equal(Object.hasOwn(legacy,'salesChannel'),false);
 assert.equal(order.salesChannel.name,'假日市集');
 saveSalesChannel(shop,custom,'週末攤位');
 archiveSalesChannel(shop,custom);
 assert.equal(order.salesChannel.name,'假日市集');
 assert.equal(order.method,'現金');
 const serial=shop.serial;
 assert.throws(()=>place(shop,cart,{...base,salesChannel:custom},true),/重新選擇/);
 assert.equal(shop.serial,serial);
});
await test('advanced analytics uses stable customer identities and avoids counting deposit twice',()=>{
 const at=Date.UTC(2026,11,1),shop=blank('Stats');shop.orders=[{id:'a',at,state:'paid',paymentVersion:1,total:1000,fee:0,customerId:'x',lines:[{sku:'S',name:'A',qty:1,cost:100}]},{id:'b',at,state:'paid',paymentVersion:1,total:1000,fee:0,customerId:'x',lines:[{sku:'S',name:'A',qty:1,cost:0}]}];shop.money=[{order:'a',date:'2026-11-30',amount:300},{order:'a',date:'2026-12-01',amount:700},{order:'b',date:'2026-12-01',amount:1000}];const s=advancedStats(shop,'2026-12');assert.equal(s.revenue,2000n);assert.equal(s.received,1700n);assert.equal(s.repeatCustomers,1);assert.equal(s.unknownCostUnits,1);assert.equal(advancedStats(shop,'2026-11').revenue,0n)
});
await test('repeat-customer stats use stable IDs by period and leave unknown or deleted customers out of the denominator',()=>{
 const shop=blank('Repeat boundary'),at=Date.UTC(2026,11,1);shop.orders=[];
 const add=(id,customerId,customer,date)=>{shop.orders.push({id,at,state:'paid',paymentVersion:1,total:100,fee:0,customerId,customer,lines:[]});shop.money.push({order:id,date,amount:100})};
 add('a1','c1','Ada','2026-12-01');add('a2','c1','Ada','2026-12-02');add('b1','c2','Ada','2026-11-30');add('b2','c2','Ada','2026-12-03');add('c3','c3','Ben','2026-12-04');add('u1',undefined,'Ada','2026-12-05');add('deleted','c4','已刪除','2026-12-06');
 const dec=advancedStats(shop,'2026-12'),nov=advancedStats(shop,'2026-11');assert.equal(dec.recognized,6);assert.equal(dec.knownCustomers,3);assert.equal(dec.repeatCustomers,1);assert.equal(dec.unknownCustomerOrders,2);assert.equal(nov.recognized,1);assert.equal(nov.knownCustomers,1);assert.equal(nov.repeatCustomers,0);assert.equal(nov.unknownCustomerOrders,0);
});
await test('channel report separates Hong Kong order month from cash, refunds, and historical cost',()=>{
 const shop=blank('Channel report'),at=Date.UTC(2026,11,31,16,10);
 const order=(id,state,price,cost,channel)=>({id,state,total:price,fee:100,at,lines:[{qty:1,cost}],
  ...(channel?{salesChannel:{id:channel,name:'Historic label'}}:{})});
 shop.orders=[order('a','sent',5100,2000,'instagram'),order('b','refunded',3100,800,'instagram'),
  order('c','cancelled',5100,2000,'instagram'),order('d','paid',2100,0),order('e','hold',2100,0,'whatsapp')];
 shop.money=[{order:'a',date:'2027-01-03',amount:5100},{order:'b',date:'2027-01-02',amount:3100},
  {order:'b',date:'2027-02-01',amount:-3100},{order:'d',date:'2027-01-02',amount:2100},
  {date:'2027-01-01',amount:999}];
 const january=salesChannelStats(shop,'2027-01'),instagram=january.find(channel=>channel.id==='instagram');
 assert.equal(instagram.orders,2);assert.equal(instagram.revenue,5000n);
 assert.equal(instagram.received,8200n);assert.equal(instagram.margin,3000n);
 assert.equal(instagram.name,'Instagram');assert.equal(january.find(channel=>channel.id==='').unknownCostUnits,1);
 assert.equal(january.some(channel=>channel.id==='whatsapp'),false);
 const february=salesChannelStats(shop,'2027-02')[0];
 assert.equal(february.orders,0);assert.equal(february.refunds,3100n);
 assert.equal(february.revenue,0n);assert.equal(channelAmount(-12345n),'-123.45');
});
await test('channel rename and archival preserve order labels and later partial refunds',()=>{
 const shop=blank('History'),at=Date.UTC(2026,11,31,16);
 shop.salesChannels=[{id:'custom',name:'最新',archived:true}];
 shop.orders=['舊名','新名'].map((name,i)=>({id:String(i),at,state:'sent',paymentVersion:1,
  total:500,fee:100,lines:[{qty:1,cost:120}],salesChannel:{id:'custom',name}}));
 shop.money=shop.orders.map(o=>({order:o.id,date:'2027-01-01',amount:500}));
 shop.money.push({order:'0',date:'2027-02-01',amount:-100});
 const rows=salesChannelStats(shop,reportDateRange('2027-01-01','2027-01-01'));
 assert.equal(rows.length,2);
 for(const name of ['舊名','新名']){
  const row=rows.find(r=>r.name===name);
  assert.equal(row.orders,1);assert.equal(row.received,500n);assert.equal(row.revenue,400n);
  assert.equal(row.unallocatedRefund,name==='舊名');
 }
 const refunds=salesChannelStats(shop,'2027-02');
 assert.equal(refunds.length,1);assert.equal(refunds[0].name,'舊名');
 assert.equal(refunds[0].refunds,100n);assert.equal(refunds[0].orders,0);
});
await test('channel report attributes multiple partial refunds by payment date and preserves the snapshot label',()=>{
 const shop=blank('Channel partials');shop.salesChannels=[{id:'custom',name:'改名後',archived:false}];
 shop.orders=[{id:'o',at:Date.UTC(2026,11,31,16),state:'sent',paymentVersion:1,total:1000,fee:0,lines:[{id:'x',sku:'X',qty:1,cost:100,costKnown:true}],salesChannel:{id:'custom',name:'原名'}}];
 shop.money=[{order:'o',date:'2027-01-01',amount:1000},{order:'o',date:'2027-02-01',amount:-200},{order:'o',date:'2027-03-01',amount:-300},{order:'o',date:'2027-04-01',amount:-100}];
 const jan=salesChannelStats(shop,'2027-01'),feb=salesChannelStats(shop,'2027-02'),mar=salesChannelStats(shop,'2027-03'),apr=salesChannelStats(shop,'2027-04'),pick=rows=>rows.find(r=>r.id==='custom');
 assert.equal(pick(jan).name,'原名');assert.equal(pick(jan).orders,1);assert.equal(pick(jan).revenue,1000n);assert.equal(pick(jan).received,1000n);assert.equal(pick(jan).refunds,0n);assert.equal(pick(jan).unallocatedRefund,true);
 assert.equal(pick(feb).name,'原名');assert.equal(pick(feb).refunds,200n);assert.equal(pick(feb).received,0n);assert.equal(pick(feb).orders,0);assert.equal(pick(mar).refunds,300n);assert.equal(pick(apr).refunds,100n);assert.equal([jan,feb,mar,apr].reduce((a,r)=>a+pick(r).refunds,0n),600n);
});
await test('new-order customer entry warns for similar customers and requires distinct confirmation',()=>{
 const saved={d,session,signupOptions};
 try{
  session={managed:true,role:'owner'};signupOptions={customers:true};d=blank('New order duplicate hint');
  const existing=saveCustomer(d,null,{name:'Ada',phone:'91234567'});
  const base={customerPick:'__new__',customer:'Ada',newPhone:'9123 4567',ship:'自取'};
  let blocked=false;try{checkoutCustomer(d,base)}catch(e){blocked=/相似客戶/.test(e.message)}assert.equal(blocked,true);assert.equal(d.customers.length,1);
  const id=checkoutCustomer(d,{...base,keepDistinct:true});assert.ok(id&&id!==existing.id);assert.equal(d.customers.length,2);assert.equal(d.customers.find(c=>c.id===id).name,'Ada');
  const other=checkoutCustomer(d,{customerPick:'__new__',customer:'Unique',newPhone:'98765432',ship:'自取'});assert.ok(other);assert.equal(d.customers.length,3);
  assert.match(customerPicker(true),/id="customerMatchWarning"/);
 }finally{d=saved.d;session=saved.session;signupOptions=saved.signupOptions}
});
await test('CRM separates outstanding deposits, refunded purchases, similar names and tag history',()=>{
 const shop=blank('CRM'),a=saveCustomer(shop,null,{name:'A',tags:'vip，藍'});assert.equal(a.tags.length,2);
 const preview=previewCustomerCSV(shop,parseImportCSV('name,phone\nA,12345678\nB,bad'),{name:'0',phone:'1'});
 assert.equal(preview.duplicates,1);assert.equal(preview.errors,1);assert.equal(shop.customers.length,1);
 shop.orders=['paid','sent','unpaid','refunded'].map((state,i)=>({id:String(i),state,total:100,customer:'A',customerId:a.id,at:1000}));
 shop.money=shop.orders.map(o=>({order:o.id,amount:o.state==='unpaid'?30:100,date:'2026-12-0'+(+o.id+1)}));
 shop.money.push({order:'3',amount:-100,date:'2026-12-05'});
 const g=crmGroups(shop)[0];assert.equal(g.due,70);assert.equal(g.lastPurchase,'2026-12-02');assert.equal(g.paidCount,2);assert.equal(g.net,230);
 const legacy=blank('Legacy');const old=saveCustomer(legacy,null,{name:'Old'});legacy.orders=[{id:'paidOld',state:'paid',total:100,customer:'Old',customerId:old.id,at:1000},{id:'refundedOld',state:'refunded',total:50,customer:'Old',customerId:old.id,at:900}];
 const legacyG=()=>crmGroups(legacy).find(row=>row.profile?.id===old.id);assert.equal(legacyG().lastPurchase,null);assert.equal(legacyG().purchaseDates.length,0);
 legacy.money=[{order:'paidOld',amount:100,date:day(Date.UTC(2026,11,31,16,30))}];assert.equal(legacyG().lastPurchase,'2027-01-01');assert.equal(legacyG().purchaseDates.length,1);legacy.money.push({order:'paidOld',amount:-100,date:'2027-01-02'});legacy.orders[0].state='refunded';assert.equal(legacyG().lastPurchase,null);assert.equal(legacyG().purchaseDates.length,0);
});
await test('CRM cross-period aggregates reconcile with yearly report and keep unlinked legacy orders separate',()=>{
 const shop=blank('CRM audit'),c1=saveCustomer(shop,null,{name:'Ada'}),c2=saveCustomer(shop,null,{name:'Ada'});
 shop.orders=[{id:'o1',state:'sent',total:1000,fee:0,customer:'Ada',customerId:c1.id,at:1000,lines:[]},{id:'o2',state:'paid',total:500,fee:0,customer:'Ada',customerId:c1.id,at:1001,lines:[]},{id:'o3',state:'unpaid',total:300,fee:0,customer:'Ada',customerId:c2.id,at:1002,lines:[]},{id:'o4',state:'refunded',total:200,fee:0,customer:'Ada',customerId:c2.id,at:1003,lines:[]},{id:'old',state:'sent',total:400,fee:0,customer:'Ada',at:1004,lines:[]}];
 shop.money=[{order:'o1',amount:1000,date:'2026-11-15'},{order:'o1',amount:-200,date:'2026-12-05'},{order:'o2',amount:500,date:'2026-12-20'},{order:'o3',amount:100,date:'2026-11-30'},{order:'o4',amount:200,date:'2026-11-20'},{order:'o4',amount:-200,date:'2026-12-21'},{order:'old',amount:400,date:'2026-10-01'}];
 const groups=crmGroups(shop),byId=new Map(groups.map(g=>[g.key,g])),one=byId.get(c1.id),two=byId.get(c2.id),legacy=byId.get('unknown-old'),summary=advancedStats(shop,'2026');
 assert.equal(groups.length,3);assert.equal(one.orders.length,2);assert.equal(two.orders.length,2);assert.equal(legacy.orders.length,1);assert.equal(one.orders.includes('old'),false);
 assert.equal(one.received,1500);assert.equal(one.net,1300);assert.equal(one.spent,800);assert.equal(one.paidCount,2);assert.equal(one.delivery,1);assert.equal(one.due,0);
 assert.equal(two.received,300);assert.equal(two.net,100);assert.equal(two.spent,0);assert.equal(two.paidCount,0);assert.equal(two.waiting,1);assert.equal(two.due,200);
 assert.equal(legacy.received,400);assert.equal(legacy.net,400);assert.equal(legacy.spent,400);assert.equal(legacy.paidCount,1);
 assert.equal(groups.reduce((a,g)=>a+g.received,0),Number(summary.received));assert.equal(groups.reduce((a,g)=>a+g.net,0),Number(summary.received-summary.refunds));assert.equal(summary.refunds,400n);assert.equal(groups.reduce((a,g)=>a+g.orders.length,0),5);
});
await test('annual cash and revenue separate months, expenses, explicit zero and unknown costs',()=>{
 const shop=blank('Annual');
 shop.items=[{id:'a',stock:3,cost:0,costKnown:true},{id:'b',stock:2,cost:0},{id:'c',stock:2,cost:40,archived:true}];
 shop.orders=[{id:'1',state:'sent',total:120,fee:20,paymentVersion:1,lines:[{id:'a',sku:'a',qty:1,cost:0,costKnown:true}]}];
 shop.money=[{order:'1',date:'2026-12-31',amount:20},{order:'1',date:'2027-01-01',amount:100},{date:'2027-01-01',amount:-30,expenseCategory:'運費'}];
 const rows=annualSummary(shop,'2027'),summary=advancedStats(shop,'2027');
 assert.equal(rows[0].revenue,100n);assert.equal(rows[0].received,100n);
 assert.equal(rows[0].expenses,30n);assert.equal(summary.expenses.get('運費'),30n);
 const annualTotals=rows.reduce((a,r)=>{for(const k of ['received','refunds','revenue','manualIn','expenses'])a[k]+=r[k];return a},{received:0n,refunds:0n,revenue:0n,manualIn:0n,expenses:0n});assert.equal(annualTotals.received,summary.received);assert.equal(annualTotals.refunds,summary.refunds);assert.equal(annualTotals.revenue,summary.revenue);assert.equal(annualTotals.manualIn,summary.manualIn);assert.equal(annualTotals.expenses,[...summary.expenses.values()].reduce((a,v)=>a+v,0n));
 const refundShop=blank('Annual refund');refundShop.items=[{id:'x',sku:'X',name:'X',qty:1,cost:0,costKnown:true}];refundShop.orders=[{id:'r',state:'refunded',total:100,fee:0,paymentVersion:1,lines:[{id:'x',sku:'X',qty:1,cost:0,costKnown:true}]}];refundShop.money=[{order:'r',date:'2026-12-31',amount:100},{order:'r',date:'2027-01-01',amount:-100}];const y26=annualSummary(refundShop,'2026'),y27=annualSummary(refundShop,'2027');assert.equal(y26[11].received,100n);assert.equal(y26[11].revenue,0n);assert.equal(y27[0].refunds,100n);assert.equal(y27[0].revenue,0n);
 assert.equal(summary.unknownCostUnits,0);assert.equal(summary.unsold.length,1);
 const v=currentValuation(shop);assert.equal(v.value,80n);assert.equal(v.unknown,2);assert.equal(v.physical,7);assert.equal(v.available,5);
 const vs=blank('Valuation preorders');vs.items=[{id:'x',sku:'X',name:'X',stock:10,cost:200,costKnown:true},{id:'y',sku:'Y',name:'Y',stock:5,cost:0},{id:'z',sku:'Z',name:'Z',stock:3,cost:0,costKnown:true}];vs.orders=[{id:'h',state:'hold',lines:[{id:'x',qty:2}]},{id:'p',kind:'preorder',state:'unpaid',preorderBatchId:'b',preorderAllocated:1,lines:[{id:'x',qty:3}]}];vs.preorderBatches=[{id:'b',itemId:'x',received:4,completed:false},{id:'done',itemId:'x',received:2,completed:true}];const vv=currentValuation(vs);assert.equal(vv.physical,18);assert.equal(vv.reserved,6);assert.equal(vv.available,12);assert.equal(vv.unknown,5);assert.equal(vv.value,2000n);const vx=vv.rows.find(r=>r.sku==='X');assert.equal(vx.hold,6);assert.equal(vx.sellable,4);assert.equal(vx.amount,2000n);assert.equal(vv.rows.find(r=>r.sku==='Y').amount,null);assert.equal(vv.rows.find(r=>r.sku==='Z').amount,0n);
 delete shop.orders[0].lines[0].costKnown;assert.equal(advancedStats(shop,'2027').unknownCostUnits,1);
});
await test('reversals retain immutable records and do not inflate receipts or refunds',()=>{
 const shop=blank('Reversal'),o={id:'sale',number:'TM-1',state:'unpaid',total:500,fee:0,lines:[],at:Date.now()};
 shop.orders=[o];const original=recordOrderPayment(shop,o.id,'payment',500,'現金',day());
 reverseReceipt(shop,original.id,'錯誤','owner');
 assert.equal(shop.money.length,2);assert.equal(original.amount,500);
 assert.throws(()=>reverseReceipt(shop,original.id,'錯誤','owner'));
 assert.equal(paymentSummary(shop,o).due,500);assert.equal(advancedStats(shop,day()).refunds,0n);
 recordOrderPayment(shop,o.id,'payment',500,'現金',day());
 assert.equal(advancedStats(shop,day()).received,500n);assert.equal(o.state,'paid');
});
await test('cross-month receipt reversal removes original and reversal from reports until a replacement',()=>{
 const shop=blank('Cross month'),o={id:'sale',number:'TM-1',state:'unpaid',total:500,fee:0,lines:[],at:Date.now()};
 shop.orders=[o];const original=recordOrderPayment(shop,o.id,'payment',500,'現金','2026-11-30');
 assert.equal(advancedStats(shop,'2026-11').received,500n);
 reverseReceipt(shop,original.id,'跨月更正','owner');
 assert.equal(effectiveMoney(shop).length,0);
 assert.equal(advancedStats(shop,'2026-11').received,0n);assert.equal(advancedStats(shop,'2026-11').revenue,0n);
 assert.equal(advancedStats(shop,'2026-12').received,0n);assert.equal(advancedStats(shop,'2026-12').refunds,0n);
 recordOrderPayment(shop,o.id,'payment',500,'現金',day());
 assert.equal(advancedStats(shop,day()).received,500n);assert.equal(advancedStats(shop,'2026-11').received,0n);
});
await test('internal notes stay private and repeat carts use current inventory and price',()=>{
 const shop=blank('Test'),o={id:'o',number:'TM-1',customer:'A',state:'sent',total:100,fee:0,portal:{token:'t',expires:2000000000000},lines:[{id:'i',price:100,qty:1}]};
 shop.orders=[o];shop.items=[{id:'i',price:250,stock:1}];
 recordMemo(o,'<private>','聯絡，跟進','owner',100);
 assert.throws(()=>recordMemo(o,'x','Tag,tag','owner'));
 assert.equal(o.internalHistory.length,1);
 assert.ok(!JSON.stringify(publicOrders(shop,1000)).includes('private'));
 const draft=repeatBasket(shop,o);assert.equal(draft.total,250);assert.equal(draft.cart.i,1);
 assert.notEqual(draft.id,repeatBasket(shop,o).id);assert.equal(o.total,100);
 shop.items[0].stock=0;assert.throws(()=>repeatBasket(shop,o),/現貨不足/);
});
await test('product copies and bounded variant grids never inherit existing stock or historical identifiers',()=>{
 const item={id:'old',name:'Bag',sku:'A',barcode:'OLD-CODE',skuHistory:['OLD'],stock:11,inbound:2,price:100,cost:0,low:1,specs:[],img:'/api/images/shop/'+'a'.repeat(64),extraImages:['/api/images/shop/'+'b'.repeat(64)],art:['bag','#d1a26e','#f9efdc'],groupIds:['fabric']};
 const copy=copyProduct(item);assert.notEqual(copy.id,item.id);assert.equal(copy.sku,'');assert.equal(copy.barcode,undefined);assert.equal(copy.stock,0);assert.equal(copy.inbound,0);assert.equal(copy.skuHistory,undefined);assert.equal(copy.img,item.img);assert.deepEqual(copy.extraImages,item.extraImages);assert.deepEqual(copy.art,item.art);assert.deepEqual(copy.groupIds,item.groupIds);
 const axes=[{label:'色',values:'黑，白'},{label:'碼',values:'S,M,L'}],grid=variantGrid(item,'bag',axes);
 assert.equal(grid.length,6);assert.equal(new Set(grid.map(v=>v.sku)).size,6);
 const shop=blank('shop');for(const v of grid)upsert(shop,v,true);
 assert.equal(shop.items.length,6);assert.equal(shop.moves.length,6);assert.ok(shop.moves.every(m=>m.delta===0&&m.reason==='初始庫存'&&m.itemId!=='old'));
 assert.throws(()=>variantGrid(item,'x',[{label:'碼',values:'A,a'}]));
 assert.throws(()=>variantGrid(item,'x',[{label:'碼',values:Array.from({length:51},(_,i)=>i).join(',')}]));
 const bulk=variantGrid(item,'bulk',[{label:'色',values:'黑,白,灰,藍,綠'},{label:'碼',values:'S,M,L,XL,XXL'},{label:'版',values:'長,短'}]);assert.equal(bulk.length,50);assert.equal(new Set(bulk.map(v=>v.sku)).size,50);
});
await test('picking list is read-only, aggregates historical SKU and excludes unpaid and private fields',()=>{
 let s=blank('Test'),l={id:'i',sku:'SKU-1',name:'Bag',color:'White',size:'M',qty:2,price:2000,cost:100};
 let o=(id,state,ship,lines)=>({id,state,ship,lines,customer:'private',address:{tel:'12345678'}});
 s.orders=[o('A','paid','自取',[l]),o('B','paid','順豐送貨',[{...l,qty:3}]),o('C','hold','自取',[l]),o('D','sent','自取',[l]),o('E','refunded','自取',[l]),o('F','paid','自取',[{...l,color:'Black'}])];
 let before=JSON.stringify(s),x=pickingList(s);assert.equal(x.orderCount,3);assert.equal(x.units,7);assert.equal(x.rows.length,2);assert.equal(x.rows.find(r=>r.color==='White').qty,5);assert.equal(pickingList(s,'shipping').units,3);assert.equal(pickingList(s,'pickup').units,4);assert.equal(JSON.stringify(s),before);assert.ok(!/private|12345678|cost|price/.test(JSON.stringify(x)));
});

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
await test('restock insight handles short history, partial refunds, full refunds and returns',()=>{
 const now=Date.now(),item={id:'x',sku:'X',name:'X',color:'Black',size:'M',stock:0,cost:0,price:300,low:4,createdAt:now-5*86400000,leadDays:7,bufferDays:3,inbound:0},s=blank('Insight edge');s.items.push(item);
 let x=inventoryInsights(s,now)[0];assert.equal(x.forecast,null);assert.equal(x.confidence,'insufficient');assert.equal(x.suggested,4);assert.equal(x.cost,null);
 item.stock=1;const o=place(s,{x:1},{mode:'direct',directState:'unpaid',ship:'自取',customer:'@refund-insight',method:'現金'},true);
 recordOrderPayment(s,o.id,'payment',300,'現金',day(now),'INS-PAY');transition(s,o.id,'send');
 x=inventoryInsights(s,now)[0];assert.equal(x.sold,1);assert.equal(x.forecast,null);
 recordOrderPayment(s,o.id,'refund',100,'現金',day(now),'INS-REF1');x=inventoryInsights(s,now)[0];assert.equal(x.sold,1);assert.equal(o.state,'sent');
 recordOrderPayment(s,o.id,'refund',200,'現金',day(now),'INS-REF2');assert.equal(o.state,'refunded');x=inventoryInsights(s,now)[0];assert.equal(x.sold,0);
 transition(s,o.id,'return',{x:1});x=inventoryInsights(s,now)[0];assert.equal(x.sold,0);assert.equal(item.stock,1);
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
recordMemo(o,'私密 note','tag','owner');assert.ok(o.internalHistory.length);transition(s,o.id,'erase');assert.equal(o.customer,'已刪除');assert.equal(Object.hasOwn(o,'internalHistory'),false)})
await test('direct orders, converted reservations and atomic pickup',()=>{
 const s=blank('Direct'),i={id:'x',sku:'X',name:'Bag',color:'Red',size:'M',stock:3,cost:100,price:500,low:0};upsert(s,i,true);
 const f={mode:'direct',directState:'unpaid',ship:'自取',customer:'@sale',method:'現金'};
 let order=place(s,{x:1},f,true);assert.equal(order.state,'unpaid');assert.equal(order.until,0);assert.equal(i.stock,3);assert.equal(free(s,i),2);assert.equal(s.money.length,0);expire(s,Date.now()+999999999);assert.equal(order.state,'unpaid');
 transition(s,order.id,'pay','現金');assert.equal(s.money.length,1);assert.equal(free(s,i),2);transition(s,order.id,'send');assert.equal(i.stock,2);assert.equal(free(s,i),2);
 const hold=place(s,{x:1},{...f,mode:'hold',hours:24},true);const number=hold.number;transition(s,hold.id,'convert');assert.equal(hold.number,number);assert.equal(hold.state,'unpaid');assert.equal(free(s,i),1);transition(s,hold.id,'cancel');assert.equal(free(s,i),2);
 const pickup=place(s,{x:2},{...f,directState:'sent'},true);assert.equal(pickup.state,'sent');assert.equal(i.stock,0);assert.equal(s.money.length,2);assert.throws(()=>place(s,{x:1},f,true),/庫存不足/);
 transition(s,pickup.id,'refund');assert.equal(i.stock,0);assert.equal(s.money.length,3);assert.throws(()=>transition(s,pickup.id,'refund','yes'));
});
await test('separate linked returns after refund, partial quantities and no extra cash',()=>{
 const s=blank('Returns'),i={id:'x',sku:'X',name:'Bag',color:'Red',size:'M',stock:3,cost:40,price:100,low:0};upsert(s,i,true);
 const f={mode:'direct',directState:'sent',ship:'自取',customer:'@return',method:'現金'};
 const o=place(s,{x:3},f,true);assert.equal(i.stock,0);transition(s,o.id,'refund');assert.equal(i.stock,0);
 const cash=structuredClone(s.money);assert.equal(returnSummary(s,o)[0].remaining,3);
 transition(s,o.id,'return',{x:1});assert.equal(i.stock,1);assert.equal(returnSummary(s,o)[0].remaining,2);
 assert.throws(()=>transition(s,o.id,'return',{x:3}));assert.equal(i.stock,1);
 transition(s,o.id,'return',{x:2});assert.equal(i.stock,3);assert.equal(returnSummary(s,o)[0].remaining,0);assert.ok(mergeEqual(s.money,cash),'Return must preserve every cashbook field');
 assert.throws(()=>transition(s,o.id,'return',{x:1}));assert.equal(i.stock,3);
 const unshipped=place(s,{x:1},{...f,directState:'paid'},true);transition(s,unshipped.id,'refund');assert.equal(returnSummary(s,unshipped),null);assert.throws(()=>transition(s,unshipped.id,'return',{x:1}));assert.equal(i.stock,3);
 const immediate=place(s,{x:1},f,true);transition(s,immediate.id,'refund','yes');assert.equal(returnSummary(s,immediate)[0].remaining,0);
});
await test('payment and refund preflight rejects ambiguous historical cash before external action',()=>{
 const s=blank('Legacy preflight'),i={id:'x',sku:'X',name:'Bag',color:'Red',size:'M',stock:4,cost:40,price:100,low:0};
 upsert(s,i,true);
 const f={mode:'direct',directState:'unpaid',ship:'自取',customer:'Alias',method:'現金'},o=place(s,{x:2},f,true),original=d;
 d=s;
 try{
  const row={id:'old',order:o.id,amount:100,note:'舊款',date:day(),method:'現金'};
  for(const rows of [[row],[{...row,amount:o.total}],[row,{...row,id:'old-refund',amount:-100}]]){
   s.money=rows;
   const before=JSON.stringify(s);
   action(o,'pay');
   assert.ok($('dialog').innerHTML.includes('查看訂單收支核對'));
   assert.ok(!$('dialog').innerHTML.includes('請先點收現金'));
   assert.throws(()=>transition(s,o.id,'pay','現金'),/已有關聯收支/);
   assert.equal(JSON.stringify(s),before);
  }
  s.money=[{...row,order:null}];transition(s,o.id,'pay','現金');
  assert.equal(o.state,'paid');
  const income=s.money.find(m=>m.order===o.id);
  income.amount+=100;
  s.money.push({...row,id:'earlier-refund',amount:-100});
  const before=JSON.stringify(s);
  action(o,'refund');
  assert.ok($('dialog').innerHTML.includes('查看訂單收支核對'));
  assert.ok(!$('dialog').innerHTML.includes('請先自行全額退款'));
  assert.throws(()=>transition(s,o.id,'refund'),/實收餘額/);
  assert.equal(JSON.stringify(s),before);
 }finally{d=original;closeBox()}
});
await test('refund warns before external payment and cannot restock unverified legacy deliveries',()=>{
 const s=blank('Legacy'),i={id:'x',sku:'X',name:'Bag',color:'Red',size:'M',stock:2,cost:40,price:100,low:0};
 upsert(s,i,true);
 const o=place(s,{x:2},{mode:'direct',directState:'sent',ship:'自取',customer:'@return',method:'現金'},true);
 const income=s.money[0],original=d;
 d=s;
 try{
  s.money=[{...income,amount:100},{...income,id:'manual',order:null}];
  action(o,'refund');
  assert.ok($('dialog').innerHTML.includes('查看訂單收支核對'));
  assert.ok(!$('dialog').innerHTML.includes('請先自行全額退款'));
  assert.throws(()=>transition(s,o.id,'refund','yes'),/實收餘額/);
  assert.equal(o.state,'sent');assert.equal(i.stock,0);assert.equal(s.money.length,2);
  s.money=[income];s.moves=s.moves.filter(row=>row.reason!=='交付 '+orderNo(o));
  o.number='<b>歷史單號</b>';
  action(o,'refund');
  assert.ok($('dialog').innerHTML.includes('今次只會記錄退款'));
  assert.ok(!$('dialog').innerHTML.includes('回補庫存'));
  assert.ok($('dialog').innerHTML.includes('&lt;b&gt;歷史單號&lt;/b&gt;'));
  assert.throws(()=>transition(s,o.id,'refund','yes'),/未能核對交付/);
  transition(s,o.id,'refund');
  assert.equal(o.state,'refunded');assert.equal(i.stock,0);
  assert.equal(sum(s.money,row=>row.amount),0);
 }finally{d=original;closeBox()}
});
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
await test('import error download preserves physical lines and escapes unsafe cells',()=>{
 const source=parseImportCSV('SKU,Product,Stock,Price\n\nA,"Bag\nBlue",wrong,10\nB,@name,2,=1+2\nC,short');
 const shop=blank('CSV'),result=previewImport(shop,source,guessImportMapping(source.columns),true);
 assert.equal(result.data,null);assert.equal(shop.items.length,0);
 const rows=importErrorCSV(source,result);
 assert.deepEqual(rows.slice(1).map(r=>r[0]),[3,5,6]);
 assert.match(rows[1][2],/現貨（第 3 欄）/);assert.match(rows[2][2],/售價（第 4 欄）/);
 assert.match(rows[3][2],/欄數/);assert.ok(csv(rows).includes(`"'@name","2","'=1+2"`));
});
await test('CSV mapping previews 20 rows, blocks duplicate and invalid stock, preserves old fields',()=>{
 const shop=blank('Import');upsert(shop,{id:'existing',sku:'OLD',name:'Existing',specs:[],price:1000,cost:400,stock:5,low:2,img:'data:image/png;base64,AA=='},true);
 const rows=Array.from({length:20},(_,i)=>[i===0?'OLD':'SKU-'+i,'Product '+i,'25',i===4?'wrong':'10']);
 rows[6][0]=rows[5][0];
 const original=structuredClone(shop),source=parseImportCSV(csv([['SKU','Product','Price','Stock'],...rows]));
 const mapping=guessImportMapping(source.columns),first=previewImport(shop,source,mapping,true);
 assert.equal(first.totals.update,1);assert.equal(first.totals.duplicate,2);assert.equal(first.totals.error,1);assert.equal(first.totals.new,16);
 assert.equal(first.data,null);
 assert.ok(mergeEqual(original,shop));assert.equal(first.rows[0].beforeStock,5);assert.equal(first.rows[0].afterStock,10);
 rows[4][3]='10';rows[6][0]='SKU-6';const corrected=previewImport(shop,parseImportCSV(csv([['SKU','Product','Price','Stock'],...rows])),mapping,true);
 assert.equal(corrected.totals.new,19);assert.equal(corrected.totals.update,1);assert.equal(corrected.totals.error,0);
 assert.equal(corrected.data.items[0].cost,400);assert.equal(corrected.data.items[0].low,2);assert.equal(corrected.data.items[0].img,shop.items[0].img);assert.equal(shop.items[0].stock,5);
 assert.throws(()=>previewImport(shop,source,mapping.map((v,i)=>i===4?mapping[0]:v),true),/同一 CSV 欄/);
});
await test('CSV stock modes distinguish opening, replacement and additional stock',()=>{
 const shop=blank('Stock import');
 const existing={id:'existing',sku:'OLD',name:'Existing',specs:[],price:1000,cost:400,stock:5,low:2};
 upsert(shop,existing,true);
 place(shop,{existing:3},{customer:'demo',ship:'自取',hours:24,method:'現金'},true);
 const source=parseImportCSV('SKU,Product,Price,Stock\nOLD,Existing,10,2\nNEW,New,20,4'),mapping=guessImportMapping(source.columns);
 const replace=previewImport(shop,source,mapping,true);
 assert.equal(replace.rows[0].status,'error');
 assert.match(replace.rows[0].error,/留貨及待出貨/);
 assert.equal(replace.data,null);assert.equal(shop.items.length,1);assert.equal(existing.stock,5);
 const add=previewImport(shop,source,mapping,true,'add');
 assert.equal(add.rows[0].inputStock,2);assert.equal(add.rows[0].afterStock,7);
 assert.equal(add.rows[1].afterStock,4);assert.equal(add.data.items[0].cost,400);assert.equal(add.data.moves.length,shop.moves.length+2);
 assert.ok(add.data.moves.some(m=>m.itemId===existing.id&&m.delta===2&&m.after===7&&m.reason==='盤點調整'));
 assert.throws(()=>previewImport(shop,source,mapping,true,'unknown'),/庫存更新方式/);
 source.rows[0][3]='999999';
 const overflow=previewImport(shop,source,mapping,true,'add');
 assert.match(overflow.rows[0].error,/999,999/);assert.equal(overflow.data,null);
 source.rows[0][3]='-1';
 assert.equal(previewImport(shop,source,mapping,true,'add').data,null);
});
await test('CSV cost_known flag round-trips zero cost and keeps legacy CSV zero unknown',()=>{
 const shop=blank('Cost CSV');shop.items=[{id:'z',sku:'Z',name:'Known zero',price:100,cost:0,costKnown:true,stock:1,low:0},{id:'u',sku:'U',name:'Unknown zero',price:100,cost:0,stock:1,low:0},{id:'p',sku:'P',name:'Known positive',price:100,cost:50,stock:1,low:0}];
 const output=csv(productCSV(shop.items)),outRows=readCSV(output),flagAt=outRows[0].indexOf('成本已核實');assert.ok(flagAt>=0);const flagOf=sku=>outRows.find(r=>r[0]===sku)[flagAt];assert.equal(flagOf('Z'),'是');assert.equal(flagOf('U'),'否');assert.equal(flagOf('P'),'否');
 const source=parseImportCSV(output),mapping=guessImportMapping(source.columns);assert.equal(mapping[21],flagAt);const round=previewImport(blank('Cost CSV roundtrip'),source,mapping,true);assert.ok(round.data);const rz=round.data.items.find(i=>i.sku==='Z'),ru=round.data.items.find(i=>i.sku==='U'),rp=round.data.items.find(i=>i.sku==='P');assert.equal(rz.costKnown,true);assert.notEqual(ru.costKnown,true);assert.notEqual(rp.costKnown,true);assert.equal(rz.cost,0);assert.equal(rp.cost,50);
 const legacy=parseImportCSV(csv([header,['OLDZERO','Legacy zero','','',10,0,1,0]])),legacyMap=guessImportMapping(legacy.columns);assert.equal(legacyMap[21],-1);const oldResult=previewImport(blank('Old CSV'),legacy,legacyMap,true);assert.ok(oldResult.data);assert.notEqual(oldResult.data.items[0].costKnown,true);
 const bad=parseImportCSV(csv([[...header,'成本已核實'],['BAD','Bad flag','','',10,1,1,0,'是']])),badResult=previewImport(blank('Bad CSV'),bad,guessImportMapping(bad.columns),true);assert.equal(badResult.data,null);assert.match(badResult.rows[0].error,/成本已核實/);
 const loaded=blank('Load new CSV');loadCSV(loaded,output);assert.equal(loaded.items.find(i=>i.sku==='Z').costKnown,true);assert.notEqual(loaded.items.find(i=>i.sku==='U').costKnown,true);
});
await test('CSV add preview persists its mode and rejects a stale confirmation',async()=>{
 const original={d,pro,path:location.pathname,FormData:globalThis.FormData};
 d=blank('CSV preview');pro=true;location.pathname='/demo';
 globalThis.FormData=class {constructor(fields){return Object.entries(fields)}};
 try{
  upsert(d,{id:'existing',sku:'OLD',name:'Existing',specs:[],price:1000,cost:400,stock:5,low:2},true);
  const source=parseImportCSV('SKU,Product,Price,Stock\nOLD,Existing,10,2\nNEW,New,20,4'),mapping=guessImportMapping(source.columns);
  importMapping(source,mapping);
  assert.match($('dialog').innerHTML,/value="replace" selected/);
  importPreview(source,mapping);
  assert.match($('dialog').innerHTML,/現貨（覆蓋） 5 → 2/);
  importPreview(source,mapping,'add');
  assert.match($('dialog').innerHTML,/現貨（增加 2 件） 5 → 7/);
  assert.match($('dialog').innerHTML,/起始現貨 新增 → 4/);
  $('#changeImportMapping').onclick();
  assert.match($('dialog').innerHTML,/value="add" selected/);
  importPreview(source,mapping,'add');
  upsert(d,{...d.items[0],stock:6},true);
  const submitPreview=()=> $('dialog').querySelector('form').onsubmit({preventDefault(){},target:{}});
  await submitPreview();
  assert.match($('#error').textContent,/資料已變更，請重新預覽/);
  assert.equal(d.items.length,1);assert.equal(d.items[0].stock,6);
  importPreview(source,mapping,'add');
  await submitPreview();
  assert.equal(d.items.length,2);assert.equal(d.items[0].stock,8);assert.equal(d.items[1].stock,4);
 }finally{d=original.d;pro=original.pro;location.pathname=original.path;globalThis.FormData=original.FormData;closeBox()}
});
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
await test('separate checkout and inventory workspaces and delisting',async()=>{await dispatch('tab:8');assert.ok($('main').innerHTML.includes('庫存管理'));assert.ok(!$('#tiles').innerHTML.includes('data-do="plus:'));assert.ok($('#tiles').innerHTML.includes('data-do="edit:'));await dispatch('tab:0');assert.ok($('main').innerHTML.includes('快速開單'));assert.ok(!$('#tiles').innerHTML.includes('data-do="edit:'));assert.ok($('#tiles').innerHTML.includes('data-do="plus:'));const s=blank('Delist');upsert(s,{id:'a',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:5,low:1,img:'',archived:true},true);assert.throws(()=>place(s,{a:1},{ship:'自取',customer:'Guest',hours:24,method:'現金'},true),/下架/);});
await test('merchant daily reconciles creator and collector separately without merging same names',()=>{
 const shop=blank('Merchant'),actor={id:'staff:a',name:'阿明'},collector={id:'staff:b',name:'阿明'};
 upsert(shop,{id:'A',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:10,low:1,img:''},true);
 const o=place(shop,{A:2},{ship:'自取',customer:'散客',method:'現金',mode:'direct',directState:'unpaid'},true);
 applyMerchantStamp(shop,{actor,orders:[o.id],money:[],moves:0});
 const p=recordOrderPayment(shop,o.id,'payment',1000,'現金',day(),'A');
 applyMerchantStamp(shop,{actor:collector,orders:[],money:[p.id],moves:0});
 let x=merchantDay(shop,day());assert.equal(x.created,1);assert.equal(x.revenue,0n);assert.equal(x.received,1000n);
 const p2=recordOrderPayment(shop,o.id,'payment',1000,'現金',day(),'B');
 applyMerchantStamp(shop,{actor:collector,orders:[],money:[p2.id],moves:0});
 x=merchantDay(shop,day());assert.equal(x.groups.length,2);assert.equal(x.groups.find(g=>g.id===actor.id).revenue,2000n);assert.equal(x.groups.find(g=>g.id===collector.id).received,2000n);assert.equal(x.units,2);
 shop.items[0].price=2500;assert.equal(merchantDay(shop,day()).revenue,2000n);
});
await test('merchant daily excludes unpaid holds, preserves physical stock and unknown history',()=>{
 const shop=blank('Merchant');upsert(shop,{id:'A',sku:'A',name:'Bag',specs:[],price:1000,cost:200,stock:10,low:1,img:''},true);
 const hold=place(shop,{A:3},{ship:'自取',customer:'客人',method:'現金',mode:'hold',hours:24},true);
 assert.equal(shop.items[0].stock,10);assert.equal(held(shop,'A'),3);assert.equal(free(shop,shop.items[0]),7);assert.equal(shop.money.length,0);assert.equal(merchantDay(shop,day()).created,0);
 transition(shop,hold.id,'cancel');assert.equal(free(shop,shop.items[0]),10);
 const order=place(shop,{A:1},{ship:'自取',customer:'散客',method:'現金',mode:'direct',directState:'sent'},true);
 assert.equal(shop.items[0].stock,9);shop.money.unshift({id:'manual',date:day(),amount:-100});
 const x=merchantDay(shop,day());assert.equal(x.groups.length,1);assert.equal(x.groups[0].id,'unknown');assert.equal(x.manualOut,100n);assert.equal(x.received,1000n);assert.equal(order.lines[0].price,1000);
});
await test('bulk price adjustment modes keep integer cents and reject invalid values',()=>{
 assert.equal(bulkPriceAfter(1000,'指定新價','12.50'),1250);
 assert.equal(bulkPriceAfter(1000,'固定差額','-2.50'),750);
 assert.equal(bulkPriceAfter(1000,'固定差額','2.50'),1250);
 assert.equal(bulkPriceAfter(1000,'百分比','12.5'),1125);
 assert.equal(bulkPriceAfter(999,'百分比','-10'),899);
 for(const [mode,value] of [['固定差額','0'],['固定差額','abc'],['百分比','-100'],['百分比','0'],['指定新價','-1']])assert.throws(()=>bulkPriceAfter(1000,mode,value));
});
await test('stock adjustment reason categories preserve audit labels and validation',()=>{
 assert.equal(stockAdjustmentReason('缺一件','損壞'),'損壞：缺一件');
 assert.equal(stockAdjustmentReason('收貨','補貨'),'補貨：收貨');
 assert.equal(stockAdjustmentReason(''),'盤點調整');
 assert.equal(stockAdjustmentReason('盤點發現少兩件'),'盤點調整：盤點發現少兩件');
 assert.throws(()=>stockAdjustmentReason('x','未知'),/類別/);
 const shop=blank('Reason');
 upsert(shop,{id:'a',sku:'A',name:'Bag',specs:[],price:100,cost:0,stock:5,low:1,img:''},true);
 upsert(shop,{...shop.items[0],stock:3},true,'破損','損壞');
 assert.equal(shop.moves[0].reason,'損壞：破損');
});
console.log(checks+' test groups passed')
})().catch(e=>{console.error(e);process.exitCode=1})
