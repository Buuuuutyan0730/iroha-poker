"""「エクイティの差が打つ頻度を、ナッツの差が額を決める」を、解いた全フロップで確かめる。

使い方（src/ から。numpy が要る。GTOpen は開かなくてよい）:
  python3 tools/solver/principle_check.py srp_btn_bb                全1,755フロップ（額は1/3と75%）
  python3 tools/solver/principle_check.py srp_btn_bb 95             代表のフロップだけ（47・95・184枚）。下と比べるときの基準値
  python3 tools/solver/principle_check.py srp_btn_bb_3sizes 95      同じフロップを、額3つ（1/3・2/3・125%）で。solve_hands.py の結果を読む
  （枚数の代わりに solved と書くと、額3つで解いてあるフロップの全部。代表の選び方ではないので、平均は全体を表さない）
見るのは、BBがチェックしたあとのBTNの打ち方（額ごとの頻度）と、そのときの両者のレンジ。
  バケット  : 相手のレンジに対するエクイティで分けたハンドの割合。強い70%以上、良い50〜70%、弱い25〜50%、ゴミ25%未満
  ナッツの差: エクイティ90%以上のハンドの割合（BTN − BB、ポイント）
  説明できる割合: 計算に使っていないボードでの決定係数。同じ数字の組み合わせのフロップは、必ず同じ側に分ける（10分割を3回。枚数を絞ったときは20回）
平均と相関には、フロップの重み（合計22,100）を掛ける。代表のフロップは、重みの大きいものほど選ばれやすい選び方なので、重みを掛けない。
枚数を絞ったときは、相関のあとに、ボードを選び直して計算したときの95%の幅（ブートストラップ2,000回）も出す。
"""
import gzip, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_flops as rf

spot, few = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
flops, folder = rf.canonical_flops(), os.path.join(rf.DATA, spot)
if few:
    pick = {f[:-8] for f in os.listdir(os.path.join(rf.DATA, 'srp_btn_bb_3sizes_hands')) if f.endswith('.json.gz')} if few == 'solved' else set(rf.subset(flops, int(few)))
    flops = [(b, 1) for b, _ in flops if b in pick]
if os.path.isdir(folder + '_hands'):
    folder += '_hands'
EDGE = [.9, .8, .7, .6, .5, .25]                                   # エクイティの区分: 90〜、80〜、70〜、60〜、50〜、25〜、0〜


def load(board):
    """BBがチェックしたあとの、BTNの打ち方の頻度、両者の区分ごとの割合（%）、BTNの勝率の平均"""
    with gzip.open(os.path.join(folder, board + '.json.gz')) as f:
        d = json.load(f)
    if 'lines' in d:                                               # run_flops.py の結果（平均だけ）
        n = d['lines']['a0']
        cats = [np.array([c['w'] for c in p['cats']['eqa']]) for p in n['players']]
        return n['freqs'], [100 * c / c.sum() for c in cats], n['players'][1]['eq'] * 100
    n, cats = d['nodes']['0'], []                                  # solve_hands.py の結果（ハンドごと）
    for hands in n['hands']:
        hands = [h for h in hands if h['eq'] is not None]
        w, e = np.array([h['reach'] * h['valid'] for h in hands]), np.array([h['eq'] for h in hands])
        g = sum((e < x).astype(int) for x in EDGE)
        cats.append(100 * np.bincount(g, w, 7) / w.sum())
    return w @ np.array([h['strategy'] for h in hands]) / w.sum(), cats, 100 * w @ e / w.sum()


rows = [(b, w, load(b)) for b, w in flops]
W = np.array([w for _, w, _ in rows], float)
F = np.array([n[0] for _, _, n in rows]) * 100
if F.shape[1] == 3:
    Y = {'頻度': F[:, 1] + F[:, 2], '1/3': F[:, 1], '75%': F[:, 2]}
elif F.shape[1] == 4:
    Y = {'頻度': F[:, 1:].sum(1), '1/3': F[:, 1], '2/3': F[:, 2], '125%': F[:, 3], '2/3と125%': F[:, 2] + F[:, 3]}
else:
    sys.exit('額が2つか3つの結果にだけ使える。')


def share(pl):
    return np.array([n[1][pl] for _, _, n in rows])


btn, bb = share(1), share(0)
four = lambda s: np.column_stack([s[:, :3].sum(1), s[:, 3:5].sum(1), s[:, 5], s[:, 6]])
diff, nut = four(btn) - four(bb), btn[:, 0] - bb[:, 0]
eq = np.array([n[2] for _, _, n in rows])
ranks = [''.join(b[::2]) for b, _, _ in rows]
suits = np.array([len(set(b[1::2])) for b, _, _ in rows])
pair = np.array([len(set(r)) < 3 for r in ranks])
kind = np.where(pair, 'ペアボード', np.where(suits == 1, 'モノトーン', np.where(suits == 2, 'ツートン', 'レインボー')))


def avg(x, m):
    return np.average(x[m], weights=W[m])


def corr(a, b, m):
    a, b = a - avg(a, m), b - avg(b, m)
    return avg(a * b, m) / np.sqrt(avg(a * a, m) * avg(b * b, m))


def spread(a, b, m):
    """相関と、枚数を絞ったときは95%の幅"""
    c = f'{corr(a, b, m):+.2f}'
    if not few:
        return c
    i, rs = np.flatnonzero(m), np.random.RandomState(1)
    x = [np.corrcoef(a[j], b[j])[0, 1] for j in (rs.choice(i, len(i)) for _ in range(2000))]
    lo, hi = np.percentile(x, [2.5, 97.5])
    return f'{c}（{lo:+.2f}〜{hi:+.2f}）'


def explained(cols, y):
    X = np.column_stack(cols)
    X = (X - X.mean(0)) / X.std(0)
    k = X.shape[1]
    X = np.column_stack([X] + [X[:, i] * X[:, j] for i in range(k) for j in range(i, k)])   # 2乗と掛け算の項
    X = np.column_stack([np.ones(len(X)), (X - X.mean(0)) / X.std(0)])
    L = 3.0 * np.eye(X.shape[1]); L[0, 0] = 0
    names, out = sorted(set(ranks)), []
    for seed in range(1, 21 if few else 4):
        fold = dict(zip(names, np.random.RandomState(seed).randint(0, 10, len(names))))
        fold, pred = np.array([fold[r] for r in ranks]), np.zeros(len(y))
        for f in range(10):
            t = fold != f
            A = X[t] * W[t][:, None]
            pred[~t] = X[~t] @ np.linalg.solve(A.T @ X[t] + L, A.T @ y[t])
        mu = np.average(y, weights=W)
        out.append(1 - np.average((y - pred) ** 2, weights=W) / np.average((y - mu) ** 2, weights=W))
    return 100 * np.mean(out)


everything = np.ones(len(rows), bool)
print('■ 平均の打ち方と、相関')
for name in ['全体', 'レインボー', 'ツートン', 'モノトーン', 'ペアボード']:
    m = everything if name == '全体' else kind == name
    print(f'{name} {m.sum()}枚', {k: round(float(avg(y, m)), 1) for k, y in Y.items()})
    for label, x in (('勝率の平均', eq), ('強いハンドの差', diff[:, 0]), ('ナッツの差', nut)):
        print('   ', label, {k: spread(x, y, m) for k, y in Y.items()})
parts = 3 if few else 5
print(f'■ ナッツの差で{parts}等分したとき（ナッツの差の平均、' + '、'.join(k for k in Y if k != '頻度') + '）')
for name in ['レインボー', 'ツートン', 'モノトーン', 'ペアボード']:
    m = kind == name
    g = np.digitize(nut, np.quantile(nut[m], np.arange(1, parts) / parts))
    print(name, [tuple(round(float(avg(x, m & (g == k))), 1) for x in [nut] + [y for k2, y in Y.items() if k2 != '頻度']) for k in range(parts)])
print('■ 全体で、打ち方の違いを説明できる割合（%）')
both = [s for p in (btn, bb) for s in (p[:, 0], p[:, 1:3].sum(1), p[:, 3:5].sum(1), p[:, 5])]
for label, cols in (('勝率の平均だけ', [eq]), ('ナッツの差だけ', [nut]),
                    ('バケットの差とナッツの差', [diff[:, 0], diff[:, 1], diff[:, 3], nut]),
                    ('両者のバケット（90%以上を分ける）', both)):
    print(label, {k: round(explained(cols, y)) for k, y in Y.items()})
