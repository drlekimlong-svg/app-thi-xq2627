# -*- coding: utf-8 -*-
"""Nạp đề thực hành lên dự án thử (DAC_TA_TRANG_THUC_HANH_v0.1.md mục 6.1, 6.2). Chỉ thư viện chuẩn.

  python -X utf8 nap_thuc_hanh.py --du_an thu --de <DE_THUC_HANH> [--chi_kiem] [--pin] [--ep]

Đọc thư mục đề (nap_de.Bo của APP_THI), kiểm thêm, chặn phim trùng đề lượng giá, dựng gói không điểm
(khoa_hv), quét gói rồi gửi cc_th_nap, cc_th_nap_anh. --pin: sinh PIN quản trị phòng 6 chữ số, ghi
BI_MAT/pin_thuc_hanh.txt, không in. Chỉ nhận --du_an thu.
"""
import base64
import csv
import hashlib
import json
import re
import secrets
import sys
import time
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
APP_THI = Path(__file__).resolve().parents[3] / "APP_THI"
if str(APP_THI) not in sys.path:
    sys.path.insert(0, str(APP_THI))

import nap_de  # noqa: E402
import th_chung  # noqa: E402

XQ = Path(__file__).resolve().parents[3]            # .../XQ BỤNG 2026-2027
BI_MAT = Path(__file__).resolve().parents[2] / "BI_MAT"
DE_TREN_APP = XQ / "LUONG_GIA_NOI_BO" / "DE_TREN_APP"
THUC_HANH = XQ / "THUC_HANH_NOI_BO"
KIEU = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
MA_KHO = re.compile(r"PH\d{4}")
CAC_COT = ["ma_hv", "ho_ten", "buoi_dk"]


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def ma_kho_luong_gia(de_tren_app=DE_TREN_APP, loai_tru=None):
    """Tập mã kho phim đã/đang dùng cho đề lượng giá: phim_doi_ten.json, khoa_cau/*.json, tệp loại trừ."""
    d = Path(de_tren_app)
    ra = set()
    cac = [d / "khoa" / "phim_doi_ten.json", *sorted((d / "khoa_cau").glob("*.json"))]
    for p in cac:
        if p.is_file():
            ra |= set(MA_KHO.findall(p.read_text(encoding="utf-8-sig")))
    lt = Path(loai_tru if loai_tru is not None else THUC_HANH / "MA_KHO_LOAI_TRU.txt")
    if lt.is_file():
        ra |= {x.strip().upper() for x in lt.read_text(encoding="utf-8-sig").splitlines() if x.strip() and not x.startswith("#")}
    return ra


def _doc_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def dung_goi(de, de_tren_app=DE_TREN_APP, loai_tru=None, ep=False):
    """Trả (goi, anh, loi, canh_bao, nguon); anh = {tên tệp: đường dẫn}. loi không rỗng là chặn."""
    de = Path(de)
    loi, cb = [], []
    bo = nap_de.Bo(de)
    loi += [f"{x['tep']} · {x['truong']} · {x['ly_do']}" for x in bo.loi if x["tep"] != "thi_sinh.csv"]
    cb += list(bo.canh_bao)
    try:
        bt = _doc_json(de / "buoi_th.json")
        phim_ma = list(bt["phim"])
        buoi = bt["buoi"]
        phut_l1, phut_l2, an_han = bt["phut_l1"], bt["phut_l2"], bt["an_han_giay"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return None, {}, loi + [f"buoi_th.json không đọc được hoặc thiếu trường: {e}"], cb, {}
    if len(phim_ma) != 3 or len(set(phim_ma)) != 3:
        loi.append("buoi_th.json · phim · phải có đúng 3 mã khác nhau")
    if not buoi or any(not b.get("ma") for b in buoi) or len({b.get("ma") for b in buoi}) != len(buoi):
        loi.append("buoi_th.json · buoi · thiếu mã hay trùng mã")
    # học viên
    hv = []
    try:
        dong = list(csv.reader((de / "hoc_vien.csv").read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
        if [x.strip().lower() for x in dong[0]] != CAC_COT:
            loi.append("hoc_vien.csv · dòng 1 · phải là ma_hv;ho_ten;buoi_dk")
        da = set()
        for k, r in enumerate(dong[1:], 2):
            if not "".join(r).strip():
                continue
            r = (r + ["", "", ""])[:3]
            ma = r[0].strip().upper()
            if not ma or ma in da:
                loi.append(f"hoc_vien.csv · dòng {k} · mã {ma!r} rỗng hoặc trùng")
                continue
            da.add(ma)
            hv.append({"ma_hv": ma, "ho_ten": r[1].strip(), "buoi_dk": r[2].strip()})
    except (OSError, IndexError) as e:
        loi.append(f"hoc_vien.csv · không đọc được: {e}")
    # phim nguồn
    try:
        nguon = {x["ma_de"]: x["ma_kho"] for x in _doc_json(de / "phim_nguon.json")}
    except (OSError, ValueError, KeyError, TypeError) as e:
        nguon = {}
        loi.append(f"phim_nguon.json · không đọc được: {e}")
    kho_cam = ma_kho_luong_gia(de_tren_app, loai_tru)
    sha_luong_gia = {_sha(p.read_bytes()): p.name for p in (Path(de_tren_app) / "phim").glob("*") if p.is_file()}
    phim, anh = [], {}
    for m in phim_ma:
        if m not in bo.de or m not in bo.khoa:
            loi.append(f"đề {m} · thiếu de/{m}.json hay khoa/{m}.json")
            continue
        b = bo.khoa[m].get("b") or {}
        for t, v in (("tru_moi_dau", "0.175"), ("tru_toi_da", "0.75")):
            try:
                ok = Fraction(str(b[t])) == Fraction(v)
            except (KeyError, ValueError, TypeError):
                ok = False
            if not ok:
                loi.append(f"khoa/{m}.json · b.{t} phải bằng {v} (đang {b.get(t)!r})")
        if m not in nguon:
            loi.append(f"phim_nguon.json · thiếu đề {m}")
        elif nguon[m].upper() in kho_cam:
            loi.append(f"đề {m} · mã kho {nguon[m]} đã dùng hay đang chờ cho đề lượng giá")
        tep = bo.de[m]["phim"]["tep"]
        f = de / "phim" / tep
        if f.is_file():
            s = _sha(f.read_bytes())
            if s in sha_luong_gia:
                loi.append(f"đề {m} · phim {tep} trùng đề lượng giá ({sha_luong_gia[s]})")
            anh[tep] = f
        g = de / "giang" / f"{m}.json"
        giang = None
        if g.is_file():
            try:
                giang = _doc_json(g)
                if not isinstance(giang, dict) or not set(giang) <= set("abcd") or not all(isinstance(v, str) for v in giang.values()):
                    loi.append(f"giang/{m}.json · phải là {{a,b,c,d}} mỗi khối một chuỗi")
            except ValueError as e:
                loi.append(f"giang/{m}.json · không đọc được: {e}")
        d = bo.de[m]
        try:
            kh = th_chung.khoa_hv(bo.khoa[m])
        except (KeyError, TypeError, AttributeError) as e:
            loi.append(f"khoa/{m}.json · không dựng được khóa gửi: {e}")
            continue
        phim.append({"ma": m, "de": {"tinh_huong": d["tinh_huong"], "rong": d["phim"]["rong"], "cao": d["phim"]["cao"]},
                     "khoa_hv": kh, "giang": giang, "anh": tep})
    try:
        if bo.chung and _doc_json(DE_TREN_APP / "chung.json") != bo.chung:
            cb.append("chung.json khác DE_TREN_APP/chung.json")
    except (OSError, ValueError):
        pass
    goi = {"chung": th_chung.chung_hv(bo.chung), "phut_l1": phut_l1, "phut_l2": phut_l2, "an_han_giay": an_han,
           "buoi": [{"ma": b["ma"], "ten": b.get("ten", ""), "ngay": b.get("ngay", ""), "phim": phim_ma} for b in buoi],
           "phim": phim, "hoc_vien": hv, "ep": bool(ep)}
    loi += ["quét gói · " + x for x in th_chung.quet_cam(goi)]
    return goi, anh, loi, cb, nguon


def _ok(ten, kq):
    ma, _, nd = kq
    if ma != 200 or (isinstance(nd, dict) and "ma" in nd):
        raise SystemExit(f"{ten} lỗi {ma}: {str(nd)[:300]}")
    return nd


def ghi_md(duong, goi, nguon):
    ngay = time.strftime("%Y-%m-%d")
    dong = ["# Phim đã dùng ở buổi thực hành", "", "Người ghép đề lượng giá loại các phim này ra. File do `nap_thuc_hanh.py` ghi.", "",
            "| Mã đề | Mã kho | Ngày nạp |", "|---|---|---|"]
    dong += [f"| {p['ma']} | {nguon.get(p['ma'], '?')} | {ngay} |" for p in goi["phim"]]
    Path(duong).write_text("\n".join(dong) + "\n", encoding="utf-8")


def chay(de, chi_kiem=False, pin=False, ep=False, da=None, bi_mat=BI_MAT, in_=print, md=None, de_tren_app=DE_TREN_APP, loai_tru=None):
    goi, anh, loi, cb, nguon = dung_goi(de, de_tren_app, loai_tru, ep)
    for x in cb:
        in_("  CẢNH BÁO: " + x)
    if loi:
        for x in loi:
            in_("  LỖI: " + x)
        raise SystemExit(f"KHÔNG NẠP: {len(loi)} lỗi")
    in_(f"Gói: {len(goi['buoi'])} buổi, {len(goi['phim'])} phim, {len(goi['hoc_vien'])} học viên; gói {len(json.dumps(goi, ensure_ascii=False)) // 1024} KB; quét sạch")
    if chi_kiem:
        in_("--chi_kiem: không gửi gì.")
        return goi
    if da is None:
        from du_an import DuAn
        da = DuAn("thu")
    kq = _ok("cc_th_nap", da.rpc("cc_th_nap", goi, khoa="bi_mat"))
    for x in kq.get("canh_bao", []):
        in_("  (máy chủ) " + x)
    for ten, f in sorted(anh.items()):
        b = f.read_bytes()
        _ok(f"cc_th_nap_anh {ten}", da.rpc("cc_th_nap_anh", {"ten": ten, "kieu": KIEU[f.suffix.lower()],
                                                              "b64": base64.b64encode(b).decode("ascii"), "sha": _sha(b)}, khoa="bi_mat"))
    in_(f"Đã nạp {len(goi['phim'])} phim và {len(anh)} ảnh")
    if pin:
        p = f"{secrets.randbelow(10 ** 6):06d}"
        _ok("cc_th_dat_pin", da.rpc("cc_th_dat_pin", {"pin": p}, khoa="bi_mat"))
        Path(bi_mat).mkdir(parents=True, exist_ok=True)
        (Path(bi_mat) / "pin_thuc_hanh.txt").write_text(f"quan_tri_phong={p}\n", encoding="utf-8")
        in_("Đã đặt PIN quản trị phòng, ghi BI_MAT/pin_thuc_hanh.txt (không in)")
    if md is None and Path(de).resolve() == (THUC_HANH / "DE_THUC_HANH").resolve():
        md = THUC_HANH / "PHIM_DA_DUNG_O_BUOI_THUC_HANH.md"
    if md:
        ghi_md(md, goi, nguon)
        in_(f"Đã ghi {md}")
    return goi


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--du_an", required=True, choices=("thu",))
    ap.add_argument("--de", required=True)
    ap.add_argument("--chi_kiem", action="store_true")
    ap.add_argument("--pin", action="store_true")
    ap.add_argument("--ep", action="store_true")
    ap.add_argument("--ghi_md", help="đường dẫn ghi PHIM_DA_DUNG_O_BUOI_THUC_HANH.md (mặc định chỉ ghi khi --de là DE_THUC_HANH thật)")
    a = ap.parse_args(argv)
    chay(a.de, a.chi_kiem, a.pin, a.ep, md=a.ghi_md)


if __name__ == "__main__":
    main()
