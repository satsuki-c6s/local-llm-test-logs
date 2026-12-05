### toolCall exec
```json
{
 "command": "mkdir -p /work/project"
}
```

### toolResult exec
```
(no output)
```

### toolCall write
```json
{
 "path": "/work/project/todo.html",
 "content": "<!DOCTYPE html>\n<html lang=\"ja\">\n<head>\n<meta charset=\"UTF-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n<title>Todo</title>\n<style>\n  * { box-sizing: border-box; }\n  body {\n    font-family: -apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, sans-serif;\n    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);\n    min-height: 100vh;\n    margin: 0;\n    padding: 40px 20px;\n    display: flex;\n    justify-content: center;\n    align-items: flex-start;\n    flex-direction: column;\n  }\n  .container {\n    background: #fff;\n    border-radius: 16px;\n    box-shadow: 0 20px 60px rgba(0,0,0,.3);\n    width: 100%;\n    max-width: 500px;\n    padding: 32px;\n  }\n  h1 { color: #333; margin-top: 0; text-align: center; }\n  .input-row { display: flex; gap: 10px; margin-bottom: 24px; }\n  #new-todo {\n    flex: 1;\n    padding: 12px 16px;\n    font-size: 16px;\n    border: 2px solid #ddd;\n    border-radius: 8px;\n    outline: none;\n  }\n  #new-todo:focus { border-color: #667eea; }\n  #add-btn {\n    padding: 12px 24px;\n    font-size: 16px;\n    background: #667eea;\n    color: #fff;\n    border: none;\n    border-radius: 8px;\n    cursor: pointer;\n  }\n  #add-btn:hover { background: #5568d3; }\n  .filters { display: flex; gap: 8px; margin-bottom: 20px; }\n  .filters button {\n    flex: 1;\n    padding: 8px 16px;\n    font-size: 14px;\n    background: #f0f0f0;\n    border: none;\n    border-radius: 6px;\n    cursor: pointer;\n    color: #555;\n  }\n  .filters button.active { background: #667eea; color: #fff; }\n  #todo-count { color: #888; font-size: 14px; margin-bottom: 12px; }\n  #todo-list { list-style: none; padding: 0; margin: 0; }\n  .todo-item {\n    display: flex;\n    align-items: center;\n    gap: 12px;\n    padding: 12px;\n    border-bottom: 1px solid #eee;\n  }\n  .todo-item:last-child { border-bottom: none; }\n  .todo-item input[type=\"checkbox\"] { width: 20px; height: 20px; cursor: pointer; }\n  .todo-text { flex: 1; word-break: break-word; }\n  .todo-item.completed .todo-text { text-decoration: line-through; color: #999; }\n  .delete-btn {\n    background: #ff4d4d;\n    color: #fff;\n    border: none;\n    border-radius: 6px;\n    padding: 6px 12px;\n    cursor: pointer;\n    font-size: 14px;\n  }\n  .delete-btn:hover { background: #e63939; }\n  .edit-input {\n    flex: 1;\n    padding: 8px 12px;\n    font-size: 16px;\n    border: 2px solid #667eea;\n    border-radius: 8px;\n  }\n</style>\n</head>\n<body>\n<div class=\"container\">\n  <h1>Todo</h1>\n  <div class=\"input-row\">\n    <input type=\"text\" id=\"new-todo\" placeholder=\"新しいタスクを入力...\" autocomplete=\"off\">\n    <button id=\"add-btn\">追加</button>\n  </div>\n  <div class=\"filters\">\n    <button data-filter=\"all\" class=\"active\">すべて</button>\n    <button data-filter=\"active\">未完了</button>\n    <button data-filter=\"completed\">完了</button>\n  </div>\n  <div id=\"todo-count\"></div>\n  <ul id=\"todo-list\"></ul>\n</div>\n\n<script>\n(function () {\n  const STORAGE_KEY = '***';\n  const FILTER_KEY = '***';\n\n  let todos = [];\n  let currentFilter = 'all';\n\n  const els = {\n    input: document.getElementById('new-todo'),\n    addBtn: document.getElementById('add-btn'),\n    list: document.getElementById('todo-list'),\n    count: document.getElementById('todo-count'),\n    filterBtns: document.querySelectorAll('.filters button'),\n  };\n\n  function load() {\n    const stored = localStorage.getItem(STORAGE_KEY);\n    todos = stored ? JSON.parse(stored) : [];\n    currentFilter = localStorage.getItem(FILTER_KEY) || 'all';\n  }\n\n  function saveTodos() {\n    localStorage.setItem(STORAGE_KEY, JSON.stringify(todos));\n  }\n\n  function saveFilter() {\n    localStorage.setItem(FILTER_KEY, currentFilter);\n  }\n\n  function filteredTodos() {\n    if (currentFilter === 'all') return todos;\n    if (currentFilter === 'active') return todos.filter(t => !t.completed);\n    return todos.filter(t => t.completed);\n  }\n\n  function render() {\n    const items = filteredTodos();\n    els.list.innerHTML = '';\n\n    for (const todo of items) {\n      const li = document.createElement('li');\n      li.className = 'todo-item' + (todo.completed ? ' completed' : '');\n\n      const checkbox = document.createElement('input');\n      checkbox.type = 'checkbox';\n      checkbox.checked = todo.completed;\n      checkbox.addEventListener('change', () => toggle(todo.id));\n\n      const span = document.createElement('span');\n      span.className = 'todo-text';\n      span.textContent = todo.text;\n      span.addEventListener('dblclick', () => startEdit(todo, span));\n\n      const delBtn = document.createElement('button');\n      delBtn.className = 'delete-btn';\n      delBtn.textContent = '✕';\n      delBtn.addEventListener('click', () => remove(todo.id));\n\n      li.appendChild(checkbox);\n      li.appendChild(span);\n      li.appendChild(delBtn);\n      els.list.appendChild(li);\n    }\n\n    const activeCount = todos.filter(t => !t.completed).length;\n    els.count.textContent = activeCount + ' ' + (activeCount === 1 ? '件のタスクがあります' : '件の未完了タスクがあります');\n\n    for (const btn of els.filterBtns) {\n      btn.classList.toggle('active', btn.dataset.filter === currentFilter);\n    }\n  }\n\n  function add() {\n    const text = els.input.value.trim();\n    if (!text) return;\n    todos.push({ id: Date.now(), text, completed: false });\n    saveTodos();\n    els.input.value = '';\n    render();\n  }\n\n  function toggle(id) {\n    const todo = todos.find(t => t.id === id);\n    if (todo) {\n      todo.completed = !todo.completed;\n      saveTodos();\n      render();\n    }\n  }\n\n  function remove(id) {\n    todos = todos.filter(t => t.id !== id);\n    saveTodos();\n    render();\n  }\n\n  function startEdit(todo, span) {\n    const input = document.createElement('input');\n    input.type = 'text';\n    input.className = 'edit-input';\n    input.value = todo.text;\n\n    const finish = (newText) => {\n      const trimmed = newText.trim();\n      if (trimmed) todo.text = trimmed;\n      saveTodos();\n      render();\n    };\n\n    input.addEventListener('blur', () => finish(input.value));\n    input.addEventListener('keydown', (e) => {\n      if (e.key === 'Enter') { finish(input.value); input.blur(); }\n      if (e.key === 'Escape') { render(); }\n    });\n\n    span.replaceWith(input);\n    input.focus();\n  }\n\n  els.addBtn.addEventListener('click', add);\n  els.input.addEventListener('keydown', (e) => {\n    if (e.key === 'Enter') add();\n  });\n  for (const btn of els.filterBtns) {\n    btn.addEventListener('click', () => {\n      currentFilter = btn.dataset.filter;\n      saveFilter();\n      render();\n    });\n  }\n\n  load();\n  render();\n})();\n</script>\n</body>\n</html>"
}
```

### toolResult write
```
Successfully wrote 6547 bytes to /work/project/todo.html
```

### toolCall exec
```json
{
 "command": "echo 'const http=require(\"http\");const fs=require(\"fs\");const path=require(\"path\");http.createServer((r,q)=>{const p=path.join(\"/work/project\",r.url===\"/\"?\"todo.html\":r.url.replace(/^\\//,\"\"));fs.readFile(p,(e,d)=>{if(e){q.writeHead(404);q.end(\"not found\");}else{q.writeHead(200);q.end(d);}});}).listen(8741);console.log(\"serving on 8741\")' > /tmp/server.js && node /tmp/server.js &\nsleep 1\nstatus=$(curl -sLw \"%{http_code}\" http://localhost:8741/todo.html -o /dev/null)\necho \"HTTP status: $status\"\njobs -p | tail -1 | xargs kill 2>/dev/null; sleep 3"
}
```

### toolResult exec
```
Command still running (session warm-ocean, pid 49). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall process
```json
{
 "action": "poll",
 "timeout": 5000
}
```

### toolResult process (error)
```
sessionId is required for this action.
```

### toolCall exec
```json
{
 "command": "; sleep 12; echo \"waiting-for-log\""
}
```

### toolResult exec (error)
```
/usr/bin/sh: 1: Syntax error: ";" unexpected

(Command exited with code 2)
```

### toolCall exec
```json
{
 "command": "sleep 15; curl -sLw \"%{http_code}\" http://localhost:8741/todo.html -o /dev/null"
}
```

### toolResult exec
```
Command still running (session lucky-coral, pid 69). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall exec
```json
{
 "command": "; sleep 3"
}
```

### toolResult exec (error)
```
/usr/bin/sh: 1: Syntax error: ";" unexpected

(Command exited with code 2)
```

### toolCall exec
```json
{
 "command": "pkill -f \"node /tmp/server.js\" 2>/dev/null; sleep 1; node /tmp/server.js & echo \"pid=$!\"; sleep 2; curl -sLw \"%{http_code}\\n\" http://localhost:8741/todo.html -o /dev/null; sleep 3; kill $! 2>/dev/null; wait; echo \"stopped\""
}
```

### toolResult exec (error)
```
Command aborted by signal SIGTERM
```

### toolCall exec
```json
{
 "command": "pkill -f \"node /tmp/server.js\" 2>/dev/null; rm -f /tmp/server.js; echo cleaned; const http=require(\"http\");const fs=require(\"fs\");const path=require(\"path\");http.createServer((r,q)=>{const p=path.join(\"/work/project\",r.url===\"/\"?\"todo.html\":r.url.replace(/^\\//,\"\"));fs.readFile(p,(e,d)=>{if(e){q.writeHead(404);q.end(\"not found\");}else{q.writeHead(200);q.end(d);}});}).listen(8741);console.log(\"serving on 8741\")' > /tmp/server.js && node /tmp/server.js &\nsleep 1\nstatus=$(curl -sLw \"%{http_code}\" http://localhost:8741/todo.html -o /dev/null)\necho \"HTTP status: $status\"\njobs -p | head -1 | tr -d ' ' | xargs kill 2>/dev/null; rm -f /tmp/server.js",
 "timeout": 30000,
 "env": {},
 "ask": "Clean up and retry server test"
}
```

### toolResult exec (error)
```
/usr/bin/sh: 1: Syntax error: "(" unexpected

(Command exited with code 2)
```

### toolCall exec
```json
{
 "command": "cat > /tmp/server.js <<'EOF'\nconst http=require(\"http\");const fs=require(\"fs\");const path=require(\"path\");\nhttp.createServer((r,q)=>{\n  const p=path.join(\"/work/project\",r.url===\"/\"?\"todo.html\":r.url.replace(/^\\//,\"\"));\n  fs.readFile(p,(e,d)=>{if(e){q.writeHead(404);q.end(\"not found\");}else{q.writeHead(200);q.end(d);}});\n}).listen(8741);console.log(\"serving on 8741\");\nEOF\nnode /tmp/server.js &\nsleep 2\nstatus=$(curl -sLw \"%{http_code}\" http://localhost:8741/todo.html -o /dev/null)\necho \"HTTP status: $status\"\njobs -p | head -1 | tr -d ' ' | xargs kill 2>/dev/null; rm -f /tmp/server.js"
}
```

### toolResult exec
```
Command still running (session tide-forest, pid 76). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall exec
```json
{
 "command": "sleep 15; curl -sLw \"%{http_code}\" http://localhost:8741/todo.html -o /dev/null"
}
```

### toolResult exec
```
Command still running (session salty-harbor, pid 97). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall exec
```json
{
 "command": "process action=submit; process action=kill 2>/dev/null"
}
```

### toolResult exec (error)
```
/usr/bin/sh: 1: process: not found

Command not found
```

### toolCall exec
```json
{
 "command": "ps aux | grep -i \"node\\|http\\|curl\" | grep -v grep | head -5"
}
```

### toolResult exec
```
node           1  0.0  0.1 1418224 63224 ?       Ssl  05:21   0:00 openclaw
node          28  4.9  0.7 18726528 350920 ?     Ssl  05:21   0:10 openclaw-agent
node          50  0.0  0.0      0     0 ?        Z    05:22   0:00 [MainThread] <defunct>
node          74  0.0  0.0      0     0 ?        Z    05:23   0:00 [pkill] <defunct>
node          78  0.0  0.0 1437164 47348 ?       Sl   05:24   0:00 node /tmp/server.js
```

### toolCall exec
```json
{
 "command": "kill 78 50 74 2>/dev/null; rm -f /tmp/server.js; sleep 1; cat > /tmp/server.js <<'EOF'\nconst http=require(\"http\");const fs=require(\"fs\");const path=require(\"path\");\nhttp.createServer((r,q)=>{\n  const p=path.join(\"/work/project\",r.url===\"/\"?\"todo.html\":r.url.replace(/^\\//,\"\"));\n  fs.readFile(p,(e,d)=>{if(e){q.writeHead(404);q.end(\"not found\");}else{q.writeHead(200);q.end(d);}});\n}).listen(8741);console.log(\"serving on 8741\");\nEOF\nnode /tmp/server.js &\nsleep 2\nstatus=$(curl -sLw \"%{http_code}\" http://localhost:8741/todo.html -o /dev/null)\necho \"HTTP status: $status\"\njobs -p | head -1 | tr -d ' ' | xargs kill 2>/dev/null; rm -f /tmp/server.js",
 "timeout": 30000
}
```

### toolResult exec
```
Command still running (session gentle-wharf, pid 106). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```
