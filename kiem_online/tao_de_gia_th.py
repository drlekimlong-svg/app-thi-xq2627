# -*- coding: utf-8 -*-
"""Dựng (xóa rồi dựng lại) kiem_online/de_gia_th/ từ kiem_online/de_gia: đề giả cho trang thực hành.
  python -X utf8 kiem_online/tao_de_gia_th.py
Ba đề TH1–TH3, khóa mức trừ 0,175 / trần 0,75, 3 buổi giả, 70 học viên giả. Không có phim thật."""
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
DAY = Path(__file__).resolve().parent
NGUON, DICH = DAY / "de_gia", DAY / "de_gia_th"
DE = ["TH1", "TH2", "TH3"]


def ghi(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    if DICH.exists():
        shutil.rmtree(DICH)
    DICH.mkdir()
    shutil.copy(NGUON / "chung.json", DICH / "chung.json")
    nguon = []
    for m in DE:
        de = json.loads((NGUON / "de" / f"{m}.json").read_text(encoding="utf-8"))
        tep = de["phim"]["tep"]
        (DICH / "phim").mkdir(exist_ok=True)
        shutil.copy(NGUON / "phim" / tep, DICH / "phim" / tep)
        ghi(DICH / "de" / f"{m}.json", de)
        k = json.loads((NGUON / "khoa" / f"{m}.json").read_text(encoding="utf-8"))
        k["b"]["tru_moi_dau"], k["b"]["tru_toi_da"] = 0.175, 0.75
        ghi(DICH / "khoa" / f"{m}.json", k)
        nguon.append({"ma_de": m, "ma_kho": f"GIA-{m}", "tep": tep})
    ghi(DICH / "giang" / "TH1.json", {"a": "Ví dụ ghi chú giảng: tư thế nằm, thấy hết vòm hoành.",
                                      "b": "Ví dụ: ngấn haustra cho biết quai đại tràng.",
                                      "c": "Ví dụ: tắc ruột già, hướng tới nguyên nhân cơ học.",
                                      "d": "Ví dụ: chụp CT bụng có cản quang là bước kế tiếp hợp lý."})
    ghi(DICH / "phim_nguon.json", nguon)
    ghi(DICH / "buoi_th.json", {"phut_l1": 10, "phut_l2": 15, "an_han_giay": 30, "phim": DE,
                                "buoi": [{"ma": f"XQ2627-TH-GIA{i}", "ten": f"Buổi thực hành giả {i}", "ngay": f"2026-12-{14 + i}"} for i in (1, 2, 3)]})
    (DICH / "hoc_vien.csv").write_text("ma_hv;ho_ten;buoi_dk\n" + "".join(
        f"HVG{i:03d};Học viên giả {i:03d};{'XQ2627-TH-GIA' + str(i % 3 + 1) if i % 2 else ''}\n" for i in range(1, 71)), encoding="utf-8")
    ghi(DICH / "buoi.json", {"ma_buoi": "XQ2627-TH-GIA", "ngay": "2026-12-15", "giay_lam": 600, "an_han_giay": 30, "may_thi": 1, "may_du_phong": [],
                             "dot": [{"so": i + 1, "nhom": i + 1, "de": m, "gio": f"0{7 + i}:30"} for i, m in enumerate(DE)]})
    (DICH / "thi_sinh.csv").write_text("ma_hv;ho_ten;nhom;may\nHVG001;Học viên giả 001;1;01\n", encoding="utf-8")
    print(f"Đã dựng {DICH}")


if __name__ == "__main__":
    main()
