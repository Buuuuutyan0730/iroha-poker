# -*- coding: utf-8 -*-
"""いぶの「プリフロップ練習」（GitHub Buuuuutyan0730/pp-df7a625c）のデータから、
9人卓MTTのプリフロップのレンジだけを取り出し、レンジのタブ用の dist/ranges.json を作る。"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'ranges_src', 'preflop_practice.html')
OUT = os.path.join(ROOT, 'dist', 'ranges.json')
h = open(SRC, encoding='utf-8').read()
D, _ = json.JSONDecoder().raw_decode(h.split('const DATA = /*__DATA__*/', 1)[1])
POS = {'UTG1': 'UTG+1', 'UTG2': 'UTG+2'}
ACTS = ['fold', 'call', 'raise', 'allin']
out = {'depths': [], 'spots': {}}
for f in D['formats']:
    if not f['id'].startswith('9max-mtt-') or not f['spots']:
        continue
    d = f['stack_bb']
    out['depths'].append(d)
    for k, sp in f['spots'].items():
        groups = {}
        for fr, hs in sp['hg']:
            v = tuple(round(fr.get(a, 0) * 1000) for a in ACTS)
            groups.setdefault(v, []).extend(hs.split())
        cells = [[list(v), ' '.join(hs)] for v, hs in groups.items()]
        used = [any(v[i] for v in groups) for i in range(4)]
        opts = []
        for o in sp['options']:
            if o['id'] != 'fold' and not used[ACTS.index(o['id'])] and not re.search(r'\d', o['label']):
                continue
            lab = o['label']
            if o['id'] == 'allin' and not re.search(r'\d', lab):
                lab = f'ALL-IN {d}bb'
            opts.append([o['id'], lab])
        story = [[p, s.get('act', ''), s.get('label', ''), s.get('amount', '')] for p, s in sp['story'].items()]
        out['spots'][f'{d}:{k}'] = {
            'k': k, 'd': d, 'kind': sp['kind'], 'hero': sp['hero'], 'vs': sp.get('vs'), 'mid': sp.get('mid'), 'opener': sp.get('opener'),
            'label': re.sub(r'UTG([12])', lambda m: 'UTG+' + m.group(1), sp['label']), 'pot': sp['pot'], 'opts': opts,
            'story': story, 'w': sp.get('weight', 0), 'dull': sp.get('dull', []), 'c': cells}
out['depths'].sort(reverse=True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
js = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
open(OUT, 'w', encoding='utf-8').write(js)
print('depths', out['depths'], 'spots', len(out['spots']), 'bytes', len(js))
