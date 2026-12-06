# Go の memory ballast:由来、開発チームの扱い、今の代替手段

## 結論
- ballast を広めた代表的な記事は2019年の Twitch のブログですが、**Twitch が最初ではありません**。
- Go チームは設計文書で「サポートされていないチューニング」と位置づけ、代わりの公式な手段を **Go 1.19 のソフトメモリ上限(`GOMEMLIMIT` / `debug.SetMemoryLimit`)** として入れました。
- ただし **`GOMEMLIMIT` を足すだけでは、小さいヒープの GC 回数は減りません**。ballast の代わりにするには `GOGC` の変更も必要です。

## 1. 由来と広まり方

| 時期 | 出来事 |
|---|---|
| 2014年1月 | Dmitry Vyukov が、GC が頻発する再現プログラムに `var ballast = make([]byte, 64<<20)` を足せば GC 頻度が大きく下がると助言([#7126](https://github.com/golang/go/issues/7126#issuecomment-66090216))。本番向けの推奨ではなく、不具合調査の中の発言です |
| 2015〜2016年 | 再現コードで `ballast` という変数名が使われる([#12967](https://github.com/golang/go/issues/12967#issuecomment-149429378)、[#14406](https://github.com/golang/go/issues/14406))。Austin Clements は "I love the term" と反応([#14420](https://github.com/golang/go/issues/14420#issuecomment-190451352)) |
| 2017年12月 | Caleb Spare が最小ヒープサイズ指定を提案。自社で使う、大きさを動的に変える ballast を "awful workaround"(ひどい回避策)として紹介([#23044](https://github.com/golang/go/issues/23044)) |
| 2019年4月 | Ross Engers の [Twitch の記事](https://blog.twitch.tv/en/2019/04/10/go-memory-ballast-how-i-learnt-to-stop-worrying-and-love-the-heap)。GC 回数約99%減、CPU 約30%減、ピーク時の p99 レイテンシ約45%減と報告(当時 Go 1.11、コード例は 10 GiB) |
| 2019年7月 | Spare は、この hack が "working its way into Go community lore"(コミュニティの定番知識になりつつある)と懸念([コメント](https://github.com/golang/go/issues/23044#issuecomment-517037631)) |

**仕組み**:GC の次の目標ヒープサイズは生きているデータ量に応じて決まるので、大きな配列で水増しすると GC の間隔が延びます。触っていないページは物理メモリを消費しない、というのが Twitch の説明です([記事](https://blog.twitch.tv/en/2019/04/10/go-memory-ballast-how-i-learnt-to-stop-worrying-and-love-the-heap))。

起源の調査は主に golang/go の issue 検索によるもので、メーリングリストや社内利用までは追い切れていません。「最初の考案者」は特定できていません。

## 2. Go 開発チームの扱い

1. **当初は技術的な助言をしつつ、専用機能には慎重でした。**
   - Rick Hudson は問題を実在のものと認めつつ、GC のつまみ追加は重いプロセスだと回答しました([2017年](https://github.com/golang/go/issues/23044#issuecomment-353384456))。
   - Clements は、`make` したスライスをグローバル変数で保持すれば ballast として働くと説明しています([2019年](https://github.com/golang/go/issues/23044#issuecomment-513829817))。
   - Michael Knyszek は、参照が切れた ballast は回収されると指摘しました([#36374](https://github.com/golang/go/issues/36374#issuecomment-570655445))。
2. **最小ヒープの提案は閉じられました。** 2020年2月に Russ Cox が [#29696](https://github.com/golang/go/issues/29696)(`SetMaxHeap` の議論)へ集約して [#23044 を close](https://github.com/golang/go/issues/23044#issuecomment-591581101) し、提案者らは異議を述べました。その後 Knyszek は、単純な最小値指定はペーサー(GC 開始時期の制御)に問題を起こすと[説明](https://github.com/golang/go/issues/23044#issuecomment-723262216)し、[ペーサー問題のまとめ issue #42430](https://github.com/golang/go/issues/42430) に取り込みました。
3. **公式な代替 API が一度提案されました。** 2021年の `SetMemoryTarget` 案です([設計文書](https://go.googlesource.com/proposal/+/master/design/44309-user-configurable-memory-target.md)、[#44309](https://github.com/golang/go/issues/44309))。ballast は実装依存の挙動に頼っていて移植性がなく、Windows では確保分が常にコミット扱いになる、と指摘しています。
4. **メモリ上限案が採用され、`SetMemoryTarget` 案は撤回されました。** [#48409](https://github.com/golang/go/issues/48409) は2021年11月に[承認](https://github.com/golang/go/issues/48409#issuecomment-959789755)され、#44309 は[撤回](https://github.com/golang/go/issues/44309#issuecomment-964775940)されました。[48409 の設計文書](https://github.com/golang/proposal/blob/master/design/48409-soft-memory-limit.md)は次のように述べています。
   - 目的の一つは "Avoid unsupported forms of garbage collection tuning like heap ballasts."
   - ballast は移植性がなく、将来のランタイムで動き続ける保証もない
   - 利用者は大きさを決めるために、複雑な計算とランタイムのオーバーヘッド見積もりを強いられる

関連して、Go 1.18 では GC の実行頻度の決定にスタック走査などヒープ以外の GC 作業も含めるようになりました([リリースノート](https://go.dev/doc/go1.18#runtime))。#42430 は、こうした未計上の作業の穴埋めにも ballast が使われうると述べていました。

## 3. 今は何を使うか

### 公式の説明
- Go 1.19 で `GOMEMLIMIT` と `debug.SetMemoryLimit` が追加されました([リリースノート](https://go.dev/doc/go1.19#runtime)、[API](https://pkg.go.dev/runtime/debug#SetMemoryLimit))。
- [GC ガイド](https://go.dev/doc/gc-guide)によれば、`GOGC=off` でも上限は有効で、この設定は**その上限を守るのに必要な最小の GC 頻度**になります。
- [公式ブログ](https://go.dev/blog/go119runtime)は、上限を設定すれば `GOGC` を CPU 節約側へずっと大胆に調整できる、としています。

確認した GC ガイド、Go 1.19 リリースノート、公式ブログには "ballast" という語がありません。「ballast をこれに置き換えよ」と明言しているのに近いのは、上記の設計文書と issue です。

### 設定例
コンテナのメモリを専有できる場合(例は 4 GiB のコンテナ):

```sh
GOGC=off GOMEMLIMIT=3750MiB ./server
```

| 状況 | GC ガイドの助言と補足 |
|---|---|
| コンテナなど実行環境を完全に管理できる | 上限を使う。ランタイムが把握できないメモリ用に **5〜10% の余裕**を残す |
| 他の独立したプログラムとメモリを共有する | **`GOGC=off` にしない**。上限は残し、`GOGC` を控えめな値にする |
| CLI やデスクトップアプリなど環境を管理できず、使用量が入力に比例する | 上限を使わない |
| すでに上限ぎりぎりで、OOM を避けたいだけ | 上限を設定しない。深刻な速度低下のリスクに置き換わるだけ |

### 注意点
- **`GOGC=100` のままでは回数は減りません。** 上限に達しない間は `GOGC` の規則でヒープが決まります([GC ガイド](https://go.dev/doc/gc-guide))。
- **ballast と同じ「最小ヒープ」ではありません。** `GOGC=off` ではヒープが上限まで増えます。生きているデータが上限に近づくと GC が連続する thrashing が起きます。
- **上限はソフトです。** GC の CPU 使用はおよそ50%に制限され、その場合は上限を超えます([GC ガイド](https://go.dev/doc/gc-guide))。OOM を防ぐ保証はありません。
- **既存の ballast は外すのがよいと考えます(私の推論です)。** 上限の計算対象はランタイムがマップして OS に返していないメモリなので([API](https://pkg.go.dev/runtime/debug#SetMemoryLimit))、物理メモリを使っていない ballast も上限の枠を消費するはずです。
- **コンテナの上限から `GOMEMLIMIT` を自動設定する案は、まだ提案中です**([#75164](https://github.com/golang/go/issues/75164)、確認時点で open)。自分で設定してください。

この環境には Go がないため、挙動の実測はしていません。移行時は `GODEBUG=gctrace=1` や `runtime/metrics` で、GC 回数、CPU 使用率、メモリ使用量を前後で比べてください。ファイルは保存していません。