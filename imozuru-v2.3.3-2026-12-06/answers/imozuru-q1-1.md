# RoPE の起源の調査結果

## 1. 誰が、いつ、どこで最初に出したか

**考案者は蘇剑林（Jianlin Su、当時 Zhuiyi Technology）です。確認できた最初の公開は、論文ではなく中国語の個人ブログ「科学空间」でした。**

| 日付 | 出来事 | 根拠 |
|---|---|---|
| 2021-02-03 | 位置エンコーディングを総覧する記事の「融合式」の節で、考え方を初めて提示 | [kexue.fm/archives/8130](https://kexue.fm/archives/8130) |
| 2021-03-23 | 「旋转式位置编码（RoPE）」の名前で詳しく解説。前の記事の「融合式」がこれだと本人が説明 | [kexue.fm/archives/8265](https://kexue.fm/archives/8265) |
| 2021-04-20 | 論文 RoFormer の arXiv 初版（Su, Lu, Pan, Wen, Liu） | [arXiv:2104.09864v1](https://arxiv.org/abs/2104.09864v1) |
| 2021-04-20 | EleutherAI が英語で解説と追試を公開し、Su のブログと論文を出典に挙げた | [blog.eleuther.ai](https://blog.eleuther.ai/rotary-embeddings/) |

掲載誌版は Neurocomputing です（[doi:10.1016/j.neucom.2023.127063](https://doi.org/10.1016/j.neucom.2023.127063)、OpenAlex で確認し、本文は開いていません）。

蘇氏は2025年12月のコメントで、「RoPE は2月の記事の1年前に見つけていたが、TPU の実験結果に異常があるようで出さなかった」と述べています（[8130 のコメント欄](https://kexue.fm/archives/8130)）。これは後年の本人の回想で、当時の資料は確認していません。

## 2. RoPE より前の位置の入れ方

| 方式 | 内容 | 出典 |
|---|---|---|
| 学習する絶対位置埋め込み | 位置ごとのベクトルを入力に足す。Transformer 以前の畳み込みモデルで使用 | Gehring ら 2017, [arXiv:1705.03122](https://arxiv.org/abs/1705.03122) |
| 正弦波（元の Transformer） | 固定の sin/cos を足す。学習式とほぼ同じ結果で、長い系列への外挿を期待して正弦波を選択 | Vaswani ら 2017, [arXiv:1706.03762](https://arxiv.org/abs/1706.03762) |
| 相対位置表現 | 自己注意の中に相対距離の表現を入れる | Shaw ら 2018, [arXiv:1803.02155](https://arxiv.org/abs/1803.02155) |
| Transformer-XL | 正弦波ベースの相対位置エンコーディングを注意スコアに入れる | Dai ら 2019, [arXiv:1901.02860](https://arxiv.org/abs/1901.02860) |
| T5 の相対バイアス | 相対距離を区分けし、注意の logit に学習したスカラーを足す | Raffel ら 2019, [arXiv:1910.10683](https://arxiv.org/abs/1910.10683) |

蘇氏の狙いは「絶対位置を与える形で相対位置の効果を出す」ことでした（[8265](https://kexue.fm/archives/8265)）。

**元になった考え**として、RoFormer は位置を複素空間で扱った先行研究に触れています（Wang ら, ICLR 2020, [arXiv:1912.12333](https://arxiv.org/abs/1912.12333)）。蘇氏の2月の記事も、この研究を紹介した直後に自分の案を出しています。知識グラフの RotatE（2019, [arXiv:1902.10197](https://arxiv.org/abs/1902.10197)）は関係を複素空間の回転で表しますが、**RoPE に影響した証拠は見つけていません**。

## 3. 学習長より長い文脈へ伸ばす方法

前提として、RoFormer 初版は任意の長さへ広げられる柔軟性をうたいましたが、そのままの外挿はうまくいきません。
- ALiBi の論文は、回転方式は正弦波より良いものの不十分だと報告しました（2021-08, [arXiv:2108.12409v1](https://arxiv.org/abs/2108.12409v1)）。
- xPos の論文の表では、長さ1024で学習した RoFormer の perplexity（低いほど良い）が、1024で25.52、2048で73.6、4096で294.45でした（[arXiv:2212.10554](https://arxiv.org/abs/2212.10554)）。

**「最初」は何を拡張と数えるかで変わります。**

| 日付 | 方法 | 種類 | 根拠 |
|---|---|---|---|
| 2022-12-20 | **xPos**（Sun ら、Microsoft） | RoPE の設計を変える（学習し直しが必要）。推論時のブロック単位マスクも併用 | [arXiv:2212.10554](https://arxiv.org/abs/2212.10554) |
| 2023-01-12 | 局所注意（蘇氏が基準手法として説明） | 再学習なし。ただし遠くを見ない | [kexue.fm/archives/9431](https://kexue.fm/archives/9431) |
| 2023-06-20 | **位置内挿**（kaiokendev, SuperHOT） | 学習済み LLaMA の RoPE を縮める。微調整なしでも効き、微調整でさらに改善と報告 | [ブログ](https://kaiokendev.github.io/til#extending-context-to-8k)、[HF の履歴](https://huggingface.co/kaiokendev/superhot-13b-8k-no-rlhf-test/commits/main) |
| 2023-06-27 | **位置内挿**（Chen ら、Meta） | 同じ着想の論文。短い微調整と組み合わせる。SuperHOT を同時期の研究と明記 | [arXiv:2306.15595v1](https://arxiv.org/abs/2306.15595v1) |
| 2023-06-30 以前 | **NTK-aware scaling**（bloc97） | RoPE の底を変える。微調整不要 | Reddit が初出（[投稿](https://www.reddit.com/r/LocalLLaMA/comments/14lz7j5/)は未読）。日付は [Hacker News への転載](https://news.ycombinator.com/item?id=36529202)（06-30 01:05 UTC、検索 API で確認） |
| 日付未確定 | **Dynamic NTK**（emozilla） | 長さに応じて倍率を変える | 初出は Reddit だと [YaRN 論文](https://arxiv.org/abs/2309.00071)が記載 |
| 2023-07 | NTK-by-parts（bloc97） | NTK-aware の改良 | [PR](https://github.com/jquesnelle/scaled-rope/pull/1) |
| 2023-08-07 | ReRoPE（蘇氏） | 相対位置の側を操作 | [kexue.fm/archives/9708](https://kexue.fm/archives/9708) |
| 2023-09 | YaRN | NTK 系を発展させた論文 | [arXiv:2309.00071](https://arxiv.org/abs/2309.00071) |

通常「RoPE の長文脈拡張の始まり」と言うなら、**2023年6月の位置内挿（kaiokendev と Meta が同時期）**が答えになると私は考えます。蘇氏は後の振り返りで、**NTK-RoPE を「RoPE の最初の訓練不要の長さ外挿方式」**としています（[9948](https://kexue.fm/archives/9948)）。長さ外挿を目的に RoPE を改造した例としては、半年早い xPos があります。2023年6月より前の例は網羅的には探していません。

## 調査の記録

**区切った理由**：6つの論点すべてに原文の場所が付きました（1周目の終わり）。「元になった先行研究」だけは一部のみです。飽和は数えていません。

**論点ごとの原文の場所**（`research/rope-origin/sources/` 内）

| 論点 | ファイル:行 |
|---|---|
| 知見の集まる場所（中国語ブログ、arXiv、英語の開発者コミュニティ） | `eleuther-2021-rotary-embeddings.md:12`、`arxiv-2306.15595v1-position-interpolation.txt:116` |
| 初出 | `su-2021-kexue-8130-position-encoding.md:325`、同 `:490` |
| 以前の方式 | `arxiv-1706.03762-attention.txt:293`、`arxiv-1803.02155-shaw-relative.txt:21` |
| 長文脈拡張 | `kaiokendev-2023-til.md:267`、`su-2023-kexue-9948-review.md:307` |
| 外挿の失敗 | `arxiv-2212.10554-xpos.txt:325`、`arxiv-2108.12409v1-alibi.txt:101` |
| 先行研究 | `arxiv-2104.09864v1-roformer.txt:54`、`arxiv-1902.10197-rotate.txt:24` |

**まず開くもの**（`research/rope-origin/` 内）
- 詳細レポート `digest.html`（3段階の解説）
- 抜き書き `report.html`（原文の引用と訳）
- 読むなら `su-2021-kexue-8130…md` の325行目以降（RoPE の原型）
- `su-2023-kexue-9948-review.md` の239〜327行目（長さ外挿の流れを考案者が振り返る）
- `kaiokendev-2023-til.md` の90行目以降（位置内挿の着想）

**届かなかったもの**：次の2つは大事な一次資料なので、ブラウザで開いて確認してください。
- [bloc97 の投稿](https://www.reddit.com/r/LocalLLaMA/comments/14lz7j5/)：NTK-aware の初出。人間確認の画面が出たため、突破していません。
- [emozilla の投稿](https://www.reddit.com/r/LocalLLaMA/comments/14mrgpr/)：Dynamic NTK の初出。本文が取れませんでした。

**手順上の注意点**
- kexue.fm は通常の取得が 403 だったため、手元の Chrome をサンドボックス有効の Playwright で動かして保存しました。取得記録には取り込み道具が「ユーザーのブラウザ」と自動で書いたので、実際の方法に直しています。
- 検索記録の検索役の分は私が写したもので、題名の代わりに URL を入れています。
- 検索役2本は終了しており、裏で動いている処理はありません。

結果はご自身の感覚と合いましたか？ お返事は `log.md` にそのまま残します。