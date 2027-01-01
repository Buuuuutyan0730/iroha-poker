"""いろはポーカーの計算道具（勝率・レンジの中身）。

本に載せる数字は、この道具かソルバーで出したものだけを使う。
レンジは2か所から読む。
  - ranges_src/preflop_practice.html の全形式（キー「形式:スポット」。例 6max-nl25-100bb:RFI_BTN、hu-nl25-100bb:RFI_SB）
  - dist/ranges.json（今の本のレンジのタブ。9人卓MTT。キー「深さ:スポット」。例 30:RFI_BTN）

使い方（web/ から）:
  python3 tools/calc/poker.py spot  KEY
  python3 tools/calc/poker.py equity KEY IDX BOARD HAND...     ハンド対レンジの勝率
  python3 tools/calc/poker.py rvr   KEYA IDXA KEYB IDXB BOARD   レンジ対レンジの勝率
  python3 tools/calc/poker.py stats KEY IDX BOARD...           ボードごとのレンジの中身
  python3 tools/calc/poker.py list  [文字列]                     キーの一覧（文字列を含むものだけ）
例:
  python3 tools/calc/poker.py equity 6max-nl25-100bb:vs_open_BB_vs_BTN 1 Ks8d3c AdKc QsQd
  python3 tools/calc/poker.py rvr 6max-nl25-100bb:RFI_BTN 2 6max-nl25-100bb:vs_open_BB_vs_BTN 1 Ks8d3c
KEY は ranges.json の spots のキー、IDX は選択肢の番号（spot で確かめる）。
頻度は千分率（1000 = 100%）にそろえ、そのまま重みにする。選択肢の番号は fold=0, call=1, raise=2, allin=3。
勝率はモンテカルロ法（乱数の種は固定なので、同じ入力なら同じ結果）。
"""
import ast, bisect, itertools, json, os, random, sys

import eval7

RANKS = '23456789TJQKA'
SUITS = 'shdc'
_GRID = 'AKQJT98765432'
_HERE = os.path.dirname(os.path.abspath(__file__))
_spots = None


def _ranges_path():
    cands = [os.environ.get('IROHA_RANGES', ''),
             os.path.join(_HERE, '..', '..', 'dist', 'ranges.json'),   # web/dist
             os.path.join(_HERE, '..', '..', '..', 'ranges.json')]     # リポジトリの直下
    for p in cands:
        if p and os.path.exists(p):
            return p
    sys.exit('ranges.json が見つからない。build.py を先に動かすか、IROHA_RANGES で場所を渡す。')


_ACTS = ['fold', 'call', 'raise', 'allin']


def _practice_spots():
    """プリフロップ練習のデータ（全形式）を ranges.json と同じ形にする。"""
    p = os.environ.get('IROHA_PRACTICE') or os.path.join(_HERE, '..', '..', 'ranges_src', 'preflop_practice.html')
    if not os.path.exists(p):
        return {}
    h = open(p, encoding='utf-8').read()
    D, _ = json.JSONDecoder().raw_decode(h.split('const DATA = /*__DATA__*/', 1)[1])
    out = {}
    for f in D['formats']:
        for k, sp in (f.get('spots') or {}).items():
            cells = [[[round(fr.get(a, 0) * 1000) for a in _ACTS], hs] for fr, hs in sp['hg']]
            out[f"{f['id']}:{k}"] = {'k': k, 'd': f['stack_bb'], 'label': f"{f['name']} · {sp.get('label', k)}",
                                     'opts': [[o['id'], o['label']] for o in sp['options']], 'c': cells}
    return out


def spots():
    global _spots
    if _spots is None:
        _spots = dict(json.load(open(_ranges_path(), encoding='utf-8'))['spots'])
        _spots.update(_practice_spots())
    return _spots


def all_hands():
    """13x13 の169種類（AA, AKs, AKo …）。"""
    out = []
    for i, a in enumerate(_GRID):
        for j, b in enumerate(_GRID):
            out.append(a + b if i == j else (a + b + 's' if i < j else b + a + 'o'))
    return out


def spot(key):
    """(スポットの情報, {ハンド: 各選択肢の千分率の並び})"""
    x = spots()[key]
    c = ast.literal_eval(x['c']) if isinstance(x['c'], str) else x['c']
    m = {}
    for fr, hs in c:
        for h in hs.split():
            m[h] = fr
    return x, m


def combos(h):
    """'AKs' → [('As','Ks'), …]。ペアは6通り、スーテッドは4通り、オフスートは12通り。"""
    a, b = h[0], h[1]
    if len(h) == 2:
        return [(a + s1, b + s2) for s1, s2 in itertools.combinations(SUITS, 2)]
    if h[2] == 's':
        return [(a + s, b + s) for s in SUITS]
    return [(a + s1, b + s2) for s1 in SUITS for s2 in SUITS if s1 != s2]


def range_of(key, idx, wkey=None, widx=None, minf=1):
    """スポット key の選択肢 idx を取ったハンドの組み合わせと重み。
    wkey/widx を渡すと、その前の行動の頻度もかける（例：COがオープンし、3ベットにコールした範囲）。"""
    _, m = spot(key)
    w2 = spot(wkey)[1] if wkey else None
    out = []
    for h, f in m.items():
        if f[idx] < minf:
            continue
        w = f[idx] / 1000 * (w2[h][widx] / 1000 if w2 else 1)
        if w > 0:
            out += [(c, w) for c in combos(h)]
    return out


def cards(s):
    """'Ks8d3c' → ['Ks','8d','3c']"""
    return [s[i:i + 2] for i in range(0, len(s), 2)]


def _sampler(rng, dead):
    v = [(cc, w) for cc, w in rng if not set(cc) & dead]
    cum, t = [], 0
    for _, w in v:
        t += w
        cum.append(t)
    if not v:
        sys.exit('ボードや手札と重ならないハンドが、レンジに残っていない。')
    return lambda: v[min(bisect.bisect(cum, random.random() * t), len(v) - 1)][0]


def hand_vs_range(hero, board, rng, n=60000, seed=1):
    """hero（2枚）がレンジ rng に対して、残りのカードを最後まで配ったときの勝率（引き分けは半分）。"""
    random.seed(seed)
    dead = set(hero) | set(board)
    pick = _sampler(rng, dead)
    H = [eval7.Card(c) for c in hero]
    B = [eval7.Card(c) for c in board]
    deck0 = [r + s for r in RANKS for s in SUITS if r + s not in dead]
    k = 5 - len(board)
    won = 0.0
    for _ in range(n):
        cc = pick()
        X = [eval7.Card(c) for c in random.sample([c for c in deck0 if c not in cc], k)]
        a = eval7.evaluate(H + B + X)
        b = eval7.evaluate([eval7.Card(c) for c in cc] + B + X)
        won += 1 if a > b else (0.5 if a == b else 0)
    return won / n


def range_vs_range(ra, rb, board, n=40000, seed=2):
    """レンジ ra がレンジ rb に対して持つ勝率。"""
    random.seed(seed)
    dead = set(board)
    pa, pb = _sampler(ra, dead), _sampler(rb, dead)
    B = [eval7.Card(c) for c in board]
    deck0 = [r + s for r in RANKS for s in SUITS if r + s not in dead]
    k = 5 - len(board)
    won, cnt = 0.0, 0
    while cnt < n:
        x, y = pa(), pb()
        if set(x) & set(y):
            continue
        X = [eval7.Card(c) for c in random.sample([c for c in deck0 if c not in x and c not in y], k)]
        a = eval7.evaluate([eval7.Card(c) for c in x] + B + X)
        b = eval7.evaluate([eval7.Card(c) for c in y] + B + X)
        won += 1 if a > b else (0.5 if a == b else 0)
        cnt += 1
    return won / n


def _straight_outs(ranks):
    rs = set(ranks)
    outs = 0
    for r in RANKS:
        if r in rs:
            continue
        s = rs | {r}
        idx = {RANKS.index(x) for x in s} | ({-1} if 'A' in s else set())
        if any(all(i + k in idx for k in range(5)) for i in range(-1, 9)):
            outs += 1
    return outs


def _has_straight(ranks):
    idx = {RANKS.index(x) for x in ranks} | ({-1} if 'A' in ranks else set())
    return any(all(i + k in idx for k in range(5)) for i in range(-1, 9))


STRONG = ('Two Pair', 'Trips', 'Straight', 'Flush', 'Full House', 'Quads', 'Straight Flush')


def board_stats(rng, board):
    """ボード上でのレンジの中身（重みつきの%）。
    two   : ツーペア以上
    over  : オーバーペア、またはAのキッカーのトップペア以上のワンペア（ツーペア以上は除く）
    pair  : 手札がからむワンペア以上（ボードだけのペアは数えない）
    draw  : 役のないハンドのうち、フラッシュドローかオープンエンド（2種類以上のランクで完成する）ストレートドロー
    tot   : 組み合わせの重みの合計"""
    bc = [eval7.Card(c) for c in board]
    bset = set(board)
    branks = [c[0] for c in board]
    top = max(branks, key=RANKS.index)
    tot = pair = draw = two = over = 0.0
    for (c1, c2), w in rng:
        if {c1, c2} & bset:
            continue
        t = eval7.handtype(eval7.evaluate([eval7.Card(c1), eval7.Card(c2)] + bc))
        tot += w
        pocket = c1[0] == c2[0]
        touches = pocket or c1[0] in branks or c2[0] in branks
        made = t != 'High Card' and not (t == 'Pair' and not touches)
        if t in STRONG:
            two += w
        elif t == 'Pair' and touches:
            if pocket and RANKS.index(c1[0]) > RANKS.index(top):
                over += w
            elif top in (c1[0], c2[0]) and ('A' in (c1[0], c2[0]) or top == 'A'):
                over += w
        if made:
            pair += w
            continue
        suits = [c[1] for c in board + [c1, c2]]
        fd = any(suits.count(s) >= 4 for s in SUITS)
        ranks = [c[0] for c in board + [c1, c2]]
        oe = _straight_outs(ranks) >= 2 and not _has_straight(ranks)
        if fd or oe:
            draw += w
    pct = lambda v: round(v / tot * 100, 1)
    return {'tot': round(tot, 1), 'two': pct(two), 'over': pct(over), 'pair': pct(pair), 'draw': pct(draw)}


def _main(a):
    if not a:
        print(__doc__)
        return
    cmd = a[0]
    if cmd == 'list':
        for k in spots():
            if len(a) < 2 or a[1] in k:
                print(k)
    elif cmd == 'spot':
        x, m = spot(a[1])
        print(x.get('label'))
        for o in x['opts']:
            i = _ACTS.index(o[0])
            share = sum(f[i] * len(combos(h)) for h, f in m.items()) / 1000 / 1326 * 100
            print(f'{i}: {o[1]}  レンジ全体の{share:.1f}%')
    elif cmd == 'equity':
        rng = range_of(a[1], int(a[2]))
        for h in a[4:]:
            print(h, round(hand_vs_range(tuple(cards(h)), cards(a[3]), rng) * 100, 1))
    elif cmd == 'rvr':
        ra, rb = range_of(a[1], int(a[2])), range_of(a[3], int(a[4]))
        print(a[5], round(range_vs_range(ra, rb, cards(a[5])) * 100, 1))
    elif cmd == 'stats':
        rng = range_of(a[1], int(a[2]))
        for b in a[3:]:
            print(b, board_stats(rng, cards(b)))
    else:
        print(__doc__)


if __name__ == '__main__':
    _main(sys.argv[1:])
