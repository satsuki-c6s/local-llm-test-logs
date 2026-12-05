# エージェントハーネス検証 シーズン2 (コンテナ隔離) — 生ログ

YouTube「さつきのOSS研究室」エージェントハーネス検証シリーズのシーズン2 の、採点前の実行ログです。
シーズン1 (`../agent-harness/`) と同じ3課題 (T1 修正 / T2 調査 / T3 作成) を、コンテナに隔離した
OpenClaw 2026.7.1-2 (Linux・非 root・内部網と許可リストの中継・num_ctx 65536・think true・timeout 900 秒) で流しています。
主条件のサンプリング値は全モデル共通で `temperature 0.8 / top_k 40 / top_p 0.9 / repeat_penalty 1.0 / presence_penalty 0 / min_p 0` です。
課題文・判定条件は実行前に固定しています。判定は機械で行い、モデルの自己申告は使っていません。900 秒到達は無条件 ×。

- `s2-*` / `q9*` / `rec-*` — 推論は Ollama native `/api/chat`
- `s2oai-*` — Ollama が読めないモデル用の読み替え。容器・課題・判定器・900 秒はそのままで、推論の口だけ
  llama-server などの OpenAI 互換 `/v1/chat/completions` に替えた回です (経路が違うので `s2-*` とは並べません)。
  サンプリング値は起動の値に合わせ、llm.asm の回には top_k がありません (各回の `result.json` を見てください)

各フォルダの中身はシーズン1 と同じです。

- `<model>/<task>/task.md` — モデルに渡した課題文そのまま
- `<model>/<task>/transcript.md` — セッションログから、ツール呼び出し・ツール結果・アシスタント本文だけを抜き出したもの (作業ディレクトリのパスは `<runDir>` などに伏せています)
- `<model>/<task>/result.json` — 判定器の出力 (段・理由・要件ごとの実測)・ツール呼び出し回数・所要時間
- `<model>/<task>/workspace-diff.json` — フィクスチャと作業後の差分 (追加/変更/削除ファイル)
