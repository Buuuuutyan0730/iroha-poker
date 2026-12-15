# 使い方: python3 tools/trybuild.py N   … book.md の第N部を research/sample_partN.md に差し替えて試しにビルドする
import sys, re, shutil, subprocess, os
n = sys.argv[1]
W = '/home/claude/web'; T = '/tmp/webtest'
if os.path.exists(T): shutil.rmtree(T)
shutil.copytree(W, T, ignore=shutil.ignore_patterns('research', 'dist'))
os.makedirs(T + '/dist')
b = open(W + '/book.md').read()
s = open(f'{W}/research/sample_part{n}.md').read().rstrip('\n') + '\n\n'
i = b.index(f'## 第{n}部')
m = re.search(r'^## 第\d部|^## 付録', b[i + 5:], re.M)
j = i + 5 + m.start() if m else len(b)
open(T + '/book.md', 'w').write(b[:i] + s + b[j:])
src = open(T + '/build.py').read().replace('/home/claude/web', T)
open(T + '/build.py', 'w').write(src)
r = subprocess.run(['python3', 'build.py'], cwd=T, capture_output=True, text=True)
print(r.stdout[-2000:], r.stderr[-3000:])
