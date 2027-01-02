"""全フロップを GTOpen で解いて、1フロップずつ保存する。途中で止めても、続きから再開できる。

使い方（src/ から。先に GTOpen を開いておく）:
  python3 tools/solver/run_flops.py srp_btn_bb --hours 6   6時間たったら、区切りのよい所で止まる
  python3 tools/solver/run_flops.py srp_btn_bb --limit 4   新しく4フロップだけ解く
  python3 tools/solver/run_flops.py srp_btn_bb --boards KsTd8c,AhAd7c   選んだフロップだけ解く（スートは問わない）
  python3 tools/solver/run_flops.py srp_btn_bb --status    進み具合を見る（何も解かない）
止め方: Ctrl+C か、保存先に STOP という名前のファイルを置く。解き終えた分は残る。同じコマンドで続きから進む。

条件は settings.json。保存先はリポジトリの外の solvers/data/<場面>/（IROHA_SOLVER_DATA で変えられる）。
解く順番は、184フロップの代表（GTOpen と同じ選び方）を先に、残りをあとに、それぞれ決まった乱数の順。途中までの結果も偏りにくい。
フロップ1枚の重み（weight）は、同じ形のフロップの数（合計22,100）。平均を出すときは必ず掛ける。
"""
import argparse, gzip, hashlib, itertools, json, os, random, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'calc'))
import poker

API = 'http://127.0.0.1:3737'
REPORTS = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'GTOpen', 'saves', 'reports')
DATA = os.environ.get('IROHA_SOLVER_DATA') or os.path.normpath(os.path.join(HERE, *['..'] * 4, 'solvers', 'data'))


def ask(path, body=None):
    req = urllib.request.Request(API + path, None if body is None else json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    for n in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            sys.exit(f'GTOpen が断った: {path} {e.code} {e.read().decode()[:500]}')
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if n == 4:
                sys.exit('GTOpen につながらない。GTOpen を開いてから、同じコマンドでもう一度動かす。')
            time.sleep(3)


def canonical(board):
    """'Kh8d3s' のようなフロップを、GTOpen の標準の名前にする。"""
    c = [('23456789TJQKA'.index(board[i]), 'cdhs'.index(board[i + 1])) for i in (0, 2, 4)]
    key = min(tuple(sorted((r * 4 + p[s] for r, s in c), reverse=True)) for p in itertools.permutations(range(4)))
    return ''.join('23456789TJQKA'[k // 4] + 'cdhs'[k % 4] for k in key)


def canonical_flops():
    """スートの入れ替えで同じになるフロップを1つにまとめた1,755種類と、その数。並びと名前は GTOpen と同じ。"""
    perms = list(itertools.permutations(range(4)))
    n = {}
    for x, y, z in itertools.combinations(range(51, -1, -1), 3):
        key = min(tuple(sorted((c // 4 * 4 + p[c % 4] for c in (x, y, z)), reverse=True)) for p in perms)
        n[key] = n.get(key, 0) + 1
    name = lambda c: '23456789TJQKA'[c // 4] + 'cdhs'[c % 4]
    return [(''.join(map(name, k)), w) for k, w in sorted(n.items(), reverse=True)]


def subset(flops, n):
    total, cum, ti, out = sum(w for _, w in flops), 0, 0, []
    for b, w in flops:
        cum += w
        hit = False
        while ti < n and (ti + 0.5) / n * total <= cum:
            hit, ti = True, ti + 1
        if hit:
            out.append(b)
    return out


def solve_order(flops):
    """代表184フロップを先に、残りをあとに並べる。代表の中もばらばらにして、途中で止めても偏らないようにする。"""
    out = subset(flops, 184)
    random.Random(184).shuffle(out)
    rest = [b for b, _ in flops if b not in set(out)]
    random.Random(20270101).shuffle(rest)
    return out + rest


def range_text(key, idx, label):
    x, hands = poker.spot(key)
    if x['opts'][idx][1] != label:
        sys.exit(f"レンジの選択肢が設定と違う: {key} の {idx} は {x['opts'][idx][1]}、設定は {label}")
    return ','.join(f'{h}:{w[idx] / 1000:g}' for h, w in hands.items() if w[idx] > 0)


def build(name):
    """settings.json から、GTOpen に渡す条件を作る。"""
    s = json.load(open(os.path.join(HERE, 'settings.json'), encoding='utf-8'))
    p, sp = s['premise'], s['spots'][name]
    f = s[sp.get('postflop', 'postflop')]   # ベット額の設定。場面に書いてなければ postflop
    put = p[sp['invested']]
    menu = [f['flop'], f['turn'], f['river']]
    spot = {'board': '', 'positions': sp['positions'],
            'range_oop': range_text(*sp['range_oop']), 'range_ip': range_text(*sp['range_ip']),
            'starting_pot': 2 * put + sum(p[d] for d in sp['dead']), 'effective_stack': p['stack'] - put,
            'rake_pct': p['rake_pct'], 'rake_cap': p['rake_cap'],
            'allin_threshold': f['allin_threshold'], 'max_raises': f['max_raises'], 'oop': menu, 'ip': menu}
    return {'gtopen': s['gtopen_version'], 'target': f['target'], 'max_iterations': f['max_iterations'], 'spot': spot}


def write(path, data):
    """書きかけのファイルを残さないように、別名で書いてから置き換える。"""
    with open(path + '.tmp', 'wb') as f:
        f.write(data)
    os.replace(path + '.tmp', path)


def harvest(name, out, weights):
    """GTOpen の集計から、解き終えたフロップを1つずつ保存する。全部を保存できたと確かめてから、GTOpen 側の控えを消す。"""
    path, folder = os.path.join(REPORTS, name + '.json'), os.path.join(REPORTS, name + '.lines')
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as f:
        rep = json.load(f)
    for r in rep['flops']:
        b = r['board']
        with open(os.path.join(folder, b + '.json'), encoding='utf-8') as f:
            d = {'board': b, 'weight': weights[b], 'row': r, 'lines': json.load(f)}
        to = os.path.join(out, b + '.json.gz')
        write(to, gzip.compress(json.dumps(d, separators=(',', ':')).encode(), 6))
        with gzip.open(to) as f:
            if json.load(f) != d:
                sys.exit(f'保存した中身が元と違う: {to}。GTOpen 側の控えは残してある。')
    if rep.get('error'):
        print('GTOpen の報告:', rep['error'], flush=True)
    if not rep['flops'] and os.path.isdir(folder) and os.listdir(folder):
        print('解いた形跡があるのに取り出せない。控えを残す:', path, flush=True)
    else:
        ask('/api/reports/delete', {'name': name})
    return rep['flops']


def main():
    a = argparse.ArgumentParser()
    a.add_argument('spot'); a.add_argument('--hours', type=float); a.add_argument('--limit', type=int)
    a.add_argument('--boards'); a.add_argument('--chunk', type=int, default=6); a.add_argument('--status', action='store_true')
    a = a.parse_args()
    cfg, flops = build(a.spot), canonical_flops()
    weights, out = dict(flops), os.path.join(DATA, a.spot)
    os.makedirs(out, exist_ok=True)
    man, text = os.path.join(out, 'manifest.json'), json.dumps(cfg, ensure_ascii=False, indent=1, sort_keys=True)
    if os.path.exists(man) and open(man, encoding='utf-8').read() != text:
        sys.exit(f'保存済みの結果と条件が違う。混ざるので止める。条件を戻すか、{out} を別の名前にしてから動かす。')
    order = list(dict.fromkeys(canonical(b) for b in a.boards.split(','))) if a.boards else solve_order(flops)
    todo = lambda: [b for b in order if not os.path.exists(os.path.join(out, b + '.json.gz'))]
    if a.status:
        rows = [json.loads(gzip.open(os.path.join(out, f)).read())['row'] for f in os.listdir(out) if f.endswith('.gz')]
        sec = sum(r['wall_seconds'] for r in rows) / len(rows) if rows else 0
        print(f'{len(rows)}/{len(flops)} フロップ、1フロップ平均 {sec:.1f} 秒、残り約 {sec * (len(flops) - len(rows)) / 3600:.1f} 時間')
        print('精度の目標に届かなかったフロップ:', [r['board'] for r in rows if r['exploit_pct'] > cfg['target']] or 'なし')
        return
    lock = open(os.path.join(out, 'lock'), 'a+')
    try:
        import msvcrt; lock.seek(0); msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except ImportError:
        pass
    except OSError:
        sys.exit('同じ場面を、別の run_flops.py が解いている。')
    v = ask('/api/version')['version']
    if v != cfg['gtopen']:
        sys.exit(f"GTOpen の版が {v}。固定した版は {cfg['gtopen']}。")
    if ask('/api/share')['on']:
        sys.exit('GTOpen の SHARE SOLVES がオンになっている。結果が外へ送られるので、オフにしてから動かす。')
    write(man, text.encode('utf-8'))
    tag = f"iroha {a.spot} {hashlib.sha1(text.encode()).hexdigest()[:8]}"
    stop, t0, done = os.path.join(out, 'STOP'), time.time(), 0

    def finish(name):
        """走っている集計が終わるのを待つ。Ctrl+C か STOP なら、そこで止めて解けた分を取り出す。"""
        halt = False
        while True:
            try:
                st = ask('/api/reports/status')
                if not st['running']:
                    return halt
                if os.path.exists(stop) and not halt:
                    halt = True; ask('/api/reports/stop', {})
                time.sleep(2)
            except KeyboardInterrupt:
                halt = True; ask('/api/reports/stop', {})

    st = ask('/api/reports/status')
    if st['running'] and not str(st.get('name', '')).startswith(tag):
        sys.exit('GTOpen で別の集計が動いている。終わってから動かす。')
    halt, miss = st['running'] and finish(tag), 0
    for f in (os.listdir(REPORTS) if os.path.isdir(REPORTS) else []):   # 前回、取り出す前に止まった分
        if f.startswith(tag) and f.endswith('.json'):
            print('前回の残りを取り出した:', len(harvest(f[:-5], out, weights)), 'フロップ', flush=True)
    while not halt:
        left = todo()
        if a.limit is not None:
            left = left[:a.limit - done]
        if not left:
            print('解く分は終わり。', flush=True); break
        if a.hours and time.time() - t0 > a.hours * 3600:
            print('決めた時間になったので止まる。', flush=True); break
        name = f'{tag} {int(time.time())}'
        ask('/api/reports/run', {'name': name, 'spot': cfg['spot'], 'boards': left[:a.chunk],
                                 'max_iterations': cfg['max_iterations'], 'target': cfg['target']})
        halt = finish(name)
        rows = harvest(name, out, weights)
        done += len(rows)
        for r in rows:
            print(time.strftime('%H:%M:%S'), r['board'], f"{r['wall_seconds']:.0f}秒 {r['engine']} 反復{r['iterations']} 精度{r['exploit_pct']:.3f}%", flush=True)
        print(f'  ここまで {len(order) - len(todo())}/{len(order)}', flush=True)
        miss = 0 if rows else miss + 1
        if miss == 1 and not halt:   # 前のフロップのメモリが空く前に始めると、木が大きすぎると断られる。空くのを待って、1回だけやり直す
            print('20秒待って、もう一度だけ試す。', flush=True); time.sleep(20)
        elif miss and not halt:
            sys.exit('1つも解けなかったので止める。GTOpen の画面で理由を確かめる。')
    if os.path.exists(stop):
        os.remove(stop)
    if halt:
        print('止めた。同じコマンドで続きから進む。', flush=True)


if __name__ == '__main__':
    main()
