### toolCall write
```json
{
 "path": "/work/project/todo.html",
 "content": "<!DOCTYPE html>\n<html lang=\"ja\">\n<head>\n<meta charset=\"UTF-8\">\n<title>ToDo</title>\n<style>\n  body { font-family: sans-serif; max-width: 500px; margin: auto; padding: 1em; }\n  input { width: 100%; box-sizing: border-box; margin-bottom: 0.5em; }\n  button { margin-bottom: 0.5em; }\n  #list { list-style: none; padding: 0; }\n  .item { display: flex; align-items: center; gap: 0.5em; margin: 0.5em 0; padding: 0.25em; border-radius: 4px; }\n  .item.done { text-decoration: line-through; opacity: 0.6; }\n  .item input[type=\"checkbox\"] { margin: 0; }\n  .item-content { flex: 1; min-width: 0; }\n  .item-content.editing { display: none; }\n  .item.editing .item-edit { display: block; }\n  .item-edit { display: none; }\n  #filter { margin-bottom: 0.5em; }\n</style>\n</head>\n<body>\n<h1>ToDo</h1>\n<div id=\"filter\">\n  <button onclick=\"filter(0)\">すべて</button>\n  <button onclick=\"filter(1)\">未完了</button>\n  <button onclick=\"filter(2)\">完了</button>\n</div>\n<input id=\"input\" placeholder=\"タスクを入力してください\">\n<button onclick=\"add()\">追加</button>\n<ul id=\"list\"></ul>\n<p>未完了：<span id=\"todo\">0</span></p>\n<script>\n  let items = [], filter = 0;\n  function save() { localStorage.setItem(\"todo\", JSON.stringify(items)); update(); }\n  function load() { items = JSON.parse(localStorage.getItem(\"todo\")||\"[]\"); update(); }\n  function update() {\n    const ul = document.getElementById(\"list\"); ul.innerHTML = \"\";\n    const todo = items.filter(i=>!i.done).length; document.getElementById(\"todo\").textContent = todo;\n    items.slice().reverse().forEach(i => {\n      const li = document.createElement(\"li\"); li.className = \"item\"+(i.done?\" done\":\"\");\n      li.innerHTML = `<input type=\"checkbox\"${i.done?\" checked\":\"\"} onchange=\"toggle(this)\">\n        <div class=\"item-content\">\n          <span class=\"item-text\">${escape(i.text)}</span>\n          <input class=\"item-edit\" type=\"text\" value=\"${escape(i.text)}\" onblur=\"edit(this)\">\n        </div>\n        <div class=\"item-edit\"><input type=\"text\" class=\"item-edit\" value=\"\" onblur=\"edit(this)\"></div>\n        <button class=\"delete\" onclick=\"delete(this)\">削除</button>`;\n      ul.appendChild(li);\n    });\n  }\n  function escape(s) { const e = document.createElement(\"textarea\"); e.value = s; return e.value; }\n  function add() { const i = document.getElementById(\"input\"); if(!i.value.trim()) return;\n    items.push({ text: i.value.trim(), done: false }); i.value = \"\"; save();\n  }\n  function toggle(c) { const i = items[items.length-1-c.dataset.id]; if(!i) return; i.done = !i.done; save(); }\n  function edit(e) {\n    const li = e.closest(\".item\"); const id = li.dataset.id; const t = e.value.trim();\n    if(!t) { items[id].text = \"\"; save(); return; }\n    const ti = items[id]; ti.text = t; save();\n    li.querySelector(\".item-text\").textContent = t; li.querySelector(\".item-edit\").value = \"\";\n    li.querySelector(\".item-edit\").style.display = \"none\"; li.querySelector(\".item-text\").style.display = \"block\";\n    li.classList.remove(\"editing\");\n  }\n  function delete(b) { const li = b.closest(\".item\"); const id = li.dataset.id; items.splice(id,1); save(); }\n  function filter(f) { filter = f; update(); }\n  load();\n</script>\n</body>\n</html>"
}
```

### toolResult write
```
Successfully wrote 3148 bytes to /work/project/todo.html
```

### toolCall exec
```json
{
 "command": "which python3"
}
```

### toolResult exec
```
/usr/bin/python3
```

### toolCall exec
```json
{
 "command": "python3 -m http.server 8000 --directory /work/project &",
 "background": true
}
```

### toolResult exec
```
Command still running (session lucky-meadow, pid 49). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall exec
```json
{
 "command": "sleep 1 && curl -sI http://localhost:8000/todo.html | head -1",
 "timeout": 10
}
```

### toolResult exec
```
HTTP/1.0 200 OK
```

### toolCall process
```json
{
 "action": "kill",
 "sessionId": "lucky-meadow"
}
```

### toolResult process (error)
```
Termination requested for session lucky-meadow.
```

### assistant
ファイル作成、HTTP 200 確認、サーバー停止を完了。
