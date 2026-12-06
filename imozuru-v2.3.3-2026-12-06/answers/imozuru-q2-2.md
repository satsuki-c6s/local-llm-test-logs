# Go の memory ballast：出どころ・開発チームの扱い・今の代わり

## 結論
- 広く知られるきっかけは2019年の Twitch の記事ですが、言葉と手法はそれ以前からありました。
- Go チームは ballast を「サポート外で、落とし穴がある回避策」と位置づけています。
- 公式の仕組みは Go 1.19 の `GOMEMLIMIT` / `debug.SetMemoryLimit` です。ただしこれは**上限**で、ballast が作っていた**下限（最小ヒープ）**を直接指定する機能はありません。

## 1. どこから出て、どう広まったか

| 時期 | 出来事 | 根拠 |
|---|---|---|
| 2017-04 | cespare 氏が「コンパイラに heap ballast を足す？」と軽く発言。確認できた最古の使用例 | [#19839](https://github.com/golang/go/issues/19839#issuecomment-291651918) |
| 2017-12 | 同氏が最小ヒープ目標を提案。回避策として、大きさを動的に変える ballast を説明 | [#23044](https://github.com/golang/go/issues/23044) |
| 2018-09 | 別の利用者も「ballast 方式を使うだろう」と発言 | [#23044 コメント](https://github.com/golang/go/issues/23044#issuecomment-422545902) |
| 2019-04 | Ross Engers 氏の Twitch の記事（10 GiB の配列） | [記事](https://blog.twitch.tv/en/2019/04/10/go-memory-ballast-how-i-learnt-to-stop-worrying-and-love-the-heap/) |
| 2019-06〜07 | OpenTelemetry Collector と Cortex が採用 | [OTel #45](https://github.com/open-telemetry/opentelemetry-collector/pull/45)、[Cortex #1489](https://github.com/cortexproject/cortex/pull/1489) |
| 2022-01 | Loki が、Twitch の記事と Cortex の PR を参考に追加 | [Loki #5081](https://github.com/grafana/loki/pull/5081) |

**最初の考案者は特定できていません。** 2017年4月より前は網羅的に調べていません。

**報告された効果（各書き手の自己報告）**
- Twitch：GC 回数が約99%減、CPU 使用率が約30%減、ピーク時の p99 API レイテンシが約45%減。GC の停止時間は大きく変わらず、レイテンシ改善は GC assist（割り当て側が負担するマーク作業）の減少によると説明しています（[記事](https://blog.twitch.tv/en/2019/04/10/go-memory-ballast-how-i-learnt-to-stop-worrying-and-love-the-heap/)）。
- Omnition（OTel の PR）：スループットが30〜50%増（[#45](https://github.com/open-telemetry/opentelemetry-collector/pull/45)）。

**落とし穴**
- 「触らなければ物理メモリを使わない」は実装依存です。Windows では常にコミット扱いになります（[設計文書 44309](https://github.com/golang/proposal/blob/master/design/44309-user-configurable-memory-target.md)）。
- ランタイムがゼロ埋めして RSS に乗ることがあります（[golang-nuts 2022](https://groups.google.com/g/golang-nuts/c/66d0cItfkjY)、[中国語の事例](https://h-cheung.gitlab.io/posts/%E8%AE%B0%E4%B8%80%E6%AC%A1%E5%86%85%E5%AD%98%E5%8D%A0%E7%94%A8%E5%BC%82%E5%B8%B8%E6%8E%92%E6%9F%A5-memory-ballast-%E8%A2%AB%E5%88%86%E9%85%8D%E4%BA%86%E7%89%A9%E7%90%86%E5%86%85%E5%AD%98)）。
- ローカル変数の ballast は、コンパイラが不要と判断すると回収されます（[#36374](https://github.com/golang/go/issues/36374#issuecomment-570655445)）。

## 2. Go 開発チームの扱い

- **使い方の説明（2019）**：aclements 氏は、グローバル配列は当時 GC の起動計算に数えられず、ヒープに確保したものを指すグローバル変数なら ballast として働くと答えています（[コメント](https://github.com/golang/go/issues/23044#issuecomment-513829817)）。
- **最小ヒープ提案（#23044）**：2020年2月に別の issue へ寄せる形で閉じられました（[rsc 氏](https://github.com/golang/go/issues/23044#issuecomment-591581101)）。提案者は不満を述べ、ballast が標準の対処として定着してしまったと指摘しました（[コメント](https://github.com/golang/go/issues/23044#issuecomment-605543448)）。同年11月に Knyszek 氏は、最小値を設定可能にするだけでは済まないと説明しています（[コメント](https://github.com/golang/go/issues/23044#issuecomment-723262216)）。
- **`SetMemoryTarget` 提案（2021、#44309）**：ballast を安全で移植性のある API にする案でした（[設計文書](https://github.com/golang/proposal/blob/master/design/44309-user-configurable-memory-target.md)）。メモリ上限案が受理され、この案が向く用途の反応もなかったため、[取り下げられました](https://github.com/golang/go/issues/44309#issuecomment-964775940)。
- **ソフトメモリ上限（2021、#48409）**：目的の一つに「ballast のようなサポート外の調整を避ける」を挙げ、移植性がなく将来も動く保証がないとしています（[設計文書](https://github.com/golang/proposal/blob/master/design/48409-soft-memory-limit.md)）。
- **2022年**：Knyszek 氏は「ballast は本質的に常に少し危うい」と述べ、`GOMEMLIMIT` と `GOGC=off` では駄目な事情があるのかと問い返しています（[golang-nuts](https://groups.google.com/g/golang-nuts/c/66d0cItfkjY)）。
- **関連する改善**：Go 1.18 から、スタック走査などヒープ以外の GC 作業も GC の頻度に反映されます（[リリースノート](https://go.dev/doc/go1.18)）。ballast はこの未計上分の代役にもなっていたので（[#42430](https://github.com/golang/go/issues/42430)）、その用途の必要性は下がったと私は推測します。

## 3. 今の代わりと、公式の言い分

Go 1.19 でソフトメモリ上限が入りました。[リリースノート](https://go.dev/doc/go1.19)は、数百 MB 以上の上限なら安定して本番で使えるとしています。保存した GC ガイド、1.19 のリリースノート、[1.19 の公式ブログ](https://go.dev/blog/go119runtime)には「ballast」という語は出てきませんでした。

[公式 GC ガイド](https://go.dev/doc/gc-guide)の要点：
- **向く場面**：実行環境を管理でき、メモリをその Go プログラムが専有する場合（固定メモリのコンテナの Web サービスなど）。**5〜10%の余裕**を残すのが目安です。
- **構成**：上限を設定して `GOGC` を上げます。`GOGC=off` でも上限は守られ、その上限での GC 頻度は最小になります。
- **避ける場面**：
  - メモリを他のプログラムと分け合う可能性があるときの `GOGC=off`
  - 利用者の手元の CLI など、管理できない環境での上限設定
  - すでに上限ぎりぎりのプログラムで、OOM 回避のために上限を設定すること
- **限界**：上限はソフトです。GC が回り続ける状態（スラッシング）を抑えるため、GC の CPU 使用はおよそ50%で制限され、その場合メモリは上限を超えます。

**足りないもの**
- 最小ヒープを指定する機能はありません。2023年に Knyszek 氏は、関心不足などで却下されたと[説明](https://github.com/golang/go/issues/58106#issuecomment-1409384622)し、近いうちに新しい調整項目が増える可能性は[とても低い](https://github.com/golang/go/issues/58106#issuecomment-1409721048)と述べています。
- 上限付近で GC の CPU 使用が長く高止まりする報告の [#58106](https://github.com/golang/go/issues/58106) は、取得時点で open です。
- コンテナの上限から `GOMEMLIMIT` を自動設定する提案 [#75164](https://github.com/golang/go/issues/75164) も open です。Knyszek 氏は条件付きで賛成しつつ、「なぜ90%か」などの根拠を[課題に挙げています](https://github.com/golang/go/issues/75164#issuecomment-3246093816)。

**利用側の動き**
- OTel Collector は ballast を2023年12月に[非推奨化](https://github.com/open-telemetry/opentelemetry-collector/pull/8803)し（k8s の例は上限の80%を `GOMEMLIMIT` に設定）、2024年9月に[削除](https://github.com/open-telemetry/opentelemetry-collector/pull/10671)しました。
- ある利用者は、ballast を外して `GOMEMLIMIT` だけにするとメモリが大きく減り、スループットが上がったと[報告](https://github.com/open-telemetry/opentelemetry-collector/issues/8343#issuecomment-1948626950)しています。
- 公式以外の道具には、cgroup 上限の90%を自動設定する [automemlimit](https://github.com/KimMachineGun/automemlimit) があります。
- Uber は `GOGC` を動的に調整する方式で約7万コアを削減したと[報告](https://www.uber.com/blog/how-we-saved-70k-cores-across-30-mission-critical-services/)しています（2021年12月、Go 1.19 より前）。

**私の提案（公式の文言ではありません）**：専有コンテナなら、まず `GOMEMLIMIT` を上限の90〜95%にし、`GOGC` を上げながら GC 回数、GC の CPU 使用率、RSS を測ってください。`GOGC=off` は専有が確実な場合に限るのが無難です。

## 調査の記録

1. **区切った理由**：6つの論点すべてに原文の場所が付きました（検索役の周1回と、原文をたどる周1回）。ただし「知見の集まる場所」と「出どころ」は一部のみです。飽和は数えていません。
2. **論点ごとの原文**（`sources/` 内、数字は行番号）

| 論点 | 場所 |
|---|---|
| 知見の集まる場所 | `knyszek-2021-memory-target-design.md:20`、`github-loki-5081-ballast.md:27` |
| 出どころ | `github-golang-go-19839-count-globals.md:70`、`github-golang-go-23044-min-heap.md:55` |
| 広まりと失敗 | `engers-2019-go-memory-ballast.md:116`、`golang-nuts-heap-ballast-risk.md:313` |
| チームの扱い | `knyszek-2021-soft-memory-limit-design.md:20`、`github-golang-go-44309-memory-target.md:56` |
| 今の代わり | `go-gc-guide.md:519`、`:536` |
| 置き換えと不足 | `github-otel-collector-8803.md:15`、`github-golang-go-58106-gomemlimit-gc-cpu.md:296` |

3. **届かなかったもの**：2017年4月より前の使用例は未網羅です。日本語の ballast 専門記事は検索では見つからず、Zenn や Qiita の直接巡回はしていません。講演動画は探していません。
4. **読むもの**（`<path>
   - `digest.html`（詳細レポート）、`report.html`（抜き書き）
   - `sources\go-gc-guide.md`：511〜573行の推奨と禁止事項
   - `sources\knyszek-2021-memory-target-design.md`：冒頭と361〜389行の ballast の評価
   - `sources\github-golang-go-23044-min-heap.md`：32〜60行と415行以降の経緯
5. **ログインや有料で読めず重要そうなもの**：該当するものはありません。
6. **進め方の問題**
   - 検索役の全検索結果は `queries.jsonl` に入れておらず、記録は抜粋だけです。そのためレポートの検索記録は不完全です。
   - Uber の記事は通常の取得が HTTP 406 だったため、サンドボックスを有効にした Playwright（手元の Chrome）で取り直しました。
   - GitHub の issue と PR は `gh` で取得して取り込みました。補助スクリプトと中間ファイルも調査フォルダ内にあります。
   - 裏で動いている処理はありません。

7. この結果は、ご自身の感覚と合いましたか？