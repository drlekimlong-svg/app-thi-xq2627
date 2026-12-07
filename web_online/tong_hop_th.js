/* Tổng hợp ẩn danh cả phòng cho màn chiếu: bản JS của APP_THI/phan_tich.py tong_hop_de(), ra cùng khuôn mà sua_phim_th.js đọc (đặc tả 5.4).
   Không có điểm. ti_le_tim: một dấu hiệu "tìm ra" khi có ít nhất một dấu trúng nó (DoiChieu); cham.py gán tối ưu nên có thể thấp hơn
   khi một dấu trúng hai dấu hiệu cùng lúc. Cần doi_chieu_th.js nạp trước. */
'use strict';
const TongHop = (() => {
  const DC = typeof module !== 'undefined' && typeof require === 'function' ? require('./doi_chieu_th.js') : DoiChieu;
  const dem = ds => { const m = new Map(); ds.forEach(x => m.set(x, (m.get(x) || 0) + 1)); return m; };

  /* ds: mảng tra_loi của cả phòng (một phim, một lượt). de: {tinh_huong, rong, cao, ma_de?} */
  function tinh(ds, khoa, chung, de) {
    const n = ds.length, tl = c => n ? Math.round(c / n * 1e4) / 1e4 : 0, gh = chung.gioi_han;
    const kq = ds.map(b => DC.xet(b, khoa, chung)), get = (b, k) => (b || {})[k] || {};
    const tangA = chung.tang_a.map(o => {
      const ok = khoa.a.o[o.id] || {}, cn = dem(ds.map(b => get(b, 'a')[o.id] || '_bo_trong'));
      return {id: o.id, buoc: o.buoc, hoi: o.hoi, khong_cham: !!ok.khong_cham,
        lua_chon: o.lua_chon.map(([m, t]) => ({ma: m, nhan: t, dem: cn.get(m) || 0, ti_le: tl(cn.get(m) || 0), dat: (ok.dat || []).includes(m)})),
        bo_trong: {dem: cn.get('_bo_trong') || 0, ti_le: tl(cn.get('_bo_trong') || 0)}};
    });
    const dau = [], sai = new Map();
    ds.forEach((b, i) => (b.b || []).slice(0, gh.so_dau).forEach((p, j) => {
      const loai = kq[i].b.dau[j].loai;
      dau.push({x: p.x, y: p.y, nhan: p.nhan, loai});
      if (loai === 'sai') sai.set(p.nhan, (sai.get(p.nhan) || 0) + 1);
    }));
    for (let i = dau.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [dau[i], dau[j]] = [dau[j], dau[i]]; }   // không còn gắn với bài nào
    const tenNhan = Object.fromEntries(chung.nhan_dau);
    const dauHieu = khoa.b.dau_hieu.map(h => ({id: h.id, ten: h.ten, khong_tru: !!h.khong_tru, nhan_nhan: h.nhan_nhan || [], vong: h.vong,
      ti_le_tim: h.khong_tru ? null : tl(kq.filter(k => k.b.tim[h.id]).length)}));
    const vd = dem(ds.map(b => get(b, 'c').van_de)), tc = dem(ds.map(b => get(b, 'c').tin_cay)), ct = dem(ds.flatMap(b => get(b, 'c').chua_tra_loi || [])), dv = dem(ds.flatMap(b => get(b, 'd').viec || []));
    const mt = (chung.mau_thuan || []).map(m => ({o: m.o, nhan: m.nhan, mo_ta: m.mo_ta,
      so_bai: ds.filter(b => m.chon.includes(get(b, 'a')[m.o]) && (b.b || []).slice(0, gh.so_dau).some(p => p.nhan === m.nhan)).length}));
    const kc = khoa.c, mk = (ma, x, dat) => ({ma, nhan: x, dem: 0, ti_le: 0, dat});
    const dd = (ds2, dem2, dat) => ds2.map(([m, t]) => ({...mk(m, t, dat(m)), dem: dem2.get(m) || 0, ti_le: tl(dem2.get(m) || 0)}));
    return {ma_de: de.ma_de || '', so_bai: n, tinh_huong: de.tinh_huong, rong: de.rong, cao: de.cao, tang_a: tangA, ten_nhan: tenNhan,
      tang_b: {dau_hieu: dauHieu, dau, nhan_sai: [...sai].sort((x, y) => y[1] - x[1]).map(([m, v]) => ({nhan: m, ten: tenNhan[m] || m, dem: v}))},
      tang_c: {van_de: dd(chung.van_de, vd, m => kc.van_de.dung.includes(m)), tin_cay: dd(chung.tin_cay, tc, m => kc.tin_cay.dat.includes(m)),
        chua_tra_loi: dd(chung.chua_tra_loi, ct, m => kc.chua_tra_loi.can_it_nhat_mot.includes(m))},
      tang_d: {viec: chung.viec.map(([m, t]) => ({ma: m, nhan: t, dem: dv.get(m) || 0, ti_le: tl(dv.get(m) || 0), nhan_khoa: khoa.d.viec[m]}))},
      mau_thuan: mt};
  }
  return {tinh};
})();
if (typeof module !== 'undefined') module.exports = TongHop;
