/** 長文コード回のデモ素材: A 結果表 (HTML→PNG) と B カンバン実画面 (操作後スクショ) */
import { chromium } from 'playwright';
import { writeFile, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const rows = ['60k-V1','60k-V2','60k-V3','120k-V1','120k-V2','120k-V3'].map((d) => { const r = JSON.parse(readFileSync(`results/${d}/result.json`, 'utf8')); return [d.replace('-', ' ・ ').replace('V1','common.js').replace('V2','loader.js').replace('V3','type/int.js'), r.finish === 'length' ? '思考で上限 8,192 tok 到達' : `${r.completionTokens.toLocaleString()} tok で停止`, r.contentMatch ? '✓ 正しい' : '— (本文なし)', r.applied ? '✓' : (r.finish === 'length' ? '✗ diff なし' : '✗ 形式が壊れて当たらず'), `${Math.round(r.wallSec)}秒`]; });
const table = `<!doctype html><html><body style="margin:0;background:#0d1117;color:#e6edf3;font-family:'Noto Sans JP','Yu Gothic UI',sans-serif;width:2300px;height:1240px;display:flex;flex-direction:column;justify-content:center;align-items:center">
<div style="font-size:52px;font-weight:700;margin-bottom:24px">バグ入り js-yaml を丸ごと渡して「直して」(diff を git apply → mocha)</div>
<table style="border-collapse:collapse;font-size:42px;width:2200px;table-layout:fixed">
<tr>${['入力 ・ バグの場所','生成','修正内容','git apply','所要'].map((h)=>`<th style="padding:12px 24px;border-bottom:4px solid #30363d;color:#8b949e;text-align:left;font-weight:600">${h}</th>`).join('')}</tr>
${rows.map((r)=>`<tr>${r.map((c,j)=>`<td style="padding:10px 20px;border-bottom:2px solid #21262d;${c.startsWith('✗')?'color:#f85149':c.startsWith('✓')?'color:#3fb950':''}">${c}</td>`).join('')}</tr>`).join('')}
</table>
<div style="font-size:40px;color:#8b949e;margin-top:28px">主判定は 0/6 (diff が当たらない)。修正内容そのものは 3/6 で正解 — 「直せるが diff を書けない」</div>
</body></html>`;
await new Promise((res) => writeFile('_lc2-shot1.html', table, res));
const browser = await chromium.launch();
{ const ctx = await browser.newContext({ viewport: { width: 2300, height: 1240 } }); const p = await ctx.newPage(); await p.goto(pathToFileURL(resolve('_lc2-shot1.html')).href); await p.waitForTimeout(300); await p.screenshot({ path: 'lc2-shot1.png' }); await ctx.close(); }
for (const [m, out] of [['32768','lc2-shot2.png'],['65536','lc2-shot3.png']]) {
  const ctx = await browser.newContext({ viewport: { width: 920, height: 496 }, deviceScaleFactor: 2.5 }); const p = await ctx.newPage();
  await p.goto(pathToFileURL(resolve(`results/kanban-${m}/kanban.html`)).href, { waitUntil: 'load' }); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(300);
  const add = async (t: string, pr: string, due?: string) => { await p.fill('#new-card-input', t); await p.selectOption('#new-card-priority', pr); if (due) await p.fill('#new-card-due', due); await p.click('#add-card-btn'); await p.waitForTimeout(120); };
  await add('検証レポートを書く', 'high', '2026-08-20'); await add('GPUの掃除', 'low'); await add('牛乳を買う', 'medium', '2026-09-01'); await add('台本の直し', 'high');
  await p.click('.column[data-status="todo"] .card .move-right'); await p.waitForTimeout(100); await p.click('.column[data-status="todo"] .card .move-right'); await p.waitForTimeout(100); await p.click('.column[data-status="doing"] .card .move-right'); await p.waitForTimeout(100); await p.click('.column[data-status="review"] .card .move-right'); await p.waitForTimeout(200);
  await p.screenshot({ path: out }); await ctx.close();
}
await browser.close(); console.log('DONE');
