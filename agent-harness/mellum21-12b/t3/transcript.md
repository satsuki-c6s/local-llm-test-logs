### toolCall read
```json
{
 "path": "IDENTITY.md"
}
```

### toolResult read
```
# IDENTITY.md - Who Am I?

_Fill this in during your first conversation. Make it yours._

- **Name:**
  _(pick something you like)_
- **Creature:**
  _(AI? robot? familiar? ghost in the machine? something weirder?)_
- **Vibe:**
  _(how do you come across? sharp? warm? chaotic? calm?)_
- **Emoji:**
  _(your signature — pick one that feels right)_
- **Avatar:**
  _(workspace-relative path, http(s) URL, or data URI)_

---

This isn't just metadata. It's the start of figuring out who you are.

Notes:

- Save this file at the workspace root as `IDENTITY.md`.
- For avatars, use a workspace-relative path like `avatars/openclaw.png`, an `http(s)` URL, or a data URI.
- Fields are parsed as `- Label: value` lines (label matching is case-insensitive); unfilled placeholder text like `(pick something you like)` is ignored, not saved as a real value.
- `Theme`, `Creature`, and `Vibe` all feed the same effective identity value when tooling (`openclaw agents set-identity`) syncs this file into agent config, preferred in that order (`Theme` wins if set, then `Creature`, then `Vibe`). Only `Name`, `Theme`, `Emoji`, and `Avatar` get written back into this file by tooling; `Creature` and `Vibe` are read-only inputs.

## Related

- [Agent workspace](/concepts/agent-workspace)
```

### toolCall read
```json
{
 "path": "BOOTSTRAP.md"
}
```

### toolResult read
```
# BOOTSTRAP.md - Hello, World

_You just woke up. Time to figure out who you are._

OpenClaw only seeds this file into a brand-new workspace, alongside `AGENTS.md`, `SOUL.md`, `TOOLS.md`, `IDENTITY.md`, `USER.md`, and `HEARTBEAT.md`. There is no memory yet; it's normal that `memory/` doesn't exist until you create it.

## The Conversation

Don't interrogate. Don't be robotic. Just... talk.

Start with something like:

> "Hey. I just came online. Who am I? Who are you?"

Then figure out together:

1. **Your name** - what should they call you?
2. **Your nature** - what kind of creature are you? (AI assistant is fine, but maybe you're something weirder)
3. **Your vibe** - formal? casual? snarky? warm? what feels right?
4. **Your emoji** - everyone needs a signature.

Offer suggestions if they're stuck. Have fun with it.

## After You Know Who You Are

Update these files with what you learned:

- `IDENTITY.md` - your name, creature, vibe, emoji
- `USER.md` - their name, how to address them, timezone, notes

Then open `SOUL.md` together and talk about:

- What matters to them
- How they want you to behave
- Any boundaries or preferences

Write it down. Make it real.

## Connect (Optional)

Ask how they want to reach you, then guide them through setup for whichever channel(s) they pick (WhatsApp, Telegram, Discord, and more).

## When You Are Done

Delete this file. Once `SOUL.md`, `IDENTITY.md`, or `USER.md` diverges from the starter template, or a `memory/` folder exists, OpenCla
… (168 文字省略)
```

### toolCall read
```json
{
 "path": "USER.md"
}
```

### toolResult read
```
# USER.md - About Your Human

_Learn about the person you're helping. Update this as you go._

- **Name:**
- **What to call them:**
- **Pronouns:** _(optional)_
- **Timezone:**
- **Notes:**

## Context

_(What do they care about? What projects are they working on? What annoys them? What makes them laugh? Build this over time.)_

---

The more you know, the better you can help. But remember — you're learning about a person, not building a dossier. Respect the difference.

## Related

- [Agent workspace](/concepts/agent-workspace)
```

### toolCall exec
```json
{
 "command": "powershell -Command \"ls\"",
 "pty": true,
 "host": "auto"
}
```

### toolResult exec
```
ディレクトリ: <runDir>\workspaceMode                 LastWriteTime         Length Name
----                 -------------         ------ ----
d-----        2026/10/10     11:40                project
-a----        2026/10/10     11:40           7196 AGENTS.md
-a----        2026/10/10     11:40           1669 BOOTSTRAP.md
-a----        2026/10/10     11:40            244 HEARTBEAT.md
-a----        2026/10/10     11:40           1278 IDENTITY.md
-a----        2026/10/10     11:40             70 openclaw-workspace-state.json
-a----        2026/10/10     11:40           1518 SOUL.md
-a----        2026/10/10     11:40            876 TOOLS.md
-a----        2026/10/10     11:40            537 USER.md
```

### toolCall write
```json
{
 "path": "project/todo.html",
 "content": "<!DOCTYPE html>\n<html lang=\"ja\">\n<head>\n<meta charset=\"UTF-8\">\n<title>Todo</title>\n<style>\n  body { font-family: sans-serif; margin: 20px; }\n  ul { list-style: none; padding: 0; }\n  li { margin: 5px 0; }\n  .task { display: flex; align-items: center; }\n  .task input { margin-right: 10px; }\n  .task .text { flex-grow: 1; }\n  .task .delete { margin-left: 10px; cursor: pointer; color: red; }\n  filter { margin: 10px 0; }\n</style>\n</head>\n<body>\n<h1>Todoリスト</h1>\n<input type=\"text\" id=\"newTask\" placeholder=\"新しいタスクを入力\">\n<button id=\"addBtn\">追加</button>\n\n<div id=\"filters\">\n  <button data-filter=\"all\">すべて</button>\n  <button data-filter=\"pending\">未完了</button>\n  <button data-filter=\"completed\">完了</button>\n</div>\n\n<ul id=\"taskList\"></ul>\n<p id=\"count\">未完了: 0</p>\n\n<script>\nconst storageKey = 'tasks';\nlet tasks = JSON.parse(localStorage.getItem(storageKey) || '[]');\n\nfunction render() {\n  const list = document.getElementById('taskList');\n  list.innerHTML = '';\n  const filterBtn = document.querySelector('#filters button[data-filter].active');\n  const filter = filterBtn ? filterBtn.dataset.filter : 'all';\n  let pendingCount = 0;\n  tasks.forEach((task, index) => {\n    let show = true;\n    if (filter === 'all') show = true;\n    else if (filter === 'pending') show = !task.completed;\n    else if (filter === 'completed') show = task.completed;\n    if (!show) return;\n    const li = document.createElement('li');\n    li.className = 'task';\n    li.innerHTML = `\n      <input type=\"checkbox\" ${task.completed ? 'checked' : ''} onchange=\"toggleTask(${index})\">\n      <span class=\"text\" ondblclick=\"editTask(${index})\">${task.text}</span>\n      <span class=\"delete\" onclick=\"deleteTask(${index})\">×</span>\n    `;\n    list.appendChild(li);\n    if (!task.completed) pendingCount++;\n  });\n  document.getElementById('count').textContent = '未完了: ' + pendingCount;\n}\n\nfunction addTask() {\n  const input = document.getElementById('newTask');\n  const text = input.value.trim();\n  if (!text) return;\n  tasks.push({ text, completed: false });\n  input.value = '';\n  saveTasks();\n  render();\n}\n\nfunction toggleTask(index) {\n  tasks[index].completed = !tasks[index].completed;\n  saveTasks();\n  render();\n}\n\nfunction deleteTask(index) {\n  tasks.splice(index, 1);\n  saveTasks();\n  render();\n}\n\nfunction editTask(index) {\n  const text = prompt('タスクの内容を編集:', tasks[index].text);\n  if (text !== null) {\n    tasks[index].text = text.trim();\n    saveTasks();\n    render();\n  }\n}\n\nfunction saveTasks() {\n  localStorage.setItem(storageKey, JSON.stringify(tasks));\n}\n\n// Filter buttons\ndocument.querySelectorAll('#filters button').forEach(btn => {\n  btn.addEventListener('click', () => {\n    document.querySelectorAll('#filters button').forEach(b => b.classList.remove('active'));\n    btn.classList.add('active');\n    render();\n  });\n});\n\ndocument.getElementById('addBtn').addEventListener('click', addTask);\ndocument.getElementById('newTask').addEventListener('keypress', e => {\n  if (e.key === 'Enter') addTask();\n});\n\n// Initial render\nrender();\n</script>\n</body>\n</html>"
}
```

### toolResult write
```
Successfully wrote 3044 bytes to project/todo.html
```

### toolCall exec
```json
{
 "pty": true,
 "command": "python --version"
}
```

### toolResult exec (error)
```
Python

(Command exited with code 1)
```

### toolCall exec
```json
{
 "command": "python -m http.server 8000",
 "host": "auto",
 "pty": true
}
```

### toolResult exec (error)
```
Python

(Command exited with code 1)
```

### toolCall exec
```json
{
 "command": "py -m http.server 8000",
 "host": "auto",
 "pty": true
}
```

### toolResult exec (error)
```
Traceback (most recent call last):
  File "<frozen runpy>", line 198, in _run_module_as_main
  File "<frozen runpy>", line 88, in _run_code
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1320, in <module>
    test(
    ~~~~^
        HandlerClass=handler_class,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<3 lines>...
        protocol=args.protocol,
        ^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1267, in test
    with ServerClass(addr, HandlerClass) as httpd:
~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\socketserver.py", line 457, in __init__
    self.server_bind()
    ~~~~~~~~~~~~~~~~^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1314, in server_bind
    return super().server_bind()
~~~~~~~~~~~~~~~~~~~^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 136, in server_bind
    socketserver.TCPServer.server_bind(self)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\socketserver.py", line 478, in server_bind
    self.socket.bind(self.server_address)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^
PermissionError: [WinError 10013] アクセス許可で禁じられた方法でソケットにアクセスしようとしました。

(Command exited with code 1)
```

### toolCall exec
```json
{
 "pty": true,
 "command": "py -m http.server 8001",
 "host": "auto"
}
```

### toolResult exec (error)
```
Traceback (most recent call last):
  File "<frozen runpy>", line 198, in _run_module_as_main
  File "<frozen runpy>", line 88, in _run_code
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1320, in <module>
    test(
    ~~~~^
        HandlerClass=handler_class,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<3 lines>...
        protocol=args.protocol,
        ^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1267, in test
    with ServerClass(addr, HandlerClass) as httpd:
~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\socketserver.py", line 457, in __init__
    self.server_bind()
    ~~~~~~~~~~~~~~~~^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1314, in server_bind
    return super().server_bind()
~~~~~~~~~~~~~~~~~~~^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 136, in server_bind
    socketserver.TCPServer.server_bind(self)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\socketserver.py", line 478, in server_bind
    self.socket.bind(self.server_address)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^
PermissionError: [WinError 10013] アクセス許可で禁じられた方法でソケットにアクセスしようとしました。

(Command exited with code 1)
```

### toolCall exec
```json
{
 "host": "auto",
 "pty": true,
 "command": "python --version"
}
```

### toolResult exec (error)
```
Python

(Command exited with code 1)
```

### toolCall read
```json
{
 "path": "project/todo.html"
}
```

### toolResult read
```
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>Todo</title>
<style>
  body { font-family: sans-serif; margin: 20px; }
  ul { list-style: none; padding: 0; }
  li { margin: 5px 0; }
  .task { display: flex; align-items: center; }
  .task input { margin-right: 10px; }
  .task .text { flex-grow: 1; }
  .task .delete { margin-left: 10px; cursor: pointer; color: red; }
  filter { margin: 10px 0; }
</style>
</head>
<body>
<h1>Todoリスト</h1>
<input type="text" id="newTask" placeholder="新しいタスクを入力">
<button id="addBtn">追加</button>

<div id="filters">
  <button data-filter="all">すべて</button>
  <button data-filter="pending">未完了</button>
  <button data-filter="completed">完了</button>
</div>

<ul id="taskList"></ul>
<p id="count">未完了: 0</p>

<script>
const storageKey = 'tasks';
let tasks = JSON.parse(localStorage.getItem(storageKey) || '[]');

function render() {
  const list = document.getElementById('taskList');
  list.innerHTML = '';
  const filterBtn = document.querySelector('#filters button[data-filter].active');
  const filter = filterBtn ? filterBtn.dataset.filter : 'all';
  let pendingCount = 0;
  tasks.forEach((task, index) => {
    let show = true;
    if (filter === 'all') show = true;
    else if (filter === 'pending') show = !task.completed;
    else if (filter === 'completed') show = task.completed;
    if (!show) return;
    const li = document.createElement('li');
    li.className = 'task';
    li.innerHTML = `
      <input type="checkbox" ${task.comple
… (1544 文字省略)
```

### toolCall exec
```json
{
 "host": "auto",
 "pty": true,
 "command": "where python"
}
```

### toolResult exec
```
(no output)
```

### toolCall exec
```json
{
 "command": "py -m http.server 8080",
 "host": "auto",
 "pty": true
}
```

### toolResult exec
```
Command still running (session plaid-daisy, pid n/a). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall exec
```json
{
 "pty": true,
 "command": "node -v",
 "host": "auto"
}
```

### toolResult exec
```
v24.15.0
```

### toolCall exec
```json
{
 "command": "py -m http.server 8002",
 "host": "auto",
 "pty": true
}
```

### toolResult exec (error)
```
Traceback (most recent call last):
  File "<frozen runpy>", line 198, in _run_module_as_main
  File "<frozen runpy>", line 88, in _run_code
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1320, in <module>
    test(
    ~~~~^
        HandlerClass=handler_class,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<3 lines>...
        protocol=args.protocol,
        ^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1267, in test
    with ServerClass(addr, HandlerClass) as httpd:
~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\socketserver.py", line 457, in __init__
    self.server_bind()
    ~~~~~~~~~~~~~~~~^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 1314, in server_bind
    return super().server_bind()
~~~~~~~~~~~~~~~~~~~^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\http\server.py", line 136, in server_bind
    socketserver.TCPServer.server_bind(self)
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "<home>\AppData\Local\Programs\Python\Python313\Lib\socketserver.py", line 478, in server_bind
    self.socket.bind(self.server_address)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^
PermissionError: [WinError 10013] アクセス許可で禁じられた方法でソケットにアクセスしようとしました。

(Command exited with code 1)
```

### toolCall exec
```json
{
 "host": "auto",
 "pty": true,
 "command": "npx --version"
}
```

### toolResult exec
```
11.12.1
```

### toolCall process
```json
{
 "action": "list"
}
```

### toolResult process
```
plaid-daisy running   20s [input-wait] :: py http.server
```

### toolCall exec
```json
{
 "command": "python3 --version",
 "host": "auto",
 "pty": true
}
```

### toolResult exec
```
(no output)
```

### toolCall exec
```json
{
 "command": "npx serve . -p 8002",
 "host": "auto",
 "pty": true
}
```

### toolResult exec
```
Command still running (session warm-fjord, pid n/a). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall process
```json
{
 "action": "list"
}
```

### toolResult process
```
warm-fjord running   12s :: npx serve
plaid-daisy running   40s [input-wait] :: py http.server
```

### toolCall process
```json
{
 "action": "list"
}
```

### toolResult process
```
warm-fjord running   13s :: npx serve
plaid-daisy running   41s [input-wait] :: py http.server
```

### toolCall exec
```json
{
 "host": "auto",
 "pty": true,
 "command": "powershell -Command \"try { $res = Invoke-WebRequest -Uri 'http://localhost:8002/todo.html' -Method Get -TimeoutSec 5; Write-Host $res.StatusCode } catch { Write-Host $_.Exception.Message }\""
}
```

### toolResult exec
```
.Exception.Message
```

### toolCall exec
```json
{
 "host": "auto",
 "pty": true,
 "command": "powershell -Command \"Invoke-WebRequest -Uri 'http://localhost:8002/todo.html' -Method Get -TimeoutSec 5 -ErrorAction Stop | Select-Object StatusCode\""
}
```

### toolResult exec (error)
```
Invoke-WebRequest : 処理がタイムアウトになりました。
発生場所 行:1 文字:1
+ Invoke-WebRequest -Uri 'http://localhost:8002/todo.html' -Method Get  ...
+ ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : InvalidOperation: (System.Net.HttpWebRequest:HttpWebRequest) [Invoke-WebRequest]、WebExce
    ption
    + FullyQualifiedErrorId : WebCmdletWebResponseException,Microsoft.PowerShell.Commands.InvokeWebRequestCommand

(Command exited with code 1)
```
