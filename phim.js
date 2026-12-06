/* Bộ xem phim: phóng to (con lăn, nút), kéo di chuyển, độ sáng, tương phản, đảo màu; chế độ Xem / Đánh dấu / Vẽ vòng.
   Làm bằng <img> với transform và filter của CSS; tọa độ bấm đổi về điểm ảnh gốc qua getBoundingClientRect (đặc tả 8.1). */
'use strict';
const Phim = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const MAU = ['#C0392B', '#2471A3', '#1E8449', '#B7791F', '#7D3C98', '#117A65', '#CA6F1E', '#566573', '#922B21', '#1A5276', '#239B56', '#9C640C', '#6C3483', '#0E6655'];

  function tao(host, o) {
    const {rong, cao, src} = o;
    const cuTren = o.thanhCu !== false;
    host.innerHTML = (cuTren ? `<div class="thanh-cu">
      <button class="nut" data-cu="xem" title="Kéo để di chuyển phim">Xem</button><button class="nut" data-cu="danh_dau" ${o.chiXem ? 'hidden' : ''}>Đánh dấu</button>
      <button class="nut" data-cu="+">＋</button><button class="nut" data-cu="-">－</button><button class="nut" data-cu="0">Về như cũ</button>
      <label>Sáng <input type="range" data-cu="sang" min="40" max="220" value="100"></label>
      <label>Tương phản <input type="range" data-cu="tuong" min="40" max="300" value="100"></label>
      <label><input type="checkbox" data-cu="dao"> Đảo màu</label>${o.themCu || ''}</div>` : '') +
      `<div class="khung-phim"><div class="goi" style="width:${rong}px;height:${cao}px"><img alt="Phim X-quang" draggable="false"><svg viewBox="0 0 ${rong} ${cao}"></svg></div></div>`;
    const kp = host.querySelector('.khung-phim'), goi = kp.querySelector('.goi'), img = goi.querySelector('img'), svg = goi.querySelector('svg');
    img.src = src;
    let s = 1, tx = 0, ty = 0, che = o.cheDo || 'xem', sang = 100, tuong = 100, dao = false, dau = [], vong = [], chonI = -1, tamVong = null, anNhan = new Set();

    const veLai = () => {
      goi.style.transform = `translate(${tx}px,${ty}px) scale(${s})`;
      img.style.filter = `brightness(${sang}%) contrast(${tuong}%) invert(${dao ? 1 : 0})`;
      kp.classList.toggle('danh-dau', che === 'danh_dau');
      kp.classList.toggle('ve-vong', che === 've_vong');
      host.querySelectorAll('[data-cu=xem],[data-cu=danh_dau]').forEach(b => b.classList.toggle('bat', b.dataset.cu === che));
      const k = 1 / s;
      svg.innerHTML = '';
      const them = (ten, thuoc, cha = svg) => { const e = document.createElementNS(NS, ten); for (const x in thuoc) e.setAttribute(x, thuoc[x]); cha.append(e); return e; };
      vong.forEach(v => {
        if (v.an) return;
        them('circle', {cx: v.x, cy: v.y, r: v.r, fill: (v.mau || '#1E8449') + '33', stroke: v.mau || '#1E8449', 'stroke-width': 3 * k, 'stroke-dasharray': v.khongTru ? `${8 * k} ${6 * k}` : ''});
        if (v.nhan) { const t = them('text', {x: v.x, y: v.y - v.r - 6 * k, 'font-size': 16 * k, fill: v.mau || '#1E8449', 'text-anchor': 'middle', 'font-weight': 700, 'paint-order': 'stroke', stroke: '#000', 'stroke-width': 3 * k}); t.textContent = v.nhan; }
      });
      if (tamVong) them('circle', {cx: tamVong.x, cy: tamVong.y, r: Math.max(tamVong.r, 2), fill: 'rgba(255,255,0,.15)', stroke: '#FFE000', 'stroke-width': 3 * k});
      dau.forEach((d, i) => {
        if (anNhan.has(d.nhan)) return;
        const r = (o.nho ? 7 : 13) * k, mau = d.mau || '#C0392B';
        const g = them('g', {});
        if (!o.nho) them('circle', {cx: d.x, cy: d.y, r: r + 3 * k, fill: 'none', stroke: i === chonI ? '#FFE000' : '#fff', 'stroke-width': 2 * k}, g);
        them('circle', {cx: d.x, cy: d.y, r, fill: mau, 'fill-opacity': o.nho ? .75 : 1, stroke: '#fff', 'stroke-width': (o.nho ? 1 : 2) * k}, g);
        if (!o.nho) { const t = them('text', {x: d.x, y: d.y + 5 * k, 'font-size': 14 * k, fill: '#fff', 'text-anchor': 'middle', 'font-weight': 800}, g); t.textContent = d.so ?? (i + 1); }
      });
    };
    const vua = () => { // đặt phim vừa khung
      const w = kp.clientWidth || 600, h = kp.clientHeight || 600;
      s = Math.min(w / rong, h / cao); tx = (w - rong * s) / 2; ty = (h - cao * s) / 2; veLai();
    };
    const zoomTai = (f, cx, cy) => {
      const moi = Math.max(0.1, Math.min(8, s * f)), r = moi / s;
      tx = cx - (cx - tx) * r; ty = cy - (cy - ty) * r; s = moi; veLai();
    };
    const diem = e => { const r = goi.getBoundingClientRect(); return {x: Math.round((e.clientX - r.left) / r.width * rong), y: Math.round((e.clientY - r.top) / r.height * cao)}; };
    kp.addEventListener('wheel', e => { e.preventDefault(); const r = kp.getBoundingClientRect(); zoomTai(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX - r.left, e.clientY - r.top); }, {passive: false});
    /* Chuột: giữ nguyên. Cảm ứng (iPad): hai ngón phóng to và kéo cùng lúc, một ngón kéo phim (ở chế độ Đánh dấu, chạm nhanh vẫn đặt dấu). */
    let keo = null;
    const ngon = new Map(), cam = e => e.pointerType === 'touch' || e.pointerType === 'pen';
    let chum = null;   // thế hai ngón: khoảng cách và trung điểm lúc bắt đầu, cùng tx, ty, s lúc đó
    const haiNgon = () => { const [a, b] = [...ngon.values()], r = kp.getBoundingClientRect(); return {d: Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)), x: (a.x + b.x) / 2 - r.left, y: (a.y + b.y) / 2 - r.top}; };
    kp.addEventListener('pointerdown', e => {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      try { kp.setPointerCapture(e.pointerId); } catch (_) { /* con trỏ giả khi kiểm bằng mã */ }
      ngon.set(e.pointerId, {x: e.clientX, y: e.clientY});
      if (cam(e) && ngon.size === 2) { keo = null; tamVong = null; const h = haiNgon(); chum = {...h, s, tx, ty}; veLai(); return; }
      if (ngon.size > 1) return;
      keo = {x: e.clientX, y: e.clientY, tx, ty, di: false, dau: diem(e)};
      if (che === 've_vong') { tamVong = {x: keo.dau.x, y: keo.dau.y, r: 0}; veLai(); }
    });
    kp.addEventListener('pointermove', e => {
      if (ngon.has(e.pointerId)) ngon.set(e.pointerId, {x: e.clientX, y: e.clientY});
      if (chum && ngon.size >= 2) {
        const h = haiNgon(), moi = Math.max(0.1, Math.min(8, chum.s * h.d / chum.d)), wx = (chum.x - chum.tx) / chum.s, wy = (chum.y - chum.ty) / chum.s;
        s = moi; tx = h.x - wx * moi; ty = h.y - wy * moi; veLai(); return;
      }
      if (!keo) return;
      if (che === 've_vong') { const d = diem(e); tamVong.r = Math.round(Math.hypot(d.x - tamVong.x, d.y - tamVong.y)); veLai(); return; }
      const dx = e.clientX - keo.x, dy = e.clientY - keo.y;
      if (Math.abs(dx) + Math.abs(dy) > 4) keo.di = true;
      if (keo.di && (che === 'xem' || cam(e))) { tx = keo.tx + dx; ty = keo.ty + dy; veLai(); }
    });
    const ngonLen = e => {   // nhấc ngón: hết thế hai ngón thì ngón còn lại tiếp tục kéo phim, không đặt dấu nhầm
      ngon.delete(e.pointerId);
      if (chum && ngon.size < 2) { chum = null; keo = null; const [c] = [...ngon.values()]; if (c && che !== 've_vong') keo = {x: c.x, y: c.y, tx, ty, di: true, dau: null}; return true; }
      return false;
    };
    kp.addEventListener('pointercancel', e => { ngonLen(e); if (!chum) { keo = null; tamVong = null; veLai(); } });
    kp.addEventListener('pointerup', e => {
      if (ngonLen(e)) return;
      if (!keo) return;
      const k = keo; keo = null;
      if (che === 've_vong') { const v = tamVong; tamVong = null; veLai(); if (v && v.r >= 3 && o.onVe) o.onVe(v.x, v.y, v.r); return; }
      if (k.di) return;
      const d = diem(e);
      if (che === 'danh_dau') {
        // bấm trúng dấu có sẵn thì chọn dấu đó; không thì đặt dấu mới
        const bk = 16 / s; let t = -1;
        dau.forEach((x, i) => { if (!anNhan.has(x.nhan) && Math.hypot(x.x - d.x, x.y - d.y) <= bk) t = i; });
        if (t >= 0) { chonI = t; veLai(); o.onChon && o.onChon(t); } else if (o.onDat) o.onDat(d.x, d.y);
      } else if (o.onBam) o.onBam(d.x, d.y);
    });
    host.addEventListener('click', e => {
      const c = e.target.closest('[data-cu]'); if (!c || c.tagName === 'INPUT') return;
      const k = c.dataset.cu;
      if (k === 'xem' || k === 'danh_dau') che = k;
      else if (k === '+') zoomTai(1.3, kp.clientWidth / 2, kp.clientHeight / 2);
      else if (k === '-') zoomTai(1 / 1.3, kp.clientWidth / 2, kp.clientHeight / 2);
      else if (k === '0') { sang = tuong = 100; dao = false; host.querySelectorAll('[data-cu=sang],[data-cu=tuong]').forEach(i => i.value = 100); const d = host.querySelector('[data-cu=dao]'); if (d) d.checked = false; vua(); return; }
      veLai();
    });
    host.addEventListener('input', e => {
      const k = e.target.dataset && e.target.dataset.cu;
      if (k === 'sang') sang = +e.target.value; else if (k === 'tuong') tuong = +e.target.value; else if (k === 'dao') dao = e.target.checked; else return;
      veLai();
    });
    img.onload = vua;
    new ResizeObserver(vua).observe(kp);
    veLai();
    return {
      datDau(ds) { dau = ds; veLai(); }, datVong(ds) { vong = ds; veLai(); }, cheDo(c) { che = c; veLai(); }, chon(i) { chonI = i; veLai(); },
      an(nhan, an) { an ? anNhan.add(nhan) : anNhan.delete(nhan); veLai(); }, vua, veLai, doiAnh(u) { img.src = u; },
    };
  }
  const mauNhan = (ds, ma) => MAU[Math.max(0, ds.findIndex(x => x[0] === ma)) % MAU.length];
  return {tao, MAU, mauNhan};
})();
