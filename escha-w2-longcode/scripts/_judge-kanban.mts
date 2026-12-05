/** カンバン20要件の機械判定。npx tsx _judge-kanban.mts <html path> */
import { chromium } from 'playwright';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const file = pathToFileURL(resolve(process.argv[2]!)).href;
const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errs: string[] = []; page.on('pageerror', (e) => errs.push(String(e).slice(0, 120)));
page.on('dialog', async (d) => { await d.accept(); });
const R: Record<string, boolean> = {};
const q = (sel: string) => page.locator(sel);
const count = (sel: string) => page.locator(sel).count();
const cardsIn = (status: string) => count(`.column[data-status="${status}"] .card`);
try {
  await page.goto(file, { waitUntil: 'load' }); await page.waitForTimeout(400);
  await page.evaluate(() => localStorage.clear()); await page.reload({ waitUntil: 'load' }); await page.waitForTimeout(300);
  // 1 columns
  const statuses = await page.locator('#board .column').evaluateAll((els) => els.map((e) => e.getAttribute('data-status')));
  R.r1 = ['todo', 'doing', 'review', 'done'].every((s) => statuses.includes(s)) && (await count('#board .column .column-title')) >= 4;
  // 20 empty state before any card
  R.r20 = (await count('.column[data-status="todo"] .empty-state')) >= 1;
  // 2 add
  await q('#new-card-input').fill('牛乳を買う'); await q('#add-card-btn').click(); await page.waitForTimeout(200);
  R.r2 = (await cardsIn('todo')) === 1 && !!(await q('.card').first().getAttribute('data-id'));
  // 3 enter + title
  await q('#new-card-input').fill('レポートを書く'); await q('#new-card-input').press('Enter'); await page.waitForTimeout(200);
  R.r3 = (await cardsIn('todo')) === 2 && (await q('.card .card-title').first().textContent())?.includes('牛乳') === true;
  // 7 count / 19 total
  R.r7 = (await q('.column[data-status="todo"] .column-count').textContent())?.trim().includes('2') === true;
  R.r19 = (await q('#total-count').textContent())?.trim().includes('2') === true;
  // 4 move right / left
  await q('.column[data-status="todo"] .card .move-right').first().click(); await page.waitForTimeout(200);
  const movedRight = (await cardsIn('doing')) === 1;
  await q('.column[data-status="doing"] .card .move-left').first().click(); await page.waitForTimeout(200);
  R.r4 = movedRight && (await cardsIn('doing')) === 0 && (await cardsIn('todo')) === 2;
  // 16 undo (最後の操作 = move-left を取り消す → doing に戻る)
  await q('#undo-btn').click(); await page.waitForTimeout(200);
  R.r16 = (await cardsIn('doing')) === 1;
  await q('.column[data-status="doing"] .card .move-left').first().click(); await page.waitForTimeout(200);
  // 6 dblclick edit
  await q('.column[data-status="todo"] .card .card-title').first().dblclick(); await page.waitForTimeout(200);
  const editInput = page.locator('.card input[type="text"], .card input:not([type]), .card-title input, .card input').first();
  if (await editInput.count()) { await editInput.fill('豆乳を買う'); await editInput.press('Enter'); await page.waitForTimeout(200); }
  R.r6 = (await page.locator('.card .card-title').allTextContents()).some((t) => t.includes('豆乳'));
  // 8 search
  await q('#search-input').fill('レポート'); await page.waitForTimeout(200);
  R.r8 = (await count('.card.hidden')) === 1; await q('#search-input').fill(''); await page.waitForTimeout(200);
  // 10 priority / 11 due (overdue)
  await q('#new-card-input').fill('緊急対応'); await q('#new-card-priority').selectOption('high'); await q('#new-card-due').fill('2020-01-01'); await q('#add-card-btn').click(); await page.waitForTimeout(200);
  const hi = page.locator('.card[data-priority="high"]');
  R.r10 = (await hi.count()) === 1 && (await hi.locator('.priority-badge').count()) >= 1;
  R.r11 = (await hi.locator('.due-date').count()) >= 1 && (await hi.evaluate((e) => e.classList.contains('overdue')));
  // 12 sort
  await q('#sort-priority-btn').click(); await page.waitForTimeout(200);
  R.r12 = (await page.locator('.column[data-status="todo"] .card').first().getAttribute('data-priority')) === 'high';
  // 5 delete
  const before = await count('.card'); await q('.card .delete-btn').last().click(); await page.waitForTimeout(200);
  R.r5 = (await count('.card')) === before - 1;
  // 9 persistence
  await page.reload({ waitUntil: 'load' }); await page.waitForTimeout(300);
  const stored = await page.evaluate(() => localStorage.getItem('kanban-cards'));
  R.r9 = (await count('.card')) === before - 1 && !!stored;
  // 13 theme
  await q('#theme-toggle').click(); await page.waitForTimeout(100);
  R.r13 = await page.evaluate(() => document.body.classList.contains('dark'));
  // 14 export / 15 import
  await q('#export-btn').click(); await page.waitForTimeout(200);
  const exported = await q('#export-output').inputValue();
  let parsedOk = false; try { parsedOk = Array.isArray(JSON.parse(exported)) || typeof JSON.parse(exported) === 'object'; } catch {}
  R.r14 = parsedOk;
  const importJson = JSON.stringify([{ id: 'x1', title: '取り込みA', status: 'review', priority: 'low' }, { id: 'x2', title: '取り込みB', status: 'done', priority: 'medium' }]);
  await q('#import-input').fill(importJson); await q('#import-btn').click(); await page.waitForTimeout(300);
  R.r15 = (await cardsIn('review')) === 1 && (await cardsIn('done')) === 1 && (await count('.card')) === 2;
  // 18 archive done
  await q('#archive-done-btn').click(); await page.waitForTimeout(200);
  R.r18 = (await cardsIn('done')) === 0;
  // 17 WIP: doing に4枚
  for (let i = 0; i < 4; i++) { await q('#new-card-input').fill(`W${i}`); await q('#add-card-btn').click(); await page.waitForTimeout(100); await q('.column[data-status="todo"] .card .move-right').first().click(); await page.waitForTimeout(100); }
  R.r17 = (await cardsIn('doing')) === 4 && (await page.locator('.column[data-status="doing"]').evaluate((e) => e.classList.contains('wip-exceeded')));
} catch (e) { errs.push('JUDGE: ' + String(e).slice(0, 160)); }
const passed = Object.values(R).filter(Boolean).length;
console.log(JSON.stringify({ file: process.argv[2], passed, of: 20, results: R, pageErrors: errs }));
await browser.close();
