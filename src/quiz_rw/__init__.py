# -*- coding: utf-8 -*-
"""書き直したページのクイズ。quiz_rw/p_*.py の1行目に「# ページ番号」を書き、Q(...) を並べる。
そのページのクイズは、ほかのファイルの分を捨てて、ここの分で丸ごと置き換える（quiz.py の最後で呼ぶ）。"""
import glob, os


def apply(QUIZ, Q, S):
    here = os.path.dirname(__file__)
    for f in sorted(glob.glob(os.path.join(here, 'p_*.py'))):
        src = open(f, encoding='utf-8').read()
        pid = src.split('\n', 1)[0].lstrip('# ').strip()
        QUIZ.pop(pid, None)
        exec(compile(src, f, 'exec'), {'Q': Q, 'S': S, '__name__': 'qrw'})
