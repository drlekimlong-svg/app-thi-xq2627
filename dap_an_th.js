/* Giao diện đáp án của trang thực hành (đặc tả 5.3, kế hoạch 0.2 mục 5.3): phim bên trái với vùng đúng và dấu hai lượt,
   bảng ba cột Lượt 1 · Lượt 2 · Đáp án bên phải. KHÔNG có con số điểm nào, không đếm số mục đúng. Mọi trạng thái đều có chữ, không chỉ màu.
   Cần doi_chieu_th.js, phim.js, chung.js, chung.css. Gọi trên một phần tử chủ mới mỗi lần vẽ.
   15/12/2026 (anh Long duyệt mẫu): trên phim mỗi vòng chỉ ghi số dấu hiệu, mỗi dấu hiệu một màu; nút từng dấu hiệu hoặc bấm dòng C2 để chỉ xem vòng
   của dấu đó; vòng không tính mặc định ẩn. Cùng kiểu với sua_phim_th.js. */
'use strict';
const DapAn = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const MAU_LOAI = {trung: '#2ECC71', mien: '#9AA7A4', sai: '#E25D4A'};
  /* mỗi dấu hiệu một màu sáng, tránh đỏ và xanh lá vì hai màu đó đã dùng cho dấu trúng, sai */
  const MAU_DH = ['#5DADE2', '#F5B041', '#C39BD3', '#F7DC6F', '#48C9B0', '#F1948A'];
  /* trạng thái → [lớp màu, chữ]; chữ luôn có, màu chỉ nhấn thêm */
  const NHAN = {
    dung: ['ok', '✓ đúng'], sai: ['xau', '✗ sai'], trong: ['mut', 'bỏ trống'], khong_cham: ['mut', 'không chấm'], gan_dung: ['vang', '◐ gần đúng'],
    trung: ['ok', '✓ trúng'], mien: ['mut', 'không tính'], tim: ['ok', '✓ tìm ra'], chua: ['xau', '✗ chưa tìm ra'],
    nen: ['ok', '✓ nên chọn'], khong_nen: ['xau', '✗ không nên chọn'], khong_tinh: ['mut', 'không tính'],
    can_lam: ['ok', 'cần làm'], chap_nhan: ['vang', 'chấp nhận'], co_hai: ['xau', '✗ có hại'], ngoai_khoa: ['mut', 'ngoài đáp án'], thieu: ['xau', '✗ còn thiếu'],
  };
  const bg = k => `<span class="da-b da-${NHAN[k][0]}">${NHAN[k][1]}</span>`;
  const ten = (ds, ma) => (ds.find(x => x[0] === ma) || [0, ma])[1];
  const CSS = `.da-bang{table-layout:fixed;font-size:15px}.da-bang th:first-child,.da-bang td:first-child{width:25%}.da-bang td{word-break:break-word}
.da-b{display:inline-block;padding:1px 9px;border-radius:999px;border:1.5px solid currentColor;font-weight:700;font-size:14px;white-space:nowrap;margin-left:4px}
.da-ok{color:var(--teal)}.da-xau{color:var(--red-txt)}.da-vang{color:var(--gold)}.da-mut{color:var(--muted)}
.da-bang tr.da-gd td{background:var(--panel2);font-weight:700}.da-giang td{color:var(--muted);font-style:italic}.da-tt{margin:0 0 8px;font-size:15px;color:var(--muted)}
.da-lop[aria-pressed=true]{background:var(--sel);color:var(--selink);border-color:var(--teal)}.da-lop[aria-pressed=false]{opacity:.55;text-decoration:line-through}.da-bang ul{margin:0;padding-left:16px}
.da-ngang{display:flex;gap:6px;align-items:center;flex-wrap:wrap;padding:4px 10px;background:var(--panel)}
.da-so{display:inline-grid;place-items:center;min-width:22px;height:22px;padding:0 5px;border-radius:999px;color:#111;font-weight:800;font-size:13px;vertical-align:middle}
.da-chip{display:inline-flex;align-items:center;gap:6px}.da-chip[aria-pressed=true]{background:var(--sel);color:var(--selink);border-color:var(--teal)}
.da-bang tr[data-chon]{cursor:pointer}.da-bang tr.da-dang td{background:var(--sel)}`;

  function ve(host, {chung, de, khoa, giang, bai1, bai2, srcPhim, tieu = 'Đáp án'}) {
    if (!document.getElementById('da-css')) document.head.insertAdjacentHTML('beforeend', `<style id="da-css">${CSS}</style>`);
    const gh = chung.gioi_han, r = [bai1 ? DoiChieu.xet(bai1, khoa, chung) : null, bai2 ? DoiChieu.xet(bai2, khoa, chung) : null], tl = [bai1, bai2];
    const cell = f => [0, 1].map(i => `<td>${r[i] ? f(r[i], tl[i] || {}) : '<span class="da-mut">— không có bài</span>'}</td>`).join('');
    const gc = (k, t) => giang && giang[k] ? `<tr class="da-giang"><td colspan="4">${esc(t)}: ${esc(giang[k])}</td></tr>` : '';
    const hang = (muc, f, da) => `<tr><td>${muc}</td>${cell(f)}<td>${da}</td></tr>`;
    const dauH = khoa.b.dau_hieu, co = dauH.filter(h => !h.khong_tru), vd = khoa.d.viec;
    /* tầng a */
    const a = chung.tang_a.map(o => {
      const ko = khoa.a.o[o.id] || {};
      return hang(esc(o.hoi), (rr, t) => { const m = (t.a || {})[o.id]; return (m ? esc(ten(o.lua_chon, m)) + ' ' : '') + bg(rr.a[o.id]); },
        ko.khong_cham ? '<span class="da-mut">không chấm</span>' : (ko.dat || []).map(m => esc(ten(o.lua_chon, m))).join(' hoặc '));
    }).join('');
    /* tầng b */
    const nDau = Math.max(...r.map((x, i) => x ? Math.min((tl[i].b || []).length, gh.so_dau) : 0));
    const soDH = {}; co.forEach((h, i) => { soDH[h.id] = i + 1; });
    const mauDH = id => MAU_DH[(soDH[id] - 1) % MAU_DH.length];
    const so = id => `<span class="da-so" style="background:${mauDH(id)}">${soDH[id]}</span>`;
    /* bấm một dòng dấu hiệu thì phim chỉ còn vòng của dấu đó */
    const b1 = co.map(h => `<tr data-chon="${h.id}" title="Bấm để chỉ xem vòng của dấu hiệu này"><td>${so(h.id)} ${esc(h.ten)}</td>${cell(rr => bg(rr.b.tim[h.id] ? 'tim' : 'chua'))}<td>cần tìm</td></tr>`).join('');
    const b2 = Array.from({length: nDau}, (_, i) => hang(`Dấu bạn đặt ${i + 1}`, (rr, t) => {
      const d = rr.b.dau[i]; if (!d) return '<span class="da-mut">—</span>';
      return esc(ten(chung.nhan_dau, d.nhan)) + ' ' + bg(d.loai) + (d.dh.length ? ' · ' + d.dh.map(id => so(id) + ' ' + esc((co.find(h => h.id === id) || {}).ten)).join(', ') : '');
    }, i === 0 ? '<span class="da-mut">trúng = đúng nhãn và nằm trong vòng</span>' : '')).join('') || '<tr><td colspan="4"><span class="da-mut">Không có dấu nào được đặt</span></td></tr>';
    /* tầng c */
    const kc = khoa.c, lb = (ds, ms) => ms.map(m => esc(ten(ds, m))).join('; ') || '—';
    const c = hang('Vấn đề chính', (rr, t) => (t.c && t.c.van_de ? esc(ten(chung.van_de, t.c.van_de)) + ' ' : '') + bg(rr.c.van_de),
        lb(chung.van_de, kc.van_de.dung) + ((kc.van_de.gan_dung || []).length ? `<br><span class="da-vang">gần đúng:</span> ${lb(chung.van_de, kc.van_de.gan_dung)}` : '')) +
      hang('Mức tin cậy', (rr, t) => (t.c && t.c.tin_cay ? esc(ten(chung.tin_cay, t.c.tin_cay)) + ' ' : '') + bg(rr.c.tin_cay), lb(chung.tin_cay, kc.tin_cay.dat)) +
      hang('Điều phim chưa trả lời được', rr => Object.entries(rr.c.chua_tra_loi).map(([m, s]) => `${esc(ten(chung.chua_tra_loi, m))} ${bg(s)}`).join('<br>') || '<span class="da-mut">— không chọn</span>',
        `nên chọn: ${lb(chung.chua_tra_loi, kc.chua_tra_loi.can_it_nhat_mot)}${(kc.chua_tra_loi.khong_duoc_chon || []).length ? `<br>không nên: ${lb(chung.chua_tra_loi, kc.chua_tra_loi.khong_duoc_chon)}` : ''}`);
    /* tầng d: mọi việc "cần làm" cộng việc đã chọn ở một trong hai lượt */
    const maViec = [...new Set([...Object.keys(vd).filter(m => vd[m] === 'can_lam'), ...r.flatMap(x => x ? Object.keys(x.d.chon) : [])])];
    const d = maViec.map(m => hang(esc(ten(chung.viec, m)), rr => m in rr.d.chon ? `đã chọn ${bg(rr.d.chon[m])}` : rr.d.thieu.includes(m) ? bg('thieu') : '<span class="da-mut">không chọn</span>',
      vd[m] ? bg(vd[m]) : '<span class="da-mut">—</span>')).join('');
    const kl = `<tr class="da-gd"><td>Câu kết luận</td>${cell((rr, t) => esc(((t.d || {}).ket_luan || '').trim()) || '<span class="da-mut">bỏ trống</span>')}<td>${esc((khoa.d.ket_luan || {}).mau || '')}</td></tr>`;
    const dauBang = t => `<tr><th colspan="4">${t}</th></tr>`;

    host.innerHTML = `<div class="dai-lam" style="height:100%"><div class="cot-phim" id="da-phim"></div><div class="cot-bai" id="da-bai">
      <h2 style="margin:12px 0 4px;font-size:24px">${esc(tieu)} · Chỉ để học, không tính điểm</h2>
      <p class="da-tt">Số trên vòng là số dấu hiệu ở mục C2. Bấm một dấu hiệu (nút trên phim hoặc dòng trong bảng) để chỉ xem vòng của dấu đó. Vòng nhỏ có chữ L1: dấu lượt 1. Chấm đặc có số: dấu lượt 2.</p>
      <table class="bang da-bang" aria-label="So sánh hai lượt với đáp án"><tr><th>Mục</th><th>Lượt 1</th><th>Lượt 2</th><th>Đáp án</th></tr>
        ${dauBang('C1. Đọc phim theo bước')}${a}${gc('a', 'Ghi chú')}
        ${dauBang('C2. Dấu trên phim')}${b1}${b2}${gc('b', 'Ghi chú')}
        ${dauBang('C3. Vấn đề chính')}${c}${gc('c', 'Ghi chú')}
        ${dauBang('C4. Xử trí và kết luận')}${d}${kl}${gc('d', 'Ghi chú')}</table></div></div>`;
    /* chon: '' = mọi dấu hiệu, hoặc id một dấu hiệu; kt: vòng "không tính" mặc định ẩn */
    const L = {chon: '', kt: false, l1: true, l2: true}, coKT = dauH.some(h => h.khong_tru);
    const lop = (k, t) => `<button type="button" class="nut nho phu da-lop" data-lop="${k}" aria-pressed="${L[k]}">${t}</button>`;
    const chip = (id, t) => `<button type="button" class="nut nho phu da-chip" data-chon="${id}" aria-pressed="false">${t}</button>`;
    const pv = Phim.tao(host.querySelector('#da-phim'), {rong: de.rong, cao: de.cao, src: srcPhim, chiXem: true,
      themCu: `<span class="da-ngang"><b>Vùng đúng:</b>${chip('', 'Tất cả')}${co.map(h => chip(h.id, `${so(h.id)} ${esc(h.ten)}`)).join('')}${coKT ? lop('kt', 'Hình không tính') : ''}<b style="margin-left:8px">Bài của bạn:</b>${lop('l1', 'Dấu lượt 1')}${lop('l2', 'Dấu lượt 2')}</span>`});
    const ap = () => {
      const vong = [];
      dauH.forEach(h => {
        if (h.khong_tru) { if (L.kt) h.vong.forEach(v => vong.push({x: v.x, y: v.y, r: v.r, mau: '#9AA7A4', khongTru: true})); return; }
        if (!L.chon || L.chon === h.id) h.vong.forEach(v => vong.push({x: v.x, y: v.y, r: v.r, nhan: String(soDH[h.id]), mau: mauDH(h.id)}));
      });
      if (L.l1 && r[0]) tl[0].b.slice(0, gh.so_dau).forEach((p, i) => vong.push({x: p.x, y: p.y, r: 16, nhan: 'L1·' + (i + 1), mau: MAU_LOAI[r[0].b.dau[i].loai]}));
      pv.datVong(vong);
      pv.datDau(L.l2 && r[1] ? tl[1].b.slice(0, gh.so_dau).map((p, i) => ({x: p.x, y: p.y, nhan: p.nhan, mau: MAU_LOAI[r[1].b.dau[i].loai], so: i + 1})) : []);
      host.querySelectorAll('.da-chip').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.chon === L.chon)));
      host.querySelectorAll('.da-lop').forEach(b => b.setAttribute('aria-pressed', String(L[b.dataset.lop])));
      host.querySelectorAll('tr[data-chon]').forEach(t => t.classList.toggle('da-dang', t.dataset.chon === L.chon));
    };
    host.querySelector('.dai-lam').addEventListener('click', e => {   // phần tử mới mỗi lần vẽ: không cộng dồn trình nghe
      const c = e.target.closest('[data-chon]'), b = e.target.closest('[data-lop]');
      if (c) L.chon = L.chon === c.dataset.chon ? '' : c.dataset.chon; else if (b) L[b.dataset.lop] = !L[b.dataset.lop]; else return;
      ap();
    });
    ap();
    return {phim: pv};
  }
  return {ve};
})();
