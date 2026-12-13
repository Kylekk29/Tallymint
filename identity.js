
// Owner step-up. Keep the code out of the URL and all persistent client state.
async function identityCloud(path,method,body){
 try{return await cloud(path,method,body)}
 catch(err){
  if(!err.data?.mfa_required)throw err
  let mfa=await new Promise(resolve=>{
   let box=document.createElement('dialog')
   box.innerHTML='<form class="stack" style="padding:1.25rem"><h2>雙重驗證</h2><label>請輸入新的驗證碼或一次性備用碼<input required autofocus type="password" name="mfa" autocomplete="one-time-code" maxlength="24"></label><button>驗證</button><button class="ghost" type="button">取消</button></form>'
   let code=''
   box.querySelector('form').onsubmit=e=>{e.preventDefault();code=e.target.elements.mfa.value.trim();box.close()}
   box.querySelector('.ghost').onclick=()=>box.close()
   box.onclose=()=>{box.remove();resolve(code)}
   document.body.append(box);box.showModal()
  })
  if(!mfa)throw Error('已取消驗證')
  return cloud(path,method,{...body,mfa})
 }
}

async function identityOpen(staffMode=false){
 const request=data=>identityCloud('/api/identity','POST',staffMode?data:{...data,expected_shop:session.user})
 const box=document.createElement('dialog')
 box.style.cssText='width:min(460px,94vw);max-height:90dvh;overflow:auto;overflow-wrap:anywhere;padding:1.2rem'
 box.innerHTML='<header class="line"><h2>'+(staffMode?'員工登入':'帳戶安全與員工')+'</h2><button type="button" class="ghost small">關閉</button></header><p role="alert"></p><section class="stack"></section>'
 const section=box.querySelector('section'),alert=box.querySelector('p')
 box.querySelector('button').onclick=()=>box.close()
 box.onclose=()=>box.remove()
 document.body.append(box);box.showModal()
 const password='<label>店主目前密碼<input required type="password" name="password" maxlength="200" autocomplete="current-password"></label>'
 const login='<label>員工帳號<input required name="login" maxlength="40" minlength="3" autocapitalize="none" autocomplete="username"></label>'
 function form(action,title,fields){
  return '<form class="stack" data-intent="'+action+'">'+fields+'<button>'+title+'</button></form>'
 }
 function back(text){
  section.innerHTML='<p style="white-space:pre-wrap"></p><button>返回管理頁面</button>'
  section.querySelector('p').textContent=text
  section.querySelector('button').onclick=load
 }
 async function load(){
  alert.textContent=''
  if(staffMode){
   section.innerHTML=form('staff_login','登入員工工作台','<label>店舖帳號<input name="shop" required maxlength="40" autocapitalize="none"></label>'+login+'<label>員工密碼（首次接受邀請時自訂，最少 10 個字元）<input required type="password" name="password" autocomplete="current-password" minlength="10" maxlength="200"></label><label>一次性邀請碼（已註冊請留空）<input name="invite" maxlength="100" autocomplete="off"></label>')+form('staff_logout','登出此裝置的員工帳戶','')
   return
  }
  try{
   const s=await request({action:'status'})
   section.innerHTML='<h3>雙重驗證 · '+(s.enabled?'已啟用':'尚未啟用')+'</h3>'+form(s.enabled?'disable':'begin',s.enabled?'停用雙重驗證':'設定驗證器',password)+'<h3>員工管理</h3>'+form('invite','建立一天有效的邀請碼',login+'<label>員工權限<select name="role"><option value="sales">銷售</option><option value="stock">庫存</option></select></label>'+password)
   for(const [list,state] of [[s.users,'已加入'],[s.pending,'待接受']]){
    for(const item of list){
     section.insertAdjacentHTML('beforeend','<details><summary>'+esc(item.login)+' · '+(item.role==='stock'?'庫存':'銷售')+' · '+state+'</summary>'+form('revoke','撤銷此帳號及邀請','<input type="hidden" name="login" value="'+esc(item.login)+'">'+password)+'</details>')
    }
   }
  }catch(err){alert.textContent=err.message}
 }
 let busy=false
 section.onsubmit=async e=>{
  e.preventDefault()
  if(busy)return
  busy=true
  const formEl=e.target,body=Object.fromEntries(new FormData(formEl))
  let action=formEl.dataset.intent
  if(action==='staff_login'&&body.invite)action='accept'
  alert.textContent='處理中…'
  try{
   const data=await request({...body,action})
   alert.textContent=''
   if(action==='begin'){
    section.innerHTML='<p>請在驗證器加入以下密鑰，選擇每 30 秒更新的 6 位數驗證碼（SHA-1）。請在 5 分鐘內完成。</p><code>'+esc(data.seed)+'</code>'+form('confirm','啟用雙重驗證',password+'<label>驗證碼<input name="code" required inputmode="numeric" maxlength="6" autocomplete="one-time-code"></label>')
   }else if(data.codes)back('已啟用。請離線保存以下一次性備用碼，關閉後不會再次顯示。備用碼無法解密店舖資料。\n\n'+data.codes.join('\n'))
   else if(data.invite)back('請親自核實員工身分，再私下分享店舖帳號、員工帳號及以下一次性邀請碼。\n\n'+data.invite)
   else if(data.role){box.close();await merchantOpen(data.role,body.shop)}
   else if(action==='staff_logout'){await load();alert.textContent='員工帳戶已登出'}
   else await load()
  }catch(err){if(box.open){alert.textContent=err.message;box.scrollTop=0}else toast(err.message)}
  finally{busy=false}
 }
 await load()
}
