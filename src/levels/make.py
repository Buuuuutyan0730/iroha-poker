# -*- coding: utf-8 -*-
"""印（tags_part1.json ＋ tags_rest.json）から、段階ごとの原稿を作る。
python3 levels/make.py        → levels/out/段階別/<段階>/<部>.md と、問題の段階表
規則：
- ページは印の lv から表示（S=1 A=2 B=3 C=4。第8部とコラムは4。c1だけ1）
- 「▶ 詳しく見る」とその中の小見出しは熟練（5）だけ
- 「（実戦調整）」を含む段落は上級（4）から
- 入門（1）は書き直し版（nyumon_partN.md）を使うので、ここでは2〜4を作る
"""
import json, re, sys, os

NAMES = {1: '入門', 2: '初級', 3: '中級', 4: '上級', 5: '熟練'}
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MD = open(os.path.join(ROOT, 'book.md')).read()


def tags_all():
    t = json.load(open(os.path.join(HERE, 'tags_part1.json')))
    t.update(json.load(open(os.path.join(HERE, 'tags_rest.json'))))
    return t


def parts():
    """[(部の見出し, 部の先頭文, [(pid, chunk)])]。コラムは本全体で通し番号"""
    res, col = [], 0
    for p in re.split(r'(?m)^(?=## )', MD)[1:]:
        head, *rest = re.split(r'(?m)^(?=### )', p)
        pages = []
        for chunk in rest:
            title = chunk.split('\n', 1)[0][4:]
            m = re.match(r'(\d+-\d+|実例\d+|付録\d)', title)
            if m:
                pid = m.group(1)
            elif title.startswith('コラム'):
                col += 1
                pid = f'c{col}'
            elif 'のまとめ' in title:
                pid = 'm'
            else:
                pid = title
            pages.append((pid, chunk))
        res.append((head.split('\n', 1)[0][3:], head, pages))
    return res


def split_sections(body):
    parts_ = re.split(r'(?m)^(?=\*\*[^*\n]+\*\*\s*$)', body)
    pre, secs, detail = parts_[0], [], False
    for p in parts_[1:]:
        h = re.match(r'\*\*([^*\n]+)\*\*', p).group(1)
        if h.startswith('主軸｜'):
            pre += p
            continue
        if h.startswith('▶ 詳しく見る'):
            detail = True
        if h == '確認問題':
            detail = False
        secs.append((h, p, detail))
    return pre, secs


def filt_blocks(text, rules, L):
    out = []
    for b in text.split('\n\n'):
        s = b.strip()
        if any(s.startswith(k) and v > L for k, v in rules.items()):
            continue
        if '（実戦調整）' in s and L < 4 and not s.startswith('|') and not s.startswith('**▶'):
            sents = re.split(r'(?<=。)', b)
            b = ''.join(x for x in sents if '実戦調整' not in x)
            if not b.strip():
                continue
        out.append(b)
    return '\n\n'.join(out)


def filt_check(text, qrules, L):
    out, skip = [], False
    for ln in text.split('\n'):
        m = re.match(r'^([QA])(\d+)\.', ln)
        if m:
            if m.group(1) == 'Q':
                n = m.group(2)
                ans = re.search(rf'(?m)^A{n}\.(.*)$', text)
                adj = 4 if ans and '実戦調整' in ans.group(1) else 0
            skip = max(qrules.get('Q' + m.group(2), 0), adj) > L
        elif ln.startswith('*答え*') or ln.startswith('**確認問題'):
            skip = False
        if not skip:
            out.append(ln)
    t = re.sub(r'\n{3,}', '\n\n', '\n'.join(out))
    nums = re.findall(r'(?m)^Q(\d+)\.', t)
    for k, old in enumerate(nums, 1):
        t = re.sub(rf'(?m)^([QA]){old}\.', rf'\g<1>#{k}.', t)
    t = re.sub(r'(?m)^([QA])#', r'\1', t)
    return t if re.search(r'(?m)^Q\d', t) else ''


def build_part(head, pages, L, tags, visible):
    out = [filt_blocks(head, tags.get('_head', {}), L).rstrip() + '\n']
    for pid, chunk in pages:
        if pid == 'm':
            keep = []
            for ln in chunk.split('\n'):
                m = re.match(r'- \*\*(\d+-\d+|実例\d+|付録\d)\*\*', ln)
                if m and m.group(1) not in visible:
                    continue
                if ln.startswith('- **コラム') and not any(v.startswith('c') for v in visible):
                    continue
                keep.append(ln)
            out.append('\n'.join(keep))
            continue
        if pid not in visible:
            continue
        t = tags.get(pid, {})
        title, body = chunk.split('\n', 1)
        pre, secs = split_sections(body)

        def rel(m):
            items = [x for x in m.group(1).split('、')
                     if not re.fullmatch(r'\d+-\d+|実例\d+|付録\d', x) or x in visible]
            return '関連：' + '、'.join(items)
        pre = re.sub(r'関連：([^\n]+)', rel, pre)
        res = [title + '\n' + pre.rstrip()]
        for h, s, detail in secs:
            st = t.get('sec', {}).get(h, {})
            if h == '確認問題':
                s = filt_check(s, t.get('q', {}), L)
                if s:
                    res.append(s.rstrip())
                continue
            if detail and L < 5:
                continue
            if st.get('lv', 0) > L:
                continue
            blk = filt_blocks(s, st.get('p', {}), L)
            if L < 5:
                for a, b in t.get('r', {}).items():
                    blk = blk.replace(a, b)
            res.append(blk.rstrip())
        out.append('\n\n'.join(res) + '\n')
    return '\n'.join(out)


def detail_labels(chunk):
    """詳しく見るの中の「**名前**：」と、詳しく見る以降の小見出し"""
    k = chunk.find('**▶ 詳しく見る**')
    if k < 0:
        return set()
    e = chunk.find('**確認問題**', k)
    seg = chunk[k: e if e > 0 else len(chunk)]
    return set(re.findall(r'\*\*([^*\n]+)\*\*', seg))


def quiz_levels(tags):
    sys.path.insert(0, ROOT)
    ns = {}
    exec(compile(open(os.path.join(ROOT, 'quiz.py')).read(), 'quiz.py', 'exec'), ns)
    Q = ns['QUIZ']
    chunks = {pid: c for _, _, pg in parts() for pid, c in pg}
    res = {}
    for pid, qs in Q.items():
        t = tags.get(pid)
        if t is None:
            continue
        dl = detail_labels(chunks.get(pid, ''))
        for i, q in enumerate(qs):
            lv = t['lv']
            sec = q.get('sec')
            if sec and sec in dl:
                lv = 5
            elif sec and sec in t.get('sec', {}):
                lv = max(lv, t['sec'][sec].get('lv', lv))
            if '実戦調整' in (q.get('e', '') + ''.join(q.get('c', []))):
                lv = max(lv, 4)
            lv = t.get('quiz', {}).get(str(i), lv)
            res[f'{pid}#{i}'] = lv
    return res


if __name__ == '__main__':
    tags = tags_all()
    allp = parts()
    out = os.path.join(HERE, 'out', '段階別')
    os.makedirs(out, exist_ok=True)
    ql = quiz_levels(tags)
    for L in (2, 3, 4):
        visible = {pid for _, _, pg in allp for pid, _ in pg
                   if pid != 'm' and (pid not in tags or tags[pid]['lv'] <= L)}
        d = os.path.join(out, f'{L}_{NAMES[L]}')
        os.makedirs(d, exist_ok=True)
        total = 0
        whole = []
        for name, head, pages in allp:
            if not any(pid in visible and pid in tags for pid, _ in pages) and not name.startswith('第0部'):
                continue
            md = build_part(head, pages, L, tags, visible)
            whole.append(md)
            total += len(md)
        open(os.path.join(out, f'{L}_{NAMES[L]}_全体.md'), 'w').write('\n'.join(whole))
        npg = sum(1 for _, _, pg in allp for pid, _ in pg if pid in visible and pid in tags)
        nq = sum(1 for v in ql.values() if v <= L)
        print(NAMES[L], 'ページ', npg, '文字数', total, '問題', nq)
    print('熟練', 'ページ', len(tags), '文字数', len(MD), '問題', len(ql))
    json.dump(ql, open(os.path.join(HERE, 'out', 'quiz_levels.json'), 'w'), ensure_ascii=False, indent=0)
