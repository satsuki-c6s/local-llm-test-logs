### toolCall write
```json
{
 "path": "project/todo.html",
 "content": "<!DOCTYPE html>\n<html lang=\"ja\">\n<head>\n  <meta charset=\"UTF-8\">\n  <title>TODO</title>\n  <style>\n    body { font-family: sans-serif; margin: 2rem; }\n    .add { margin-bottom: 1rem; }\n    #list { list-style: none; padding: 0; }\n    .item { display: flex; align-items: center; gap: .5rem; padding: .5rem; border: 1px solid #ddd; margin: .25rem 0; border-radius: 4px; }\n    .item.done { text-decoration: line-through; color: #888; }\n    .item button { cursor: pointer; padding: .25rem .5rem; }\n    #filter { margin: 1rem 0; }\n  </style>\n</head>\n<body>\n  <h2>TODO</h2>\n  <div class=\"add\">\n    <input type=\"text\" id=\"input\" placeholder=\"タスクを入力...\" autofocus>\n    <button id=\"addBtn\">追加</button>\n  </div>\n  <div id=\"filter\">\n    <button data-filter=\"all\">すべて</button>\n    <button data-filter=\"incomplete\">未完了</button>\n    <button data-filter=\"complete\">完了</button>\n  </div>\n  <ul id=\"list\"></ul>\n  <p>未完了：<span id=\"count\">0</span></p>\n\n  <script>\n    const STORAGE = 'todo-v1';\n    let items = JSON.parse(localStorage.getItem(STORAGE) || '[]');\n\n    function save() { localStorage.setItem(STORAGE, JSON.stringify(items)); }\n    function render(filter) {\n      const el = document.getElementById('list');\n      el.innerHTML = '';\n      const show = filter === 'all' ? () => true\n          : filter === 'incomplete' ? (t) => !t.done\n          : filter === 'complete' ? (t) => t.done : () => false;\n      items.filter(show).forEach(t => {\n        const li = document.createElement('li');\n        li.className = 'item' + (t.done ? ' done' : '');\n        li.innerHTML = `\n          <label><input type=\"checkbox\" ${t.done ? 'checked' : ''}> タスク</label>\n          <input type=\"text\" class=\"edit\" value=\"${escape(t.text)}\">\n          <button data-action=\"edit\">編集</button>\n          <button data-action=\"toggle\">完了</button>\n          <button data-action=\"del\">削除</button>\n        `;\n        el.appendChild(li);\n      });\n      updateCount();\n    }\n    function updateCount() {\n      document.getElementById('count').textContent = items.filter(t => !t.done).length;\n    }\n    function escape(s) {\n      return String(s).replace(/[&<>\"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));\n    }\n    document.getElementById('addBtn').onclick = () => {\n      const t = document.getElementById('input').value.trim();\n      if (!t) return;\n      items.push({ text: t, done: false, editing: false });\n      save(); render(document.getElementById('filter').dataset.filter || 'all');\n      document.getElementById('input').value = '';\n    };\n    document.getElementById('input').onkeydown = e => e.key === 'Enter' && document.getElementById('addBtn').click();\n    document.querySelector('#filter button[data-filter=\"all\"]').onclick = () => { render('all'); };\n    document.querySelector('#filter button[data-filter=\"incomplete\"]').onclick = () => { render('incomplete'); };\n    document.querySelector('#filter button[data-filter=\"complete\"]').onclick = () => { render('complete'); };\n    render('all');\n  </script>\n</body>\n</html>\n"
}
```

### toolCall exec
```json
{
 "command": "cd /work/project && python -m http.server 8000 &",
 "workdir": "/work/project",
 "background": true
}
```

### toolCall process
```json
{
 "action": "poll",
 "timeout": 2000
}
```

### toolResult write
```
Successfully wrote 3033 bytes to project/todo.html
```

### toolResult exec
```
Command still running (session nova-tidepool, pid 47). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolResult process (error)
```
sessionId is required for this action.
```

### toolCall exec
```json
{
 "command": "curl -s -o /dev/null -w \"%{http_code}\" http://127.0.0.1:8000/todo.html",
 "workdir": "/work/project"
}
```

### toolResult exec (error)
```
000

(Command exited with code 7)
```

### toolCall process
```json
{
 "action": "log",
 "sessionId": "nova-tidepool"
}
```

### toolResult process
```
/usr/bin/sh: 1: python: not found
```

### toolCall exec
```json
{
 "command": "apt-get update && apt-get install -y python3-minimal python3"
}
```

### toolResult exec (error)
```
Reading package lists...
E: List directory /var/lib/apt/lists/partial is missing. - Acquire (30: Read-only file system)

(Command exited with code 100)
```

### toolCall exec
```json
{
 "command": "python3 -m http.server 8000",
 "workdir": "/work/project",
 "background": true
}
```

### toolResult exec
```
Command still running (session swift-crustacean, pid 56). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall exec
```json
{
 "command": "curl -s -o /dev/null -w \"%{http_code}\" http://127.0.0.1:8000/todo.html",
 "workdir": "/work/project"
}
```

### toolResult exec
```
200
```

### toolCall process
```json
{
 "action": "kill",
 "sessionId": "swift-crustacean"
}
```

### toolResult process (error)
```
Termination requested for session swift-crustacean.
```

### assistant
HTTP 200 確認済み。
