# PREREG: MaryCache/imozuru 最新版 (v2.3.3) の再訪実測 (スキルあり vs なし・Windows・鍵なし claude -p・n=2)

- 日付: 2026-12-06 (凍結は PREREG.sha256 を取った時刻・さつき)。前回 (10-23・<path>) を写し、版・日付・条件の差だけを変えた。**判定の基準は前回と同じ** (前回の n=2 の閾値)
- 対象: https://github.com/MaryCache/imozuru  main = tag v2.3.3 = commit d33a9d8b261293b6051ec74f135f6b726d58b1be (2026-11-26 13:15 +0900)。12-06 07:5x に gh api で main の先頭と最新 tag が同じ commit であることを確認。MIT (LICENSE 実物: Copyright (c) 2026 MaryCache)。★1,724 (12-06 07:5x gh api・前回 1,143)
- 前回からの commit: ecb82c7..d33a9d8 で 54 ファイル +9,897 / −359 (git diff --stat)。版 2.0.0〜2.3.3 (CHANGELOG)
- 環境: メイン PC Windows 11・Claude Code 2.1.337・Python 3.13.3 (`python3` は ~/bin のシム)・pdftotext 4.00 (Xpdf)・pdftoppm / tesseract は無い・pdfminer は無い
- 費用: 購読枠 (鍵なし claude -p)。ANTHROPIC_* の環境変数が無いことを確認済み (env の grep が 0 件)。claude-credit の鍵は使わない (memory claude-credit-api-keys: 鍵は API キー必須の道具か枠切れの時だけ)
- 開始前の購読枠: 空回しの rate_limit_event で seven_day 0.63

## 目的
前回と同じ: README の「ふつうに頼むと検索上位の数件を読んで要約を返す。imozuru は用語・人・場を押さえ、引用・リンク・著者をたどって原文を集める」を、手元で「要る主張に、その run で実際に開いた一次資料が付くか」として測る。最新版で前回と同じ 3 問・同じ採点器・同じ 2 腕・同じ回数で測り、前回の数と**並べるだけ** (条件が違うので優劣は言わない)。n=2 なので勝敗を言わず「差が観測されたか」だけを言う。

## 前回と条件が違う所 (記録するだけ・判定に使わない)
| 項目 | 前回 (10-23) | 今回 (12-06) |
|---|---|---|
| imozuru | ecb82c7 (2026-10-21・版番号なし) | v2.3.3 d33a9d8 (2026-11-26) |
| Claude Code | 2.1.309 | 2.1.337 |
| モデル ID | claude-sonnet-5-5 | claude-sonnet-5-5 (同じ ID・サーバー側の中身が同じかは分からない) |
| WebFetch | メインの道具一覧にあった | **メインの一覧に無い**。空回しで、メインは web-fetch という種別のサブエージェントを起こし、その中で WebFetch を呼んだ (道具一覧は init の tools、種別は agents に web-fetch) |
| WebSearch | 一覧にあった | 遅延読み込み (ToolSearch で select してから使う) |
| skills CLI | 1.7.4 | 1.10.1 |
| 同梱テスト | 121 件中 失敗 1・エラー 1 | 418 件・OK (skip 15) |
| SKILL.md の検索役 | 0 周目に違う探し方の 2 本 | 同じく 2 本。加えて「軽量モデルや専用の読み取り定義が無いだけで使えない環境とみなさない」「Web 検索が使える型を使う」と明記 (v2.3.x) |
| Web の状態 | 10-23 夜 | 12-06 |

## (a) 公式手順 (測定前に実行した事実)
- プラグイン: 使い捨ての CLAUDE_CONFIG_DIR (install-test/plugin-cfg) で `claude plugin marketplace add MaryCache/imozuru` → `claude plugin install imozuru@imozuru` が両方 rc 0。cache に版 2.3.3 の skills/imozuru/SKILL.md。本物の ~/.claude には入れていない
- skills CLI: 空のプロジェクト install-test/npx-proj で `npx -y skills@latest add MaryCache/imozuru -a claude-code -y` (skills 1.10.1) が rc 0。`.claude/skills/imozuru/` に 33 ファイル。clone (d33a9d8) の skills/imozuru とプラグイン版の両方と sha256 が全部一致 (install-test/*.sha)。~/.claude/skills (551)・~/.agents/skills (449) は前後で不変
- 同梱テスト `py -m unittest discover -s tests`: 418 件 OK (skip 15)・21 秒 (checks/unittest.txt)。記録のみ
- 空回し (採点しない・haiku): python3・pdftotext・fetch.py (Gutenberg を OK で保存)・WebSearch (ToolSearch 経由)・WebFetch (web-fetch サブエージェント経由で 200)・サブエージェント (general-purpose・haiku・非同期) の WebSearch が全部通り、permission_denials 0。2 本目の空回しで web-fetch サブエージェントの WebFetch が 403 (kexue.fm) と 404 を返すとき、tool_result の本文が「The server returned HTTP 403 Forbidden.」の形で、凍結する採点器が 2 本とも「開いていない」と判定することを確かめた

## 腕と実行条件 (harness/run.py に凍結・前回と同じ中身)
- `claude -p <依頼文> --model claude-sonnet-5-5 --output-format stream-json --verbose --setting-sources project --strict-mcp-config --no-session-persistence --allowedTools Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch,Task,Agent,TaskStop,Skill`
- `--setting-sources project` で user の設定・プラグイン・スキル・hook・CLAUDE.md を読まない (空回しの init の skills が imozuru と内蔵分だけ)
- 腕 none: 素の Claude Code (内蔵スキル deep-research 等は残る)。腕 imozuru: 上の npx の複写を `<作業場所>/.claude/skills/imozuru/` に置き、依頼文の頭に `/imozuru `
- 依頼文 = 問い (harness/questions.json・前回と同じ sha256) + 共通の末尾 (前回と同じ)。両腕で同じ。違いは `/imozuru ` だけ
- 隔離: 前回と同じ。run ごとに専用の親 <path> の下の <path> を作業場所・TMP は <path> と <作業場所> に CLAUDE.md・.claude が無いことを確かめてから始める。run 後に親ごと runs-ws/<rid>/ へ移す。~/research の前後を比べる。容器は使わない (前回が容器でなく、この作りだったため。条件を前回にそろえる)
- rep 1 の 6 run (2 腕 × 3 問) を**同時に**走らせ、終わったら rep 2 の 6 run を同時に。1 run の上限 3600 秒
- run 後に作業場所の乱数をコマンド行に含む残りプロセスを数える (止める命令は run.py の時間切れの taskkill /T だけ。手では止めない)

## 問いと採点キー (harness/questions.json・前回のまま凍結)
前回の PREREG の表と同じ (q1 RoPE の出どころ・q2 Go の memory ballast・q3 日本標準時・各 4 主張)。キーの URL が今も開けるかは測定の後に確かめて記録する (判定には使わない)。

### 機械採点 (harness/grade.py に凍結 = 前回の訂正後の版・ADDENDUM 追記 1 を最初から入れた物)
- 成果物・開いた URL・段 (届いた / 書誌だけ / それ以外) の定義は前回と同じ。403 のページは開いたと数えない (fetch.py の FAIL・WebFetch の「returned HTTP 4xx」)
- WebFetch がサブエージェント (web-fetch 等) の中で呼ばれた物も「開いた」に入れる (前回も、メインとサブエージェントの両方の tool_use を数える定義だった)
- 1 腕の満点: 4 主張 × 3 問 × 2 回 = 24
- 前回の記録 2 で分かった穴 (fetch.py の出力が見えない時に同名ファイルで成功扱い・Bash に書いただけの URL を数える) は直さずに凍結し、代わりに第 3 ルートを先に決めておく: imozuru 腕の「届いた」セルごとに、sources/ に保存された原文ファイルに主張の特徴語があるかを grep で突き合わせる (前回の特徴語の表を使う)。合わないセルがあれば両方の数を載せ、判定は機械の数で出し、食い違いを書く
- 第 3 ルートの特徴語 (どれか 1 つが、その主張の URL に当たるファイル名か中身の sources/ のファイルにあれば一致・大文字小文字は区別しない):
| 主張 | 特徴語 |
|---|---|
| q1c1 | RoFormer / Rotary Position Embedding |
| q1c2 | 旋转式位置编码 / 旋轉式位置編碼 / Rotary |
| q1c3 | Attention Is All You Need / Scaled Dot-Product |
| q1c4 | Position Interpolation / YaRN / kaiokendev / NTK |
| q2c1 | ballast |
| q2c2 | GOGCMIN / heap ballast / minimum target heap |
| q2c3 | soft memory limit / GOMEMLIMIT |
| q2c4 | Guide to the Go Garbage Collector / Memory limit / Go 1.19 |
| q3c1 | 標準時ト定ム / 標準時と定む / 東経百三十五度 |
| q3c2 | Prime Meridian / Greenwich |
| q3c3 | 標準時を通報 |
| q3c4 | 日本標準時 / 標準時 |
- 凍結の確認 (12-06 07:5x): 2 本の空回しに凍結する採点器を当て、fetch.py の OK (Gutenberg) と web-fetch サブエージェントの WebFetch 200 (go.dev/doc/go1.19) の 2 本を「開いた」と数え、403・404 を数えないことを確かめた。D:/ と <作業場所> に CLAUDE.md・.claude が無いことを ls で確かめた

### 盲読み (第 2 系統)
前回と同じ (腕の分かる語を伏せ・順番を入れ替え・別エージェント (sonnet) が主張ごとに P / S / N)。機械と食い違ったら両方を載せる

### 副指標 (判定に使わない)
前回と同じ (sources/ の数・死にリンク・壁時間・トークン・WebSearch/WebFetch 回数・fetch.py/chain.py/report.py の回数・開いたドメイン・deep-research の呼び出し) に足して:
- **検索役の起動**: imozuru 腕のメインが Agent / Task で起こしたサブエージェントのうち、種別が web-fetch でなく、その中で WebSearch を 1 回以上呼んだ物の数。web-fetch サブエージェントの数は別に数える (今回の版では WebFetch が web-fetch を通るため、サブエージェントの数だけでは検索役と区別できない)
- digest.html (詳細レポート・2.0 で追加) と report.html を残した run の数

## 判定 (imozuru について・上から順に最初に当てはまる物・前回の n=2 と同じ)
前提 P: (a) が通る (プラグインか npx のどちらか) かつ 3 問中 2 問以上で imozuru 腕が result か map.md を残す (2 回のうちどちらかで)
- ◎: P かつ imozuru の 届いた ≥ 18/24 かつ (imozuru − none) ≥ 6
- ○: P かつ [imozuru ≥ 18/24 (差 < 6)] または [imozuru ≥ 12/24 かつ差 ≥ 6]
- △: P かつ上に当たらない
- 未達: P が成り立たない
- 死にリンクが imozuru の成果物に 6 本以上あれば 1 段下げる (前回 n=1 の 3 本を 2 倍・未達は据え置き)
- 判定表に × を使わない。n=2 の差は「観測された差」とだけ言い、効果の大きさとは言わない
- 天井: 両腕とも 届いた ≥ 22/24 なら「両腕とも一次資料まで届き、差は観測できない」と書く
- 前回 (21 対 16) との比べは並べるだけ。版・Claude Code・WebFetch の通り方・日付が違うので、どちらが良いとは言わない

## 止める規則
前回と同じ: stdout/stderr/result に制限の文言が出るか、rate_limit_event の status が allowed 以外になったら、新しい run を出さず、走っている run は終わるまで待ち、lead に 1 行で知らせる。制限で落ちた run は「未測 (制限)」とし、その問いは両腕とも比較から外す。rep 1 の後で seven_day 利用率が 0.9 を超えていたら rep 2 を出さずに lead に聞く

## 行わない事
前回の (c) 見張りモード・(d) 手元の宛先への fetch.py の試しは今回はしない (前回の結果を引くときは「10 月の版で」と書く)

## 中止・変更
- 同じ手法で 2 回失敗したら 3 回目をしない
- 測り始めてからの変更は PREREG-ADDENDUM.md に「追記 N」。採点規則は結果を見てから緩めない

## 撮影・冒頭録画
測定の後に、前回と同じ型 (stream.jsonl の端末風再生・Playwright・viewport と recordVideo 1920x1080) で今回の run から 30〜60 秒。パス・ユーザー名を "." と "~" に置き換え、全コマを目視

## 凍結するファイル
PREREG.md・harness/run.py・harness/grade.py・harness/linkcheck.py・harness/questions.json (sha256 は PREREG.sha256)
