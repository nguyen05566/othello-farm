#!/bin/bash
# build_edax.sh — build Edax v4.6 + patch lệnh GTP "setboard" (dùng bởi othello_bot).
# Chạy trên runner x86_64 (GitHub Actions) hoặc VM arm64: ARCH=armv8-a bash setup/build_edax.sh
set -euo pipefail

ARCH="${ARCH:-x86-64}"
SRC="${SRC:-/tmp/edax-reversi}"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/../bot/edax"

if [ ! -d "$SRC/.git" ]; then
  git clone -q --depth 1 --branch v4.6 https://github.com/abulmo/edax-reversi "$SRC"
fi

python3 - "$SRC/src/gtp.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
if 'strcmp(cmd, "setboard")' in s:
    print("already patched")
    sys.exit(0)
s = s.replace('strcmp(param, "genmove") == 0 ||',
              'strcmp(param, "genmove") == 0 ||\n\t\t\t\tstrcmp(param, "setboard") == 0 ||', 1)
s = s.replace('"quit\\nboardsize\\nclear_board\\nkomi\\nplay\\ngenmove\\nundo\\n"',
              '"quit\\nboardsize\\nclear_board\\nsetboard\\nkomi\\nplay\\ngenmove\\nundo\\n"', 1)
anchor = '\t\t} else if (strcmp(cmd, "genmove") == 0) {'
block = '''\t\t} else if (strcmp(cmd, "setboard") == 0) {
\t\t\tBoard board;
\t\t\tint player = board_set(&board, param);
\t\t\tif (player == EMPTY) {
\t\t\t\tgtp_fail("syntax error (bad board)", id, has_id);
\t\t\t} else {
\t\t\t\tplay_new(play);
\t\t\t\tplay->board = board;
\t\t\t\tplay->player = player;
\t\t\t\tplay->initial_player = player;
\t\t\t\tgtp_send("", id, has_id);
\t\t\t}

'''
assert anchor in s, "gtp.c: không tìm thấy anchor genmove"
s = s.replace(anchor, block + anchor, 1)
open(p, 'w').write(s)
print("patched gtp.c")
PY

cd "$SRC/src"
mkdir -p "$SRC/bin"
make clean >/dev/null 2>&1 || true
make build ARCH="$ARCH" OS=linux CC=gcc
mkdir -p "$OUT"
cp "$SRC/bin/lEdax-$ARCH" "$OUT/lEdax"
chmod +x "$OUT/lEdax"

echo "--- smoke test (setboard + genmove) ---"
rc=0
( cd "$OUT" && { printf 'setboard ---------------------------OX------XO---------------------------*\n'; sleep 0.2; \
    printf 'genmove b\n'; sleep 2; printf 'quit\n'; } \
  | ./lEdax -gtp -l 6 > /tmp/edax_smoke.txt 2>/tmp/edax_smoke.err ) || rc=$?
echo "edax_rc=$rc"
echo "--- stdout ---"
cat -A /tmp/edax_smoke.txt || true
echo "--- stderr ---"
cat /tmp/edax_smoke.err || true
[ "$rc" -eq 0 ]
grep -qE '^= [a-h][1-8]' /tmp/edax_smoke.txt
echo "EDAX OK ($ARCH)"
