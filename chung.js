/* Hàm dùng chung của app thi trên mạng. Gọi hàm Supabase qua POST /rest/v1/rpc/<tên> (O0 mục 4). Không dùng cookie. */
'use strict';
const APP = (() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const h2 = n => String(n).padStart(2, '0');
  const hhmm = t => t ? new Date(t * 1000).toLocaleTimeString('vi-VN', {hour: '2-digit', minute: '2-digit'}) : '';
  const hhmmss = t => t ? new Date(t * 1000).toLocaleTimeString('vi-VN', {hour: '2-digit', minute: '2-digit', second: '2-digit'}) : '';
  const P = new URLSearchParams(location.search);
  /* Đường dẫn sang trang khác, giữ ?du_an, ?gia_lap, ?nhanh. */
  const lienKet = (trang, them = {}) => {
    const u = new URLSearchParams(them);
    ['du_an', 'gia_lap', 'nhanh'].forEach(k => { if (P.get(k)) u.set(k, P.get(k)); });
    return trang + (u.toString() ? '?' + u : '');
  };

  /* ---- mascot: 6 nhà × 2 kiểu (_n mặt cười, _h ngạc nhiên) ---- */
  const NHA = {seiryu: '#2A78B0', suzaku: '#D4513A', byakko: '#8A95A6', genbu: '#3B8A59', kirin: '#DB739F', kois: '#7766D1'};
  const mas = (ten, px) => `<div class="ring" style="--c:${NHA[ten.split('_')[0]]};width:${px}px;height:${px}px"><img alt="" src="img/mascot/${ten}.webp"></div>`;

  /* ---- không để từ ghép tiếng Việt xuống hàng: thay khoảng trắng trong cụm bằng khoảng trắng không ngắt ---- */
  const CUM = ['màn hình', 'toàn màn hình', 'giám thị', 'Giám thị', 'học viên', 'cửa sổ', 'đọc phim', 'lý thuyết', 'Lý thuyết', 'máy chủ', 'họ tên', 'mã vào đợt', 'Mã vào đợt', 'Mã học viên', 'đồng hồ',
    'thông báo', 'kết nối', 'Mất kết nối', 'Bài kéo dài', 'có phim', 'tự đọc phim', 'Câu tự đọc phim', 'Chờ giám thị', 'Tôi đã hiểu', 'Đúng là tôi', 'Không phải tôi', 'Đã tải', 'Đang tải',
    'Đã sẵn sàng', 'Chờ hiệu lệnh', 'Chờ đợt', 'Câu trước', 'Câu sau', 'Phóng to', 'Thu nhỏ', 'Đảo màu', 'Đánh dấu', 'Đặt lại', 'Độ sáng', 'Tương phản', 'Xuất bài', 'Vào đợt', 'Vào lại',
    'phân vân', 'Ghi chú', 'Tô màu', 'thiết bị', 'số dấu', 'Mở vào', 'Bắt đầu', 'Khóa đợt', 'cả CLB', 'bài làm', 'Bài làm', 'hết giờ', 'Hết giờ', 'gia hạn', 'Gia hạn', 'bản đến muộn', 'bài tạm', 'Phần \\d/\\d', 'Máy \\d+', 'Đợt \\d+', 'Câu \\d+', 'nhóm \\d+'];
  const RE = new RegExp('(' + [...CUM].sort((a, b) => b.length - a.length).join('|') + ')', 'g');
  const giuTu = root => {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) {
      if (n.parentNode && /^(SCRIPT|STYLE|TEXTAREA|INPUT)$/.test(n.parentNode.nodeName)) continue;
      if (RE.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(RE, m => m.replace(/ /g, ' '));
      RE.lastIndex = 0;
    }
  };
  const tuGiuTu = root => { let cho = false; new MutationObserver(() => { if (cho) return; cho = true; requestAnimationFrame(() => { cho = false; giuTu(root); }); }).observe(root, {childList: true, subtree: true}); giuTu(root); };

  /* ---- thương hiệu (logo, tên CLB) và bộ giao diện sáng/tối ---- */
  const thuongHieu = () => `<span class="brand" aria-label="CLB Ngoại khoa Trưng Vương"><img class="lg lg-t" src="img/logo_trang.png" alt="" width="34" height="36"><img class="lg lg-s" src="img/logo_mau.png" alt="" width="34" height="36"><span class="brand-ten">CLB Ngoại khoa Trưng Vương</span></span>`;
  const KEY_GD = 'xq_giao_dien';
  let gdTam = '';   // không ghi được localStorage (InPrivate) thì nhớ tạm trong trang
  const layGD = () => { try { const v = localStorage.getItem(KEY_GD); return v === 'sang' || v === 'toi' ? v : ''; } catch (e) { return gdTam; } };
  const nutGD = () => `<div class="seg" role="group" aria-label="Giao diện"><button type="button" data-gd="sang">Sáng</button><button type="button" data-gd="toi">Tối</button></div>`;
  /* macDinh: bộ dùng khi thí sinh chưa chọn ('sang' hay 'toi'). Trả bộ đang áp dụng. */
  function apGD(macDinh) {
    const v = layGD() || macDinh;
    document.documentElement.classList.toggle('sang', v === 'sang');
    $$('[data-gd]').forEach(b => { const on = b.dataset.gd === v; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); });
    return v;
  }
  const chonGD = v => { gdTam = v; try { localStorage.setItem(KEY_GD, v); } catch (e) { /* bỏ qua */ } };

  /* ---- mã thiết bị: ngẫu nhiên 16 ký tự hex, mỗi trình duyệt một mã, để máy chủ nhận ra hai thiết bị cùng vào một bài ---- */
  let tbTam = '';
  const thietBi = () => {
    try { let v = localStorage.getItem('xq_thiet_bi'); if (!/^[0-9a-f]{16}$/.test(v || '')) { v = tbMoi(); localStorage.setItem('xq_thiet_bi', v); } return v; }
    catch (e) { return tbTam || (tbTam = tbMoi()); }   // không lưu được: giữ trong bộ nhớ trang
  };
  const tbMoi = () => { const b = new Uint8Array(8); (window.crypto || {getRandomValues: x => x.forEach((_, i) => { x[i] = Math.random() * 256; })}).getRandomValues(b); return [...b].map(x => x.toString(16).padStart(2, '0')).join(''); };

  /* ---- gọi hàm ---- */
  const CHAM = 'Mạng chậm, máy chủ chưa trả lời. App vẫn đang chờ, đừng bấm lại.';
  const loiMang = (gui, het) => Object.assign(new Error(het ? 'Máy chủ chưa trả lời sau 20 giây. Kiểm tra mạng rồi thử lại.'
    : gui ? 'Chưa gửi được: máy không nối được máy chủ. Kiểm tra mạng.' : 'Không nối được máy chủ. Kiểm tra mạng.'), {ma: 0});
  /* api('ts_tt', {…}) → kết quả; lỗi nghiệp vụ (có "ma") ném Error có e.ma, e.du. tuyChon: im (không báo chậm, không báo "đang gửi"), chiPhi (ms), giu (keepalive: gửi xong cả khi trang bị ẩn, thân ≤ 64 KB) */
  async function api(ten, than = {}, tuyChon = {}) {
    const ctl = typeof AbortController === 'function' ? new AbortController() : null;
    const het = ctl && setTimeout(() => ctl.abort(), tuyChon.chiPhi || 20000);
    let daBaoCham = false;
    const cham = !tuyChon.im && setTimeout(() => { daBaoCham = true; bao(CHAM, 'cho', true); }, 3000);
    let d;
    try {
      if (window.GIA_LAP) d = await window.GIA_LAP.goi(ten, than);
      else {
        const CH = window.CAU_HINH;
        if (!CH || !CH.url) throw Object.assign(new Error('Chưa cài địa chỉ máy chủ cho dự án này (cau_hinh.js).'), {ma: 0});
        const r = await fetch(`${CH.url}/rest/v1/rpc/${ten}`, {method: 'POST', headers: {'Content-Type': 'application/json', apikey: CH.khoa}, body: JSON.stringify({d: than}), signal: ctl ? ctl.signal : undefined, keepalive: !!tuyChon.giu});
        if (!r.ok) throw Object.assign(new Error('Lỗi máy chủ'), {ma: 500});
        d = await r.json();
      }
    } catch (e) {
      if (e && (e.ma === 0 || e.ma === 500) && e.message && !/Failed to fetch|NetworkError|Load failed/.test(e.message)) throw e;
      throw loiMang(true, e && e.name === 'AbortError');
    } finally {
      clearTimeout(het); clearTimeout(cham);
      if (daBaoCham) tatBao(CHAM);
    }
    if (d && typeof d === 'object' && d.ma) { const e = new Error(d.loi || ('Lỗi ' + d.ma)); e.ma = d.ma; e.du = d; throw e; }
    return d;
  }
  /* Phim: trả Blob. Mã HTTP lỗi → Error có e.ma (401, 404, 423). */
  async function tsPhim(token, cau = '') {
    if (window.GIA_LAP) return window.GIA_LAP.phim(token, cau);
    const CH = window.CAU_HINH;
    if (!CH || !CH.url) throw Object.assign(new Error('Chưa cài địa chỉ máy chủ cho dự án này (cau_hinh.js).'), {ma: 0});
    const ctl = new AbortController(), het = setTimeout(() => ctl.abort(), 60000);
    let r;
    try {
      r = await fetch(`${CH.url}/rest/v1/rpc/ts_phim`, {method: 'POST', headers: {'Content-Type': 'application/json', apikey: CH.khoa, Accept: 'application/octet-stream'}, body: JSON.stringify({token, cau}), signal: ctl.signal});
    } catch (e) { throw loiMang(false, e && e.name === 'AbortError'); } finally { clearTimeout(het); }
    if (!r.ok) { throw Object.assign(new Error({401: 'Phiên không còn, nhập lại mã', 404: 'Không có phim này', 423: 'Chưa có phim'}[r.status] || 'Lỗi máy chủ'), {ma: r.status}); }
    return r.blob();
  }

  /* Giờ máy chủ: lech = giờ máy chủ − (lúc gửi + lúc nhận)/2, trung vị 5 lần gần nhất (đồng hồ máy thi nhảy một lần không kéo lệch). */
  const dsLech = [];
  const trungVi = ds => { const s = [...ds].sort((a, b) => a - b), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };
  const bayGio = () => Date.now() / 1000 + (dsLech.length ? trungVi(dsLech) : 0);
  function ghiGio(gio, t0, t1) { dsLech.push(gio - (t0 + t1) / 2000); if (dsLech.length > 5) dsLech.shift(); }
  const dinh = c => { const am = c < 0; c = Math.abs(Math.ceil(c)); return (am ? '+' : '') + Math.floor(c / 60) + ':' + h2(c % 60); };

  function bao(chu, loai = '', giu = false) {
    let t = $('#bao-nhanh');
    if (!t) { t = document.createElement('div'); t.id = 'bao-nhanh'; t.setAttribute('role', 'status'); document.body.append(t); }
    t.textContent = chu; t.className = 'hien ' + loai;
    clearTimeout(t._h);
    if (!giu) t._h = setTimeout(() => { t.className = loai; }, loai === 'loi' ? 6000 : 4000);
  }
  /* giuTu đổi khoảng trắng trong cụm từ ghép thành khoảng trắng không ngắt, nên so sánh sau khi đổi lại */
  function tatBao(chu) { const t = $('#bao-nhanh'); if (t && t.textContent.replace(/\u00a0/g, '\u0020') === chu) { clearTimeout(t._h); t.className = ''; } }

  /* Nút gửi có báo: bấm là đổi thành "Đang gửi…" và khóa tới khi có trả lời. */
  const dangGui = new Set();
  const nutGui = (khoa, lop, nhan, them = '') => `<button class="nut ${lop}" data-gui="${khoa}" data-chu="${esc(nhan)}"${dangGui.has(khoa) ? ' disabled' : ''} ${them}>${dangGui.has(khoa) ? 'Đang gửi…' : esc(nhan)}</button>`;
  async function guiCoBao(khoa, viec) {
    if (dangGui.has(khoa)) throw Object.assign(new Error('Đang gửi, chờ máy chủ nhận. Không cần bấm lại.'), {cho: true});
    dangGui.add(khoa);
    const nut = () => $$(`[data-gui="${khoa}"]`);
    nut().forEach(x => { x.disabled = true; x.textContent = 'Đang gửi…'; });
    bao('Đang gửi, chờ máy chủ nhận…', 'cho', true);
    try { return await viec(); }
    finally { dangGui.delete(khoa); nut().forEach(x => { x.disabled = false; x.textContent = x.dataset.chu; }); tatBao('Đang gửi, chờ máy chủ nhận…'); }
  }

  /* ---- nhân viên: PIN, token (lưu localStorage, không cookie) ---- */
  const kT = vai => 'xq_tk_' + vai;
  const layTk = vai => { try { return localStorage.getItem(kT(vai)) || ''; } catch (e) { return ''; } };
  const datTk = (vai, t) => { try { t ? localStorage.setItem(kT(vai), t) : localStorage.removeItem(kT(vai)); } catch (e) { /* bỏ qua */ } };
  let TK = '';
  const THU = {giam_thi: 'gt_tt', quan_ly: 'ql_tt'};
  /* Thử token đã lưu bằng gt_tt/ql_tt; không được thì hiện ô nhập PIN trong host. khiVao(token) khi đã vào. */
  async function canPin(host, vai, khiVao, {ten = false, tieuDe = ''} = {}) {
    for (const v of [vai, 'quan_ly'].filter(x => layTk(x))) {
      try { await api(THU[v], {token: layTk(v)}, {im: true}); TK = layTk(v); khiVao(TK); return; }
      catch (e) { if (e.ma === 401 || e.ma === 403) datTk(v, ''); else if (e.ma === 0) { TK = layTk(v); khiVao(TK); return; } else datTk(v, ''); }
    }
    host.innerHTML = `<div class="mid"><div class="card" style="width:min(560px,92vw)"><div style="display:flex;gap:22px;align-items:center;margin-bottom:12px">${mas('byakko_n', 96)}<h1 class="ttl" style="margin:0">${esc(tieuDe)}</h1></div>
      ${ten ? '<label>Tên người dùng<input id="p-ten" autocomplete="off" value="' + esc(localStorage.getItem('xq_ten') || '') + '"></label>' : ''}
      <label>PIN<input id="p-pin" type="password" inputmode="numeric" autocomplete="off"></label>
      <p id="p-loi" class="mau-do" role="alert"></p>${window.GIA_LAP ? `<p class="nho">${esc(window.GIA_LAP.ghiChuPin)}</p>` : ''}<button class="nut" id="p-vao" type="button">Vào</button></div></div>`;
    const vaoDi = async () => {
      try {
        const r = await api('nv_vao', {vai, pin: $('#p-pin').value, ten: ten ? $('#p-ten').value : ''});
        if (ten) localStorage.setItem('xq_ten', $('#p-ten').value);
        datTk(vai, r.token); TK = r.token; khiVao(r.token);
      } catch (e) { $('#p-loi').textContent = e.message; }
    };
    $('#p-vao').onclick = vaoDi;
    $('#p-pin').onkeydown = e => { if (e.key === 'Enter') vaoDi(); };
    $('#p-pin').focus();
  }
  /* Gọi hàm nhân viên kèm token. */
  const nv = (ten, than = {}, tuyChon) => api(ten, {token: TK, ...than}, tuyChon);

  /* Hộp thoại nhỏ: hỏi số phút, lý do… Trả object hoặc null. */
  function hoi(tieuDe, truong, {ok = 'Đồng ý', ghiChu = ''} = {}) {
    return new Promise(xong => {
      const l = document.createElement('div');
      l.className = 'lop-phu';
      l.innerHTML = `<div class="hop" role="dialog" aria-modal="true" aria-label="${esc(tieuDe)}"><h3>${esc(tieuDe)}</h3>${ghiChu ? `<p class="nho">${esc(ghiChu)}</p>` : ''}${truong.map(t => `<label>${esc(t.nhan)}<input data-k="${t.k}" type="${t.kieu || 'text'}" value="${esc(t.mac_dinh ?? '')}"></label>`).join('')}
        <div class="ngang"><button class="nut nho" data-ok type="button">${esc(ok)}</button><button class="nut nho phu" data-huy type="button">Thôi</button></div></div>`;
      document.body.append(l); giuTu(l);
      const dong = v => { l.remove(); xong(v); };
      l.querySelector('[data-huy]').onclick = () => dong(null);
      l.querySelector('[data-ok]').onclick = () => dong(Object.fromEntries([...l.querySelectorAll('input')].map(i => [i.dataset.k, i.type === 'number' ? +i.value : i.value])));
      (l.querySelector('input') || l.querySelector('[data-ok]')).focus();
    });
  }
  /* Hỏi xác nhận (thay confirm của trình duyệt). Trả true/false. */
  function xacNhan(tieuDe, chu, ok = 'Đồng ý') {
    return new Promise(xong => {
      const l = document.createElement('div');
      l.className = 'lop-phu';
      l.innerHTML = `<div class="hop" role="alertdialog" aria-modal="true" aria-label="${esc(tieuDe)}"><h3>${esc(tieuDe)}</h3><p style="white-space:pre-line">${esc(chu)}</p>
        <div class="ngang"><button class="nut nho vang" data-ok type="button">${esc(ok)}</button><button class="nut nho phu" data-huy type="button">Thôi</button></div></div>`;
      document.body.append(l); giuTu(l);
      const dong = v => { l.remove(); xong(v); };
      l.querySelector('[data-huy]').onclick = () => dong(false);
      l.querySelector('[data-ok]').onclick = () => dong(true);
      l.querySelector('[data-huy]').focus();
    });
  }
  return {$, $$, esc, h2, hhmm, hhmmss, api, tsPhim, bayGio, ghiGio, dinh, bao, tatBao, nutGui, guiCoBao, layTk, datTk, canPin, nv, hoi, xacNhan, mas, giuTu, tuGiuTu, lienKet, thietBi, thuongHieu, nutGD, apGD, chonGD, get tk() { return TK; }};
})();
