// A separate, online-only workspace. Never mutate or silently upload the encrypted shop.
function merchantImport(shop){
  check(shop.items.length,'舊貨品清單是空的')
  check(!shop.items.some(i=>held(shop,i.id)>0),'請先處理舊清單的留貨及待出貨訂單')
  return shop.items.map(i=>({sku:i.sku,name:[i.name,i.color,i.size].filter(Boolean).join(' · '),qty:i.stock,cost:i.cost,price:i.price}))
}
function merchantReceipt(shop,order,item,payments){
  const amount=order.paid-order.refunded
  return [shop,'交易單據 · '+order.id, new Date(order.created*1000).toLocaleString('zh-HK',{timeZone:'Asia/Hong_Kong'})+' 香港時間',
    item.sku+' · '+item.name, order.qty+' × '+dollars(order.price),'原單總額 '+dollars(order.total),
    '已收 '+dollars(order.paid)+'　已退 '+dollars(order.refunded),'淨收 '+dollars(amount),
    ...(['sold','reserved'].includes(order.status)?['原單尚欠 '+dollars(Math.max(0,order.total-order.paid))]:['已取消或逾期']),
    '已退貨 '+order.returned+' 件',...payments.filter(p=>p.order_id===order.id).map(p=>
      (p.kind==='refund'?'退款':'收款')+' · '+p.method+' '+dollars(p.amount)),
    '以上款項由商戶手動記錄，未經銀行核實。'].join('\n')
}

async function merchantOpen(role='owner',shopName=''){
  if(document.getElementById('merchantDesk'))return
  const owner=role==='owner', stock=owner||role==='stock', sales=owner||role==='sales'
  const expectedShop=owner?session.user:shopName
  const endpoint=owner?'/api/commerce':'/api/staff/commerce'
  const shop=shopName||(owner?d.name:'Tallymint')
  const tabs={items:'庫存',...(sales?{orders:'訂單',payments:'收支',customers:'顧客'}:{}),
    ...(stock?{purchases:'採購',suppliers:'供應商',movements:'出入庫'}:{}),...(owner?{report:'報表'}:{})}
  const states={reserved:'留貨',sold:'已售',cancelled:'已取消',expired:'已逾期',draft:'草稿',issued:'已發出',partial:'部分收貨',received:'已收齊'}
  const time=t=>new Date(t*1000).toLocaleString('zh-HK',{timeZone:'Asia/Hong_Kong'})
  let state,tab='items',busy=false,byItem,byCustomer,bySupplier,historyByCustomer
  function el(tag,text,cls){
    const n=document.createElement(tag)
    if(text!=null)n.textContent=text
    if(cls)n.className=cls
    return n
  }
  function button(label,fn,primary=false){
    const b=el('button',label,primary?'primary':'')
    b.type='button'
    b.onclick=()=>{if(!busy)return fn()}
    return b
  }
  const box=el('dialog'),top=el('div',null,'head md-row'),msg=el('p'),body=el('section'),bar=el('div',null,'md-row')
  box.id='merchantDesk'
  box.setAttribute('aria-label','網上交易工作台')
  msg.setAttribute('role','status')
  top.append(el('h2','網上交易'),button('重新整理',()=>refresh()),button('匯出',()=>state&&download('transactions.json',JSON.stringify(state),'application/json')),button('關閉',()=>box.close()))
  box.append(el('style',`
    #merchantDesk{width:min(930px,96%);overflow-wrap:anywhere}
    #merchantDesk section{display:grid;gap:14px;padding:16px 20px 30px;background:#f6f6fa}
    #merchantDesk .md-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
    #merchantDesk h2,#merchantDesk h3{flex:1;min-width:100px}
    #merchantDesk button{font-size:14px;padding:9px 12px;min-height:40px}
    #merchantDesk button.primary{background:var(--accent);color:white}
    #merchantDesk .md-tabs{display:flex;gap:6px;overflow:auto;padding:12px 16px}
    #merchantDesk .md-tabs button{flex:none}
    #merchantDesk article,#merchantDesk form{display:grid;gap:10px;background:white;padding:16px;border:1px solid var(--line);border-radius:16px}
    #merchantDesk [role=status]:not(:empty){padding:10px 20px;background:#fff2cc;color:#603a06}
    #merchantDesk input[type=checkbox]{width:auto;min-height:20px;margin-right:8px;vertical-align:middle}
    #merchantDesk pre{white-space:pre-wrap;font:inherit;line-height:2}
    #merchantDesk .md-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(235px,100%),1fr));gap:12px}
    @media print{body:has(#merchantDesk .md-print)>:not(#merchantDesk), #merchantDesk>:not(section), #merchantDesk section>:not(.md-print){display:none!important}
      #merchantDesk:has(.md-print){box-shadow:none;position:static;max-height:none;width:100%} #merchantDesk::backdrop{background:none}}
  `),top,msg,bar,body)
  bar.className='md-tabs'
  box.oncancel=e=>{if(busy)e.preventDefault()}
  box.onclose=()=>box.remove()
  document.body.append(box)
  box.showModal()
  const notice=s=>{msg.textContent=s;box.scrollTop=0}
  const item=id=>byItem.get(id)
  const label=i=>i.sku+' · '+i.name
  const available=i=>i.qty-i.reserved
  const ask=(label,fn)=>button(label,()=>{if(confirm('確定要'+label+'？'))fn()})
  async function refresh(message=''){
    busy=true
    body.replaceChildren()
    bar.replaceChildren()
    notice('正在更新…')
    try{
      state=await cloud(endpoint)
      check(state.role===role&&state.shop===expectedShop,'權限已更改，請重新登入')
      const index=rows=>new Map(rows.map(r=>[r.id,r]))
      byItem=index(state.items)
      byCustomer=index(state.customers)
      bySupplier=index(state.suppliers)
      historyByCustomer=new Map()
      for(const o of state.orders){
        if(!historyByCustomer.has(o.customer_id))historyByCustomer.set(o.customer_id,[])
        historyByCustomer.get(o.customer_id).push(o)
      }
      if(box.open)render(message)
    }catch(e){state=null;body.replaceChildren();bar.replaceChildren();notice(message+' '+e.message+'，請重新整理。')}
    finally{busy=false}
  }
  async function send(payload){
    if(busy)return
    payload.expected_shop=expectedShop
    payload.op??=crypto.randomUUID()
    busy=true
    notice('正在儲存…')
    try{
      const result=await cloud(endpoint,'POST',payload)
      check(result.ok,'未能確認結果')
      if(payload.action==='import'&&session){
        session.entitlement.legacy_readonly=true
        merchantRefreshLegacy()
      }
    }catch(e){
      busy=false
      notice(e.message)
      if(!e.status||e.status>=500){
        bar.replaceChildren()
        body.replaceChildren(el('p','未能確認結果。請用相同交易編號重試，或重新整理核對紀錄，切勿重複收款。'),el('small',payload.op),button('重試同一筆交易',()=>send(payload),true))
      }
      return
    }
    if(box.open)await refresh('已儲存。')
  }

  // Each field descriptor is [key, caption, input kind or options, initial value].
  const qty=['qty','數量','number',1],cost=['cost','單位成本（港元）','money','0.00']
  const names=['name','名稱','text']
  function edit(title,action,fields,base={},hint=''){
    notice('')
    const form=el('form'),grid=el('div',null,'md-fields')
    form.append(el('h3',title),el('small',hint),grid)
    body.replaceChildren(form)
    const inputs=[]
    for(const [key,caption,type,value] of fields){
      const field=el('label',caption),options=Array.isArray(type)
      const n=el(options?'select':'input')
      if(options){
        for(const [id,name] of type){
          const opt=el('option',name)
          opt.value=id
          n.append(opt)
        }
      }else{
        n.type=type==='money'?'text':type
        n.maxLength=['reference','method'].includes(key)?80:key==='sku'?60:100
        if(type==='money')n.inputMode='decimal'
        if(type==='number'){n.min=(action==='item'||key==='hold_minutes')?0:1;n.step=1}
      }
      if(value!=null)n.value=value
      n.required=key!=='customer_id'
      if(type==='checkbox')field.prepend(n)
      else field.append(n)
      grid.append(field)
      inputs.push({n,key,type})
    }
    const save=el('button','確認'+title,'primary')
    save.type='submit'
    const actions=el('div',null,'md-row')
    actions.append(save,button('返回',()=>render()))
    form.append(actions)
    form.onsubmit=e=>{
      e.preventDefault()
      if(busy)return
      try{
        const payload={action,...base}
        for(const {n,key,type} of inputs){
          if(key==='customer_id'&&!n.value)continue
          payload[key]=key==='restock'?n.value==='yes':type==='number'?integer(n.value):type==='money'?cents(n.value,key==='cost'):type==='checkbox'?n.checked:n.value.trim()
        }
        send(payload)
      }catch(e){notice(e.message)}
    }
    inputs[0]?.n.focus()
  }
  const itemOptions=()=>state.items.map(i=>[i.id,label(i)+' · 可售 '+available(i)])
  function order(i){
    tab='orders'
    edit('建立訂單','order',[
      ['item_id','貨品',itemOptions(),i.id],qty,['customer_id','顧客',[['','散客'],...state.customers.map(c=>[c.id,c.name])]],
      ['hold_minutes','留貨分鐘（0 即時出售）','number',0]
    ],{},'售價以伺服器為準。即時出售會扣減庫存，收款請另行記錄。')
  }
  function payment(o,refund=false){
    edit(refund?'記錄退款':'記錄收款',refund?'refund':'payment',[
      ['amount','金額（港元）','money',((refund?o.paid-o.refunded:o.total-o.paid)/100).toFixed(2)],
      ['method','付款方式','text','FPS'],['reference','交易參考編號','text']
    ],{id:o.id},'訂單 '+o.id+'。請先核對實際交易，可修改金額記錄訂金或部分款項。系統不會轉賬或驗證付款。')
  }
  function receipt(o){
    const text=merchantReceipt(shop,o,item(o.item_id),state.payments)
    const row=el('div',null,'md-row')
    row.append(button('列印或另存 PDF',()=>window.print(),true),button('下載文字單據',()=>download('receipt-'+o.id+'.txt',text)),button('返回',()=>render()))
    notice('')
    body.replaceChildren(el('pre',text,'md-print'),row)
  }
  function render(message=''){
    notice(message)
    bar.replaceChildren()
    for(const [key,label] of Object.entries(tabs)){
      const b=button(label,()=>{tab=key;render()},key===tab)
      b.setAttribute('aria-pressed',String(key===tab))
      bar.append(b)
    }
    const tools=el('div',null,'md-row'),list=el('div',null,'stack')
    tools.append(el('h3',tabs[tab]))
    body.replaceChildren(tools)
    if(tab==='items'){
      body.append(el('small','此處使用獨立網上庫存。舊清單不會同步，請勿在兩邊出售相同存貨。貨品名稱、成本及交易資料會傳送到伺服器。'))
      if(stock)tools.append(button('新增貨品',()=>edit('新增貨品','item',[
        ['sku','SKU','text'],names,['qty','期初存貨','number',0],cost,['price','售價（港元）','money']
      ]),true))
      if(owner&&!state.items.length)tools.append(ask('匯入舊清單的款式、存貨、成本及售價到伺服器（撤銷查單連結、舊清單永久唯讀）',()=>{
        try{send({action:'import',revision:session.revision,items:merchantImport(d)})}catch(e){notice(e.message)}
      }))
    }
    if(tab==='purchases'){
      if(state.items.length&&state.suppliers.length){
        tools.append(button('建立採購單',()=>edit('建立採購單','purchase',[
          ['supplier_id','供應商',state.suppliers.map(s=>[s.id,s.name])],['item_id','貨品',itemOptions()],qty,cost,['eta','預計到貨日期','date',day()]
        ]),true))
      }else body.append(el('small','請先新增供應商和貨品。'))
    }
    if(tab==='customers')tools.append(button('新增顧客',()=>edit('新增顧客','customer',[
      ['name','顧客代號','text'],['consent','已取得顧客同意儲存紀錄','checkbox']
    ],{},'請只輸入代號，切勿輸入電話、電郵或地址。'),true))
    if(tab==='suppliers')tools.append(button('新增供應商',()=>edit('新增供應商','supplier',[names],{},'請只輸入代號。'),true))
    if(tab==='orders'&&state.items.length)tools.append(button('建立訂單',()=>order(state.items[0]),true))
    if(tab==='payments')body.append(el('small','在訂單記錄收款或退款。全部由商戶手動輸入，請與銀行或現金紀錄核對。'))
    if(tab==='report'){
      const r=state.report
      const grid=el('div',null,'md-fields')
      for(const [key,title] of Object.entries({sales:'銷售',cost:'銷售成本',margin:'毛利',cash:'現金流',procurement:'採購成本',low_stock:'低庫存款式',late:'逾期採購單'})){
        const tile=el('article')
        tile.append(el('small',title),el('h2',['low_stock','late'].includes(key)?String(r[key]):dollars(r[key])))
        grid.append(tile)
      }
      body.append(grid,el('small','網上交易累計數字。銷售為已售單總額扣除退款，現金流為收款減退款，未扣除採購成本。採購成本按實收貨量計算。低庫存指可售數量不多於 3 件。'))
      return
    }
    const rows=state[tab]
    let limit=60
    const search=el('input')
    search.type='search'
    search.placeholder='搜尋'+tabs[tab]
    search.setAttribute('aria-label',search.placeholder)
    if(rows.length)body.append(search)
    body.append(list)
    function draw(){
      list.replaceChildren()
      for(const r of rows){
        if(list.childElementCount>=limit){
          list.append(button('顯示更多',()=>{limit+=60;draw()}))
          break
        }
        const card=el('article'),actions=el('div',null,'md-row')
        const detail=s=>card.append(el('small',s))
        const title=s=>card.append(el('b',s))
        const act=(label,fn,primary)=>actions.append(button(label,fn,primary))
        const simple=(label,action)=>actions.append(ask(label,()=>send({action,id:r.id})))
        if(tab==='items'){
          title(label(r))
          detail('現貨 '+r.qty+' · 留貨 '+r.reserved+' · 可售 '+available(r)+(available(r)<=3?'　低庫存':''))
          detail('售價 '+dollars(r.price)+(stock?' · 成本 '+dollars(r.cost):''))
          if(sales&&available(r)>0)act('落單',()=>order(r),true)
        }else if(tab==='orders'){
          title(states[r.status]+' · '+label(item(r.item_id))+' × '+r.qty+' · '+dollars(r.total))
          detail(time(r.created)+' · '+r.id)
          const customer=byCustomer.get(r.customer_id)
          if(customer)detail('顧客 '+customer.name)
          detail('收款 '+dollars(r.paid)+' · 退款 '+dollars(r.refunded)+' · 退貨 '+r.returned+' 件')
          if(r.status==='reserved'){
            detail('留貨至 '+time(r.expires))
            simple('確認出售','confirm')
            simple('取消留貨','cancel')
          }
          if(['reserved','sold'].includes(r.status)&&r.paid<r.total)act('收取 '+dollars(r.total-r.paid)+' 或部分款項',()=>payment(r),true)
          if(['expired','cancelled'].includes(r.status)&&r.paid>r.refunded)detail('尚待退款 '+dollars(r.paid-r.refunded))
          if(owner&&r.paid>r.refunded)act('退款',()=>payment(r,true))
          if(owner&&r.status==='sold'&&r.returned<r.qty){
            const exchange=swap=>edit(swap?'換貨':'退貨',swap?'exchange':'return',[
              qty,['restock','退回貨品可重新出售？',[['yes','是，補回庫存'],['no','否，不補庫存']],'no'],
              ...(swap?[['item_id','換出貨品',itemOptions().filter(([id])=>id!==r.item_id)]]:[])
            ],{id:r.id},'可退 '+(r.qty-r.returned)+' 件。退款和新單收款須分開記錄。')
            act('退貨',()=>exchange(false))
            if(state.items.length>1)act('換貨',()=>exchange(true))
          }
          act('單據',()=>receipt(r))
        }else if(tab==='payments'){
          title((r.kind==='refund'?'退款':'收款')+' · '+dollars(r.amount)+' · '+r.method)
          detail(time(r.created)+' · 參考編號 '+r.reference)
          detail('訂單 '+r.order_id)
        }else if(tab==='customers'){
          title(r.name)
          const history=historyByCustomer.get(r.id)||[]
          for(const o of history)detail(time(o.created)+' · '+o.id+' · '+states[o.status]+' · '+dollars(o.total))
          if(owner){
            act('匯出顧客紀錄',()=>download('customer-'+r.id+'.json',JSON.stringify({customer:r,orders:history}),'application/json'))
            simple('刪除顧客代號','delete_customer')
          }
        }else if(tab==='suppliers'){
          title(r.name)
        }else if(tab==='purchases'){
          title(states[r.status]+' · '+label(item(r.item_id))+' · '+dollars(r.cost*r.qty))
          detail(bySupplier.get(r.supplier_id)?.name+' · 已收 '+r.received+' / '+r.qty+' 件')
          detail('預計 '+r.eta+(['issued','partial'].includes(r.status)&&r.eta<day()?' · 已逾期':'')+' · '+r.id)
          if(r.status==='draft')simple('標記已發出','issue')
          if(['issued','partial'].includes(r.status))act('收貨',()=>edit('收貨','receive',[['qty','本次到貨數量','number',r.qty-r.received]],{id:r.id}),true)
          if(['draft','issued','partial'].includes(r.status))simple('取消採購','cancel_purchase')
        }else if(tab==='movements'){
          title(label(item(r.item_id))+' · '+(r.qty>0?'+':'')+r.qty)
          detail(time(r.created)+' · '+({opening:'期初存貨',receive:'收貨',return:'退貨',exchange:'換貨',...states}[r.kind]||r.kind)+' · 留貨變動 '+r.held+' · '+r.source_id)
        }
        if(!card.textContent.toLowerCase().includes(search.value.trim().toLowerCase()))continue
        if(actions.childElementCount)card.append(actions)
        list.append(card)
      }
      if(!list.childElementCount)list.append(el('p',rows.length?'找不到相符紀錄':'暫無'+tabs[tab]+'紀錄'))
    }
    search.oninput=()=>{limit=60;draw()}
    draw()
  }
  await refresh()
}
