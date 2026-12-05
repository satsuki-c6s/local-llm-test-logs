#!/bin/zsh
# 2026-09-26 post_hoc (PREREG 09-26 07:40Z): no-sleep re-check. Not used for the verdict.
cd ~/verify/dgemma-jev || exit 1
export PATH="$HOME/.local/bin:$PATH"
PY=$PWD/openjev/.venv/bin/python
U=http://127.0.0.1:8080
D=$PWD/posthoc-nosleep
T=$D/times.txt
ts() { date -u +%FT%TZ; }
log() { echo "$1=$(ts) $2" >> $T; }
SERVER_PID=""; HAVE_LOCK=0; CLEANED=0
cleanup() {
  [ $CLEANED = 1 ] && return; CLEANED=1
  if [ -n "$SERVER_PID" ]; then kill $SERVER_PID 2>/dev/null; sleep 5; kill -9 $SERVER_PID 2>/dev/null; fi
  pkill -f "python -m openjev" 2>/dev/null
  if [ $HAVE_LOCK = 1 ] && [ "$(cat ~/MAC.lock 2>/dev/null)" = "dgemma-posthoc" ]; then rm -f ~/MAC.lock; fi
  log CLEANUP "lock_released=$HAVE_LOCK"
}
trap cleanup EXIT
trap 'cleanup; exit 1' INT TERM
log LOCK_WAIT_START
while ! ( set -C; echo dgemma-posthoc > ~/MAC.lock ) 2>/dev/null; do sleep 60; done
HAVE_LOCK=1; log LOCK_ACQUIRED
quiet() {
  pgrep -f nemo-speech >/dev/null && return 1
  for p in $(pgrep -f python); do
    [ "$p" = "$SERVER_PID" ] && continue
    c=$(ps -o pcpu= -p $p 2>/dev/null | tr -d ' ' | cut -d. -f1)
    [ -n "$c" ] && [ "$c" -gt 50 ] && return 1
  done; return 0
}
wait_quiet() { n=0; while ! quiet; do n=$((n+1)); [ $n = 1 ] && log WAIT_QUIET_START "$1"; sleep 60; done; [ $n -gt 0 ] && log WAIT_QUIET_END "$1 waited_min=$n"; return 0; }
free_gb() { vm_stat | awk '/Pages free|Pages inactive|Pages speculative/ {gsub("[.]","",$NF); s+=$NF} END {printf "%d", s*16384/1073741824}'; }
wait_quiet before_server
while [ "$(free_gb)" -lt 17 ]; do log WAIT_MEM "free_gb=$(free_gb)"; sleep 60; done
log MEM_OK "free_gb=$(free_gb)"
pmset -g assertions > $D/assertions-start.txt 2>&1
cd openjev
OPENJEV_BACKEND=mlx HF_HUB_OFFLINE=1 nohup .venv/bin/python -m openjev > $D/server.log 2>&1 &
SERVER_PID=$!
cd ..
log SERVER_START "pid=$SERVER_PID commit=$(git -C openjev rev-parse --short HEAD)"
for i in $(seq 1 180); do curl -s -o /dev/null -w "%{http_code}" $U/health 2>/dev/null | grep -q 200 && break; sleep 5; done
curl -s $U/health | grep -q . || { log SERVER_FAIL; exit 1; }
log SERVER_HEALTH
pmset -g assertions > $D/assertions-running.txt 2>&1
$PY run_d2.py --input authored144.jsonl --output $D/warm-read.jsonl --limit 3 > $D/warm-read.log 2>&1
$PY run_d3_gen.py --input authored144.jsonl --output $D/warm-gen.jsonl --limit 3 > $D/warm-gen.log 2>&1
log WARMUP "$(tail -1 $D/warm-read.log) $(tail -1 $D/warm-gen.log)"
wait_quiet rvg
$PY run_d2.py --input authored144.jsonl --output $D/d3-read-p1.jsonl > $D/d3-read-p1.log 2>&1
wait_quiet rvg_gen
$PY run_d3_gen.py --input authored144.jsonl --output $D/d3-gen-p1.jsonl > $D/d3-gen-p1.log 2>&1
log D3_RVG_p1 "read=$(tail -1 $D/d3-read-p1.log) gen=$(tail -1 $D/d3-gen-p1.log)"
wait_quiet load
$PY run_d3_load.py --levels 1,16 --n 200 --seed 7 > $D/d3-load-s7.jsonl 2> $D/d3-load-s7.err
log D3_LOAD_s7 "$(tr '\n' ' ' < $D/d3-load-s7.jsonl)"
log POSTHOC_DONE
