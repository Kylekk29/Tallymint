// Real Chromium + real loopback HTTPS: full-database admin merchant directory.
const { chromium, request } = require('playwright');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const net = require('node:net');
const { spawn, execFileSync } = require('node:child_process');
const assert = require('node:assert/strict');

const artifacts = path.resolve('browser-artifacts');
fs.mkdirSync(artifacts, { recursive: true });
const tempRoot = path.resolve('.local-pilot', 'admin-directory-tests');
fs.mkdirSync(tempRoot, { recursive: true });
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const python = process.env.TALLY_PYTHON
  || (process.platform === 'win32' && fs.existsSync(path.resolve('.venv/Scripts/python.exe'))
    ? path.resolve('.venv/Scripts/python.exe') : 'python');
const openssl = process.env.OPENSSL_BIN
  || (fs.existsSync('C:\\Program Files\\Git\\usr\\bin\\openssl.exe') ? 'C:\\Program Files\\Git\\usr\\bin\\openssl.exe' : 'openssl');

async function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

async function startServer() {
  const port = String(await freePort());
  const root = fs.mkdtempSync(path.join(tempRoot, 'tally-admin-'));
  const readyFile = path.join(root, 'ready.json');
  execFileSync(openssl, [
    'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
    '-keyout', path.join(root, 'key.pem'), '-out', path.join(root, 'cert.pem'),
    '-days', '1', '-subj', '/CN=localhost'
  ], { stdio: 'ignore' });
  const env = { ...process.env, TALLY_TEST_READY: readyFile, TALLY_TEST_PORT: port };
  const proc = spawn(python, ['tests/browser_server.py', root], { stdio: ['ignore', 'ignore', 'pipe'], env });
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
    root, base, api, proc,
    async stop() {
      await api.dispose();
      proc.kill();
      for (let i = 0; i < 30 && exited === null; i++) await wait(100);
      fs.rmSync(root, { recursive: true, force: true });
    }
  };
}

function seedShops(root) {
  execFileSync(python, ['tests/seed_admin_directory.py', path.join(root, 'test.sqlite3')], { stdio: 'ignore' });
  return { total: 1007 };
}

function firstRowUser(page) {
  return page.locator('#shops tr').first().locator('td').first().locator('b').first().innerText();
}

async function run() {
  const srv = await startServer();
  const browser = await chromium.launch({ headless: true });
  let seeded;
  try {
    seeded = seedShops(srv.root);
    const context = await browser.newContext({
      ignoreHTTPSErrors: true, viewport: { width: 1440, height: 900 },
      extraHTTPHeaders: { 'X-Real-IP': '127.0.0.51' }
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    async function applyQuery(action, predicate) {
      const pending = page.waitForResponse((response) => {
        if (!response.url().endsWith('/api/admin/shops/query') || response.request().method() !== 'POST') return false;
        try { return predicate(response.request().postDataJSON()); } catch (_) { return false; }
      });
      await action();
      const response = await pending;
      assert.equal(response.status(), 200);
      await page.waitForFunction(() => document.querySelector('#shops').getAttribute('aria-busy') === 'false');
    }
    await page.goto(srv.base + '/admin');
    await page.locator('#token').fill('browser-test-admin');
    await page.locator('#load').click();
    await page.locator('#workspace').waitFor({ state: 'visible' });
    await page.locator('#summary [data-filter="all"] b').filter({ hasText: new RegExp('^' + seeded.total + '$') }).waitFor();
    assert.equal(await page.locator('#shops tr').count(), 20);
    assert.equal(await firstRowUser(page), 'alpha-over');
    assert.ok((await page.locator('#shop-page').innerText()).includes('第 1 / 51 頁'));

    await page.locator('#shop-next').click();
    await page.locator('#shop-page').filter({ hasText: '第 2 / 51 頁' }).waitFor();
    assert.equal(await firstRowUser(page), 'fixture-0019');

    await page.locator('#search').fill('zz-far-shop');
    await page.locator('#shops').getByText('zz-far-shop', { exact: true }).waitFor();
    assert.match(await page.locator('#shop-count').innerText(), /共 1 間/);
    assert.ok((await page.locator('#shops').innerText()).includes('遠處商戶'));
    assert.ok((await page.locator('#shops').innerText()).includes('遠處店主'));
    assert.ok((await page.locator('#shops').innerText()).includes('f***@e***.test'));
    assert.ok(!(await page.locator('body').innerText()).includes('far-account@example.test'));
    assert.equal(await page.locator('#summary [data-filter="all"] b').innerText(), String(seeded.total));
    assert.match(await page.locator('#shops').innerText(), /貨品 7 \//);
    assert.match(await page.locator('#shops').innerText(), /開單 11 \//);
    console.log('PASS full-database pagination, beyond-1000 search and masked email');

    await page.locator('#search').fill('遠處店主');
    await page.locator('#shops').getByText('zz-far-shop', { exact: true }).waitFor();
    await page.locator('#search').fill('far-account');
    await page.locator('#shops .empty').filter({ hasText: '沒有符合條件的商戶' }).waitFor();
    await page.locator('#search').fill('far-account@example.test');
    await page.locator('#shops').getByText('zz-far-shop', { exact: true }).waitFor();
    console.log('PASS owner-name and complete-email search without partial-email oracle');

    await page.locator('#search').fill('');
    await page.locator('#shops').getByText('alpha-over', { exact: true }).waitFor();
    await applyQuery(() => page.locator('#shop-usage').selectOption('over'), (body) => body.usage === 'over');
    await page.locator('#shops').getByText('alpha-over', { exact: true }).waitFor();
    assert.match(await page.locator('#shop-count').innerText(), /共 1 間/);
    await applyQuery(() => page.locator('#shop-usage').selectOption('all'), (body) => body.usage === 'all');
    await applyQuery(() => page.locator('#shopFilter').selectOption('unverified'), (body) => body.filter === 'unverified');
    await page.locator('#shops').getByText('fixture-0000', { exact: true }).waitFor();
    const statuses = await page.locator('#shops tr td:nth-child(2)').allInnerTexts();
    assert.ok(statuses.length > 0 && statuses.every((text) => text.includes('未驗證')),
      'unverified filter returned statuses: ' + JSON.stringify(statuses.slice(0, 5)) + ' count=' + await page.locator('#shop-count').innerText());
    await applyQuery(() => page.locator('#shopFilter').selectOption('all'), (body) => body.filter === 'all');
    await page.locator('#shops').getByText('alpha-over', { exact: true }).waitFor();
    console.log('PASS server-side usage and verification filters');

    await applyQuery(() => page.locator('#shop-sort').selectOption('expiry'), (body) => body.sort === 'expiry');
    await page.locator('#shops').getByText('alpha-over', { exact: true }).waitFor();
    assert.equal(await firstRowUser(page), 'alpha-over');
    await applyQuery(() => page.locator('#shop-sort').selectOption('account'), (body) => body.sort === 'account');
    await page.locator('#shops').getByText('alpha-over', { exact: true }).waitFor();

    await page.locator('#search').fill('zz-far-shop');
    const detailButton = page.locator('[data-shop-detail="zz-far-shop"]');
    await detailButton.waitFor();
    await detailButton.focus();
    await page.keyboard.press('Enter');
    await page.locator('#merchant-detail-dialog').waitFor({ state: 'visible' });
    await page.locator('#merchant-detail-content').getByText('遠處商戶').waitFor();
    const detailText = await page.locator('#merchant-detail-dialog').innerText();
    assert.ok(detailText.includes('遠處店主'));
    assert.ok(detailText.includes('f***@e***.test'));
    assert.ok(detailText.includes('貨品 7 /'));
    assert.ok(detailText.includes('開單 11 /'));
    assert.ok(detailText.includes('未驗證'));
    assert.ok(detailText.includes('未有付款紀錄'));
    assert.ok(!detailText.includes('far-account@example.test'));
    assert.equal(await page.evaluate(() => document.activeElement?.id), 'merchant-detail-title');
    await page.keyboard.press('Escape');
    await page.locator('#merchant-detail-dialog').waitFor({ state: 'hidden' });
    assert.equal(await page.evaluate(() => document.activeElement?.getAttribute('data-shop-detail')), 'zz-far-shop');
    console.log('PASS keyboard detail drawer, masked/privacy-safe fields and focus return');

    let failNext = 1;
    await page.route('**/api/admin/shops/query', async (route) => {
      if (failNext) {
        failNext -= 1;
        await route.fulfill({ status: 500, contentType: 'application/json', body: JSON.stringify({ error: '測試載入錯誤' }) });
      } else await route.continue();
    });
    await page.locator('#search').fill('no-such-directory-shop');
    await page.locator('#shop-error').waitFor({ state: 'visible' });
    assert.match(await page.locator('#shop-error').innerText(), /未能載入商戶資料：測試載入錯誤/);
    assert.equal(await page.locator('#shop-retry').isVisible(), true);
    await page.locator('#shop-retry').click();
    await page.locator('#shops .empty').filter({ hasText: '沒有符合條件的商戶' }).waitFor();
    assert.equal(await page.locator('#shop-error').isHidden(), true);
    await page.unroute('**/api/admin/shops/query');
    console.log('PASS explicit load error, retry control and empty-result state');

    let delayed = 1;
    await page.route('**/api/admin/shops/query', async (route) => {
      if (delayed) {
        delayed -= 1;
        await wait(350);
      }
      await route.continue();
    });
    await page.locator('#search').fill('');
    await page.locator('#shops .empty').filter({ hasText: '正在載入商戶…' }).waitFor();
    assert.equal(await page.locator('#shops').getAttribute('aria-busy'), 'true');
    await page.locator('#shops').getByText('alpha-over', { exact: true }).waitFor();
    await page.unroute('**/api/admin/shops/query');
    console.log('PASS visible loading state while a server query is pending');

    await page.screenshot({ path: path.join(artifacts, 'admin-directory-desktop.png'), fullPage: true });
    await page.setViewportSize({ width: 320, height: 844 });
    await page.locator('#shops').getByText('alpha-over', { exact: true }).waitFor();
    const mobile = await page.evaluate(() => ({
      overflow: document.documentElement.scrollWidth - window.innerWidth,
      tableOverflow: [...document.querySelectorAll('.tablewrap')].filter((el) => el.offsetParent !== null).map((el) => ({
        page: el.closest('[data-page]')?.dataset.page || '', clientWidth: el.clientWidth, scrollWidth: el.scrollWidth,
        offenders: [...el.querySelectorAll('*')].filter((node) => node.getBoundingClientRect().right > el.getBoundingClientRect().right + 1)
          .slice(0, 5).map((node) => ({ tag: node.tagName, cls: String(node.className).slice(0, 40), right: Math.round(node.getBoundingClientRect().right), width: Math.round(node.getBoundingClientRect().width), text: (node.textContent || '').trim().slice(0, 40) }))
      })).filter((item) => item.scrollWidth - item.clientWidth > 1),
      buttons: [...document.querySelectorAll('#shops button')].filter((el) => el.offsetParent).map((el) => el.getBoundingClientRect().height)
    }));
    assert.ok(mobile.overflow <= 1, 'admin 320px must not overflow horizontally: ' + mobile.overflow);
    assert.deepEqual(mobile.tableOverflow, [], 'visible table wrappers: ' + JSON.stringify(mobile.tableOverflow));
    assert.ok(mobile.buttons.length > 0 && mobile.buttons.every((height) => height >= 44), 'mobile table actions must be touchable');
    await page.locator('#search').fill('zz-far-shop');
    const mobileDetail = page.locator('[data-shop-detail="zz-far-shop"]');
    await mobileDetail.waitFor();
    await mobileDetail.click();
    await page.locator('#merchant-detail-dialog').waitFor({ state: 'visible' });
    const dialog = await page.locator('#merchant-detail-dialog').boundingBox();
    assert.ok(dialog && dialog.width <= 320 && dialog.x >= 0);
    const mobileDetailOverflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    assert.ok(mobileDetailOverflow <= 1, 'mobile detail dialog must fit without page overflow');
    await page.screenshot({ path: path.join(artifacts, 'admin-directory-mobile-detail-320.png'), fullPage: true });
    await page.keyboard.press('Escape');
    await page.locator('#merchant-detail-dialog').waitFor({ state: 'hidden' });
    await page.locator('#search').fill('');
    await page.locator('#shops').getByText('alpha-over', { exact: true }).waitFor();
    await page.screenshot({ path: path.join(artifacts, 'admin-directory-mobile-320.png'), fullPage: true });
    console.log('PASS 320px mobile rows, touch targets, detail drawer fit and screenshots');

    assert.deepEqual(errors, [], 'admin page must not raise JavaScript errors');
    console.log('PASS full-database admin merchant directory browser acceptance');
  } finally {
    await browser.close();
    await srv.stop();
  }
}

run().catch((error) => { console.error(error); process.exitCode = 1; });
