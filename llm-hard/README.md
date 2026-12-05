# 上級課題 (2026-11〜) — 生ログ

YouTube「さつきのOSS研究室」で 2026-11-25 以降に足した上級課題の、採点前の記録です。
課題文と判定の決まりは実行前に固定しています (判定は機械と事前に決めた手順で行い、モデルの自己申告は使っていません)。

- `<model>/ja/` — 日本語の上級 3 問 (JH1〜JH3)。`JH*.md` が課題文と応答全文、`JH*.json` が同じ内容と計測値、
  `judge-ja.json` が判定、`summary.json` がまとめ。`ja-opt/` は思考ありで回した回 (`*.thinking.md` は思考の全文)
- `<model>/code/` — コード T4 (単一 HTML の 3D の大聖堂)。`T4.md` が課題文と応答全文、`T4.html` が応答から機械抽出した
  生成コード (無修正)、`judge-code-t4.json` が判定、`judge-t4/*.png` が判定のときのスクリーンショット
- `agent/<model>/t4/` — エージェントの上級 T4 (長い手順の修正)。`../agent-harness-s2/` と同じ容器・同じ形
  (`task.md` / `transcript.md` / `result.json` / `workspace-diff.json`)
- `qwen38-27b-ref/` — 課題の難しさを合わせるのに使った参考の回 (Qwen3.8-27B)。順位の比較には入れていません

ローカルの絶対パスは `<local>` / `<home>` に伏せています。
