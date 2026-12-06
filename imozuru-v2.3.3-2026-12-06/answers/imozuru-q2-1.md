検索役を2本（起源と普及の担当、公式の扱いと代替の担当）起動しました。両方の結果が戻ったら、原文の保存に進みます。

# Go の memory ballast：起源、開発チームの扱い、今の代わり

## 要点
- 見つけた中で最も古いのは、**2014年1月**に Dmitry Vyukov（dvyukov）が issue で勧めたコメントです。広く知られるきっかけは **2019年の Twitch の記事**とみられます。
- Go 側はこの手を「非サポート」「落とし穴がある」と位置づけ、**Go 1.19 のメモリ上限（`GOMEMLIMIT`）**を入れました。
- ただし `GOMEMLIMIT` は**上限**で、ballast は実質的な**下限**です。同じものではありません。

## 1. どこから出て、どう広まったか
| 時期 | 出来事 | 出典 |
|---|---|---|
| 2014-01 | dvyukov が `var ballast = make([]byte, 64<<20)` を足せば GC 頻度が大きく下がると助言し、報告者が Go 1.2 で効くことを確認した | [issue 7126](https://github.com/golang/go/issues/7126#issuecomment-66090216) |
| 2017-12 | Caleb Spare（cespare）が最小ヒープ目標を提案。自社では ballast を「ひどい回避策」として使っていると書いた | [issue 23044](https://github.com/golang/go/issues/23044) |
| 2019-04 | Twitch の Ross Engers が 10 GiB の ballast を紹介。GC 回数は約99%減、CPU は約30%減、ピーク時の p99 レイテンシは約45%改善と報告した | [Twitch の記事](https://blog.twitch.tv/en/2019/04/10/go-memory-ballast-how-i-learnt-to-stop-worrying-and-love-the-heap) |
| 2020-03 | Spare が、コミュニティはこれを標準的な直し方として取り込んでしまったと書き、Twitch の記事が出回っていることにも触れた | [コメント](https://github.com/golang/go/issues/23044#issuecomment-605543448) |
| 2021-10 | TiDB が ballast の設定を追加。2GB で tps 約+16.8%、CPU 約-16.3% と説明している | [TiDB PR 29121](https://github.com/pingcap/tidb/pull/29121) |
| 〜2024-09 | OpenTelemetry Collector は `memory_ballast` 拡張を持っていたが、[非推奨にして](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.108.0/extension/ballastextension/README.md)、[削除した](https://github.com/open-telemetry/opentelemetry-collector/pull/10671)（v0.109.0） | 左のリンク |

Grafana Loki の[現行の設定リファレンス](https://grafana.com/docs/loki/latest/configure/)には、今も `ballast_bytes`（既定 0）が載っています。

### 失敗や注意点
- Twitch の記事は、触らなければ物理メモリを食わないと説明しています（[記事](https://blog.twitch.tv/en/2019/04/10/go-memory-ballast-how-i-learnt-to-stop-worrying-and-love-the-heap)）。
- 実際には、ページが再利用されるとゼロ埋めされて RSS を丸ごと食うことがあります（[利用者の報告](https://github.com/golang/go/issues/56764)、[中国語の個人記事](https://h-cheung.gitlab.io/zh-tw/posts/%E8%AE%B0%E4%B8%80%E6%AC%A1%E5%86%85%E5%AD%98%E5%8D%A0%E7%94%A8%E5%BC%82%E5%B8%B8%E6%8E%92%E6%9F%A5-memory-ballast-%E8%A2%AB%E5%88%86%E9%85%8D%E4%BA%86%E7%89%A9%E7%90%86%E5%86%85%E5%AD%98)）。
- Go チームの Michael Knyszek も「本質的に常に少し危うい」、特に Windows ではコミット済み扱いを避けられないと書いています（[golang-nuts 2022](https://groups.google.com/g/golang-nuts/c/66d0cItfkjY)）。
- ballast の変数がもう使われないとコンパイラが判断すると、解放されて ballast になりません（[Knyszek の説明](https://github.com/golang/go/issues/36374#issuecomment-570655445)）。

## 2. Go 開発チームの扱い
1. **2019-07**：Austin Clements は、`init` で `make` したスライスを指すグローバル変数なら ballast として働く、と使い方の質問に答えています（[コメント](https://github.com/golang/go/issues/23044#issuecomment-513829817)）。
2. **2020-02**：Russ Cox が、最小ヒープ提案 23044 を別の issue（29696）に寄せて閉じました（[コメント](https://github.com/golang/go/issues/23044#issuecomment-591581101)）。Spare はこれに[異議を述べています](https://github.com/golang/go/issues/23044#issuecomment-605543448)。
3. **2020-11**：Knyszek は、固定の下限は GC の開始タイミングを決める仕組み（pacer）に大きな支障を起こすと説明しました（[コメント](https://github.com/golang/go/issues/23044#issuecomment-723262216)）。同じ頃の [issue 42430](https://github.com/golang/go/issues/42430) は、ballast が pacer の勘定に入らない GC の仕事の身代わりになっていると書いています。
4. **2021-02**：ballast を公式 API に置き換える案 `SetMemoryTarget` が出ました。文書は ballast を、移植性がなく「非サポートで保守されていない」形で既に存在する API と表現しています（[設計文書 44309](https://github.com/golang/proposal/blob/master/design/44309-user-configurable-memory-target.md)）。
5. **2021-09**：メモリ上限の設計文書は、「heap ballast のような非サポートの GC 調整を避ける」ことを目的の一つに挙げました。移植性がなく、今後も動く保証がないとも書いています（[設計文書 48409](https://github.com/golang/proposal/blob/master/design/48409-soft-memory-limit.md)）。
6. **2021-11**：48409 は[採択](https://github.com/golang/go/issues/48409#issuecomment-959789755)され、44309 は[取り下げ](https://github.com/golang/go/issues/44309#issuecomment-964775940)られました。取り下げの理由は、48409 が採択され、44309 のほうが合う用途があるという声もなかったことです。

関連して、Go 1.18 からは `GOGC` の計算にスタックやグローバル変数などのルートも含まれます（[GC guide](https://go.dev/doc/gc-guide)）。

## 3. 今の代わりと、公式の説明
**保存して検索した公式文書には、"ballast" という語がありませんでした。** 対象は GC guide、Go 1.19・1.20・1.26 のリリースノート、`runtime` と `runtime/debug`、Go Blog の 2022年の記事です。「ballast はこれに置き換えよ」と直接書いた箇所は、この範囲にはありません。置き換えの意図が読めるのは、上の設計文書と Go チームの発言です。Knyszek は ballast の利用者に、`GOMEMLIMIT` と `GOGC=off` より ballast がよい理由は何かと[問い返しています](https://groups.google.com/g/golang-nuts/c/66d0cItfkjY)。

公式の説明は次のとおりです。
- Go 1.19 でソフトメモリ上限（`GOMEMLIMIT` / `debug.SetMemoryLimit`）が入り、`GOGC=off` でも守られます（[リリースノート](https://go.dev/doc/go1.19)）。
- `GOGC=off` と上限の組み合わせは、その上限を守るのに必要な最小の GC 頻度になります（[GC guide](https://go.dev/doc/gc-guide)）。
- `GOGC` を残すと、上限はピークを抑えるだけで、それ以外の間は `GOGC` の規則で GC が走ります（同上）。**`GOMEMLIMIT` を足すだけでは GC 回数は減らない**、ということです。
- 向くのは、専用コンテナの Web サービスのように環境を完全に管理できる場合です。余裕を 5〜10% 残すのが目安です（同上）。
- メモリを他のプログラムと分け合うなら、`GOGC=off` にしないよう書かれています（同上）。
- すでに限界に近いプログラムで、OOM を避けるために上限を設定しないようにとも書かれています（同上）。

### 私の提案（上の記述からの判断）
| 状況 | 設定 |
|---|---|
| 専用コンテナで、生存ヒープが上限より十分小さい | `GOMEMLIMIT` をコンテナ上限の 90〜95% にし、`GOGC=off` か大きめの値にする |
| 他のプロセスと同居している | `GOGC` を 100 より上げ、`GOMEMLIMIT` も併用する（[Knyszek の助言](https://groups.google.com/g/golang-nuts/c/66d0cItfkjY)） |
| メモリが逼迫している | 上限に頼らず、メモリを増やすか `GOGC` を下げる |

OpenTelemetry の「ハード上限の80%」は同プロジェクトの移行指示で、Go 公式の数字ではありません。

## 4. 代替の限界
- 上限が低すぎると GC が走り続けます（スラッシング）。緩和策として GC の CPU はおよそ50%に制限され、その分メモリは上限を超えます（[GC guide](https://go.dev/doc/gc-guide)、[Go Blog](https://go.dev/blog/go119runtime)）。
- 利用者からは、リークのあるアプリは長く苦しむより早く OOM してほしい（[報告](https://github.com/golang/go/issues/48409#issuecomment-1399433014)）、GC が最大80%のコアを使った（[報告](https://github.com/golang/go/issues/58106#issuecomment-1409307571)）という声があります。
- 最小ヒープを指定する機能はなく、[Knyszek は 2023年に](https://github.com/golang/go/issues/58106#issuecomment-1409384622)、提案は関心の薄さで退けられたと答えています。**2026-12-01** にも、新しい調整項目は原則として足さないとする一方、今の CPU 制限は考え直しが要るかもしれないと[書いています](https://github.com/golang/go/issues/58106#issuecomment-7328933030)（後者は[直後のコメント](https://github.com/golang/go/issues/58106#issuecomment-7329030819)）。
- 同じ 12-01 起票の [issue 83553](https://github.com/golang/go/issues/83553) は、CPU 制限が働かないままスループットが40%落ちる再現を示しています。起票者は、測定と分析を Claude で作って自分で確認したと明記しています。
- Go 1.26 では新しい GC（Green Tea）が既定になりました（[リリースノート](https://go.dev/doc/go1.26)）。コンテナの上限から `GOMEMLIMIT` を自動設定する案は、[提案の issue](https://github.com/golang/go/issues/75164) の段階です。

## 調査について
**区切った理由**：1周目を終え、調査の論点6つすべてに原文が付いたためです。

| 論点 | 原文の場所（`sources/`） |
|---|---|
| 知見の集まる場所（英語の issue と設計文書が中心） | `go-issue-23044.md:107`、`golang-nuts-ballast-rss.md:313` |
| 起源と効果 | `go-issue-7126-api.md:186-189`、`twitch-2019-go-memory-ballast.md:13,116` |
| 普及と失敗 | `go-issue-23044-comments.md:348`、`go-issue-56764.md:247` |
| 開発チームの扱い | `go-issue-23044-comments.md:318,382`、`go-issue-44309-comments.md:19` |
| 代替と公式の説明 | `go-doc-go119-release-notes.md:119`、`go-doc-gc-guide.md:456,519` |
| 代替の限界 | `go-doc-gc-guide.md:564`、`go-issue-58106-comments.md:59,1318` |

**届かなかったもの**
- 2014年より前の例は網羅していないので、「最初」とは言えません。
- ballast と `GOMEMLIMIT` を同じ条件で比べた本番の測定は、見つかりませんでした。
- 日本語で本人が測った移行記録も、見つかりませんでした。
- Loki と TiDB のその後は確かめていません。
- ログインや有料で読めずに残した重要資料はありません。

**ファイル**（`<path>
- `digest.html`：詳細レポート
- `report.html`：原文の抜き書き

**先に読むとよい原文**
- `sources/go-issue-23044-comments.md`：304行目以降。閉じられた経緯と、固定下限への反論です。
- `sources/go-proposal-48409-soft-memory-limit.md`：22〜92行目。なぜ上限を入れたかが分かります。
- `sources/go-doc-gc-guide.md`：381〜574行目。使ってよい場合と避ける場合です。

**調べ方で気づいた問題**
- 検索の記録（`queries.jsonl`）は全件ではありません。0周目は主要なヒットだけで、1周目の検索役2本の分はまとめて記録しました。
- 検索役の1本は、頼んだ検索のほかにページも開いていました。
- GitHub のコメントは、ログインなしの公開 API で取りました。取得記録には `user-browser` と出ますが、あなたのブラウザは使っていません（`log.md` に注記しました）。
- `python` コマンドが動かなかったため、`py -3` を使いました。

最後に一つ、この結果はあなたの感覚と合っていましたか？