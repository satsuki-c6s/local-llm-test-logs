// SSE でチャットを受け、content / reasoning_content / finish_reason / usage を組み立てる (ヘッダタイムアウト回避)
export async function chatStream(body) {
  const r = await fetch('http://127.0.0.1:30000/v1/chat/completions', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ ...body, stream: true, stream_options: { include_usage: true } }) });
  if (!r.ok) return { ok: false, status: r.status, text: await r.text() };
  let content = '', reasoning = '', finish = null, usage = null, buf = '';
  const reader = r.body.getReader(); const dec = new TextDecoder();
  for (;;) {
    const { done, value } = await reader.read(); if (done) break;
    buf += dec.decode(value, { stream: true });
    const lines = buf.split('\n'); buf = lines.pop() ?? '';
    for (const line of lines) {
      const t = line.trim(); if (!t.startsWith('data:')) continue; const p = t.slice(5).trim(); if (p === '[DONE]') continue;
      try { const j = JSON.parse(p); const ch = j.choices?.[0]; if (ch?.delta?.content) content += ch.delta.content; if (ch?.delta?.reasoning_content) reasoning += ch.delta.reasoning_content; if (ch?.finish_reason) finish = ch.finish_reason; if (j.usage) usage = j.usage; } catch {}
    }
  }
  return { ok: true, status: 200, content, reasoning, finish, usage };
}
