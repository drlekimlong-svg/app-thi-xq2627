# -*- coding: utf-8 -*-
"""Nạp đề Bài tập về nhà lên dự án thử (DAC_TA_BAI_TAP_VE_NHA_v0.2.md mục 6.1). Chỉ thư viện chuẩn.

  python -X utf8 nap_bai_tap.py --du_an thu --de <BAI_TAP_VE_NHA/DE> [--chi_kiem] [--ma_moi] [--ep]

Đọc bai_tap.json, bai/, dap_an/, phim/, phim_chu_thich/, phim_nguon.json, hoc_vien.csv; chặn khi sai khuôn, khi chưa có xác nhận
nguồn phim (trừ đề giả có tệp DE_GIA), khi phim trùng đề lượng giá; quét gói rồi gửi cc_bt_nap, cc_bt_nap_anh.
--ma_moi: sinh mã bài tập 6 chữ số, ghi BI_MAT/ma_bai_tap.txt, không in. Chỉ nhận --du_an thu.
"""
import base64
import csv
import hashlib
import json
import re
import secrets
import struct
import sys
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import nap_thuc_hanh as nth  # noqa: E402  (dùng lại ma_kho_luong_gia, không sửa)
import th_chung  # noqa: E402

XQ = Path(__file__).resolve().parents[3]            # .../XQ BỤNG 2026-2027
BI_MAT = Path(__file__).resolve().parents[2] / "BI_MAT"
LUONG_GIA = XQ / "LUONG_GIA_NOI_BO"
NAM_CAU = LUONG_GIA / "NAM_CAU_CO_PHIM_4_DE_v0.1.md"
KIEU = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
MA_BAI = re.compile(r"^BT[0-9]{1,2}$")
MA_KHO = re.compile(r"PH\d{4}")
CAM_THEM = {"xac_nhan", "ma_kho", "tep_drive", "nguon", "diem"}   # mục 6.1.5, ngoài CAM_KHOA của th_chung
CONG_CHO_PHEP = {"tieu_de", "tinh_huong", "rong", "cao"}
TEP_CAU_HINH = ("mo", "han", "xem_den")


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def kich_thuoc(b):
    """(rộng, cao) của JPEG hay PNG, không cần Pillow; None nếu không đọc được."""
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            n = struct.unpack(">H", b[i + 2:i + 4])[0]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + n
    return None


def _doc_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def _gio(s):
    d = datetime.fromisoformat(s)
    if d.tzinfo is None:
        raise ValueError("thiếu múi giờ")
    return d.timestamp()


def _rong(s):
    return not isinstance(s, str) or not s.strip()


def _quet_them(x, duong="$"):
    ra = []
    if isinstance(x, dict):
        for k, v in x.items():
            if k in CAM_THEM:
                ra.append(f"{duong}.{k}")
            ra += _quet_them(v, f"{duong}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            ra += _quet_them(v, f"{duong}[{i}]")
    return ra


def sha_luong_gia(luong_gia=LUONG_GIA):
    """{sha256: đường dẫn tương đối} của mọi ảnh .jpg .jpeg .png trong LUONG_GIA_NOI_BO (cả thư mục con)."""
    g = Path(luong_gia)
    return {_sha(p.read_bytes()): str(p.relative_to(g)) for p in g.rglob("*") if p.is_file() and p.suffix.lower() in KIEU} if g.is_dir() else {}


def dung_goi(de, luong_gia=LUONG_GIA, de_tren_app=None, loai_tru=None, nam_cau=None, ep=False):
    """Trả (goi, anh, loi, canh_bao, nguon); anh = {tên tệp: đường dẫn}. loi không rỗng là chặn."""
    de = Path(de)
    luong_gia = Path(luong_gia)
    de_tren_app = Path(de_tren_app) if de_tren_app is not None else luong_gia / "DE_TREN_APP"
    nam_cau = Path(nam_cau) if nam_cau is not None else luong_gia / NAM_CAU.name
    la_de_gia = (de / "DE_GIA").is_file()
    loi, cb = [], []
    # --- bai_tap.json
    try:
        bt = _doc_json(de / "bai_tap.json")
    except (OSError, ValueError) as e:
        return None, {}, [f"bai_tap.json · không đọc được: {e}"], cb, {}
    gio = {}
    for k in TEP_CAU_HINH:
        try:
            gio[k] = _gio(bt[k])
        except (KeyError, ValueError, TypeError) as e:
            loi.append(f"bai_tap.json · {k} · giờ ISO có múi giờ, lỗi: {e}")
    if len(gio) == 3 and not (gio["mo"] < gio["han"] < gio["xem_den"]):
        loi.append("bai_tap.json · phải có mo < han < xem_den")
    an_han = bt.get("an_han_giay", 120)
    if not isinstance(an_han, int) or isinstance(an_han, bool) or an_han < 0:
        loi.append("bai_tap.json · an_han_giay · phải là số nguyên không âm")
    buoc = bt.get("buoc")
    ids = []
    if not isinstance(buoc, list) or len(buoc) != 7:
        loi.append("bai_tap.json · buoc · phải đúng 7 mục")
        buoc = buoc if isinstance(buoc, list) else []
    for i, b in enumerate(buoc):
        if not isinstance(b, dict) or _rong(b.get("id")) or _rong(b.get("ten")):
            loi.append(f"bai_tap.json · buoc[{i}] · thiếu id hay ten")
            continue
        ids.append(b["id"])
        t = b.get("toi_da")
        if not isinstance(t, int) or isinstance(t, bool) or not 1 <= t <= 2000:
            loi.append(f"bai_tap.json · buoc {b['id']} · toi_da phải là số nguyên 1–2000")
        if not isinstance(b.get("goi_y", ""), str):
            loi.append(f"bai_tap.json · buoc {b['id']} · goi_y phải là chuỗi")
    if len(set(ids)) != len(ids):
        loi.append("bai_tap.json · buoc · id trùng")
    thu_tu = bt.get("thu_tu")
    if not isinstance(thu_tu, list) or not thu_tu or len(set(thu_tu)) != len(thu_tu) or not all(isinstance(m, str) and MA_BAI.match(m) for m in thu_tu):
        loi.append("bai_tap.json · thu_tu · danh sách mã bài ^BT[0-9]{1,2}$, không trùng")
        thu_tu = []
    # --- học viên
    hv = []
    try:
        dong = list(csv.reader((de / "hoc_vien.csv").read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
        if len(dong[0]) < 2 or [x.strip().lower() for x in dong[0][:2]] != ["ma_hv", "ho_ten"]:
            loi.append("hoc_vien.csv · dòng 1 · hai cột đầu phải là ma_hv;ho_ten")
        da = set()
        for k, r in enumerate(dong[1:], 2):
            if not "".join(r).strip():
                continue
            r = (r + ["", ""])[:2]
            ma = r[0].strip().upper()
            if not ma or ma in da:
                loi.append(f"hoc_vien.csv · dòng {k} · mã {ma!r} rỗng hoặc trùng")
                continue
            da.add(ma)
            hv.append({"ma_hv": ma, "ho_ten": r[1].strip()})
    except (OSError, IndexError) as e:
        loi.append(f"hoc_vien.csv · không đọc được: {e}")
    # --- nguồn phim
    try:
        nguon = {x["ma"]: x for x in _doc_json(de / "phim_nguon.json")}
    except (OSError, ValueError, KeyError, TypeError) as e:
        nguon = {}
        loi.append(f"phim_nguon.json · không đọc được: {e}")
    kho_cam = {x.upper() for x in nth.ma_kho_luong_gia(de_tren_app, loai_tru)}
    if nam_cau.is_file():
        kho_cam |= set(MA_KHO.findall(nam_cau.read_text(encoding="utf-8-sig")))
    sha_lg = sha_luong_gia(luong_gia)
    # --- từng bài
    anh, bai_tap = {}, []

    def kiem_anh(thu_muc, o, ctx):
        """Kiểm khối {tep, rong, cao}; trả tên tệp hay None."""
        if not isinstance(o, dict) or _rong(o.get("tep")):
            loi.append(f"{ctx} · thiếu tep")
            return None
        tep = o["tep"]
        f = de / thu_muc / tep
        if not f.is_file():
            loi.append(f"{ctx} · không có tệp {thu_muc}/{tep}")
            return None
        b = f.read_bytes()
        if f.suffix.lower() not in KIEU:
            loi.append(f"{ctx} · {tep} · chỉ nhận .jpg .jpeg .png")
        if f.stem != _sha(b)[:16]:
            loi.append(f"{ctx} · {tep} · tên phải là 16 ký tự đầu SHA-256 ({_sha(b)[:16]})")
        kt = kich_thuoc(b)
        if kt is None or [o.get("rong"), o.get("cao")] != list(kt):
            loi.append(f"{ctx} · {tep} · kích thước khai {o.get('rong')}×{o.get('cao')}, thật {kt}")
        s = _sha(b)
        if s in sha_lg:
            loi.append(f"{ctx} · {tep} · trùng ảnh đề lượng giá ({sha_lg[s]})")
        anh[tep] = f
        return tep

    for ma in thu_tu:
        try:
            b = _doc_json(de / "bai" / f"{ma}.json")
            d = _doc_json(de / "dap_an" / f"{ma}.json")
        except (OSError, ValueError) as e:
            loi.append(f"{ma} · thiếu hay hỏng bai/{ma}.json, dap_an/{ma}.json: {e}")
            continue
        if b.get("ma") != ma or d.get("ma") != ma:
            loi.append(f"{ma} · trường ma trong bai/dap_an phải là {ma}")
        if not isinstance(b.get("thu_tu"), int) or isinstance(b.get("thu_tu"), bool):
            loi.append(f"bai/{ma}.json · thu_tu · phải là số nguyên")
        for k in ("tieu_de", "tinh_huong"):
            if _rong(b.get(k)):
                loi.append(f"bai/{ma}.json · {k} · còn trống")
        tep = kiem_anh("phim", b.get("phim"), f"bai/{ma}.json · phim")
        bu = d.get("buoc")
        if not isinstance(bu, dict) or set(bu) != set(ids):
            loi.append(f"dap_an/{ma}.json · buoc · phải đủ và chỉ có các khóa {sorted(ids)}")
        else:
            for k, v in bu.items():
                if _rong(v):
                    loi.append(f"dap_an/{ma}.json · buoc.{k} · rỗng")
                elif re.search(r"<\s*/?\s*[A-Za-z!]", v):
                    loi.append(f"dap_an/{ma}.json · buoc.{k} · có thẻ HTML, chỉ nhận chữ thuần")
        ct = d.get("chu_thich")
        tep_ct = kiem_anh("phim_chu_thich", ct, f"dap_an/{ma}.json · chu_thich")
        cg = ct.get("chu_giai") if isinstance(ct, dict) else None
        if not isinstance(cg, list) or not cg:
            loi.append(f"dap_an/{ma}.json · chu_thich.chu_giai · cần ít nhất một dòng")
            cg = []
        for i, g in enumerate(cg):
            if not isinstance(g, dict) or any(_rong(g.get(k)) for k in ("mau", "ten_mau", "chu")):
                loi.append(f"dap_an/{ma}.json · chu_giai[{i}] · cần mau, ten_mau, chu không rỗng")
        if isinstance(ct, dict) and isinstance(ct.get("rong"), int) and ct["rong"] > 1200:
            cb.append(f"dap_an/{ma}.json · phim chú thích rộng {ct['rong']} > 1200, nên thu về 1100")
        ghi_chu = d.get("ghi_chu", "")
        if not isinstance(ghi_chu, str):
            loi.append(f"dap_an/{ma}.json · ghi_chu · phải là chuỗi")
            ghi_chu = ""
        # chặn nguồn phim (mục 6.1.2) và mã kho
        n = nguon.get(ma)
        if not la_de_gia and (not n or _rong(n.get("nguon")) or _rong(n.get("xac_nhan"))):
            loi.append(f"phim_nguon.json · {ma} · thiếu nguon hay xac_nhan: chưa có xác nhận nguồn phim thì không nạp")
        if n and not _rong(n.get("ma_kho")) and n["ma_kho"].strip().upper() in kho_cam:
            loi.append(f"phim_nguon.json · {ma} · mã kho {n['ma_kho']} đã dùng hay đang chờ cho đề lượng giá")
        if tep and tep_ct and isinstance(bu, dict):
            bai_tap.append({"ma": ma, "thu_tu": b["thu_tu"],
                            "cong": {"tieu_de": b.get("tieu_de"), "tinh_huong": b.get("tinh_huong"), "rong": b["phim"]["rong"], "cao": b["phim"]["cao"]},
                            "anh": tep,
                            "kin": {"buoc": bu, "ghi_chu": ghi_chu, "chu_giai": cg, "rong": ct["rong"], "cao": ct["cao"]},
                            "anh_chu_thich": tep_ct})
    if len({x["thu_tu"] for x in bai_tap}) != len(bai_tap):
        loi.append("bai/*.json · thu_tu · trùng")
    goi = {"cau_hinh": {**{k: gio.get(k) for k in TEP_CAU_HINH}, "an_han_giay": an_han, "buoc": [{"id": b.get("id"), "ten": b.get("ten"), "goi_y": b.get("goi_y", ""), "toi_da": b.get("toi_da")} for b in buoc]},
           "bai_tap": bai_tap, "hoc_vien": hv, "ep": bool(ep)}
    # --- quét gói (mục 6.1.5)
    loi += ["quét gói · " + x for x in th_chung.quet_cam(goi) + _quet_them(goi)]
    for b in bai_tap:
        thua = set(b["cong"]) - CONG_CHO_PHEP
        if thua:
            loi.append(f"quét gói · {b['ma']} · cong có khóa lạ {sorted(thua)}")
    return goi, anh, loi, cb, nguon


def _ok(ten, kq):
    ma, _, nd = kq
    if ma != 200 or (isinstance(nd, dict) and "ma" in nd):
        raise SystemExit(f"{ten} lỗi {ma}: {str(nd)[:300]}")
    return nd


def chay(de, chi_kiem=False, ma_moi=False, ep=False, da=None, bi_mat=BI_MAT, in_=print, **kw):
    goi, anh, loi, cb, nguon = dung_goi(de, ep=ep, **kw)
    for x in cb:
        in_("  CẢNH BÁO: " + x)
    if loi:
        for x in loi:
            in_("  LỖI: " + x)
        raise SystemExit(f"KHÔNG NẠP: {len(loi)} lỗi")
    in_(f"Gói: {len(goi['bai_tap'])} bài, {len(goi['hoc_vien'])} học viên, {len(anh)} ảnh; gói {len(json.dumps(goi, ensure_ascii=False)) // 1024} KB; quét sạch")
    if chi_kiem:
        in_("--chi_kiem: không gửi gì.")
        return goi
    if da is None:
        from du_an import DuAn
        da = DuAn("thu")      # lược đồ bt không bị chan_thu_xq
    # học viên đã có ở máy chủ mà tệp mới không còn: giữ, chỉ cảnh báo (mục 6.1.8)
    ma, _, kv = da.rpc("cc_bt_keo_ve", {}, khoa="bi_mat")
    if ma == 200 and isinstance(kv, dict) and isinstance(kv.get("hoc_vien"), list):
        thieu = {h["ma_hv"] for h in kv["hoc_vien"]} - {h["ma_hv"] for h in goi["hoc_vien"]}
        if thieu:
            in_(f"  CẢNH BÁO: {len(thieu)} học viên có trên máy chủ mà không có trong hoc_vien.csv mới (giữ nguyên)")
    kq = _ok("cc_bt_nap", da.rpc("cc_bt_nap", goi, khoa="bi_mat"))
    for x in kq.get("canh_bao", []):
        in_("  (máy chủ) " + x)
    for ten, f in sorted(anh.items()):
        b = f.read_bytes()
        _ok(f"cc_bt_nap_anh {ten}", da.rpc("cc_bt_nap_anh", {"ten": ten, "kieu": KIEU[f.suffix.lower()],
                                                              "b64": base64.b64encode(b).decode("ascii"), "sha": _sha(b)}, khoa="bi_mat"))
    in_(f"Đã nạp {len(goi['bai_tap'])} bài và {len(anh)} ảnh")
    f_ma = Path(bi_mat) / "ma_bai_tap.txt"
    if ma_moi:
        m = f"{secrets.randbelow(10 ** 6):06d}"
        _ok("cc_bt_dat_ma", da.rpc("cc_bt_dat_ma", {"ma": m}, khoa="bi_mat"))
        Path(bi_mat).mkdir(parents=True, exist_ok=True)
        f_ma.write_text(f"ma_bai_tap={m}\n", encoding="utf-8")
        in_("Đã đặt mã bài tập, ghi BI_MAT/ma_bai_tap.txt (không in)")
    elif not f_ma.exists():
        in_("  CẢNH BÁO: chưa có BI_MAT/ma_bai_tap.txt, có thể máy chủ chưa có mã bài tập: chạy lại với --ma_moi")
    return goi


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--du_an", required=True, choices=("thu",))
    ap.add_argument("--de", required=True)
    ap.add_argument("--chi_kiem", action="store_true")
    ap.add_argument("--ma_moi", action="store_true")
    ap.add_argument("--ep", action="store_true")
    a = ap.parse_args(argv)
    chay(a.de, a.chi_kiem, a.ma_moi, a.ep)


if __name__ == "__main__":
    main()
