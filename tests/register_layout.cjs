// Real Chromium + loopback HTTPS regression for the standalone /register layout (SYS-003).
// Run: node tests/register_layout.cjs
const { chromium, request } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');
const { spawn, execFileSync } = require('node:child_process');
const assert = require('node:assert/strict');

const ROOT = path.resolve(__dirname, '..');
const artifacts = path.join(ROOT, 'browser-artifacts');
const tempRoot = path.join(ROOT, '.local-pilot', 'register-layout-tests');
fs.mkdirSync(artifacts, { recursive: true });
fs.mkdirSync(tempRoot, { recursive: true });

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let assertions = 0;
let scenarios = 0;
function ok(value, message) {
  assert.ok(value, message);
  assertions++;
}
function passed(label) {
  scenarios++;
  console.log('PASS ' + label);
}

const REQUIRED_VIEWPORTS = [
  { width: 320, height: 844, label: '320 portrait' },
  { width: 360, height: 800, label: '360 portrait' },
  { width: 390, height: 844, label: '390 portrait' },
  { width: 430, height: 932, label: '430 portrait' },
  { width: 768, height: 1024, label: '768 portrait' },
  { width: 1024, height: 1366, label: '1024 portrait' },
  { width: 1440, height: 900, label: '1440 portrait' },
  { width: 844, height: 390, label: '844x390 mobile landscape' },
  { width: 740, height: 360, label: '740x360 mobile landscape' }
];
const BOUNDARY_VIEWPORTS = [
  { width: 480, height: 800, label: '480 breakpoint' },
  { width: 481, height: 800, label: '481 breakpoint' },
  { width: 720, height: 800, label: '720 breakpoint' },
  { width: 721, height: 800, label: '721 breakpoint' },
  { width: 730, height: 800, label: '730 breakpoint' },
  { width: 750, height: 800, label: '750 breakpoint' },
  { width: 753, height: 1024, label: '753 ~ 768 minus classic scrollbar' },
  { width: 759, height: 800, label: '759 breakpoint' },
  { width: 760, height: 800, label: '760 breakpoint' },
  { width: 761, height: 800, label: '761 breakpoint' },
  { width: 900, height: 800, label: '900 breakpoint' },
  { width: 901, height: 800, label: '901 breakpoint' }
];

function pythonExe() {
  const venv = process.platform === 'win32'
    ? path.join(ROOT, '.venv', 'Scripts', 'python.exe')
    : path.join(ROOT, '.venv', 'bin', 'python');
  if (fs.existsSync(venv)) return venv;
  return process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
}

function opensslExe() {
  const candidates = [
    process.env.OPENSSL_EXE,
    'C:\\Program Files\\Git\\usr\\bin\\openssl.exe',
    'C:\\Program Files\\Git\\mingw64\\bin\\openssl.exe'
  ].filter(Boolean);
  for (const candidate of candidates) if (fs.existsSync(candidate)) return candidate;
  return 'openssl';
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

async function startServer(extraEnv = {}, extraArgs = []) {
  const port = String(await freePort());
  const dir = fs.mkdtempSync(path.join(tempRoot, 'register-'));
  const readyFile = path.join(dir, 'ready.json');
  execFileSync(opensslExe(), [
    'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
    '-keyout', path.join(dir, 'key.pem'), '-out', path.join(dir, 'cert.pem'),
    '-days', '1', '-subj', '/CN=localhost'
  ], { stdio: 'ignore' });
  const env = {
    ...process.env,
    TALLY_TEST_READY: readyFile,
    TALLY_TEST_PORT: port,
    ...extraEnv
  };
  const proc = spawn(pythonExe(), [path.join(ROOT, 'tests', 'browser_server.py'), dir, ...extraArgs], {
    cwd: ROOT, stdio: ['ignore', 'ignore', 'pipe'], env
  });
  let output = '';
  let exited = null;
  proc.stderr.on('data', (chunk) => { output += chunk.toString(); });
  proc.on('exit', (code, signal) => { exited = { code, signal }; });
  for (let i = 0; i < 300 && !exited && !fs.existsSync(readyFile); i++) await wait(100);
  assert.ok(!exited, 'register layout test server exited before ready: ' + JSON.stringify(exited) + ' ' + output.slice(-800));
  assert.ok(fs.existsSync(readyFile), 'register layout test server did not become ready: ' + output.slice(-800));
  const base = 'https://localhost:' + port;
  const api = await request.newContext({ ignoreHTTPSErrors: true });
  let healthy = false;
  for (let i = 0; i < 80 && !healthy; i++) {
    try {
      const response = await api.get(base + '/api/health', { timeout: 1000 });
      healthy = response.ok();
    } catch (_) {}
    if (!healthy) await wait(150);
  }
  assert.ok(healthy, 'register layout test server did not answer /api/health: ' + output.slice(-500));
  return {
    base, port, dir, proc, api,
    async stop() {
      await api.dispose().catch(() => {});
      if (exited === null) proc.kill();
      for (let i = 0; i < 40 && exited === null; i++) await wait(100);
      fs.rmSync(dir, { recursive: true, force: true });
    }
  };
}

let ipCounter = 120;
async function newContext(browser, viewport, options = {}) {
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    viewport,
    extraHTTPHeaders: { 'X-Real-IP': '127.0.0.' + (++ipCounter) },
    ...options
  });
  return context;
}

async function openRegister(page, srv, state = 'form') {
  await page.goto(srv.base + '/register');
  await page.getByRole('heading', { name: '建立店舖帳戶', exact: true }).waitFor();
  if (state === 'form') {
    await page.locator('#register-form').waitFor({ state: 'visible' });
    await page.waitForFunction(() => document.getElementById('policy-note').textContent !== '正在確認目前註冊安排…');
  } else if (state === 'blocked') {
    await page.locator('#blocked-panel').waitFor({ state: 'visible' });
  }
}

async function settleLayout(page) {
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

async function auditLayout(page) {
  return page.evaluate(() => {
    const EPS = 1;
    const vw = window.innerWidth;
    const desc = (el) => {
      const cls = typeof el.className === 'string' && el.className.trim()
        ? '.' + el.className.trim().split(/\s+/).join('.')
        : '';
      return el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + cls;
    };
    const isVisible = (el) => {
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') return false;
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    };
    const clippedByAncestor = (rect, el) => {
      let parent = el.parentElement;
      while (parent && parent !== document.documentElement) {
        const cs = getComputedStyle(parent);
        if (['hidden', 'clip', 'auto', 'scroll'].includes(cs.overflowX)) {
          const pr = parent.getBoundingClientRect();
          if (rect.left < pr.left - EPS || rect.right > pr.right + EPS) {
            return { ancestor: desc(parent), left: Math.round(pr.left), right: Math.round(pr.right) };
          }
        }
        parent = parent.parentElement;
      }
      return null;
    };

    const docOverflowEls = [];
    const clippedEls = [];
    for (const el of document.querySelectorAll('body *')) {
      if (!isVisible(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.left < -EPS || r.right > vw + EPS) {
        docOverflowEls.push({ el: desc(el), left: Math.round(r.left), right: Math.round(r.right) });
      }
      const clipped = clippedByAncestor(r, el);
      if (clipped) clippedEls.push({ el: desc(el), ...clipped });
    }

    const textOverflow = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      if (!node.textContent.trim()) continue;
      const el = node.parentElement;
      if (!el || !isVisible(el)) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      for (const r of range.getClientRects()) {
        if (!r.width) continue;
        if (r.left < -EPS || r.right > vw + EPS) {
          textOverflow.push({ kind: 'viewport', el: desc(el), text: node.textContent.trim().slice(0, 40), left: Math.round(r.left), right: Math.round(r.right) });
          break;
        }
        const clipped = clippedByAncestor(r, el);
        if (clipped) {
          textOverflow.push({ kind: 'clip', el: desc(el), text: node.textContent.trim().slice(0, 40), ...clipped });
          break;
        }
      }
    }

    const controls = [...document.querySelectorAll('a[href],button,input,select,textarea')]
      .filter((el) => {
        if ((el.getAttribute('type') || '').toLowerCase() === 'hidden') return false;
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden') return false;
        return el.getClientRects().length > 0;
      })
      .map((el) => {
        const r = el.getBoundingClientRect();
        const label = el.closest('label');
        const lr = label ? label.getBoundingClientRect() : null;
        return {
          el: desc(el),
          tag: el.tagName.toLowerCase(),
          type: (el.getAttribute('type') || '').toLowerCase(),
          href: el.getAttribute('href') || '',
          w: Math.round(r.width * 10) / 10,
          h: Math.round(r.height * 10) / 10,
          left: Math.round(r.left),
          right: Math.round(r.right),
          clipped: clippedByAncestor(r, el),
          label: label ? { w: Math.round(lr.width * 10) / 10, h: Math.round(lr.height * 10) / 10 } : null
        };
      });

    const bodyStyle = getComputedStyle(document.body);
    const htmlStyle = getComputedStyle(document.documentElement);
    return {
      vw,
      innerWidth: window.innerWidth,
      scrollWidth: document.documentElement.scrollWidth,
      bodyScrollWidth: document.body.scrollWidth,
      docOverflow: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - vw,
      bodyOverflowX: bodyStyle.overflowX,
      htmlOverflowX: htmlStyle.overflowX,
      zoom: document.querySelector('meta[name=viewport]')?.content || '',
      docOverflowEls,
      clippedEls,
      textOverflow,
      controls
    };
  });
}

async function assertLayout(page, viewport, label) {
  await settleLayout(page);
  const a = await auditLayout(page);
  const where = `${label} @ ${viewport.width}x${viewport.height}`;
  ok(a.docOverflow <= 1, `${where}: horizontal document overflow ${a.docOverflow}px (scrollWidth ${a.scrollWidth}, bodyScrollWidth ${a.bodyScrollWidth}, innerWidth ${a.innerWidth})`);
  ok(a.scrollWidth <= a.innerWidth + 1, `${where}: documentElement.scrollWidth ${a.scrollWidth} > innerWidth ${a.innerWidth}`);
  ok(!['hidden', 'clip'].includes(a.bodyOverflowX), `${where}: body must not mask overflow (overflow-x=${a.bodyOverflowX})`);
  ok(!['hidden', 'clip'].includes(a.htmlOverflowX), `${where}: html must not mask overflow (overflow-x=${a.htmlOverflowX})`);
  ok(!/user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?:\D|$)/i.test(a.zoom), `${where}: zoom is disabled via viewport meta ${JSON.stringify(a.zoom)}`);
  ok(a.docOverflowEls.length === 0, `${where}: visible elements extend outside viewport: ${JSON.stringify(a.docOverflowEls.slice(0, 5))}`);
  ok(a.clippedEls.length === 0, `${where}: visible elements clipped by overflow ancestor: ${JSON.stringify(a.clippedEls.slice(0, 5))}`);
  ok(a.textOverflow.length === 0, `${where}: text overflows viewport or clipping ancestor: ${JSON.stringify(a.textOverflow.slice(0, 5))}`);
  for (const c of a.controls) {
    if (c.type === 'checkbox') {
      ok(c.label && c.label.w >= 44 && c.label.h >= 44, `${where}: checkbox ${c.el} label touch target under 44px: ${JSON.stringify(c.label)}`);
    } else {
      ok(c.w >= 44 && c.h >= 44, `${where}: control ${c.el} under 44px touch target (${c.w}x${c.h})`);
    }
    ok(!c.clipped, `${where}: control ${c.el} clipped: ${JSON.stringify(c.clipped)}`);
    ok(c.left >= -1 && c.right <= viewport.width + 1, `${where}: control ${c.el} outside viewport horizontally (${c.left}..${c.right})`);
  }
  return a;
}

async function auditViewports(page, viewports, label) {
  for (const viewport of viewports) {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await assertLayout(page, viewport, label);
  }
}

async function snap(page, viewport, name) {
  await page.setViewportSize({ width: viewport.width, height: viewport.height });
  await settleLayout(page);
  await page.screenshot({ path: path.join(artifacts, name), fullPage: true });
}

async function fillForm(page, values) {
  await page.locator('#owner-name').fill(values.owner);
  await page.locator('#store-name').fill(values.store);
  await page.locator('#login-name').fill(values.user);
  await page.locator('#account-email').fill(values.email);
  await page.locator('#password').fill(values.password);
  await page.locator('#password-again').fill(values.passwordAgain ?? values.password);
  if (values.agree !== false) await page.locator('#agree-terms').check();
}

function watchPageErrors(page) {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  return errors;
}

async function focusSnapshot(page) {
  return page.evaluate(() => {
    const el = document.activeElement;
    if (!el || el === document.body) return { desc: 'BODY' };
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    let desc;
    if (el.classList.contains('brand')) desc = el.classList.contains('mobile-brand') ? 'brand-mobile' : 'brand-story';
    else if (el.id) desc = '#' + el.id;
    else if (el.getAttribute('data-toggle-password')) desc = 'toggle-' + el.getAttribute('data-toggle-password');
    else if (el.tagName === 'A') {
      const region = el.closest('.agreement') ? 'agreement' : el.closest('.legal') ? 'legal' : el.closest('.signin') ? 'signin' : 'other';
      desc = 'link:' + (el.getAttribute('href') || '') + '@' + region;
    } else desc = el.tagName.toLowerCase();
    let clipped = null;
    let parent = el.parentElement;
    while (parent && parent !== document.documentElement) {
      const pcs = getComputedStyle(parent);
      if (['hidden', 'clip', 'auto', 'scroll'].includes(pcs.overflowX)) {
        const pr = parent.getBoundingClientRect();
        if (r.left < pr.left - 1 || r.right > pr.right + 1) {
          clipped = { ancestor: parent.id || parent.className, left: Math.round(pr.left), right: Math.round(pr.right) };
          break;
        }
      }
      parent = parent.parentElement;
    }
    return {
      desc,
      focusVisible: el.matches(':focus-visible'),
      outlineStyle: cs.outlineStyle,
      outlineWidth: parseFloat(cs.outlineWidth) || 0,
      boxShadow: cs.boxShadow,
      left: Math.round(r.left),
      right: Math.round(r.right),
      inViewport: r.left >= -1 && r.right <= innerWidth + 1 && r.bottom > 0 && r.top < innerHeight,
      clipped
    };
  });
}

async function verifyTabOrder(page, expected) {
  await page.evaluate(() => {
    if (document.activeElement && typeof document.activeElement.blur === 'function') document.activeElement.blur();
    window.scrollTo(0, 0);
  });
  const seen = [];
  for (let i = 0; i < expected.length; i++) {
    await page.keyboard.press('Tab');
    await wait(220);
    const info = await focusSnapshot(page);
    seen.push(info.desc);
    ok(info.focusVisible, `tab ${i + 1} (${info.desc}): :focus-visible not matched`);
    ok(info.outlineStyle !== 'none' && info.outlineWidth >= 2, `tab ${i + 1} (${info.desc}): no visible focus outline (${info.outlineStyle} ${info.outlineWidth}px, shadow ${info.boxShadow})`);
    ok(info.inViewport, `tab ${i + 1} (${info.desc}): focused control not visible in viewport`);
    ok(!info.clipped, `tab ${i + 1} (${info.desc}): focused control clipped by ancestor ${JSON.stringify(info.clipped)}`);
  }
  assert.deepEqual(seen, expected, 'keyboard Tab order must follow the visible form controls and links');
  assertions++;
}

const MOBILE_TAB_ORDER = [
  'brand-mobile', '#owner-name', '#store-name', '#login-name', '#account-email',
  '#password', 'toggle-password', '#password-again', 'toggle-password-again',
  '#marketing-email', '#update-email', '#agree-terms',
  'link:/terms@agreement', 'link:/privacy@agreement', '#register-submit',
  'link:/login@signin', 'link:/privacy@legal', 'link:/terms@legal'
];
const DESKTOP_TAB_ORDER = ['brand-story', ...MOBILE_TAB_ORDER.slice(1)];

(async () => {
  const serverSpecs = [
    ['open', { TALLY_TEST_OPEN_SIGNUP: '1' }, []],
    ['promo', { TALLY_TEST_OPEN_SIGNUP: '1' }, ['--all-p2']],
    ['invite', { TALLY_TEST_OPEN_SIGNUP: '0' }, []],
    ['mail-blocked', { TALLY_TEST_OPEN_SIGNUP: '1', TALLY_TEST_MAIL_READY: '0' }, []],
    ['accounts-blocked', { TALLY_TEST_OPEN_SIGNUP: '1', TALLY_TEST_ACCOUNT_V2: '0' }, []]
  ];
  const started = [];
  let browser;
  try {
    const servers = {};
    for (const [name, env, args] of serverSpecs) {
      servers[name] = await startServer(env, args);
      started.push(servers[name]);
    }
    const { open: openSrv, promo: promoSrv, invite: inviteSrv, 'mail-blocked': mailBlockedSrv, 'accounts-blocked': accountsBlockedSrv } = servers;
    browser = await chromium.launch({ headless: true });
    // 1. Open signup: required viewports and the narrow breakpoint range that used to clip the form.
    {
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, openSrv);
      ok(await page.locator('#register-form').isVisible(), 'open signup: form is visible');
      ok(await page.locator('#policy-note').isHidden(), 'open signup: policy note is hidden');
      ok(await page.locator('#invite-field').isHidden(), 'open signup: invite field is hidden');
      ok(await page.locator('#invite-code').isDisabled(), 'open signup: invite input is disabled');
      ok(await page.locator('#partner-field').isHidden(), 'open signup: partner field is hidden without promo mode');
      assert.equal(await page.locator('label[for="store-name"]').innerText(), '公開店舖名稱');
      assert.equal(await page.locator('label[for="login-name"]').innerText(), '唯一登入名稱');
      assert.equal(await page.locator('#store-name').getAttribute('name'), 'store_name');
      assert.equal(await page.locator('#login-name').getAttribute('name'), 'user');
      await auditViewports(page, [...REQUIRED_VIEWPORTS, ...BOUNDARY_VIEWPORTS], 'open signup');
      for (const [width, height, name] of [
        [320, 844, 'register-layout-open-320x844.png'],
        [390, 844, 'register-layout-open-390x844.png'],
        [740, 360, 'register-layout-open-740x360.png'],
        [768, 1024, 'register-layout-open-768x1024.png'],
        [1440, 900, 'register-layout-open-1440x900.png']
      ]) {
        await snap(page, { width, height }, name);
      }
      assert.deepEqual(errors, [], 'open signup: page errors');
      await context.close();
      passed('open signup layout at 320/360/390/430/768/1024/1440 portrait and 844x390/740x360 landscape (+ breakpoint widths)');
    }

    // 2. Keyboard Tab order, visible focus, and keyboard password toggle at mobile and desktop widths.
    {
      const context = await newContext(browser, { width: 390, height: 844 });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, openSrv);
      await verifyTabOrder(page, MOBILE_TAB_ORDER);
      await page.setViewportSize({ width: 1440, height: 900 });
      await page.reload();
      await page.locator('#register-form').waitFor({ state: 'visible' });
      await page.waitForFunction(() => document.getElementById('policy-note').textContent !== '正在確認目前註冊安排…');
      await verifyTabOrder(page, DESKTOP_TAB_ORDER);

      // A keyboard user can reveal and hide the password without a pointer.
      await page.setViewportSize({ width: 390, height: 844 });
      await page.locator('[data-toggle-password="password"]').focus();
      await page.keyboard.press('Enter');
      assert.equal(await page.locator('#password').getAttribute('type'), 'text');
      assert.equal(await page.locator('[data-toggle-password="password"]').getAttribute('aria-pressed'), 'true');
      assert.equal(await page.evaluate(() => document.activeElement?.id), 'password');
      await page.keyboard.press('Tab');
      await page.keyboard.press('Space');
      assert.equal(await page.locator('#password').getAttribute('type'), 'password');
      assert.equal(await page.locator('[data-toggle-password="password"]').getAttribute('aria-pressed'), 'false');
      assert.deepEqual(errors, [], 'keyboard focus: page errors');
      await context.close();
      passed('keyboard Tab order (18 stops) and visible focus at 390px and 1440px; Enter/Space toggles password');
    }

    // 3. Client-side login-name error wraps without horizontal overflow.
    {
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, openSrv);
      await fillForm(page, {
        owner: '合成店主', store: '合成店', user: 'bad name!',
        email: 'layout-client-error@example.test', password: 'LayoutPass123!'
      });
      await page.locator('#register-submit').click();
      await page.locator('#register-message').filter({ hasText: '登入名稱須為' }).waitFor();
      ok(await page.locator('#register-message').isVisible(), 'client error: message is visible');
      assert.equal(await page.locator('#login-name').getAttribute('aria-invalid'), 'true');
      assert.equal(await page.evaluate(() => document.activeElement?.id), 'login-name');
      ok(await page.locator('#register-form').isVisible(), 'client error: form remains visible');
      await auditViewports(page, REQUIRED_VIEWPORTS, 'client validation error');
      await snap(page, { width: 320, height: 844 }, 'register-layout-client-error-320x844.png');
      assert.deepEqual(errors, [], 'client error: page errors');
      await context.close();
      passed('client validation error wraps at all required viewports and keeps focus on the invalid field');
    }

    // 4. Long unbroken server field error: real 409 response contract via route interception.
    {
      const longError = '此登入電郵已被使用，請直接登入或登入後更改登入電郵：' + 'veryLongUnbrokenServerToken'.repeat(10) + '。';
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await context.route('**/api/register', (route) => {
        if (route.request().method() !== 'POST') return route.continue();
        return route.fulfill({ status: 409, contentType: 'application/json', body: JSON.stringify({ error: longError, field: 'email' }) });
      });
      await openRegister(page, openSrv);
      await fillForm(page, {
        owner: '合成店主', store: '合成店', user: 'layoutservererror',
        email: 'layout-server-error@example.test', password: 'LayoutPass123!'
      });
      await page.locator('#register-submit').click();
      await page.locator('#register-message').filter({ hasText: '此登入電郵已被使用' }).waitFor();
      assert.equal(await page.locator('#register-message').innerText(), longError);
      assert.equal(await page.locator('#account-email').getAttribute('aria-invalid'), 'true');
      assert.equal(await page.evaluate(() => document.activeElement?.id), 'account-email');
      assert.equal(await page.locator('#login-name').inputValue(), 'layoutservererror');
      assert.equal(await page.locator('#account-email').inputValue(), 'layout-server-error@example.test');
      for (const viewport of REQUIRED_VIEWPORTS) {
        await page.setViewportSize({ width: viewport.width, height: viewport.height });
        await assertLayout(page, viewport, 'long server 409 error');
        const metrics = await page.evaluate(() => {
          const el = document.getElementById('register-message');
          const cs = getComputedStyle(el);
          return {
            scrollWidth: el.scrollWidth,
            clientWidth: el.clientWidth,
            height: el.getBoundingClientRect().height,
            lineHeight: parseFloat(cs.lineHeight)
          };
        });
        ok(metrics.scrollWidth <= metrics.clientWidth + 1, `long server 409 @ ${viewport.width}px: message scrollWidth ${metrics.scrollWidth} > clientWidth ${metrics.clientWidth}`);
        ok(metrics.height > metrics.lineHeight * 1.5, `long server 409 @ ${viewport.width}px: message did not wrap (height ${metrics.height}, lineHeight ${metrics.lineHeight})`);
      }
      await snap(page, { width: 320, height: 844 }, 'register-layout-server-error-320x844.png');
      assert.deepEqual(errors, [], 'long server 409: page errors');
      await context.close();
      passed('long unbroken server field error wraps at every required viewport with no overflow and preserves form values');
    }

    // 5. Real signup policies: invite code required, optional partner code, and both disabled states.
    {
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, inviteSrv);
      ok(await page.locator('#policy-note').isVisible(), 'invite mode: policy note is visible');
      ok(/邀請制/.test(await page.locator('#policy-note').innerText()), 'invite mode: policy note explains invitation');
      ok(await page.locator('#invite-field').isVisible(), 'invite mode: invite field is visible');
      assert.equal(await page.locator('#invite-code').getAttribute('required'), '');
      assert.equal(await page.locator('#invite-code').isDisabled(), false);
      ok(await page.locator('#partner-field').isHidden(), 'invite mode: partner field is hidden');
      await auditViewports(page, [...REQUIRED_VIEWPORTS, ...BOUNDARY_VIEWPORTS], 'invite-only signup');
      await snap(page, { width: 390, height: 844 }, 'register-layout-invite-390x844.png');
      assert.deepEqual(errors, [], 'invite mode: page errors');
      await context.close();
      passed('invite-only signup keeps the required invite field and renders without overflow');
    }
    {
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, promoSrv);
      ok(await page.locator('#register-form').isVisible(), 'partner promo mode: form is visible');
      ok(await page.locator('#policy-note').isHidden(), 'partner promo mode: policy note is hidden');
      ok(await page.locator('#invite-field').isHidden(), 'partner promo mode: invite field is hidden');
      ok(await page.locator('#partner-field').isVisible(), 'partner promo mode: partner code field is visible');
      assert.match(await page.locator('#partner-field .hint').innerText(), /只記錄推廣來源/);
      assert.match(await page.locator('#partner-field .hint').innerText(), /不會自行改變試用期限或收費/);
      await auditViewports(page, [...REQUIRED_VIEWPORTS, ...BOUNDARY_VIEWPORTS], 'open signup with partner code');
      assert.deepEqual(errors, [], 'partner promo mode: page errors');
      await context.close();
      passed('open signup with partner promo retains optional partner field and has no overflow');
    }
    for (const [label, srv, title, copy] of [
      ['mail-not-ready', mailBlockedSrv, '註冊暫時停止', '電郵驗證服務尚未就緒'],
      ['managed-accounts-disabled', accountsBlockedSrv, '新帳戶註冊暫未開放', '新版雲端帳戶']
    ]) {
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, srv, 'blocked');
      assert.equal(await page.locator('#blocked-title').innerText(), title);
      assert.match(await page.locator('#blocked-copy').innerText(), new RegExp(copy));
      ok(await page.locator('#register-form').isHidden(), `${label}: form is hidden`);
      ok(await page.locator('#blocked-panel').isVisible(), `${label}: blocked panel is visible`);
      ok(await page.locator('#blocked-panel a').isVisible(), `${label}: home link is visible`);
      await auditViewports(page, REQUIRED_VIEWPORTS, `blocked signup (${label})`);
      if (label === 'mail-not-ready') await snap(page, { width: 320, height: 844 }, 'register-layout-blocked-320x844.png');
      assert.deepEqual(errors, [], `${label}: page errors`);
      await context.close();
      passed(`blocked signup policy (${label}) remains clear and responsive at all required viewports`);
    }

    // 6. Real registration with a long email: deferred verification copy, success wrapping, R04, and real 409.
    const longEmail = 'layout.' + 'a'.repeat(48) + '@' + 'b'.repeat(32) + '.example.test';
    const firstPassword = 'LayoutPass123!';
    const firstName = { owner: '合成店主', store: '合成重複店名', user: 'layoutmainuser', email: longEmail, password: firstPassword };
    {
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, openSrv);
      await fillForm(page, firstName);
      await page.locator('#register-submit').focus();
      await page.keyboard.press('Enter');
      await page.getByRole('heading', { name: '帳戶已建立', exact: true }).waitFor();
      await page.locator('#success-panel').waitFor({ state: 'visible' });
      ok(await page.locator('#register-form').isHidden(), 'real success: form is hidden');
      const successCopy = await page.locator('#success-copy').innerText();
      ok(/驗證郵件已寄出/.test(successCopy), 'real success: copy reports the verification message was sent');
      ok(/先登入/.test(successCopy) && /稍後/.test(successCopy), 'real success: deferred-verification wording is preserved');
      assert.match(await page.locator('.small-link').innerText(), /可先使用店舖，稍後驗證/);
      assert.equal(await page.locator('.small-link').getAttribute('href'), '/login');
      ok(await page.locator('#retry-verification').isHidden(), 'real success: retry is hidden when mail was sent');
      const sessionResponse = await context.request.get(openSrv.base + '/api/auth/session');
      assert.equal(sessionResponse.status(), 200);
      const session = await sessionResponse.json();
      assert.equal(session.user, 'layoutmainuser');
      assert.equal(session.email_verified, false);
      ok(await page.locator('#success-email').innerText().then((t) => t.includes(longEmail)), 'real success: long email is shown');
      for (const viewport of REQUIRED_VIEWPORTS) {
        await page.setViewportSize({ width: viewport.width, height: viewport.height });
        await assertLayout(page, viewport, 'real registration success (long email)');
        const metrics = await page.evaluate(() => {
          const el = document.getElementById('success-email');
          const cs = getComputedStyle(el);
          return { scrollWidth: el.scrollWidth, clientWidth: el.clientWidth, height: el.getBoundingClientRect().height, lineHeight: parseFloat(cs.lineHeight) };
        });
        ok(metrics.scrollWidth <= metrics.clientWidth + 1, `success email @ ${viewport.width}px: scrollWidth ${metrics.scrollWidth} > clientWidth ${metrics.clientWidth}`);
        ok(metrics.height > metrics.lineHeight * 1.5, `success email @ ${viewport.width}px did not wrap (height ${metrics.height}, lineHeight ${metrics.lineHeight})`);
      }
      await snap(page, { width: 320, height: 844 }, 'register-layout-success-320x844.png');
      await snap(page, { width: 1440, height: 900 }, 'register-layout-success-1440x900.png');
      assert.deepEqual(errors, [], 'real success: page errors');
      await context.close();
      passed('real registration with long email: success panel wraps, deferred verification stays enabled and unverified');
    }
    {
      const secondName = { owner: '另一位店主', store: '合成重複店名', user: 'layoutseconduser', email: 'layout-second@example.test', password: 'LayoutSecondPass123!' };
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, openSrv);
      await fillForm(page, secondName);
      await page.locator('#register-submit').click();
      await page.getByRole('heading', { name: '帳戶已建立', exact: true }).waitFor();
      await page.locator('#success-panel').waitFor({ state: 'visible' });
      const shopResponse = await context.request.get(openSrv.base + '/api/shop');
      assert.equal(shopResponse.status(), 200);
      const saved = await shopResponse.json();
      assert.equal(saved.file.user, 'layoutseconduser');
      assert.equal(saved.file.data.name, '合成重複店名');
      ok(await page.locator('#success-panel').isVisible(), 'second shop with duplicate public name reaches success');
      assert.deepEqual(errors, [], 'R04 duplicate public name: page errors');
      await context.close();
      passed('R04 preserved: same public shop name registers with a different unique login name');
    }
    {
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await openRegister(page, openSrv);
      await fillForm(page, {
        owner: '合成店主', store: '另一合成店名', user: 'layoutmainuser',
        email: 'layout-dup-login@example.test', password: firstPassword
      });
      await page.locator('#register-submit').click();
      await page.locator('#register-message').filter({ hasText: '此登入名稱已被使用' }).waitFor();
      assert.equal(await page.locator('#login-name').getAttribute('aria-invalid'), 'true');
      assert.equal(await page.evaluate(() => document.activeElement?.id), 'login-name');
      assert.equal(await page.locator('#store-name').inputValue(), '另一合成店名');
      assert.equal(await page.locator('#account-email').inputValue(), 'layout-dup-login@example.test');
      await auditViewports(page, REQUIRED_VIEWPORTS, 'real duplicate-login 409');
      await snap(page, { width: 320, height: 844 }, 'register-layout-real-409-320x844.png');
      assert.deepEqual(errors, [], 'real duplicate login 409: page errors');
      await context.close();
      passed('real duplicate-login 409 wraps without overflow, focuses/marks the login field and keeps form values');
    }

    // 7. Success panel with resend button visible (captured test mail path) and long unbroken email token.
    {
      const context = await newContext(browser, { width: 390, height: 844 }, { reducedMotion: 'reduce' });
      const page = await context.newPage();
      const errors = watchPageErrors(page);
      await context.route('**/api/register', (route) => {
        if (route.request().method() !== 'POST') return route.continue();
        return route.fulfill({ status: 201, contentType: 'application/json', body: JSON.stringify({ verification_mail_sent: false }) });
      });
      await openRegister(page, openSrv);
      await fillForm(page, {
        owner: '合成店主', store: '合成店', user: 'layoutmocksuccess', email: longEmail, password: firstPassword
      });
      await page.locator('#register-submit').click();
      await page.locator('#success-panel').waitFor({ state: 'visible' });
      ok(await page.locator('#retry-verification').isVisible(), 'resend state: retry button is visible');
      const retryBox = await page.locator('#retry-verification').boundingBox();
      ok(retryBox && retryBox.width >= 44 && retryBox.height >= 44, `resend state: retry button under 44px (${JSON.stringify(retryBox)})`);
      await auditViewports(page, REQUIRED_VIEWPORTS, 'success panel with resend button');
      // Tab from the brand link reaches the resend button before the login link.
      await page.setViewportSize({ width: 390, height: 844 });
      await page.locator('.mobile-brand').focus();
      await page.keyboard.press('Tab');
      await wait(220);
      const focus = await focusSnapshot(page);
      assert.equal(focus.desc, '#retry-verification');
      ok(focus.focusVisible && focus.outlineStyle !== 'none' && focus.outlineWidth >= 2, 'resend state: retry button keyboard focus must be visible');
      assert.deepEqual(errors, [], 'resend state: page errors');
      await context.close();
      passed('resend verification button is reachable, >=44px and wrapped success content has no overflow');
    }
    console.log(`PASS register layout regression: ${scenarios} scenarios, ${assertions} assertions`);
  } catch (error) {
    console.error('FAIL register layout regression after ' + scenarios + ' scenarios / ' + assertions + ' assertions');
    console.error(error);
    process.exitCode = 1;
  } finally {
    if (browser) await browser.close().catch(() => {});
    for (const srv of started) await srv.stop().catch(() => {});
  }
})();
