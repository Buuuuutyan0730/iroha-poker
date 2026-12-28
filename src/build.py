import os
import json, re, html, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from scenes import SCENES
from ranges import RANGES, SCENE_RANGES
LV = os.path.join(HERE, 'levels')
sys.path.insert(0, LV)
import make as LVMK
from nyumon_scenes import NSCENES
TAGS = LVMK.tags_all()
import budoux
_BX = budoux.load_default_japanese_parser()


def bx(h):
    """文節の切れ目でだけ改行するよう、切れ目の印を入れる"""
    if not h or not re.search(r'[ぁ-んァ-ヶ一-龠]', h):
        return h
    out = _BX.translate_html_string(h)
    return re.sub(r'^<span style="word-break: keep-all; overflow-wrap: anywhere;">(.*)</span>$', r'<span class="bx">\1</span>', out, flags=re.S)

QLV = LVMK.quiz_levels(TAGS)

SRC = os.path.join(HERE, 'book.md')
TPL = os.path.join(HERE, 'template.html')
OUT = os.path.join(HERE, 'dist', 'index.html')

md = open(SRC, encoding='utf-8').read()
lines = md.split('\n')

SUIT = {'♠': 's', '♥': 'h', '♦': 'd', '♣': 'c'}


def blocks_of(text_lines):
    out, cur = [], []
    for ln in text_lines:
        if ln.strip() == '':
            if cur:
                out.append(cur); cur = []
        else:
            cur.append(ln)
    if cur:
        out.append(cur)
    return out


# ---------- glossary ----------
glossary = {}
gl_block = md.split('### 0-3 用語集', 1)[1].split('\n## ', 1)[0]
for row in gl_block.split('\n'):
    if row.startswith('|') and not row.startswith('| ---') and '用語' not in row[:6]:
        cells = [c.strip() for c in row.strip('|').split('|')]
        if len(cells) >= 2:
            term, mean = cells[0], cells[1]
            names = []
            for t in re.split('／', term):
                t = re.sub('（.*?）', '', t).strip()
                if t:
                    names.append(t)
            for t in names:
                glossary[t] = {'term': term, 'mean': mean}
for term, mean in json.load(open(LV + '/terms_basic.json', encoding='utf-8')):
    for t in term.split('／'):
        t = re.sub('（.*?）', '', t).strip()
        if t and t not in glossary:
            glossary[t] = {'term': term, 'mean': mean, 'basic': True}
# 用語の説明は、ほかの用語を使わない書き方に差し替える
_TM = json.load(open(LV + '/term_means.json', encoding='utf-8'))
for _v in glossary.values():
    if _v['term'] in _TM:
        _v['mean'] = _TM[_v['term']]
TERMS = sorted(glossary, key=len, reverse=True)
KATA = 'ァ-ヺー'


def _tpat(x):
    pre = f'(?<![{KATA}])' if re.match(f'[{KATA}]', x) else ('(?<![A-Za-z])' if re.match('[A-Za-z]', x) else '')
    post = f'(?![{KATA}])' if re.search(f'[{KATA}]$', x) else ('(?![A-Za-z+])' if re.search('[A-Za-z]$', x) else '')
    return pre + re.escape(x) + post


TERM_RE = re.compile('|'.join(_tpat(x) for x in TERMS))
PID_RE = re.compile(r'(?<![\d.\-])(\d{1,2}-\d{1,2}|実例\d{1,2}|付録\d)(?![\d\-])')


def _xref(m):
    return PID_RE.sub(lambda k: f'<a class="xref" data-ref="{k.group(1)}">{k.group(1)}</a>' if k.group(1) in TAGS else k.group(1), m.group(0))


def inline(text, used=None, xref=True):
    t = html.escape(text, quote=False)
    if used is not None:
        # すべての出現に印をつけ、画面側でその段階で見える最初の1つだけを押せるようにする
        t = TERM_RE.sub(lambda m: f'<tm>{m.group(0)}</tm>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![*\w])\*(?!\s)(.+?)\*(?!\*)', r'<em>\1</em>', t)
    t = re.sub('[♠♥♦♣]', lambda m: f'<span class="su su-{SUIT[m.group(0)]}">{m.group(0)}</span>', t)
    t = t.replace('★', '<span class="star">★</span>')
    if xref:
        t = re.sub(r'（[^（）]*）', _xref, t)
    t = t.replace('\x01', '<span data-lv="4">').replace('\x02', '</span>').replace('\x03', '<span data-lv="5">').replace('\x04', '</span>')
    return t


def mark_line(x, rep=None, adj=True):
    """（実戦調整）を含む文を上級(4)から、置き換え対象を熟練(5)だけに。全部が対象なら行ごと4"""
    for a in (rep or {}):
        if a in x:
            x = x.replace(a, '\x03' + a + '\x04')
    if not adj or '実戦調整' not in x:
        return x, 0
    sents = re.split(r'(?<=。)', x)
    if all('実戦調整' in z or not z.strip() for z in sents):
        return x, 4
    return ''.join('\x01' + z + '\x02' if '実戦調整' in z else z for z in sents), 0


def _lv(n):
    return f' data-lv="{n}"' if n else ''


def block_html(b, used=None, lv=0, rep=None, li_lv=None):
    first = b[0]
    if first.startswith('|'):
        rows = [r for r in b if not re.match(r'^\|\s*-{3}', r)]
        cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
        # 表のセル：評価の言葉は短く（中くらい→中 など）、改行は文節の切れ目だけ
        _SH = {'とても高い': '最高', '高い': '高', '中くらい': '中', 'やや低い': 'やや低', '低い': '低', 'とても低い': '最低',
               'とても広い': '最広', '広い': '広', 'やや狭い': 'やや狭', '狭い': '狭'}
        def _nw(c):
            t = re.sub(r'\*\*|`', '', c.strip())
            return len(t) <= 6 or bool(re.fullmatch(r'[約\d〜~.%％,、bxBX+\-]+', t))
        def cell(c):
            c = _SH.get(c.strip(), c)
            # 短いセルは文節で改行、長い文はふつうに詰めて折り返す（狭い列で行が細切れにならないように）
            return bx(inline(c))
        td = lambda c, tag: f'<{tag} class="nw">' if _nw(_SH.get(c.strip(), c)) else f'<{tag}>'
        h = f'<div class="tw"{_lv(lv)}><table><thead><tr>' + ''.join(f'{td(c, "th")}{bx(inline(c))}</th>' for c in cells[0]) + '</tr></thead><tbody>'
        for r in cells[1:]:
            h += '<tr>' + ''.join(f'{td(c, "td")}{cell(c)}</td>' for c in r) + '</tr>'
        return h + '</tbody></table></div>'
    adj = '（実戦調整）' in '\n'.join(b)
    def items(strip):
        out = []
        for x in b:
            y, l2 = mark_line(strip(x), rep, adj)
            if li_lv:
                l2 = max(l2, li_lv(x))
            out.append(f'<li{_lv(l2)}>{inline(y, used)}</li>')
        return ''.join(out)
    if re.match(r'^\d+\. ', first):
        return f'<ol{_lv(lv)}>' + items(lambda x: re.sub(r"^\d+\. ", "", x)) + '</ol>'
    if first.startswith('- '):
        return f'<ul{_lv(lv)}>' + items(lambda x: x[2:]) + '</ul>'
    if first.startswith('> '):
        return f'<div class="formula"{_lv(lv)}>' + '<br>'.join(inline(x[2:]) for x in b) + '</div>'
    marked = [mark_line(x, rep, adj) for x in b]
    if all(m[1] for m in marked):
        lv = max(lv, 4)
        segs = [inline(m[0], used) for m in marked]
    else:
        segs = [f'<span data-lv="4">{inline(m[0], used)}</span>' if m[1] else inline(m[0], used) for m in marked]
    return f'<p{_lv(lv)}>' + '<br>'.join(segs) + '</p>'


# ---------- split parts / pages ----------
parts, pages, order = [], {}, []
cur_part = None
cur_page = None
col_n = 0
buf = []


def flush_page():
    global cur_page, buf
    if cur_page is not None:
        cur_page['_lines'] = buf
        pages[cur_page['id']] = cur_page
        order.append(cur_page['id'])
        cur_part['pages'].append(cur_page['id'])
    elif cur_part is not None:
        cur_part['_intro'] = buf
    buf = []


for ln in lines:
    if ln.startswith('## '):
        flush_page(); cur_page = None
        head = ln[3:].strip()
        lv = re.search(r'重要度([SABC])', head)
        title = head.split('｜')[0]
        m = re.match(r'第(\d+)部\s*(.*)', title)
        pid = m.group(1) if m else ('ex' if title.startswith('通しの実例') else 'ap')
        cur_part = {'id': pid, 'title': title, 'short': m.group(2) if m else title,
                    'level': lv.group(1) if lv else None, 'pages': []}
        parts.append(cur_part)
        continue
    if ln.startswith('### '):
        flush_page()
        head = ln[4:].strip()
        lv = re.search(r'重要度([SABC])', head)
        segs = [s for s in head.split('｜') if not s.startswith('重要度')]
        m = re.match(r'^(\d+-\d+|付録\d|実例\d+)\s*(.*)', segs[0])
        mm = re.match(r'^第(\d+)部のまとめ$', segs[0])
        if m:
            pid, title = m.group(1), re.sub(r'（重要度[SABC]）', '', m.group(2)).strip()
        elif mm:
            pid, title = f'm{mm.group(1)}', '要点の一覧'
        else:
            col_n += 1
            pid, title = f'c{col_n}', 'コラム：' + (segs[1] if len(segs) > 1 else segs[0])
        level = lv.group(1) if lv else cur_part['level']
        cur_page = {'id': pid, 'title': title, 'level': level, 'part': cur_part['id']}
        continue
    if cur_part is not None:
        buf.append(ln)
flush_page()

# part 4: its intro carries the axis -> make page 4-0
for p in parts:
    intro = p.get('_intro', [])
    if any('**主軸' in x for x in intro):
        pid = f"{p['id']}-0"
        pages[pid] = {'id': pid, 'title': p['short'].split('｜')[0] + 'の考え方', 'level': p['level'],
                      'part': p['id'], '_lines': intro}
        p['pages'].insert(0, pid)
        order.insert(order.index(p['pages'][1]), pid)
        p['_intro'] = []

# ---------- page body parse ----------
SCENE_RE = re.compile(r'^（状況図：(.*)）$')

CALC_RE = re.compile(r'^（図：計算｜(.*)）$')
def calc_html(b):
    """計算の流れ図。1行目「（図：計算｜題）」、続く行は「足す｜名前｜値（｜強調）」「合計｜名前｜値」「割る｜分子｜分母｜答え」「使い方｜文」。"""
    title = CALC_RE.match(b[0].strip()).group(1)
    adds, total, div, use = [], None, None, ''
    steps = {'手順1': 'コールしたあとのポットを足し算で出す', '手順2': '払う額で割る'}
    for ln in b[1:]:
        f = [x.strip() for x in ln.split('｜')]
        if f[0] == '足す':
            adds.append(f)
        elif f[0] == '合計':
            total = f
        elif f[0] == '割る':
            div = f
        elif f[0] == '使い方':
            use = f[1]
        elif f[0] in steps:
            steps[f[0]] = f[1]
    box = lambda f: (f'<div class="c-box{" hi" if len(f) > 3 and f[3] == "強調" else ""}"><span>{inline(f[1], set())}</span><b>{esc_(f[2])}</b></div>')
    h = f'<figure class="calc"><figcaption>{inline(title, set())}</figcaption>'
    h += f'<div class="c-step"><i>1</i>{inline(steps["手順1"], set())}</div><div class="c-add">'
    h += '<span class="c-op">＋</span>'.join(box(f) for f in adds) + '</div>'
    if total:
        h += f'<div class="c-eq"><span class="c-op">＝</span><div class="c-box tot"><span>{inline(total[1], set())}</span><b>{esc_(total[2])}</b></div></div>'
    if div:
        h += f'<div class="c-step"><i>2</i>{inline(steps["手順2"], set())}</div><div class="c-div">{esc_(div[1])} ÷ {esc_(div[2])} ＝ <b>{esc_(div[3])}</b></div>'
    if use:
        h += f'<p class="c-use"><span>使い方</span>{inline(use, set())}</p>'
    return h + '</figure>'
esc_ = lambda x: x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

BAR_RE = re.compile(r'^（図：棒｜(.*)）$')
ORDER_RE = re.compile(r'^（図：順番｜(.*)）$')
def bar_html(b):
    """横棒の図。「ラベル｜値｜表示（｜前の値）」「最大｜値」「使い方｜文」。前の値があれば、薄い棒（前）の上に濃い棒（今）を重ねる。"""
    title = BAR_RE.match(b[0].strip()).group(1)
    rows, mx, use, ref = [], None, '', None
    for ln in b[1:]:
        f = [x.strip() for x in ln.split('｜')]
        if f[0] == '基準':
            ref = (float(f[1]), f[2] if len(f) > 2 else '')
        elif f[0] == '最大':
            mx = float(f[1])
        elif f[0] == '使い方':
            use = f[1]
        else:
            rows.append(f)
    vals = [float(f[1]) for f in rows] + [float(f[3]) for f in rows if len(f) > 3]
    mx = mx or max(vals)
    h = f'<figure class="calc bars"><figcaption>{inline(title, set())}</figcaption><div class="b-rows">'
    for f in rows:
        w = 100 * float(f[1]) / mx
        before = f'<i class="b-was" style="width:{100 * float(f[3]) / mx:.1f}%"></i>' if len(f) > 3 else ''
        refl = f'<i class="b-ref" style="left:{100 * ref[0] / mx:.1f}%"></i>' if ref else ''
        h += (f'<div class="b-row"><span class="b-lab">{inline(f[0], set())}</span><span class="b-track">{before}'
              f'<i class="b-bar" style="width:{w:.1f}%"></i>{refl}</span><span class="b-val">{inline(f[2], set())}</span></div>')
    h += '</div>'
    if ref and ref[1]:
        h += f'<p class="b-reflab"><i></i>{inline(ref[1], set())}</p>'
    if use:
        h += f'<p class="c-use"><span>使い方</span>{inline(use, set())}</p>'
    return h + '</figure>'
def order_html(b):
    """行動の順番の図。「段の名前｜席,席,…｜強調する席,…」。最後の席に「最後」と付ける。"""
    title = ORDER_RE.match(b[0].strip()).group(1)
    h = f'<figure class="calc order"><figcaption>{inline(title, set())}</figcaption>'
    use = ''
    for ln in b[1:]:
        f = [x.strip() for x in ln.split('｜')]
        if f[0] == '使い方':
            use = f[1]; continue
        seats = [x.strip() for x in f[1].split(',')]
        hi = set(x.strip() for x in f[2].split(',')) if len(f) > 2 else set()
        chips = ''.join(f'<span class="o-seat{" hi" if x in hi else ""}"><small>{i + 1}</small>{esc_(x)}</span>' for i, x in enumerate(seats))
        h += f'<div class="o-row"><div class="o-lab">{inline(f[0], set())}</div><div class="o-seats" style="grid-template-columns:repeat({len(seats)},1fr)">{chips}</div></div>'
    if use:
        h += f'<p class="c-use"><span>使い方</span>{inline(use, set())}</p>'
    return h + '</figure>'

def li_lv_for(pid, part_pages):
    if not pid.startswith('m'):
        return None
    col = [x for x in part_pages if x.startswith('c')]
    def f(x):
        m = re.match(r'- \*\*(\d+-\d+|実例\d+|付録\d)\*\*', x)
        if m:
            return TAGS.get(m.group(1), {}).get('lv', 0)
        if x.startswith('- **コラム') and col:
            return TAGS.get(col[0], {}).get('lv', 0)
        return 0
    return f


CHART_RE = re.compile(r'^（ハンドレンジ表[：）]')


def parse_page(pid, pg, lines, t, scenes, nyu=False):
    used = set() if pid != '0-3' else None
    secrules = t.get('sec', {})
    rules = {}
    rep = t.get('r')
    sec = {'label': None, 'html': [], 'lv': 0}
    sections, details, qs, ans = [sec], [], [], []
    related, axis = [], None
    mode = 'body'
    scene_i = 0
    stars = 0
    mind = None
    lil = li_lv_for(pid, parts_of.get(pg['part'], []))
    for b in blocks_of(lines):
        txt = '\n'.join(b)
        stars += txt.count('★')
        one = b[0].strip() if len(b) == 1 else None
        if one and one.startswith('関連：'):
            related = [x.strip() for x in one[3:].split('、')]
            continue
        if one and one.startswith('**主軸｜'):
            axis = bx(inline(one[len('**主軸｜'):-2], set()))
            continue
        if one == '**▶ 詳しく見る**':
            mode = 'details'; continue
        if one == '**確認問題**':
            mode = 'qa'; continue
        if one == '*答え*':
            mode = 'ans'; continue
        if mode == 'qa' and one and re.match(r'^Q\d+\. ', one):
            n = re.match(r'^Q(\d+)', one).group(1)
            qs.append((bx(inline(re.sub(r'^Q\d+\. ', '', one), set())), t.get('q', {}).get('Q' + n, 0))); continue
        if mode == 'ans' and one and re.match(r'^A\d+\. ', one):
            ans.append((inline(re.sub(r'^A\d+\. ', '', one), set()), 4 if '実戦調整' in one else 0)); continue
        if mode == 'details':
            m = re.match(r'^\*\*([^*]+)\*\*：(.*)$', one or '')
            if m:
                details.append({'label': m.group(1), 'html': '<p>' + inline(m.group(2), used) + '</p>'}); continue
        m = re.match(r'^\*\*([^*]+)\*\*$', one or '')
        if m and mode in ('body', 'details'):
            label = m.group(1)
            if mode == 'details':
                details.append({'label': label, 'html': ''})
                continue
            if nyu and label.startswith('意識すること｜'):
                mind = label.split('｜', 1)[1]
                sec = {'label': '意識すること', 'html': [f'<div class="mind">{bx(inline(mind))}</div>'], 'lv': 0}
                sections.append(sec)
                continue
            st = secrules.get(label, {})
            rules = st.get('p', {})
            sec = {'label': label, 'html': [], 'lv': st.get('lv', 0)}
            sections.append(sec)
            continue
        if nyu and one and one.startswith('主軸：'):
            sec['html'].append(f'<p class="axis-s"><span>要点</span>{inline(one[3:], used)}</p>')
            continue
        if one and CHART_RE.match(one):
            sec['html'].append('<div class="ychart" data-chart></div>')
            continue
        if BAR_RE.match(b[0].strip()):
            sec['html'].append(bar_html(b))
            continue
        if ORDER_RE.match(b[0].strip()):
            sec['html'].append(order_html(b))
            continue
        if CALC_RE.match(b[0].strip()):
            sec['html'].append(calc_html(b))
            continue
        sm = SCENE_RE.match(one or '')
        if sm:
            cap = '' if nyu else f'<p class="cap">{inline(sm.group(1))}</p>'
            sec['html'].append(f'<div class="scene" data-scene="{scene_i}"></div>{cap}')
            scene_i += 1
            continue
        if mode == 'details' and details:
            details[-1]['html'] += block_html(b, used, li_lv=lil)
            continue
        blv = max([v for k, v in rules.items() if txt.strip().startswith(k)] or [0])
        sec['html'].append(block_html(b, used, lv=blv, rep=rep, li_lv=lil))
    pg['sections'] = [{'label': x['label'], 'html': ''.join(x['html']), 'lv': x['lv']} for x in sections if x['html'] or x['label']]
    pg['details'] = details
    pg['qa'] = [{'q': q, 'a': ans[i][0] if i < len(ans) else '', 'lv': max(ql, ans[i][1] if i < len(ans) else 0)} for i, (q, ql) in enumerate(qs)]
    pg['related'] = related
    pg['axis'] = axis
    pg['stars'] = stars
    pg['scenes'] = scenes
    if mind:
        pg['mind'] = mind
    if scene_i != len(pg['scenes']):
        print('SCENE COUNT MISMATCH', pid, scene_i, len(pg['scenes']))


parts_of = {p['id']: p['pages'] for p in parts}
for pid, pg in pages.items():
    parse_page(pid, pg, pg.pop('_lines'), TAGS.get(pid, {}),
               [dict(sc, ranges=SCENE_RANGES.get(pid, [])) for sc in SCENES.get(pid, [])])
    if pg['part'] == '0':
        pg['lv'] = 0
    elif pid in TAGS:
        pg['lv'] = TAGS[pid]['lv']
    elif pid.startswith('m'):
        pg['lv'] = 1
for pid, pg in pages.items():
    if 'lv' not in pg:
        pg['lv'] = min([pages[x]['lv'] for x in parts_of[pg['part']] if x in TAGS] or [1])

# ---------- 準備ページ・入門 ----------
def split_simple(path):
    """### 見出しごとに [(見出し, 行)]"""
    out = []
    for ln in open(path, encoding='utf-8').read().split('\n'):
        if ln.startswith('### '):
            out.append([ln[4:].strip(), []])
        elif out:
            out[-1][1].append(ln)
    return out


(jt, jl), = split_simple(LV + '/junbi.md')
pages['j1'] = {'id': 'j1', 'title': jt.replace('準備 ', ''), 'level': None, 'part': '0', 'lv': 0}
parse_page('j1', pages['j1'], jl, {}, [])
parts[0]['pages'].insert(0, 'j1')
order.insert(0, 'j1')

NSRC = {}
npart = {'id': 'n', 'title': '入門', 'short': '入門', 'level': None, 'pages': []}
for k, (head, lns) in enumerate(split_simple(LV + '/nyumon_v2.md'), 1):
    segs = [x for x in head.split('｜') if not x.startswith('重要度')]
    m = re.match(r'^(\d+-\d+)\s*(.*)', segs[0])
    if m:
        src, title = m.group(1), m.group(2)
    elif segs[0] == 'コラム':
        src, title = 'c1', segs[1]
    else:
        src, title = None, '入門のまとめ'
    nid = f'n{k}'
    pages[nid] = {'id': nid, 'title': title, 'level': 'S' if src else None, 'part': 'n', 'lv': 1, 'src': src}
    parse_page(nid, pages[nid], lns, {}, NSCENES.get(src, []), nyu=True)
    npart['pages'].append(nid)
    if src:
        NSRC[src] = nid
parts.insert(1, npart)
order[order.index(parts[0]['pages'][-1]) + 1:order.index(parts[0]['pages'][-1]) + 1] = npart['pages']
# 松：ルールの基本を、3つのコラムに分ける（本文は junbi.md のまま。太字の見出しごとに振り分ける）
_jsec, _cur = {}, None
for _ln in jl:
    _m = re.match(r'^\*\*(.+)\*\*$', _ln.strip())
    if _m:
        _cur = _m.group(1); _jsec[_cur] = [_ln]
    elif _cur:
        _jsec[_cur].append(_ln)
RCOLS = [('ゲームの流れ', ['ゲームの流れ', 'できる行動', 'ブラインドとボタン']),
         ('役の強さ', ['役の強さ', 'ハンドの書き方']),
         ('ポジションとチップと大会', ['ポジションの名前', 'チップの数え方（bb）', '大会（MTT）のしくみ'])]
rpart = {'id': 'r', 'title': 'ルール', 'short': 'ルール', 'level': None, 'pages': []}
for _k, (_t, _secs) in enumerate(RCOLS, 1):
    assert all(x in _jsec for x in _secs), _secs
    rid = f'r{_k}'
    pages[rid] = {'id': rid, 'title': _t, 'level': None, 'part': 'r', 'lv': 0, 'sub': '・'.join(re.sub('（.*?）', '', x) for x in _secs)}
    parse_page(rid, pages[rid], sum((_jsec[x] + [''] for x in _secs), []), {}, [])
    rpart['pages'].append(rid)
assert sum(len(v) for _, v in RCOLS) == len(_jsec), list(_jsec)
parts.insert(1, rpart)
order[order.index(npart['pages'][0]):order.index(npart['pages'][0])] = rpart['pages']
MINDS = {src: {'n': nid, 'text': bx(inline(pages[nid]['mind']))} for src, nid in NSRC.items() if pages[nid].get('mind')}

for p in parts:
    p['intro'] = ''.join(block_html(b) for b in blocks_of(p.pop('_intro', [])))

# study order
# 学ぶ順番：重要度Sを先に、本の並び順で読む。Sの途中に、前提になるページを差し込む
_porder = [p['id'] for p in parts if p['id'] not in ('r', 'n', '0', 'ap')] + ['0', 'ap']
part_rank = {pid_: k for k, pid_ in enumerate(_porder)}
part_rank['n'] = 99
part_rank['r'] = 99
lv_rank = {'S': 0, 'A': 1, 'B': 2, 'C': 3}
study = [pid for pid in sorted(order, key=lambda x: (lv_rank.get(pages[x]['level'], 9),
                                                     part_rank[pages[x]['part']] if pages[x]['level'] == 'S' else 0,
                                                     order.index(x)))
         if pages[pid]['level'] and pages[pid]['part'] != 'n']

from quiz import QUIZ
quiz_out = {}
for qpid, qs in QUIZ.items():
    assert qpid in pages, qpid
    labels = [x['label'] for x in pages[qpid]['sections']] + [x['label'] for x in pages[qpid]['details']] + ['詳しく見る']
    out = []
    for q in qs:
        assert not q['sec'] or q['sec'] in labels, (qpid, q['sec'])
        out.append({'q': bx(inline(q['q'], set())), 'c': [bx(inline(c, set())) for c in q['c']], 'e': bx(inline(q['e'], set())), 's': q['s'], 'sec': q['sec'],
                    'lv': QLV.get(f'{qpid}#{len(out)}', pages[qpid]['lv'])})
    quiz_out[qpid] = out
RQ = json.load(open(LV + '/rules_quiz.json', encoding='utf-8'))
for q in RQ:
    assert q['sec'] in [x['label'] for x in pages[q['src']]['sections']], q
    quiz_out.setdefault(q['src'], []).append({'q': bx(inline(q['q'], set())), 'c': [bx(inline(c, set())) for c in q['c']], 'e': bx(inline(q['e'], set())), 's': None, 'sec': q['sec'], 'lv': 0})
for q in json.load(open(LV + '/nyumon_v2_quiz.json', encoding='utf-8')):
    nid = NSRC['c1' if q['pid'] == 'コラム' else q['pid']]
    assert q['sec'] in [x['label'] for x in pages[nid]['sections']], q
    quiz_out.setdefault(nid, []).append({'q': bx(inline(q['q'], set())), 'c': [bx(inline(c, set())) for c in q['c']], 'e': bx(inline(q['e'], set())), 's': None, 'sec': q['sec'], 'lv': 1})
# 用語集はタブにまとめる：目次と前後の移動からは外す
order = [x for x in order if x != '0-3']
parts[0]['pages'] = [x for x in parts[0]['pages'] if x != '0-3']
def _plain(pg):
    t = ' '.join([pg.get('axis') or ''] + [x['html'] for x in pg['sections']] + [x['html'] for x in pg['details']])
    return re.sub('<[^>]+>', '', t)
_txt = {pid: _plain(pages[pid]) for pid in order}
gl_rows, _seen = [], set()
for t, v in glossary.items():
    if v['term'] in _seen:
        continue
    _seen.add(v['term'])
    names = [re.sub('（.*?）', '', x).strip() for x in v['term'].split('／')]
    hits = [pid for pid in order if any(n and n in pages[pid]['title'] for n in names)]
    if not hits:
        cnt = sorted(((sum(_txt[pid].count(n) for n in names if n), order.index(pid), pid) for pid in order if pid[0] not in '0nj'), key=lambda x: (-x[0], x[1]))
        hits = [c[2] for c in cnt[:2] if c[0] > 0]
    hits = {'ラグ': ['7-1', '6-4'], 'IP／OOP': ['1-3', '2-1']}.get(v['term'], hits)
    if v.get('basic'):
        _j1 = _plain(pages['j1']) if 'j1' in pages else ''
        if any(n and n in _j1 for n in names):
            hits = ['j1'] + [h for h in hits if h != 'j1']
    gl_rows.append({'term': v['term'], 'mean': inline_plain(v['mean']) if 'inline_plain' in globals() else v['mean'], 'refs': hits[:2]})
# 用語：読みと正式名をつけ、五十音順に並べて行ごとに分ける
import unicodedata
TN = json.load(open(LV + '/term_names.json', encoding='utf-8'))
_small = str.maketrans('ぁぃぅぇぉっゃゅょゎ', 'あいうえおつやゆよわ')
def _skey(y):
    y = ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in y)
    y = unicodedata.normalize('NFD', y)
    base = ''.join(c for c in y if c not in '\u3099\u309aー・／（） ').translate(_small)
    return base, y
_ROWS = [('あ', 'あいうえお'), ('か', 'かきくけこ'), ('さ', 'さしすせそ'), ('た', 'たちつてと'), ('な', 'なにぬねの'), ('は', 'はひふへほ'), ('ま', 'まみむめも'), ('や', 'やゆよ'), ('ら', 'らりるれろ'), ('わ', 'わをん')]
_miss = [r['term'] for r in gl_rows if r['term'] not in TN]
if _miss:
    print('読みのない用語:', _miss)
for r in gl_rows:
    y, f = TN.get(r['term'], [r['term'], ''])
    r['yomi'], r['full'] = y, f
    k = _skey(y)
    r['g'] = next((g for g, cs in _ROWS if k[0][:1] in cs), 'あ')
    r['_k'] = k
gl_rows.sort(key=lambda r: r['_k'])
for r in gl_rows:
    del r['_k']
# 前提を先に：1-2（MDF）は1-1の直後、4-0（ハンドの扱い方の考え方）は1-3の直後、2-3（3ベット・4ベット）は4-1の前
PREREQ = [('1-2', 'after', '1-1'), ('4-0', 'after', '1-3'), ('2-3', 'before', '4-1')]
for _p, _w, _ref in PREREQ:
    if _p in study and _ref in study:
        study.remove(_p); study.insert(study.index(_ref) + (_w == 'after'), _p)
path = [pid for pid in parts[0]['pages'] if not pages[pid]['level'] and pid not in ('0-3', 'j1')] + study
YR = json.load(open(LV + '/yokosawa_range.json', encoding='utf-8'))
# 診断：ルール2問（rules_quiz から）と、基本3問（diag_pool の 1）
DIAG = {'r': [{'src': q['src'], 'q': bx(inline(q['q'], set())), 'c': [bx(inline(c, set())) for c in q['c']], 'e': bx(inline(q['e'], set())), 'w': [bx(inline(w, set())) if w else '' for w in q['w']]} for q in RQ]}
for L, arr in [(k, v) for k, v in json.load(open(LV + '/diag_pool.json', encoding='utf-8')).items() if k == '1']:
    DIAG[L] = []
    for x in arr:
        src = NSRC.get(x['src'], x['src']) if L == '1' else x['src']
        assert src in pages, src
        DIAG[L].append({'src': src, 'q': bx(inline(x['q'], set())), 'c': [bx(inline(c, set())) for c in x['c']], 'e': bx(inline(x['e'], set())), 'w': [bx(inline(w, set())) if w else '' for w in x['w']]})
# このページで学ぶこと（それは何か・できるようになること・大切なこと）
_INTRO = json.load(open(LV + '/intros.json', encoding='utf-8'))
for _pid, _it in _INTRO.items():
    assert _pid in pages, _pid
    _ip = lambda t: '</p><p>'.join(bx(inline(x, set())) for x in t.split('\n'))
    if 'text' in _it:
        pages[_pid]['intro'] = {'text': _ip(_it['text'])}
    else:
        pages[_pid]['intro'] = {'wl': _it['wl'], 'what': _ip(_it['what']), 'can': _ip(_it['can']), 'key': _ip(_it['key'])}
data = {'parts': parts, 'pages': pages, 'order': order, 'study': study, 'path': path, 'glossary': glossary, 'glrows': gl_rows, 'quiz': quiz_out,
        'npath': npart['pages'], 'rpath': rpart['pages'], 'maxims': [[c, [[t, en, m, bx(html.escape(t)), bx(html.escape(m))] for t, en, m in items]] for c, items in json.load(open(LV + '/maxims.json', encoding='utf-8'))], 'diag': DIAG, 'minds': MINDS, 'yr': {'rows': YR['rows'], 'legend': YR['_legend'], 'source': YR['_source']},
        'ranges': {k: v for k, v in RANGES.items() if any(k in ks for ks in SCENE_RANGES.values())}}
js = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
tpl = open(TPL, encoding='utf-8').read()
import os
os.makedirs(os.path.dirname(OUT), exist_ok=True)
_html = tpl.replace('/*__DATA__*/null', js)
# レンジ表のデータは、圧縮して本体に入れる（別ファイルを読みに行かなくても表示できるように）
import gzip, base64
_rj = os.path.join(os.path.dirname(OUT), 'ranges.json')
if os.path.exists(_rj):
    _b64 = base64.b64encode(gzip.compress(open(_rj, 'rb').read(), 9, mtime=0)).decode()
    _html = _html.replace('</body>', f'<script type="text/plain" id="rgz">{_b64}</script>\n</body>', 1)
open(OUT, 'w', encoding='utf-8').write(_html)
print('pages', len(pages), 'leveled', len(study), 'terms', len(glossary), 'bytes', len(js))

# 自前のフォント（tools/make_fonts.py で作る）を dist に写す。足りない文字があれば知らせる
import shutil as _sh
_fd = os.path.join(HERE, 'fonts')
if os.path.isdir(_fd):
    _od = os.path.join(os.path.dirname(OUT), 'fonts'); os.makedirs(_od, exist_ok=True)
    for _f in os.listdir(_fd):
        if _f.endswith('.woff2'):
            _sh.copyfile(os.path.join(_fd, _f), os.path.join(_od, _f))
    _have = set(open(os.path.join(_fd, 'chars.txt'), encoding='utf-8').read())
    _need = {c for c in _html if ord(c) >= 0x3000 and not 0xd800 <= ord(c) < 0xe000} - _have
    if _need:
        print('FONT MISSING', len(_need), ''.join(sorted(_need))[:60])
