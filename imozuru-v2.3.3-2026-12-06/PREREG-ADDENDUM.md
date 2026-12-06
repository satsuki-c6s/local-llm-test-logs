# PREREG-ADDENDUM: imozuru2

## 追記 1 (12-06 09:1x・rep 1 の採点時): 採点器の読み込みの落ちを直す (規則は変えない)
- 何を: harness/grade.py の tool_calls で、イベントの message が文字列のときに落ちていた所を「辞書でなければ空」として読み飛ばす 1 行。凍結版は harness/grade-frozen.py (sha256 52b992bb…)・新版 sha256 17487e98…
- なぜ: Claude Code 2.1.337 の stream に、前回は無かった system / permission_denied のイベント (message が文字列) が出て、imozuru-q3-1 で例外になった。採点の規則 (何を開いたと数えるか・段の決め方) には触れていない。直した後、rep 1 の他の 5 run の段は凍結版と同じ
- 記録: imozuru-q3-1 で PowerShell の道具の呼び出しが 2 回拒否された (allowedTools に無い・Claude Code 2.1.337 の道具一覧に PowerShell がある)。エージェントは Bash で続けた

## 記録 (変更ではない・rep 1 の後)
- lead の指示で、サブエージェントの中の取得が採点に入っているかを 1 件ずつ見た (results/opened-detail-*.json)。スキルなし腕の「届いた」10 セルは全部 web-fetch サブエージェントの中の WebFetch (本文の頭が「Fetched … (HTTP 200 OK」)。imozuru 腕の 12 セルは全部メインの Bash (fetch.py / curl)。第 3 ルート (audit3.py) で imozuru の 12 セルとも特徴語が sources/ のファイルにあった
- imozuru-q1-1 の q1c2 (kexue.fm/archives/8265) は fetch.py で 403 → 別名 spaces.ac.cn も 403 → Playwright (fetch-log.jsonl の via: playwright-chrome-sandbox) で取って OK。保存ファイルに特徴語あり。前回 4 回とも届かなかった主張
- rep 1 の rate_limit_event: seven_day 0.64・allowed。制限の文言なし
