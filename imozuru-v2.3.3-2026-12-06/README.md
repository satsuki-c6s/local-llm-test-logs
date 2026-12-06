# imozuru v2.3.3 の再訪 (2026-12-06)

動画「AIは調べものの原文まで読みに行くのか」(さつきのOSS研究室) の記録。前回 (2026-10-23・imozuru 10-21 の版) と同じ 3 問・同じ数え方・各 2 回。

- 対象: https://github.com/MaryCache/imozuru (v2.3.3・MIT)
- 環境: Windows 11・Claude Code 2.1.337・Sonnet 5.5
- 結果: 一次資料に届いた主張 24 のうち imozuru 21・なし 20 (差 1・各 2 回なので差は言えない範囲)。成果物の死にリンク 22 本で事前の決まりにより 1 段下げ、判定 △

## 中身
- `PREREG.md` / `PREREG-ADDENDUM.md` 測る前に書いた決まり (作業場所のパスだけ伏せた。`PREREG.sha256` は伏せる前の原本のハッシュ)
- `RESULTS.md` 結果
- `answers/` 12 回の最終の答え
- `results/` 採点 (grade-*)・リンクの確認 (links-*)・検索役の起動 (searchers)・名前を伏せた読み手の判定 (blind-rep*)・run ごとの数 (runs-meta)
- `harness/` 問いと採点・実行の道具

## 入れていない物
- エージェントの生の記録 (stream.jsonl) と、エージェントが保存した原文の写し。取ってきた他人の文書の本文がそのまま入っているため
