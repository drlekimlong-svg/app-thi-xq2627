# -*- coding: utf-8 -*-
"""Đẩy đề (không khóa) từ laptop lên app thi trên mạng (O0 mục 9.1). Chỉ thư viện chuẩn.

  python -X utf8 dong_bo_len.py --du_an thu --de <DE_TREN_APP> [--chi_kiem] [--pin]
  (dự án thật cần thêm --cho_phep_that, chỉ khi anh đồng ý trong khung chat)

--chi_kiem: chỉ dựng gói và in tóm tắt, không gọi mạng.  --pin: sinh PIN giám thị (8 chữ số), quản lý (10 ký tự),
đặt lên máy chủ, ghi BI_MAT/pin_<du_an>.txt và in ra một lần.
Không bao giờ đưa vào gói: khoa/, khoa_cau/, khoa_lt/, bản soạn, nguồn, mã thẻ.
"""
import base64
import json
import secrets
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phan2  # noqa: E402  (thêm APP_THI vào sys.path)
import nap_de  # noqa: E402

BI_MAT = Path(__file__).resolve().parents[2] / "BI_MAT"
KIEU = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
TU_CAM_KHOA = {"dap_an", "nguon", "khoa", "khoa_cau", "khoa_lt", "ban_soan"}   # tên khóa JSON không được có trong gói
CHU_PIN = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789"


def _rut(*ds):
    """[{tep, truong}] không trùng, từ các danh sách {tep, truong, ly_do}; ly_do ở lại laptop."""
    ra, thay = [], set()
    for d in ds:
        for x in d:
            k = (x["tep"], x["truong"])
            if k not in thay:
                thay.add(k)
                ra.append({"tep": x["tep"], "truong": x["truong"]})
    return ra


def dung_goi(thu_muc_de, ma_buoi=None):
    """Trả (gói cc_nap, {tên phim: đường dẫn}, lỗi đầy đủ [{tep, truong, ly_do}]).
    ma_buoi: thay mã buổi của buoi.json (lam_moi_thu.py dùng để máy thi còn bài tạm buổi cũ tự xóa)."""
    t = Path(thu_muc_de)
    bo, cau, lt = nap_de.Bo(t), phan2.nap_bo_cau(t), phan2.nap_bo_lt(t)
    b = bo.buoi
    if not b.get("ma_buoi"):
        raise SystemExit("buoi.json thiếu ma_buoi hoặc không đọc được: " + "; ".join(x["ly_do"] for x in bo.loi_chung[:2]))
    ma_buoi = ma_buoi or b["ma_buoi"]
    chung = bo.loi_chung + bo.loi_ts + cau["loi_chung"] + lt["loi_chung"]
    dots = [d for d in b.get("dot", []) if isinstance(d, dict)]
    phim = {}   # tên -> đường dẫn

    def them_phim(ten):
        f = t / "phim" / ten
        if f.is_file():
            phim[ten] = f

    dot_ra = []
    for d in dots:
        de, c, l = d["de"], d.get("cau"), d.get("lt")
        loi = bo.loi_de.get(de, []) + (cau["loi_bo"].get(c, []) if c else []) + (lt["loi_bo"].get(l, []) if l else [])
        dot_ra.append({"so": d["so"], "ten": d.get("ten") or f"Đợt {d['so']}", "nhom": d.get("nhom"), "de": de, "cau": c, "lt": l, "gio": d.get("gio"),
                       "giay_lt": d.get("giay_lt"), "giay_phan_2": d.get("giay_phan_2"), "giay_lam": d.get("giay_lam"),   # 17.2: thời gian riêng đợt
                       "loi": _rut(loi), "sha_de": bo.sha_de.get(de), "sha_khoa": bo.sha_khoa.get(de),
                       "sha_cau": cau["sha_cau"].get(c) if c else None, "sha_khoa_cau": cau["sha_khoa"].get(c) if c else None,
                       "sha_lt": lt["sha_lt"].get(l) if l else None, "sha_khoa_lt": lt["sha_khoa"].get(l) if l else None})
    toan_loi = chung + [x for d in dots for x in (bo.loi_de.get(d["de"], []) + (cau["loi_bo"].get(d.get("cau"), []) if d.get("cau") else [])
                                               + (lt["loi_bo"].get(d.get("lt"), []) if d.get("lt") else []))]

    de_ra = []
    for ma in sorted({d["de"] for d in dots} & set(bo.de)):
        de = bo.de[ma]
        ph = de["phim"]["tep"]
        them_phim(ph)
        de_ra.append({"ma_de": ma, "noi_dung": nap_de.de_cho_may_thi(de, bo.chung), "phim": ph, "rong": de["phim"]["rong"], "cao": de["phim"]["cao"],
                      "sha": nap_de.sha(phim[ph]) if ph in phim else None})

    bo_cau = sorted(m for m in cau["cau"] if not cau["loi_bo"].get(m))
    bo_lt = sorted(m for m in lt["lt"] if not lt["loi_bo"].get(m))
    if set(bo_cau) & set(bo_lt):
        raise SystemExit("Tên bộ câu phim và bộ lý thuyết trùng nhau: " + ", ".join(sorted(set(bo_cau) & set(bo_lt))))
    cau_dao, cau_phim = [], []
    for m in bo_cau:
        for c in cau["cau"][m]["cau"]:
            them_phim(c["phim"]["tep"])
            cau_phim.append({"ma_bo": m, "cau": c["id"], "phim": c["phim"]["tep"]})
    ts = [{"ma_hv": x["ma_hv"], "ho_ten": x["ho_ten"], "nhom": x["nhom"], "may": x["may"]} for x in bo.thi_sinh.values()]
    # Mỗi thí sinh chỉ nhận bộ của đợt nhóm mình, đợt ngay sau đó (người trễ vào ca kế tiếp) và đợt không gắn nhóm (đợt bù),
    # để gói 4 ca × 30 người với 4 đề lý thuyết dài dưới 5 MB (11/12/2026). Nhóm không có đợt nào thì nhận mọi bộ như cũ.
    # shortcut: thí sinh vào đợt khác hai đợt đó sẽ không có câu đảo (máy chủ trả de2, lt rỗng); khi cần thì nạp lại gói.
    so_dot = sorted(d["so"] for d in dots)
    dau = {}
    for d in dots:
        if d.get("nhom") not in (None, ""):
            dau[int(d["nhom"])] = min(dau.get(int(d["nhom"]), d["so"]), d["so"])

    def bo_can(nhom):
        k0 = dau.get(nhom)
        if k0 is None:
            return None
        sau = [s for s in so_dot if s > k0][:1]
        return {m for d in dots if d.get("nhom") in (None, "") or d["so"] in [k0] + sau for m in (d.get("cau"), d.get("lt")) if m}

    for x in ts:
        can = bo_can(x["nhom"])
        for m in bo_cau:
            if can is None or m in can:
                cau_dao.append({"ma_hv": x["ma_hv"], "ma_bo": m, "noi_dung": phan2.cau_cho_may_thi(cau["cau"][m], x["ma_hv"], ma_buoi)})
        for m in bo_lt:
            if can is None or m in can:
                cau_dao.append({"ma_hv": x["ma_hv"], "ma_bo": m, "noi_dung": phan2.lt_cho_may_thi(lt["lt"][m], x["ma_hv"], ma_buoi)})

    buoi = {"ma_buoi": ma_buoi, "ngay": b.get("ngay"), "giay_lam": b.get("giay_lam"), "giay_phan_2": b.get("giay_phan_2"), "giay_lt": b.get("giay_lt"),
            "an_han_giay": b.get("an_han_giay", 30), "may_thi": b.get("may_thi"), "may_du_phong": list(b.get("may_du_phong", [])),
            "nguong_roi_giay": b.get("nguong_roi_giay", 30), "diem": cau["diem"], "diem_lt": lt["diem_lt"],
            "loi_chung": _rut(chung), "canh_bao": list(bo.canh_bao)}
    goi = {"buoi": buoi, "dot": dot_ra, "de_cong_khai": de_ra, "thi_sinh": ts, "cau_dao": cau_dao, "cau_phim": cau_phim}
    return goi, phim, toan_loi


def quet(goi):
    """Dừng (SystemExit) nếu gói có dấu hiệu lộ khóa: tên khóa JSON cấm, hay chuỗi mã thẻ XQB-LG."""
    xau = []

    def di(x, duong):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in TU_CAM_KHOA:
                    xau.append(f"khóa JSON '{k}' ở {duong}")
                di(v, f"{duong}.{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                di(v, f"{duong}[{i}]")
        elif isinstance(x, str) and "XQB-LG" in x:
            xau.append(f"chuỗi XQB-LG ở {duong}")
    di(goi, "goi")
    if xau:
        raise SystemExit("DỪNG, gói có dấu hiệu lộ khóa: " + "; ".join(xau[:5]))


def chan_nap(goi, tt):
    """Luật chặn A4/N3 từ trạng thái trên mạng (tt = kết quả cc_nap chi_doc). Trả danh sách lý do (rỗng là cho phép)."""
    ly = []
    theo_so = {d["so"]: d for d in goi["dot"]}
    chay = {x["so"]: x for x in tt.get("dot_tt", []) if x.get("tt") != "chua_mo"}
    if chay and goi["buoi"]["loi_chung"]:
        ly.append("Đã có đợt mở hoặc đã chạy, mà bộ đề mới có lỗi chung: " + "; ".join(f"{x['tep']} {x['truong']}" for x in goi["buoi"]["loi_chung"][:3]))
    for so, x in sorted(chay.items()):
        d = theo_so.get(so)
        if d is None:
            ly.append(f"Đợt {so} đã mở hoặc đã chạy mà bộ mới bỏ đợt này")
            continue
        if d["loi"]:
            ly.append(f"Đợt {so} đã mở hoặc đã chạy mà đề, khóa của đợt có lỗi trong bộ mới: " + "; ".join(f"{y['tep']} {y['truong']}" for y in d["loi"][:3]))
        if x.get("lt_bat") and not d.get("lt"):
            ly.append(f"Đợt {so} đã bật lý thuyết mà bộ mới bỏ bộ lý thuyết của đợt")
    co = {t["ma_hv"] for t in goi["thi_sinh"]}
    mat = [m for m in tt.get("ma_co_bai", []) if m not in co]
    if mat:
        ly.append("Bản mới làm mất mã đã có bài: " + ", ".join(sorted(mat)[:5]))
    return ly


def tom_tat(goi, phim, toan_loi, in_=print):
    kich = len(json.dumps(goi, ensure_ascii=False).encode("utf-8"))
    bo_cau = {x["ma_bo"] for x in goi["cau_phim"]}
    in_(f"Buổi {goi['buoi']['ma_buoi']}: {len(goi['dot'])} đợt, {len(goi['de_cong_khai'])} đề, {len(bo_cau)} bộ câu phim, "
        f"{len({x['ma_bo'] for x in goi['cau_dao']})} bộ (cả lý thuyết) trong cau_dao, {len(goi['thi_sinh'])} thí sinh, {len(goi['cau_dao'])} dòng cau_dao")
    in_(f"Cỡ gói cc_nap: {kich / 1024:.0f} KB; phim cần có trên mạng: {len(phim)} tệp ({sum(p.stat().st_size for p in phim.values()) / 1024:.0f} KB)")
    if kich > 5_000_000:
        in_("  CẢNH BÁO: gói trên 5 MB, có thể bị máy chủ từ chối")
    in_(f"Đợt có lỗi chặn Mở vào: {sum(1 for d in goi['dot'] if d['loi'])}; lỗi chung: {len(goi['buoi']['loi_chung'])}")
    for x in toan_loi[:20]:
        in_(f"  LỖI {x['tep']} · {x['truong']} · {x['ly_do']}")


def sinh_pin():
    return "".join(secrets.choice("0123456789") for _ in range(8)), "".join(secrets.choice(CHU_PIN) for _ in range(10))


def _ok(ten, kq):
    ma, _, nd = kq
    if ma != 200 or (isinstance(nd, dict) and "ma" in nd):
        raise SystemExit(f"{ten} lỗi {ma}: {str(nd)[:300]}")
    return nd


def chay(du_an, de, chi_kiem=False, pin=False, cho_phep_that=False, da=None, bi_mat=BI_MAT, in_=print, ma_buoi=None):
    goi, phim, toan_loi = dung_goi(de, ma_buoi)
    tom_tat(goi, phim, toan_loi, in_)
    quet(goi)
    if chi_kiem:
        in_("--chi_kiem: không gửi gì.")
        if pin:
            in_("(--pin bị bỏ qua khi --chi_kiem)")
        return goi
    if da is None:
        from du_an import DuAn
        da = DuAn(du_an, cho_phep_that)
        da.chan_thu_xq()
    tt = _ok("cc_nap chi_doc", da.rpc("cc_nap", {"chi_doc": True}, khoa="bi_mat"))
    ly = chan_nap(goi, tt)
    if ly:
        raise SystemExit("KHÔNG NẠP: " + " | ".join(ly))
    kq = _ok("cc_nap", da.rpc("cc_nap", goi, khoa="bi_mat"))
    in_(f"Đã nạp cấu hình: {str(kq)[:200]}")
    co = {x["ten"]: x["sha"] for x in tt.get("phim", [])}
    gui = 0
    for ten, f in sorted(phim.items()):
        sha = nap_de.sha(f)
        if co.get(ten) == sha:
            continue
        rong, cao = nap_de.kich_thuoc_anh(f) or (None, None)
        _ok(f"cc_nap_phim {ten}", da.rpc("cc_nap_phim", {"ten": ten, "kieu": KIEU.get(f.suffix.lower(), "application/octet-stream"),
                                                          "b64": base64.b64encode(f.read_bytes()).decode("ascii"), "rong": rong, "cao": cao, "sha": sha}, khoa="bi_mat"))
        gui += 1
    in_(f"Phim: gửi {gui}, đã có sẵn và giống {len(phim) - gui}")
    if pin:
        gt, ql = sinh_pin()
        _ok("cc_dat_pin giam_thi", da.rpc("cc_dat_pin", {"vai": "giam_thi", "pin": gt}, khoa="bi_mat"))
        _ok("cc_dat_pin quan_ly", da.rpc("cc_dat_pin", {"vai": "quan_ly", "pin": ql}, khoa="bi_mat"))
        Path(bi_mat).mkdir(parents=True, exist_ok=True)
        (Path(bi_mat) / f"pin_{du_an}.txt").write_text(f"giam_thi: {gt}\nquan_ly: {ql}\n", encoding="utf-8")
        in_(f"PIN (in một lần, đã ghi BI_MAT/pin_{du_an}.txt): giám thị {gt} · quản lý {ql}")
    return goi


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--du_an", required=True, choices=("thu", "that"))
    ap.add_argument("--de", required=True)
    ap.add_argument("--chi_kiem", action="store_true")
    ap.add_argument("--pin", action="store_true")
    ap.add_argument("--cho_phep_that", action="store_true")
    a = ap.parse_args(argv)
    chay(a.du_an, a.de, a.chi_kiem, a.pin, a.cho_phep_that)


if __name__ == "__main__":
    main()
