// 抽出器の修正: 「diff らしいブロック (--- a/ か @@ か diff --git を含む)」を優先して再抽出し、git apply + mocha をやり直す。
//   node _a-rejudge.mjs <results dir>
import { readFileSync, writeFileSync, readdirSync } from 'node:fs';
import { execSync } from 'node:child_process';
const DIR = process.argv[2] ?? 'results'; const REPO = 'js-yaml4';
const run = (cmd, opts = {}) => { try { return execSync(cmd, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], ...opts }); } catch (e) { return (e.stdout ?? '') + (e.stderr ?? ''); } };
const norm = (l) => l.slice(1).trim();
for (const d of readdirSync(DIR).filter((x) => /^(60k|120k)-V/.test(x))) {
  const v = d.split('-')[1];
  const md = readFileSync(`${DIR}/${d}/response.md`, 'utf8');
  const content = md.split('\n## content\n')[1] ?? '';
  const blocks = [...content.matchAll(/```[a-z]*\n([\s\S]*?)```/g)].map((m) => m[1]);
  const isDiff = (b) => /^(--- a\/|\+\+\+ b\/|@@ |diff --git)/m.test(b);
  let diffText = blocks.filter(isDiff).pop() ?? (isDiff(content) ? content : '');
  // パス正規化: a/js-yaml4/lib/... のようにリポジトリ名が余計に付いていたら落とす (副次記録に残す)
  const pathFixed = /a\/js-yaml4\//.test(diffText);
  if (diffText && !diffText.endsWith('\n')) diffText += '\n';
  writeFileSync(`${DIR}/${d}/model.diff`, diffText);
  const strip = diffText.replace(/([ab])\/js-yaml4\//g, '$1/');
  writeFileSync(`${DIR}/${d}/model.pathfixed.diff`, strip);
  run(`git -C ${REPO} checkout -q -- lib`); run(`git -C ${REPO} apply ../bugs/${v}.patch`);
  let applied = false, applyErr = '', mocha = '';
  if (diffText.trim()) { applyErr = run(`git -C ${REPO} apply --whitespace=nowarn ../${DIR}/${d}/model.diff`); applied = !/error|fatal|cannot/i.test(applyErr) && run(`git -C ${REPO} diff --name-only`).trim().split('\n').length > 1; if (applied) mocha = run('npx mocha', { cwd: REPO }); }
  const passing = Number(mocha.match(/(\d+) passing/)?.[1] ?? 0), failing = Number(mocha.match(/(\d+) failing/)?.[1] ?? -1);
  const inj = readFileSync(`bugs/${v}.patch`, 'utf8').split('\n');
  const injPlus = inj.filter((l) => l.startsWith('+') && !l.startsWith('+++')).map(norm), injMinus = inj.filter((l) => l.startsWith('-') && !l.startsWith('---')).map(norm);
  const mdl = diffText.split('\n'); const mPlus = mdl.filter((l) => l.startsWith('+') && !l.startsWith('+++')).map(norm), mMinus = mdl.filter((l) => l.startsWith('-') && !l.startsWith('---')).map(norm);
  const contentMatch = !!diffText.trim() && injPlus.every((l) => mMinus.includes(l)) && injMinus.every((l) => mPlus.includes(l));
  const rp = `${DIR}/${d}/result.json`; const rec = JSON.parse(readFileSync(rp, 'utf8'));
  const testsOk = applied && failing === 2 && passing === 282;
  rec.verdict = !diffText.trim() ? (rec.finish === 'length' ? '×(思考切れ・本文なし)' : '×(diffなし)') : !applied ? '×(apply失敗)' : !testsOk ? '△(テスト不通過)' : '◎';
  rec.applied = applied; rec.applyErr = applyErr.slice(0, 200); rec.passing = passing; rec.failing = failing; rec.contentMatch = contentMatch; rec.pathHadRepoPrefix = pathFixed; rec.rejudgedAt = new Date().toISOString();
  writeFileSync(rp, JSON.stringify(rec, null, 2));
  run(`git -C ${REPO} checkout -q -- lib`);
  console.log(`${DIR}/${d}\t${rec.verdict}\tcontentMatch=${contentMatch}\tfinish=${rec.finish}\t${applyErr.trim().split('\n')[0] ?? ''}`);
}
