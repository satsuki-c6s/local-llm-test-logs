## 結論
- **RoPE の初出**: Jianlin Su（蘇剣林）氏が2021年前半に中国語ブログで考案し、2021年4月20日に共著の arXiv 論文 RoFormer として発表しました。
- **それ以前の方式**: 位置ベクトルを入力に足す**絶対位置**方式と、アテンション計算に距離の情報を入れる**相対位置**方式が主流でした。
- **RoPE の長文脈拡張**: 広まった「位置補間」は、2023年6月に kaiokendev 氏と Meta の Chen らがほぼ同時に出しました。ただし、RoPE を学習長より先へ伸ばす研究はそれ以前（2022年12月の xPos）にもあります。

## 1. 誰が、いつ、どこで

| 時期 | 出来事 | 根拠 |
|---|---|---|
| 2021年（4月18日より前） | Su 氏がブログ「科学空間」に記事を掲載。中心は「Transformer升级之路：2、博采众长的旋转式位置编码」（https://kexue.fm/archives/8265 ） | [EleutherAI の解説](https://blog.eleuther.ai/rotary-embeddings/)（2021-04-20）が "a series of blog posts earlier this year" と新しいプレプリントを出典に挙げ、記事を4月18日閲覧としています |
| 2021-03-23（**二次情報のみ**） | 回転式の定式化を示した記事の日付とされます | [aiwiki](https://aiwiki.ai/wiki/rotary_position_embedding)。検索結果の要約で見ただけで、原記事では確認していません |
| 2021-04-20 | Su, Lu, Pan, Wen, Liu "RoFormer: Enhanced Transformer with Rotary Position Embedding" | [arXiv:2104.09864v1](https://arxiv.org/abs/2104.09864v1)。後の版（v5, 2023-11-08）では著者が6人です（[v5](https://arxiv.org/html/2104.09864v5)） |

ブログ本体は自動取得が拒否された（HTTP 403）ため、**読んでいません**。URL と題名は EleutherAI の参考文献に基づきます。

**RoPE の中身**（[v1 本文](https://arxiv.org/pdf/2104.09864v1) §3）: クエリとキーを2次元ずつの組に分け、位置 m に比例した角度だけ回転させます。すると内積が相対位置 n−m に依存する形になります。周波数の 10000^(−2i/d) は Transformer の正弦波方式を踏襲しています。

**先行する発想**: 位置情報を複素数空間で扱う研究として、論文自身が Wang et al., "Encoding word order in complex embeddings", ICLR 2020 を挙げています（[v1](https://arxiv.org/pdf/2104.09864v1) §1、文献[22]）。

## 2. RoPE 以前の位置の入れ方

| 方式 | 内容 | 根拠 |
|---|---|---|
| 学習する絶対位置（畳み込み系、2017-05） | ConvS2S。Transformer 以前の系列変換モデルです | Gehring et al. [arXiv:1705.03122](https://arxiv.org/abs/1705.03122)。位置埋め込みが学習型である点は [Transformer 論文](https://arxiv.org/html/1706.03762v7)の記述で確認しました |
| 正弦波の絶対位置（2017-06） | 異なる周波数の sin/cos を入力埋め込みに加算します。学習型でも結果はほぼ同じで、正弦波は長い系列へ外挿できる**かもしれない**と述べています | Vaswani et al. [arXiv:1706.03762](https://arxiv.org/html/1706.03762v7) §3.5 |
| 相対位置表現（2018-03） | アテンションのキーと値に、学習した相対距離ベクトルを加えます。距離は一定値で打ち切ります | Shaw et al. [arXiv:1803.02155](https://arxiv.org/abs/1803.02155)。打ち切りは [RoFormer v1](https://arxiv.org/pdf/2104.09864v1) §2.3 の説明によります |
| 学習する絶対位置（BERT、2018-10） | トークン、セグメント、位置の埋め込みを足します | Devlin et al. [arXiv:1810.04805](https://arxiv.org/html/1810.04805v2)。学習型である点は [RoFormer v1](https://arxiv.org/pdf/2104.09864v1) §2.2 |
| Transformer-XL（2019-01） | 正弦波で表した相対位置をアテンションに組み込みます。評価時に学習時より長い記憶を使えると報告しています | Dai et al. [arXiv:1901.02860](https://ar5iv.labs.arxiv.org/html/1901.02860) §3.3, §4 |
| T5 の相対バイアス（2019-10） | 距離の区間ごとのスカラーをアテンションのロジットに足します。1つの層は128を超える距離を区別しません | Raffel et al. [arXiv:1910.10683](https://arxiv.org/html/1910.10683v4) §2.1 |

## 3. 学習長より長い文脈への拡張

RoFormer v1 の要旨は、任意の系列長に広げられる柔軟性を利点に挙げています（[v1](https://arxiv.org/pdf/2104.09864v1)）。これは式がどの位置にも適用できるという性質で、長くしても精度が保たれることとは別です。同じ論文の実験では、事前学習の最大長は1536、下流タスクの入力は最大1024でした。

| 時期 | 方法 | 根拠 |
|---|---|---|
| 2022-12-20 | **xPos**: 回転行列に指数減衰を加え、推論時はブロック単位のアテンションを併用します。素の RoPE は長い入力で perplexity が悪化し、併用法では保たれると報告しています | Sun et al. [arXiv:2212.10554](https://arxiv.org/html/2212.10554v1) |
| 2023-06-20（追記日） | **kaiokendev（SuperHOT）**: 位置を 1/4 に縮めて外挿を補間に変え、2K を 8K にします。着想元として Ofir Press 氏の ALiBi の講演を挙げています | [TIL ページ](https://kaiokendev.github.io/til#extending-context-to-8k)、[解説記事](https://kaiokendev.github.io/context) |
| 2023-06-27 | **Position Interpolation**: 位置番号を線形に縮め、少量の追加学習で最大32Kにします | Chen et al. [arXiv:2306.15595](https://arxiv.org/abs/2306.15595v1)。[v2](https://arxiv.org/html/2306.15595v2)（06-28）は SuperHOT を同時期の研究と明記しています |
| その後（2023年） | **NTK-aware**（bloc97）は周波数ごとに縮め方を変え、**Dynamic NTK**（emozilla）は推論中に倍率を更新します。いずれも初出は Reddit です | [YaRN 論文](https://arxiv.org/html/2309.00071v3)の記述と文献欄（[bloc97](https://www.reddit.com/r/LocalLLaMA/comments/14lz7j5/ntkaware_scaled_rope_allows_llama_models_to_have/)、[emozilla](https://www.reddit.com/r/LocalLLaMA/comments/14mrgpr/dynamically_scaled_rope_further_increases/)）。Reddit 本体は読んでいません |
| 2023-08-31 | **YaRN**: これらを発展させた手法です | Peng et al. [arXiv:2309.00071](https://arxiv.org/abs/2309.00071) |

「最初」は定義で変わります。
- **位置を縮める補間**なら、確認できた範囲では kaiokendev 氏の公開が Chen らの arXiv 投稿より1週間早いです。Chen らは独立の同時期の研究という扱いです。
- **RoPE の長さ外挿全般**なら、xPos が先行します。kaiokendev 氏の TIL は Su 氏の記事「[长度外推性与位置鲁棒性](https://kexue.fm/archives/9444)」も引用しています（記事は未読で、日付も未確認です）。xPos より早い試みがないことは、今回の調査では証明できていません。

## 確認の限界
- kexue.fm の記事は読めていないため、ブログ段階の正確な日付と導出の経緯は一次資料で未確認です。ブラウザで 8265 の記事を開けば確かめられます。
- 一部の論文は要旨や、取得ツールが返した本文を通して確認しました。自分で PDF 本文を直接読んだのは RoFormer v1 です。

ファイルは作業フォルダに保存していません。