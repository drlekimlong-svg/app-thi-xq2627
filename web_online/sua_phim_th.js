/* CHÉP từ APP_THI/web/sua_phim_ve.js (07/12/2026), đổi tên SuaPhim → SuaPhimTh. Sửa: bỏ hai chỗ hiện điểm (bảng tầng b, nhãn khóa tầng d); tiêu đề thay "Đề X" bằng nhãn phim, lượt. Tỉ lệ phần trăm giữ nguyên.
   Vẽ phần sửa phim chung từ bản tổng hợp ẩn danh của cả phòng (tong_hop_th.js). Cần Phim (phim.js).
   15/12/2026: vòng khóa ghi số dấu hiệu, mỗi dấu hiệu một màu, chọn xem từng dấu hiệu (cùng kiểu dap_an_th.js); vòng không tính mặc định ẩn. */
'use strict';
const SuaPhimTh = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const pc = x => x === null || x === undefined ? '—' : (Math.round(x * 1000) / 10).toString().replace('.', ',') + '%';
  const thanh = (x, dat) => `<span class="thanh-ti-le ${dat ? 'dat' : ''}" style="width:${Math.round((x || 0) * 120)}px"></span>`;
  /* cùng bảng màu với dap_an_th.js: màu sáng, tránh đỏ và xanh lá vì dấu trúng, sai đã dùng */
  const MAU_DH = ['#5DADE2', '#F5B041', '#C39BD3', '#F7DC6F', '#48C9B0', '#F1948A'];
  const CSS = `.da-so{display:inline-grid;place-items:center;min-width:22px;height:22px;padding:0 5px;border-radius:999px;color:#111;font-weight:800;font-size:13px;vertical-align:middle}
.sp-chip{display:inline-flex;align-items:center;gap:6px}.sp-chip[aria-pressed=true]{background:var(--sel);color:var(--selink);border-color:var(--teal)}
tr[data-chon]{cursor:pointer}tr.sp-dang td{background:var(--sel)}`;
  const hang = (t, x) => `<tr class="${x.dat ? 'tot' : ''}"><td>${esc(t)}</td><td class="so-phai">${x.dem}</td><td class="so-phai">${pc(x.ti_le)}</td><td>${thanh(x.ti_le, x.dat)}</td></tr>`;

  function ve(host, th, anh) {
    if (!document.getElementById('sp-css')) document.head.insertAdjacentHTML('beforeend', `<style id="sp-css">${CSS}</style>`);
    const co = th.tang_b.dau_hieu.filter(h => !h.khong_tru), coKT = co.length < th.tang_b.dau_hieu.length, soDH = {};
    co.forEach((h, i) => { soDH[h.id] = i + 1; });
    const mauDH = id => MAU_DH[(soDH[id] - 1) % MAU_DH.length];
    const so = id => `<span class="da-so" style="background:${mauDH(id)}">${soDH[id]}</span>`;
    const chip = (id, t, nut = 'data-chon') => `<button type="button" class="nut nho phu sp-chip" ${nut}="${id}" aria-pressed="false">${t}</button>`;
    const nhan = th.tang_b.dau.length ? [...new Set(th.tang_b.dau.map(d => d.nhan))] : [];
    const tenNhan = th.ten_nhan || {};
    host.innerHTML = `<div class="khung"><h2>${esc(th.ma_de)} · ${th.so_bai} bài</h2><p class="goi-y">${esc(th.tinh_huong)}</p><p class="nho">Cả phòng, ẩn danh: không họ tên, không mã học viên, không câu kết luận nguyên văn. Thứ tự dấu đã trộn. Chỉ để học, không tính điểm.</p></div>
      <div class="chia-2"><div class="khung" style="padding:0;overflow:hidden"><div id="sp-phim" style="height:70vh;display:flex;flex-direction:column"></div>
        <div style="padding:8px 12px"><div class="ngang" id="sp-vong"><b>Vòng của khóa:</b>${chip('', 'Tất cả')}${co.map(h => chip(h.id, `${so(h.id)} ${esc(h.ten)}`)).join('')}${chip('an', 'Ẩn vòng')}${coKT ? chip('1', 'Hình không tính', 'data-kt') : ''}</div><div class="ngang" id="sp-nhan" style="margin-top:6px"></div></div></div>
      <div id="sp-b"></div></div>
      <div class="khung"><h3>C1: tỉ lệ chọn từng lựa chọn <small class="nho">(lựa chọn đạt tô xanh)</small></h3>${th.tang_a.map(o => `<h4 style="margin:10px 0 2px">${esc(o.buoc)} · ${esc(o.hoi)}${o.khong_cham ? ' <span class="nho">(không chấm)</span>' : ''}</h4>
        <table class="bang">${o.lua_chon.map(l => hang(l.nhan, l)).join('')}${hang('Bỏ trống', {dem: o.bo_trong.dem, ti_le: o.bo_trong.ti_le})}</table>`).join('')}</div>
      <div class="chia-2"><div class="khung"><h3>C3: vấn đề chính</h3><table class="bang">${th.tang_c.van_de.map(x => hang(x.nhan, x)).join('')}</table>
        <h4>Mức tin cậy</h4><table class="bang">${th.tang_c.tin_cay.map(x => hang(x.nhan, x)).join('')}</table>
        <h4>Điều chưa trả lời được</h4><table class="bang">${th.tang_c.chua_tra_loi.map(x => hang(x.nhan, x)).join('')}</table></div>
      <div class="khung"><h3>C4: việc xử trí</h3><table class="bang"><tr><th>Việc</th><th>Nhãn khóa</th><th>Số bài</th><th>Tỉ lệ</th></tr>${th.tang_d.viec.map(x => `<tr class="${x.nhan_khoa === 'co_hai' ? 'xau' : ''}"><td>${esc(x.nhan)}</td><td><b>${{can_lam: 'cần làm', chap_nhan: 'chấp nhận', co_hai: 'có hại'}[x.nhan_khoa]}</b></td><td class="so-phai">${x.dem}</td><td class="so-phai">${pc(x.ti_le)}</td></tr>`).join('')}</table>
        <h4>Mâu thuẫn C1 – C2</h4><table class="bang">${th.mau_thuan.map(m => `<tr><td>${esc(m.mo_ta)}</td><td class="so-phai">${m.so_bai} bài</td></tr>`).join('') || '<tr><td>Không có</td></tr>'}</table></div></div>`;
    host.querySelector('#sp-b').innerHTML = `<div class="khung"><h3>C2: tỉ lệ tìm ra từng dấu hiệu</h3><table class="bang">${co.map(h => `<tr data-chon="${h.id}" title="Bấm để chỉ xem vòng của dấu hiệu này"><td>${so(h.id)} ${esc(h.ten)}</td><td class="so-phai">${pc(h.ti_le_tim)}</td><td>${thanh(h.ti_le_tim, true)}</td></tr>`).join('')}</table>
      <h4>Nhãn sai hay gặp</h4><table class="bang">${th.tang_b.nhan_sai.map(x => `<tr><td>${esc(x.ten)}</td><td class="so-phai">${x.dem} dấu</td></tr>`).join('') || '<tr><td>Không có dấu sai</td></tr>'}</table>
      <p class="nho">Dấu chấm màu theo nhãn: đỏ đậm = dấu sai, xanh = trúng dấu hiệu, xám = vòng không trừ.</p></div>`;
    const nhanDs = [...new Set(th.tang_b.dau.map(d => d.nhan))].sort();
    const loaiMau = {trung: '#1E8449', sai: '#C0392B', mien: '#7F8C8D'};
    const v = Phim.tao(host.querySelector('#sp-phim'), {rong: th.rong, cao: th.cao, src: anh, chiXem: true, nho: true, themCu: ''});
    v.datDau(th.tang_b.dau.map(d => ({x: d.x, y: d.y, nhan: d.nhan, mau: loaiMau[d.loai] || '#C0392B'})));
    /* chon: '' = mọi dấu hiệu, 'an' = không vòng nào, hoặc id một dấu hiệu */
    const L = {chon: '', kt: false};
    const vong = () => {
      v.datVong(L.chon === 'an' ? [] : th.tang_b.dau_hieu.flatMap(h => h.khong_tru ? (L.kt ? h.vong.map(c => ({x: c.x, y: c.y, r: c.r, mau: '#7F8C8D', khongTru: true})) : [])
        : !L.chon || L.chon === h.id ? h.vong.map(c => ({x: c.x, y: c.y, r: c.r, nhan: String(soDH[h.id]), mau: mauDH(h.id)})) : []));
      host.querySelectorAll('[data-chon]').forEach(b => b.matches('button') ? b.setAttribute('aria-pressed', String(b.dataset.chon === L.chon)) : b.classList.toggle('sp-dang', b.dataset.chon === L.chon));
      host.querySelectorAll('[data-kt]').forEach(b => b.setAttribute('aria-pressed', String(L.kt)));
    };
    host.querySelector('.chia-2').addEventListener('click', e => {   // phần tử mới mỗi lần vẽ: không cộng dồn trình nghe
      const c = e.target.closest('[data-chon]'), k = e.target.closest('[data-kt]');
      if (c) L.chon = L.chon === c.dataset.chon ? '' : c.dataset.chon; else if (k) L.kt = !L.kt; else return;
      vong();
    });
    vong();
    host.querySelector('#sp-nhan').innerHTML = nhanDs.map(n => `<label class="chk" style="margin:0"><input type="checkbox" data-n="${esc(n)}" checked> ${esc(tenNhan[n] || n)}</label>`).join('');
    host.querySelector('#sp-nhan').onchange = e => { if (e.target.dataset.n) v.an(e.target.dataset.n, !e.target.checked); };
  }
  return {ve};
})();
