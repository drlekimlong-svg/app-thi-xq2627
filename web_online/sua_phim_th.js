/* CHÉP từ APP_THI/web/sua_phim_ve.js (07/12/2026), đổi tên SuaPhim → SuaPhimTh. Sửa: bỏ hai chỗ hiện điểm (bảng tầng b, nhãn khóa tầng d); tiêu đề thay "Đề X" bằng nhãn phim, lượt. Tỉ lệ phần trăm giữ nguyên.
   Vẽ phần sửa phim chung từ bản tổng hợp ẩn danh của cả phòng (tong_hop_th.js). Cần Phim (phim.js). */
'use strict';
const SuaPhimTh = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const pc = x => x === null || x === undefined ? '—' : (Math.round(x * 1000) / 10).toString().replace('.', ',') + '%';
  const thanh = (x, dat) => `<span class="thanh-ti-le ${dat ? 'dat' : ''}" style="width:${Math.round((x || 0) * 120)}px"></span>`;
  const hang = (t, x) => `<tr class="${x.dat ? 'tot' : ''}"><td>${esc(t)}</td><td class="so-phai">${x.dem}</td><td class="so-phai">${pc(x.ti_le)}</td><td>${thanh(x.ti_le, x.dat)}</td></tr>`;

  function ve(host, th, anh) {
    const nhan = th.tang_b.dau.length ? [...new Set(th.tang_b.dau.map(d => d.nhan))] : [];
    const tenNhan = th.ten_nhan || {};
    host.innerHTML = `<div class="khung"><h2>${esc(th.ma_de)} · ${th.so_bai} bài</h2><p class="goi-y">${esc(th.tinh_huong)}</p><p class="nho">Cả phòng, ẩn danh: không họ tên, không mã học viên, không câu kết luận nguyên văn. Thứ tự dấu đã trộn. Chỉ để học, không tính điểm.</p></div>
      <div class="chia-2"><div class="khung" style="padding:0;overflow:hidden"><div id="sp-phim" style="height:70vh;display:flex;flex-direction:column"></div>
        <div style="padding:8px 12px"><label class="chk"><input type="checkbox" id="sp-vong" checked> Hiện vòng chấp nhận của khóa</label><div class="ngang" id="sp-nhan" style="margin-top:6px"></div></div></div>
      <div id="sp-b"></div></div>
      <div class="khung"><h3>Phần A: tỉ lệ chọn từng lựa chọn <small class="nho">(lựa chọn đạt tô xanh)</small></h3>${th.tang_a.map(o => `<h4 style="margin:10px 0 2px">${esc(o.buoc)} · ${esc(o.hoi)}${o.khong_cham ? ' <span class="nho">(không chấm)</span>' : ''}</h4>
        <table class="bang">${o.lua_chon.map(l => hang(l.nhan, l)).join('')}${hang('Bỏ trống', {dem: o.bo_trong.dem, ti_le: o.bo_trong.ti_le})}</table>`).join('')}</div>
      <div class="chia-2"><div class="khung"><h3>Phần C: vấn đề chính</h3><table class="bang">${th.tang_c.van_de.map(x => hang(x.nhan, x)).join('')}</table>
        <h4>Mức tin cậy</h4><table class="bang">${th.tang_c.tin_cay.map(x => hang(x.nhan, x)).join('')}</table>
        <h4>Điều chưa trả lời được</h4><table class="bang">${th.tang_c.chua_tra_loi.map(x => hang(x.nhan, x)).join('')}</table></div>
      <div class="khung"><h3>Phần D: việc xử trí</h3><table class="bang"><tr><th>Việc</th><th>Nhãn khóa</th><th>Số bài</th><th>Tỉ lệ</th></tr>${th.tang_d.viec.map(x => `<tr class="${x.nhan_khoa === 'co_hai' ? 'xau' : ''}"><td>${esc(x.nhan)}</td><td><b>${{can_lam: 'cần làm', chap_nhan: 'chấp nhận', co_hai: 'có hại'}[x.nhan_khoa]}</b></td><td class="so-phai">${x.dem}</td><td class="so-phai">${pc(x.ti_le)}</td></tr>`).join('')}</table>
        <h4>Mâu thuẫn Phần A – Phần B</h4><table class="bang">${th.mau_thuan.map(m => `<tr><td>${esc(m.mo_ta)}</td><td class="so-phai">${m.so_bai} bài</td></tr>`).join('') || '<tr><td>Không có</td></tr>'}</table></div></div>`;
    host.querySelector('#sp-b').innerHTML = `<div class="khung"><h3>Phần B: tỉ lệ tìm ra từng dấu hiệu</h3><table class="bang">${th.tang_b.dau_hieu.filter(h => !h.khong_tru).map(h => `<tr><td>${esc(h.ten)}</td><td class="so-phai">${pc(h.ti_le_tim)}</td><td>${thanh(h.ti_le_tim, true)}</td></tr>`).join('')}</table>
      <h4>Nhãn sai hay gặp</h4><table class="bang">${th.tang_b.nhan_sai.map(x => `<tr><td>${esc(x.ten)}</td><td class="so-phai">${x.dem} dấu</td></tr>`).join('') || '<tr><td>Không có dấu sai</td></tr>'}</table>
      <p class="nho">Dấu chấm màu theo nhãn: đỏ đậm = dấu sai, xanh = trúng dấu hiệu, xám = vòng không trừ.</p></div>`;
    const nhanDs = [...new Set(th.tang_b.dau.map(d => d.nhan))].sort();
    const loaiMau = {trung: '#1E8449', sai: '#C0392B', mien: '#7F8C8D'};
    const v = Phim.tao(host.querySelector('#sp-phim'), {rong: th.rong, cao: th.cao, src: anh, chiXem: true, nho: true, themCu: ''});
    v.datDau(th.tang_b.dau.map(d => ({x: d.x, y: d.y, nhan: d.nhan, mau: loaiMau[d.loai] || '#C0392B'})));
    const vong = () => v.datVong(host.querySelector('#sp-vong').checked ? th.tang_b.dau_hieu.flatMap(h => h.vong.map(c => ({x: c.x, y: c.y, r: c.r, nhan: h.ten, mau: h.khong_tru ? '#7F8C8D' : '#1ABC9C', khongTru: h.khong_tru}))) : []);
    vong(); host.querySelector('#sp-vong').onchange = vong;
    host.querySelector('#sp-nhan').innerHTML = nhanDs.map(n => `<label class="chk" style="margin:0"><input type="checkbox" data-n="${esc(n)}" checked> ${esc(tenNhan[n] || n)}</label>`).join('');
    host.querySelector('#sp-nhan').onchange = e => { if (e.target.dataset.n) v.an(e.target.dataset.n, !e.target.checked); };
  }
  return {ve};
})();
