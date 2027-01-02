"""「エクイティの差が打つ頻度を、ナッツの差が額を決める」を、解いた全フロップで確かめる。

使い方（src/ から。numpy が要る。GTOpen は開かなくてよい）:
  python3 tools/solver/principle_check.py srp_btn_bb
見るのは、BBがチェックしたあとのBTNの打ち方（1/3と75%の頻度）と、そのときの両者のレンジ。
  バケット  : 相手のレンジに対するエクイティで分けたハンドの割合。強い70%以上、良い50〜70%、弱い25〜50%、ゴミ25%未満
  ナッツの差: エクイティ90%以上のハンドの割合（BTN − BB、ポイント）
  説明できる割合: 計算に使っていないボードでの決定係数。同じ数字の組み合わせのフロップは、必ず同じ側に分ける（10分割を3回）
平均と相関には、フロップの重み（合計22,100）を掛ける。
"""
import gzip, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_flops as rf

spot = sys.argv[1]
rows = []
for b, w in rf.canonical_flops():
    with gzip.open(os.path.join(rf.DATA, spot, b + '.json.gz')) as f:
        rows.append((b, w, json.load(f)['lines']['a0']))          # a0 = BBがチェックしたあと
W = np.array([w for _, w, _ in rows], float)
F = np.array([n['freqs'] for _, _, n in rows]) * 100
if F.shape[1] != 3:
    sys.exit('1/3と75%の2つの額で解いた結果にだけ使える。')
Y = {'頻度': F[:, 1] + F[:, 2], '1/3': F[:, 1], '75%': F[:, 2]}


def share(pl):
    """エクイティの区分（90〜、80〜、70〜、60〜、50〜、25〜、0〜）ごとの割合（%）"""
    x = np.array([[c['w'] for c in n['players'][pl]['cats']['eqa']] for _, _, n in rows])
    return 100 * x / x.sum(1, keepdims=True)


btn, bb = share(1), share(0)
four = lambda s: np.column_stack([s[:, :3].sum(1), s[:, 3:5].sum(1), s[:, 5], s[:, 6]])
diff, nut = four(btn) - four(bb), btn[:, 0] - bb[:, 0]
eq = np.array([n['players'][1]['eq'] for _, _, n in rows]) * 100
ranks = [''.join(b[::2]) for b, _, _ in rows]
suits = np.array([len(set(b[1::2])) for b, _, _ in rows])
pair = np.array([len(set(r)) < 3 for r in ranks])
kind = np.where(pair, 'ペアボード', np.where(suits == 1, 'モノトーン', np.where(suits == 2, 'ツートン', 'レインボー')))


def avg(x, m):
    return np.average(x[m], weights=W[m])


def corr(a, b, m):
    a, b = a - avg(a, m), b - avg(b, m)
    return avg(a * b, m) / np.sqrt(avg(a * a, m) * avg(b * b, m))


def explained(cols, y):
    X = np.column_stack(cols)
    X = (X - X.mean(0)) / X.std(0)
    k = X.shape[1]
    X = np.column_stack([X] + [X[:, i] * X[:, j] for i in range(k) for j in range(i, k)])   # 2乗と掛け算の項
    X = np.column_stack([np.ones(len(X)), (X - X.mean(0)) / X.std(0)])
    L = 3.0 * np.eye(X.shape[1]); L[0, 0] = 0
    names, out = sorted(set(ranks)), []
    for seed in (1, 2, 3):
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
        print('   ', label, {k: round(float(corr(x, y, m)), 2) for k, y in Y.items()})
print('■ ナッツの差で5等分したとき（ナッツの差の平均、1/3の頻度、75%の頻度）')
for name in ['レインボー', 'ツートン', 'モノトーン', 'ペアボード']:
    m = kind == name
    g = np.digitize(nut, np.quantile(nut[m], [.2, .4, .6, .8]))
    print(name, [tuple(round(float(avg(x, m & (g == k))), 1) for x in (nut, F[:, 1], F[:, 2])) for k in range(5)])
print('■ 全体で、打ち方の違いを説明できる割合（%）')
both = [s for p in (btn, bb) for s in (p[:, 0], p[:, 1:3].sum(1), p[:, 3:5].sum(1), p[:, 5])]
for label, cols in (('勝率の平均だけ', [eq]), ('ナッツの差だけ', [nut]),
                    ('バケットの差とナッツの差', [diff[:, 0], diff[:, 1], diff[:, 3], nut]),
                    ('両者のバケット（90%以上を分ける）', both)):
    print(label, {k: round(explained(cols, y)) for k, y in Y.items()})
