"""Trình nạp tối thiểu cho phép kiểm: dựng dữ liệu cc_nap từ kiem_online/de_gia (đề giả), nạp qua cc_nap, cc_nap_phim.
Không phải trình nạp thật (gói công cụ laptop dựng dong_bo_len.py); chỉ dùng cùng định dạng cc_nap (O0 9.4)."""
import base64
import sys
from pathlib import Path

sys.dont_write_bytecode = True
DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parent / "cong_cu_online"))
import phan2  # noqa: E402  (đưa APP_THI vào sys.path)
import nap_de  # noqa: E402

DE_GIA = DAY / "de_gia"
MA_BUOI = "XQ2627-KIEM"

# Cấu hình chuẩn của phép kiểm: đợt 1 đủ ba phần (có lt), đợt 2 có phần 2 không lt (giay_phan_2, giay_lam riêng đợt), đợt 3 không phần 2,
# đợt 4 để tạo bài từ tệp, đợt 5 có lt không phần 2 (giay_lt, giay_lam riêng đợt).
DOT_CHUAN = [
    {"so": 1, "nhom": 1, "de": "TH1", "gio": "07:30", "lt": "LT1", "cau": "CP1"},
    {"so": 2, "nhom": 2, "de": "TH2", "gio": "07:55", "cau": "CP2", "giay_phan_2": 300, "giay_lam": 300},
    {"so": 3, "nhom": 3, "de": "TH2", "gio": "08:20"},
    {"so": 4, "nhom": 4, "de": "TH3", "gio": "08:45", "cau": "CP3"},
    {"so": 5, "nhom": 5, "de": "TH2", "gio": "09:10", "lt": "LT1", "giay_lt": 120, "giay_lam": 90},
]
# nhóm → số người; nhóm 0 là thí sinh thử (xoa_bai_thu)
NGUOI = {1: 8, 2: 4, 3: 3, 4: 2, 0: 2}


def ma(nhom, i):
    return f"HVK{nhom}{i:02d}"


def thi_sinh(nguoi=None):
    out = []
    for nhom, n in (nguoi or NGUOI).items():
        for i in range(1, n + 1):
            out.append({"ma_hv": ma(nhom, i), "ho_ten": f"Thí sinh giả {ma(nhom, i)}", "nhom": nhom, "may": f"{i:02d}"})
    return out


def dung_cau_hinh(dot=None, nguoi=None, thu_muc=DE_GIA, ma_buoi=MA_BUOI):
    """Trả (d cho cc_nap, danh sách phim [{ten, kieu, b64, rong, cao, sha}], bo) từ thư mục đề."""
    thu_muc = Path(thu_muc)
    bo = nap_de.Bo(thu_muc)
    b2 = phan2.nap_bo_cau(thu_muc)
    blt = phan2.nap_bo_lt(thu_muc)
    b = bo.buoi
    dots = [dict(x) for x in (dot or DOT_CHUAN)]
    loi_chung = [{"tep": x["tep"], "truong": x["truong"]} for x in bo.loi_chung + b2["loi_chung"] + blt["loi_chung"]]
    buoi = {"ma_buoi": ma_buoi, "ngay": b.get("ngay"), "giay_lam": b["giay_lam"], "giay_phan_2": b["giay_phan_2"],
            "giay_lt": b["giay_lt"], "an_han_giay": b["an_han_giay"], "may_thi": b["may_thi"], "may_du_phong": b["may_du_phong"],
            "nguong_roi_giay": 30, "diem": b.get("diem"), "diem_lt": b.get("diem_lt"), "loi_chung": loi_chung,
            "canh_bao": ["Cảnh báo thử: phim PNG chưa ẩn danh"]}
    ts = thi_sinh(nguoi)
    de_dung = sorted({x["de"] for x in dots})
    de_ck, phim_ten = [], {}
    for m in de_dung:
        de = bo.de[m]
        p = thu_muc / "phim" / de["phim"]["tep"]
        de_ck.append({"ma_de": m, "noi_dung": nap_de.de_cho_may_thi(de, bo.chung), "phim": de["phim"]["tep"],
                      "rong": de["phim"]["rong"], "cao": de["phim"]["cao"], "sha": nap_de.sha(p)})
        phim_ten[de["phim"]["tep"]] = (de["phim"]["rong"], de["phim"]["cao"])
    bo_cau = sorted({x["cau"] for x in dots if x.get("cau")})
    bo_lt = sorted({x["lt"] for x in dots if x.get("lt")})
    cau_dao, cau_phim = [], []
    for t in ts:
        for c in bo_cau:
            cau_dao.append({"ma_hv": t["ma_hv"], "ma_bo": c, "noi_dung": phan2.cau_cho_may_thi(b2["cau"][c], t["ma_hv"], ma_buoi)})
        for c in bo_lt:
            cau_dao.append({"ma_hv": t["ma_hv"], "ma_bo": c, "noi_dung": phan2.lt_cho_may_thi(blt["lt"][c], t["ma_hv"], ma_buoi)})
    for c in bo_cau:
        for x in b2["cau"][c]["cau"]:
            cau_phim.append({"ma_bo": c, "cau": x["id"], "phim": x["phim"]["tep"]})
            phim_ten[x["phim"]["tep"]] = (x["phim"]["rong"], x["phim"]["cao"])
    for x in dots:
        x["sha_de"], x["sha_khoa"] = bo.sha_de.get(x["de"]), bo.sha_khoa.get(x["de"])
        if x.get("cau"):
            x["sha_cau"], x["sha_khoa_cau"] = b2["sha_cau"].get(x["cau"]), b2["sha_khoa"].get(x["cau"])
        if x.get("lt"):
            x["sha_lt"], x["sha_khoa_lt"] = blt["sha_lt"].get(x["lt"]), blt["sha_khoa"].get(x["lt"])
        x["loi"] = []
        x.setdefault("ten", f"Đợt {x['so']}")
    phim = []
    for ten, (r, c) in sorted(phim_ten.items()):
        p = thu_muc / "phim" / ten
        phim.append({"ten": ten, "kieu": "image/png" if p.suffix == ".png" else "image/jpeg", "b64": base64.b64encode(p.read_bytes()).decode(),
                     "rong": r, "cao": c, "sha": nap_de.sha(p)})
    d = {"buoi": buoi, "dot": dots, "de_cong_khai": de_ck, "thi_sinh": ts, "cau_dao": cau_dao, "cau_phim": cau_phim}
    return d, phim, bo


def nap(da, dot=None, nguoi=None, thu_muc=DE_GIA, ma_buoi=MA_BUOI):
    """Nạp phim rồi cấu hình bằng khóa bí mật. Trả kết quả cc_nap."""
    d, phim, _ = dung_cau_hinh(dot, nguoi, thu_muc, ma_buoi)
    da_co = {x["ten"]: x["sha"] for x in da.rpc("cc_nap", {"chi_doc": True}, khoa="bi_mat")[2].get("phim", [])}
    for p in phim:
        if da_co.get(p["ten"]) == p["sha"]:
            continue   # phim đã có, cùng sha: khỏi đẩy lại
        ma_, _, kq = da.rpc("cc_nap_phim", p, khoa="bi_mat")
        if ma_ != 200 or kq.get("ok") is not True:
            raise SystemExit(f"cc_nap_phim lỗi {ma_}: {kq}")
    ma_, _, kq = da.rpc("cc_nap", d, khoa="bi_mat")
    if ma_ != 200:
        raise SystemExit(f"cc_nap lỗi {ma_}: {str(kq)[:300]}")
    return kq
