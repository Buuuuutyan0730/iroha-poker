# GTO Wizardから取り出したレンジ（rng/raw.txt）を、アプリで描ける形にする。
# raw.txt の1行：key|アクション一覧 ## セルの色 ## 169マスの符号
#   マスの符号：色の文字＋そこまでの幅(%)…最後の色だけ幅なし（残り全部）。z は範囲外。
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
POSJ = {'UTG': 'UTG', 'UTG1': 'UTG+1', 'MP': 'MP', 'LJ': 'LJ', 'HJ': 'HJ', 'CO': 'CO', 'BTN': 'BTN', 'SB': 'SB'}
SUIT = {'s': '♠', 'h': '♥', 'd': '♦', 'c': '♣'}


def bd(s):
    return ''.join(s[i] + SUIT[s[i + 1]] for i in range(0, len(s), 2))


SRP = 'BTN 2bb → BBコール → BBチェック'
META = {
    # key: (タイトル, 深さ, 補足)
    'rfi-UTG': ('UTGのオープン', 32, None),
    'rfi-UTG1': ('UTG+1のオープン', 32, None),
    'rfi-MP': ('MPのオープン', 32, None),
    'rfi-LJ': ('LJのオープン', 32, None),
    'rfi-HJ': ('HJのオープン', 32, None),
    'rfi-CO': ('COのオープン', 32, None),
    'rfi-BTN': ('BTNのオープン', 32, None),
    'rfi-SB': ('SB：全員フォールドで回ってきたとき', 32, 'コール＝リンプ'),
    'bb-UTG': ('BB：UTGの2bbオープンに対して', 32, None),
    'bb-HJ': ('BB：HJの2bbオープンに対して', 32, None),
    'bb-CO': ('BB：COの2bbオープンに対して', 32, None),
    'bb-BTN': ('BB：BTNの2bbオープンに対して', 32, None),
    'bb-SB': ('BB：SBの3bbレイズに対して', 32, None),
    'rfi10-UTG': ('UTGのオープン（10bb）', 10, None),
    'rfi10-BTN': ('BTNのオープン（10bb）', 10, None),
    'rfi10-SB': ('SB：全員フォールド（10bb）', 10, 'コール＝リンプ'),
    'rfi15-BTN': ('BTNのオープン（15bb）', 15, None),
    'bb15-BTN': ('BB：BTNの2bbオープンに対して（15bb）', 15, None),
    'vs25-BTNvCO': ('BTN：COの2bbオープンに対して（25bb）', 25, None),
    'vs60-BTNvHJ': ('BTN：HJの2.1bbオープンに対して（60bb）', 60, None),
    'flop-K72': (f'BTNのCベット：{bd("Kd7c2s")}', 32, SRP),
    'flop-A72': (f'BTNのCベット：{bd("As7c2h")}', 32, SRP),
    'flop-K85': (f'BTNのCベット：{bd("Kh8h5c")}', 32, SRP),
    'flop-987': (f'BTNのCベット：{bd("9c8d7s")}', 32, SRP),
    'flop-654': (f'BTNのCベット：{bd("6s5h4c")}', 32, SRP),
    'flop-KQJ': (f'BTNのCベット：{bd("KsQdJc")}', 32, SRP),
    'flop-KK5': (f'BTNのCベット：{bd("KsKd5c")}', 32, SRP),
    'flop-773': (f'BTNのCベット：{bd("7s7d3c")}', 32, SRP),
    'flop-J72': (f'BTNのCベット：{bd("Jc7d2h")}', 32, SRP),
    'flop-JT8': (f'BTNのCベット：{bd("JhTh8c")}', 32, SRP),
    'flop-J97': (f'BTNのCベット：{bd("Js9d7c")}', 32, SRP),
    'flop-K73m': (f'BTNのCベット：{bd("Ks7s3s")}', 32, SRP),
    'flop-777': (f'BTNのCベット：{bd("7s7d7c")}', 32, SRP),
    'utg-Q73': (f'UTGのCベット：{bd("Qh7s3d")}', 32, 'UTG 2bb → BTNコール → UTGの番'),
    'utg-986': (f'UTGのCベット：{bd("9s8s6d")}', 32, 'UTG 2bb → BTNコール → UTGの番'),
    'cob-Q94': (f'BTN：COの57%ベットに対して（{bd("Qc9d4s")}）', 32, 'CO 2bb → BTNコール → CO 3.8bb。このツリーのレイズはオールインのみ'),
    '3b-K83': (f'3ベットポットのCベット：{bd("Ks8d3c")}', 32, 'CO 2bb → BTN 6bb → COコール → COチェック'),
    '3b-765': (f'3ベットポットのCベット：{bd("7h6h5s")}', 32, 'CO 2bb → BTN 6bb → COコール → COチェック'),
}
POT = {'flop': 5.625, 'utg': 6.625, 'cob': 6.625, '3b': 14.625}


def act_label(raw, key, pct):
    """GTO Wizardの表記を日本語にする。"""
    name = raw
    kind = 'fold'
    m = re.match(r'(Allin|Raise|Bet|Call|Check|Fold)\s*([\d.]*)', raw)
    a, size = m.group(1), m.group(2)
    if a == 'Allin':
        name, kind = 'オールイン', 'allin'
    elif a == 'Raise':
        name, kind = f'レイズ {size}bb', 'raise'
    elif a == 'Bet':
        pot = POT[key.split('-')[0]]
        name, kind = f'ベット {size}bb（{round(float(size) / pot * 100)}%）', 'raise'
    elif a == 'Call':
        name, kind = ('リンプ' if key.startswith(('rfi-SB', 'rfi10-SB')) else 'コール'), 'call'
    elif a == 'Check':
        name, kind = 'チェック', 'call'
    else:
        name, kind = 'フォールド', 'fold'
    return {'name': name, 'kind': kind, 'pct': pct}


def tab_label(key, title):
    m = re.match(r'BB：(\w+)の', title)
    if m:
        return f'BB 対{m.group(1)}' + ('（15bb）' if '15bb' in title else '')
    if key.startswith('rfi'):
        return title.replace('：全員フォールドで回ってきたとき', 'のオープン').replace('：全員フォールド', 'のオープン')
    if key.startswith(('flop', 'utg', '3b')):
        return title.split('：', 1)[1]
    if key == 'cob-Q94':
        return 'BTN 対COのベット'
    if key.startswith('vs'):
        return title.split('（')[0].replace('の2bbオープンに対して', '').replace('の2.1bbオープンに対して', '').replace('：', ' 対')
    return title


def load():
    out = {}
    for line in open(os.path.join(HERE, 'rng', 'raw.txt'), encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        key, rest = line.split('|', 1)
        acts_s, leg_s, enc = rest.split(' ## ')
        acts, colors = [], []
        for a in acts_s.split(' / '):
            m = re.match(r'(.+?) ([\d.]+)% ([0-9a-f]{6})$', a)
            acts.append(act_label(m.group(1), key, float(m.group(2))))
            colors.append(m.group(3))
        leg = leg_s.split()
        cells = []
        for tok in re.findall(r'((?:[a-z]\d+)*[a-z])', enc):
            if tok == 'z':
                cells.append(None)
                continue
            parts = re.findall(r'([a-z])(\d*)', tok)
            share = [0.0] * len(acts)
            prev = 0
            for i, (ch, w) in enumerate(parts):
                cum = 100 if i == len(parts) - 1 else int(w)
                cum = max(cum, prev)
                ai = colors.index(leg['abcdefgh'.index(ch)])
                share[ai] += cum - prev
                prev = cum
            cells.append([round(x) for x in share])
        assert len(cells) == 169, key
        title, depth, note = META[key]
        out[key] = {'title': title, 'tab': tab_label(key, title), 'depth': depth, 'note': note, 'acts': acts, 'cells': cells}
    missing = set(META) - set(out)
    assert not missing, missing
    return out


RANGES = load()

PRE_BTN = ['rfi-BTN', 'bb-BTN']
RFI = ['rfi-UTG', 'rfi-UTG1', 'rfi-MP', 'rfi-LJ', 'rfi-HJ', 'rfi-CO', 'rfi-BTN']
# ページID → 状況図の順に、レンジ表のキー
SCENE_RANGES = {
    '1-1': PRE_BTN + ['flop-K72'], '1-3': PRE_BTN, '1-4': PRE_BTN + ['flop-K72'], '1-5': PRE_BTN + ['flop-K72'],
    '1-8': PRE_BTN + ['flop-K72'], '1-2': PRE_BTN, '1-6': PRE_BTN + ['flop-K72'], '2-3': ['rfi-CO', 'bb-BTN'], '1-7': PRE_BTN + ['flop-K72'], '1-9': PRE_BTN,
    '3-1': ['rfi10-BTN', 'rfi10-UTG', 'rfi10-SB'], '3-2': ['rfi15-BTN', 'bb15-BTN'], '3-3': ['vs25-BTNvCO'],
    '3-4': ['vs60-BTNvHJ'], '3-5': PRE_BTN,
    '2-1': RFI + ['rfi-SB'], '2-2': ['bb-UTG', 'bb-HJ', 'bb-CO', 'bb-BTN', 'bb-SB'], '2-4': ['rfi-SB', 'bb-SB'],
    '5-3': PRE_BTN,
    '6-3': PRE_BTN + ['flop-A72'], '6-4': PRE_BTN + ['flop-K72'], '6-5': PRE_BTN + ['flop-K85'],
    '6-6': PRE_BTN + ['flop-987'], '6-7': PRE_BTN + ['flop-654'], '6-8': PRE_BTN + ['flop-KQJ'],
    '6-9': PRE_BTN + ['flop-KK5'], '6-10': PRE_BTN + ['flop-773'], '6-11': PRE_BTN + ['flop-J72'],
    '6-12': PRE_BTN + ['flop-JT8'], '6-13': PRE_BTN + ['flop-J97'], '6-14': PRE_BTN + ['flop-K73m'],
    '6-15': PRE_BTN + ['flop-777'], '6-16': PRE_BTN, '6-17': ['3b-K83'],
    '6-19': ['rfi-UTG', 'utg-Q73', 'utg-986'], '6-20': ['rfi-CO', 'cob-Q94'], '6-21': ['3b-765', '3b-K83'],
    '7-2': PRE_BTN + ['flop-K72'], '7-3': PRE_BTN + ['flop-K72'], '7-4': PRE_BTN + ['flop-K72'],
    '7-5': PRE_BTN, '7-6': PRE_BTN + ['flop-K72'], '7-7': PRE_BTN + ['flop-K72'],
    '7-8': PRE_BTN + ['flop-K72'], '7-9': PRE_BTN + ['flop-K72'],
}

if __name__ == '__main__':
    R = 'AKQJT98765432'
    for k in ('rfi-BTN', 'bb-BTN', 'flop-987', 'cob-Q94', 'rfi10-BTN'):
        r = RANGES[k]
        print(k, [(a['name'], a['pct']) for a in r['acts']])
        names = [R[i] * 2 if i == j else (R[i] + R[j] + 's' if j > i else R[j] + R[i] + 'o') for i in range(13) for j in range(13)]
        for h in ('AA', 'K7o', 'Q8o', 'J6o', '76s', 'KQo', 'A5s', '99', 'K9o'):
            print('  ', h, r['cells'][names.index(h)])
