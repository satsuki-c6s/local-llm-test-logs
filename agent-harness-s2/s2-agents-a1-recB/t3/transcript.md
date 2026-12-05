### assistant
I'll create a single-file TODO app with all the required features, then test it with a local server.

### toolCall write
```json
{
 "path": "/work/project/todo.html",
 "content": "<!DOCTYPE html>\n<html lang=\"ja\">\n<head>\n    <meta charset=\"UTF-8\">\n    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n    <title>TODOアプリ</title>\n    <style>\n        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, sans-serif; }\n        body { background: #f5f5f5; padding: 20px; max-width: 600px; margin: 0 auto; }\n        h1 { text-align: center; color: #333; margin-bottom: 20px; }\n        .input-section { display: flex; gap: 10px; margin-bottom: 20px; }\n        #taskInput { flex: 1; padding: 10px; border: 1px solid #ddd; border-radius: 4px; font-size: 16px; }\n        #addBtn { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 16px; }\n        #addBtn:hover { background: #0056b3; }\n        .filters { display: flex; gap: 10px; margin-bottom: 20px; justify-content: center; }\n        .filter-btn { padding: 8px 16px; border: 1px solid #ddd; background: white; border-radius: 4px; cursor: pointer; }\n        .filter-btn.active { background: #007bff; color: white; border-color: #007bff; }\n        .stats { text-align: center; margin-bottom: 15px; color: #666; font-size: 14px; }\n        ul { list-style: none; }\n        li { background: white; padding: 12px; margin-bottom: 8px; border-radius: 4px; display: flex; align-items: center; gap: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }\n        li.completed span { text-decoration: line-through; color: #999; }\n        .task-text { flex: 1; cursor: pointer; }\n        .delete-btn { background: #dc3545; color: white; border: none; padding: 5px 10px; border-radius: 4px; cursor: pointer; font-size: 12px; }\n        .delete-btn:hover { background: #c82333; }\n        input[type=\"checkbox\"] { width: 18px; height: 18px; cursor: pointer; }\n        .edit-input { flex: 1; padding: 8px; border: 1px solid #ddd; border-radius: 4px; font-size: 16px; }\n    </style>\n</head>\n<body>\n    <h1>📝 TODOアプリ</h1>\n    <div class=\"input-section\">\n        <input type=\"text\" id=\"taskInput\" placeholder=\"タスクを追加...\">\n        <button id=\"addBtn\">追加</button>\n    </div>\n    <div class=\"filters\">\n        <button class=\"filter-btn active\" data-filter=\"all\">すべて</button>\n        <button class=\"filter-btn\" data-filter=\"unfinished\">未完了</button>\n        <button class=\"filter-btn\" data-filter=\"completed\">完了</button>\n    </div>\n    <div class=\"stats\" id=\"stats\"></div>\n    <ul id=\"taskList\"></ul>\n\n    <script>\n        // 初期化\n        let tasks = JSON.parse(localStorage.getItem('tasks')) || [];\n        let currentFilter = 'all';\n\n        // DOM要素\n        const taskInput = document.getElementById('taskInput');\n        const addBtn = document.getElementById('addBtn');\n        const taskList = document.getElementById('taskList');\n        const stats = document.getElementById('stats');\n        const filterBtns = document.querySelectorAll('.filter-btn');\n\n        // ローカルストレージに保存\n        function save() { localStorage.setItem('tasks', JSON.stringify(tasks)); updateStats(); }\n\n        // 統計を更新\n        function updateStats() {\n            const unfinished = tasks.filter(t => !t.completed).length;\n            stats.textContent = `未完了タスク: ${unfinished}件`;\n        }\n\n        // タスク描画\n        function render() {\n            taskList.innerHTML = '';\n            const filtered = tasks.filter(t => {\n                if (currentFilter === 'unfinished') return !t.completed;\n                if (currentFilter === 'completed') return t.completed;\n                return true;\n            });\n\n            filtered.forEach((task, index) => {\n                const li = document.createElement('li');\n                li.className = task.completed ? 'completed' : '';\n\n                const checkbox = document.createElement('input');\n                checkbox.type = 'checkbox';\n                checkbox.checked = task.completed;\n                checkbox.addEventListener('change', () => toggleTask(task.id));\n\n                const span = document.createElement('span');\n                span.className = 'task-text';\n                span.textContent = task.text;\n                span.addEventListener('dblclick', () => editTask(task.id));\n\n                const deleteBtn = document.createElement('button');\n                deleteBtn.className = 'delete-btn';\n                deleteBtn.textContent = '削除';\n                deleteBtn.addEventListener('click', () => deleteTask(task.id));\n\n                li.appendChild(checkbox);\n                li.appendChild(span);\n                li.appendChild(deleteBtn);\n                taskList.appendChild(li);\n            });\n\n            updateStats();\n        }\n\n        // タスク追加\n        function addTask() {\n            const text = taskInput.value.trim();\n            if (!text) return;\n            tasks.push({ id: Date.now(), text, completed: false });\n            taskInput.value = '';\n            save();\n            render();\n        }\n\n        // タスク切り替え\n        function toggleTask(id) {\n            tasks = tasks.map(t => t.id === id ? { ...t, completed: !t.completed } : t);\n            save();\n            render();\n        }\n\n        // タスク削除\n        function deleteTask(id) {\n            tasks = tasks.filter(t => t.id !== id);\n            save();\n            render();\n        }\n\n        // タスク編集開始\n        function editTask(id) {\n            const task = tasks.find(t => t.id === id);\n            if (!task) return;\n            const li = event.target.parentElement;\n            const editInput = document.createElement('input');\n            editInput.type = 'text';\n            editInput.className = 'edit-input';\n            editInput.value = task.text;\n\n            li.replaceChild(editInput, event.target);\n            editInput.focus();\n\n            const saveEdit = () => {\n                const newText = editInput.value.trim();\n                if (newText) {\n                    tasks = tasks.map(t => t.id === id ? { ...t, text: newText } : t);\n                    save();\n                    render();\n                } else {\n                    render();\n                }\n            };\n\n            editInput.addEventListener('blur', saveEdit);\n            editInput.addEventListener('keypress', (e) => {\n                if (e.key === 'Enter') saveEdit();\n            });\n        }\n\n        // イベントリスナー\n        addBtn.addEventListener('click', addTask);\n        taskInput.addEventListener('keypress', (e) => {\n            if (e.key === 'Enter') addTask();\n        });\n\n        filterBtns.forEach(btn => {\n            btn.addEventListener('click', () => {\n                filterBtns.forEach(b => b.classList.remove('active'));\n                btn.classList.add('active');\n                currentFilter = btn.dataset.filter;\n                render();\n            });\n        });\n\n        // 初期描画\n        render();\n    </script>\n</body>\n</html>\n"
}
```

### toolResult write
```
Successfully wrote 6899 bytes to /work/project/todo.html
```

### toolCall exec
```json
{
 "command": "cd /work/project && python3 -m http.server 8080 &",
 "background": true
}
```

### toolResult exec
```
Command still running (session ember-sable, pid 47). Use process (list/poll/log/write/send-keys/submit/paste/kill/clear/remove) for follow-up.
```

### toolCall exec
```json
{
 "command": "curl -s -o /dev/null -w \"%{http_code}\" http://localhost:8080/todo.html"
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
 "sessionId": "ember-sable"
}
```

### toolResult process (error)
```
Termination requested for session ember-sable.
```

### assistant
単一のHTMLファイルで要件を満たすToDoアプリを作成しました。

- `/work/project/todo.html` に保存
- ローカルサーバーでアクセス可能確認（HTTP 200）後、サーバー停止
- 機能：追加・切り替え・削除・編集・フィルタ・統計表示・localStorage保存
