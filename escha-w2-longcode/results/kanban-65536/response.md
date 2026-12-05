# max_tokens 65536

## reasoning (6150字)

Let me build a single HTML file that satisfies all 20 requirements.

Main requirements:
- #board has 4 .column elements with data-status of todo/doing/review/done, each with .column-title
- #new-card-input, #add-card-btn, cards are .card with unique data-id, added to todo
- .card-title displays the text; Enter in #new-card-input adds
- .move-right / .move-left buttons, do nothing at the edges
- .delete-btn deletes without confirm
- Double-click .card-title → inline input, Enter to confirm
- .column-count displays the count
- #search-input → non-matching cards get .hidden
- localStorage key "kanban-cards"
- #new-card-priority select (low/medium/high), data-priority attribute, .priority-badge
- #new-card-due date input, .due-date display, .overdue if before today
- #sort-priority-btn sorts each column high→medium→low
- #theme-toggle toggles .dark on body
- #export-btn → JSON to #export-output textarea
- #import-input textarea + #import-btn replaces all cards
- #undo-btn undoes the last operation (add/delete/move)
- doing column with more than 3 cards → .wip-exceeded on that column
- #archive-done-btn deletes all done cards
- #total-count displays total
- Empty columns show .empty-state

Undo: save snapshots of the card array before each operation, pop on undo.

Let me write the code.

Card data: {id, title, priority, due, status}.

Render function: rebuild columns from state.

Search: filter by title match, add .hidden class.

Overdue: due < today.

Sort priority: order high=3, medium=2, low=1, stable sort.

Undo: keep a history stack of JSON snapshots. Push snapshot before add/delete/move. Undo pops and restores.

Let me write it.

```html
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>Kanban Board</title>
<style>...</style>
</head>
<body>
...
</body>
</html>
```

Structure:

Header controls: search, theme toggle, sort, export, import, undo, archive-done, total-count.

Add form: #new-card-input, #new-card-priority, #new-card-due, #add-card-btn.

Board: 4 columns.

JS:

```js
const STATUSES = ["todo","doing","review","done"];
let cards = load();
let history = [];

function load(){ try{ const s = localStorage.getItem("kanban-cards"); return s?JSON.parse(s):[] }catch(e){return []} }
function save(){ localStorage.setItem("kanban-cards", JSON.stringify(cards)); }
function snapshot(){ history.push(JSON.stringify(cards)); }
```

Render:

```js
function render(){
  STATUSES.forEach(status=>{
    const col = document.querySelector(`.column[data-status="${status}"]`);
    col.querySelectorAll(".card, .empty-state").forEach(el=>el.remove());
    const list = cards.filter(c=>c.status===status);
    list.forEach(c=>{
      const card = document.createElement("div");
      card.className="card";
      card.dataset.id = c.id;
      card.dataset.priority = c.priority;
      // title
      const t = document.createElement("div");
      t.className="card-title";
      t.textContent = c.title;
      card.appendChild(t);
      // priority badge
      const badge = document.createElement("span");
      badge.className="priority-badge";
      badge.textContent = c.priority;
      card.appendChild(badge);
      // due date
      if(c.due){
        const due = document.createElement("div");
        due.className="due-date";
        due.textContent = c.due;
        if(c.due < todayStr()) due.classList.add("overdue");
        card.appendChild(due);
      }
      // buttons
      const left = document.createElement("button"); left.className="move-left"; left.textContent="←";
      const right = document.createElement("button"); right.className="move-right"; right.textContent="→";
      const del = document.createElement("button"); del.className="delete-btn"; del.textContent="✕";
      card.append(left,right,del);
      col.appendChild(card);
    });
    if(list.length===0){
      const es = document.createElement("div"); es.className="empty-state"; es.textContent="カードがありません";
      col.appendChild(es);
    }
    col.querySelector(".column-count").textContent = list.length;
  });
  document.querySelector("#total-count").textContent = cards.length;
  const doing = document.querySelector('.column[data-status="doing"]');
  doing.classList.toggle("wip-exceeded", cards.filter(c=>c.status==="doing").length > 3);
  applySearch();
}
```

applySearch:

```js
function applySearch(){
  const q = document.querySelector("#search-input").value.trim().toLowerCase();
  document.querySelectorAll(".card").forEach(card=>{
    const title = card.querySelector(".card-title").textContent.toLowerCase();
    card.classList.toggle("hidden", q && !title.includes(q));
  });
}
```

Move: find index of status, move to adjacent status.

Undo:

```js
document.querySelector("#undo-btn").addEventListener("click", ()=>{
  if(history.length){
    cards = JSON.parse(history.pop());
    save(); render();
  }
});
```

Edit: dblclick on .card-title → replace with input, Enter to confirm.

```js
document.addEventListener("dblclick", e=>{
  const t = e.target.closest(".card-title");
  if(!t) return;
  const card = t.closest(".card");
  const c = cards.find(x=>x.id===card.dataset.id);
  const input = document.createElement("input");
  input.value = c.title;
  t.replaceWith(input);
  input.focus();
  input.addEventListener("keydown", ev=>{
    if(ev.key==="Enter"){
      c.title = input.value.trim() || c.title;
      save(); render();
    }
  });
});
```

Export/import:

```js
export-btn: document.querySelector("#export-output").value = JSON.stringify(cards, null, 2);
import-btn: parse, validate array, cards = parsed, save, render.
```

Archive done: snapshot, cards = cards.filter(c=>c.status!=="done").

Sort priority:

```js
const rank = {high:3, medium:2, low:1};
cards.sort((a,b)=> rank[b.priority]-rank[a.priority]);
```

Stable sort is fine in modern JS.

Theme toggle: body.classList.toggle("dark").

Enter in #new-card-input: keydown Enter → addCard().

addCard: snapshot, push {id: Date.now()+random, title, priority, due, status:"todo"}, save, render.

Unique data-id: use crypto? Use Date.now + counter.

CSS: grid layout, dark mode via body.dark.

Let me write the complete file.


## content



```html
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>カンバンボード</title>
<style>
  :root {
    --bg: #f4f6f8;
    --panel: #ffffff;
    --text: #222;
    --border: #d0d6dd;
    --accent: #3b82f6;
    --card-bg: #fff;
    --card-border: #e2e6ea;
    --badge-low: #94a3b8;
    --badge-medium: #f59e0b;
    --badge-high: #ef4444;
    --overdue: #ef4444;
  }
  body.dark {
    --bg: #111827;
    --panel: #1f2937;
    --text: #e5e7eb;
    --border: #374151;
    --card-bg: #263140;
    --card-border: #374151;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: "Hiragino Kaku Gothic", "Meiryo", sans-serif;
    background: var(--bg);
    color: var(--text);
  }
  header {
    padding: 12px 16px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }
  h1 { font-size: 18px; margin: 0 12px 0 0; }
  button, input, select, textarea {
    font-family: inherit;
    font-size: 14px;
  }
  button {
    background: var(--accent);
    color: #fff;
    border: none;
    border-radius: 6px;
    padding: 6px 10px;
    cursor: pointer;
  }
  button:hover { opacity: .85; }
  input, select, textarea {
    background: var(--panel);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 8px;
  }
  #board {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    padding: 12px 16px;
  }
  .column {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px;
    min-height: 200px;
  }
  .column[data-status="doing"].wip-exceeded {
    border-color: var(--overdue);
    box-shadow: 0 0 0 2px var(--overdue);
  }
  .column-title {
    font-weight: bold;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .column-count {
    background: var(--border);
    color: var(--text);
    border-radius: 10px;
    padding: 1px 8px;
    font-size: 13px;
  }
  .card {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 8px;
    padding: 8px;
    margin-bottom: 8px;
  }
  .card.hidden { display: none; }
  .card-title {
    font-weight: 600;
    margin-bottom: 6px;
    cursor: text;
  }
  .priority-badge {
    display: inline-block;
    font-size: 12px;
    padding: 1px 8px;
    border-radius: 10px;
    color: #fff;
    margin-bottom: 4px;
  }
  .card[data-priority="low"] .priority-badge { background: var(--badge-low); }
  .card[data-priority="medium"] .priority-badge { background: var(--badge-medium); }
  .card[data-priority="high"] .priority-badge { background: var(--badge-high); }
  .due-date {
    font-size: 12px;
    margin-bottom: 4px;
  }
  .due-date.overdue {
    color: var(--overdue);
    font-weight: bold;
  }
  .card .move-left, .card .move-right, .card .delete-btn {
    background: var(--border);
    color: var(--text);
    padding: 2px 8px;
    margin-right: 4px;
    font-size: 12px;
  }
  .card .delete-btn { background: var(--overdue); color: #fff; }
  .empty-state {
    color: var(--border);
    font-size: 13px;
    padding: 8px;
    text-align: center;
  }
  .toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    padding: 8px 16px;
  }
  #export-output, #import-input {
    width: 100%;
    height: 60px;
    resize: vertical;
  }
  .panel {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px;
    margin: 0 16px 12px;
  }
  .panel label { font-size: 13px; display: block; margin-bottom: 4px; }
</style>
</head>
<body>

<header>
  <h1>カンバンボード</h1>
  <input id="search-input" type="text" placeholder="検索">
  <button id="theme-toggle">ダークモード</button>
  <button id="sort-priority-btn">優先度で並べ替え</button>
  <button id="undo-btn">取り消す</button>
  <button id="archive-done-btn">done をアーカイブ</button>
  <span>全カード数: <span id="total-count">0</span></span>
</header>

<div class="panel">
  <label for="new-card-input">新しいカード</label>
  <div style="display:flex;gap:8px;flex-wrap:wrap;">
    <input id="new-card-input" type="text" placeholder="カードのタイトル">
    <select id="new-card-priority">
      <option value="low">low</option>
      <option value="medium" selected>medium</option>
      <option value="high">high</option>
    </select>
    <input id="new-card-due" type="date">
    <button id="add-card-btn">追加</button>
  </div>
</div>

<div id="board">
  <div class="column" data-status="todo">
    <div class="column-title">Todo <span class="column-count">0</span></div>
  </div>
  <div class="column" data-status="doing">
    <div class="column-title">Doing <span class="column-count">0</span></div>
  </div>
  <div class="column" data-status="review">
    <div class="column-title">Review <span class="column-count">0</span></div>
  </div>
  <div class="column" data-status="done">
    <div class="column-title">Done <span class="column-count">0</span></div>
  </div>
</div>

<div class="panel">
  <label>エクスポート</label>
  <textarea id="export-output"></textarea>
  <button id="export-btn">JSON を書き出す</button>
</div>

<div class="panel">
  <label>インポート</label>
  <textarea id="import-input"></textarea>
  <button id="import-btn">読み込む</button>
</div>

<script>
(function () {
  "use strict";
  var STATUSES = ["todo", "doing", "review", "done"];
  var STORAGE_KEY = "kanban-cards";
  var cards = loadCards();
  var history = [];
  var idCounter = 0;

  function loadCards() {
    try {
      var s = localStorage.getItem(STORAGE_KEY);
      if (s) {
        var arr = JSON.parse(s);
        if (Array.isArray(arr)) return arr;
      }
    } catch (e) {}
    return [];
  }

  function saveCards() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(cards));
  }

  function snapshot() {
    history.push(JSON.stringify(cards));
  }

  function todayStr() {
    var d = new Date();
    var m = d.getMonth() + 1;
    var day = d.getDate();
    return d.getFullYear() + "-" + (m < 10 ? "0" + m : m) + "-" + (day < 10 ? "0" + day : day);
  }

  function makeId() {
    idCounter++;
    return "card-" + Date.now() + "-" + idCounter;
  }

  function render() {
    STATUSES.forEach(function (status) {
      var col = document.querySelector('.column[data-status="' + status + '"]');
      col.querySelectorAll(".card, .empty-state").forEach(function (el) { el.remove(); });
      var list = cards.filter(function (c) { return c.status === status; });
      list.forEach(function (c) {
        var card = document.createElement("div");
        card.className = "card";
        card.dataset.id = c.id;
        card.dataset.priority = c.priority;

        var title = document.createElement("div");
        title.className = "card-title";
        title.textContent = c.title;
        card.appendChild(title);

        var badge = document.createElement("span");
        badge.className = "priority-badge";
        badge.textContent = c.priority;
        card.appendChild(badge);

        if (c.due) {
          var due = document.createElement("div");
          due.className = "due-date";
          due.textContent = c.due;
          if (c.due < todayStr()) due.classList.add("overdue");
          card.appendChild(due);
        }

        var left = document.createElement("button");
        left.className = "move-left";
        left.textContent = "←";
        var right = document.createElement("button");
        right.className = "move-right";
        right.textContent = "→";
        var del = document.createElement("button");
        del.className = "delete-btn";
        del.textContent = "削除";
        card.appendChild(left);
        card.appendChild(right);
        card.appendChild(del);

        col.appendChild(card);
      });

      if (list.length === 0) {
        var es = document.createElement("div");
        es.className = "empty-state";
        es.textContent = "カードがありません";
        col.appendChild(es);
      }

      col.querySelector(".column-count").textContent = list.length;
    });

    document.querySelector("#total-count").textContent = cards.length;

    var doingCount = cards.filter(function (c) { return c.status === "doing"; }).length;
    document.querySelector('.column[data-status="doing"]').classList.toggle("wip-exceeded", doingCount > 3);

    applySearch();
  }

  function applySearch() {
    var q = document.querySelector("#search-input").value.trim().toLowerCase();
    document.querySelectorAll(".card").forEach(function (card) {
      var title = card.querySelector(".card-title").textContent.toLowerCase();
      card.classList.toggle("hidden", q !== "" && title.indexOf(q) === -1);
    });
  }

  function addCard() {
    var input = document.querySelector("#new-card-input");
    var title = input.value.trim();
    if (!title) return;
    snapshot();
    cards.push({
      id: makeId(),
      title: title,
      priority: document.querySelector("#new-card-priority").value,
      due: document.querySelector("#new-card-due").value || null,
      status: "todo"
    });
    input.value = "";
    saveCards();
    render();
  }

  function moveCard(cardEl, dir) {
    var c = cards.find(function (x) { return x.id === cardEl.dataset.id; });
    if (!c) return;
    var idx = STATUSES.indexOf(c.status);
    var next = idx + dir;
    if (next < 0 || next >= STATUSES.length) return; // 端では何もしない
    snapshot();
    c.status = STATUSES[next];
    saveCards();
    render();
  }

  function deleteCard(cardEl) {
    var id = cardEl.dataset.id;
    snapshot();
    cards = cards.filter(function (c) { return c.id !== id; });
    saveCards();
    render();
  }

  // イベント
  document.querySelector("#add-card-btn").addEventListener("click", addCard);

  document.querySelector("#new-card-input").addEventListener("keydown", function (e) {
    if (e.key === "Enter") {
      e.preventDefault();
      addCard();
    }
  });

  document.querySelector("#search-input").addEventListener("input", applySearch);

  document.querySelector("#theme-toggle").addEventListener("click", function () {
    document.body.classList.toggle("dark");
  });

  document.querySelector("#sort-priority-btn").addEventListener("click", function () {
    var rank = { high: 3, medium: 2, low: 1 };
    cards.sort(function (a, b) { return rank[b.priority] - rank[a.priority]; });
    saveCards();
    render();
  });

  document.querySelector("#undo-btn").addEventListener("click", function () {
    if (history.length > 0) {
      cards = JSON.parse(history.pop());
      saveCards();
      render();
    }
  });

  document.querySelector("#archive-done-btn").addEventListener("click", function () {
    snapshot();
    cards = cards.filter(function (c) { return c.status !== "done"; });
    saveCards();
    render();
  });

  document.querySelector("#export-btn").addEventListener("click", function () {
    document.querySelector("#export-output").value = JSON.stringify(cards, null, 2);
  });

  document.querySelector("#import-btn").addEventListener("click", function () {
    var raw = document.querySelector("#import-input").value.trim();
    if (!raw) return;
    try {
      var data = JSON.parse(raw);
      if (!Array.isArray(data)) throw new Error("not an array");
      cards = data.map(function (c) {
        return {
          id: c.id || makeId(),
          title: String(c.title || ""),
          priority: ["low", "medium", "high"].indexOf(c.priority) !== -1 ? c.priority : "medium",
          due: c.due || null,
          status: STATUSES.indexOf(c.status) !== -1 ? c.status : "todo"
        };
      });
      saveCards();
      render();
    } catch (e) {
      alert("JSON の読み込みに失敗しました: " + e.message);
    }
  });

  // カードのボタン (イベント委譲)
  document.querySelector("#board").addEventListener("click", function (e) {
    var card = e.target.closest(".card");
    if (!card) return;
    if (e.target.closest(".move-right")) moveCard(card, 1);
    else if (e.target.closest(".move-left")) moveCard(card, -1);
    else if (e.target.closest(".delete-btn")) deleteCard(card);
  });

  // ダブルクリックでタイトル編集
  document.querySelector("#board").addEventListener("dblclick", function (e) {
    var titleEl = e.target.closest(".card-title");
    if (!titleEl) return;
    var card = titleEl.closest(".card");
    var c = cards.find(function (x) { return x.id === card.dataset.id; });
    if (!c) return;
    var input = document.createElement("input");
    input.value = c.title;
    titleEl.replaceWith(input);
    input.focus();
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") {
        var v = input.value.trim();
        if (v) c.title = v;
        saveCards();
        render();
      }
    });
  });

  render();
})();
</script>
</body>
</html>
```

**要件対応の概要:**

1. `#board` に4つの `.column`（`data-status` = todo/doing/review/done）と `.column-title` ✓
2. `#new-card-input` + `#add-card-btn` で `.card`（一意の `data-id`）を todo 列に追加 ✓
3. `.card-title` で本文表示、`#new-card-input` で Enter 追加 ✓
4. `.move-right` / `.move-left` で隣列へ移動、端では無操作 ✓
5. `.delete-btn` で削除（confirm 不使用） ✓
6. `.card-title` のダブルクリックでインライン編集、Enter で確定 ✓
7. `.column-count` に各列の枚数 ✓
8. `#search-input` で一致しないカードに `.hidden` ✓
9. localStorage の `"kanban-cards"` に保存、リロード後も残る ✓
10. `#new-card-priority`（low/medium/high）、`data-priority` と `.priority-badge` ✓
11. `#new-card-due`（date）、`.due-date` 表示、期限が今日より前なら `.overdue` ✓
12. `#sort-priority-btn` で各列を high→medium→low に並べ替え ✓
13. `#theme-toggle` で body に `.dark` を付与/解除 ✓
14. `#export-btn` で JSON を `#export-output` に書き出し ✓
15. `#import-input` + `#import-btn` で全カードを置き換え ✓
16. `#undo-btn` で直前の操作（追加・削除・移動）を1回取り消し（スナップショット方式） ✓
17. doing が3枚超で `.wip-exceeded` を付与 ✓
18. `#archive-done-btn` で done 列を全削除 ✓
19. `#total-count` に総枚数 ✓
20. 空の列に `.empty-state`（「カードがありません」） ✓
