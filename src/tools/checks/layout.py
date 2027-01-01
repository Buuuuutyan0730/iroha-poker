"""全ページの、はみ出し・重なり・小さすぎる押す場所を探す。
使い方: python3 layout.py 390x740 出力.json [ページ番号...]
ページ番号を省くと、全部の部のページを確かめる（DATA.parts から集める）。"""
import os, sys, json
from playwright.sync_api import sync_playwright
U=os.environ.get('IROHA_URL','http://127.0.0.1:8765/index.html')
JS=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'audit.js'),encoding='utf-8').read()
vw,vh=map(int,sys.argv[1].split('x')); outp=sys.argv[2]; ids=sys.argv[3:]
res={}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':vw,'height':vh})
    pg.goto(U); pg.wait_for_timeout(300)
    pg.evaluate("localStorage.setItem('mtt-textbook-v1', JSON.stringify({tips:{home:1,page:1,quiz:1,review:1,ranges:1,terms:1,settings:1},lv:{base:5,cur:5},set:{snd:false},idv:2}))")
    pg.reload(); pg.wait_for_timeout(400)
    def nostyle(): pg.add_style_tag(content='.rd-track{transition:none!important}*{animation:none!important}')
    nostyle()
    if not ids:
        ids=pg.evaluate("DATA.parts.flatMap(p=>p.pages)")
    def run(tag):
        pg.wait_for_timeout(120); r=pg.evaluate(JS)
        r=[x for x in r if not (x[0]=='押す場所が小さい' and ('.term' in x[1] or 'xref' in x[1] or '.rc' in x[1]))]
        if r: res[tag]=r
    for pid in ids:
        pg.evaluate(f"location.hash='#p-{pid}'"); pg.wait_for_timeout(350)
        n=pg.evaluate("document.querySelectorAll('.rd-track .leaf').length")
        for k in range(n):
            run(f'{pid}-{k}')
            for st in ['pre','flop','turn','river']:
                bts=[x for x in pg.query_selector_all(f'.rd-track .scene .seg [data-st={st}]:not([disabled])') if (bb:=x.bounding_box()) and 0<=bb['x']<vw]
                if bts: bts[0].click(); run(f'{pid}-{k}-{st}')
            rb=[x for x in pg.query_selector_all('.rd-track [data-range]') if (bb:=x.bounding_box()) and 0<=bb['x']<vw]
            if rb:
                rb[0].click(); run(f'{pid}-{k}-r0')
                for i in range(1,len(pg.query_selector_all('.rtabs [data-k]'))):
                    pg.query_selector_all('.rtabs [data-k]')[i].click(); run(f'{pid}-{k}-r{i}')
                pg.evaluate("document.querySelectorAll('.sheet-bg').forEach(b=>b.remove())")
            pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(150)
        json.dump(res,open(outp,'w'),ensure_ascii=False)
    b.close()
print('done',len(res))
