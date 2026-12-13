// A recovery kit holds two independent secrets. Only the access token reaches the API.
async function recoveryWrap(file,password){
 const material=await crypto.subtle.importKey('raw',enc.encode(password),'PBKDF2',false,['deriveBits'])
 const raw=await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:bin(file.salt),iterations:600000},material,256)
 const kit={format:'Tallymint-Recovery-1',user:file.user,access:b64(random(32)),secret:b64(random(32))}
 const iv=random(12), key=await crypto.subtle.importKey('raw',bin(kit.secret),'AES-GCM',false,['encrypt'])
 const aad=enc.encode(JSON.stringify([kit.format,file.user,file.salt]))
 const wrapped=b64(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:aad},key,raw))
 const envelope={iv:b64(iv),wrapped}
 await recoveryOpen(kit,envelope,file)
 return {kit,envelope}
}
async function recoveryOpen(kit,envelope,file){
 check(kit.format==='Tallymint-Recovery-1'&&kit.user===file.user&&bin(kit.secret).length===32,'復原檔案不符')
 const key=await crypto.subtle.importKey('raw',bin(kit.secret),'AES-GCM',false,['decrypt'])
 const aad=enc.encode(JSON.stringify([kit.format,file.user,file.salt]))
 const raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:bin(envelope.iv),additionalData:aad},key,bin(envelope.wrapped))
 return openSealed(file,await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['decrypt']))
}
function recoveryFactor(){return input('factor','如已啟用雙重驗證，請輸入驗證碼或備用碼','','text','autocomplete="one-time-code" maxlength="100"')}
function setupRecovery(){
 modal('建立復原檔案',sub('此檔案可用於重設密碼及解密資料。請離線保管，切勿傳給任何人。重新建立或更改密碼會使舊檔失效。')+input('pw','目前密碼','','password','required autocomplete="current-password"')+recoveryFactor()+submit('建立及下載'),async f=>{
  const {file,revision}=await cloud('/api/shop')
  check(file.user===session.user,'登入店舖已變更，請重新登入')
  const {kit,envelope}=await recoveryWrap(file,f.pw)
  await cloud('/api/recovery/setup','POST',{expected_shop:file.user,password:f.pw,revision,access:kit.access,envelope,factor:f.factor})
  download('Tallymint-Recovery-'+file.user+'.json',JSON.stringify(kit),'application/json')
  closeBox();toast('請將復原檔案移至安全的離線位置')
 })
}
function recoverOwner(){
 modal('用復原檔案重設密碼',sub('只接受預先建立的復原檔案。完成後所有店主裝置會登出，請重新建立復原檔案。舊備份仍需要舊密碼。')+'<label>復原檔案<input type="file" required name="kit" accept=".json"></label>'+recoveryFactor()+input('pw','新密碼','','password','required minlength="10" maxlength="200" autocomplete="new-password"')+input('again','確認密碼','','password','required autocomplete="new-password"')+submit('解密及重設'),async f=>{
  check(f.pw===f.again&&f.kit.size<2048,'請核對檔案及密碼')
  const kit=JSON.parse(await f.kit.text())
  check(kit.format==='Tallymint-Recovery-1'&&typeof kit.access==='string','復原檔案不符')
  const r=await cloud('/api/recovery/open','POST',{user:kit.user,access:kit.access,factor:f.factor})
  const state=await recoveryOpen(kit,r.envelope,r.file)
  const salt=b64(random(16)),key=await keyFor(f.pw,salt),file=await seal(state,key,salt,kit.user)
  check(mergeEqual(await openSealed(file,key),state),'重新加密失敗')
  await cloud('/api/recovery/reset','POST',{ticket:r.ticket,user:kit.user,password:f.pw,file})
  auth();toast('已重設密碼，請重新登入')
 })
}
