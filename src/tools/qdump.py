import sys,re
part=sys.argv[1]
src=open('build.py').read()
code=src.split("assert not q['sec']")[0]
code=code.rsplit('\nfor ',1)[0]
sys.argv=['x']; ns={}
exec(compile(code,'b','exec'),ns)
QUIZ=ns['QUIZ']
t=open('book.md').read()
p=t[t.index(f'## 第{part}部'):]
p=p[:p.index('\n## ',5)]
for b in re.split(r'\n(?=### )',p)[1:]:
    head=b.split('\n')[0][4:].split(' ')[0]
    labs=[m.group(1) for m in re.finditer(r'^\*\*([^*]+)\*\*(?:：|$)',b,re.M)]
    print('##',head,'|',' / '.join(l for l in labs if not l.startswith('主軸') and l not in('確認問題','▶ 詳しく見る')))
for pid in sorted([k for k in QUIZ if k.startswith(part+'-')],key=lambda k:int(k.split('-')[1])):
    for i,q in enumerate(QUIZ[pid]):
        print(f"[{pid} {i}] sec={q.get('sec')} | {q['q']}\n  正:{q['c'][0]}\n  解:{q['e']}")
