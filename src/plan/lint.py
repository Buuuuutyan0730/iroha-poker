# -*- coding: utf-8 -*-
"""書き方の決まり（.claude/skills/iroha-book/SKILL.md の「文章の決まり」）に反する言い方を探す。
使い方: python3 plan/lint.py 2-1 2-2 …   （引数なしなら plan/pages の全ページ）"""
import glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
RULES = [
    (r'席(?!に着)', '「席」→ポジション名かアーリー／ミドル／レイト'),
    (r'(うしろ|後ろ|前)のポジション|ポジションが(うしろ|後ろ|前)', '前後の言い方→UTGに近い／BTNに近い／名前'),
    (r'大き[いくな]|小さ[いくな]|大きめ|小さめ', '大きい・小さい→数字か上回る・下回る'),
    (r'少な[いく]|少し', '少ない・少し→乏しい・限られる・わずか'),
    (r'多[いく]', '多い・多く→厚く・大半・目立つ'),
    (r'大幅|だいたい', 'あいまいな言い方'),
    (r'降り', '降りる→フォールド'),
    (r'何回に何回|\d+回に\d+回', '回数→%'),
    (r'ただで|値段|重さ|！', 'たとえ・感嘆符'),
    (r'損(?!益)|得を(する|し)|得にな|得する|得だ|の得|が得', '損・得→-◯bb・+EVなど'),
]
ids = sys.argv[1:] or [os.path.basename(f)[:-3] for f in sorted(glob.glob(os.path.join(HERE, 'pages', '*.md')))]
total = 0
for pid in ids:
    f = os.path.join(HERE, 'pages', pid + '.md')
    if not os.path.exists(f):
        continue
    for n, line in enumerate(open(f, encoding='utf-8'), 1):
        if line.startswith('@old'):
            continue
        for pat, msg in RULES:
            for m in re.finditer(pat, line):
                total += 1
                print(f'{pid}:{n}: {msg}｜…{line[max(0, m.start()-12):m.end()+8].strip()}…')
import json
_d = json.load(open(os.path.join(HERE, '..', 'levels', 'intros.json'), encoding='utf-8'))
for pid in ids:
    t = _d.get(pid)
    t = t.get('text', '') if isinstance(t, dict) else (t or '')
    for pat, msg in RULES:
        for m in re.finditer(pat, t):
            total += 1
            print(f'{pid}:導入: {msg}｜…{t[max(0, m.start()-12):m.end()+8].strip()}…')
print('lint', total)
