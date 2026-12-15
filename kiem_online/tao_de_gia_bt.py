# -*- coding: utf-8 -*-
"""Dựng (xóa rồi dựng lại) kiem_online/de_gia_bt/: đề giả cho mục Bài tập về nhà (DAC_TA_BAI_TAP_VE_NHA_v0.2.md mục 1).
  python -X utf8 kiem_online/tao_de_gia_bt.py
2 bài BT1, BT2; tình huống, đáp án bịa; phim tự vẽ bằng Pillow (khối, vạch, chữ "R"); 200 học viên giả; có tệp DE_GIA ở gốc.
Không chép ảnh hay chữ thật vào đây."""
import csv
import hashlib
import io
import json
import random
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
DICH = Path(__file__).resolve().parent / "de_gia_bt"
CO = {"BT1": (640, 720), "BT2": (700, 800)}


def ghi(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def ve(rong, cao, hat):
    """Ảnh xám giả: vạch dọc, vài khối sáng, chữ R. Trả (ảnh nền, danh sách khối để vẽ chú thích)."""
    r = random.Random(hat)
    im = Image.new("L", (rong, cao), 40)
    d = ImageDraw.Draw(im)
    for x in range(rong // 8, rong, rong // 8):
        d.line([(x, 0), (x, cao)], fill=70 + r.randint(0, 30), width=3)
    khoi = []
    for _ in range(5):
        x, y = r.randint(40, rong - 160), r.randint(40, cao - 160)
        w, h = r.randint(60, 140), r.randint(40, 120)
        d.ellipse([x, y, x + w, y + h], fill=120 + r.randint(0, 100))
        khoi.append((x, y, x + w, y + h))
    try:
        f = ImageFont.load_default(size=48)
    except TypeError:
        f = ImageFont.load_default()
    d.text((20, 20), "R", fill=255, font=f)
    return im, khoi


def luu_jpg(im, thu_muc):
    """Mã hóa JPEG 90, tên là 16 ký tự đầu SHA-256 của tệp (đúng khuôn mục 1)."""
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    ten = hashlib.sha256(b.getvalue()).hexdigest()[:16] + ".jpg"
    (thu_muc).mkdir(parents=True, exist_ok=True)
    (thu_muc / ten).write_bytes(b.getvalue())
    return ten


def main():
    if DICH.exists():
        shutil.rmtree(DICH)
    DICH.mkdir()
    (DICH / "DE_GIA").write_text("Đề giả cho phép kiểm công cụ Bài tập về nhà. Không có dữ liệu thật.\n", encoding="utf-8")
    buoc = [{"id": f"b{i}", "ten": f"{i}. Bước giả {i}", "goi_y": f"Gợi ý giả cho bước {i}.", "toi_da": 400 if i == 7 else 600} for i in range(1, 8)]
    ghi(DICH / "bai_tap.json", {"mo": "2026-12-13T20:00:00+07:00", "han": "2026-12-24T23:59:59+07:00", "xem_den": "2026-12-31T23:59:59+07:00",
                                "an_han_giay": 120, "buoc": buoc, "thu_tu": ["BT1", "BT2"]})
    nguon = []
    for so, ma in enumerate(("BT1", "BT2"), 1):
        rong, cao = CO[ma]
        im, khoi = ve(rong, cao, 100 + so)
        tep = luu_jpg(im, DICH / "phim")
        ct = im.convert("RGB")
        d = ImageDraw.Draw(ct)
        for k, (a, b, c, e) in enumerate(khoi[:2]):
            d.rectangle([a - 6, b - 6, c + 6, e + 6], outline=("#d62828", "#1d70b8")[k], width=4)
        tep_ct = luu_jpg(ct, DICH / "phim_chu_thich")
        ghi(DICH / "bai" / f"{ma}.json", {"ma": ma, "thu_tu": so, "tieu_de": f"Bài giả {so}: ca bịa số {so}",
                                          "tinh_huong": f"Tình huống bịa số {so}: người bệnh giả ghi là Nguyễn Văn Giả, 50 tuổi, đau bụng giả ngày {so + 2}. Đây là đề giả.",
                                          "phim": {"tep": tep, "rong": rong, "cao": cao}})
        ghi(DICH / "dap_an" / f"{ma}.json", {
            "ma": ma,
            "buoc": {f"b{i}": f"ĐỀ GIẢ – đáp án bịa của bài {ma}, bước b{i}.\n• Ý giả thứ nhất của {ma}-b{i}\n• Ý giả thứ hai của {ma}-b{i}" for i in range(1, 8)},
            "chu_thich": {"tep": tep_ct, "rong": rong, "cao": cao,
                          "chu_giai": [{"mau": "#d62828", "ten_mau": "Khung đỏ giả", "chu": f"ĐỀ GIẢ – khối sáng thứ nhất của {ma}"},
                                       {"mau": "#1d70b8", "ten_mau": "Khung xanh giả", "chu": f"ĐỀ GIẢ – khối sáng thứ hai của {ma}"}]},
            "ghi_chu": f"ĐỀ GIẢ – ghi chú bịa của {ma}"})
        nguon.append({"ma": ma, "tep_drive": f"[GIẢ] tệp bịa {so}", "nguon": "ĐỀ GIẢ – ảnh tự vẽ bằng Pillow",
                      "xac_nhan": "ĐỀ GIẢ – không ai xác nhận, không cần", "ma_kho": None})
    ghi(DICH / "phim_nguon.json", nguon)
    with open(DICH / "hoc_vien.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(["ma_hv", "ho_ten", "buoi_dk"])    # cột thứ ba để thử bỏ qua
        w.writerows((f"HVG{i:03d}", f"Học viên giả {i:03d}", "XQ2627-TH-GIA1" if i % 2 else "") for i in range(1, 201))
    print(f"Đã dựng {DICH}")


if __name__ == "__main__":
    main()
