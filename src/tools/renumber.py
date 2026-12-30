# -*- coding: utf-8 -*-
"""ページ番号と部の番号をまとめて付け替える（2026-12-31 の並べ替え。Geminiの構成案）。
本文・原稿・問題・レベル・状況図・レンジのファイルを1回で置き換える。"""
import glob, os, re, json
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = {'1-3': '1-2', '1-6': '1-3', '1-5': '2-3', '1-9': '2-4', '2-3': '2-5', '2-5': '2-6', '2-4': '2-7',
     '6-0': '4-0', '1-4': '4-1', '1-2': '4-2', '1-7': '4-3', '5-1': '4-4', '5-3': '4-5', '5-2': '4-6', '1-8': '4-7',
     '6-1': '5-1', '6-2': '5-2', '6-19': '5-3', '6-20': '5-4', '6-16': '5-18', '6-17': '5-19', '6-21': '5-20', '6-18': '5-21',
     '7-1': '6-1', '7-2': '6-2', '7-7': '6-3', '7-3': '6-4', '7-4': '6-5', '7-5': '6-6', '7-6': '6-7', '7-9': '6-8', '7-8': '6-9',
     '8-3': '8-2', '8-2': '8-3', '9-2': '10-1', '9-3': '10-2', '9-1': '10-3'}
for k in range(3, 16): P[f'6-{k}'] = f'5-{k + 2}'
for k in range(0, 8): P[f'4-{k}'] = f'7-{k}'
for k in range(1, 12): P[f'10-{k}'] = f'9-{k}'
PART = {'4': '7', '5': '4', '6': '5', '7': '6', '9': '10', '10': '9'}
PID = re.compile(r'(?<![\d.\-\w])(\d{1,2}-\d{1,2})(?![\d\-.]|\.\d)')
PRT = re.compile(r'第(\d{1,2})部')
FILES = (['book.md', 'scenes.py', 'ranges.py', 'heading_rename.py', 'build.py'] + glob.glob('quiz*.py') + glob.glob('quiz_rw/*.py')
         + glob.glob('plan/pages/*.md') + ['levels/' + f for f in ('diag_pool.json', 'intros.json', 'junbi.md', 'nyumon_v2_quiz.json', 'rules_quiz.json',
         'tags_part1.json', 'tags_rest.json', 'yokosawa_range.json', 'maxims.json', 'nyumon_v2.md', 'term_means.json', 'term_names.json', 'terms_basic.json')]
         + glob.glob('levels/*.py'))
n = 0
for f in FILES:
    s = open(f, encoding='utf-8').read(); o = s
    s = PID.sub(lambda m: P.get(m.group(1), m.group(1)), s)
    if not f.endswith('.py') or f.startswith('quiz') or f in ('scenes.py',):
        s = PRT.sub(lambda m: '第' + PART.get(m.group(1), m.group(1)) + '部', s)
    # コラム c1（ブラフか本物か）と c2（深さで何が変わるか）を入れ替える
    s = re.sub(r'(["\'])c([12])\1', lambda m: m.group(1) + 'c' + ('2' if m.group(2) == '1' else '1') + m.group(1), s)
    if s != o:
        open(f, 'w', encoding='utf-8').write(s); n += 1
# ファイル名の付け替え（いったん仮の名前にしてから）
moves = []
for d, pre in (('plan/pages', ''), ('quiz_rw', 'p_')):
    for f in glob.glob(f'{d}/{pre}*'):
        b = os.path.basename(f)[len(pre):].rsplit('.', 1)
        new = P.get(b[0], {'c1': 'c2', 'c2': 'c1'}.get(b[0], b[0]))
        if new != b[0]:
            moves.append((f, f'{d}/{pre}{new}.{b[1]}'))
for a, b in moves: os.rename(a, a + '.tmp')
for a, b in moves: os.rename(a + '.tmp', b)
print('files', n, 'renamed', len(moves))
