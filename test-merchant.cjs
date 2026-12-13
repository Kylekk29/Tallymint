const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs')
class Element{
  constructor(tag){this.tag=tag;this.children=[];this.text='';this.value=''}
  append(...nodes){this.children.push(...nodes)}
  prepend(node){this.children.unshift(node)}
  replaceChildren(...nodes){this.children=nodes}
  get childElementCount(){return this.children.length}
  get textContent(){return this.text+this.children.map(c=>c.textContent).join('')}
  set textContent(v){this.text=v}
  set innerHTML(v){throw Error('Untrusted HTML')}
  setAttribute(){}
  focus(){}
  showModal(){this.open=true}
  all(){return [this,...this.children.flatMap(c=>c.all())]}
}
const document={body:new Element('body'),getElementById(){},createElement:t=>new Element(t)}
const calls=[]
let role='owner',fail=false
const item={id:'a',sku:'sku',name:'<img src=x>',qty:4,reserved:1,price:1205,cost:500}
const order={id:'order',item_id:'a',qty:2,total:2410,paid:1000,refunded:0,returned:0,status:'sold',price:1205,created:1}
async function cloud(path,method,data){
  calls.push({path,method,data})
  if(fail)throw Error('Offline')
  if(method==='POST')return {ok:true}
  return {role,shop:role==='owner'?'merchant':'測試店',items:[item],orders:[order],payments:[],customers:[],purchases:[],suppliers:[],movements:[],report:{}}
}
const ctx=vm.createContext({TextEncoder,TextDecoder,crypto,document,cloud,session:{user:"merchant"},confirm:()=>true})
vm.runInContext(fs.readFileSync('core.js','utf8').replace('__PUBLIC__','{}')+'\n'+fs.readFileSync('merchant.js','utf8'),ctx)
const find=(tag,text)=>document.body.all().find(e=>e.tag===tag&&(!text||e.textContent===text))
const click=text=>find('button',text).onclick()
const flush=()=>new Promise(resolve=>setImmediate(resolve))
;(async()=>{
  const legacy={items:[{...item,stock:5,customer:'private',img:'secret'}],orders:[]}
  assert.deepEqual(Object.keys(ctx.merchantImport(legacy)[0]),['sku','name','qty','cost','price'])
  legacy.orders.push({state:'hold',lines:[{id:'a',qty:1}]})
  assert.throws(()=>ctx.merchantImport(legacy),/留貨/)
  const receipt=ctx.merchantReceipt('小店',order,item,[{order_id:order.id,kind:'payment',method:'FPS',amount:1000,reference:'secret'}])
  assert.match(receipt,/尚欠 HK\$14\.10/)
  assert.doesNotMatch(receipt,/secret/)
  await ctx.merchantOpen(role,'小店')
  assert.ok(document.body.textContent.includes(item.name))
  assert.equal(find('img'),undefined)
  click('訂單')
  click('收取 HK$14.10 或部分款項')
  const form=find('form')
  const fields=form.all().filter(e=>e.tag==='input')
  fields[0].value='3.05'
  fields[2].value='memo'
  fail=true
  form.onsubmit({preventDefault(){}})
  await flush()
  const first=calls.at(-1)
  assert.equal(first.data.amount,305)
  assert.equal(first.data.action,'payment')
  assert.equal(first.path,'/api/commerce')
  const op=first.data.op
  fail=false
  await click('重試同一筆交易')
  assert.equal(calls.at(-2).data.op,op)
  for(role of ['sales','stock']){
    document.body.replaceChildren()
    await ctx.merchantOpen(role,'測試店')
    assert.equal(calls.at(-1).path,'/api/staff/commerce')
    assert.equal(find('button','報表'),undefined)
    if(role==='sales'){
      assert.equal(find('button','採購'),undefined)
      click('訂單')
      assert.equal(find('button','退款'),undefined)
      assert.ok(find('button','單據'))
    }else{
      assert.equal(find('button','訂單'),undefined)
      assert.ok(find('button','採購'))
    }
  }
  console.log('PASS merchant workspace roles, import privacy, receipt, retry and cents')
})().catch(e=>{console.error(e);process.exitCode=1})
