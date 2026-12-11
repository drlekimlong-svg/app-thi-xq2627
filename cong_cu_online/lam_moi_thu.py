# -*- coding: utf-8 -*-
"""Làm mới DỰ ÁN THỬ về trạng thái chưa thi (sau một buổi tập), giữ nguyên PIN. Chỉ chạy với dự án thử.

  python -X utf8 lam_moi_thu.py --ma_buoi XQ2627-THU-0612 [--de <thư mục đề>]

1. Kéo nhật ký buổi vừa tập về DU_LIEU_ONLINE/<mã buổi cũ>_<giờ>/ (để xem lại sau).
2. Thả đồng hồ giả, xóa sạch bài làm, sự kiện, phiên, cấu hình (kiem_xoa_het chỉ có ở dự án thử).
3. Đẩy lại bộ đề (mặc định LUONG_GIA_NOI_BO/DE_THU_APP) với mã buổi mới: máy thi nào còn bài tạm của buổi cũ
   tự xóa khi thấy mã buổi khác (thi.html), không hiện "Máy chủ không nhận ra bài này".
4. Đặt lại đúng PIN đang ghi trong BI_MAT/pin_thu.txt (không đổi PIN đã phát cho giám thị, quản lý).
"""
import re
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dong_bo_len  # noqa: E402
import keo_ve  # noqa: E402
from du_an import DuAn  # noqa: E402

DE_MAC_DINH = Path(__file__).resolve().parents[3] / "LUONG_GIA_NOI_BO" / "DE_THU_APP"


def _ok(ten, kq):
    return dong_bo_len._ok(ten, kq)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ma_buoi", required=True, help="mã buổi mới, khác buổi vừa tập (ví dụ XQ2627-THU-0612)")
    ap.add_argument("--de", default=str(DE_MAC_DINH))
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}", a.ma_buoi):
        raise SystemExit("Mã buổi chỉ gồm chữ không dấu, số, gạch nối, 3–40 ký tự")
    da = DuAn("thu")
    da.chan_thu_xq()   # DuAn từ chối dự án thật khi không có cờ cho phép; công cụ này không bao giờ truyền cờ đó
    cu = _ok("ts_tt", da.rpc("ts_tt", {})).get("ma_buoi") or "khong_ro"
    if cu == a.ma_buoi:
        raise SystemExit(f"Mã buổi mới trùng buổi đang có ({cu}); chọn mã khác để máy thi tự xóa bài tạm cũ")

    # 1. lưu nhật ký buổi vừa tập
    ra = keo_ve.GOC / "DU_LIEU_ONLINE" / f"{cu}_{time.strftime('%Y%m%d_%H%M%S')}"
    moi, tong = keo_ve.keo(keo_ve.nguon_tu_du_an(da), ra)
    print(f"1. Đã lưu {moi} sự kiện của buổi {cu} vào {ra}")

    # 2. xóa sạch (chỉ dự án thử có kiem_xoa_het)
    _ok("kiem_gio", da.rpc("kiem_gio", {"tha": True}, khoa="bi_mat"))
    _ok("kiem_xoa_het", da.rpc("kiem_xoa_het", {}, khoa="bi_mat"))
    print("2. Đã xóa bài làm, sự kiện, phiên; đồng hồ về giờ thật")

    # 3. đẩy lại đề với mã buổi mới
    dong_bo_len.chay("thu", a.de, da=da, ma_buoi=a.ma_buoi, in_=lambda s: print("   " + s))
    print(f"3. Đã nạp lại đề, mã buổi {a.ma_buoi}")

    # 4. đặt lại PIN cũ
    tep = dong_bo_len.BI_MAT / "pin_thu.txt"
    txt = tep.read_text(encoding="utf-8") if tep.exists() else ""
    gt, ql = re.search(r"giam_thi:\s*(\S+)", txt), re.search(r"quan_ly:\s*(\S+)", txt)
    if gt and ql:
        _ok("cc_dat_pin giam_thi", da.rpc("cc_dat_pin", {"vai": "giam_thi", "pin": gt.group(1)}, khoa="bi_mat"))
        _ok("cc_dat_pin quan_ly", da.rpc("cc_dat_pin", {"vai": "quan_ly", "pin": ql.group(1)}, khoa="bi_mat"))
        print("4. Đã đặt lại PIN cũ (giữ nguyên BI_MAT/pin_thu.txt)")
    else:
        g, q = dong_bo_len.sinh_pin()
        _ok("cc_dat_pin giam_thi", da.rpc("cc_dat_pin", {"vai": "giam_thi", "pin": g}, khoa="bi_mat"))
        _ok("cc_dat_pin quan_ly", da.rpc("cc_dat_pin", {"vai": "quan_ly", "pin": q}, khoa="bi_mat"))
        dong_bo_len.BI_MAT.mkdir(parents=True, exist_ok=True)
        tep.write_text(f"giam_thi: {g}\nquan_ly: {q}\n", encoding="utf-8")
        print("4. Chưa có tệp PIN: đã sinh PIN mới, ghi BI_MAT/pin_thu.txt")

    tt = _ok("ts_tt", da.rpc("ts_tt", {}))
    print(f"Xong. Buổi {tt.get('ma_buoi')}: đợt đang mở {tt.get('dot')}, máy đang dùng {tt.get('may_dang_dung')}")


if __name__ == "__main__":
    main()
