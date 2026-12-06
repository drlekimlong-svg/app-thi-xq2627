/* Máy chủ GIẢ chạy trong trình duyệt, chỉ nạp khi ?gia_lap=1 (cau_hinh.js). Cài đúng chữ ký và kết quả của O0 mục 4–7, 15; KHÔNG gọi Supabase.
   Trạng thái nằm ở localStorage nên máy thi và giám thị ở hai thẻ cùng một trình duyệt thấy chung một buổi thi.
   ?nhanh=10 rút ngắn mọi mốc giờ 10 lần (lý thuyết 96 giây, 5 câu 48 giây, đọc phim 60 giây, ân hạn 3 giây; đợt 2 như buổi thi thử: 5 câu và đọc phim mỗi phần 30 giây). Thứ tự làm bản 0.4: lý thuyết, 5 câu có phim, câu tự đọc phim. ?dat_lai=1 xóa buổi thi giả.
   Đề, phim, đáp án đều là chữ và hình giả; không có khóa. */
'use strict';
(() => {
  const P = new URLSearchParams(location.search);
  const K = Math.max(1, +P.get('nhanh') || 1), KEY = 'xq_gia_lap_v1';
  const gio = () => Math.round(Date.now()) / 1000;
  const h2 = n => String(n).padStart(2, '0');
  const CF = {giay_lt: Math.max(8, Math.round(960 / K)), giay_lam: Math.max(8, Math.round(600 / K)), giay_phan_2: Math.max(6, Math.round(480 / K)), an_han: Math.max(3, Math.round(30 / K)), nguong: 30};
  /* 8 đợt như ngày thi. Đợt 2 có thời gian riêng (giay_phan_2, giay_lam = 300 giây như buổi thi thử); đợt 3 chỉ có câu tự đọc phim. */
  const gioDot = i => { const t = 7 * 60 + 30 + 25 * i; return h2(Math.floor(t / 60)) + ':' + h2(t % 60); };
  const DOTS = Array.from({length: 8}, (_, i) => ({so: i + 1, ten: 'Đợt ' + (i + 1), nhom: i + 1, gio: gioDot(i), lt: true, p2: i !== 2}));
  DOTS[2].ten = 'Đợt 3 (chỉ đọc phim)'; DOTS[1].rieng = {giay_phan_2: 300, giay_lam: 300};
  const cfDot = so => { const r = DOTS.find(x => x.so === +so).rieng || {}, f = v => Math.max(6, Math.round(v / K)); return {giay_lt: CF.giay_lt, giay_lam: r.giay_lam ? f(r.giay_lam) : CF.giay_lam, giay_phan_2: r.giay_phan_2 ? f(r.giay_phan_2) : CF.giay_phan_2}; };
  const PIN = {giam_thi: '12345678', quan_ly: '1234567890'};
  const HO = ['Nguyễn', 'Trần', 'Lê', 'Phạm', 'Võ', 'Đặng', 'Bùi'], TN = 'An Bình Châu Dung Giang Hà Khoa Lan Minh Nam Phúc Quỳnh Sơn Thảo Uyên Việt Yến Hải Linh Mai Nhi Oanh Phát Tâm Trang Vinh Xuân'.split(' ');
  const hoTen = ma => { const i = (+ma.slice(2) || 1) - 1; return HO[i % 7] + ' ' + TN[i % TN.length] + ' (tên giả)'; };
  const maHv = ma => /^HV\d{4}$/i.test(ma || '') && +ma.slice(2) >= 1 && +ma.slice(2) <= 40 ? ma.toUpperCase() : null;
  const ngau = n => Array.from({length: n}, () => Math.floor(Math.random() * 36).toString(36)).join('');
  const L = (ma, loi, them = {}) => ({ma, loi, ...them});

  /* ---- đề giả ---- */
  const PA = ['p1', 'p2', 'p3', 'p4'];
  const lt = {cau: Array.from({length: 20}, (_, i) => ({id: 'k' + h2(i + 1), cau_dan: `Câu lý thuyết mẫu ${i + 1}: đây là câu dẫn giả, chỉ để thử giao diện. Chọn phương án phù hợp nhất trong bốn phương án.`, phuong_an: PA.map((p, j) => [p, `Phương án mẫu ${'ABCD'[j]} của câu ${i + 1}: nội dung ngắn để xem cỡ chữ`])}))};
  const de2 = {cau: Array.from({length: 5}, (_, i) => ({id: 'f' + (i + 1), cau_dan: `Quan sát phim bên trái. Đây là câu có phim mẫu thứ ${i + 1} (giả). Nhận định nào đúng nhất?`, rong: 700, cao: 850, phuong_an: PA.map((p, j) => [p, `Nhận định mẫu ${'ABCD'[j]}: nội dung ngắn`])}))};
  const L2 = (ds) => ds.map((t, i) => ['m' + (i + 1), t]);
  const de1 = {tinh_huong: 'Bệnh nhân mẫu, tình huống giả để thử giao diện. Phim X-quang bụng do máy chủ giả vẽ, không phải phim thật.', rong: 700, cao: 850, chung: {
    tang_a: [['Bước 1 · Chất lượng phim', 'Phim đủ chất lượng để đọc không?', ['Đủ', 'Chưa đủ']], ['Bước 1 · Chất lượng phim', 'Tư thế chụp là gì?', ['Đứng', 'Nằm ngửa', 'Không rõ']],
      ['Bước 2 · Hơi trong ổ bụng', 'Có hơi tự do dưới cơ hoành không?', ['Có', 'Không', 'Không chắc']], ['Bước 2 · Hơi trong ổ bụng', 'Hơi trong lòng ruột phân bố thế nào?', ['Bình thường', 'Giãn', 'Giãn khu trú']],
      ['Bước 3 · Mô mềm, xương', 'Có vôi hóa bất thường không?', ['Có', 'Không']], ['Bước 3 · Mô mềm, xương', 'Xương, cơ hoành có gì bất thường không?', ['Có', 'Không']]].map((o, i) => ({id: 'a' + (i + 1), buoc: o[0], hoi: o[1], lua_chon: L2(o[2])})),
    nhan_dau: L2(['Dấu hiệu mẫu 1', 'Dấu hiệu mẫu 2', 'Dấu hiệu mẫu 3', 'Dấu hiệu mẫu 4']), van_de: L2(['Vấn đề mẫu 1', 'Vấn đề mẫu 2', 'Vấn đề mẫu 3', 'Vấn đề mẫu 4', 'Vấn đề mẫu 5']),
    tin_cay: [['c1', 'Chắc chắn'], ['c2', 'Khá chắc'], ['c3', 'Chưa chắc']], chua_tra_loi: [['q1', 'Chưa rõ tư thế'], ['q2', 'Cần phim thứ hai'], ['q3', 'Cần thêm bệnh sử'], ['khong_co', 'Không còn điều gì']],
    viec: L2(['Xin phim chụp lại', 'Xin siêu âm', 'Xin cắt lớp vi tính', 'Báo bác sĩ trực', 'Theo dõi tại chỗ']), gioi_han: {so_dau: 5, so_chua_tra_loi: 2, so_viec: 2, ket_luan_ky_tu: 200}}};

  /* ---- trạng thái ---- */
  const moi = () => ({n: 0, nk: [], dt: Object.fromEntries(DOTS.map(d => [d.so, {tt: 'chua_mo', lt_bat: false}])), bai: {}, tam: {}, tk: {}, yc: [], nv: {}, dk: null, ll: {}, xu_ly: {}, sdt: 0});
  let ST;
  const doc = () => { try { ST = JSON.parse(localStorage.getItem(KEY)) || moi(); } catch (e) { ST = moi(); } };
  const luu = () => { try { localStorage.setItem(KEY, JSON.stringify(ST)); } catch (e) { /* bỏ qua */ } };
  if (P.get('dat_lai') === '1') localStorage.removeItem(KEY);
  const ghi = (loai, du = {}) => { ST.nk.push({n: ++ST.n, luc: gio(), loai, ...du}); if (ST.nk.length > 600) ST.nk.shift(); };
  const dotCau = so => DOTS.find(d => d.so === +so);
  const dotHien = () => { const k = Object.keys(ST.dt).find(s => ['mo_vao', 'dang_lam'].includes(ST.dt[s].tt)); return k ? +k : null; };
  const tenDot = d => d.ten;
  /* Bản 0.4: han là mốc cuối của cả bài; han0 hết lý thuyết; han2 hết 5 câu có phim; thu_tu là mã phần theo thứ tự làm (0, 2, 1). */
  const hanPhan = (b, k) => [b.han0, b.han, b.han2][k];
  const phanCua = (b, g) => { const k = (b.thu_tu || []).find(x => g < hanPhan(b, x)); return k === undefined ? 'het' : k; };
  const phanCuoi = b => (b.thu_tu && b.thu_tu.length ? b.thu_tu : [1]).slice(-1)[0];
  const thuTuDot = so => [ST.dt[so].lt_bat ? 0 : null, dotCau(so).p2 ? 2 : null, 1].filter(k => k !== null);
  const giayPhan = (so, k) => { const c = cfDot(so); return k === 0 ? c.giay_lt : k === 1 ? c.giay_lam : c.giay_phan_2; };
  const bai = ma => ST.bai[ma];
  const ngoaiTick = g => { for (const b of Object.values(ST.bai)) if (b.tt === 'dang_lam' && ST.dt[b.dot].tt === 'da_khoa' && g > b.han + CF.an_han) { b.tt = 'da_khoa'; ghi('khoa_bai', {ma_hv: b.ma_hv}); } };
  const moiBai = (ma_hv, dot, may, token) => ({ma_hv, dot, may, token, tt: 'da_vao', thu_tu: [], han0: null, han: null, han2: null, gia_han: 0, san_sang_luc: null, keo_dai: false, vao_luc: gio(),
    p: [0, 1, 2].map(() => ({pb: 0, tra_loi: null, nhan_luc: null, luc_uoc: null, nhan_cuoi: false, den_muon: []})), roi_lan: 0, roi_giay: 0, roi_tu: null, mo_lai: null});
  /* Mốc cộng dồn theo thứ tự làm: phần đầu hết ở tu0 + giây của nó, mỗi phần sau hết ở mốc phần trước + giây của nó. giay/ds: mở lại bài truyền riêng. */
  const datMoc = (b, g, tu0, giay, ds) => {
    ds = ds || thuTuDot(b.dot); let m = tu0; b.thu_tu = ds; b.han0 = b.han2 = null;
    ds.forEach(k => { m += giay ? giay[k] : giayPhan(b.dot, k); if (k === 0) b.han0 = m; else if (k === 2) b.han2 = m; });
    b.han = m;
  };
  const roiGiay = (b, g) => b.roi_giay + (b.roi_tu ? g - b.roi_tu : 0);
  const mayHopLe = m => /^\d{1,2}$/.test(m || '') && +m >= 1 && +m <= 27;
  const pad2 = m => String(m).padStart(2, '0');
  const tkTs = tk => ST.tk[tk];
  const tkNv = (tk, vai) => { const x = ST.nv[tk]; if (!x) throw L(401, 'Phiên đã hết, nhập lại PIN'); if (vai === 'quan_ly' && x.vai !== 'quan_ly') throw L(403, 'Chỉ quản lý được dùng chức năng này'); return x; };
  const mayBan = (may, ma_hv) => Object.values(ST.bai).some(b => b.may === may && b.ma_hv !== ma_hv && (b.tt !== 'da_khoa' || b.keo_dai));

  /* ---- phim giả vẽ bằng canvas, theo khóa (không chứa gì thật) ---- */
  const cachePhim = {};
  function veBlob(khoa) {
    return new Promise(xong => {
      const cv = document.createElement('canvas'); cv.width = 700; cv.height = 850; const g = cv.getContext('2d'), W = 700, H = 850;
      let sd = 7 + [...khoa].reduce((a, c) => a + c.charCodeAt(0), 0) * 31; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
      g.fillStyle = '#040606'; g.fillRect(0, 0, W, H);
      g.filter = 'blur(14px)'; const gr = g.createRadialGradient(W / 2, H * .5, 10, W / 2, H * .5, H * .62);
      gr.addColorStop(0, '#6E7473'); gr.addColorStop(.7, '#3A3F3E'); gr.addColorStop(1, '#0A0D0D'); g.fillStyle = gr; g.beginPath(); g.ellipse(W / 2, H * .5, W * .36, H * .46, 0, 0, 7); g.fill();
      g.filter = 'blur(4px)'; g.strokeStyle = 'rgba(205,210,207,.5)'; g.lineWidth = 7;
      for (let i = 0; i < 6; i++) for (const s of [-1, 1]) { g.beginPath(); g.moveTo(W / 2, H * (.1 + i * .045)); g.quadraticCurveTo(W / 2 + s * W * .22, H * (.08 + i * .045), W / 2 + s * W * (.3 - i * .01), H * (.2 + i * .05)); g.stroke(); }
      g.filter = 'blur(8px)'; for (let i = 0; i < 9; i++) { g.fillStyle = `rgba(8,10,10,${.35 + rnd() * .3})`; g.beginPath(); g.ellipse(W * (.3 + rnd() * .4), H * (.3 + rnd() * .35), 14 + rnd() * 26, 10 + rnd() * 30, rnd() * 3, 0, 7); g.fill(); }
      g.filter = 'none'; g.fillStyle = '#8FA19D'; g.font = '20px sans-serif'; g.fillText('Phim giả, chỉ để thử giao diện · ' + (khoa || 'phim chính'), 16, H - 16);
      cv.toBlob(b => xong(b), 'image/png');
    });
  }
  const phim = async (token, cau) => {
    doc(); const t = tkTs(token), b = t && bai(t.ma_hv);
    if (!b || b.token !== token) throw Object.assign(new Error('Phiên không còn, nhập lại mã'), {ma: 401});
    if (b.tt === 'da_khoa' && !b.keo_dai || gio() > b.han + CF.an_han && b.han) throw Object.assign(new Error('Chưa có phim'), {ma: 423});
    if (cau && (!/^[a-z0-9_]{1,12}$/.test(cau) || !dotCau(b.dot).p2 || !/^f[1-5]$/.test(cau))) throw Object.assign(new Error('Không có phim này'), {ma: 404});
    await new Promise(r => setTimeout(r, 250 + Math.random() * 500));   // giả độ trễ mạng
    return cachePhim[cau || ''] || (cachePhim[cau || ''] = await veBlob(cau));
  };

  /* ---- hàm thí sinh ---- */
  const H = {
    ts_vao(d) {
      const g = gio(); if (!mayHopLe(d.may)) return L(400, 'Số máy không hợp lệ');
      const ma = maHv(d.ma_hv); if (!ma) return L(404, 'Không có mã học viên này (bản giả nhận HV0001 đến HV0040)');
      const b = bai(ma), k = dotHien(), mo = b && b.tt === 'da_khoa' && b.mo_lai && b.mo_lai.ma_vao === String(d.ma_vao);
      if (b && b.tt === 'da_khoa' && !mo) return L(409, 'Bài đã khóa');
      if (!k && !mo) return L(423, 'Đợt chưa mở');
      if (!mo && String(d.ma_vao) !== ST.dt[k].ma_vao) return L(403, 'Mã vào đợt không đúng');
      const may = pad2(d.may); if (mayBan(may, ma)) return L(409, 'Máy này đang có người khác');
      ST.ll[may] = g; const tk = ngau(24); ST.tam[tk] = {ma_hv: ma, may, dot: k, het: g + 120, mo: !!mo, tb: String(d.thiet_bi || '')};
      return {token: tk, ho_ten: hoTen(ma), ma_hv: ma};
    },
    ts_xac_nhan(d) {
      const g = gio(), t = ST.tam[d.token]; if (!t || t.het < g) return L(401, 'Phiên không còn, nhập lại mã');
      delete ST.tam[d.token]; if (!d.dung) return {trang_thai: 'huy'};
      const tk = ngau(24); let b = bai(t.ma_hv); ST.tk[tk] = {ma_hv: t.ma_hv, may: t.may};
      if (b && t.mo) {   // bài mở lại
        const m = b.mo_lai; b.tb = t.tb; b.tt = 'dang_lam'; b.token = tk; b.may = t.may; b.keo_dai = false; datMoc(b, g, g, [m.p0, m.p1, m.p2], [0, 2, 1].filter(k => [m.p0, m.p1, m.p2][k] > 0)); b.mo_lai = null; ghi('mo_lai_vao', {ma_hv: b.ma_hv, may: t.may});
        return {token: tk, trang_thai: 'dang_lam'};
      }
      /* cùng mã, cùng số máy, khác thiết bị: chờ giám thị duyệt (yêu cầu doi_may có may = may_cu); duyệt xong thiết bị cũ nhận lệnh ngắt */
      if (b && b.tb && t.tb && b.tb !== t.tb && b.may === t.may && ['da_vao', 'dang_lam'].includes(b.tt)) {
        const y = {id: ++ST.sdt, loai: 'doi_may', ma_hv: b.ma_hv, may: t.may, may_cu: b.may, dot: b.dot, token: tk, tb: t.tb, luc: g, tt: 'cho'}; ST.yc.push(y); ST.tk[tk].yc = y.id; ghi('yc_moi', {id: y.id, ma_hv: b.ma_hv, loai: 'doi_may'});
        return {token: tk, trang_thai: 'cho_duyet'};
      }
      if (b) { b.token = tk; b.may = t.may; b.tb = t.tb || b.tb; ghi('ts_tiep', {ma_hv: b.ma_hv, may: t.may}); return {token: tk, trang_thai: b.tt}; }
      const dt = ST.dt[t.dot];
      if (dt.tt === 'dang_lam') { const y = {id: ++ST.sdt, loai: 'vao_muon', ma_hv: t.ma_hv, may: t.may, dot: t.dot, token: tk, luc: g, tt: 'cho'}; ST.yc.push(y); ST.tk[tk].yc = y.id; ghi('yc_moi', {id: y.id, ma_hv: t.ma_hv}); return {token: tk, trang_thai: 'cho_duyet'}; }
      b = ST.bai[t.ma_hv] = moiBai(t.ma_hv, t.dot, t.may, tk); b.tb = t.tb; ghi('vao', {ma_hv: t.ma_hv, dot: t.dot, may: t.may});
      return {token: tk, trang_thai: 'da_vao'};
    },
    ts_tt(d) {
      const g = gio(); ngoaiTick(g);
      if (!d.token) { const k = dotHien(); return {gio: g, ma_buoi: 'XQ2627-GIA-LAP', dot: k ? {so: k, trang_thai: ST.dt[k].tt} : null,
        may_thi: 25, may_du_phong: ['26', '27'], may_dang_dung: []}; }   // như 0006: số máy cho trang chọn máy
      const info = tkTs(d.token); if (!info) return L(401, 'Phiên không còn, nhập lại mã');
      if (info.ngat) return {gio: g, lenh: 'ngat', ghi_chu: info.ngat};
      const r = {gio: g, ma_buoi: 'XQ2627-GIA-LAP', ma_hv: info.ma_hv, ho_ten: hoTen(info.ma_hv), may: info.may};
      const yc = info.yc && ST.yc.find(y => y.id === info.yc);
      if (yc && yc.tt === 'cho') return {...r, dot: {so: yc.dot, trang_thai: ST.dt[yc.dot].tt}, bai: {trang_thai: 'cho_duyet'}};
      if (yc && yc.tt === 'tu_choi') return {...r, lenh: 'ngat', ghi_chu: 'Giám thị chưa đồng ý cho vào. Hỏi giám thị.'};
      const b = bai(info.ma_hv); if (!b || b.token !== d.token) return L(401, 'Phiên không còn, nhập lại mã');
      ST.ll[b.may] = g;
      const p = b.p, den = k => p[k].den_muon.some(x => x.duyet === null);
      r.dot = {so: b.dot, trang_thai: ST.dt[b.dot].tt};
      r.bai = {trang_thai: b.tt, thu_tu: b.thu_tu, han0: b.han0, han: b.han, han2: b.han2, phan: b.tt === 'da_vao' ? null : phanCua(b, g), san_sang: !!b.san_sang_luc, co_phan_2: dotCau(b.dot).p2,
        pb0_nhan: p[0].pb, nhan0_luc: p[0].nhan_luc, den_muon0: den(0), pb_nhan: p[1].pb, nhan_luc: p[1].nhan_luc, den_muon: den(1), pb2_nhan: p[2].pb, nhan2_luc: p[2].nhan_luc, den_muon2: den(2)};
      const so = (x, mac) => /^\d+$/.test(String(x)) ? +x : mac, pbm = [so(d.pb0, 0), so(d.pb, 0), so(d.pb2, 0)];
      if (b.tt !== 'da_vao' && p.some((x, k) => x.pb > pbm[k])) { r.khoi_phuc = {pb: p[1].pb, tra_loi: p[1].tra_loi}; if (p[2].pb > pbm[2]) r.khoi_phuc.p2 = {pb: p[2].pb, tra_loi: p[2].tra_loi}; if (p[0].pb > pbm[0]) r.khoi_phuc.lt = {pb: p[0].pb, tra_loi: p[0].tra_loi}; }
      if (b.tt === 'da_khoa') { const ep = ST.xu_ly[b.may] >= (ST.dt[b.dot].khoa_luc || 0) && b.may in ST.xu_ly; if (p.every((x, k) => x.pb >= pbm[k]) || ep) { r.lenh = 'xoa_tam'; r.ep = !!ep; } }
      return r;
    },
    ts_goi(d) {
      const g = gio(), info = tkTs(d.token), b = info && bai(info.ma_hv);
      if (!b || b.token !== d.token) return L(401, 'Phiên không còn, nhập lại mã');
      if (b.tt === 'da_khoa' && !b.keo_dai || b.han && g > b.han + CF.an_han) return L(423, 'Chưa có phim');
      const dc = dotCau(b.dot);
      return {de: de1, de2: dc.p2 ? de2 : null, lt: ST.dt[b.dot].lt_bat ? lt : null, phim: [''].concat(dc.p2 ? de2.cau.map(c => c.id) : [])};
    },
    ts_san_sang(d) { const info = tkTs(d.token), b = info && bai(info.ma_hv); if (!b || b.token !== d.token) return L(401, 'Phiên không còn, nhập lại mã'); b.san_sang_luc = gio(); return {ok: true}; },
    ts_luu(d) {
      const g = gio(), info = tkTs(d.token), b = info && bai(info.ma_hv);
      if (!b || b.token !== d.token) return L(401, 'Phiên không còn, nhập lại mã');
      if (b.tt === 'da_vao') return L(423, 'Chưa bắt đầu');
      const k = d.phan === undefined ? 1 : +d.phan, dc = dotCau(b.dot), lt_ = ST.dt[b.dot].lt_bat;
      const vt = (b.thu_tu || []).indexOf(k);
      if (![0, 1, 2].includes(k) || k === 2 && !dc.p2 || vt < 0) return L(400, 'Đợt này không có phần ' + k);
      if (k === 0 && !lt_) return L(400, 'Đợt này không có phần lý thuyết');
      if (!Number.isInteger(d.pb) || d.pb < 1 || d.pb > 100000) return L(400, 'Số bản không hợp lệ');
      if (!d.tra_loi || typeof d.tra_loi !== 'object') return L(400, 'Bài làm không hợp lệ');
      if (vt > 0 && g < hanPhan(b, b.thu_tu[vt - 1]) - 5) return L(423, 'Phần này chưa mở');   // phần k nhận bản lưu từ mốc phần trước trừ 5 giây
      ST.ll[b.may] = g; const x = b.p[k], han = hanPhan(b, k);
      if (g > han + CF.an_han || b.tt === 'da_khoa' && !b.keo_dai) {
        if (d.pb <= x.pb) return {pb_nhan: x.pb, nhan_luc: x.nhan_luc};
        if (!x.den_muon.some(z => z.pb === d.pb)) { x.den_muon.push({pb: d.pb, tra_loi: d.tra_loi, luc: g, luc_uoc: d.luc_uoc, mat_tu: b.roi_tu, duyet: null}); ghi(['den_muon_lt', 'den_muon', 'den_muon2'][k], {ma_hv: b.ma_hv, pb: d.pb}); }
        return L(409, 'Bài đã gửi sau giờ, chờ Ban tổ chức duyệt', {den_muon: true});
      }
      if (d.pb > x.pb) { x.pb = d.pb; x.tra_loi = d.tra_loi; x.nhan_luc = g; x.luc_uoc = d.luc_uoc; ghi(['luu_lt', 'luu', 'luu2'][k], {ma_hv: b.ma_hv, pb: d.pb}); }
      if (d.cuoi && d.pb === x.pb) x.nhan_cuoi = true;
      return {pb_nhan: x.pb, nhan_luc: x.nhan_luc};
    },
    ts_su_kien(d) {
      const g = gio(), info = tkTs(d.token), b = info && bai(info.ma_hv);
      if (!b || b.token !== d.token) return L(401, 'Phiên không còn, nhập lại mã');
      if (!['roi', 'quay_lai'].includes(d.loai)) return L(400, 'Loại sự kiện không hợp lệ');
      if (b.tt !== 'dang_lam') return {};
      if (d.loai === 'roi') { b.roi_lan++; if (!b.roi_tu) b.roi_tu = g; } else if (b.roi_tu) { b.roi_giay += g - b.roi_tu; b.roi_tu = null; }
      b.roi_giay = Math.max(b.roi_giay, +d.tong_giay_may || 0); ghi('roi_man_hinh', {ma_hv: b.ma_hv, kieu: d.loai, ly_do: d.ly_do, tong_giay_may: d.tong_giay_may});
      return {};
    },
    nv_vao(d) {
      if (!PIN[d.vai]) return L(400, 'Vai không hợp lệ');
      if (String(d.pin) !== PIN[d.vai]) return L(403, 'PIN không đúng');
      const tk = ngau(24); ST.nv[tk] = {vai: d.vai, ten: d.ten || d.vai}; return {token: tk, vai: d.vai, ten: d.ten || d.vai};
    },

    /* ---- giám thị ---- */
    gt_tt(d) {
      const g = gio(); ngoaiTick(g); const x = tkNv(d.token), k = dotHien() || DOTS.map(c => c.so).find(s => ST.dt[s].tt === 'chua_mo') || null;
      const dots = DOTS.map(c => { const s = ST.dt[c.so]; return {so: c.so, ten: tenDot(c), nhom: c.nhom, gio: c.gio, trang_thai: s.tt, bat_dau: s.bat_dau, han: s.han, khoa_luc: s.khoa_luc, so_bai: Object.values(ST.bai).filter(b => b.dot === c.so).length, loi: [], lt_bat: !!s.lt_bat, co_lt: c.lt, thu_tu: thuTuDot(c.so)}; });
      const kh = dotHien(), s = kh && ST.dt[kh];
      const hien = kh ? {so: kh, trang_thai: s.tt, ma_vao: s.ma_vao, bat_dau: s.bat_dau, thu_tu: s.thu_tu || thuTuDot(kh), han0: s.han0, han: s.han, han2: s.han2, gia_han: s.gia_han || 0, lt_bat: !!s.lt_bat, giay_lt: CF.giay_lt, giay_lam: cfDot(kh).giay_lam, giay_phan_2: dotCau(kh).p2 ? cfDot(kh).giay_phan_2 : 0, an_han: CF.an_han} : null;
      const theoMay = {}; Object.values(ST.bai).forEach(b => { if (b.may && (b.dot === kh || b.keo_dai) && !(b.tt === 'da_khoa' && !b.keo_dai && b.dot !== kh)) theoMay[b.may] = b; });
      const ycMay = {}; ST.yc.filter(y => y.tt === 'cho').forEach(y => { ycMay[y.may] = y; });
      const luoi = []; let co = 0, san = 0;
      for (let m = 1; m <= 27; m++) {
        const may = pad2(m), b = theoMay[may], h = {may, tt: 'trong', ip: ''};
        if (b) {
          const lan = ST.ll[may]; h.ma_hv = b.ma_hv; h.ho_ten = hoTen(b.ma_hv); h.pb = b.p[1].pb; h.nhan_luc = b.p[1].nhan_luc; h.han = b.han; h.han2 = b.han2; h.thu_tu = b.thu_tu; h.gia_han = b.gia_han; h.roi_lan = b.roi_lan;
          h.roi_giay = Math.round(roiGiay(b, g)); h.dang_roi = !!b.roi_tu; h.vuot_nguong = h.roi_giay > CF.nguong; h.san_sang = !!b.san_sang_luc; h.keo_dai = b.keo_dai;
          h.phan = b.tt === 'dang_lam' ? (g < b.han + CF.an_han ? phanCua(b, g) : 'het') : null; h.nhan_cuoi2 = b.p[phanCuoi(b)].nhan_cuoi; h.den_muon = b.p.reduce((a, p) => a + p.den_muon.filter(z => z.duyet === null).length, 0);
          h.tt = b.tt; if (b.tt === 'dang_lam' && g > b.han) h.tt = h.nhan_cuoi2 ? 'da_nhan_cuoi' : 'het_gio';
          if (['da_vao', 'dang_lam'].includes(b.tt) && (!lan || g - lan > 15)) { h.tt = 'mat_ket_noi'; h.mat_giay = lan ? Math.round(g - lan) : null; }
          if (b.dot === kh && b.tt === 'da_vao') { co++; if (b.san_sang_luc) san++; }
        } else if (ycMay[may]) Object.assign(h, {ma_hv: ycMay[may].ma_hv, ho_ten: hoTen(ycMay[may].ma_hv), tt: 'cho_duyet'});
        else { const t = Object.values(ST.tam).find(z => z.may === may && z.het > g); if (t) Object.assign(h, {ma_hv: t.ma_hv, ho_ten: hoTen(t.ma_hv), tt: 'cho_xac_nhan'}); }
        h.can_xu_ly = false; luoi.push(h);
      }
      const keo = Object.values(ST.bai).filter(b => b.keo_dai && b.tt === 'dang_lam').map(b => ({dot: b.dot, may: b.may, ma_hv: b.ma_hv, ho_ten: hoTen(b.ma_hv), han: b.han}));
      const yeu_cau = ST.yc.filter(y => y.tt === 'cho').map(y => ({id: y.id, loai: y.loai, ma_hv: y.ma_hv, ho_ten: hoTen(y.ma_hv), may: y.may, may_cu: y.may_cu || null, dot: y.dot, luc: y.luc}));
      const ai = ST.dk && ST.nv[ST.dk];
      return {gio: g, buoi: 'XQ2627-GIA-LAP', dot_hien: hien, dots, luoi, yeu_cau, chua_vao: [], dk: {ai: ai ? ai.ten : null, la_toi: ST.dk === d.token}, san_sang: kh ? {so: kh, co_nguoi: co, san_sang: san} : null, nguong_roi_giay: CF.nguong, keo_dai: keo};
    },
    gt_lenh(d) {
      const g = gio(); ngoaiTick(g); const nv = tkNv(d.token), l = d.lenh;
      if (l === 'nhan_dk') { ST.dk = d.token; return {ok: true}; }
      if (ST.dk && ST.dk !== d.token) return L(409, 'Máy giám thị khác đang giữ quyền điều khiển', {can_nhan_dk: true});
      if (!ST.dk) ST.dk = d.token;   // chưa ai giữ quyền: người gọi đầu tiên nhận
      const dc = dotCau(d.dot), s = dc && ST.dt[d.dot];
      if (l === 'dat_lt') {
        if (s.tt !== 'chua_mo') return L(409, 'Đợt đã mở, không đổi được phần lý thuyết'); if (!dc.lt) return L(409, 'Đợt này chưa gán đề lý thuyết');
        s.lt_bat = !!d.bat; ghi('dat_lt', {dot: d.dot, bat: s.lt_bat, ai: nv.ten}); return {ok: true};
      }
      if (l === 'mo_vao') {
        if (s.tt !== 'chua_mo') return L(409, 'Đợt không ở trạng thái chưa mở'); if (dotHien()) return L(409, 'Còn đợt khác đang mở');
        Object.assign(s, {tt: 'mo_vao', ma_vao: String(Math.floor(100000 + Math.random() * 900000)), mo_luc: g}); ghi('mo_vao', {dot: d.dot, ma_vao: s.ma_vao, ai: nv.ten}); return {ok: true};
      }
      if (l === 'bat_dau') {
        if (s.tt !== 'mo_vao') return L(409, 'Đợt không ở trạng thái mở vào');
        const chua = Object.values(ST.bai).filter(b => b.dot === d.dot && b.tt === 'da_vao' && !b.san_sang_luc).map(b => b.may);
        if (chua.length && !d.xac_nhan) return L(409, 'Còn máy chưa báo sẵn sàng: ' + chua.join(', '), {chua_san_sang: chua, can_xac_nhan: true});
        s.tt = 'dang_lam'; s.bat_dau = g; const tmp = {dot: d.dot}; datMoc(tmp, g, g); Object.assign(s, {thu_tu: tmp.thu_tu, han0: tmp.han0, han: tmp.han, han2: tmp.han2});
        Object.values(ST.bai).filter(b => b.dot === d.dot).forEach(b => { b.tt = 'dang_lam'; datMoc(b, g, g); }); ghi('bat_dau', {dot: d.dot, han0: s.han0, han: s.han, han2: s.han2, ai: nv.ten}); return {ok: true};
      }
      if (l === 'khoa_dot') {
        if (s.tt !== 'dang_lam') return L(409, 'Đợt không ở trạng thái đang làm');
        const ds = Object.values(ST.bai).filter(b => b.dot === d.dot && b.tt === 'dang_lam'), keo = [];
        for (const b of ds) {
          if (g > b.han + CF.an_han) { if (!b.p[phanCuoi(b)].nhan_cuoi && !d.xac_nhan) return L(409, 'Máy ' + b.may + ' chưa báo nhận bản cuối', {chua_nhan: [b.may], can_xac_nhan: true}); continue; }
          if (+b.may > 25) keo.push(b); else return L(409, `Máy ${b.may} còn làm tới ${APPH(b.han + CF.an_han)}. Đổi người này sang máy dự phòng rồi khóa đợt`);
        }
        if (keo.length && !d.xac_nhan_keo_dai) return L(409, 'Có bài sẽ được giữ lại làm tiếp ở máy dự phòng.', {keo_dai: keo.map(b => ({may: b.may, ma_hv: b.ma_hv, ho_ten: hoTen(b.ma_hv), han: b.han})), can_xac_nhan: true});
        s.tt = 'da_khoa'; s.khoa_luc = g; ds.forEach(b => { if (keo.includes(b)) b.keo_dai = true; else b.tt = 'da_khoa'; });
        Object.values(ST.bai).filter(b => b.dot === d.dot && b.tt === 'da_vao').forEach(b => { b.tt = 'da_khoa'; }); ghi('khoa_dot', {dot: d.dot, keo_dai: keo.map(b => b.ma_hv), ai: nv.ten}); return {ok: true};
      }
      if (l === 'gia_han' || l === 'gia_han_dot') {
        const them = 60 * (+d.phut || 0) / K; if (!(d.phut >= 1) || !String(d.ly_do || '').trim()) return L(400, 'Cần số phút và lý do');
        const dich = l === 'gia_han' ? [bai(d.bai)].filter(Boolean) : Object.values(ST.bai).filter(b => b.dot === d.dot && b.tt === 'dang_lam');
        if (!dich.length) return L(404, 'Không có bài');
        let qua = false; const dt = l === 'gia_han_dot' ? ST.dt[d.dot] : null;
        if (dt && dt.tt !== 'dang_lam') return L(409, 'Đợt không ở trạng thái đang làm');
        const hanCu = dt ? dt.han : dich[0].han; if (d.han_cu && Math.abs(d.han_cu - hanCu) > 1) return L(409, 'Giờ đã thay đổi, tải lại rồi gia hạn');
        /* bản 0.4: dời mốc của phần đang làm và mọi phần sau; đang ở ân hạn hay sau mốc cuối thì chỉ dời mốc cuối */
        const doiMoc = (x, ds) => { const i = ds.findIndex(k => g < hanPhan(x, k)), tu = i < 0 ? ds.length - 1 : i; ds.slice(tu).forEach(k => { x[['han0', 'han', 'han2'][k]] += them; }); };
        for (const b of dich) {
          doiMoc(b, b.thu_tu); b.gia_han += them;
          if (b.han + CF.an_han > ST.dt[b.dot].bat_dau + b.thu_tu.reduce((a, k) => a + giayPhan(b.dot, k), 0) + 180 / K) qua = true;
        }
        if (dt) { doiMoc(dt, dt.thu_tu); dt.gia_han = (dt.gia_han || 0) + them; }
        ghi(l, {ma_hv: d.bai, dot: d.dot, them, ly_do: d.ly_do, ai: nv.ten}); return {ok: true, qua_phut_21: qua};
      }
      if (l === 'duyet') {
        const y = ST.yc.find(z => z.id === d.yeu_cau && z.tt === 'cho'); if (!y) return L(404, 'Không có yêu cầu này');
        if (!d.dong_y) { y.tt = 'tu_choi'; ghi('duyet', {yc: y.id, dong_y: false, ai: nv.ten}); return L(409, 'Đã từ chối yêu cầu'); }
        if (y.loai === 'doi_may') {   // bài chuyển sang thiết bị mới, thiết bị cũ bị ngắt
          const bc = bai(y.ma_hv); if (!bc) return L(404, 'Không có bài'); y.tt = 'dong_y';
          if (ST.tk[bc.token]) ST.tk[bc.token].ngat = 'Bài đã chuyển sang thiết bị khác';
          bc.token = y.token; bc.tb = y.tb; ghi('duyet', {yc: y.id, dong_y: true, ai: nv.ten}); return {ok: true};
        }
        y.tt = 'dong_y'; const b = ST.bai[y.ma_hv] = moiBai(y.ma_hv, y.dot, y.may, y.token); b.tt = 'dang_lam'; datMoc(b, g, d.gio_rieng ? g : ST.dt[y.dot].bat_dau);
        if (!d.gio_rieng) { const t = ST.dt[y.dot]; b.thu_tu = t.thu_tu; b.han0 = t.han0; b.han = t.han; b.han2 = t.han2; } ghi('duyet', {yc: y.id, dong_y: true, gio_rieng: !!d.gio_rieng, ai: nv.ten}); return {ok: true};
      }
      if (l === 'da_xu_ly_tam') { ST.xu_ly[d.may] = g; return {ok: true}; }
      return L(400, 'Lệnh không hợp lệ');
    },

    /* ---- quản lý ---- */
    ql_tt(d) {
      tkNv(d.token, 'quan_ly'); ngoaiTick(gio());
      return {gio: gio(), loi: [], canh_bao: ['Đang dùng máy chủ giả (gia_lap.js): dữ liệu chỉ nằm trong trình duyệt này, không có gì lên Supabase.'],
        dots: DOTS.map(c => ({so: c.so, ten: tenDot(c), de: 'TH' + c.so, cau: c.p2 ? 'CP' + c.so : null, lt: c.lt ? 'LT' + c.so : null, trang_thai: ST.dt[c.so].tt, bat_dau: ST.dt[c.so].bat_dau, khoa_luc: ST.dt[c.so].khoa_luc,
          so_bai: Object.values(ST.bai).filter(b => b.dot === c.so).length, so_muon: Object.values(ST.bai).filter(b => b.dot === c.so).reduce((a, b) => a + b.p.reduce((z, p) => z + p.den_muon.filter(x => x.duyet === null).length, 0), 0)})),
        so_bai: Object.keys(ST.bai).length, so_den_muon: Object.values(ST.bai).reduce((a, b) => a + b.p.reduce((z, p) => z + p.den_muon.filter(x => x.duyet === null).length, 0), 0), n_nhat_ky: ST.n};
    },
    ql_den_muon(d) {
      tkNv(d.token, 'quan_ly'); const ds = [];
      Object.values(ST.bai).forEach(b => b.p.forEach((p, k) => { const m = p.den_muon.filter(x => x.duyet === null).sort((a, c) => c.pb - a.pb)[0]; if (m) ds.push({ma_hv: b.ma_hv, may: b.may, dot: b.dot, phan: k, pb: m.pb, luc: m.luc, mat_tu: m.mat_tu, so_cu: p.den_muon.filter(x => x.duyet === null).length - 1, pb_dang_co: p.pb, tre_giay: Math.max(0, Math.round(m.luc - hanPhan(b, k)))}); }));
      return {ds};
    },
    ql_danh_sach(d) { tkNv(d.token, 'quan_ly'); if (!(d.nhom >= 1 && d.nhom <= 8)) return L(400, 'Nhóm không hợp lệ'); return {nhom: d.nhom, ds: Array.from({length: 10}, (_, i) => { const ma = 'HV' + String((d.nhom - 1) * 10 + i + 1).padStart(4, '0'); return {may: pad2(i + 1), ma_hv: ma, ho_ten: hoTen(ma)}; })}; },
    ql_nhat_ky(d) { tkNv(d.token, 'quan_ly'); const tu = +d.tu || 0, ds = ST.nk.filter(x => x.n > tu).slice(0, 200); return {dong: ds, tong: ST.n}; },
    ql_lenh(d) {
      const g = gio(), nv = tkNv(d.token, 'quan_ly'), l = d.lenh;
      if (l === 'mo_lai_bai') {
        const b = bai(String(d.ma_hv || '').toUpperCase()); if (!b) return L(404, 'Không có bài của mã này'); if (b.tt !== 'da_khoa') return L(409, 'Bài này chưa khóa, không cần mở lại');
        const p0 = +d.phut_0 || 0, p1 = +d.phut_1 || 0, p2 = +d.phut_2 || 0; if (!(p0 + p1 + p2 > 0)) return L(400, 'Cần ít nhất một số phút lớn hơn 0'); if (!String(d.ly_do || '').trim()) return L(400, 'Cần lý do');
        b.mo_lai = {ma_vao: String(Math.floor(100000 + Math.random() * 900000)), p0: 60 * p0 / K, p1: 60 * p1 / K, p2: 60 * p2 / K}; ghi('mo_lai', {ma_hv: b.ma_hv, phut_0: p0, phut_1: p1, phut_2: p2, ly_do: d.ly_do, ai: nv.ten}); return {ok: true, ma_vao: b.mo_lai.ma_vao};
      }
      if (l === 'duyet_den_muon') {
        const b = bai(d.bai), x = b && b.p[+d.phan]; if (!x) return L(404, 'Không có bài'); const m = x.den_muon.find(z => z.pb === d.pb && z.duyet === null); if (!m) return L(404, 'Không có bản này');
        m.duyet = !!d.dong_y; if (d.dong_y && m.pb > x.pb) { x.pb = m.pb; x.tra_loi = m.tra_loi; x.nhan_luc = g; x.nhan_cuoi = true; } x.den_muon.forEach(z => { if (z.duyet === null && z.pb <= m.pb) z.duyet = false; });
        ghi(['duyet_den_muon_lt', 'duyet_den_muon', 'duyet_den_muon2'][+d.phan], {ma_hv: b.ma_hv, pb: d.pb, dong_y: !!d.dong_y}); return {ok: true};
      }
      if (l === 'nap_tep_bai') {
        const t = d.tep || {}, b = bai(t.ma_hv); if (!t.ma_hv || !t.tra_loi && !t.lt && !t.p2) return L(400, 'Tệp không đúng dạng');
        if (!b || b.token !== t.token) { if (!d.tao_bai) return L(409, 'Máy chủ chưa có bài khớp với tệp này. Tạo bài đã khóa từ tệp?', {can_tao_bai: true}); const nb = ST.bai[t.ma_hv] = moiBai(t.ma_hv, dotHien() || 1, t.may || '', t.token); nb.tt = 'da_khoa'; nb.thu_tu = [1]; nb.han0 = nb.han = nb.han2 = 0; ghi('bai_tu_tep', {ma_hv: t.ma_hv}); }
        const bb = bai(t.ma_hv), kq = {ok: true};
        [[0, t.lt], [1, {pb: t.pb, tra_loi: t.tra_loi, luc_uoc: t.luc_uoc}], [2, t.p2]].forEach(([k, q]) => {
          if (!q || !q.pb) { kq['phan_' + k] = 'tệp không có phần này'; return; } const x = bb.p[k];
          if (q.luc_uoc > hanPhan(bb, k) + 0.5 && hanPhan(bb, k)) kq['phan_' + k] = 'làm sau hạn của phần'; else if (q.pb <= x.pb) kq['phan_' + k] = `máy chủ đã có bản ${x.pb}, mới hơn hoặc bằng`;
          else { x.pb = q.pb; x.tra_loi = q.tra_loi; x.nhan_luc = g; x.nhan_cuoi = true; kq['phan_' + k] = 'nhan'; ghi(['nap_tep_bai_lt', 'nap_tep_bai', 'nap_tep_bai2'][k], {ma_hv: bb.ma_hv}); }
        }); return kq;
      }
      if (l === 'xoa_bai_thu') { const so = Object.keys(ST.bai).length; ST.bai = {}; ST.tk = {}; ghi('xoa_bai_thu', {so_bai: so, ai: nv.ten}); return {so_bai: so}; }
      return L(400, 'Lệnh không hợp lệ');
    }
  };
  const APPH = t => new Date(t * 1000).toLocaleTimeString('vi-VN', {hour: '2-digit', minute: '2-digit', second: '2-digit'});
  const goi = async (ten, than) => {
    if (!H[ten]) return L(404, 'Hàm không có: ' + ten);
    await new Promise(r => setTimeout(r, 30 + Math.random() * 90));   // giả độ trễ mạng
    doc();
    try { const r = H[ten](than || {}); luu(); return JSON.parse(JSON.stringify(r)); }
    catch (e) { if (e && e.ma) { luu(); return e; } throw e; }
  };
  window.GIA_LAP = {goi, phim, ghiChuPin: `Chế độ giả lập: PIN giám thị ${PIN.giam_thi}, PIN quản lý ${PIN.quan_ly}. Mã học viên HV0001 đến HV0040.${K > 1 ? ' Đồng hồ nhanh gấp ' + K + ' lần.' : ''}`, K, CF};
})();
