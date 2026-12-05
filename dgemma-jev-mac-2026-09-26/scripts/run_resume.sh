#!/bin/zsh
# 2026-09-25 resume (PREREG 変更履歴 09:30Z). Waits for ~/MAC.lock, then:
# authored/wanli r2,r3 -> read-vs-gen (5 alternations, 3 if first gen pass > 900 s)
# -> load (1,16 x5 seeds; 32,64 x1) -> typesafe102 r1..r3. Logs to times-0925.txt.
cd ~/verify/dgemma-jev || exit 1
export PATH="$HOME/.local/bin:$PATH"
PY=openjev/.venv/bin/python
U=http://127.0.0.1:8080
T=times-0925.txt
ts() { date -u +%FT%TZ; }
log() { echo "$1=$(ts) $2" >> $T; }
SERVER_PID=""
HAVE_LOCK=0

CLEANED=0
cleanup() {
  [ $CLEANED = 1 ] && return; CLEANED=1
  if [ -n "$SERVER_PID" ]; then kill $SERVER_PID 2>/dev/null; sleep 5; kill -9 $SERVER_PID 2>/dev/null; fi
  pkill -f "python -m openjev" 2>/dev/null
  if [ $HAVE_LOCK = 1 ] && [ "$(cat ~/MAC.lock 2>/dev/null)" = "dgemma" ]; then rm -f ~/MAC.lock; fi
  log CLEANUP "server_stopped lock_released=$HAVE_LOCK"
}
trap cleanup EXIT
trap 'cleanup; exit 1' INT TERM

# --- lock ---
log LOCK_WAIT_START
while ! ( set -C; echo dgemma > ~/MAC.lock ) 2>/dev/null; do sleep 60; done
HAVE_LOCK=1
log LOCK_ACQUIRED

# --- wait until quiet: no nemo-speech / other heavy python, >= 17 GB free+inactive ---
quiet() {
  pgrep -f nemo-speech >/dev/null && return 1
  for p in $(pgrep -f python); do
    [ "$p" = "$SERVER_PID" ] && continue
    c=$(ps -o pcpu= -p $p 2>/dev/null | tr -d ' ' | cut -d. -f1)
    [ -n "$c" ] && [ "$c" -gt 50 ] && return 1
  done
  return 0
}
wait_quiet() {
  n=0; while ! quiet; do n=$((n+1)); [ $n = 1 ] && log WAIT_QUIET_START "$1"; sleep 60; done
  [ $n -gt 0 ] && log WAIT_QUIET_END "$1 waited_min=$n"
  return 0
}
free_gb() { vm_stat | awk '/Pages free|Pages inactive|Pages speculative/ {gsub("\\.","",$NF); s+=$NF} END {printf "%d", s*16384/1073741824}'; }

wait_quiet before_server
while [ "$(free_gb)" -lt 17 ]; do log WAIT_MEM "free_gb=$(free_gb)"; sleep 60; done
log MEM_OK "free_gb=$(free_gb)"

# --- keep the partial r1 as record only ---
[ -f d2-typesafe102-r1.jsonl ] && mv d2-typesafe102-r1.jsonl d2-typesafe102-r1-partial90.jsonl
[ -f d2-typesafe102-r1.log ] && mv d2-typesafe102-r1.log d2-typesafe102-r1-partial90.log

# --- weights sha256 == blob name ---
SNAP=$(ls -d ~/.cache/huggingface/hub/models--mlx-community--diffusiongemma-26B-A4B-it-4bit/snapshots/*)
for f in model-00001-of-00004.safetensors model-00002-of-00004.safetensors model-00003-of-00004.safetensors model-00004-of-00004.safetensors tokenizer.json; do
  blob=$(basename "$(readlink "$SNAP/$f")"); h=$(shasum -a 256 "$SNAP/$f" | cut -d' ' -f1)
  echo "$h $f blob=$blob match=$([ "$h" = "$blob" ] && echo yes || echo NO)" >> weights-sha256.txt
done
log WEIGHTS_HASHED

# --- server ---
cd openjev
OPENJEV_BACKEND=mlx HF_HUB_OFFLINE=1 nohup .venv/bin/python -m openjev > ../server-0925.log 2>&1 &
SERVER_PID=$!
cd ..
log SERVER_START "pid=$SERVER_PID commit=$(git -C openjev rev-parse --short HEAD)"
for i in $(seq 1 180); do curl -s -o /dev/null -w "%{http_code}" $U/health 2>/dev/null | grep -q 200 && break; sleep 5; done
curl -s $U/health | grep -q . || { log SERVER_FAIL; exit 1; }
log SERVER_HEALTH

expect_rows() { case $1 in authored144) echo 144;; wanli256) echo 256;; typesafe102) echo 102;; esac; }
run_set() {  # set rep outfile-prefix
  out=$3-$1-r$2.jsonl
  [ -f $out ] && { log SKIP_EXISTS "$out"; return 1; }
  log ${3}_$1_r$2_START
  $PY run_d2.py --input $1.jsonl --output $out > $3-$1-r$2.log 2>&1
  n=$(wc -l < $out | tr -d ' ')
  log ${3}_$1_r$2_END "rows_written=$n expected=$(expect_rows $1) $(tail -1 $3-$1-r$2.log)"
  [ "$n" = "$(expect_rows $1)" ] || { log ROWCOUNT_FAIL "$out"; return 1; }
}

# --- D2 authored/wanli r2,r3 ---
for rep in 2 3; do for s in authored144 wanli256; do run_set $s $rep d2 || exit 1; done; done

# --- gen smoke (not counted) ---
$PY run_d3_gen.py --input authored144.jsonl --output d3-gen-smoke.jsonl --limit 3 > d3-gen-smoke.log 2>&1
log GEN_SMOKE "$(tail -1 d3-gen-smoke.log)"

# --- D3 read vs gen, alternating ---
reps=5
for rep in 1 2 3 4 5; do
  [ $rep -gt $reps ] && break
  wait_quiet rvg_r$rep
  $PY run_d2.py --input authored144.jsonl --output d3-read-r$rep.jsonl > d3-read-r$rep.log 2>&1
  wait_quiet rvg_gen_r$rep
  $PY run_d3_gen.py --input authored144.jsonl --output d3-gen-r$rep.jsonl > d3-gen-r$rep.log 2>&1
  log D3_RVG_r$rep "read=$(tail -1 d3-read-r$rep.log) gen=$(tail -1 d3-gen-r$rep.log)"
  if [ $rep = 1 ]; then
    gw=$(tail -1 d3-gen-r1.log | sed -n 's/.*"wall_s": \([0-9.]*\).*/\1/p' | cut -d. -f1)
    [ -n "$gw" ] && [ "$gw" -gt 900 ] && reps=3
    log D3_RVG_REPS "gen_r1_wall_s=$gw reps=$reps"
  fi
done

# --- D3 load ---
for seed in 1 2 3 4 5; do
  wait_quiet load_s$seed
  $PY run_d3_load.py --levels 1,16 --n 200 --seed $seed > d3-load-s$seed.jsonl 2> d3-load-s$seed.err
  log D3_LOAD_s$seed "$(tr '\n' ' ' < d3-load-s$seed.jsonl)"
done
wait_quiet load_32_64
$PY run_d3_load.py --levels 32,64 --n 200 --seed 6 > d3-load-3264.jsonl 2> d3-load-3264.err
log D3_LOAD_3264 "$(tr '\n' ' ' < d3-load-3264.jsonl)"

# --- D2 typesafe102 x3 ---
for rep in 1 2 3; do run_set typesafe102 $rep d2 || exit 1; done

log RESUME_DONE
