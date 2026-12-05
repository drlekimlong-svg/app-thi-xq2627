# -*- coding: utf-8 -*-
"""Dựng kiem_online/de_gia = APP_THI/kiem/de_gia + cau/, khoa_cau/, 20 ảnh PNG giả, buoi.json có cau, giay_phan_2, diem (ĐT3 2.3, 6.4).
Chạy:  python -X utf8 tao_de_gia_p2.py     (ghi đè kiem_online/de_gia)"""
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw

DAY = Path(__file__).resolve().parent
NGUON = DAY.parents[2] / "APP_THI" / "kiem" / "de_gia"
RA = DAY / "de_gia"
GIO = ["07:30", "07:55", "08:20", "08:45", "09:10", "09:35", "10:00", "10:25", "10:50"]
CAU_DOT = ["CP1", "CP1", "CP2", "CP2", "CP3", "CP3", "CP4", "CP4", "CP4"]
# khóa giả; CP4 đúng theo ĐT3 6.4
DAP = {"CP1": ["p2", "p1", "p4", "p3", "p1"], "CP2": ["p4", "p3", "p1", "p2", "p3"], "CP3": ["p1", "p2", "p3", "p4", "p2"],
       "CP4": ["p3", "p1", "p2", "p4", "p1"]}


def png_gia(chu, k):
    im = Image.new("L", (360 + 10 * k, 440), 40 + 8 * k)
    d = ImageDraw.Draw(im)
    for y in range(0, 440, 22):
        d.line([(0, y), (im.width, y + k * 3)], fill=90 + k * 4, width=2)
    d.ellipse([80, 80, im.width - 80, 360], outline=200, width=6)
    d.text((20, 20), f"PHIM GIA {chu}", fill=255)
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue(), im.size


def main():
    if RA.exists():
        shutil.rmtree(RA)
    shutil.copytree(NGUON, RA)
    for s in ("cau", "khoa_cau"):
        (RA / s).mkdir()
    k = 0
    for ma in ("CP1", "CP2", "CP3", "CP4"):
        cau = []
        for n in range(1, 6):
            k += 1
            byt, (w, h) = png_gia(f"{ma} f{n}", k)
            ten = hashlib.sha256(byt).hexdigest()[:16] + ".png"
            (RA / "phim" / ten).write_bytes(byt)
            cau.append({"id": f"f{n}", "cau_dan": f"[GIẢ] Câu {n} của bộ {ma}: nhận định nào đúng nhất trên phim giả này?",
                        "phim": {"tep": ten, "rong": w, "cao": h},
                        "phuong_an": [[f"p{i}", f"Phương án giả {'ABCD'[i - 1]} của câu f{n} ({ma})" if not (ma == "CP4" and n == 2)
                                       else f"{i * 5} mm (giả, số tăng dần)"] for i in range(1, 5)],
                        "giu_thu_tu": ma == "CP4" and n == 2})
        (RA / "cau" / f"{ma}.json").write_text(json.dumps({"ma_bo": ma, "cau": cau}, ensure_ascii=False, indent=2), encoding="utf-8")
        (RA / "khoa_cau" / f"{ma}.json").write_text(json.dumps(
            {"ma_bo": ma, "phien_ban": 1, "dap_an": {f"f{i + 1}": [d] for i, d in enumerate(DAP[ma])},
             "nguon": {f"f{i + 1}": f"GIẢ · {ma}-f{i + 1}" for i in range(5)}}, ensure_ascii=False, indent=2), encoding="utf-8")
    # bộ lý thuyết giả 20 câu LT1: đáp án đúng xoay p1…p4; k05 giữ thứ tự
    (RA / "lt").mkdir()
    (RA / "khoa_lt").mkdir()
    lcau = [{"id": f"k{n:02d}", "cau_dan": f"[GIẢ] Câu lý thuyết {n}: phương án nào đúng?",
             "phuong_an": [[f"p{i}", f"Phương án giả {'ABCD'[i - 1]} của k{n:02d}" if n != 5 else f"{i * 2} giờ (giả, số tăng dần)"] for i in range(1, 5)],
             "giu_thu_tu": n == 5} for n in range(1, 21)]
    (RA / "lt" / "LT1.json").write_text(json.dumps({"ma_bo": "LT1", "cau": lcau}, ensure_ascii=False, indent=2), encoding="utf-8")
    (RA / "khoa_lt" / "LT1.json").write_text(json.dumps(
        {"ma_bo": "LT1", "phien_ban": 1, "dap_an": {f"k{n:02d}": [f"p{n % 4 + 1}"] for n in range(1, 21)},
         "nguon": {f"k{n:02d}": f"GIẢ · K{n:02d}" for n in range(1, 21)}}, ensure_ascii=False, indent=2), encoding="utf-8")
    b = json.loads((RA / "buoi.json").read_text(encoding="utf-8"))
    b["giay_lt"] = 960
    b["diem_lt"] = {"moi_cau": 0.5}
    for d in b["dot"][:2]:
        d["lt"] = "LT1"
    b["giay_phan_2"] = 480
    b["diem"] = {"he_so_4_tang": 0.7, "moi_cau_phim": 0.6}
    for d, c, g in zip(b["dot"], CAU_DOT, GIO):
        d["cau"], d["gio"] = c, g
    (RA / "buoi.json").write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Đã dựng", RA, "-", k, "ảnh giả")


if __name__ == "__main__":
    main()
