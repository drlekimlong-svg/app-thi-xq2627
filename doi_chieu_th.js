/* Đối chiếu bài làm với khóa thực hành (khoa_hv): đúng hay sai từng mục, KHÔNG tính điểm (đặc tả trang thực hành 5.3).
   Luật "trúng" chép từ APP_THI/cham.py (_trung): đúng nhãn và tâm dấu nằm trong ít nhất một vòng. Không gán tối ưu như cham.py. */
'use strict';
const DoiChieu = (() => {
  const trung = (p, h) => {
    const nn = h.nhan_nhan || [];
    if (nn.length && !nn.includes(p.nhan)) return false;
    return (h.vong || []).some(v => (p.x - v.x) ** 2 + (p.y - v.y) ** 2 <= v.r ** 2);
  };

  function xet(tl, khoa, chung) {
    tl = tl || {};
    const gh = chung.gioi_han, a = {}, aTl = tl.a || {};
    for (const o of chung.tang_a) {
      const ko = ((khoa.a || {}).o || {})[o.id] || {}, v = aTl[o.id];
      a[o.id] = ko.khong_cham ? 'khong_cham' : !v ? 'trong' : (ko.dat || []).includes(v) ? 'dung' : 'sai';
    }
    const dh = khoa.b.dau_hieu, co = dh.filter(h => !h.khong_tru), kt = dh.filter(h => h.khong_tru), tim = {};
    co.forEach(h => { tim[h.id] = false; });
    const dau = (tl.b || []).slice(0, gh.so_dau).map(p => {
      const t = co.filter(h => trung(p, h));
      t.forEach(h => { tim[h.id] = true; });
      return {nhan: p.nhan, loai: t.length ? 'trung' : kt.some(h => trung(p, h)) ? 'mien' : 'sai', dh: t.map(h => h.id)};
    });
    const cTl = tl.c || {}, kc = khoa.c, vd = cTl.van_de, tc = cTl.tin_cay, ctl = {};
    for (const m of (cTl.chua_tra_loi || []).slice(0, gh.so_chua_tra_loi)) {
      ctl[m] = kc.chua_tra_loi.can_it_nhat_mot.includes(m) ? 'nen' : (kc.chua_tra_loi.khong_duoc_chon || []).includes(m) ? 'khong_nen' : 'khong_tinh';
    }
    const c = {
      van_de: !vd ? 'trong' : kc.van_de.dung.includes(vd) ? 'dung' : (kc.van_de.gan_dung || []).includes(vd) ? 'gan_dung' : 'sai',
      tin_cay: !tc ? 'trong' : kc.tin_cay.dat.includes(tc) ? 'dung' : 'sai',
      chua_tra_loi: ctl,
    };
    const dTl = tl.d || {}, viec = khoa.d.viec, chon = {}, ma = [];
    for (const m of dTl.viec || []) { if (!ma.includes(m)) ma.push(m); if (ma.length >= gh.so_viec) break; }
    ma.forEach(m => { chon[m] = viec[m] || 'ngoai_khoa'; });
    const thieu = Object.keys(viec).filter(m => viec[m] === 'can_lam' && !(m in chon));
    return {a, b: {dau, tim}, c, d: {chon, thieu}};
  }
  return {xet, trung};
})();
if (typeof module !== 'undefined') module.exports = DoiChieu;
