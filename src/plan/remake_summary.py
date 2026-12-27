# -*- coding: utf-8 -*-
"""第N部のまとめを、各ページの主軸（このページの要点）から作り直す。使い方: remake_summary.py 1"""
import re, sys, os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
n = sys.argv[1]
s = open('book.md', encoding='utf-8').read()
a = s.index(f'## 第{n}部 '); b = s.find('\n## 第', a + 5); b = len(s) if b < 0 else b
part = s[a:b]
lines = []
for m in re.finditer(r'^### (.+?)\n(.*?)(?=^### |\Z)', part, re.S | re.M):
    head, body = m.group(1), m.group(2)
    if head.startswith(f'第{n}部のまとめ'):
        continue
    ax = re.search(r'^\*\*主軸｜(.+?)\*\*', body, re.M)
    if not ax:
        continue
    pid = head.split(' ')[0] if re.match(r'^[\d実付]', head) else 'コラム'
    lines.append(f'- **{pid}**：{ax.group(1)}')
m = re.search(rf'^### 第{n}部のまとめ\n.*?(?=^### |^## |\Z)', part, re.S | re.M)
new = f'### 第{n}部のまとめ\n\n' + '\n'.join(lines) + '\n\n'
part = part[:m.start()] + new + part[m.end():]
s = s[:a] + part + s[b:]
open('book.md', 'w', encoding='utf-8').write(s)
print('\n'.join(lines))
