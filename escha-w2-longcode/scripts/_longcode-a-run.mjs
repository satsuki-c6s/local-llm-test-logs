/**
 * A. 長い入力: バグ入り js-yaml + 無関係ライブラリを丸ごと渡して修正 diff を出させ、git apply + mocha で判定 (PREREG-escha-w2-longcode.md)。
 *   node _longcode-a-run.mjs <V1|V2|V3> <60k|120k>
 */
import { readFileSync, writeFileSync, mkdirSync, readdirSync, statSync } from 'node:fs';
import { execSync } from 'node:child_process';
import { join } from 'node:path';
import { chatStream } from './_sse.mjs';
const [variant, set, outRoot = 'results', maxArg = '8192'] = process.argv.slice(2);
const MAX_TOKENS = Number(maxArg);
const REPO = 'js-yaml4';
const run = (cmd, opts = {}) => { try { return execSync(cmd, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], ...opts }); } catch (e) { return (e.stdout ?? '') + (e.stderr ?? ''); } };
// 1. バグを仕込む
run(`git -C ${REPO} checkout -q -- lib`);
run(`git -C ${REPO} apply ../bugs/${variant}.patch`);
const failText = readFileSync(`bugs/${variant}.fail.txt`, 'utf8');
// 2. 連結ソース (js-yaml lib は連結順固定、無関係ライブラリは前後に置く)
const walk = (d) => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? walk(p) : [p]; });
const libFiles = walk(`${REPO}/lib`).filter((f) => f.endsWith('.js')).sort();
const block = (name, text) => `// ===== FILE: ${name} =====\n${text}\n`;
const distract = set === '60k' ? [['vendor/underscore.js', 'underscore.js'], ['vendor/mustache.js', 'mustache.js']] : [['vendor/moment.js', 'moment.js'], ['vendor/marked.umd.js', 'marked.umd.js'], ['vendor/mustache.js', 'mustache.js']];
const parts = [];
// 60k: js-yaml を真ん中に (前 underscore / 後 mustache)。120k: 前 moment / 後 marked+mustache
const [pre, ...post] = distract;
parts.push(block(pre[0], readFileSync(pre[1], 'utf8')));
for (const f of libFiles) parts.push(block(f.replace(`${REPO}/`, '').split(String.fromCharCode(92)).join('/'), readFileSync(f, 'utf8')));
for (const [n, f] of post) parts.push(block(n, readFileSync(f, 'utf8')));
const source = parts.join('\n');
const prompt = `以下は、あるリポジトリのソースコード全文です (複数のライブラリを同梱しています。各ファイルは「// ===== FILE: パス =====」で始まります)。\n\n` +
  `このリポジトリで mocha を実行すると、次のテストが失敗します:\n\n\`\`\`\n${failText}\n\`\`\`\n\n` +
  `失敗の原因となっているバグをソースコードから特定し、修正してください。修正は lib/ 配下のファイルに対する unified diff (git apply で当てられる形式、パスは a/lib/... b/lib/...) を、1 つのコードブロックで出力してください。テストファイルは変更しないでください。\n\n` +
  `=== ソースコード ===\n\n${source}`;
const t0 = Date.now();
const res = await chatStream({ model: 'escha-qwen38-27b-w2', messages: [{ role: 'user', content: prompt }], temperature: 0.2, top_p: 0.9, seed: 42, max_tokens: MAX_TOKENS });
const wallSec = (Date.now() - t0) / 1000;
if (!res.ok) { console.log('HTTP', res.status, res.text.slice(0, 300)); process.exit(1); }
const j = { usage: res.usage, choices: [{ finish_reason: res.finish }] };
const content = res.content; const reasoning = res.reasoning;
// 3. diff 抽出 → 適用 → mocha
const m = content.match(/```(?:diff|patch)?\n([\s\S]*?)```/);
let diffText = m ? m[1] : (content.includes('diff --git') || content.startsWith('---') ? content : '');
if (diffText && !diffText.endsWith('\n')) diffText += '\n';
const outDir = `${outRoot}/${set}-${variant}`;
mkdirSync(outDir, { recursive: true });
writeFileSync(`${outDir}/model.diff`, diffText);
let applied = false, mocha = '', applyErr = '';
if (diffText.trim()) {
  applyErr = run(`git -C ${REPO} apply --whitespace=nowarn ../${outDir}/model.diff`);
  applied = !/error|fatal|cannot/i.test(applyErr) && run(`git -C ${REPO} diff --stat`).length > 0;
  if (applied) mocha = run('npx mocha', { cwd: REPO });
}
const passing = Number(mocha.match(/(\d+) passing/)?.[1] ?? 0);
const failing = Number(mocha.match(/(\d+) failing/)?.[1] ?? -1);
const changed = applied ? run(`git -C ${REPO} diff --name-only`).trim().split('\n') : [];
const injected = readFileSync(`bugs/${variant}.patch`, 'utf8').match(/\+\+\+ b\/(\S+)/)?.[1];
const testsOk = applied && failing === 2 && passing === 282; // ベースライン 2 件だけ残る
const verdict = !diffText.trim() ? '×(diffなし)' : !applied ? '×(apply失敗)' : !testsOk ? '△(テスト不通過)' : changed.length === 1 && changed[0] === injected ? '◎' : '○(別箇所)';
const rec = { variant, set, injectedFile: injected, promptTokens: j.usage?.prompt_tokens, completionTokens: j.usage?.completion_tokens, reasoningTokens: j.usage?.completion_tokens_details?.reasoning_tokens ?? null, finish: j.choices[0].finish_reason, wallSec: Math.round(wallSec * 10) / 10, applied, applyErr: applyErr.slice(0, 300), passing, failing, changedFiles: changed, verdict, ranAt: new Date().toISOString() };
writeFileSync(`${outDir}/result.json`, JSON.stringify(rec, null, 2));
writeFileSync(`${outDir}/response.md`, `# ${set} ${variant}\n\n## reasoning (${reasoning.length}字)\n\n${reasoning}\n\n## content\n\n${content}\n`);
run(`git -C ${REPO} checkout -q -- lib`);
console.log(JSON.stringify(rec));
