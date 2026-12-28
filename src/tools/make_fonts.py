# -*- coding: utf-8 -*-
"""本文と見出しのフォントを、サイトで使う文字だけに絞って fonts/ に作る。
使い方: python3 tools/make_fonts.py   （元のTTFは /home/claude/fontsrc に置く）
Google Fontsの分割読み込みだと、文字ごとに別のフォントで表示されることがあるため、1つのファイルにまとめて自前で配る。"""
import glob, os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/home/claude/fontsrc'
FONTS = [('BIZUDPGothic-Regular.ttf', 'biz-400.woff2'), ('BIZUDPGothic-Bold.ttf', 'biz-700.woff2'),
         ('ZenKakuGothicNew-Bold.ttf', 'zen-700.woff2'), ('ZenKakuGothicNew-Black.ttf', 'zen-900.woff2')]

def used_chars():
    chars = set()
    for f in glob.glob(os.path.join(HERE, '**', '*'), recursive=True):
        rel = os.path.relpath(f, HERE)
        if not os.path.isfile(f) or rel.split('.')[-1] not in ('md', 'py', 'json', 'html'):
            continue
        if 'prev' in rel or rel.startswith(('dist', 'research', 'uimock', 'levels/out')):
            continue
        try:
            chars |= set(open(f, encoding='utf-8').read())
        except Exception:
            pass
    # 今後の書き直しで増える文字に備えて、記号・かな・英数字はまとめて入れる
    for a, b in [(0x20, 0x7f), (0xa0, 0x100), (0x2010, 0x2070), (0x2190, 0x2200), (0x2460, 0x2500),
                 (0x25a0, 0x2700), (0x3000, 0x3100), (0xff01, 0xff9f)]:
        chars |= {chr(c) for c in range(a, b)}
    return {c for c in chars if ord(c) >= 0x20 and not 0xd800 <= ord(c) < 0xe000}

def main():
    chars = used_chars()
    txt = ''.join(sorted(chars))
    out = os.path.join(HERE, 'fonts')
    os.makedirs(out, exist_ok=True)
    tf = os.path.join(out, 'chars.txt')
    open(tf, 'w', encoding='utf-8').write(txt)
    for src, dst in FONTS:
        subprocess.run([sys.executable, '-m', 'fontTools.subset', os.path.join(SRC, src),
                        '--text-file=' + tf, '--flavor=woff2', '--layout-features=*',
                        '--output-file=' + os.path.join(out, dst)], check=True)
    print('fonts', len(chars), [os.path.getsize(os.path.join(out, d)) for _, d in FONTS])

if __name__ == '__main__':
    main()
