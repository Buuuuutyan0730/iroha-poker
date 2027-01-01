#!/bin/bash
# 組み上がった dist/ を一時的に配信し、飛び先の確認と、スマホ幅（390x740）の表示の確認をする。
# 使い方（web/ から）: bash tools/checks/run.sh   → 「飛び先: 確かめた数 見つからない数」「表示: 問題のあった場面の数」
set -e
cd "$(dirname "$0")/../.."
python3 -m http.server 8765 -d dist >/dev/null 2>&1 & S=$!
trap 'kill $S' EXIT
sleep 1
echo -n "飛び先: "; python3 tools/checks/links.py | head -1
python3 tools/checks/layout.py 390x740 /tmp/layout_390.json >/dev/null
python3 -c "import json;r=json.load(open('/tmp/layout_390.json'));print('表示:',len(r));[print(' ',k,v[:2]) for k,v in list(r.items())[:20]]"
