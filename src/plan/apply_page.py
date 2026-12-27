# -*- coding: utf-8 -*-
"""plan/pages/<pid>.md を本に入れる。
書式：
@intro       導入文（見出しなし）。1行が1段落。
@body        「### pid 題｜重要度X」から始まるページ全体の原稿。
@tags        レベルのタグ（JSON）。
@quiz        Q(...) の並び（1行目は書かない。ページ番号は自動）。
"""
import json, re, sys, os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pid = sys.argv[1]
src = open(f'plan/pages/{pid}.md', encoding='utf-8').read()
parts = dict(re.findall(r'^@(\w+)\n(.*?)(?=^@\w+\n|\Z)', src, re.S | re.M))
# 本文
body = parts['body'].strip() + '\n\n'
s = open('book.md', encoding='utf-8').read()
head = parts.get('old', '').strip() or f'### {pid} '
m = re.search(rf'^{re.escape(head)}.*?(?=^### |^## |\Z)', s, re.S | re.M)
assert m, pid
s = s[:m.start()] + body + s[m.end():]
open('book.md', 'w', encoding='utf-8').write(s)
# 導入文
if parts.get('intro', '').strip():
    p = 'levels/intros.json'; d = json.load(open(p, encoding='utf-8'))
    d[pid] = {'text': '\n'.join(l.strip() for l in parts['intro'].strip().split('\n') if l.strip())}
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# タグ
if parts.get('tags', '').strip():
    tg = json.loads(parts['tags'])
    for p in ('levels/tags_part1.json', 'levels/tags_rest.json'):
        d = json.load(open(p, encoding='utf-8'))
        if pid in d or p.endswith('rest.json'):
            d[pid] = tg; json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); break
# クイズ
if parts.get('quiz', '').strip():
    fn = 'quiz_rw/p_' + pid.replace('付録', 'ap').replace('実例', 'ex') + '.py'
    open(fn, 'w', encoding='utf-8').write(f'# {pid}\n' + parts['quiz'].strip() + '\n')
# 見出しの読み替えから、このページの分を消す
p = 'heading_rename.py'; L = open(p, encoding='utf-8').read().split('\n')
L2 = [l for l in L if not re.match(rf"\s*\(\s*'{re.escape(pid)}'\s*,", l)]
open(p, 'w', encoding='utf-8').write('\n'.join(L2))
print('applied', pid, 'removed REN', len(L) - len(L2))
