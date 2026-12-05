# Qwen3.8-27B Escha-W2 (2bit) 長文コード実測 — 2026-08-25

動画「2bit の 27B に実在ライブラリを丸ごと渡してバグを直させてみた (60k/120k) ＋ 要件20個のアプリを一発生成」の記録です。

- `PREREG.md` / `RESULTS.md` — 実行前に固定した条件と結果のまとめ
- `results/` — 2bit 初回。`60k-V*` / `120k-V*` はバグ直しの課題 (`response.md` = 思考と応答の全文、`model.diff` = 返ってきた diff、
  `result.json` = 判定)、`kanban-*` は要件 20 個のアプリ (`kanban.html` = 生成 HTML、`judge.json` = 判定)
- `retest-4bit/` / `retest-32k/` — 抽出器の欠陥を直した後の再判定と追加の回
- `bugs/` — 埋め込んだバグの差分 (`V*.patch`) と、そのときのテストの失敗出力
- `kanban-prompt.txt` — アプリ課題の指示文 / `lc2-shot*.png` — 生成アプリの画面
- `scripts/` — 実行と判定に使った自作スクリプト

モデルに渡した実在ライブラリ (js-yaml ほか) のソースそのものは入れていません。ローカルのパスは `<local>` などに伏せています。
