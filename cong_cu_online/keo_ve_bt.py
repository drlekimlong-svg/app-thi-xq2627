# -*- coding: utf-8 -*-
"""Kéo dữ liệu Bài tập về nhà về laptop (DAC_TA_BAI_TAP_VE_NHA_v0.2.md mục 6.2). Chỉ thư viện chuẩn.

  python -X utf8 keo_ve_bt.py --du_an thu [--ra <thư mục>] [--tu_tep <keo_ve.json>]

Gọi cc_bt_keo_ve, ghi keo_ve.json, tong_hop.csv (UTF-8 BOM, dấu ;), doc_bai.html (một tệp, chỉ mã học viên, thứ tự xáo).
Không xuất điểm. --tu_tep: đọc một keo_ve.json có sẵn thay vì gọi máy chủ (để thử không mạng).
Mặc định ra XQ BỤNG 2026-2027/BAI_TAP_VE_NHA/DU_LIEU/<YYYYMMDD_HHMM>/.
"""
import csv
import html
import json
import random
import statistics
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

XQ = Path(__file__).resolve().parents[3]
RA_MAC_DINH = XQ / "BAI_TAP_VE_NHA" / "DU_LIEU"
DG = {"khop": "Khớp", "mot_phan": "Khớp một phần", "chua_khop": "Chưa khớp"}


def _txt(x):
    return x if isinstance(x, str) else ""


def tong_hop(kv):
    """Các dòng [bai, buoc, chi_so, gia_tri] của tong_hop.csv. Ghi chú:
    dang_lam = chưa gửi mà có lưu (pb > 0); gui_trong_an_han = gửi sau han và không quá han + an_han_giay;
    tỉ lệ tự đánh giá = số lần chọn / số bài có tự đánh giá ở bước đó."""
    ch = kv["cau_hinh"]
    an_han = ch.get("an_han_giay", 120)       # cc_bt_keo_ve (mục 4) không trả an_han_giay: dùng mặc định 120
    ra = []
    vao = len({t["ma_hv"] for t in kv.get("token", [])})
    for b in sorted(kv["bai_tap"], key=lambda x: x.get("thu_tu", 0)):
        ma = b["ma"]
        ds = [x for x in kv["bai"] if x["ma"] == ma]
        gui = [x for x in ds if x.get("gui_luc") is not None]
        ra += [[ma, "", "da_vao", vao],
               [ma, "", "dang_lam", sum(1 for x in ds if x.get("gui_luc") is None and (x.get("pb") or 0) > 0)],
               [ma, "", "da_gui", len(gui)],
               [ma, "", "gui_trong_an_han", sum(1 for x in gui if ch["han"] < x["gui_luc"] <= ch["han"] + an_han)]]
        for s in ch["buoc"]:
            i = s["id"]
            dai = [len(_txt((x.get("tra_loi") or {}).get(i)).strip()) for x in gui]
            ra += [[ma, i, "bai_trong", sum(1 for d in dai if d == 0)],
                   [ma, i, "do_dai_trung_vi", f"{statistics.median(dai):g}".replace(".", ",") if dai else ""]]
            tdg = [(x.get("tu_danh_gia") or {}).get(i) for x in ds]
            n = sum(1 for v in tdg if v in DG)
            for k in DG:
                c = sum(1 for v in tdg if v == k)
                ra += [[ma, i, k, c], [ma, i, f"ti_le_{k}", f"{c / n:.3f}".replace(".", ",") if n else ""]]
    return ra


def doc_bai(kv, xao=random):
    """Chuỗi HTML của doc_bai.html. Chữ của học viên được thoát bằng html.escape; không có họ tên."""
    e = lambda s: html.escape(_txt(s), quote=True)  # noqa: E731
    buoc = kv["cau_hinh"]["buoc"]
    p = ["<!DOCTYPE html><html lang='vi'><head><meta charset='utf-8'><title>Đọc bài tập về nhà</title><style>"
         "body{font:15px/1.5 system-ui,sans-serif;max-width:900px;margin:1rem auto;padding:0 1rem}"
         ".bai{border:1px solid #bbb;border-radius:6px;margin:.8rem 0;padding:.5rem 1rem}.ma{color:#555;font-size:.85em}"
         ".b{margin:.4rem 0}.b h4{margin:.2rem 0}.t{white-space:pre-wrap;margin:0}.dg{color:#1d5c42;font-size:.85em}"
         "</style></head><body><h1>Đọc bài tập về nhà</h1>"
         "<p>Chỉ mã học viên, không họ tên; thứ tự đã xáo; không có điểm.</p>"
         "<label>Lọc theo bước: <select id='loc'><option value=''>Tất cả</option>"]
    p += [f"<option value='{e(s['id'])}'>{e(s['ten'])}</option>" for s in buoc]
    p.append("</select></label>")
    for b in sorted(kv["bai_tap"], key=lambda x: x.get("thu_tu", 0)):
        gui = [x for x in kv["bai"] if x["ma"] == b["ma"] and x.get("gui_luc") is not None]
        xao.shuffle(gui)
        p.append(f"<section><h2>{e(b['ma'])} · {e(b.get('tieu_de'))} <span class='ma'>({len(gui)} bài đã gửi)</span></h2>")
        for x in gui:
            p.append(f"<div class='bai'><div class='ma'>Mã học viên: {e(x['ma_hv'])}</div>")
            for s in buoc:
                dg = DG.get((x.get("tu_danh_gia") or {}).get(s["id"]), "")
                p.append(f"<div class='b' data-b='{e(s['id'])}'><h4>{e(s['ten'])}</h4><p class='t'>{e((x.get('tra_loi') or {}).get(s['id']))}</p>"
                         + (f"<div class='dg'>Tự đánh giá: {e(dg)}</div>" if dg else "") + "</div>")
            p.append("</div>")
        p.append("</section>")
    p.append("<script>document.getElementById('loc').onchange=function(){var v=this.value;"
             "document.querySelectorAll('.b').forEach(function(d){d.style.display=(!v||d.dataset.b===v)?'':'none'})}</script></body></html>")
    return "".join(p)


def chay(da=None, ra=None, tu_tep=None, in_=print):
    if tu_tep:
        kv = json.loads(Path(tu_tep).read_text(encoding="utf-8-sig"))
    else:
        ma, _, kv = da.rpc("cc_bt_keo_ve", {}, khoa="bi_mat")
        if ma != 200 or not isinstance(kv, dict) or "ma" in kv:
            raise SystemExit(f"cc_bt_keo_ve lỗi {ma}: {str(kv)[:300]}")
    d = Path(ra) if ra else RA_MAC_DINH / time.strftime("%Y%m%d_%H%M")
    d.mkdir(parents=True, exist_ok=True)
    if not tu_tep:
        (d / "keo_ve.json").write_text(json.dumps(kv, ensure_ascii=False), encoding="utf-8")
    with open(d / "tong_hop.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["bai", "buoc", "chi_so", "gia_tri"])
        w.writerows(tong_hop(kv))
    (d / "doc_bai.html").write_text(doc_bai(kv), encoding="utf-8")
    in_(f"Đã ghi {d}: {len(kv['bai'])} bài làm, {len(kv['hoc_vien'])} học viên, {len(kv['token'])} token; keo_ve.json, tong_hop.csv, doc_bai.html")
    return kv


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--du_an", required=True, choices=("thu",))
    ap.add_argument("--ra")
    ap.add_argument("--tu_tep", help="keo_ve.json có sẵn: không gọi máy chủ")
    a = ap.parse_args(argv)
    da = None
    if not a.tu_tep:
        from du_an import DuAn
        da = DuAn("thu")
    chay(da, a.ra, a.tu_tep)


if __name__ == "__main__":
    main()
