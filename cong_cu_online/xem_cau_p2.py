# -*- coding: utf-8 -*-
"""Dựng MỘT tệp HTML tự chứa (file://, không mạng) cho Ban Chuyên môn, Ban cố vấn đối chiếu 5 câu có phim và bộ lý thuyết 20 câu nếu có lt/ (ĐT3 8.4, bản tĩnh).
Tệp ra CÓ ĐÁP ÁN: chỉ gửi Ban cố vấn, Ban Chuyên môn.

Chạy:  python -X utf8 xem_cau_p2.py --de <thư mục DE_TREN_APP> --ra <tệp.html>
Chỉ đọc thư mục đề; bộ xem phim lấy nguyên văn từ APP_THI/web/phim.js và chung.css."""
import argparse
import base64
import datetime
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phan2  # noqa: E402

WEB = phan2.APP_THI / "web"

# Một nguồn cho cả trang và phép kiểm bằng node (kiem_phan2.py lấy đúng chuỗi này). Không dùng DOM.
JS_LOI = r"""
async function dao(hat, n) {
  const a = [...Array(n).keys()], enc = new TextEncoder();
  for (let i = n - 1; i > 0; i--) {
    const h = new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(hat + '#' + i)));
    let v = 0n;
    for (let k = 0; k < 8; k++) v = (v << 8n) | BigInt(h[k]);
    const j = Number(v % BigInt(i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
async function cauChoMay(bo, maHv, maBuoi) {
  const tt = await dao(`${maBuoi}|${bo.ma_bo}|${maHv}|cau`, bo.cau.length), ra = [];
  for (const i of tt) {
    const c = bo.cau[i];
    const pa = c.giu ? c.pa.map(p => p[0]) : (await dao(`${maBuoi}|${bo.ma_bo}|${maHv}|${c.id}`, c.pa.length)).map(j => c.pa[j][0]);
    ra.push({id: c.id, pa});
  }
  return ra;
}
function dec(s) {
  s = String(s).trim().replace(',', '.');
  if (!/^\d+(\.\d+)?$/.test(s)) return null;
  const [a, b = ''] = s.split('.');
  return {n: BigInt(a + b), d: 10n ** BigInt(b.length)};
}
function diemTh(t4, soDung, hs) {
  const T = dec(t4), H = dec(hs.he_so_4_tang), M = dec(hs.moi_cau_phim);
  if (!T || !H || !M) return null;
  const d = H.d * T.d * M.d, n = H.n * T.n * M.d + M.n * BigInt(soDung) * H.d * T.d;
  const r = (200n * n + d) / (2n * d);
  return `${r / 100n},${String(r % 100n).padStart(2, '0')}`;
}
function diemLt(soDung, moi) {
  const M = dec(moi);
  if (!M) return null;
  const n = M.n * BigInt(soDung), d = M.d;
  const r = (200n * n + d) / (2n * d);
  return `${r / 100n},${String(r % 100n).padStart(2, '0')}`;
}
"""

CSS = r"""
body{font-size:15px}
.dai-do{background:#A33A3A;color:#fff;font-weight:700;padding:6px 14px;text-align:center}
.dai-loi{background:#F6DADA;border-bottom:2px solid #A33A3A;color:#5A1A1A;padding:6px 14px;font-size:13px;max-height:84px;overflow:auto}
.dai-loi b{color:#A33A3A}
.dai-vang{background:#F3E3C0;border-bottom:2px solid var(--vang);color:#5A3D08;padding:5px 14px;font-size:13px;font-weight:700}
.dai-nguon{background:#E9EDF1;padding:4px 14px;font-size:12.5px;color:var(--mo)}
.dai-nguon summary{cursor:pointer}
.dai-nguon table{border-collapse:collapse;margin:4px 0}
.dai-nguon td,.dai-nguon th{border:1px solid var(--vien);padding:1px 6px;font:12px Consolas,monospace;text-align:left;word-break:break-all}
.dieu{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;padding:6px 14px;background:#fff;border-bottom:1px solid var(--vien)}
.dieu input[type=text]{width:120px;padding:5px 8px;border:1.5px solid var(--vien);border-radius:6px;font:inherit}
.dieu .gian{flex:1}
.the{display:flex;gap:6px;padding:6px 14px;background:#E9EDF1;flex-wrap:wrap}
.the button{border:1.5px solid var(--vien);background:#fff;border-radius:999px;padding:4px 14px;font-weight:700;color:var(--navy);cursor:pointer}
.the button.dang{background:var(--navy);border-color:var(--navy);color:#fff}
.the button.loi{border-color:#A33A3A;color:#A33A3A}
.the button.dang.loi{background:#A33A3A;color:#fff}
.luoi{display:grid;grid-template-columns:60% 40%;gap:0;align-items:stretch}
.luoi.lt{grid-template-columns:1fr}
.luoi.lt #phim{display:none}
.luoi.lt .ben-phai{padding:10px 24px}
.luoi.lt .cau-dan{font-size:17px;max-width:1100px}
.luoi.lt .dieu-huong{max-width:1100px}
#phim{display:flex;flex-direction:column;height:calc(100vh - 186px);min-height:330px;background:#000}
#phim .khung-phim{min-height:0}
.khong-phim{margin:auto;color:#fff;text-align:center;padding:20px}
.ben-phai{padding:10px 14px;overflow:auto;height:calc(100vh - 186px);min-height:330px;background:var(--the)}
.cau-dan{font-size:16px;margin:4px 0 10px}
.pa{display:flex;gap:8px;align-items:flex-start;width:100%;text-align:left;border:1.5px solid var(--vien);background:#fff;border-radius:8px;padding:8px 10px;margin:0 0 7px;cursor:default;font-size:15px}
.pa b{flex:none;width:24px;height:24px;border-radius:50%;background:var(--navy);color:#fff;text-align:center;line-height:24px;font-size:13px}
.pa.thu{cursor:pointer}
.pa.chon{border-color:var(--navy);background:#DCE7F2;box-shadow:inset 0 0 0 1.5px var(--navy)}
.pa.dung{border-color:var(--xanh);background:#DDEFE5;box-shadow:inset 0 0 0 2px var(--xanh)}
.pa.dung b{background:var(--xanh)}
.ghi{font-size:13px;color:var(--mo);margin:6px 0}
.dieu-huong{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:8px 0}
.o-so{width:34px;height:34px;border-radius:8px;border:1.5px solid var(--vien);background:#fff;font-weight:700;cursor:pointer;color:var(--navy)}
.o-so.dang{border:3px solid var(--navy)}
.o-so.da{background:#DCE7F2}
.kq{background:#fff;border-left:6px solid var(--xanh);border-radius:8px;padding:8px 12px;margin-top:8px}
.kq input{width:80px;padding:4px 8px;border:1.5px solid var(--vien);border-radius:6px;font:inherit}
"""

HTML = r"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Xem câu hỏi app thi – XQ2627 (nội bộ, có đáp án)</title>
<style>/*CSS_APP*/</style><style>/*CSS_TRANG*/</style></head><body>
<div class="dai-do">TÀI LIỆU NỘI BỘ – CÓ ĐÁP ÁN. Chỉ gửi Ban cố vấn, Ban Chuyên môn; không gửi học viên.</div>
<div id="loi-tren"></div><div id="dai-hoanh"></div>
<div class="dai-nguon"><span id="nguon"></span>
<details><summary>Mã băm SHA-256 từng tệp và phiên bản khóa</summary><table id="bang-sha"></table></details></div>
<div class="dieu" id="dieu"></div>
<div class="the" id="the"></div>
<div class="luoi" id="luoi"><div id="phim"></div><div class="ben-phai" id="phai"></div></div>
<script>/*JS_PHIM*/</script>
<script>/*JS_LOI*/</script>
<script>
const DATA = /*DATA*/;
const S = {bo: 0, vt: 0, khoa: false, thu: false, chon: {}, hv: '', buoi: DATA.ma_buoi || '', order: null, t4: '', kq: null, ok: true};
const $ = s => document.querySelector(s);
const h = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const BO = () => DATA.bo[S.bo];
const CHU = 'ABCDEF';

function dsCau() {
  const bo = BO();
  if (!S.order) return bo.cau.map(c => ({c, pa: c.pa}));
  return S.order.map(o => { const c = bo.cau.find(x => x.id === o.id); return {c, pa: o.pa.map(id => c.pa.find(p => p[0] === id))}; });
}
const chonCua = () => (S.chon[BO().ma_bo] = S.chon[BO().ma_bo] || {});

function veDau() {
  $('#loi-tren').innerHTML = DATA.loi.length
    ? `<div class="dai-loi"><b>Lỗi kiểm khi nạp (${DATA.loi.length}):</b><br>` + DATA.loi.map(l => `${h(l.tep)} · <b>${h(l.truong)}</b>: ${h(l.ly_do)}`).join('<br>') + '</div>' : '';
  $('#nguon').innerHTML = `Dựng ${h(DATA.ngay)} · nguồn: <code>${h(DATA.nguon)}</code> · mã buổi trong buoi.json: <b>${h(DATA.ma_buoi || '(không có)')}</b>`;
  $('#bang-sha').innerHTML = '<tr><th>Tệp</th><th>SHA-256</th><th>Phiên bản khóa</th></tr>' + DATA.bo.map(b =>
    `<tr><td>${b.lt ? 'lt' : 'cau'}/${h(b.ma_bo)}.json</td><td>${h(b.sha_cau || '(thiếu)')}</td><td rowspan="2">${h(b.phien_ban == null ? '–' : b.phien_ban)}</td></tr>` +
    `<tr><td>${b.lt ? 'khoa_lt' : 'khoa_cau'}/${h(b.ma_bo)}.json</td><td>${h(b.sha_khoa || '(thiếu)')}</td></tr>`).join('');
  const hb = [];
  if (DATA.diem_mac_dinh) hb.push('buoi.json chưa có khối diem: trang dùng hệ số mặc định 0,7 và 0,6.');
  if (DATA.bo.some(b => b.lt) && DATA.diem_lt_mac_dinh) hb.push('buoi.json chưa có khối diem_lt: trang dùng 0,5 điểm mỗi câu.');
  if (!DATA.bo.length) hb.push('Không có bộ câu nào trong cau/ hay lt/.');
  $('#dai-hoanh').innerHTML = hb.map(x => `<div class="dai-vang">${h(x)}</div>`).join('');
}

function veDieu() {
  const kd = !(window.crypto && crypto.subtle);
  $('#dieu').innerHTML = `
    <button class="nut" id="b-khoa" ${S.thu ? 'disabled' : ''}>${S.khoa ? 'Ẩn khóa' : 'Hiện khóa'}</button>
    <button class="nut ${S.thu ? 'bat' : ''}" id="b-thu">${S.thu ? 'Thoát làm thử' : 'Làm thử'}</button>
    <span class="gian"></span>
    <label style="display:inline-flex;gap:6px;align-items:center;margin:0">Xem như mã học viên
      <input type="text" id="i-hv" value="${h(S.hv)}" placeholder="HV00001" ${kd ? 'disabled' : ''}></label>
    <label style="display:inline-flex;gap:6px;align-items:center;margin:0">mã buổi
      <input type="text" id="i-buoi" value="${h(S.buoi)}" ${kd ? 'disabled' : ''}></label>
    <button class="nut" id="b-xem" ${kd ? 'disabled' : ''}>Xem</button>
    <button class="nut" id="b-goc" ${S.order ? '' : 'disabled'}>Thứ tự gốc</button>
    ${kd ? '<span style="color:#A33A3A;font-weight:700">Trình duyệt này không có crypto.subtle: không đảo được. Mở bằng Chrome hoặc Edge.</span>' : ''}`;
  $('#b-khoa').onclick = () => { S.khoa = !S.khoa; veDieu(); veCau(); };
  $('#b-thu').onclick = () => { S.thu = !S.thu; S.kq = null; if (S.thu) S.khoa = false; veDieu(); veCau(); };
  $('#b-xem').onclick = async () => { S.hv = $('#i-hv').value.trim(); S.buoi = $('#i-buoi').value.trim(); await datOrder(); veDieu(); veCau(); };
  $('#b-goc').onclick = () => { S.hv = ''; S.order = null; veDieu(); veCau(); };
}
async function datOrder() { S.order = S.hv ? await cauChoMay(BO(), S.hv, S.buoi) : null; S.vt = 0; }

function veThe() {
  $('#the').innerHTML = DATA.bo.map((b, i) => `<button class="${i === S.bo ? 'dang' : ''} ${b.loi.length ? 'loi' : ''}" data-i="${i}">${h(b.ma_bo)} · ${b.lt ? b.cau.length + ' câu lý thuyết' : b.cau.length + ' câu phim'}${b.loi.length ? ' ⚠' : ''}</button>`).join('');
  $('#the').onclick = async e => { const b = e.target.closest('button'); if (!b) return; S.bo = +b.dataset.i; S.vt = 0; S.kq = null; await datOrder(); veThe(); veCau(); };
}

function veCau() {
  const bo = BO(), ds = dsCau(), cur = ds[S.vt];
  if (!bo || !cur) { $('#phim').innerHTML = ''; $('#phai').innerHTML = '<p>Chưa có bộ câu.</p>'; return; }
  const {c, pa} = cur, chon = chonCua();
  $('#luoi').classList.toggle('lt', !!bo.lt);
  if (bo.lt) $('#phim').innerHTML = '';
  else if (c.phim.src) Phim.tao($('#phim'), {rong: c.phim.rong, cao: c.phim.cao, src: c.phim.src, chiXem: true});
  else $('#phim').innerHTML = `<div class="khong-phim"><b>Chưa có phim</b><br>${h(c.phim.tep || '')}</div>`;
  const dap = c.dap_an || [];
  const hang = pa.map((p, i) => {
    const cls = ['pa'];
    if (S.thu) { cls.push('thu'); if (chon[c.id] === p[0]) cls.push('chon'); }
    else if (S.khoa && dap.includes(p[0])) cls.push('dung');
    return `<div class="${cls.join(' ')}" data-p="${h(p[0])}"><b>${CHU[i]}</b><span>${h(p[1])}</span></div>`;
  }).join('');
  const so = ds.map((x, i) => `<button class="o-so ${i === S.vt ? 'dang' : ''} ${S.thu && chon[x.c.id] ? 'da' : ''}" data-v="${i}">${i + 1}</button>`).join('');
  let ghi = '';
  if (S.khoa && !S.thu) ghi = `<div class="ghi"><b>Khóa:</b> ${dap.map(id => CHU[c.pa.findIndex(p => p[0] === id)] + ' (' + h(id) + ')').join(', ') || '(chưa có)'}` +
    ` · <b>giu_thu_tu:</b> ${c.giu ? 'có' : 'không'}<br><b>nguon:</b> ${h(c.nguon || '(trống)')}</div>`;
  if (!S.thu && S.order) ghi += `<div class="ghi">Đang xem đúng thứ tự của mã <b>${h(S.hv)}</b> (buổi ${h(S.buoi)}). Chữ A–D theo vị trí đã đảo; id gốc ${h(c.id)}.</div>`;
  $('#phai').innerHTML = `<div class="ghi">${h(bo.ma_bo)} · Câu ${S.vt + 1}/${ds.length}${S.order ? '' : ' (thứ tự gốc)'}</div>
    <div class="cau-dan">${h(c.cau_dan)}</div>${hang}${ghi}
    <div class="dieu-huong"><button class="nut" id="b-truoc" ${S.vt ? '' : 'disabled'}>‹ Câu trước</button>${so}
      <button class="nut" id="b-sau" ${S.vt < ds.length - 1 ? '' : 'disabled'}>Câu sau ›</button></div>
    ${S.thu ? veThu() : ''}`;
  $('#b-truoc').onclick = () => { S.vt--; veCau(); };
  $('#b-sau').onclick = () => { S.vt++; veCau(); };
  $('#phai').querySelectorAll('.o-so').forEach(b => b.onclick = () => { S.vt = +b.dataset.v; veCau(); });
  if (S.thu) {
    $('#phai').querySelectorAll('.pa').forEach(b => b.onclick = () => { const id = b.dataset.p; if (chon[c.id] === id) delete chon[c.id]; else chon[c.id] = id; S.kq = null; veCau(); });
    $('#b-cham').onclick = () => {
      const dung = bo.cau.filter(x => (x.dap_an || []).includes(chon[x.id])).length;
      if (bo.lt) { S.kq = {dung, diem: diemLt(dung, DATA.moi_cau_lt)}; veCau(); return; }
      S.t4 = $('#i-t4').value;
      const t = dec(S.t4), ok = t && t.n <= 10n * t.d;
      S.kq = {dung, diem: ok ? diemTh(S.t4, dung, DATA.he_so) : null, loi: S.t4.trim() && !ok};
      veCau();
    };
  }
}
function veThu() {
  const k = S.kq;
  if (BO().lt) return `<div class="kq"><button class="nut" id="b-cham">Chấm thử</button>
    ${k ? `<p><b>Đúng ${k.dung}/${BO().cau.length} câu</b> (bỏ trống tính sai).</p><p>Điểm lý thuyết (thang 10) = ${h(DATA.moi_cau_lt.replace('.', ','))} × ${k.dung} = <b>${k.diem}</b></p>` : ''}
    <div class="ghi">Không lưu gì.</div></div>`;
  return `<div class="kq"><button class="nut" id="b-cham">Chấm thử</button>
    <label style="display:inline-flex;gap:6px;align-items:center;margin:0 0 0 10px">Điểm 4 tầng (0–10)
      <input type="text" id="i-t4" value="${h(S.t4)}" placeholder="7,0"></label>
    ${k ? `<p><b>Đúng ${k.dung}/${BO().cau.length} câu</b> (bỏ trống tính sai).</p>` +
      (k.diem ? `<p>Điểm thực hành đọc phim = ${h(DATA.he_so.he_so_4_tang.replace(".", ","))} × ${h(S.t4)} + ${h(DATA.he_so.moi_cau_phim.replace(".", ","))} × ${k.dung} = <b>${k.diem}</b></p>`
        : k.loi ? '<p style="color:#A33A3A">Điểm 4 tầng phải là số từ 0 đến 10.</p>' : '<p class="ghi">Nhập điểm 4 tầng để ra điểm thực hành đọc phim.</p>') : ''}
    <div class="ghi">Không lưu gì.</div></div>`;
}

async function tuKiem() {
  if (!(window.crypto && crypto.subtle)) return;
  for (const k of DATA.kiem) {
    const b = DATA.bo.find(x => x.ma_bo === k.bo);
    if (!b) continue;
    if (JSON.stringify(await cauChoMay(b, k.hv, k.buoi)) !== JSON.stringify(k.ra)) S.ok = false;
  }
  if (!S.ok) {
    $('#dai-hoanh').insertAdjacentHTML('afterbegin', '<div class="dai-do">Thứ tự đảo trên trang này khác app, đừng dùng</div>');
    $('#b-xem') && ($('#b-xem').disabled = true);
  }
}
veDau(); veThe(); veDieu(); veCau(); tuKiem().then(() => { if (!S.ok) veDieu(); });
</script></body></html>
"""


def _data_uri(p):
    mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def _bo_ra(ma, b, kh, loi, sha_cau, sha_khoa, de, la_lt):
    cau = []
    for c in b.get("cau", []):
        if not isinstance(c, dict):
            continue
        ph = c.get("phim") if isinstance(c.get("phim"), dict) else {}
        src, rong, cao = None, ph.get("rong") or 0, ph.get("cao") or 0
        f = de / "phim" / Path(str(ph.get("tep", ""))).name
        if not la_lt and ph.get("tep") and f.is_file():
            kt = phan2.nap_de.kich_thuoc_anh(f)
            if kt:
                src, (rong, cao) = _data_uri(f), kt
        cau.append({"id": c.get("id"), "cau_dan": c.get("cau_dan", ""), "pa": c.get("phuong_an", []),
                    "giu": bool(c.get("giu_thu_tu")), "phim": {"tep": ph.get("tep"), "src": src, "rong": rong, "cao": cao},
                    "dap_an": kh.get("dap_an", {}).get(c.get("id"), []), "nguon": kh.get("nguon", {}).get(c.get("id"), "")})
    return {"ma_bo": ma, "lt": la_lt, "cau": cau, "sha_cau": sha_cau.get(ma), "sha_khoa": sha_khoa.get(ma),
            "phien_ban": kh.get("phien_ban"), "loi": loi.get(ma, [])}


def dung_du_lieu(de):
    de = Path(de)
    n = phan2.nap_bo_cau(de)
    bo_ra = []
    for ma in sorted(n["cau"]):
        bo_ra.append(_bo_ra(ma, n["cau"][ma], n["khoa"].get(ma, {}), n["loi_bo"], n["sha_cau"], n["sha_khoa"], de, False))
    nl = phan2.nap_bo_lt(de)
    for ma in sorted(nl["lt"]):
        bo_ra.append(_bo_ra(ma, nl["lt"][ma], nl["khoa"].get(ma, {}), nl["loi_bo"], nl["sha_lt"], nl["sha_khoa"], de, True))
    ma_buoi = n["buoi"].get("ma_buoi", "")
    kiem = []
    for b, so, ham in [(b, 5, phan2.cau_cho_may_thi) for b in n["cau"].values()] + [(b, 20, phan2.lt_cho_may_thi) for b in nl["lt"].values()]:
        if len(b.get("cau", [])) != so or not all(isinstance(c, dict) and c.get("id") and c.get("phuong_an") for c in b["cau"]):
            continue  # vài cặp (mã, thứ tự) do Python tính, trang tự so lúc mở
        for hv in ("HV00001", "HV00002", "HV00137"):
            ra = ham(b, hv, ma_buoi)["cau"]
            kiem.append({"bo": b["ma_bo"], "hv": hv, "buoi": ma_buoi, "ra": [{"id": x["id"], "pa": [p[0] for p in x["phuong_an"]]} for x in ra]})
    d = n["diem"]
    return {"ngay": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"), "nguon": str(de.resolve()), "ma_buoi": ma_buoi,
            "he_so": {"he_so_4_tang": str(d["he_so_4_tang"]), "moi_cau_phim": str(d["moi_cau_phim"])},
            "moi_cau_lt": str((nl["diem_lt"] or {"moi_cau": 0.5})["moi_cau"]), "diem_lt_mac_dinh": nl["diem_lt"] is None,
            "diem_mac_dinh": n["diem_mac_dinh"], "loi": n["loi"] + nl["loi"], "bo": bo_ra, "kiem": kiem}


def dung(de, ra):
    data = json.dumps(dung_du_lieu(de), ensure_ascii=False).replace("</", "<\\/")
    html = (HTML.replace("/*CSS_APP*/", (WEB / "chung.css").read_text(encoding="utf-8"))
            .replace("/*CSS_TRANG*/", CSS)
            .replace("/*JS_PHIM*/", (WEB / "phim.js").read_text(encoding="utf-8"))
            .replace("/*JS_LOI*/", JS_LOI)
            .replace("/*DATA*/", data))
    Path(ra).write_text(html, encoding="utf-8")
    return len(html.encode("utf-8"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--de", required=True)
    ap.add_argument("--ra", required=True)
    a = ap.parse_args()
    kb = dung(a.de, a.ra)
    print(f"Đã ghi {a.ra} ({kb / 1024:.0f} KB)")
