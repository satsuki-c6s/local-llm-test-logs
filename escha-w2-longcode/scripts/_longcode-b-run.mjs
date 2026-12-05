/** B. 長い出力: カンバン20要件を一発生成。node _longcode-b-run.mjs <maxTokens> */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { chatStream } from './_sse.mjs';
const MAX = Number(process.argv[2]);
const prompt = readFileSync('kanban-prompt.txt', 'utf8');
const t0 = Date.now();
const res = await chatStream({ model: 'escha-qwen38-27b-w2', messages: [{ role: 'user', content: prompt }], temperature: 0.2, top_p: 0.9, seed: 42, max_tokens: MAX });
const wallSec = (Date.now() - t0) / 1000;
if (!res.ok) { console.log('HTTP', res.status, res.text.slice(0, 300)); process.exit(1); }
const j = { usage: res.usage, choices: [{ finish_reason: res.finish }] };
const content = res.content; const reasoning = res.reasoning;
const blocks = [...content.matchAll(/```(?:html)?\n([\s\S]*?)```/g)].map((m) => m[1]);
const htmlBlocks = blocks.filter((b) => /<html|<!doctype/i.test(b));
const html = (htmlBlocks.length ? htmlBlocks[htmlBlocks.length - 1] : blocks[blocks.length - 1] ?? '').trim();
const lines = html ? html.split('\n') : [];
// 連続5行以上の完全重複 (2bit 由来の繰り返し検出)
let repeat = 0; for (let i = 5; i < lines.length; i++) { if (lines[i] && lines[i] === lines[i-1] && lines[i-1] === lines[i-2] && lines[i-2] === lines[i-3] && lines[i-3] === lines[i-4]) { repeat++; } }
const out = `results/kanban-${MAX}`; mkdirSync(out, { recursive: true });
if (html) writeFileSync(`${out}/kanban.html`, html);
writeFileSync(`${out}/response.md`, `# max_tokens ${MAX}\n\n## reasoning (${reasoning.length}字)\n\n${reasoning}\n\n## content\n\n${content}\n`);
const rec = { maxTokens: MAX, finish: j.choices[0].finish_reason, completionTokens: j.usage?.completion_tokens, reasoningTokens: j.usage?.completion_tokens_details?.reasoning_tokens ?? null, reasoningChars: reasoning.length, contentChars: content.length, htmlExtracted: !!html, htmlClosed: /<\/html>\s*$/i.test(html), htmlLines: lines.length, repeatedLineRuns: repeat, wallSec: Math.round(wallSec * 10) / 10, tokPerSec: j.usage?.completion_tokens ? Math.round(j.usage.completion_tokens / wallSec * 10) / 10 : null, ranAt: new Date().toISOString() };
writeFileSync(`${out}/result.json`, JSON.stringify(rec, null, 2));
console.log(JSON.stringify(rec));
