"""本文の「〇〇を見る」などの、節への飛び先がすべて見つかるか確かめる。
使い方: run.sh から呼ぶ（dist を 127.0.0.1:8765 で配信している前提）。出力「確かめた数 見つからない数」。"""
import os
from playwright.sync_api import sync_playwright
U=os.environ.get('IROHA_URL','http://127.0.0.1:8765/index.html')
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':390,'height':740})
    pg.goto(U)
    pg.evaluate("localStorage.setItem('mtt-textbook-v1', JSON.stringify({tips:{home:1,page:1,quiz:1,review:1,ranges:1},lv:{base:5,cur:5},set:{snd:false},idv:2}))")
    pg.reload(); pg.wait_for_timeout(500)
    secs=pg.evaluate("(()=>{const o={};for(const [pid,l] of Object.entries(DATA.quiz)){const s=[...new Set(l.map(q=>q.sec).filter(Boolean))];if(s.length)o[pid]=s;}return o})()")
    bad=[];n=0
    for pid,ss in secs.items():
        sl=pid.replace('付録','ap').replace('実例','ex')
        if pid.startswith('r'):
            pg.evaluate("localStorage.setItem('mtt-textbook-v1', JSON.stringify({tips:{home:1,page:1,quiz:1,review:1,ranges:1},lv:{base:1,cur:1,v:3},set:{snd:false},idv:2}))"); pg.reload(); pg.wait_for_timeout(400)
        elif pid.startswith('n'):
            pg.evaluate("localStorage.setItem('mtt-textbook-v1', JSON.stringify({tips:{home:1,page:1,quiz:1,review:1,ranges:1},lv:{base:1,cur:1},set:{snd:false},idv:2}))"); pg.reload(); pg.wait_for_timeout(400)
        pg.evaluate(f"location.hash='#p-{sl}'"); pg.wait_for_timeout(300)
        for s_ in ss:
            n+=1
            ok=pg.evaluate("""lab=>{const $$=(q)=>[...document.querySelectorAll(q)];const norm=t=>t.replace(/[\\u200b\\s]/g,'').replace(/[：:]$/,'');
 let h=document.querySelector(`#rdt [data-sec-head="${CSS.escape(lab)}"]`);
 if(!h) h=$$('#rdt .leaf strong, #rdt .leaf b').find(e=>norm(e.textContent)===norm(lab));
 if(!h&&lab==='詳しく見る') h=$$('#rdt [data-sec-head]').find(e=>/詳しく見る/.test(e.dataset.secHead))||$$('#rdt .leaf').find(e=>/詳しく見る/.test(e.textContent.slice(0,40)));
 return !!h}""", s_)
            if not ok: bad.append((pid,s_))
    print(n,len(bad)); print(bad[:40])
    b.close()
