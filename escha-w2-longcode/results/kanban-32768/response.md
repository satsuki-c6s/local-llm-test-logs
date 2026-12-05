# max_tokens 32768

## reasoning (8820字)

The user wants a single HTML file kanban board with 20 requirements. Let me write it carefully.

Main requirements:
- #board with 4 .column elements, data-status is todo/doing/review/done, each with .column-title
- #new-card-input, #add-card-btn, cards are .card with unique data-id, added to todo
- .card-title displays text, Enter key in input adds
- .move-right / .move-left buttons, do nothing at edges
- .delete-btn, no confirm
- Double-click .card-title → inline input, Enter to confirm
- .column-count displays count
- #search-input → non-matching cards get .hidden
- localStorage key "kanban-cards"
- #new-card-priority select (low/medium/high), data-priority attribute, .priority-badge
- #new-card-due date input, .due-date display, .overdue if before today
- #sort-priority-btn sorts each column high→medium→low
- #theme-toggle toggles .dark on body
- #export-btn → JSON to #export-output textarea
- #import-input textarea + #import-btn replaces all cards
- #undo-btn undoes the last operation (add/delete/move) once
- doing column with more than 3 cards → .wip-exceeded on that column
- #archive-done-btn deletes all done cards
- #total-count displays total
- Empty columns show .empty-state

Undo: save snapshot of cards before each operation, undo restores it. "1回だけ" — undo undoes the last operation once. Keep a stack of snapshots; undo pops the last snapshot.

Let me write the code.

Data model: cards = [{id, title, status, priority, due}]. Save to localStorage.

Render function: rebuild columns.

Undo stack: push snapshot (deep copy of cards) before each operation. Undo pops and restores.

Search: filter by title match, add .hidden class.

Overdue: due < today → .overdue on card (or .due-date element). Requirement: "期限が今日より前なら .overdue クラスが付く" — attach to card or due-date element; attach to .due-date element... safer to attach to card? "カードは .due-date に期限を表示し、期限が今日より前なら .overdue クラスが付く" — ambiguous; attach .overdue to the .due-date element. Actually attaching to card is also fine. Attach to .due-date element.

WIP exceeded: after render, if doing count > 3, add class to that column.

Empty state: if column has 0 cards, show .empty-state div.

Inline editing: dblclick on .card-title → replace with input, Enter confirms, Escape cancels.

Sort priority: order high>medium>low, stable sort within column.

Let me write the HTML.

```html
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>カンバンボード</title>
<style>...</style>
</head>
<body>
<header>
  <h1>カンバンボード</h1>
  <div class="toolbar">
    <input id="search-input" type="text" placeholder="検索">
    <button id="sort-priority-btn">優先度で並べ替え</button>
    <button id="undo-btn">取り消す</button>
    <button id="archive-done-btn">doneをアーカイブ</button>
    <button id="export-btn">エクスポート</button>
    <button id="import-btn">インポート</button>
    <button id="theme-toggle">ダークモード</button>
  </div>
  <div class="add-row">
    <input id="new-card-input" placeholder="カードのタイトル">
    <select id="new-card-priority"><option value="low">low</option><option value="medium">medium</option><option value="high">high</option></select>
    <input id="new-card-due" type="date">
    <button id="add-card-btn">追加</button>
  </div>
  <div class="stats">全カード: <span id="total-count">0</span></div>
</header>
<div id="board">
  <div class="column" data-status="todo">
    <div class="column-title">To Do</div>
    <div class="column-count">0</div>
    <div class="cards"></div>
  </div>
  ... etc
</div>
<textarea id="export-output"></textarea>
<textarea id="import-input"></textarea>
<script>...</script>
</body>
</html>
```

JS:

```js
const STORAGE_KEY='kanban-cards';
let cards = load();
let undoStack = [];

function load(){ try{ const s=localStorage.getItem(STORAGE_KEY); return s?JSON.parse(s):[];}catch(e){return [];} }
function save(){ localStorage.setItem(STORAGE_KEY, JSON.stringify(cards)); }
function snapshot(){ undoStack.push(JSON.parse(JSON.stringify(cards))); if(undoStack.length>50) undoStack.shift(); }

function render(){
  const statuses=['todo','doing','review','done'];
  const search = document.getElementById('search-input').value.trim().toLowerCase();
  statuses.forEach(st=>{
    const col=document.querySelector('.column[data-status="'+st+'"]');
    const list=col.querySelector('.cards');
    list.innerHTML='';
    const colCards=cards.filter(c=>c.status===st);
    colCards.forEach(c=>{
      const card=document.createElement('div');
      card.className='card';
      card.dataset.id=c.id;
      card.dataset.priority=c.priority;
      // title
      const t=document.createElement('div');
      t.className='card-title';
      t.textContent=c.title;
      t.title='ダブルクリックで編集';
      t.addEventListener('dblclick',()=>editTitle(t,c));
      card.appendChild(t);
      const badge=document.createElement('span');
      badge.className='priority-badge';
      badge.textContent=c.priority;
      card.appendChild(badge);
      if(c.due){
        const d=document.createElement('span');
        d.className='due-date';
        d.textContent=c.due;
        if(c.due < todayStr()) d.classList.add('overdue');
        card.appendChild(d);
      }
      const left=document.createElement('button'); left.className='move-left'; left.textContent='←';
      const right=document.createElement('button'); right.className='move-right'; right.textContent='→';
      left.onclick=()=>moveCard(c.id,-1);
      right.onclick=()=>moveCard(c.id,1);
      const del=document.createElement('button'); del.className='delete-btn'; del.textContent='×';
      del.onclick=()=>deleteCard(c.id);
      card.appendChild(left); card.appendChild(right); card.appendChild(del);
      if(search && !c.title.toLowerCase().includes(search)) card.classList.add('hidden');
      list.appendChild(card);
    });
    col.querySelector('.column-count').textContent=colCards.length;
    const empty=document.createElement('div');
    if(colCards.length===0){ empty.className='empty-state'; empty.textContent='カードがありません'; list.appendChild(empty); }
    if(st==='doing' && colCards.length>3) col.classList.add('wip-exceeded'); else col.classList.remove('wip-exceeded');
  });
  document.getElementById('total-count').textContent=cards.length;
}
```

todayStr: `new Date().toISOString().slice(0,10)` — but timezone; use local:
```js
function todayStr(){ const d=new Date(); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'); }
```

moveCard:
```js
const order=['todo','doing','review','done'];
function moveCard(id,dir){
  const c=cards.find(x=>x.id===id); if(!c) return;
  const i=order.indexOf(c.status);
  const ni=i+dir;
  if(ni<0||ni>=order.length) return;
  snapshot();
  c.status=order[ni];
  save(); render();
}
```

deleteCard: snapshot, splice, save, render.

addCard: snapshot, push {id: Date.now()+random, title, status:'todo', priority, due}, save, render.

editTitle:
```js
function editTitle(el,c){
  const input=document.createElement('input');
  input.value=c.title;
  el.replaceWith(input);
  input.focus();
  input.select();
  input.addEventListener('keydown',e=>{
    if(e.key==='Enter'){
      snapshot();
      c.title=input.value.trim()||c.title;
      save(); render();
    } else if(e.key==='Escape'){ render(); }
  });
}
```

Sort:
```js
document.getElementById('sort-priority-btn').onclick=()=>{
  snapshot();
  const rank={high:0,medium:1,low:2};
  cards.sort((a,b)=> rank[a.priority]-rank[b.priority]);
  save(); render();
};
```
Stable sort preserves order within same priority (Array.prototype.sort is stable in modern JS).

Undo:
```js
document.getElementById('undo-btn').onclick=()=>{
  if(undoStack.length){
    cards=undoStack.pop();
    save(); render();
  }
};
```

Export:
```js
document.getElementById('export-btn').onclick=()=>{
  document.getElementById('export-output').value=JSON.stringify(cards,null,2);
};
```

Import:
```js
document.getElementById('import-btn').onclick=()=>{
  try{
    const data=JSON.parse(document.getElementById('import-input').value);
    if(!Array.isArray(data)) throw new Error();
    snapshot();
    cards=data;
    save(); render();
  }catch(e){ alert('JSONの形式が不正です'); }
};
```

Archive done:
```js
document.getElementById('archive-done-btn').onclick=()=>{
  if(!cards.some(c=>c.status==='done')) return;
  snapshot();
  cards=cards.filter(c=>c.status!=='done');
  save(); render();
};
```

Theme toggle:
```js
document.getElementById('theme-toggle').onclick=()=>{ document.body.classList.toggle('dark'); };
```

Search input event: render() on input.

Enter in new-card-input: keydown Enter → addCard.

CSS: grid layout, dark mode via body.dark, .hidden{display:none}, .overdue{color:red}, .wip-exceeded{outline...}, .empty-state styling.

Unique data-id: use counter or Date.now + random.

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
    --card-bg: #ffffff;
    --card-border: #e2e6ea;
    --badge-low: #94a3b8;
    --badge-medium: #f59e0b;
    --badge-high: #ef4444;
  }
  body.dark {
    --bg: #111827;
    --panel: #1f2937;
    --text: #f3f4f6;
    --border: #374151;
    --card-bg: #263042;
    --card-border: #3b4557;
  }
  body {
    margin: 0;
    font-family: "Hiragino Kaku Gothic", "Meiryo", sans-serif;
    background: var(--bg);
    color: var(--text);
  }
  header { padding: 12px 16px; }
  h1 { margin: 0 0 8px; font-size: 1.3rem; }
  .toolbar, .add-row { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }
  input, select, textarea, button {
    font-family: inherit;
    font-size: 14px;
    border: 1px solid var(--border);
    background: var(--panel);
    color: var(--text);
    padding: 6px 8px;
    border-radius: 6px;
  }
  button { cursor: pointer; }
  button:hover { background: var(--accent); color: #fff; }
  #search-input { flex: 1; min-width: 150px; }
  #new-card-input { flex: 1; min-width: 180px; }
  .stats { font-size: 14px; margin-bottom: 10px; }
  #board {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    padding: 0 16px 16px;
  }
  .column {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px;
    min-height: 120px;
  }
  .column[data-status="doing"].wip-exceeded {
    border-color: #ef4444;
    box-shadow: 0 0 0 2px #ef4444;
  }
  .column-title { font-weight: bold; margin-bottom: 4px; }
  .column-count { font-size: 13px; opacity: .7; margin-bottom: 8px; }
  .card {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 8px;
    padding: 8px;
    margin-bottom: 8px;
  }
  .card.hidden { display: none; }
  .card-title { font-weight: 600; cursor: pointer; }
  .card-title:hover { text-decoration: underline; }
  .priority-badge {
    display: inline-block;
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 10px;
    margin-top: 4px;
    color: #fff;
  }
  .priority-badge[data-p="low"] { background: var(--badge-low); }
  .priority-badge[data-p="medium"] { background: var(--badge-medium); }
  .priority-badge[data-p="high"] { background: var(--badge-high); }
  .due-date { display: inline-block; font-size: 12px; margin-left: 6px; }
  .due-date.overdue { color: #ef4444; font-weight: bold; }
  .card .move-left, .card .move-right, .card .delete-btn {
    font-size: 12px;
    padding: 2px 6px;
    margin-top: 6px;
    margin-right: 4px;
  }
  .empty-state {
    font-size: 13px;
    opacity: .6;
    padding: 8px 0;
  }
  .io-row { padding: 0 16px 16px; }
  .io-row label { font-size: 13px; display: block; margin-top: 8px; }
  #export-output, #import-input { width: 100%; height: 80px; }
</style>
</head>
<body>
<header>
  <h1>カンバンボード</h1>
  <div class="toolbar">
    <input id="search-input" type="text" placeholder="カードを検索">
    <button id="sort-priority-btn">優先度で並べ替え</button>
    <button id="undo-btn">取り消す</button>
    <button id="archive-done-btn">doneをアーカイブ</button>
    <button id="export-btn">エクスポート</button>
    <button id="import-btn">インポート</button>
    <button id="theme-toggle">ダークモード</button>
  </div>
  <div class="add-row">
    <input id="new-card-input" type="text" placeholder="カードのタイトル">
    <select id="new-card-priority">
      <option value="low">low</option>
      <option value="medium">medium</option>
      <option value="high">high</option>
    </select>
    <input id="new-card-due" type="date">
    <button id="add-card-btn">追加</button>
  </div>
  <div class="stats">全カード: <span id="total-count">0</span></div>
</header>

<div id="board">
  <div class="column" data-status="todo">
    <div class="column-title">To Do</div>
    <div class="column-count">0</div>
    <div class="cards"></div>
  </div>
  <div class="column" data-status="doing">
    <div class="column-title">Doing</div>
    <div class="column-count">0</div>
    <div class="cards"></div>
  </div>
  <div class="column" data-status="review">
    <div class="column-title">Review</div>
    <div class="column-count">0</div>
    <div class="cards"></div>
  </div>
  <div class="column" data-status="done">
    <div class="column-title">Done</div>
    <div class="column-count">0</div>
    <div class="cards"></div>
  </div>
</div>

<div class="io-row">
  <label>エクスポート(JSON)</label>
  <textarea id="export-output"></textarea>
  <label>インポート(JSON)</label>
  <textarea id="import-input"></textarea>
</div>

<script>
(function () {
  var STORAGE_KEY = "kanban-cards";
  var ORDER = ["todo", "doing", "review", "done"];
  var cards = load();
  var undoStack = [];

  function load() {
    try {
      var s = localStorage.getItem(STORAGE_KEY);
      return s ? JSON.parse(s) : [];
    } catch (e) { return []; }
  }
  function save() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(cards));
  }
  function snapshot() {
    undoStack.push(JSON.parse(JSON.stringify(cards)));
    if (undoStack.length > 50) undoStack.shift();
  }
  function todayStr() {
    var d = new Date();
    return d.getFullYear() + "-" +
      String(d.getMonth() + 1).padStart(2, "0") + "-" +
      String(d.getDate()).padStart(2, "0");
  }
  function newId() {
    return "c" + Date.now() + "_" + Math.floor(Math.random() * 1e6);
  }

  function render() {
    var search = document.getElementById("search-input").value.trim().toLowerCase();
    ORDER.forEach(function (st) {
      var col = document.querySelector('.column[data-status="' + st + '"]');
      var list = col.querySelector(".cards");
      list.innerHTML = "";
      var colCards = cards.filter(function (c) { return c.status === st; });

      colCards.forEach(function (c) {
        var card = document.createElement("div");
        card.className = "card";
        card.dataset.id = c.id;
        card.dataset.priority = c.priority;

        var t = document.createElement("div");
        t.className = "card-title";
        t.textContent = c.title;
        t.title = "ダブルクリックで編集";
        t.addEventListener("dblclick", function () { editTitle(t, c); });
        card.appendChild(t);

        var badge = document.createElement("span");
        badge.className = "priority-badge";
        badge.dataset.p = c.priority;
        badge.textContent = c.priority;
        card.appendChild(badge);

        if (c.due) {
          var d = document.createElement("span");
          d.className = "due-date";
          d.textContent = c.due;
          if (c.due < todayStr()) d.classList.add("overdue");
          card.appendChild(d);
        }

        var left = document.createElement("button");
        left.className = "move-left";
        left.textContent = "←";
        left.addEventListener("click", function () { moveCard(c.id, -1); });

        var right = document.createElement("button");
        right.className = "move-right";
        right.textContent = "→";
        right.addEventListener("click", function () { moveCard(c.id, 1); });

        var del = document.createElement("button");
        del.className = "delete-btn";
        del.textContent = "×";
        del.addEventListener("click", function () { deleteCard(c.id); });

        card.appendChild(left);
        card.appendChild(right);
        card.appendChild(del);

        if (search && c.title.toLowerCase().indexOf(search) === -1) {
          card.classList.add("hidden");
        }
        list.appendChild(card);
      });

      col.querySelector(".column-count").textContent = colCards.length;

      if (colCards.length === 0) {
        var empty = document.createElement("div");
        empty.className = "empty-state";
        empty.textContent = "カードがありません";
        list.appendChild(empty);
      }

      if (st === "doing" && colCards.length > 3) {
        col.classList.add("wip-exceeded");
      } else {
        col.classList.remove("wip-exceeded");
      }
    });
    document.getElementById("total-count").textContent = cards.length;
  }

  function addCard() {
    var title = document.getElementById("new-card-input").value.trim();
    if (!title) return;
    snapshot();
    cards.push({
      id: newId(),
      title: title,
      status: "todo",
      priority: document.getElementById("new-card-priority").value,
      due: document.getElementById("new-card-due").value
    });
    document.getElementById("new-card-input").value = "";
    save();
    render();
  }

  function moveCard(id, dir) {
    var c = null;
    for (var i = 0; i < cards.length; i++) {
      if (cards[i].id === id) { c = cards[i]; break; }
    }
    if (!c) return;
    var idx = ORDER.indexOf(c.status);
    var ni = idx + dir;
    if (ni < 0 || ni >= ORDER.length) return; // 端では何もしない
    snapshot();
    c.status = ORDER[ni];
    save();
    render();
  }

  function deleteCard(id) {
    snapshot();
    cards = cards.filter(function (c) { return c.id !== id; });
    save();
    render();
  }

  function editTitle(el, c) {
    var input = document.createElement("input");
    input.value = c.title;
    el.replaceWith(input);
    input.focus();
    input.select();
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        var v = input.value.trim();
        if (v && v !== c.title) {
          snapshot();
          c.title = v;
          save();
        }
        render();
      } else if (e.key === "Escape") {
        render();
      }
    });
  }

  // 追加
  document.getElementById("add-card-btn").addEventListener("click", addCard);
  document.getElementById("new-card-input").addEventListener("keydown", function (e) {
    if (e.key === "Enter") addCard();
  });

  // 検索
  document.getElementById("search-input").addEventListener("input", render);

  // 優先度ソート
  document.getElementById("sort-priority-btn").addEventListener("click", function () {
    snapshot();
    var rank = { high: 0, medium: 1, low: 2 };
    cards.sort(function (a, b) { return rank[a.priority] - rank[b.priority]; });
    save();
    render();
  });

  // 取り消し
  document.getElementById("undo-btn").addEventListener("click", function () {
    if (undoStack.length) {
      cards = undoStack.pop();
      save();
      render();
    }
  });

  // doneアーカイブ
  document.getElementById("archive-done-btn").addEventListener("click", function () {
    if (!cards.some(function (c) { return c.status === "done"; })) return;
    snapshot();
    cards = cards.filter(function (c) { return c.status !== "done"; });
    save();
    render();
  });

  // エクスポート
  document.getElementById("export-btn").addEventListener("click", function () {
    document.getElementById("export-output").value = JSON.stringify(cards, null, 2);
  });

  // インポート
  document.getElementById("import-btn").addEventListener("click", function () {
    try {
      var data = JSON.parse(document.getElementById("import-input").value);
      if (!Array.isArray(data)) throw new Error("not array");
      snapshot();
      cards = data;
      save();
      render();
    } catch (e) {
      alert("JSONの形式が不正です");
    }
  });

  // テーマ
  document.getElementById("theme-toggle").addEventListener("click", function () {
    document.body.classList.toggle("dark");
  });

  render();
})();
</script>
</body>
</html>
```

20個の要件をすべて満たしています:

- **(1)** `#board` に4つの `.column`（`data-status` = todo/doing/review/done）と `.column-title`
- **(2)** `#new-card-input` + `#add-card-btn` で `.card`（一意の `data-id`）を todo 列に追加
- **(3)** 本文は `.card-title`、Enter キーでも追加可能
- **(4)** `.move-right` / `.move-left` で隣列へ移動、端では何もしない
- **(5)** `.delete-btn` で削除（confirm 不使用）
- **(6)** `.card-title` のダブルクリックでインライン編集、Enter で確定
- **(7)** `.column-count` に各列の枚数
- **(8)** `#search-input` で一致しないカードに `.hidden`
- **(9)** localStorage の `"kanban-cards"` に保存、リロード後も残る
- **(10)** `#new-card-priority`（low/medium/high）、`data-priority` と `.priority-badge`
- **(11)** `#new-card-due`（date）、`.due-date` 表示、期限が今日より前なら `.overdue`
- **(12)** `#sort-priority-btn` で high → medium → low に並べ替え
- **(13)** `#theme-toggle` で body に `.dark` を付与/解除
- **(14)** `#export-btn` で JSON を `#export-output` に書き出し
- **(15)** `#import-input` + `#import-btn` で全カードを置き換え
- **(16)** `#undo-btn` で直前の操作（追加・削除・移動）を1回取り消し
- **(17)** doing 列が3枚超で `.wip-exceeded` を付与
- **(18)** `#archive-done-btn` で done 列を全削除
- **(19)** `#total-count` に総枚数
- **(20)** 空の列に `.empty-state`（「カードがありません」）を表示
