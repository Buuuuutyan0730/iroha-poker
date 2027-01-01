(() => {
  const vw = innerWidth, vh = innerHeight, out = [];
  const name = e => (e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0,2).join('.') : '') + ' "' + (e.textContent || e.getAttribute('aria-label') || '').trim().replace(/\s+/g,' ').slice(0, 24) + '"');
  const shown = e => { const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return false; for (let p = e; p && p !== document.body; p = p.parentElement) { const cs = getComputedStyle(p); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return false; } return true; };
  const top = document.querySelector('.sheet-bg') || document.querySelector('.coach');
  const root = top || document.body;
  const offLeaf = e => { const l = e.closest('.leaf'); if (!l) return false; const r = l.getBoundingClientRect(); return r.right <= 1 || r.left >= vw - 1; };
  const all = [...root.querySelectorAll('*')].filter(e => !offLeaf(e) && shown(e));
  for (const e of all) {
    const r = e.getBoundingClientRect();
    // 1) はみ出し（祖先の見える範囲の外にはみ出して切れている・画面の外）
    let clip = null;
    for (let p = e.parentElement; p && p !== document.documentElement; p = p.parentElement) {
      const cs = getComputedStyle(p);
      if (/(auto|scroll)/.test(cs.overflowX + cs.overflowY)) { clip = null; break; }
      if (/(hidden|clip)/.test(cs.overflowX + cs.overflowY)) { clip = p; break; }
    }
    const scroller = (() => { for (let p = e.parentElement; p; p = p.parentElement) { const cs = getComputedStyle(p); if (/(auto|scroll)/.test(cs.overflowX)) return p; } return null; })();
    if (!scroller && !e.matches('.rd-track') && (r.right > vw + 1 || r.left < -1)) out.push(['画面の横にはみ出し', name(e), Math.round(r.left), Math.round(r.right)]);
    if (clip && !clip.classList.contains('rd-view') && !clip.classList.contains('tfelt')) {
      const c = clip.getBoundingClientRect();
      if (r.right > c.right + 1.5 || r.left < c.left - 1.5 || r.bottom > c.bottom + 1.5 || r.top < c.top - 1.5) {
        if (e.textContent.trim() || e.matches('button,a,input,img,svg')) out.push(['枠で切れている', name(e), 'in ' + name(clip).slice(0, 40)]);
      }
    }
    // 2) 文字が箱からはみ出す
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
      const rg = document.createRange(); rg.selectNodeContents(e); const tr = rg.getBoundingClientRect();
      if (tr.width && (tr.right > r.right + 2 || tr.left < r.left - 2) && getComputedStyle(e).overflow === 'visible' && getComputedStyle(e).display !== 'inline') out.push(['文字が箱の外', name(e), Math.round(tr.width), Math.round(r.width)]);
    }
  }
  // 3) 押せるものが隠れている・小さすぎる
  const clickables = all.filter(e => e.matches('button,a[href],input,select,[role=tab],[data-x],[data-h],[data-k]'));
  for (const e of clickables) {
    if (e.disabled) continue;
    const r = e.getBoundingClientRect();
    const cx = Math.min(Math.max(r.left + r.width / 2, 1), vw - 2), cy = r.top + r.height / 2;
    if (cy < 0 || cy > vh || r.right < 0 || r.left > vw) continue;
    const hit = document.elementFromPoint(cx, cy);
    if (hit && hit !== e && !e.contains(hit) && !hit.contains(e)) out.push(['押せない（上に何かある）', name(e), 'hit ' + name(hit)]);
    if (!e.matches('.rc') && (r.height < 26 || r.width < 26)) out.push(['押す場所が小さい', name(e), Math.round(r.width) + 'x' + Math.round(r.height)]);
  }
  return out;
})()
