/* Dụng cụ nháp của thí sinh, chỉ lưu trên máy này (localStorage theo số máy và mã học viên), không gửi máy chủ, không chấm:
   tô màu chữ trên đề, ghi chú từng phần, đánh dấu câu còn phân vân. Không lưu được (InPrivate) thì giữ trong bộ nhớ trang. */
'use strict';
const GhiNhap = (() => {
  let ID = '';
  const tam = {};
  const doc = k => { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : (tam[k] ?? null); } catch (e) { return tam[k] ?? null; } };
  const luu = (k, v) => { tam[k] = v; try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* bỏ qua */ } };
  const dat = (may, ma) => { ID = may + '_' + ma; };

  /* ---- đánh dấu câu còn phân vân: k = 0 (lý thuyết) hay 2 (5 câu có phim) ---- */
  const pvKey = () => 'xq_pv_' + ID;
  const pv = (k, id) => !!((doc(pvKey()) || {})[k + ':' + id]);
  const pvDoi = (k, id) => { const d = doc(pvKey()) || {}; if (d[k + ':' + id]) delete d[k + ':' + id]; else d[k + ':' + id] = 1; luu(pvKey(), d); return !!d[k + ':' + id]; };

  /* ---- ghi chú, mỗi phần một ô ---- */
  const gcKey = k => 'xq_gc_' + ID + '_' + k;
  const gc = {doc: k => doc(gcKey(k)) || '', luu: (k, t) => luu(gcKey(k), t)};

  /* ---- tô màu: vùng .vb có data-zk; lưu các đoạn [đầu, cuối) theo vị trí ký tự trong vùng ---- */
  const toKey = () => 'xq_to_' + ID;
  const gop = rs => { rs = rs.map(r => [r[0], r[1]]).sort((a, b) => a[0] - b[0]); const o = []; for (const r of rs) { const l = o[o.length - 1]; if (l && r[0] <= l[1]) l[1] = Math.max(l[1], r[1]); else o.push(r); } return o; };
  function veVung(vb) {
    vb.querySelectorAll('mark.to').forEach(m => m.replaceWith(...m.childNodes)); vb.normalize();
    const rs = (doc(toKey()) || {})[vb.dataset.zk] || []; if (!rs.length) return;
    const w = document.createTreeWalker(vb, NodeFilter.SHOW_TEXT), ns = []; let vt = 0, n;
    while ((n = w.nextNode())) { ns.push([n, vt]); vt += n.nodeValue.length; }
    const doan = [];
    rs.forEach(([a, b]) => ns.forEach(([nd, p]) => { const x = Math.max(a, p) - p, y = Math.min(b, p + nd.nodeValue.length) - p; if (y > x) doan.push([nd, x, y]); }));
    for (let i = doan.length - 1; i >= 0; i--) {   // từ cuối về đầu để tách nút chữ không làm lệch các đoạn trước
      const [nd, x, y] = doan[i], r = document.createRange(), m = document.createElement('mark'); m.className = 'to';
      r.setStart(nd, x); r.setEnd(nd, y); r.surroundContents(m);
    }
  }
  const veTat = goc => (goc || document).querySelectorAll('.vb').forEach(veVung);
  const phanTu = n => n && (n.nodeType === 3 ? n.parentElement : n);
  const vungCua = n => { const e = phanTu(n); return e && e.closest ? e.closest('.vb') : null; };
  const lech = (vb, nut, off) => { const r = document.createRange(); r.selectNodeContents(vb); r.setEnd(nut, off); return r.toString().length; };
  const doanChon = () => {
    const s = getSelection(); if (!s || s.isCollapsed || !s.rangeCount) return null;
    const r = s.getRangeAt(0), vb = vungCua(r.startContainer); if (!vb || vb !== vungCua(r.endContainer)) return null;
    const a = lech(vb, r.startContainer, r.startOffset), b = a + r.toString().length; return b > a ? {vb, a, b, r} : null;
  };
  const luuDoan = (vb, f) => { const d = doc(toKey()) || {}; d[vb.dataset.zk] = gop(f(d[vb.dataset.zk] || [])); if (!d[vb.dataset.zk].length) delete d[vb.dataset.zk]; luu(toKey(), d); veVung(vb); };

  let nut = null, cho = false;
  function capNut() {
    cho = false; const d = doanChon();
    if (!nut) return;
    if (!d) { nut.hidden = true; return; }
    const b = d.r.getBoundingClientRect();
    nut.hidden = false; nut.style.top = Math.max(8, b.top - 56) + 'px'; nut.style.left = Math.max(8, Math.min(innerWidth - 120, b.left)) + 'px';
  }
  function khoiTo() {
    nut = document.createElement('button'); nut.type = 'button'; nut.id = 'to-nut'; nut.className = 'nut vang nho'; nut.hidden = true; nut.textContent = 'Tô màu';
    nut.addEventListener('pointerdown', e => e.preventDefault());   // giữ nguyên vùng đang bôi chọn
    nut.addEventListener('mousedown', e => e.preventDefault());
    nut.addEventListener('click', () => { const d = doanChon(); if (!d) return; luuDoan(d.vb, rs => rs.concat([[d.a, d.b]])); getSelection().removeAllRanges(); nut.hidden = true; });
    document.body.append(nut);
    document.addEventListener('selectionchange', () => { if (!cho) { cho = true; requestAnimationFrame(capNut); } });
    /* bấm vào đoạn đã tô thì bỏ tô; bắt ở giai đoạn bắt sự kiện để không đổi đáp án; kéo bôi chọn xong nhả chuột trên đoạn tô thì không tính */
    document.addEventListener('click', e => {
      const m = e.target.closest && e.target.closest('mark.to'); if (!m || !getSelection().isCollapsed) return;
      const vb = vungCua(m), a = lech(vb, m, 0), b = a + m.textContent.length;
      e.stopPropagation(); luuDoan(vb, rs => rs.filter(r => r[1] <= a || r[0] >= b));
    }, true);
  }
  const khoi = () => { if (!nut) khoiTo(); };
  return {dat, khoi, pv, pvDoi, gc, veTat};
})();
