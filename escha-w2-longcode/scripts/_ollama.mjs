// Ollama /api/chat (stream) で content / thinking / done_reason / usage を組み立てる
export async function chatOllama(prompt, numPredict) {
  const r = await fetch('http://127.0.0.1:11434/api/chat', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ model: 'qwen3.8:27b-q4_K_M', messages: [{ role: 'user', content: prompt }], stream: true, options: { temperature: 0.2, top_p: 0.9, seed: 42, num_predict: numPredict, num_ctx: 131072 } }) });
  if (!r.ok) return { ok: false, status: r.status, text: await r.text() };
  let content = '', reasoning = '', finish = null, usage = null, buf = '';
  const reader = r.body.getReader(); const dec = new TextDecoder();
  for (;;) {
    const { done, value } = await reader.read(); if (done) break;
    buf += dec.decode(value, { stream: true });
    const lines = buf.split('\n'); buf = lines.pop() ?? '';
    for (const line of lines) {
      if (!line.trim()) continue;
      try { const j = JSON.parse(line); if (j.message?.content) content += j.message.content; if (j.message?.thinking) reasoning += j.message.thinking; if (j.done) { finish = j.done_reason === 'length' ? 'length' : 'stop'; usage = { prompt_tokens: j.prompt_eval_count, completion_tokens: j.eval_count }; } } catch {}
    }
  }
  return { ok: true, status: 200, content, reasoning, finish, usage };
}
