// 各ファイルのトークン数をサーバーで実測 (max_tokens 1)
import { readFileSync } from 'node:fs';
for (const f of process.argv.slice(2)) {
  const text = readFileSync(f, 'utf8');
  const r = await fetch('http://127.0.0.1:30000/v1/chat/completions', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ model: 'escha-qwen38-27b-w2', messages: [{ role: 'user', content: text }], max_tokens: 1, chat_template_kwargs: { enable_thinking: false } }) });
  const j = await r.json();
  console.log(f, text.length, 'chars ->', j.usage?.prompt_tokens ?? JSON.stringify(j).slice(0, 120), 'tok');
}
