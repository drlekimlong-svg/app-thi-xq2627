# -*- coding: utf-8 -*-
"""Máy chủ laptop của Ban Chuyên môn cho app thi trên mạng (O0 mục 9.2): bọc APP_THI/may_chu.py, không sửa tệp đó.

  python -X utf8 may_chu_laptop.py --du_an thu [--de <DE_TREN_APP>] [--du-lieu <thư mục>] [--cong 8000] [--khong_keo]

Laptop chỉ làm việc cần đáp án: soạn khóa, xem đề, chấm, sửa phim, điểm, CSV, phân tích. Lệnh đổi trạng thái thi bị chặn (403).
Mỗi 60 giây tự kéo sự kiện mới từ Supabase, chèn vào nhật ký laptop với n_mang, ghi cả nhat_ky_online.jsonl.
"""
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phan2  # noqa: E402  (thêm APP_THI vào sys.path)
import keo_ve  # noqa: E402
import lenh_p4  # noqa: E402
import may_chu  # noqa: E402
import trang_thai as tts  # noqa: E402
from ma_loi import Loi  # noqa: E402

GOC = Path(__file__).resolve().parents[2]  # .../APP THI ONLINE
CHAN = "Làm việc này trên app thi trên mạng"
LENH_QL_CHAN = {"mo_lai_bai", "duyet_den_muon", "nap_tep_bai", "xoa_bai_thu"}
VANG_SAU = 180   # giây không kéo được thì dải vàng


def cai():
    """Thay ap_dung bằng bản đầy đủ (cũ + ap_dung2) và bọc _san_sang của sửa phim. An toàn khi gọi nhiều lần."""
    tts.ap_dung = phan2.ap_dung_day_du
    cu = getattr(lenh_p4._san_sang, "_cu", lenh_p4._san_sang)

    def san_sang(app, ma_de):
        r = cu(app, ma_de)
        kd = [b for b in app.bai_that() if b["de"] == ma_de and b.get("keo_dai") and b["tt"] == "dang_lam"]
        if r["san_sang"] and kd:
            b = max(kd, key=lambda x: x.get("han") or 0)   # han là mốc cuối của bài (O0 17.1)
            gio = time.strftime("%H:%M", time.localtime(b["han"] + app.an_han()))
            r = {**r, "san_sang": False, "ly_do": f"Đề {ma_de} còn bài kéo dài ở máy {b['may']} tới {gio}"}
        return r
    san_sang._cu = cu
    lenh_p4._san_sang = san_sang


class AppLaptop(may_chu.App):
    def __init__(self, thu_muc_de, thu_muc_du_lieu, ch, nguon=None, thu_muc_online=None, chu_ky=60, kiem=False):
        cai()
        super().__init__(thu_muc_de, thu_muc_du_lieu, ch, kiem)
        self.nguon, self.chu_ky = nguon, chu_ky
        ma_buoi = self.bo.buoi.get("ma_buoi") or "buoi"
        self.online = Path(thu_muc_online) if thu_muc_online else GOC / "DU_LIEU_ONLINE" / ma_buoi
        self.keo_luc, self.keo_loi, self.khoi_dong = None, None, self.gio()

    def tick(self):
        """Bài mở lại, bài kéo dài do Supabase tự khóa; laptop không tự sinh khoa_bai."""

    def keo_mot_lan(self):
        """Kéo về, chèn vào nhật ký laptop. Trả số sự kiện mới chèn."""
        moi = []
        try:
            keo_ve.keo(self.nguon, self.online, da_co=self.tt.get("n_mang", 0), khi_co=moi.append)
            loi = None
        except Exception as e:
            loi = f"{type(e).__name__}: {str(e)[:150]}"
        dem = 0
        with self.lock:
            for e in moi:
                if e["n"] <= self.tt.get("n_mang", 0):
                    continue
                e2 = {**e, "n_mang": e["n"], "n": self.tt["n"] + 1}
                self.nk.ghi(e2)
                tts.ap_dung(self.tt, e2)
                dem += 1
            if dem:
                self.nk.chup(self.tt, ngay=True)
            if loi is None:
                self.keo_luc = self.gio()
            self.keo_loi = loi
        return dem

    def chay_keo(self):
        def vong():
            while True:
                try:
                    self.keo_mot_lan()
                except Exception as e:   # không để luồng chết
                    self.keo_loi = f"{type(e).__name__}: {str(e)[:150]}"
                time.sleep(self.chu_ky)
        threading.Thread(target=vong, daemon=True).start()

    def dai_keo(self):
        g = self.gio()
        moc = self.keo_luc if self.keo_luc is not None else self.khoi_dong
        vang = g - moc > VANG_SAU
        n = self.tt.get("n_mang", 0)
        if self.keo_luc is None:
            chu = f"Chưa kéo được lần nào (tới sự kiện số {n})" + (f": {self.keo_loi}" if self.keo_loi else "")
        else:
            chu = f"Đã kéo về lúc {time.strftime('%H:%M:%S', time.localtime(self.keo_luc))}, tới sự kiện số {n}"
        if vang:
            chu += f". QUÁ {VANG_SAU // 60} PHÚT KHÔNG KÉO ĐƯỢC" + (f": {self.keo_loi}" if self.keo_loi else "")
        return {"luc": self.keo_luc, "n_mang": n, "vang": vang, "chu": chu}

    def ql_tt(self):
        r = super().ql_tt()
        d = self.dai_keo()
        r["keo_ve"] = d
        r["canh_bao"] = [d["chu"]] + list(r["canh_bao"])
        return r


class XuLyLaptop(may_chu.XuLy):
    def api_get(self, p, q):
        if p.startswith("/api/ts/"):
            raise Loi(403, CHAN)
        return super().api_get(p, q)

    def api_post(self, p, d):
        if p.startswith("/api/ts/") or p == "/api/gt" or (p == "/api/ql" and d.get("lenh") in LENH_QL_CHAN):
            raise Loi(403, CHAN)
        return super().api_post(p, d)


def main():
    ts = may_chu.tham_so
    du_an = ts("--du_an", "thu")
    ch = may_chu.doc_cau_hinh(ts("--cau-hinh", str(GOC / "BI_MAT" / "cau_hinh_laptop.json")))
    de_dir = Path(ts("--de") or (may_chu.GOC.parent / "LUONG_GIA_NOI_BO" / "DE_TREN_APP"))
    ma_buoi = phan2.nap_de.doc_json(de_dir / "buoi.json").get("ma_buoi", "buoi")
    dl_dir = Path(ts("--du-lieu") or (GOC / "DU_LIEU_APP_THI_ONLINE" / ma_buoi))
    nguon = None
    if "--khong_keo" not in sys.argv:
        from du_an import DuAn
        nguon = keo_ve.nguon_tu_du_an(DuAn(du_an, "--cho_phep_that" in sys.argv))
    try:
        app = AppLaptop(de_dir, dl_dir, ch, nguon=nguon)
    except RuntimeError as e:
        print("LỖI:", e)
        sys.exit(2)
    XuLyLaptop.app = app
    cong = int(ts("--cong", ch["cong"]))
    may = may_chu.MayChu(("0.0.0.0", cong), XuLyLaptop)
    print(f"Máy chủ laptop · {ma_buoi} · http://127.0.0.1:{cong}/quan_ly · PIN trong {ts('--cau-hinh', 'BI_MAT/cau_hinh_laptop.json')}")
    print(f"Nhật ký laptop tới n = {app.tt['n']}, n_mang = {app.tt.get('n_mang', 0)}; dữ liệu {dl_dir}; bản sao {app.online}")
    if nguon:
        app.chay_keo()
        print(f"Tự kéo về mỗi {app.chu_ky} giây.")
    else:
        print("--khong_keo: KHÔNG kéo về.")
    try:
        may.serve_forever()
    except KeyboardInterrupt:
        print("Đã dừng máy chủ.")


if __name__ == "__main__":
    main()
