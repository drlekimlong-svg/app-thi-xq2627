# -*- coding: utf-8 -*-
"""Phép kiểm công cụ laptop trang thực hành (gói T3): nap_thuc_hanh.py, keo_ve_th.py.
  python -X utf8 kiem_online/kiem_nap_th.py [--khong_mang]
(a) không mạng; (b) có mạng, chỉ dự án thử (nạp de_gia_th, đặt PIN, kéo về). Không xóa dữ liệu dự án thử."""
import csv
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parent / "cong_cu_online"))
import keo_ve_th  # noqa: E402
import nap_thuc_hanh as nap  # noqa: E402
import th_chung  # noqa: E402

DE_GIA_TH = DAY / "de_gia_th"
KQ = []


def dat(ten, ok, chi_tiet=""):
    KQ.append(bool(ok))
    print(("ĐẠT  " if ok else "HỎNG ") + ten + (f" · {chi_tiet}" if chi_tiet and not ok else ""))


def sao(thu_muc):
    d = Path(thu_muc) / "de"
    shutil.copytree(DE_GIA_TH, d)
    return d


def sua(p, f):
    x = json.loads(p.read_text(encoding="utf-8"))
    f(x)
    p.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")


def ko_lq(tmp, phim_lg=(), doi_ten="", khoa_cau="", loai_tru=None):
    """DE_TREN_APP giả: phim_lg là danh sách (tên, byte)."""
    d = Path(tmp) / "lg"
    (d / "phim").mkdir(parents=True)
    (d / "khoa").mkdir()
    (d / "khoa_cau").mkdir()
    for ten, b in phim_lg:
        (d / "phim" / ten).write_bytes(b)
    (d / "khoa" / "phim_doi_ten.json").write_text(doi_ten or "[]", encoding="utf-8")
    (d / "khoa_cau" / "CP1.json").write_text(khoa_cau or "{}", encoding="utf-8")
    return d, (loai_tru or Path(tmp) / "khong_co.txt")


def tinh(de, lg, lt):
    goi, anh, loi, cb, nguon = nap.dung_goi(de, lg, lt)
    return goi, loi


def phan_a():
    with tempfile.TemporaryDirectory() as tmp:
        lg, lt = ko_lq(tmp)
        goi, loi = tinh(DE_GIA_TH, lg, lt)
        dat("A1 đề giả: không lỗi, 3 buổi, 3 phim, 70 học viên", not loi and len(goi["buoi"]) == 3 and len(goi["phim"]) == 3 and len(goi["hoc_vien"]) == 70, str(loi[:3]))
        dat("A2 gói sạch (quet_cam rỗng, không barem, phien_ban, diem)", not th_chung.quet_cam(goi) and "barem" not in goi["chung"] and "phien_ban" not in goi["chung"], str(th_chung.quet_cam(goi)[:3]))
        dat("A3 ảnh: mỗi phim có tệp", all((DE_GIA_TH / "phim" / p["anh"]).is_file() for p in goi["phim"]))

        d = sao(Path(tmp) / "a4")
        sua(d / "khoa" / "TH1.json", lambda k: k["b"].__setitem__("tru_moi_dau", 0.25))
        _, loi = tinh(d, lg, lt)
        dat("A4 chặn khi khóa trừ 0.25", any("tru_moi_dau" in x for x in loi), str(loi))

        d = sao(Path(tmp) / "a5")
        sua(d / "khoa" / "TH2.json", lambda k: k["b"].__setitem__("tru_toi_da", 1))
        _, loi = tinh(d, lg, lt)
        dat("A5 chặn khi trần trừ khác 0.75", any("tru_toi_da" in x for x in loi), str(loi))

        tep = json.loads((DE_GIA_TH / "de" / "TH1.json").read_text(encoding="utf-8"))["phim"]["tep"]
        lg2, lt2 = ko_lq(Path(tmp) / "a6", [("doi.jpg", (DE_GIA_TH / "phim" / tep).read_bytes())])
        _, loi = tinh(DE_GIA_TH, lg2, lt2)
        dat("A6 chặn khi phim trùng SHA với phim đề lượng giá", any("trùng đề lượng giá" in x for x in loi), str(loi))

        d = sao(Path(tmp) / "a7")
        sua(d / "phim_nguon.json", lambda x: x[0].__setitem__("ma_kho", "PH0099"))
        lg3, lt3 = ko_lq(Path(tmp) / "a7b", doi_ten='[{"ten_goc": "PH0099_ab.jpg"}]')
        _, loi = tinh(d, lg3, lt3)
        dat("A7 chặn mã kho có trong phim_doi_ten.json", any("PH0099" in x for x in loi), str(loi))
        lg4, lt4 = ko_lq(Path(tmp) / "a7c", khoa_cau='{"nguon": {"f1": "ứng viên PH0099"}}')
        _, loi = tinh(d, lg4, lt4)
        dat("A8 chặn mã kho có trong khoa_cau", any("PH0099" in x for x in loi), str(loi))
        lg5, lt5 = ko_lq(Path(tmp) / "a7d")
        lt5.write_text("# chờ duyệt\nph0099\n", encoding="utf-8")
        _, loi = tinh(d, lg5, lt5)
        dat("A9 chặn mã kho trong MA_KHO_LOAI_TRU.txt", any("PH0099" in x for x in loi), str(loi))

        d = sao(Path(tmp) / "a10")
        sua(d / "de" / "TH3.json", lambda x: x.__setitem__("tinh_huong", "Ca thật PH0099 ở đây"))
        _, loi = tinh(d, lg, lt)
        dat("A10 gói có mã kho thì quét chặn", any("quét gói" in x for x in loi), str(loi))

        d = sao(Path(tmp) / "a11")
        (d / "hoc_vien.csv").write_text("ma_hv;ho_ten;buoi_dk\nA1;x;\na1;y;\n", encoding="utf-8")
        _, loi = tinh(d, lg, lt)
        dat("A11 chặn học viên trùng mã (không phân biệt hoa thường)", any("trùng" in x for x in loi), str(loi))
        (d / "hoc_vien.csv").write_text("ma;ho_ten\nA1;x\n", encoding="utf-8")
        _, loi = tinh(d, lg, lt)
        dat("A12 chặn sai tên cột hoc_vien.csv", any("ma_hv;ho_ten;buoi_dk" in x for x in loi), str(loi))

        d = sao(Path(tmp) / "a13")
        sua(d / "buoi_th.json", lambda x: x.__setitem__("phim", ["TH1", "TH2"]))
        _, loi = tinh(d, lg, lt)
        dat("A13 chặn khi không đủ 3 phim", any("3 mã" in x for x in loi), str(loi))

        (Path(tmp) / "a14").mkdir()
        try:
            nap.main(["--du_an", "that", "--de", str(DE_GIA_TH), "--chi_kiem"])
            ok = False
        except SystemExit:
            ok = True
        dat("A14 từ chối --du_an that", ok)
        try:
            nap.chay(DE_GIA_TH, chi_kiem=True, in_=lambda *_: None, de_tren_app=lg, loai_tru=lt)
            ok = True
        except SystemExit:
            ok = False
        dat("A15 --chi_kiem chạy được trên đề giả", ok)

        # bảng lỗi chung (keo_ve_th)
        import nap_de
        bo = nap_de.Bo(DE_GIA_TH)
        k = bo.khoa["TH1"]
        h = k["b"]["dau_hieu"][0]
        v = h["vong"][0]
        o1 = {i: x["dat"][0] for i, x in k["a"]["o"].items() if x.get("dat")}
        tl_tot = {"a": o1, "b": [{"nhan": (h.get("nhan_nhan") or ["haustra"])[0], "x": v["x"], "y": v["y"]}], "c": {"van_de": k["c"]["van_de"]["dung"][0]}, "d": {"viec": []}}
        tl_sai = {"a": {}, "b": [{"nhan": "nhan_la", "x": 1, "y": 1}], "c": {}, "d": {"viec": []}}
        kq = {"buoi": [{"ma": "B1", "phim": ["TH1", "TH2", "TH3"]}], "bai": [
            {"buoi": "B1", "ma_hv": "X1", "so": 1, "luot": 1, "tra_loi": tl_tot},
            {"buoi": "B1", "ma_hv": "X2", "so": 1, "luot": 1, "tra_loi": tl_sai}]}
        rows, gc = keo_ve_th.dung_bang("B1", kq, bo)
        tim = [r for r in rows if r[2] == "b" and r[3].startswith(h["id"]) and r[4] == "tìm ra"]
        dat("A16 bảng lỗi chung: tỉ lệ tìm ra dấu hiệu = 0,500 (1/2 bài)", tim and tim[0][6] == 1 and tim[0][7] == "0,500", str(tim))
        dat("A17 bảng lỗi chung: có dòng nhãn sai", any(r[3] == "nhãn sai" and r[6] == 1 for r in rows) or any(r[3] == "nhãn sai" for r in rows), str([r for r in rows if r[3] == "nhãn sai"]))
        dat("A18 bảng lỗi chung: không có cột điểm", "diem" not in "".join(keo_ve_th.COT) and all(r[0] == "TH1" for r in rows))


def phan_b():
    from du_an import DuAn
    da = DuAn("thu")
    bm = DAY.parents[1] / "BI_MAT"
    ra = []
    goi = nap.chay(DE_GIA_TH, pin=True, da=da, bi_mat=bm, in_=lambda x: ra.append(x), de_tren_app=nap.DE_TREN_APP)
    dat("B1 nap_thuc_hanh --pin chạy trên dự án thử", len(goi["phim"]) == 3 and any("PIN" in x for x in ra))
    pin_f = bm / "pin_thuc_hanh.txt"
    pin = pin_f.read_text(encoding="utf-8").strip().split("=", 1)[1] if pin_f.exists() else ""
    dat("B2 pin_thuc_hanh.txt một dòng quan_tri_phong=<6 số>", pin_f.exists() and pin_f.read_text(encoding="utf-8").count("\n") == 1 and pin.isdigit() and len(pin) == 6)
    dat("B3 PIN không có trong lời in của công cụ", all(pin not in x for x in ra))
    ma, _, kq = da.rpc("cc_th_keo_ve", {}, khoa="bi_mat")
    phim = {p for b in kq["buoi"] for p in b["phim"]}
    dat("B4 cc_th_keo_ve: 3 buổi giả, 3 phim, 70 học viên", ma == 200 and len(kq["buoi"]) == 3 and len(phim) == 3 and len(kq["hoc_vien"]) == 70, f"{ma} {len(kq.get('buoi', []))} {phim} {len(kq.get('hoc_vien', []))}")
    m2, r2 = da.sql("select (select count(*) from th.phim) p, (select count(*) from th.anh) a, (select buoi_hien from th.cau_hinh) bh, (select count(*) from th.bai) b")
    dat("B5 th.phim = 3, th.anh = 3, chưa chọn buổi, chưa có bài", m2 in (200, 201) and r2[0]["p"] == 3 and r2[0]["a"] == 3 and r2[0]["bh"] is None and r2[0]["b"] == 0, str(r2))
    ma3, _, k3 = da.rpc("th_qt_vao", {"pin": pin})
    dat("B6 PIN đã đặt vào được th_qt_vao", ma3 == 200 and isinstance(k3, dict) and "token" in k3, str(ma3))
    with tempfile.TemporaryDirectory() as tmp:
        out = []
        keo_ve_th.chay(da, ra=tmp, de=DE_GIA_TH, in_=lambda x: out.append(x))
        cs = list(Path(tmp).glob("*/bang_loi_chung_*.csv"))
        dong = [list(csv.reader(open(p, encoding="utf-8-sig"), delimiter=";")) for p in cs]
        dat("B7 keo_ve_th chạy: 3 CSV, mỗi tệp chỉ có dòng tên cột (chưa có bài)", len(cs) == 3 and all(len(d) == 1 and d[0] == keo_ve_th.COT for d in dong), str(out))
        dat("B8 keo_ve_th lưu JSON kéo về", len(list(Path(tmp).glob("*/keo_ve_*.json"))) == 1)


if __name__ == "__main__":
    phan_a()
    if "--khong_mang" not in sys.argv:
        phan_b()
    print(f"\n{sum(KQ)}/{len(KQ)} đạt")
    sys.exit(0 if all(KQ) else 1)
