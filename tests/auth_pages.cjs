// Real Chromium + real loopback HTTPS acceptance for standalone /login and /register.
const { chromium, request } = require('playwright');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const net = require('node:net');
const readline = require('node:readline');
const { spawn, execFileSync } = require('node:child_process');
const assert = require('node:assert/strict');

const artifacts = path.resolve('browser-artifacts');
fs.mkdirSync(artifacts, { recursive: true });
const tempRoot = path.resolve('.local-pilot', 'auth-tests');
fs.mkdirSync(tempRoot, { recursive: true });
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const heading = (page, text) => page.getByRole('heading', { name: text, exact: true }).waitFor();

class LocalSMTPServer {
  constructor() {
    this.failNext = 0;
    this.failedAttempts = 0;
    this.messages = [];
    this.sockets = new Set();
  }

  async start() {
    this.server = net.createServer((socket) => {
      this.sockets.add(socket);
      socket.on('close', () => this.sockets.delete(socket));
      socket.on('error', () => {});
      socket.write('220 localhost Tallymint SMTP test\r\n');
      const state = { inData: false, data: [], sender: '', recipients: [] };
      const input = readline.createInterface({ input: socket });
      input.on('line', (line) => {
        if (state.inData) {
          if (line === '.') {
            state.inData = false;
            this.messages.push({ from: state.sender, to: state.recipients.slice(), data: state.data.concat('').join('\r\n') });
            state.data = [];
            socket.write('250 2.0.0 queued\r\n');
          } else {
            state.data.push(line.startsWith('..') ? line.slice(1) : line);
          }
          return;
        }
        const upper = line.toUpperCase();
        if (upper.startsWith('EHLO ')) socket.write('250-localhost\r\n250 SIZE 1048576\r\n');
        else if (upper.startsWith('HELO ')) socket.write('250 localhost\r\n');
        else if (upper.startsWith('MAIL FROM:')) {
          state.sender = line.slice(10).trim();
          state.recipients = [];
          if (this.failNext > 0) {
            this.failNext -= 1;
            this.failedAttempts += 1;
            socket.write('451 4.3.0 temporary SMTP failure\r\n');
          } else socket.write('250 2.1.0 OK\r\n');
        } else if (upper.startsWith('RCPT TO:')) {
          state.recipients.push(line.slice(8).trim());
          socket.write('250 2.1.5 OK\r\n');
        } else if (upper === 'DATA') {
          state.inData = true;
          state.data = [];
          socket.write('354 End data with <CR><LF>.<CR><LF>\r\n');
        } else if (upper === 'RSET') {
          state.sender = '';
          state.recipients = [];
          socket.write('250 2.0.0 reset\r\n');
        } else if (upper === 'NOOP') socket.write('250 2.0.0 ok\r\n');
        else if (upper === 'QUIT') {
          socket.write('221 2.0.0 bye\r\n');
          socket.end();
        } else socket.write('502 5.5.1 unsupported command\r\n');
      });
    });
    await new Promise((resolve, reject) => {
      this.server.once('error', reject);
      this.server.listen(0, '127.0.0.1', resolve);
    });
    this.port = this.server.address().port;
    return this;
  }

  close() {
    for (const socket of this.sockets) socket.destroy();
    this.server.close();
  }
}

const MIME_TOKEN_SCRIPT = [
  'import base64, email, re, sys',
  'message = email.message_from_bytes(base64.b64decode(sys.argv[1]))',
  'texts = []',
  'for part in message.walk():',
  "    if part.get_content_type() == 'text/plain':",
  "        texts.append((part.get_payload(decode=True) or b'').decode(part.get_content_charset() or 'utf-8', 'replace'))",
  "match = re.search(r'#verify=([A-Za-z0-9_-]+)', '\\n'.join(texts))",
  "print(match.group(1) if match else '')",
].join('\n');

function verificationTokenFromMessage(message) {
  const token = execFileSync('python', ['-c', MIME_TOKEN_SCRIPT, Buffer.from(message.data, 'utf8').toString('base64')],
    { encoding: 'utf8' }).trim();
  assert.ok(token, 'verification token missing from real SMTP message');
  return token;
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

async function startServer(extraEnv = {}) {
  const port = String(await freePort());
  const root = fs.mkdtempSync(path.join(tempRoot, 'tally-auth-'));
  const readyFile = path.join(root, 'ready.json');
  execFileSync('openssl', [
    'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
    '-keyout', path.join(root, 'key.pem'), '-out', path.join(root, 'cert.pem'),
    '-days', '1', '-subj', '/CN=localhost'
  ], { stdio: 'ignore' });
  const env = {
    ...process.env,
    TALLY_TEST_READY: readyFile,
    TALLY_TEST_PORT: port,
    ...extraEnv
  };
  const proc = spawn('python', ['tests/browser_server.py', root], {
    stdio: ['ignore', 'ignore', 'pipe'], env
  });
  let output = '', exited = null;
  proc.stderr.on('data', (chunk) => { output += chunk.toString(); });
  proc.on('exit', (code, signal) => { exited = { code, signal }; });
  for (let i = 0; i < 150 && !exited && !fs.existsSync(readyFile); i++) await wait(100);
  assert.ok(!exited, 'Test server exited before ready: ' + JSON.stringify(exited) + ' ' + output.slice(-800));
  assert.ok(fs.existsSync(readyFile), 'Test server did not become ready: ' + output.slice(-800));
  const base = 'https://localhost:' + port;
  const api = await request.newContext({ ignoreHTTPSErrors: true });
  let ready = false;
  for (let i = 0; i < 50; i++) {
    try { ready = (await api.get(base + '/api/health', { timeout: 1000 })).ok(); } catch (_) {}
    if (ready) break;
    await wait(150);
  }
  assert.ok(ready, 'HTTPS test server did not answer health');
  return {
    port, root, base, api, proc,
    async stop() {
      await api.dispose();
      proc.kill();
      for (let i = 0; i < 30 && exited === null; i++) await wait(100);
      fs.rmSync(root, { recursive: true, force: true });
    }
  };
}

function mails(srv) {
  const file = path.join(srv.root, 'mail.jsonl');
  if (!fs.existsSync(file)) return [];
  return fs.readFileSync(file, 'utf8').trim().split('\n').filter(Boolean).map(JSON.parse);
}

async function mailFor(srv, to, pattern) {
  for (let i = 0; i < 80; i++) {
    for (const mail of mails(srv).reverse()) {
      if (mail.to !== to) continue;
      const match = mail.body.match(pattern);
      if (match) return match;
    }
    await wait(100);
  }
  throw new Error('No matching local test email for ' + to);
}

async function registerShop(page, srv, values, expectSuccess = true) {
  await page.goto(srv.base + '/register');
  await heading(page, '建立店舖帳戶');
  await page.locator('#register-form').waitFor({ state: 'visible' });
  const ids = {
    owner: '#owner-name', store: '#store-name', user: '#login-name',
    email: '#account-email', password: '#password'
  };
  for (const [key, id] of Object.entries(ids)) await page.locator(id).fill(values[key]);
  await page.locator('#password-again').fill(values.password);
  if (values.invite) await page.locator('#invite-code').fill(values.invite);
  if (values.partner) await page.locator('#partner-code').fill(values.partner);
  if (values.marketing) await page.locator('#marketing-email').check();
  if (values.updates) await page.locator('#update-email').check();
  await page.locator('#agree-terms').check();
  await page.locator('#register-submit').click();
  if (!expectSuccess) return;
  await heading(page, '帳戶已建立');
  await page.locator('#success-panel').waitFor({ state: 'visible' });
}

async function loginShop(page, srv, user, password, code) {
  await page.goto(srv.base + '/login');
  await heading(page, '登入帳戶');
  await page.locator('#login-user').fill(user);
  await page.locator('#login-password').fill(password);
  if (code) await page.locator('#login-code').fill(code);
  await page.locator('#login-submit').click();
}

function otp(step, key) {
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(step));
  const mac = require('node:crypto').createHmac('sha1', key).update(counter).digest();
  return String((mac.readUInt32BE(mac[19] & 15) & 0x7fffffff) % 1000000).padStart(6, '0');
}

function totpKey(secret) {
  const bits = [...secret].map((c) => 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'.indexOf(c).toString(2).padStart(5, '0')).join('');
  return Buffer.from(bits.match(/.{8}/g).map((b) => parseInt(b, 2)));
}

async function enableMfa(context, srv, user, password) {
  const headers = { Origin: srv.base, 'X-Tally-Workspace': user };
  const start = await context.request.post(srv.base + '/api/auth/mfa', {
    headers, data: { password, action: 'start' }
  });
  assert.equal(start.status(), 200, await start.text());
  const secret = (await start.json()).secret;
  const key = totpKey(secret);
  const confirm = await context.request.post(srv.base + '/api/auth/mfa', {
    headers,
    data: { password, action: 'confirm', code: otp(Math.floor(Date.now() / 30000), key) }
  });
  assert.equal(confirm.status(), 200, await confirm.text());
  const codes = (await confirm.json()).codes;
  assert.equal(codes.length, 8);
  codes.secret = secret;
  codes.key = key;
  return codes;
}

async function runOpenFlow() {
  const srv = await startServer();
  const browser = await chromium.launch({ headless: true });
  try {
    for (const route of ['/login', '/register']) {
      const response = await srv.api.get(srv.base + route);
      assert.equal(response.status(), 200, route);
      assert.match(response.headers()['content-security-policy'], /default-src 'self'/);
      assert.match(response.headers()['content-security-policy'], /frame-ancestors 'none'/);
      assert.match(response.headers()['cache-control'], /no-cache|no-store/);
      const html = await response.text();
      assert.ok(html.includes('<form'), route + ' lost its form');
      assert.ok(!html.includes('/app#login'), route + ' still links to legacy login');
      assert.ok(!html.includes('legacy-panel'), route + ' still renders a legacy panel');
    }
    const context = await browser.newContext({
      ignoreHTTPSErrors: true, viewport: { width: 1366, height: 900 },
      extraHTTPHeaders: { 'X-Real-IP': '127.0.0.101' }
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));

    // Unauthenticated app routes must use the standalone pages, not a modal.
    await page.goto(srv.base + '/app');
    await page.waitForURL(/\/login$/);
    await heading(page, '登入帳戶');
    await page.goto(srv.base + '/app#login');
    await page.waitForURL(/\/login$/);
    await heading(page, '登入帳戶');
    await page.goto(srv.base + '/app#register');
    await page.waitForURL(/\/register$/);
    await heading(page, '建立店舖帳戶');
    assert.ok(!(await page.locator('body').innerText()).includes('舊版加密'));

    // Responsive layout and visible keyboard focus across both standalone pages.
    for (const width of [320, 390, 768, 1024, 1366, 1440]) {
      await page.setViewportSize({ width, height: width <= 430 ? 844 : 900 });
      for (const route of ['/login', '/register']) {
        if (new URL(page.url()).pathname !== route) await page.goto(srv.base + route);
        await page.locator(route === '/login' ? '#login-panel' : '#register-form').waitFor({ state: 'visible' });
        const layout = await page.evaluate(() => ({
          overflow: document.documentElement.scrollWidth - window.innerWidth,
          zoom: document.querySelector('meta[name=viewport]')?.content || '',
          primaryHeight: document.querySelector('.primary')?.getBoundingClientRect().height || 0
        }));
        assert.ok(layout.overflow <= 1, `${route} at ${width}px overflows by ${layout.overflow}`);
        assert.doesNotMatch(layout.zoom, /user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?:\D|$)/i);
        assert.ok(layout.primaryHeight >= 44, `${route} primary target is under 44px at ${width}px`);
      }
      if (width === 390 || width === 1366) {
        await page.goto(srv.base + '/login');
        await page.screenshot({ path: path.join(artifacts, `auth-login-${width}.png`), fullPage: true });
        await page.goto(srv.base + '/register');
        await page.locator('#register-form').waitFor({ state: 'visible' });
        await page.screenshot({ path: path.join(artifacts, `auth-register-${width}.png`), fullPage: true });
      }
    }
    await page.setViewportSize({ width: 1366, height: 900 });
    await page.goto(srv.base + '/login');
    await page.locator('#login-user').focus();
    await page.keyboard.press('Tab');
    assert.equal(await page.evaluate(() => document.activeElement?.id), 'login-password');
    const focus = await page.evaluate(() => {
      const button = document.querySelector('#login-submit');
      button.focus();
      const style = getComputedStyle(button);
      return { visible: button.matches(':focus-visible'), outline: style.outlineStyle, width: style.outlineWidth };
    });
    assert.ok(focus.visible && focus.outline !== 'none', 'login keyboard focus must be visible');

    // Browser validation keeps the user on the page and preserves entered values.
    await page.goto(srv.base + '/register');
    await heading(page, '建立店舖帳戶');
    await page.locator('#register-form').waitFor({ state: 'visible' });
    assert.equal(await page.locator('#policy-note').isHidden(), true);
    assert.ok(!(await page.locator('body').innerText()).includes('目前試用安排：14 日'));
    const first = {
      owner: '合成店主', store: '重複店名', user: 'firstlogin',
      email: 'first@example.test', password: 'AuthPagePass123!'
    };
    for (const [key, id] of Object.entries({
      owner: '#owner-name', store: '#store-name', user: '#login-name',
      email: '#account-email', password: '#password'
    })) await page.locator(id).fill(first[key]);
    await page.locator('#password-again').fill('DifferentPass123!');
    assert.equal(await page.locator('#marketing-email').isChecked(), false);
    assert.equal(await page.locator('#update-email').isChecked(), false);
    assert.equal(await page.locator('#agree-terms').isChecked(), false);
    await page.locator('#agree-terms').check();
    await page.locator('#register-submit').click();
    await page.locator('#register-message').filter({ hasText: '密碼必須為 10–200 個字元' }).waitFor();
    assert.equal(await page.locator('#store-name').inputValue(), '重複店名');
    assert.equal(await page.locator('#account-email').inputValue(), 'first@example.test');
    await page.locator('#password').fill(first.password);
    await page.locator('#password-again').fill(first.password);
    await page.locator('#login-name').fill('Bad Name!');
    await page.locator('#register-submit').click();
    await page.locator('#register-message').filter({ hasText: '登入名稱須為' }).waitFor();
    assert.equal(await page.locator('#store-name').inputValue(), '重複店名');
    await page.locator('#login-name').fill(first.user);
    await page.locator('[data-toggle-password="password"]').click();
    assert.equal(await page.locator('#password').getAttribute('type'), 'text');
    await page.locator('[data-toggle-password="password"]').click();
    assert.equal(await page.locator('#password').getAttribute('type'), 'password');
    await page.locator('#update-email').check();
    await page.locator('#register-submit').click();
    await heading(page, '帳戶已建立');
    assert.match(await page.locator('#success-copy').innerText(), /驗證郵件已寄出/);
    assert.equal(await page.locator('#retry-verification').isHidden(), true);
    await page.screenshot({ path: path.join(artifacts, 'auth-register-success.png'), fullPage: true });
    console.log('PASS standalone /register validation, preferences, success and responsive layout');

    // Email verification from the email link returns to the new login page.
    const verifyLink = (await mailFor(srv, first.email, /https:\/\/localhost:\d+\/app[?#][A-Za-z0-9_=&%-]+/))[0];
    const verifiedResponse = page.waitForResponse((r) => r.url().endsWith('/api/auth/verify/confirm') && r.request().method() === 'POST');
    await page.goto(verifyLink);
    assert.equal((await verifiedResponse).status(), 200);
    await page.waitForURL(/\/login\?verified=1$/);
    await heading(page, '登入帳戶');
    await page.locator('#login-message').filter({ hasText: '電郵已驗證成功' }).waitFor();
    console.log('PASS email verification returns to standalone login with real status');

    // Generic errors do not reveal account existence.
    await context.clearCookies();
    await page.goto(srv.base + '/login');
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill('WrongPassword123!');
    await page.locator('#login-submit').click();
    await page.locator('#login-message').filter({ hasText: '登入資料不正確' }).waitFor();
    const wrongKnown = await page.locator('#login-message').innerText();
    await page.locator('#login-user').fill('no-such-account');
    await page.locator('#login-password').fill('WrongPassword123!');
    const unknownLogin = page.waitForResponse((r) => r.url().endsWith('/api/login') && r.request().method() === 'POST');
    await page.locator('#login-submit').click();
    assert.equal((await unknownLogin).status(), 401);
    await page.locator('#login-message').filter({ hasText: '登入資料不正確' }).waitFor();
    assert.equal(await page.locator('#login-message').innerText(), wrongKnown);
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(first.password);
    assert.equal(await page.locator('#mfa-field').isVisible(), false);
    assert.equal(await page.locator('#login-code').evaluate((el) => el.required), false);
    await page.locator('#login-submit').click();
    await page.waitForURL(/\/shop\/firstlogin$/);
    await heading(page, '營運總覽');
    assert.equal(await page.locator('#homeOnboarding progress').getAttribute('max'), '3');
    await page.locator('#homeOnboarding progress[value="1"]').waitFor();
    assert.equal(await page.locator('#homeOnboarding .onboard-task').count(), 3);

    // Product and isolated practice complete the server-backed three-step onboarding.
    await page.locator('#homeOnboarding').getByRole('button', { name: '開始', exact: true }).click();
    await page.locator('dialog [name=name]').fill('合成帆布袋');
    await page.locator('dialog [name=price]').fill('128');
    await page.locator('dialog [name=stock]').fill('1');
    await page.getByRole('button', { name: '儲存款式' }).click();
    await page.locator('dialog').waitFor({ state: 'hidden' });
    await page.locator('#homeOnboarding progress[value="2"]').waitFor();
    const beforePractice = await (await context.request.get(srv.base + '/api/shop')).json();
    await page.locator('#homeOnboarding').getByRole('button', { name: '開始練習', exact: true }).click();
    await heading(page, '練習開單或留貨');
    assert.match(await page.locator('dialog').innerText(), /獨立記憶體/);
    await page.getByRole('button', { name: '預覽練習' }).click();
    await heading(page, '確認模擬留貨');
    await page.getByRole('button', { name: '完成練習' }).click();
    const guide = page.getByRole('dialog', { name: '開店指引' });
    await guide.waitFor();
    assert.match(await guide.innerText(), /三項開店任務已完成/);
    await guide.locator('[data-do=close]').click();
    await page.locator('#homeOnboarding').getByText('三項任務已完成').waitFor();
    const afterPractice = await (await context.request.get(srv.base + '/api/shop')).json();
    assert.deepEqual(afterPractice.file, beforePractice.file, 'practice must not mutate merchant trade data');
    await page.reload();
    await heading(page, '營運總覽');
    await page.locator('#homeOnboarding').getByText('三項任務已完成').waitFor();
    await page.screenshot({ path: path.join(artifacts, 'onboarding-complete.png'), fullPage: true });
    console.log('PASS three-step onboarding persists, is reload-safe and practice leaves trade data untouched');

    // Logout uses the standalone page. Email login also works.
    await page.getByRole('button', { name: '登出', exact: true }).click();
    await page.waitForURL(/\/login$/);
    await heading(page, '登入帳戶');
    await loginShop(page, srv, first.email, first.password);
    await page.waitForURL(/\/shop\/firstlogin$/);
    await heading(page, '營運總覽');
    await page.getByRole('button', { name: '登出', exact: true }).click();
    await page.waitForURL(/\/login$/);
    console.log('PASS logout and login-by-email on the standalone page');

    // Password reset without MFA stays on one page and revokes the old password.
    await page.locator('#forgot-link').click();
    await heading(page, '重設密碼');
    await page.locator('#reset-email').fill(first.email);
    await page.locator('#reset-email-submit').click();
    await heading(page, '檢查電郵');
    const resetCode = (await mailFor(srv, first.email, /驗證碼[：:]\s*([0-9]{8})/))[1];
    await page.locator('#reset-code').fill(resetCode === '00000000' ? '00000001' : '00000000');
    await page.locator('#reset-code-form button[type=submit]').click();
    await page.locator('#reset-code-message').filter({ hasText: '無效' }).waitFor();
    await page.locator('#reset-code').fill(resetCode);
    await page.locator('#reset-code-form button[type=submit]').click();
    await heading(page, '設定新密碼');
    assert.equal(await page.locator('#reset-mfa-step').isVisible(), false);
    const secondPassword = 'AuthPagePass456!';
    await page.locator('#new-password').fill(secondPassword);
    await page.locator('#new-password-again').fill(secondPassword);
    await page.locator('#reset-password-form button[type=submit]').click();
    await heading(page, '密碼已成功更新');
    await page.locator('#back-after-reset').click();
    await heading(page, '登入帳戶');
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(first.password);
    await page.locator('#login-submit').click();
    await page.locator('#login-message').filter({ hasText: '登入資料不正確' }).waitFor();
    await page.locator('#login-password').fill(secondPassword);
    await page.locator('#login-submit').click();
    await page.waitForURL(/\/shop\/firstlogin$/);
    await heading(page, '營運總覽');
    console.log('PASS password reset without MFA, invalid-code feedback and old-password rejection');

    // MFA challenge appears only for an enabled account and accepts a recovery code.
    const recoveryCodes = await enableMfa(context, srv, first.user, secondPassword);
    await page.getByRole('button', { name: '登出', exact: true }).click();
    await page.waitForURL(/\/login$/);
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(secondPassword);
    assert.equal(await page.locator('#mfa-field').isVisible(), false);
    await page.locator('#login-submit').click();
    await page.locator('#mfa-field').waitFor({ state: 'visible' });
    assert.match(await page.locator('#login-message').innerText(), /已啟用雙重認證/);
    await page.locator('#login-code').fill(recoveryCodes[0]);
    await page.locator('#login-submit').click();
    await page.waitForURL(/\/shop\/firstlogin$/);
    await heading(page, '營運總覽');
    console.log('PASS conditional MFA challenge and recovery-code login on /login');

    // Reset with MFA adds the MFA proof step and preserves MFA.
    await page.getByRole('button', { name: '登出', exact: true }).click();
    await page.waitForURL(/\/login$/);
    await page.locator('#forgot-link').click();
    await page.locator('#reset-email').fill(first.email);
    await page.locator('#reset-email-submit').click();
    await heading(page, '檢查電郵');
    const mfaResetCode = (await mailFor(srv, first.email, /驗證碼[：:]\s*([0-9]{8})/))[1];
    await page.locator('#reset-code').fill(mfaResetCode);
    await page.locator('#reset-code-form button[type=submit]').click();
    await heading(page, '雙重身分驗證');
    await page.locator('#reset-mfa-code').fill(recoveryCodes[1]);
    await page.locator('#reset-mfa-form button[type=submit]').click();
    await heading(page, '設定新密碼');
    const thirdPassword = 'AuthPagePass789!';
    await page.locator('#new-password').fill(thirdPassword);
    await page.locator('#new-password-again').fill(thirdPassword);
    await page.locator('#reset-password-form button[type=submit]').click();
    await heading(page, '密碼已成功更新');
    await page.locator('#back-after-reset').click();
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(thirdPassword);
    await page.locator('#login-submit').click();
    await page.locator('#mfa-field').waitFor({ state: 'visible' });
    await page.locator('#login-code').fill(recoveryCodes[2]);
    await page.locator('#login-submit').click();
    await page.waitForURL(/\/shop\/firstlogin$/);
    await heading(page, '營運總覽');
    console.log('PASS MFA-aware password reset preserves MFA and requires a fresh factor');

    // Authenticator rotation: re-authenticate with the old factor, verify a new
    // secret, then prove the old secret is retired and the UI resets safely.
    await page.locator('nav [data-do="tab:4"]').click();
    await heading(page, '店舖設定');
    await page.locator('[data-do="mfa"]').click();
    await page.getByRole('dialog', { name: '雙重認證管理' }).waitFor();
    const oldKey = recoveryCodes.key;
    const management = page.getByRole('dialog');
    await management.locator('[name="action"]').selectOption('rotate_authenticator');
    assert.match(await management.innerText(), /雙重認證碼或復原碼/);
    await management.locator('[name="password"]').fill(thirdPassword);
    await management.locator('[name="code"]').fill(recoveryCodes[3]);
    await page.getByRole('button', { name: '確認安全操作', exact: true }).click();
    await page.getByRole('dialog', { name: '更新認證器' }).waitFor();
    await page.locator('#merchantQr').waitFor();
    const newSecret = (await page.locator('dialog details code').textContent()).trim();
    assert.match(newSecret, /^[A-Z2-7]{32}$/);
    const newKey = totpKey(newSecret);
    await page.locator('dialog [name="new_code"]').fill(otp(Math.floor(Date.now() / 30000), newKey));
    await page.getByRole('button', { name: '確認更新認證器', exact: true }).click();
    await page.getByRole('dialog', { name: '認證器已更新' }).waitFor();
    const newCodes = (await page.locator('dialog pre').innerText()).trim().split(/\s+/);
    assert.equal(newCodes.length, 8);
    assert.equal(new Set(newCodes).size, 8);
    await page.getByRole('button', { name: '已安全保存', exact: true }).click();
    await page.locator('dialog').waitFor({ state: 'hidden' });
    assert.equal((await context.request.get(srv.base + '/api/shop')).status(), 200);
    console.log('PASS authenticator rotation through settings keeps the current session');

    // This phase deliberately makes many login attempts; use a fresh synthetic
    // client IP so the global login-IP budget does not mask the UI assertions.
    await context.setExtraHTTPHeaders({ 'X-Real-IP': '127.0.0.109' });
    await page.getByRole('button', { name: '登出', exact: true }).click();
    await page.waitForURL(/\/login$/);
    await heading(page, '登入帳戶');
    assert.equal(await page.locator('#mfa-field').isVisible(), false);
    assert.equal(await page.locator('#login-code').evaluate((el) => el.required), false);
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(thirdPassword);
    await page.locator('#login-submit').click();
    await page.locator('#mfa-field').waitFor({ state: 'visible' });
    assert.equal(await page.locator('label[for="login-code"]').innerText(), '雙重認證碼或復原碼');
    assert.equal(await page.locator('#login-code').evaluate((el) => el.required), true);
    await page.locator('#login-user').fill('another-account');
    assert.equal(await page.locator('#mfa-field').isHidden(), true);
    assert.equal(await page.locator('#login-code').evaluate((el) => el.required), false);
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(thirdPassword);
    await page.locator('#login-submit').click();
    await page.locator('#mfa-field').waitFor({ state: 'visible' });
    await page.locator('#forgot-link').click();
    await heading(page, '重設密碼');
    await page.locator('#back-to-login').click();
    await heading(page, '登入帳戶');
    assert.equal(await page.locator('#mfa-field').isHidden(), true);
    assert.equal(await page.locator('#login-code').evaluate((el) => el.required), false);
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(thirdPassword);
    await page.locator('#login-submit').click();
    await page.locator('#mfa-field').waitFor({ state: 'visible' });
    const nextStep = Math.floor(Date.now() / 30000) + 1;
    await page.locator('#login-code').fill(otp(nextStep, oldKey));
    await page.locator('#login-submit').click();
    await page.locator('#login-message').filter({ hasText: '雙重認證碼或復原碼不正確' }).waitFor();
    assert.equal(await page.locator('#mfa-field').isVisible(), true);
    assert.equal(await page.locator('#login-code').inputValue(), '');
    assert.equal(await page.locator('#login-code').getAttribute('aria-invalid'), 'true');
    await page.locator('#login-code').fill(otp(nextStep, newKey));
    await page.locator('#login-submit').click();
    await page.waitForURL(/\/shop\/firstlogin$/);
    await heading(page, '營運總覽');
    console.log('PASS MFA UI resets on account change/back, rejects old authenticator and accepts rotated factor');

    await page.getByRole('button', { name: '登出', exact: true }).click();
    await page.waitForURL(/\/login$/);
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(thirdPassword);
    await page.locator('#login-submit').click();
    await page.locator('#mfa-field').waitFor({ state: 'visible' });
    await page.locator('#login-code').fill(newCodes[0]);
    await page.locator('#login-submit').click();
    await page.waitForURL(/\/shop\/firstlogin$/);
    await heading(page, '營運總覽');
    await page.getByRole('button', { name: '登出', exact: true }).click();
    await page.waitForURL(/\/login$/);
    await page.locator('#login-user').fill(first.user);
    await page.locator('#login-password').fill(thirdPassword);
    await page.locator('#login-submit').click();
    await page.locator('#mfa-field').waitFor({ state: 'visible' });
    await page.locator('#login-code').fill(newCodes[0]);
    await page.locator('#login-submit').click();
    await page.locator('#login-message').filter({ hasText: '雙重認證碼或復原碼不正確' }).waitFor();
    console.log('PASS rotated recovery code works once and replay is rejected');

    // Duplicate public shop name is allowed when the explicit login name differs.
    const secondContext = await browser.newContext({
      ignoreHTTPSErrors: true, viewport: { width: 390, height: 844 },
      extraHTTPHeaders: { 'X-Real-IP': '127.0.0.102' }
    });
    try {
      const second = await secondContext.newPage();
      const secondErrors = [];
      second.on('pageerror', (error) => secondErrors.push(error.message));
      await registerShop(second, srv, {
        owner: '另一位店主', store: '重複店名', user: 'secondlogin',
        email: 'second@example.test', password: 'AuthSecondPass123!'
      });
      const secondLink = (await mailFor(srv, 'second@example.test', /https:\/\/localhost:\d+\/app[?#][A-Za-z0-9_=&%-]+/))[0];
      await second.goto(secondLink);
      await second.waitForURL(/\/login\?verified=1$/);
      await second.goto(srv.base + '/login');
      await second.locator('#login-user').fill('secondlogin');
      await second.locator('#login-password').fill('AuthSecondPass123!');
      await second.locator('#login-submit').click();
      await second.waitForURL(/\/shop\/secondlogin$/);
      await heading(second, '營運總覽');
      const savedShop = await (await secondContext.request.get(srv.base + '/api/shop')).json();
      assert.equal(savedShop.file.data.name, '重複店名');
      assert.equal(savedShop.file.user, 'secondlogin');

      // Skipping onboarding persists across reload and a fresh device/session.
      await second.locator('#homeOnboarding').getByRole('button', { name: '查看完整指引／稍後再做' }).click();
      const secondGuide = second.getByRole('dialog', { name: '開店指引' });
      await secondGuide.waitFor();
      await secondGuide.getByRole('button', { name: '稍後再看' }).click();
      await second.locator('#homeOnboarding').getByText('已收合 · 可隨時繼續').waitFor();
      await second.reload();
      await heading(second, '營運總覽');
      await second.locator('#homeOnboarding').getByText('已收合 · 可隨時繼續').waitFor();
      const device = await browser.newContext({
        ignoreHTTPSErrors: true, viewport: { width: 1366, height: 900 },
        extraHTTPHeaders: { 'X-Real-IP': '127.0.0.103' }
      });
      try {
        const other = await device.newPage();
        await loginShop(other, srv, 'secondlogin', 'AuthSecondPass123!');
        await other.waitForURL(/\/shop\/secondlogin$/);
        await heading(other, '營運總覽');
        await other.locator('#homeOnboarding').getByText('已收合 · 可隨時繼續').waitFor();
        await other.locator('#homeOnboarding').getByRole('button', { name: '繼續', exact: true }).click();
        await other.getByRole('dialog', { name: '開店指引' }).getByRole('button', { name: '繼續指引' }).click();
        await other.getByRole('dialog', { name: '開店指引' }).getByRole('button', { name: '下一步指引' }).waitFor();
        await other.getByRole('dialog', { name: '開店指引' }).locator('[data-do=close]').click();
        await second.reload();
        await heading(second, '營運總覽');
        await second.locator('#homeOnboarding').getByText('1 / 3').waitFor();
        assert.deepEqual(secondErrors, []);
      } finally { await device.close(); }
    } finally { await secondContext.close(); }
    console.log('PASS duplicate public shop name, reload and cross-device onboarding resume');

    // Duplicate login name and duplicate email fail without losing non-sensitive fields.
    const conflictContext = await browser.newContext({
      ignoreHTTPSErrors: true, viewport: { width: 1366, height: 900 },
      extraHTTPHeaders: { 'X-Real-IP': '127.0.0.104' }
    });
    try {
      const conflict = await conflictContext.newPage();
      await registerShop(conflict, srv, {
        owner: '重複名稱測試', store: '另一店名', user: first.user,
        email: 'new-login@example.test', password: 'AuthConflictPass123!'
      }, false);
      await conflict.locator('#register-message').filter({ hasText: '此登入名稱已被使用' }).waitFor();
      assert.equal(await conflict.locator('#store-name').inputValue(), '另一店名');
      assert.equal(await conflict.locator('#account-email').inputValue(), 'new-login@example.test');
      assert.equal(await conflict.locator('#login-name').getAttribute('aria-invalid'), 'true');
      await conflict.locator('#login-name').fill('freshlogin');
      await conflict.locator('#account-email').fill(first.email);
      await conflict.locator('#register-submit').click();
      await conflict.locator('#register-message').filter({ hasText: '此登入電郵已被使用' }).waitFor();
      assert.equal(await conflict.locator('#store-name').inputValue(), '另一店名');
      assert.equal(await conflict.locator('#account-email').getAttribute('aria-invalid'), 'true');
    } finally { await conflictContext.close(); }
    console.log('PASS duplicate login name and duplicate email are rejected while form values survive');

    await runDeferredVerification(browser, srv);
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
    await srv.stop();
  }
}

async function runDeferredVerification(browser, srv) {
  const context = await browser.newContext({
    ignoreHTTPSErrors: true, viewport: { width: 1366, height: 900 },
    extraHTTPHeaders: { 'X-Real-IP': '127.0.0.107' }
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  const email = 'defer@example.test', newEmail = 'defer-new@example.test', password = 'DeferredPass123!';
  try {
    await registerShop(page, srv, { owner: '延後驗證店主', store: '延後驗證店', user: 'deferlogin', email, password });
    await context.clearCookies();
    await loginShop(page, srv, 'deferlogin', password);
    await page.waitForURL(/\/shop\/deferlogin$/);
    await heading(page, '營運總覽');
    const reminder = page.locator('.email-reminder');
    await reminder.waitFor({ state: 'visible' });
    assert.match(await reminder.innerText(), /照常使用店舖、入貨及落單/);
    assert.equal(await page.locator('dialog[open]').count(), 0);
    let session = await (await context.request.get(srv.base + '/api/auth/session')).json();
    assert.equal(session.email_verified, false);

    await page.locator('#homeOnboarding progress[value="1"]').waitFor();
    await page.locator('#homeOnboarding').getByRole('button', { name: '開始', exact: true }).click();
    await page.locator('dialog [name=name]').fill('未驗證都可開單');
    await page.locator('dialog [name=price]').fill('88');
    await page.locator('dialog [name=stock]').fill('2');
    await page.getByRole('button', { name: '儲存款式' }).click();
    await page.locator('dialog').waitFor({ state: 'hidden' });
    await page.locator('#homeOnboarding progress[value="2"]').waitFor();

    await page.locator('nav [data-do="tab:0"]').click();
    await heading(page, '快速開單');
    await page.locator('#find').fill('未驗證都可開單');
    await page.locator('#tiles').getByRole('button', { name: '加入訂單' }).first().click();
    await page.locator('.basket [data-do="checkout:direct"]').click();
    await page.locator('dialog [name=customer]').fill('未驗證測試客');
    await page.getByRole('button', { name: '確認開單', exact: true }).click();
    await page.getByRole('heading', { name: /TM-\d+/ }).waitFor();
    let saved = await (await context.request.get(srv.base + '/api/shop')).json();
    assert.equal(saved.file.data.orders.length, 1);
    assert.equal(saved.file.data.orders[0].customer, '未驗證測試客');
    assert.equal(saved.file.data.items.find((item) => item.name === '未驗證都可開單').stock, 2);
    session = await (await context.request.get(srv.base + '/api/auth/session')).json();
    assert.equal(session.email_verified, false);
    await page.locator('dialog [data-do=close]').click();

    await page.locator('nav [data-do="tab:4"]').click();
    await heading(page, '店舖設定');
    await page.getByRole('button', { name: '更改登入電郵', exact: true }).click();
    await heading(page, '更改登入電郵');
    await page.locator('dialog [name=email]').fill(newEmail);
    await page.locator('dialog [name=password]').fill(password);
    await page.locator('dialog').getByRole('button', { name: '寄出確認連結', exact: true }).click();
    const confirmDialog = page.getByRole('dialog', { name: '確認新登入電郵' });
    await confirmDialog.waitFor();
    assert.ok((await confirmDialog.innerText()).includes(newEmail));
    const changeLink = (await mailFor(srv, newEmail, /https:\/\/localhost:\d+\/app[?#][A-Za-z0-9_=&%-]+/))[0];
    await page.goto(changeLink);
    await page.waitForURL(/\/login\?email_changed=1$/);
    await page.locator('#login-message').filter({ hasText: '登入電郵已更新' }).waitFor();
    await context.clearCookies();
    await loginShop(page, srv, newEmail, password);
    await page.waitForURL(/\/shop\/deferlogin$/);
    await heading(page, '營運總覽');
    assert.equal(await page.locator('.email-reminder').count(), 0);
    session = await (await context.request.get(srv.base + '/api/auth/session')).json();
    assert.equal(session.email_verified, true);
    assert.equal(session.account_email, newEmail);
    saved = await (await context.request.get(srv.base + '/api/shop')).json();
    assert.equal(saved.file.data.orders.length, 1);
    assert.deepEqual(errors, []);
    console.log('PASS deferred verification permits product, direct order and email-change while unverified');
  } finally { await context.close(); }
}

async function runInviteFlow() {
  const srv = await startServer({ TALLY_TEST_OPEN_SIGNUP: '0' });
  const browser = await chromium.launch({ headless: true });
  try {
    const context = await browser.newContext({
      ignoreHTTPSErrors: true, viewport: { width: 1366, height: 900 },
      extraHTTPHeaders: { 'X-Real-IP': '127.0.0.105' }
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await page.goto(srv.base + '/register');
    await heading(page, '建立店舖帳戶');
    await page.locator('#register-form').waitFor({ state: 'visible' });
    assert.match(await page.locator('#policy-note').innerText(), /邀請制/);
    assert.equal(await page.locator('#invite-field').isVisible(), true);
    assert.equal(await page.locator('#invite-code').getAttribute('required'), '');
    assert.equal(await page.locator('#partner-field').isVisible(), false);
    const inviteResponse = await srv.api.post(srv.base + '/api/admin/invites', {
      headers: { Origin: srv.base, Authorization: 'Bearer browser-test-admin' },
      data: { days: 14, valid: 7 }
    });
    assert.equal(inviteResponse.status(), 201, await inviteResponse.text());
    const invite = (await inviteResponse.json()).invite;
    await registerShop(page, srv, {
      owner: '邀請店主', store: '邀請制店名', user: 'invitedlogin',
      email: 'invited@example.test', password: 'AuthInvitePass123!', invite
    });
    const link = (await mailFor(srv, 'invited@example.test', /https:\/\/localhost:\d+\/app[?#][A-Za-z0-9_=&%-]+/))[0];
    await page.goto(link);
    await page.waitForURL(/\/login\?verified=1$/);
    await page.goto(srv.base + '/login');
    await page.locator('#login-user').fill('invitedlogin');
    await page.locator('#login-password').fill('AuthInvitePass123!');
    await page.locator('#login-submit').click();
    await page.waitForURL(/\/shop\/invitedlogin$/);
    await heading(page, '營運總覽');
    assert.deepEqual(errors, []);
    console.log('PASS invite-only signup through /register and /login with a real single-use invite');
  } finally {
    await browser.close();
    await srv.stop();
  }
}

async function runBlockedFlows() {
  for (const [label, env, title, copy] of [
    ['email not ready', { TALLY_TEST_MAIL_READY: '0' }, '註冊暫時停止', '電郵驗證服務尚未就緒'],
    ['managed accounts disabled', { TALLY_TEST_ACCOUNT_V2: '0' }, '新帳戶註冊暫未開放', '未啟用新版雲端帳戶']
  ]) {
    const srv = await startServer(env);
    const browser = await chromium.launch({ headless: true });
    try {
      const context = await browser.newContext({
        ignoreHTTPSErrors: true,
        viewport: { width: 390, height: 844 },
        extraHTTPHeaders: { 'X-Real-IP': '127.0.0.106' }
      });
      const page = await context.newPage();
      await page.goto(srv.base + '/register');
      await heading(page, '建立店舖帳戶');
      await page.locator('#blocked-panel').waitFor({ state: 'visible' });
      assert.match(await page.locator('#blocked-title').innerText(), new RegExp(title));
      assert.match(await page.locator('#blocked-copy').innerText(), new RegExp(copy));
      assert.equal(await page.locator('#register-form').isVisible(), false);
      await page.goto(srv.base + '/login');
      await heading(page, '登入帳戶');
      await page.locator('#login-user').fill('blocked@example.test');
      await page.locator('#login-password').fill('AnyPassword123!');
      await page.locator('#login-submit').click();
      await page.locator('#login-message').filter({ hasText: '登入資料不正確' }).waitFor();
      await context.close();
      console.log('PASS /register blocks when ' + label + ' and /login stays usable');
    } finally {
      await browser.close();
      await srv.stop();
    }
  }
}

async function runRealSmtpFlow() {
  const smtp = await new LocalSMTPServer().start();
  smtp.failNext = 1;
  const srv = await startServer({
    TALLY_TEST_REAL_SMTP: '1',
    TALLY_SMTP_HOST: '127.0.0.1',
    TALLY_SMTP_PORT: String(smtp.port),
    TALLY_SMTP_FROM: 'shop@example.test',
    TALLY_SMTP_REPLY_TO: '',
    TALLY_SMTP_STARTTLS: '0',
    TALLY_SMTP_USER: '',
    TALLY_SMTP_PASSWORD: '',
  });
  const browser = await chromium.launch({ headless: true });
  try {
    const context = await browser.newContext({
      ignoreHTTPSErrors: true, viewport: { width: 390, height: 844 },
      extraHTTPHeaders: { 'X-Real-IP': '127.0.0.131' }
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await registerShop(page, srv, {
      owner: 'SMTP 店主', store: 'SMTP 店', user: 'smtpshop',
      email: 'smtp-owner@example.test', password: 'SmtpBrowserPass123!'
    });
    await page.locator('#success-copy').filter({ hasText: '暫時未能寄出' }).waitFor();
    assert.equal(await page.locator('#retry-verification').isVisible(), true);
    assert.equal(smtp.failedAttempts, 1);
    assert.equal(smtp.messages.length, 0);
    await page.locator('#retry-verification').click();
    await page.locator('#success-copy').filter({ hasText: '已重新寄出' }).waitFor();
    assert.equal(await page.locator('#retry-verification').isHidden(), true);
    for (let i = 0; i < 40 && smtp.messages.length === 0; i++) await wait(50);
    assert.equal(smtp.messages.length, 1);
    assert.ok(smtp.messages[0].to.some((address) => address.includes('smtp-owner@example.test')));
    const token = verificationTokenFromMessage(smtp.messages[0]);
    await page.goto(srv.base + '/app#verify=' + encodeURIComponent(token));
    await page.waitForURL(/\/login\?verified=1$/);
    await heading(page, '登入帳戶');
    await page.locator('#login-message').filter({ hasText: '電郵已驗證成功' }).waitFor();
    assert.deepEqual(errors, []);
    console.log('PASS real SMTP failure/retry on /register sends retry mail and verifies the account');
  } finally {
    await browser.close();
    await srv.stop();
    smtp.close();
  }
}

(async () => {
  try {
    await runOpenFlow();
    await runRealSmtpFlow();
    await runInviteFlow();
    await runBlockedFlows();
    console.log('PASS standalone auth pages, R04 identity rules, reset, MFA and onboarding acceptance');
  } catch (error) {
    console.error(error);
    process.exitCode = 1;
  }
})();
