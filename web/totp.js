// Encode locally. Never send the enrolment secret to an image service.
window.renderTotpQR = function (container, secret, account, issuer = 'Tallymint') {
  container.replaceChildren()
  if (!account || !secret || typeof window.qrcode !== 'function') return
  const label = encodeURIComponent(issuer) + ':' + encodeURIComponent(account)
  const params = new URLSearchParams({secret, issuer, algorithm: 'SHA1', digits: '6', period: '30'})
  const qr = window.qrcode(0, 'M')
  qr.addData('otpauth://totp/' + label + '?' + params.toString().replaceAll('+', '%20'))
  qr.make()
  const count = qr.getModuleCount(), scale = 6
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = (count + 8) * scale
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', '雙重驗證 QR Code')
  canvas.style.cssText = 'display:block;margin:8px auto;width:min(100%,242px);height:auto;border-radius:12px'
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  ctx.fillStyle = '#103d34'
  for (let y = 0; y < count; y++) {
    for (let x = 0; x < count; x++) {
      if (qr.isDark(y, x)) ctx.fillRect((x + 4) * scale, (y + 4) * scale, scale, scale)
    }
  }
  container.append(canvas)
}
