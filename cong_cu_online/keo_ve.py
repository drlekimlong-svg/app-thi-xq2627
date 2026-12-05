# -*- coding: utf-8 -*-
"""Kéo nhật ký sự kiện từ app thi trên mạng về laptop (O0 mục 9.2). Chỉ thư viện chuẩn.

  python -X utf8 keo_ve.py --du_an thu --ma_buoi XQ2627-THU [--lien_tuc] [--ra <thư mục>]

Nối vào <thư mục>/nhat_ky_online.jsonl, giữ nguyên số thứ tự n của máy chủ; n không liên tục thì dừng và báo.
Mặc định thư mục là APP THI ONLINE/DU_LIEU_ONLINE/<ma_buoi> (ngoài kho git). --lien_tuc: lặp mỗi 60 giây.
"""
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
GOC = Path(__file__).resolve().parents[2]  # .../APP THI ONLINE
TOI_DA = 2000
CHU_KY = 60


class LechLienTuc(RuntimeError):
    """n từ máy chủ không nối tiếp nhật ký đã có: dừng, cần người xem."""


def dong_json(e):
    return json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n"


def n_cuoi(tep):
    """n của dòng cuối tệp (0 nếu chưa có). Dòng cuối hỏng (máy tắt giữa lúc ghi) thì cắt bỏ; hỏng giữa tệp thì ném lỗi."""
    tep = Path(tep)
    if not tep.exists():
        return 0
    dong = tep.read_bytes().split(b"\n")
    if dong and dong[-1] == b"":
        dong.pop()
    truoc = 0
    for i, d in enumerate(dong, 1):
        try:
            n = json.loads(d)["n"]
        except (ValueError, KeyError, TypeError):
            if i == len(dong):
                tep.write_bytes(b"".join(x + b"\n" for x in dong[:i - 1]))
                return truoc
            raise LechLienTuc(f"{tep.name} hỏng ở dòng {i} (giữa tệp)")
        if truoc and n != truoc + 1:
            raise LechLienTuc(f"{tep.name} không liên tục ở dòng {i}: n = {n}, sau n = {truoc}")
        truoc = n
    if dong and not tep.read_bytes().endswith(b"\n"):
        with open(tep, "ab") as f:
            f.write(b"\n")
    return truoc


def keo(nguon, thu_muc, da_co=None, khi_co=None):
    """Kéo mọi sự kiện mới về <thu_muc>/nhat_ky_online.jsonl. Trả (số sự kiện mới ghi, tong của máy chủ).
    nguon(tu) -> {"dong": [e…], "tong": N}  (cc_keo_ve, hay nguồn giả khi kiểm).
    da_co: n lớn nhất mà bên dùng (máy chủ laptop) đã nhận; khi_co(e) được gọi cho mọi e có n > da_co, SAU khi dòng đã nằm trong tệp.
    Tệp đã có n lớn hơn da_co thì kéo từ da_co, bỏ qua dòng đã có (không ghi trùng)."""
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    tep = thu_muc / "nhat_ky_online.jsonl"
    cuoi = n_cuoi(tep)
    tu = cuoi if da_co is None else min(da_co, cuoi)
    moi, tong = 0, cuoi
    with open(tep, "ab") as f:
        while True:
            r = nguon(tu)
            if not isinstance(r, dict) or "dong" not in r:
                raise RuntimeError("Máy chủ trả lời không đúng khuôn: " + str(r)[:200])
            tong = r.get("tong", tong)
            for e in r["dong"]:
                n = e["n"]
                if n <= cuoi:   # đã có trong tệp (laptop kéo lại từ da_co thấp hơn)
                    pass
                elif n == cuoi + 1:
                    f.write(dong_json(e).encode("utf-8"))
                    f.flush()
                    cuoi = n
                    moi += 1
                else:
                    raise LechLienTuc(f"Máy chủ gửi n = {n} nhưng tệp mới tới n = {cuoi}: lệch, dừng")
                if khi_co and (da_co is None or n > da_co):
                    khi_co(e)
                tu = n
            if len(r["dong"]) < TOI_DA or tu >= tong:
                break
    return moi, tong


def nguon_tu_du_an(da):
    """Nguồn thật: cc_keo_ve bằng khóa bí mật."""
    def nguon(tu):
        ma, _, kq = da.rpc("cc_keo_ve", {"tu": tu}, khoa="bi_mat")
        if ma != 200 or (isinstance(kq, dict) and "ma" in kq):
            raise RuntimeError(f"cc_keo_ve lỗi {ma}: {str(kq)[:200]}")
        return kq
    return nguon


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--du_an", required=True, choices=("thu", "that"))
    ap.add_argument("--cho_phep_that", action="store_true")
    ap.add_argument("--ma_buoi")
    ap.add_argument("--ra")
    ap.add_argument("--lien_tuc", action="store_true")
    a = ap.parse_args(argv)
    if not a.ra and not a.ma_buoi:
        raise SystemExit("Cần --ra <thư mục> hoặc --ma_buoi <mã buổi>")
    ra = Path(a.ra) if a.ra else GOC / "DU_LIEU_ONLINE" / a.ma_buoi
    from du_an import DuAn
    nguon = nguon_tu_du_an(DuAn(a.du_an, a.cho_phep_that))
    while True:
        try:
            moi, tong = keo(nguon, ra)
            print(f"{time.strftime('%H:%M:%S')} kéo thêm {moi} sự kiện, máy chủ tới n = {tong}", flush=True)
        except LechLienTuc as e:
            raise SystemExit(f"DỪNG: {e}")
        except Exception as e:   # mất mạng: báo rồi thử lại ở vòng sau
            if not a.lien_tuc:
                raise SystemExit(f"Không kéo được: {e}")
            print(f"{time.strftime('%H:%M:%S')} không kéo được: {e}", flush=True)
        if not a.lien_tuc:
            return
        time.sleep(CHU_KY)


if __name__ == "__main__":
    main()
