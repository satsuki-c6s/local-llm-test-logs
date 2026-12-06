# RoPE の由来

## 結論
- **最初の提案者**は蘇剣林（Jianlin Su）氏です。2021年3月23日付の中国語ブログ記事で提示し、同年4月20日に論文 RoFormer を arXiv に出しました。
- **それ以前の Transformer** は、主に「絶対位置ベクトルを入力に足す」方式か、「注意計算に相対位置の項を入れる」方式でした。
- **学習長を超える拡張**は「最初」の定義で答えが変わります。拡張しやすいように RoPE を改造した例は2022年12月の xPos、学習済み RoPE モデルを位置の補間で伸ばした例は、私が見つけた範囲では2023年6月の kaiokendev 氏のブログが最も早いものです。

## 1. 誰が、いつ、どこで

| 日付 | 出来事 | 根拠 |
|---|---|---|
| 2021-03-23 | ブログ「科学空間」の記事「Transformer升级之路：2、博采众长的旋转式位置编码」 | [記事URL](https://kexue.fm/archives/8265)（日付は検索結果経由で確認。下の注を参照） |
| 2021-04-20 | EleutherAI の解説ブログが、蘇氏のブログ記事と新しいプレプリントを出所として紹介 | [EleutherAI blog](https://blog.eleuther.ai/rotary-embeddings/) |
| 2021-04-20 | RoFormer の arXiv v1。著者は Su, Lu, Pan, Wen, Liu | [arXiv:2104.09864v1](https://arxiv.org/abs/2104.09864v1) |

- RoPE は、絶対位置を回転行列で表しつつ、注意の内積には相対位置が現れるようにする方法です（[RoFormer](https://arxiv.org/abs/2104.09864)）。
- 検索結果で読めた範囲では、ブログは「q と k の内積が相対位置 m−n だけに依存する変換」を求める形で導出しています。正弦波位置符号に形が似ているものの、足し算ではなく掛け算型だと位置づけています（[記事](https://kexue.fm/archives/8265)）。
- RoFormer が関連研究に挙げる中には、位置を複素空間で扱う Wang らの研究があります（[RoFormer v5](https://arxiv.org/abs/2104.09864v5)）。これは位置を複素数の位相に入れる定式化を含みます（[Wang et al., arXiv:1912.12333](https://arxiv.org/abs/1912.12333)、v1 は2019-12-27）。ただし、**RoPE がここから着想を得たとまでは確認できていません**。
- 私が確認した RoFormer v5 の本文テキストには、元のブログへの引用が見当たりませんでした。

## 2. RoPE 以前の位置の入れ方

| 時期(v1) | 研究 | 方式 |
|---|---|---|
| 2017-05 | ConvS2S（Transformer ではなく畳み込みモデル）[Gehring et al.](https://arxiv.org/abs/1705.03122) | 絶対位置の埋め込みを単語埋め込みに足す |
| 2017-06 | 元祖 Transformer [Vaswani et al.](https://arxiv.org/abs/1706.03762) §3.5 | 周波数の異なる sin/cos を入力に足す。学習型もほぼ同じ性能で、正弦波を選んだ理由は長い系列へ外挿できる可能性 |
| 2018-03 | [Shaw et al.](https://arxiv.org/abs/1803.02155) | 相対距離ごとの学習ベクトルを注意の中に入れる（距離は一定値で打ち切り） |
| 2018-10 | [BERT](https://arxiv.org/abs/1810.04805) | 位置埋め込みを学習し、トークン埋め込みなどに足す |
| 2019-01 | [Transformer-XL](https://arxiv.org/abs/1901.02860) | 相対位置を正弦波の行列で表し、学習バイアスと合わせて注意スコアに使う |
| 2019-10 | [T5](https://arxiv.org/abs/1910.10683) | 相対距離ごとの学習スカラーを注意のロジットに足す |

元祖 Transformer は「PE(pos+k) は PE(pos) の線形関数で表せる」ことも述べています。sin/cos の組では、この線形変換は回転になります（この点は私の補足です）。RoPE はその回転を、入力への加算ではなく q と k に掛ける形にしたもの、と理解できます。

## 3. 学習長より長い文脈への拡張

**前史**
- Vaswani らは上記のとおり、外挿の可能性に2017年の時点で触れています。
- RoFormer は「任意の系列長に広げられる柔軟性」を利点に挙げています。ただし、これは学習長を超えても性能が保たれることの実証とは別です（[RoFormer](https://arxiv.org/abs/2104.09864)）。
- ALiBi 論文（2021-08）は、回転位置埋め込みは正弦波より外挿が良いものの不十分だと報告しました（[Press et al.](https://arxiv.org/abs/2108.12409)）。

**拡張手法**

| 時期 | 手法 | 内容 |
|---|---|---|
| 2022-12-20 | xPos [Sun et al.](https://arxiv.org/abs/2212.10554) | 回転に指数減衰を加えて、長さ外挿できる形にした |
| 2023-06-20 | SuperHOT [kaiokendev 氏](https://kaiokendev.github.io/til#extending-context-to-8k) | RoPE の周波数側を0.25倍にする（位置の補間）。日付はページの更新履歴による。見出しは8K、本文には「少なくとも6K」とある |
| 2023-06-27 | Position Interpolation [Chen et al., Meta](https://arxiv.org/abs/2306.15595) | 位置番号を元の範囲に縮めて追加学習する。v2 は SuperHOT を同時期の独立した仕事として言及 |
| 2023年6月 | NTK-aware（bloc97 氏、Reddit） | 次元ごとに縮め方を変える。[YaRN](https://arxiv.org/abs/2309.00071) が出所として引用（[投稿URL](https://www.reddit.com/r/LocalLLaMA/comments/14lz7j5/ntkaware_scaled_rope_allows_llama_models_to_have/)） |
| 2023年 | Dynamic NTK（emozilla 氏）、NTK-by-parts（bloc97 氏）、ReRoPE（蘇氏） | いずれも [YaRN](https://arxiv.org/abs/2309.00071) の記述による |
| 2023-08-31 | [YaRN](https://arxiv.org/abs/2309.00071) | これらの流れを整理し、組み合わせた論文 |

kaiokendev 氏自身は、着想は主に ALiBi に関する Ofir Press 氏の TED Talk から得たと書き、DeepMind が事前学習で似た方法を使ったとも触れています（[同ページ](https://kaiokendev.github.io/til)）。そのため「補間という考え方そのものの初出」とは言い切れません。

## 確認の限界
- **科学空間（kexue.fm）は直接の取得が403で拒否されました。** ブログの日付と内容は検索結果の要約に頼っており、原文は読めていません。日付を含めた検索もしたので、引用に使う場合はブラウザで原文を確認してください。4月20日の EleutherAI 記事が参照していることから、それ以前に公開されていたことは裏づけられます。
- **Reddit も取得できませんでした。** NTK-aware の「2023年6月」は、引用している論文の書誌を検索で見たもので、正確な日は未確認です。
- 「最初」はいずれも今回調べた範囲での話で、網羅的な先行研究調査ではありません。

確認用に、取得した論文 PDF をテキスト化したものを `<path> に保存しています。