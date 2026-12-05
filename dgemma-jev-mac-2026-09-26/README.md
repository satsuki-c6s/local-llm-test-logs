# openjev (razorback16) × DiffusionGemma 26B-A4B 4bit (MLX) on M1 Pro 32GB — 2026-09-22〜26

動画「DiffusionGemma版「openjev」をMacで実測」の記録です。

- `PREREG.md` — 実行前に凍結した条件と判定の線
- `RESULTS.md` — 結果のまとめ (動画の数字の出どころ)
- `summary.json` — 集計値
- `out/` — 実行ごとの生の出力 (`d2-*` 精度: 問題 id ごとの選択肢の確率 / `d3-*` 読み取り vs JSON 生成と同時数の計測)。
  `*.log` は実行時の標準出力
- `questions/authored144.jsonl` — 自作 144 問 (問題文・選択肢・正解)
- `scripts/` — 計測と採点に使った自作スクリプト

外部 256 問 (WANLI 由来) と TypeSafe 公開の 102 問の問題文そのものは、他者のデータなのでここには入れていません
(出力は問題 id と確率だけです)。ローカルのパスと LAN のアドレスは `<local>` / `<lan-ip>` に伏せています。
