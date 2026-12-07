# -*- coding: utf-8 -*-
"""Kéo dữ liệu buổi thực hành về laptop và dựng bảng lỗi chung (DAC_TA_TRANG_THUC_HANH_v0.1.md mục 6.3). Chỉ thư viện chuẩn.

  python -X utf8 keo_ve_th.py --du_an thu [--buoi <mã>] [--ra <thư mục>] [--de <thư mục đề>]

Lưu JSON kéo về, rồi dựng bang_loi_chung_<mã buổi>.csv (UTF-8 BOM, dấu ;) bằng khóa đầy đủ trên máy.
Không xuất điểm từng người: buổi thực hành không có điểm. Mặc định ra THUC_HANH_NOI_BO/DU_LIEU/<mã buổi>/.
"""
import csv
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
APP_THI = Path(__file__).resolve().parents[3] / "APP_THI"
if str(APP_THI) not in sys.path:
    sys.path.insert(0, str(APP_THI))

import cham  # noqa: E402
import nap_de  # noqa: E402

XQ = Path(__file__).resolve().parents[3]
DE_MAC_DINH = XQ / "THUC_HANH_NOI_BO" / "DE_THUC_HANH"
RA_MAC_DINH = XQ / "THUC_HANH_NOI_BO" / "DU_LIEU"
COT = ["phim", "luot", "tang", "muc", "lua_chon", "dung", "so_bai", "ti_le"]


def _ten(ds, ma):
    return next((x[1] for x in ds if x[0] == ma and len(x) > 1), ma)


def bang_phim_luot(ma, luot, ds_bai, khoa, chung):
    """Các dòng của một (phim, lượt) từ danh sách tra_loi."""
    n = len(ds_bai)
    gh = chung["gioi_han"]
    dem = {}                       # (tang, muc, lua_chon) -> số bài
    ghi = {}                       # (tang, muc, lua_chon) -> dung ("1", "0", "")

    def tang(t, muc, lc, dung=""):
        dem[(t, muc, lc)] = dem.get((t, muc, lc), 0) + 1
        ghi.setdefault((t, muc, lc), dung)

    def khai(t, muc, lc, dung=""):   # bảo đảm dòng có mặt dù 0 bài
        dem.setdefault((t, muc, lc), 0)
        ghi.setdefault((t, muc, lc), dung)

    for o in chung["tang_a"]:
        ok = khoa["a"]["o"][o["id"]]
        for c in o["lua_chon"]:
            khai("a", f"{o['id']} {o.get('hoi', '')}".strip(), c[1], "" if ok.get("khong_cham") else ("1" if c[0] in ok["dat"] else "0"))
        khai("a", f"{o['id']} {o.get('hoi', '')}".strip(), "(bỏ trống)")
    kc = khoa["c"]
    dung_vd, gan = set(kc["van_de"]["dung"]), set((kc["van_de"].get("gan_dung") or {}))
    for m in chung["van_de"]:
        khai("c", "vấn đề", m[1], "1" if m[0] in dung_vd else ("gần" if m[0] in gan else "0"))
    for m in chung["tin_cay"]:
        khai("c", "độ tin cậy", m[1], "1" if m[0] in kc["tin_cay"]["dat"] else "0")
    for m in chung["chua_tra_loi"]:
        khai("c", "việc chưa trả lời", m[1], "1" if m[0] in kc["chua_tra_loi"]["can_it_nhat_mot"] else ("0" if m[0] in kc["chua_tra_loi"].get("khong_duoc_chon", []) else ""))
    for m in chung["viec"]:
        khai("d", "việc làm", m[1], {"can_lam": "1", "chap_nhan": "", "co_hai": "0"}.get(khoa["d"]["viec"].get(m[0], {}).get("nhan"), ""))
    dh = khoa["b"]["dau_hieu"]
    co_diem = [h for h in dh if not h.get("khong_tru")]
    for h in dh:
        khai("b", f"{h['id']} {h['ten']}", "tìm ra", "" if h.get("khong_tru") else "1")
    nhan_sai = {}
    for tl in ds_bai:
        a = tl.get("a") or {}
        for o in chung["tang_a"]:
            v = a.get(o["id"])
            muc = f"{o['id']} {o.get('hoi', '')}".strip()
            tang("a", muc, _ten(o["lua_chon"], v) if v else "(bỏ trống)")
        dau = (tl.get("b") or [])[:gh["so_dau"]]
        tim, sai = set(), set()
        for p in dau:
            tr = [h for h in co_diem if cham._trung(p, h)]
            tim |= {h["id"] for h in tr}
            if not tr and not any(cham._trung(p, h) for h in dh if h.get("khong_tru")):
                sai.add(_ten(chung["nhan_dau"], p.get("nhan")))
        tim |= {h["id"] for h in dh if h.get("khong_tru") and any(cham._trung(p, h) for p in dau)}
        for h in dh:
            if h["id"] in tim:
                tang("b", f"{h['id']} {h['ten']}", "tìm ra")
        for s in sai:
            tang("b", "nhãn sai", s)
        c = tl.get("c") or {}
        if c.get("van_de"):
            tang("c", "vấn đề", _ten(chung["van_de"], c["van_de"]))
        if c.get("tin_cay"):
            tang("c", "độ tin cậy", _ten(chung["tin_cay"], c["tin_cay"]))
        for m in set((c.get("chua_tra_loi") or [])[:gh["so_chua_tra_loi"]]):
            tang("c", "việc chưa trả lời", _ten(chung["chua_tra_loi"], m))
        for m in set(((tl.get("d") or {}).get("viec") or [])[:gh["so_viec"]]):
            tang("d", "việc làm", _ten(chung["viec"], m))
    rows = []
    for (t, muc, lc), k in sorted(dem.items(), key=lambda x: (x[0][0], x[0][1] != "nhãn sai", x[0][1], -x[1], x[0][2])):
        rows.append([ma, luot, t, muc, lc, ghi.get((t, muc, lc), ""), k, f"{k / n:.3f}".replace(".", ",") if n else ""])
    return rows


def dung_bang(buoi, kq, bo):
    """Các dòng CSV (không gồm dòng tên cột) của một buổi."""
    b = next((x for x in kq.get("buoi", []) if x["ma"] == buoi), None)
    if not b:
        return [], ["không có buổi " + buoi]
    rows, ghi_chu = [], []
    for so, ma in enumerate(b["phim"], 1):
        if ma not in bo.khoa:
            ghi_chu.append(f"thiếu khóa đầy đủ của đề {ma} trên máy, bỏ qua")
            continue
        for luot in (1, 2):
            ds = [x["tra_loi"] for x in kq.get("bai", []) if x["buoi"] == buoi and x["so"] == so and x["luot"] == luot]
            if ds:
                rows += bang_phim_luot(ma, luot, ds, bo.khoa[ma], bo.chung)
    return rows, ghi_chu


def ghi_csv(p, rows):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(COT)
        w.writerows(rows)


def chay(da, buoi=None, ra=None, de=DE_MAC_DINH, in_=print):
    ma, _, kq = da.rpc("cc_th_keo_ve", {"buoi": buoi} if buoi else {}, khoa="bi_mat")
    if ma != 200 or not isinstance(kq, dict) or "ma" in kq:
        raise SystemExit(f"cc_th_keo_ve lỗi {ma}: {str(kq)[:300]}")
    goc = Path(ra) if ra else RA_MAC_DINH
    ds_buoi = [buoi] if buoi else [x["ma"] for x in kq["buoi"]]
    luu = goc / (buoi or "tat_ca")
    luu.mkdir(parents=True, exist_ok=True)
    tep = luu / f"keo_ve_{time.strftime('%Y%m%d_%H%M%S')}.json"
    tep.write_text(json.dumps(kq, ensure_ascii=False), encoding="utf-8")
    in_(f"Đã lưu {tep.name}: {len(kq['buoi'])} buổi, {len(kq['bai'])} bài, {len(kq['hoc_vien'])} học viên, {len(kq['token'])} token")
    bo = nap_de.Bo(de)
    for m in ds_buoi:
        rows, gc = dung_bang(m, kq, bo)
        d = goc / m
        d.mkdir(parents=True, exist_ok=True)
        ghi_csv(d / f"bang_loi_chung_{m}.csv", rows)
        in_(f"  {m}: {len(rows)} dòng bảng lỗi chung" + "".join(f"; {x}" for x in gc))
    return kq


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--du_an", required=True, choices=("thu",))
    ap.add_argument("--buoi")
    ap.add_argument("--ra")
    ap.add_argument("--de", default=str(DE_MAC_DINH))
    a = ap.parse_args(argv)
    from du_an import DuAn
    chay(DuAn("thu"), a.buoi, a.ra, a.de)


if __name__ == "__main__":
    main()
