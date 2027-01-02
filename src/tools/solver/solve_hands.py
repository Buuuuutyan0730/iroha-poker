"""フロップを1枚ずつ GTOpen で解いて、ハンドごとの打ち方とEVを残す。途中で止めても、続きから再開できる。

使い方（src/ から。先に GTOpen を開いておく。解いている間は、GTOpen の画面で別の場面を解かない）:
  python3 tools/solver/solve_hands.py srp_btn_bb_3sizes              代表184フロップを解く
  python3 tools/solver/solve_hands.py srp_btn_bb_3sizes --hours 3    3時間たったら、区切りのよい所で止まる
  python3 tools/solver/solve_hands.py srp_btn_bb_3sizes --status     進み具合を見る（何も解かない）
止め方: Ctrl+C か、保存先に STOP という名前のファイルを置く。解き終えた分は残る。同じコマンドで続きから進む。

run_flops.py は、ハンドの種類ごとの平均だけを残す（1枚約0.1MB）。こちらは、1フロップにつき2つのファイルを残す。
  <フロップ>.json.gz  フロップの全部の分かれ道で、ハンドごとの頻度・打ち方ごとのEV・エクイティ（1枚約0.6MB。平均を出すときの重みは reach × valid）
  <フロップ>.gto      ターンとリバーまで含めた解（1枚約200MB）。GTOpen の saves フォルダに写すと、画面で開ける
保存先はリポジトリの外の solvers/data/<場面>_hands/。条件は settings.json、解く順番は run_flops.py と同じ。
"""
import argparse, gzip, json, os, shutil, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_flops as rf

SAVES = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'GTOpen', 'saves')
KEEP = ('combo', 'reach', 'valid', 'eq', 'ev', 'strategy', 'evs')


class Refused(Exception):
    pass


def ask(path, body=None):
    """rf.ask と同じ。ただし、断られたときに止まらず Refused を返す（木が大きすぎる場面を飛ばすため）。"""
    req = urllib.request.Request(rf.API + path, None if body is None else json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        raise Refused(f'{path} {e.code} {e.read().decode()[:300]}')
    except (urllib.error.URLError, ConnectionError, TimeoutError):
        sys.exit('GTOpen につながらない。GTOpen を開いてから、同じコマンドでもう一度動かす。')


def node(path):
    n = ask('/api/node', {'path': [{'type': 'action', 'index': i} for i in path]})
    if n['node_type'] != 'action' or n['street'] != 0:
        return path, None
    players = [[{k: h[k] for k in KEEP if k in h} for h in p['hands'] if h['reach'] > 0] for p in n['players']]
    return path, {'player': n['player'], 'pot': n['pot'], 'put': n['put'], 'actions': n['actions'], 'hands': players}


def flop_nodes():
    """フロップの全部の分かれ道。キーは選んだ打ち方の番号（'' が最初、'0' がBBのチェックのあと）。"""
    out, todo = {}, [[]]
    with ThreadPoolExecutor(4) as pool:
        while todo:
            nxt = []
            for path, n in pool.map(node, todo):
                if n:
                    out[','.join(map(str, path))] = n
                    nxt += [path + [i] for i in range(len(n['actions']))]
            todo = nxt
    return out


def solve(board, cfg, stop):
    """解いて、GTOpen の状態を返す。止めるよう言われたら None。"""
    ask('/api/spot', {**cfg['spot'], 'board': board})
    ask('/api/solve', {'max_iterations': cfg['max_iterations'], 'target_exploit_pct': cfg['target']})
    while True:
        s = ask('/api/status')
        if s['error']:
            raise Refused(s['error'])
        if s['state'] == 'done':
            return s
        if os.path.exists(stop):
            ask('/api/stop', {})
            return None
        time.sleep(0.5)


def keep(board, weight, st, spot, out, t0):
    """2つのファイルを残す。.json.gz は最後に置くので、これがあれば両方そろっている。"""
    nodes, name = flop_nodes(), f'iroha_{spot}_{board}'
    t1 = time.time()
    ask('/api/save', {'name': name})
    shutil.move(os.path.join(SAVES, name + '.gto'), os.path.join(out, board + '.gto'))
    d = {'board': board, 'weight': weight, 'exploit_pct': st['exploit_pct'], 'iterations': st['iteration'], 'gpu': st['gpu'],
         'solve_seconds': round(st['elapsed_secs'], 1), 'seconds': round(time.time() - t0, 1), 'nodes': nodes}
    to = os.path.join(out, board + '.json.gz')
    rf.write(to, gzip.compress(json.dumps(d, separators=(',', ':')).encode(), 6))
    return d, round(t1 - t0 - st['elapsed_secs']), round(time.time() - t1)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('spot'); a.add_argument('--hours', type=float); a.add_argument('--limit', type=int)
    a.add_argument('--flops', type=int, default=184); a.add_argument('--boards'); a.add_argument('--status', action='store_true')
    a = a.parse_args()
    cfg, flops = rf.build(a.spot), rf.canonical_flops()
    weights, out = dict(flops), os.path.join(rf.DATA, a.spot + '_hands')
    os.makedirs(out, exist_ok=True)
    man, text = os.path.join(out, 'manifest.json'), json.dumps(cfg, ensure_ascii=False, indent=1, sort_keys=True)
    if os.path.exists(man) and open(man, encoding='utf-8').read() != text:
        sys.exit(f'保存済みの結果と条件が違う。混ざるので止める。条件を戻すか、{out} を別の名前にしてから動かす。')
    order = [rf.canonical(b) for b in a.boards.split(',')] if a.boards else rf.solve_order(flops)[:len(rf.subset(flops, a.flops))]
    done = lambda b: os.path.exists(os.path.join(out, b + '.json.gz')) and os.path.exists(os.path.join(out, b + '.gto'))
    if a.status:
        rows = [json.load(gzip.open(os.path.join(out, b + '.json.gz'))) for b in order if done(b)]
        sec = sum(r['seconds'] for r in rows) / len(rows) if rows else 0
        print(f'{len(rows)}/{len(order)} フロップ、1フロップ平均 {sec:.0f} 秒、残り約 {sec * (len(order) - len(rows)) / 3600:.1f} 時間')
        print('精度の目標に届かなかったフロップ:', [r['board'] for r in rows if r['exploit_pct'] > cfg['target']] or 'なし')
        print('まだのフロップ:', len(order) - len(rows), '枚。ディスクの使用', round(sum(e.stat().st_size for e in os.scandir(out)) / 2 ** 30, 1), 'GB')
        return
    lock = open(os.path.join(out, 'lock'), 'a+')
    try:
        import msvcrt; lock.seek(0); msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except ImportError:
        pass
    except OSError:
        sys.exit('同じ場面を、別の solve_hands.py が解いている。')
    v = ask('/api/version')['version']
    if v != cfg['gtopen']:
        sys.exit(f"GTOpen の版が {v}。固定した版は {cfg['gtopen']}。")
    if ask('/api/share')['on']:
        sys.exit('GTOpen の SHARE SOLVES がオンになっている。結果が外へ送られるので、オフにしてから動かす。')
    if ask('/api/status')['state'] not in ('idle', 'done', 'stopped', 'ready', 'built') or ask('/api/reports/status')['running']:
        sys.exit('GTOpen で別の計算が動いている。終わってから動かす。')
    rf.write(man, text.encode('utf-8'))
    stop, start, n, failed, row = os.path.join(out, 'STOP'), time.time(), 0, [], 0   # row = 続けて断られた枚数
    try:
        for b in [b for b in order if not done(b)]:
            if os.path.exists(stop) or (a.limit is not None and n >= a.limit) or (a.hours and time.time() - start > a.hours * 3600):
                print('決めた所まで進んだので止まる。', flush=True); break
            if shutil.disk_usage(out).free < 20 * 2 ** 30:
                print('ディスクの空きが20GBを切ったので止まる。', flush=True); break
            for again in (False, True):
                try:
                    t0 = time.time(); st = solve(b, cfg, stop)
                    if st:
                        d, tn, ts = keep(b, weights[b], st, a.spot, out, t0); n += 1; row = 0
                        print(time.strftime('%H:%M:%S'), b, f"全部で{d['seconds']:.0f}秒（解く{d['solve_seconds']:.0f}、取り出す{tn}、保存{ts}）反復{d['iterations']} 精度{d['exploit_pct']:.3f}%",
                              '' if d['gpu'] else 'CPUで解いた', f'ここまで {sum(map(done, order))}/{len(order)}', flush=True)
                    break
                except Refused as e:
                    print(time.strftime('%H:%M:%S'), b, '断られた:', e, flush=True)
                    if again:
                        failed.append(b); row += 1
                    else:
                        time.sleep(20)   # 前のフロップのメモリが空くのを待って、1回だけやり直す
            if row >= 3:
                print('3枚続けて断られたので止まる。', flush=True); break
    except KeyboardInterrupt:
        ask('/api/stop', {}); print('止めた。', flush=True)
    if os.path.exists(stop):
        os.remove(stop)
    print('終わり。まだのフロップ:', sum(not done(b) for b in order), '枚。断られたフロップ:', failed or 'なし', flush=True)


if __name__ == '__main__':
    main()
