/* Khung làm bài: phim bên trái (khoảng 60%), bốn khối C1–C4 của Phần C bên phải. Dùng cho máy thi, xem đề và chấm thử khi soạn khóa. */
'use strict';
const KhungLam = (() => {
  const {esc} = APP;
  const trong = () => ({a: {}, b: [], c: {van_de: '', tin_cay: '', chua_tra_loi: []}, d: {viec: [], ket_luan: ''}});

  const ten = (ds, ma) => (ds.find(x => x[0] === ma) || [0, ma])[1];
  /* bảng xem lại bài (chỉ lựa chọn của chính người làm) */
  function xemLai(ch, tl) {
    tl = Object.assign(trong(), tl || {}); tl.c = Object.assign(trong().c, tl.c); tl.d = Object.assign(trong().d, tl.d);
    const a = ch.tang_a.map(o => `<tr><td>${esc(o.hoi)}</td><td>${tl.a[o.id] ? esc(ten(o.lua_chon, tl.a[o.id])) : '<i>bỏ trống</i>'}</td></tr>`).join('');
    return `<table class="bang xem-lai"><tr><th colspan="2">C1. Đọc phim theo bước</th></tr>${a}
      <tr><th colspan="2">C2. Dấu trên phim</th></tr>${tl.b.map((d, i) => `<tr><td>Dấu ${i + 1}</td><td>${esc(ten(ch.nhan_dau, d.nhan))}</td></tr>`).join('') || '<tr><td colspan="2"><i>không có dấu</i></td></tr>'}
      <tr><th colspan="2">C3. Vấn đề chính</th></tr><tr><td>Vấn đề</td><td>${esc(ten(ch.van_de, tl.c.van_de) || '—')}</td></tr><tr><td>Mức tin cậy</td><td>${esc(tl.c.tin_cay ? ten(ch.tin_cay, tl.c.tin_cay) : '—')}</td></tr>
      <tr><td>Chưa trả lời được</td><td>${tl.c.chua_tra_loi.map(m => esc(ten(ch.chua_tra_loi, m))).join('; ') || '—'}</td></tr>
      <tr><th colspan="2">C4. Xử trí</th></tr><tr><td>Việc</td><td>${tl.d.viec.map(m => esc(ten(ch.viec, m))).join('; ') || '—'}</td></tr><tr><td>Kết luận</td><td>${esc(tl.d.ket_luan) || '—'}</td></tr></table>`;
  }

  function tao(host, {de, src, onDoi, khoiDau = null}) {
    const ch = de.chung, gh = ch.gioi_han;
    let tl = khoiDau ? JSON.parse(JSON.stringify(khoiDau)) : trong();
    tl.c = Object.assign({van_de: '', tin_cay: '', chua_tra_loi: []}, tl.c);
    tl.d = Object.assign({viec: [], ket_luan: ''}, tl.d);
    let khoa = false, cho = null, chon = -1, mo = '';   // mo: ô chọn đang mở trong trang ('d<i>' hay 'vd'), thay cho select của hệ thống
    host.innerHTML = `<div class="dai-lam" style="height:100%"><div class="cot-phim" id="kl-phim"></div><div class="cot-bai" id="kl-bai">
      <div class="tt-dai" id="kl-tt" role="group" aria-label="Bảng ghi nhận C1–C4 đã làm"></div>
      <div class="tinh-huong"><b>Tình huống.</b> <span class="vb" data-zk="1:th">${esc(de.tinh_huong)}</span></div>
      <section class="khoi kh-a" id="kl-a"></section><section class="khoi kh-b" id="kl-b"></section><section class="khoi kh-c" id="kl-c"></section><section class="khoi kh-d" id="kl-d"></section></div></div>`;
    const $ = s => host.querySelector(s);
    const phim = Phim.tao($('#kl-phim'), {rong: de.rong, cao: de.cao, src, onDat: (x, y) => dat(x, y), onChon: i => { chon = i; veB(); }});
    const doi = () => { onDoi && onDoi(lay()); };
    const lay = () => JSON.parse(JSON.stringify(tl));
    const mau = m => Phim.mauNhan(ch.nhan_dau, m);
    const KH = ['a', 'b', 'c', 'd'], SO = {a: 'C1', b: 'C2', c: 'C3', d: 'C4'};   // bốn khối của Phần C (anh chốt 11/12)
    /* Đã làm / tổng từng khối, chỉ để hiển thị. a: ô đã chọn; b: số dấu đã đặt, không nêu số tối đa (xong khi có ít nhất 1 dấu); c: vấn đề, mức tin cậy, điều chưa trả lời được; d: việc xử trí, câu kết luận. */
    const tomTat = () => {
      const a = ch.tang_a.filter(o => tl.a[o.id]).length, c = (tl.c.van_de ? 1 : 0) + (tl.c.tin_cay ? 1 : 0) + (tl.c.chua_tra_loi.length ? 1 : 0), d = (tl.d.viec.length ? 1 : 0) + (tl.d.ket_luan.trim() ? 1 : 0);
      return {a: [a, ch.tang_a.length, a === ch.tang_a.length], b: [tl.b.length, 0, tl.b.length > 0], c: [c, 3, c === 3], d: [d, 2, d === 2]};
    };
    function veTT() {
      const t = tomTat();
      $('#kl-tt').innerHTML = '<span>Đã làm:</span>' + KH.map(k => `<button type="button" class="tt-chip kh-${k}${t[k][2] ? ' xong' : ''}" data-nhay="${k}" aria-label="${SO[k]}: ${k === 'b' ? t.b[0] + ' dấu' : t[k][0] + ' trên ' + t[k][1]}${t[k][2] ? ', đã xong' : ''}. Bấm để đến ${SO[k]}"><b>${SO[k]}</b>${k === 'b' ? t.b[0] + ' dấu' : t[k][0] + '/' + t[k][1]}</button>`).join('');
      KH.forEach(k => { const e = $('#kl-' + k), h = e.querySelector('h3 small[data-tl]'); e.classList.toggle('xong', t[k][2]); if (h) h.textContent = ({a: `${t.a[0]}/${t.a[1]} ô`, b: `${t.b[0]} dấu`, c: `${t.c[0]}/3 mục`, d: `${t.d[0]}/2 mục`})[k]; });
    }
    // tên khối là inline-block: khung hẹp thì xuống hàng sau "C1." chứ không tách giữa từ ghép
    const dauKhoi = (k, ten) => `<h3><span class="kh-ten">${SO[k]}. <span style="display:inline-block">${ten}</span></span><small data-tl></small><em>Đã xong</em><button type="button" class="kh-nut" data-thu="${k}" aria-expanded="${!$('#kl-' + k).classList.contains('thu')}">${$('#kl-' + k).classList.contains('thu') ? 'Mở ra' : 'Thu gọn'}</button></h3>`;

    function dat(x, y) {
      if (khoa) return;
      if (tl.b.length >= gh.so_dau) { APP.bao('Đã đủ số dấu cho phép', 'loi'); return; }
      cho = {x, y}; veB(); $('#kl-b').scrollIntoView({block: 'nearest'});
    }
    function veDau() {
      const ds = tl.b.map((d, i) => ({x: d.x, y: d.y, nhan: d.nhan, mau: mau(d.nhan), so: i + 1}));
      if (cho) ds.push({x: cho.x, y: cho.y, nhan: '', mau: '#B7791F', so: '?'});   // dấu mới đang chờ chọn nhãn
      phim.datDau(ds); phim.chon(chon);
    }

    function veA() {
      let buoc = '';
      $('#kl-a').innerHTML = dauKhoi('a', 'Đọc phim theo bước') + ch.tang_a.map(o => {
        const dau = o.buoc !== buoc ? `<div class="buoc">${esc(o.buoc)}</div>` : ''; buoc = o.buoc;
        return `<div class="o-a">${dau}<div class="hoi">${esc(o.hoi)}</div><div class="chon">${o.lua_chon.map(([m, t]) =>
          `<button data-o="${o.id}" data-m="${m}" class="${tl.a[o.id] === m ? 'da' : ''}">${esc(t)}</button>`).join('')}</div></div>`;
      }).join(''); veTT();
    }
    function veB() {
      const ds = ch.nhan_dau;
      $('#kl-b').innerHTML = dauKhoi('b', 'Đánh dấu trên phim') + '<p class="goi-y" style="margin:0 0 6px">Bấm “Đánh dấu” rồi bấm vào phim.</p>' +
        (cho ? `<div class="luat"><b>Chọn nhãn cho dấu mới</b><div class="chon" style="margin-top:6px">${ds.map(([m, t]) => `<button data-moi="${m}">${esc(t)}</button>`).join('')}
          <button data-moi="" class="nut-huy">Bỏ dấu này</button></div></div>` : '') +
        `<div class="dau-ds">${tl.b.map((d, i) => `<div class="dau-bo"><div class="dau-dong ${i === chon ? 'chon-dang' : ''}" data-i="${i}"><span class="so" style="background:${mau(d.nhan)}">${i + 1}</span>
          <button type="button" class="sel-nut" data-mo="d${i}" aria-expanded="${mo === 'd' + i}"><span>${esc(ten(ds, d.nhan))}</span><span aria-hidden="true">▾</span></button>
          <button class="xoa" data-xoa="${i}" title="Xóa dấu" aria-label="Xóa dấu ${i + 1}">×</button></div>
          ${mo === 'd' + i ? `<div class="chon lua-ds" role="group" aria-label="Chọn nhãn cho dấu ${i + 1}">${ds.map(([m, t]) => `<button type="button" data-dm="${m}" data-doi="${i}" class="${m === d.nhan ? 'da' : ''}">${esc(t)}</button>`).join('')}</div>` : ''}</div>`).join('') || '<p class="goi-y">Chưa có dấu nào.</p>'}</div>`;
      veDau(); veTT();
    }
    function veC() {
      const c = tl.c;
      $('#kl-c').innerHTML = dauKhoi('c', 'Vấn đề chính') + `
        <div class="hoi" style="font-weight:700;color:var(--navy)">Vấn đề chính của phim</div>
        <button type="button" class="sel-nut" data-mo="vd" aria-expanded="${mo === 'vd'}"><span>${esc(ten(ch.van_de, c.van_de) || '— chọn —')}</span><span aria-hidden="true">▾</span></button>
        ${mo === 'vd' ? `<div class="chon lua-ds" role="group" aria-label="Chọn vấn đề chính">${ch.van_de.map(([m, t]) => `<button type="button" data-vd="${m}" class="${c.van_de === m ? 'da' : ''}">${esc(t)}</button>`).join('')}</div>` : ''}
        <div class="hoi" style="font-weight:700;color:var(--navy);margin-top:8px">Mức tin cậy</div><div class="chon">${ch.tin_cay.map(([m, t]) => `<button data-tc="${m}" class="${c.tin_cay === m ? 'da' : ''}">${esc(t)}</button>`).join('')}</div>
        <div class="hoi" style="font-weight:700;color:var(--navy);margin-top:8px">Điều phim này chưa trả lời được <span class="nho">(tối đa ${gh.so_chua_tra_loi})</span></div>
        <div class="chon">${ch.chua_tra_loi.map(([m, t]) => `<button data-ct="${m}" class="${c.chua_tra_loi.includes(m) ? 'da' : ''}">${esc(t)}</button>`).join('')}</div>`; veTT();
    }
    function veD() {
      const d = tl.d;
      $('#kl-d-viec').innerHTML = `<div class="hoi" style="font-weight:700;color:var(--navy)">Việc xử trí <span class="nho">(tối đa ${gh.so_viec}; đã chọn ${d.viec.length})</span></div>
        <div class="chon">${ch.viec.map(([m, t]) => `<button data-v="${m}" class="${d.viec.includes(m) ? 'da' : ''}">${esc(t)}</button>`).join('')}</div>`; veTT();
    }
    $('#kl-d').innerHTML = dauKhoi('d', 'Xử trí và kết luận') + `<div id="kl-d-viec"></div>
      <label>Một câu kết luận để báo cáo người trực <textarea id="kl-kl" rows="3" maxlength="${gh.ket_luan_ky_tu}"></textarea></label><div class="dem-chu" id="kl-dem"></div>`;
    const ta = $('#kl-kl'); ta.value = tl.d.ket_luan;
    const dem = () => { $('#kl-dem').textContent = `${ta.value.length}/${gh.ket_luan_ky_tu} ký tự`; };
    ta.addEventListener('input', () => { if (khoa) return; tl.d.ket_luan = ta.value; dem(); veTT(); doi(); });
    dem(); veA(); veB(); veC(); veD();

    host.addEventListener('click', e => {
      if (e.target.closest('select,textarea,input')) return;
      const t = e.target.closest('button,.dau-dong'); if (!t || khoa) return;
      const D = t.dataset;
      if (D.nhay || D.thu) {   // chỉ đổi cách hiển thị, không đụng bài làm, không gửi
        const k = D.nhay || D.thu, e = $('#kl-' + k);
        if (D.thu) { e.classList.toggle('thu'); t.textContent = e.classList.contains('thu') ? 'Mở ra' : 'Thu gọn'; t.setAttribute('aria-expanded', String(!e.classList.contains('thu'))); }
        else { if (e.classList.contains('thu')) { e.classList.remove('thu'); const n = e.querySelector('[data-thu]'); n.textContent = 'Thu gọn'; n.setAttribute('aria-expanded', 'true'); } e.scrollIntoView({block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'}); }
        return;
      }
      if (D.mo !== undefined) { mo = mo === D.mo ? '' : D.mo; if (D.mo === 'vd') veC(); else veB(); return; }   // mở/đóng ô chọn, chưa đổi bài làm
      if (D.o) { tl.a[D.o] = tl.a[D.o] === D.m ? '' : D.m; if (!tl.a[D.o]) delete tl.a[D.o]; veA(); }
      else if (D.moi !== undefined) { if (D.moi) { tl.b.push({x: cho.x, y: cho.y, nhan: D.moi}); chon = tl.b.length - 1; } cho = null; veB(); }
      else if (D.xoa !== undefined) { tl.b.splice(+D.xoa, 1); chon = -1; veB(); e.stopPropagation(); }
      else if (D.dm !== undefined) { tl.b[+D.doi].nhan = D.dm; mo = ''; veB(); }
      else if (D.vd !== undefined) { tl.c.van_de = D.vd; mo = ''; veC(); }
      else if (D.tc) { tl.c.tin_cay = tl.c.tin_cay === D.tc ? '' : D.tc; veC(); }
      else if (D.ct) {
        const l = tl.c.chua_tra_loi;
        if (l.includes(D.ct)) l.splice(l.indexOf(D.ct), 1);
        else if (D.ct === 'khong_co') l.splice(0, l.length, 'khong_co');
        else { if (l.includes('khong_co')) l.splice(0, l.length); if (l.length >= gh.so_chua_tra_loi) { APP.bao(`Chọn tối đa ${gh.so_chua_tra_loi} điều`, 'loi'); return; } l.push(D.ct); }
        veC();
      } else if (D.v) {
        const l = tl.d.viec;
        if (l.includes(D.v)) l.splice(l.indexOf(D.v), 1); else { if (l.length >= gh.so_viec) { APP.bao(`Chọn tối đa ${gh.so_viec} việc`, 'loi'); return; } l.push(D.v); }
        veD();
      } else if (t.classList.contains('dau-dong')) { chon = +D.i; veB(); } else return;
      doi();
    });
    return {
      lay, phim, khoa(k) { khoa = k; host.classList.toggle('khoa-lam', k); ta.disabled = k; },
      dat(x) { tl = Object.assign(trong(), JSON.parse(JSON.stringify(x))); tl.c = Object.assign(trong().c, tl.c); tl.d = Object.assign(trong().d, tl.d); ta.value = tl.d.ket_luan; dem(); veA(); veB(); veC(); veD(); },
      xemLai() { return xemLai(ch, tl); },
    };
  }
  return {tao, trong, xemLai};
})();
