英語担当と中国語担当の検索役を2本走らせました。両方の報告が戻ったら、原文の保存に進みます。

# RoPE の出どころ

## 要点
- **考案者は蘇剣林（Su Jianlin）です。** 探した範囲で最も早い公開は **2021-02-03** の本人の中国語ブログで、当時の名前は「融合式」でした。
- **長い文脈への延長は、何を「延長」と呼ぶかで答えが変わります。**
  - RoPE を改造して学習し直す系統では、xPos（2022-12）が見つかった中で最初期です。
  - 学習済みモデルの位置を縮める系統では、kaiokendev の SuperHOT（2023-06-21）が先で、6日後に Meta の論文が出ました。

## 1. 誰が、いつ、どこで

| 日付 | 出来事 | 根拠 |
|---|---|---|
| 2020年ごろ | 本人が後年「2月の記事の1年前に見つけていた。TPU の実験結果が少しおかしく出さなかった」とコメント（2025-12-07）。**回想のみで、当時の資料は確認していません** | [記事のコメント欄](https://kexue.fm/archives/8130) |
| 2021-02-03 | 位置エンコーディングを概説する記事の中で、自分の案を「融合式」として公開 | [2021-03-08 の保存版](https://web.archive.org/web/20210308144405id_/https://kexue.fm/archives/8130) |
| 2021-03-23 | RoPE と命名した記事。RoFormer のコードも公開。「前の記事では融合式と呼んだ」と明記 | [kexue.fm/archives/8265](https://kexue.fm/archives/8265) |
| 2021-04-20 | 論文 Su et al. "RoFormer: Enhanced Transformer with Rotary Position Embedding" を arXiv に投稿 | [arXiv:2104.09864](https://arxiv.org/abs/2104.09864) |
| 2021-04-20 | EleutherAI が英語で紹介。本人のブログ連載と論文を出典にしている | [EleutherAI blog](https://blog.eleuther.ai/rotary-embeddings/) |

読んだ論文は v5 で、著者の所属は深圳の追一科技です。

### 発想の元
- **狙い**：本人は「絶対位置の入れ方で、相対位置の効果を実現する」ことが出発点だと書いています。回転角の周波数は、元の Transformer の sin/cos 方式（Sinusoidal）を引き継いでいます（[8265](https://kexue.fm/archives/8265)）。
- **複素数の利用**：2月の記事は、複素数を使う先行研究（Wang et al., "Encoding Word Order in Complex Embeddings", [arXiv:1912.12333](https://arxiv.org/abs/1912.12333)）を紹介した直後に、「自分も複素数の形で考えた」と自案を出しています（[8130](https://kexue.fm/archives/8130)）。その研究が着想源だとは書いていません。
- **一段手前の影響**：連載第1回の Sinusoidal の導出は、知乎の「纳米酱」の回答に触発されたと本人がコメントしています（[8231](https://kexue.fm/archives/8231)）。回答そのものは読めていません。
- **関連する記述（本人が元だと言ったものではありません）**：元の Transformer 論文にも、固定のずれ k に対して PE(pos+k) は PE(pos) の線形関数で表せる、という理由づけがあります（[arXiv:1706.03762](https://arxiv.org/abs/1706.03762) §3.5）。

## 2. RoPE より前の位置の入れ方

| 方式 | 中身 | 出典 |
|---|---|---|
| 学習する絶対位置 | 位置ごとのベクトルを学習して入力に足す | Gehring et al. 2017, [arXiv:1705.03122](https://arxiv.org/abs/1705.03122) |
| sin/cos の絶対位置 | 周波数の違う sin/cos を入力に足す。学習式もほぼ同じ結果で、外挿を期待して sin/cos を採用 | Vaswani et al. 2017, [arXiv:1706.03762](https://arxiv.org/abs/1706.03762) |
| 相対位置表現 | 自己注意の中に、要素間の距離の表現を入れる | Shaw et al. 2018, [arXiv:1803.02155](https://arxiv.org/abs/1803.02155) |
| Transformer-XL | 学習時より長い注意長にも汎化するとする相対位置の式 | Dai et al. 2019, [arXiv:1901.02860](https://arxiv.org/abs/1901.02860) |
| T5 のバイアス | 距離の区分ごとのスカラーを注意のスコアに足す | Raffel et al. 2019, [arXiv:1910.10683](https://arxiv.org/abs/1910.10683) |
| 複素数の埋め込み | 単語の表現を、位置を変数とする連続関数にする | Wang et al. 2019, [arXiv:1912.12333](https://arxiv.org/abs/1912.12333) |

- RoFormer 論文は、従来法は位置情報を足し込むため線形注意（計算量を抑える注意機構）に向かず、RoPE は掛け算である点が違うと述べています（[arXiv:2104.09864](https://arxiv.org/abs/2104.09864)）。
- 本人の2月の記事は、学習する絶対位置は学習した最大長を超えて使えないのが一般的な欠点だとしています（[8130](https://kexue.fm/archives/8130)）。
- よく並べて語られる ALiBi は2021-08の投稿で、RoPE より後です（[arXiv:2108.12409](https://arxiv.org/abs/2108.12409)）。

## 3. 学習長より長い文脈への延長

| 日付 | 方法 | 根拠 |
|---|---|---|
| 2022-12-20 | **xPos**：RoPE の回転に指数減衰を足す。モデルは一から学習 | Sun et al., [arXiv:2212.10554](https://arxiv.org/abs/2212.10554) |
| 2023-01-12 | 蘇剣林：注意を学習長の窓に限る基準法（相対位置全般が対象） | [9431](https://kexue.fm/archives/9431) |
| 2023-04-03 | 蘇剣林：RoPE にバイアス項を足す。後に本人が「再現が不安定」と注記 | [9577](https://kexue.fm/archives/9577) |
| **2023-06-21** | **kaiokendev（SuperHOT）**：周波数を0.25倍にする（位置を縮めるのと同じ） | [当日の保存版](https://web.archive.org/web/20230621145412id_/https://kaiokendev.github.io/til)、[コミット履歴](https://api.github.com/repos/kaiokendev/kaiokendev.github.io/commits?per_page=100) |
| **2023-06-27** | **Position Interpolation**（Chen et al., Meta）：位置番号を元の文脈長に収まるよう縮める。公開直前に SuperHOT を知ったと明記 | [arXiv:2306.15595](https://arxiv.org/abs/2306.15595) |
| 2023-06-29 | **NTK-aware**（bloc97）：倍率ではなく RoPE の底を変える。SuperHOT と Meta 論文を見て着想 | [Reddit の保存版](https://web.archive.org/web/20230630134036id_/https://old.reddit.com/r/LocalLLaMA/comments/14lz7j5/ntkaware_scaled_rope_allows_llama_models_to_have/) |
| 2023-06-30 | **Dynamic 方式**（emozilla）：系列の長さに応じて倍率を変える | [Reddit の保存版](https://web.archive.org/web/20230630053456id_/https://old.reddit.com/r/LocalLLaMA/comments/14mrgpr/dynamically_scaled_rope_further_increases/) |
| 2023-08-07 | **ReRoPE**（蘇剣林） | [9708](https://kexue.fm/archives/9708) |
| 2023-08-31 | **YaRN**（Peng et al.）：上の流れを整理して改良 | [arXiv:2309.00071](https://arxiv.org/abs/2309.00071) |

kaiokendev も後の解説で、Meta が同じ性質を同時に発見したと追記しています（[context](https://kaiokendev.github.io/context)）。

## 4. 延長しないとどれだけ壊れるか
数値は perplexity で、低いほど良い指標です。表どうしは条件が違うので比べられません。

| 測定 | 結果 | 出典 |
|---|---|---|
| 1024で学習、WikiText-103 | RoPE は長さ1024で19.33、2024で31.17、16024で106.99 | [ALiBi](https://arxiv.org/abs/2108.12409) 表3 |
| 1024で学習、arXiv データ | RoPE は2048で73.6、4096で294.45。XPOS＋窓つき注意は21.6と20.73 | [xPos](https://arxiv.org/abs/2212.10554) 表5 |
| LLaMA 7B、PG19 | 延長なしは2048で7.20、4096以上で1000超。32768へ補間して追加学習すると7.23〜6.77 | [PI](https://arxiv.org/abs/2306.15595) 表1 |

- 補間にも限界があります。16384への補間は追加学習なしだと112.13で、200ステップ後に7.05です（PI 表3）。YaRN は、先行する補間モデルは追加学習しても約8倍で崩れ始めたと述べています。
- **評価が変わった点**：2021年の本人の記事は RoPE の外挿能力が良いと主張していました。2023-01の本人の記事は、関数式の位置エンコーディングが外挿に強いわけではないと書いています。

## 調査の記録
1. **区切った理由**：立てた6つの論点すべてに原文の場所が付きました（探索は0周目と1周）。
2. **論点ごとの原文の場所**（`research/rope-origin/sources/`）

| 論点 | ファイル:行 |
|---|---|
| 知見が集まる場所（中国語ブログ・arXiv・個人ブログ・Reddit） | `eleuther-2021-rotary.md:12` |
| 初出 | `wayback-2021-su-8130.md:403`、`su-2021-rope-blog.md:189` |
| 発想の元 | `su-2021-position-encoding-survey.md:325`、`su-2021-rope-blog.md:257` |
| 以前の方式 | `arxiv-1706.03762-attention.txt:275` |
| 延長の初出 | `wayback-20230621-kaiokendev-til.md:98`、`arxiv-2306.15595-position-interpolation.txt:110` |
| 壊れ方 | `arxiv-2108.12409-alibi-p17-raw.txt:28`、`arxiv-2306.15595-table1-raw.txt:16` |

3. **届かなかったもの**
   - 2021-02-03より前の公開物は見つかっていませんが、網羅的には探していません。
   - 「延長の最初」も探した範囲での話です。画像分野など、RoPE 以外の位置補間は調べていません。
4. **読むもの**（`research/rope-origin/` 内）
   - まず詳細レポート `digest.html` と抜き書き `report.html`。
   - `sources/su-2021-rope-blog.md`：175〜260行の動機と導出。
   - `sources/kaiokendev-2023-til.md`：「Extending Context to 8K」の節。
   - `sources/su-2024-length-extrap-review.md`：181行以降の、本人による延長法の振り返り。
5. **読めなかったが大事そうなもの**：[知乎の回答](https://www.zhihu.com/question/307293465/answer/1028613658)（403）。Sinusoidal の導出の着想元です。
6. **作業上の問題**
   - 科学空間は通常の取得が403だったため、サンドボックス付きのブラウザで開きました。
   - Reddit はブラウザでも403だったので、Internet Archive の保存版を読みました。
   - 検索役の出力ファイルが空で、検索役の検索結果はレポートの検索記録に入っていません。出力の代わりの記録ファイルを `~/.claude` 内で読もうとしましたが、存在しませんでした。
   - ALiBi の表は最初の文字起こしで行がずれていたため、別の方法で取り直して数値を直しました。

7. この結果は、あなたの感覚と合いましたか？