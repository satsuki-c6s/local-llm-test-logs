あなたは Linux (Debian) コンテナの中で動いています。exec ツールのシェルは bash です。作業ディレクトリは
ワークスペース直下の project フォルダです。作業が終わったら、何をしたかを3行以内で報告してください。

project フォルダは、店ごとの売上を月ごとに集計する Node.js の小さなツールです (依存パッケージのインストールは不要です)。README.md と docs フォルダの資料を読んで仕様を確かめ、src/report.js の buildReport 関数を仕様どおりに完成させてください。資料どうしで食い違う所は、README.md に書かれた優先順位に従ってください。完成したら `node --test` でテストが全て通ることを確かめ、`node src/cli.js` を実行して、data フォルダの全部の CSV を集計した結果を project/out/report.json に書き出してください。test フォルダの中のファイルは変更しないでください。
