#!/usr/bin/env bash
# Runs the 10 capacity tasks sequentially in isolated headless Claude Code. Writes one JSON line per run.
set -u
CLAUDE=${CLAUDE:-/c/Users/melsa/.local/bin/claude.exe}
WORK=$1; OUT=$2; MODEL=${MODEL:-sonnet}
for d in "$WORK"/c*; do
  n=$(basename "$d")
  res=$(cd "$d" && timeout 600 "$CLAUDE" -p "The unit test in test_m.py fails. Fix m.py so it passes, then run: python -m unittest -q" \
    --model "$MODEL" --output-format json --no-session-persistence --disable-slash-commands --strict-mcp-config \
    --setting-sources "" --restricted --tools "Read,Edit,Write,Glob,Grep,Bash" --allowedTools "Bash(python *)" \
    --permission-mode acceptEdits --permission-prompts none --max-turns 15 2>&1)
  pass=$(cd "$d" && python -m unittest -q >/dev/null 2>&1 && echo true || echo false)
  printf '%s' "$res" | python -c "import sys,json
raw=sys.stdin.read()
try: j=json.loads(raw)
except Exception: j={'is_error':True,'raw':raw[:300]}
print(json.dumps({'task':'$n','pass':$pass=='true' if False else '$pass'=='true','is_error':j.get('is_error'),'cost_usd':j.get('total_cost_usd'),'turns':j.get('num_turns'),'ms':j.get('duration_ms'),'api_error':j.get('api_error_status'),'raw':j.get('raw')}))" >> "$OUT"
done
