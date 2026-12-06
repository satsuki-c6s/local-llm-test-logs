## 結論
- **起源**: Twitch の2019年の記事が広めた代表例ですが、発明元ではありません。同じ手はそれ以前の Go の issue に出ています。
- **開発チームの扱い**: ballast を不要にする「最小ヒープサイズ設定」は実現せず、後に**ソフトメモリ上限**(Go 1.19)が入りました。その設計文書は、ballast のような非サポートの調整を避けることを目標に挙げています。
- **今使うもの**: `GOMEMLIMIT` / `debug.SetMemoryLimit` を `GOGC` と組み合わせます。**上限を設定するだけで `GOGC=100` のままだと、小さいヒープの GC 回数は基本的に減りません。**

## 1. 出どころと広まり方

| 時期 | 出来事 | 出典 |
|---|---|---|
| 2014-01 | dvyukov が、GC が極端に頻発するプログラムに `var ballast = make([]byte, 64<<20)` を足せば GC 頻度が大きく下がると助言 | [#7126 コメント](https://github.com/golang/go/issues/7126#issuecomment-66090216) |
| 2017-12 | cespare が自社の回避策「Heap ballast」を "awful workaround" として紹介し、最小ヒープサイズの設定を提案。live heap に応じてダミー確保量を増減する方式 | [#23044](https://github.com/golang/go/issues/23044) |
| 2019-04 | Twitch の Ross Engers が記事を公開 | [Twitch ブログ](https://blog.twitch.tv/en/2019/04/10/go-memory-ballast-how-i-learnt-to-stop-worrying-and-love-the-heap/) |
| 2019-07 | cespare が、この "hack" がコミュニティの言い伝えになりつつあると懸念 | [#23044 コメント](https://github.com/golang/go/issues/23044#issuecomment-517037631) |

- 2014年の例は、私が見つけた中で「GC 頻度を下げる」目的が明記された最も古いものです。最初の考案者は特定できていません。golang/go の issue には、別の目的(問題の再現など)で "ballast" という変数を使う例もあります([#5517](https://github.com/golang/go/issues/5517#issuecomment-66079721)、[#14420](https://github.com/golang/go/issues/14420))。
- Twitch の記事は 10 GiB の確保をコード例にし、GC サイクル約99%減、CPU 約30%減、ピーク時の p99 API レイテンシ約45%改善を報告しています。当時は Go 1.11 で、1社の事例です。
- 同記事は、確保した領域に読み書きしなければ物理メモリはほぼ消費しないと説明しています。ただし Go チームの設計文書は、移植性がなく、Windows では常にコミット扱いになると指摘しています([44309 設計文書](https://go.googlesource.com/proposal/+/HEAD/design/44309-user-configurable-memory-target.md))。

## 2. Go 開発チームの扱い

- **2017年12月**: RLH は、根本原因は GC が使える RAM の量を知らないことだとし、最大ヒープ指定の案に触れつつ、GC のつまみを増やすのは非常に重い手続きだと述べました([コメント1](https://github.com/golang/go/issues/23044#issuecomment-353196482)、[コメント2](https://github.com/golang/go/issues/23044#issuecomment-353384456))。
- **2018年3月**: aclements は、小さいヒープではグローバル変数やスタックなどの GC コストがうまく償却されないことが問題だと分析しました([コメント](https://github.com/golang/go/issues/23044#issuecomment-374738671))。
- **2019年7月**: aclements は質問に答え、どういう書き方なら ballast として効くかを説明しています([コメント](https://github.com/golang/go/issues/23044#issuecomment-513829817))。
- **2020年2月**: rsc は #23044 を、最大ヒープ API(`SetMaxHeap`)を扱う #29696 に寄せて閉じました([コメント](https://github.com/golang/go/issues/23044#issuecomment-591581101))。これには提案者らから異論が出ました([コメント](https://github.com/golang/go/issues/23044#issuecomment-605543448))。#29696 は今も open で、保留ラベルが付いています([#29696](https://github.com/golang/go/issues/29696))。
- **2020年11月**: mknyszek は、最小ヒープを設定可能にするだけでは GC の開始時期を決める pacer に大きな問題が出ると説明し([コメント](https://github.com/golang/go/issues/23044#issuecomment-723262216))、pacer の包括 issue にまとめました([#42430](https://github.com/golang/go/issues/42430))。
- **2021年**: 最小ヒープ側の `SetMemoryTarget` が提案されましたが([設計文書](https://go.googlesource.com/proposal/+/HEAD/design/44309-user-configurable-memory-target.md))、ソフトメモリ上限の採択を受けて11月に取り下げられました([#44309 コメント](https://github.com/golang/go/issues/44309#issuecomment-964775940))。
- **2021〜2022年**: ソフトメモリ上限([#48409](https://github.com/golang/go/issues/48409))が[採択](https://github.com/golang/go/issues/48409#issuecomment-959789755)され、Go 1.19 に入りました。[設計文書](https://go.googlesource.com/proposal/+/refs/heads/master/design/48409-soft-memory-limit.md)は ballast の問題点として、移植性がないこと、今後も動く保証がないこと、サイズ決めに複雑な見積もりが要ることを挙げています。一方で、`GOGC` とともに滑らかに効く点は "elegantly" と評価しています。

なお Go 1.18 からは、GC の目標値の計算にスタックやグローバル変数などの GC ルートも含まれます([GC ガイド](https://go.dev/doc/gc-guide))。aclements が指摘した問題に関係する変更です。

## 3. 今の代替手段と公式の説明

現行の [GC ガイド](https://go.dev/doc/gc-guide)の本文には "ballast" という語がありません(取得した HTML を検索して確認)。「ballast はこれに置き換えよ」という名指しの案内ではなく、置き換えの意図が読めるのは上記の設計文書です。

### 設定方法
```
GOMEMLIMIT=4GiB GOGC=off ./server
```
```go
debug.SetMemoryLimit(4 << 30) // runtime/debug
debug.SetGCPercent(-1)        // GOGC=off 相当
```
数値の 4GiB は例です。

| 構成 | 挙動 | 向く場面 |
|---|---|---|
| 上限 + `GOGC=off` | ヒープが上限近くまで増えてから GC する。その上限を守る範囲で GC 頻度が最小になる | メモリを専有できるコンテナなど |
| 上限 + 大きめの `GOGC` | 普段は `GOGC` で回数を減らし、急増時は上限で抑える | メモリを他のプロセスと分け合う場合は、`off` を避けて適度な値にする |
| `GOGC` を上げるだけ | 倍にすると GC の CPU コストはおよそ半分、ヒープの余分なメモリは倍 | 上限を決められない環境 |

根拠はいずれも [GC ガイド](https://go.dev/doc/gc-guide)です。ballast は「小さいときだけ下駄を履かせる」効き方なので、どの構成も完全に同じ挙動にはなりません。

### 公式が挙げる注意点
- 実行環境を自分で管理でき、メモリを専有できる場合に使う。コンテナでは 5〜10% の余裕を残す([GC ガイド](https://go.dev/doc/gc-guide))。
- CLI やデスクトップアプリなど、管理できない環境向けに上限を埋め込まない([同](https://go.dev/doc/gc-guide))。
- すでに上限ぎりぎりのプログラムで、OOM 回避のために使わない。深刻な速度低下に置き換わるだけになりうる([同](https://go.dev/doc/gc-guide))。
- 上限は「ソフト」で保証されない。スラッシングを避けるため、GC の CPU 使用はおよそ50%に制限され、その場合はメモリが上限を超える([同](https://go.dev/doc/gc-guide))。
- Go ランタイム外のメモリ(バイナリ本体など)は対象外([`SetMemoryLimit`](https://pkg.go.dev/runtime/debug#SetMemoryLimit))。
- 数十 MB 以下の小さい上限は守られにくい([Go 1.19 リリースノート](https://go.dev/doc/go1.19))。

### 移行の進め方(私の提案)
ballast を外して上限を設定し、負荷試験で GC 回数、CPU、最大メモリを比べてください(`GODEBUG=gctrace=1` が使えます)。ballast を残したまま上限を設定すると、ballast の分だけ上限内の余裕が減るおそれがあります。

## 調査の限界
- golang-nuts などのメーリングリストは網羅的に調べていません。
- 44309 の設計文書は一部しか読んでいません。

調査中に取得した資料と抽出用スクリプトは、作業フォルダ `<path> の `research_dl\` と `scripts\` に保存しています。