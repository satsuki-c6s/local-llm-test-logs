// 副次記録: モデル diff の -/+ 行が仕込みパッチの逆変更 (仕込みの + 行を -、- 行を +) を含むか
import { readFileSync, readdirSync, existsSync, writeFileSync } from 'node:fs';
const norm = (l) => l.slice(1).trim();
for (const d of readdirSync(process.argv[2] ?? 'results').filter((x) => /^(60k|120k)-V/.test(x))) {
  const v = d.split('-')[1];
  const inj = readFileSync(`bugs/${v}.patch`, 'utf8').split('\n');
  const injPlus = inj.filter((l) => l.startsWith('+') && !l.startsWith('+++')).map(norm);
  const injMinus = inj.filter((l) => l.startsWith('-') && !l.startsWith('---')).map(norm);
  const p = `${process.argv[2] ?? 'results'}/${d}/model.diff`;
  const md = existsSync(p) ? readFileSync(p, 'utf8').split('\n') : [];
  const mPlus = md.filter((l) => l.startsWith('+') && !l.startsWith('+++')).map(norm);
  const mMinus = md.filter((l) => l.startsWith('-') && !l.startsWith('---')).map(norm);
  const contentMatch = injPlus.every((l) => mMinus.includes(l)) && injMinus.every((l) => mPlus.includes(l));
  const rp = `${process.argv[2] ?? 'results'}/${d}/result.json`; const rec = JSON.parse(readFileSync(rp, 'utf8')); rec.contentMatch = contentMatch; writeFileSync(rp, JSON.stringify(rec, null, 2));
  console.log(d, rec.verdict, 'contentMatch=', contentMatch, 'finish=', rec.finish, 'wall=', rec.wallSec);
}
