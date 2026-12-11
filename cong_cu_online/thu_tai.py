# -*- coding: utf-8 -*-
"""Thử tải app thi trên mạng bằng máy giả (O0 mục 10, hàng thu_tai.py). CHỈ DỰ ÁN THỬ. Đã chạy trên dự án thử 05/12/2026 (O5 Nối thử).

  python -X utf8 thu_tai.py --de <thư mục đề> --so_may 30 [--giay 1080] [--dot 1] [--thi_sinh <csv>] [--pin_giam_thi <PIN>] [--ma_vao <6 số>]

Mỗi máy giả (một luồng): ts_vao → ts_xac_nhan → ts_goi → tải phim (ts_phim cho từng mục của gói) → ts_san_sang → chờ Bắt đầu →
ts_luu mỗi 5 giây, ts_tt mỗi giây tới hết --giay. Giám thị giả (nv_vao, gt_lenh nhan_dk, mo_vao, bat_dau) do luồng chính làm.
Cần trước: dự án thử đã nạp đề (dong_bo_len.py --du_an thu --de … --pin), đợt --dot còn chua_mo, có thí sinh giả cho đủ --so_may máy
(--thi_sinh: CSV ma_hv;ho_ten;nhom;may, mặc định <de>/thi_sinh.csv; lấy so_may dòng đầu). Sau thử: kiem_xoa_het hoặc cc_lam_moi.
PIN giám thị lấy từ --pin_giam_thi hay BI_MAT/pin_thu.txt. Mã vào đợt lấy từ gt_tt (khóa ma_vao), không có thì cần --ma_vao.
Đạt khi: không lỗi, thời gian trả lời lớn nhất dưới 1 giây (tải phim ghi số đo, so với 3 phút của ĐT3 T6).
"""
import csv
import statistics
import sys
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

GOC = Path(__file__).resolve().parents[2]
DAU_PHIM = {"Accept": "application/octet-stream"}
_TL = threading.local()


def _gui_giu_noi(self, url, than, dau, phuong_thuc="POST"):
    """Thay DuAn._gui: mỗi luồng giữ một kết nối HTTPS như trình duyệt (không bắt tay TLS mới cho mỗi lời gọi)."""
    import http.client
    import json
    import urllib.parse
    u = urllib.parse.urlsplit(url)
    dau = {"User-Agent": "xq2627-cong-cu/1.0", **dau}
    data = None if than is None else json.dumps(than).encode("utf-8")
    if data is not None:
        dau.setdefault("Content-Type", "application/json")
    ds = _TL.__dict__.setdefault("kn", {})
    for lan in (0, 1):
        c = ds.get(u.netloc) or ds.setdefault(u.netloc, http.client.HTTPSConnection(u.netloc, timeout=60))
        try:
            c.request(phuong_thuc, u.path + ("?" + u.query if u.query else ""), body=data, headers=dau)
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        except (http.client.HTTPException, OSError):
            c.close()
            ds.pop(u.netloc, None)
            if lan:
                raise


class Do:
    """Gom số đo thời gian trả lời theo tên thao tác (an toàn đa luồng)."""

    def __init__(self):
        self.k = threading.Lock()
        self.ds = {}
        self.loi = []

    def them(self, ten, dt, loi=None):
        with self.k:
            self.ds.setdefault(ten, []).append(dt)
            if loi:
                self.loi.append(f"{ten}: {loi}")


def goi(da, do, ten, d, khoa="cong_khai"):
    """Gọi một hàm, đo giờ; trả JSON hoặc None khi lỗi (đã ghi vào do.loi)."""
    t = time.perf_counter()
    try:
        ma, _, kq = da.rpc(ten, d, khoa=khoa)
    except Exception as e:
        do.them(ten, time.perf_counter() - t, f"{type(e).__name__} {str(e)[:100]}")
        return None
    loi = None if ma == 200 and not (isinstance(kq, dict) and "ma" in kq) else f"HTTP {ma} {str(kq)[:100]}"
    do.them(ten, time.perf_counter() - t, loi)
    return None if loi else kq


def tim(x, khoa):
    """Tìm đệ quy giá trị của khóa trong JSON lồng nhau."""
    if isinstance(x, dict):
        if khoa in x and x[khoa]:
            return x[khoa]
        for v in x.values():
            r = tim(v, khoa)
            if r:
                return r
    elif isinstance(x, list):
        for v in x:
            r = tim(v, khoa)
            if r:
                return r
    return None


def may_gia(da, do, ts, ma_vao, san_sang, bat_dau, het, cfg):
    """Một máy thi giả."""
    t = goi(da, do, "ts_vao", {"may": ts["may"], "ma_hv": ts["ma_hv"], "ma_vao": ma_vao})
    t = t and goi(da, do, "ts_xac_nhan", {"token": t["token"], "dung": True})
    if not t or not t.get("token"):
        san_sang.wait()   # không kẹt rào chờ của các máy khác
        return
    tk = t["token"]
    t0 = time.perf_counter()
    g = goi(da, do, "ts_goi", {"token": tk}) or {}
    n_phim = 0
    for c in g.get("phim") or []:
        s = time.perf_counter()
        try:
            ma, _, nd = da.rest("rpc/ts_phim", "cong_khai", "POST", {"token": tk, "cau": c}, DAU_PHIM, tho=True)
            loi = None if ma == 200 else f"HTTP {ma}"
        except Exception as e:
            loi = f"{type(e).__name__} {str(e)[:100]}"
        do.them("ts_phim", time.perf_counter() - s, loi)
        n_phim += 1
    do.them("tai_xong_goi_va_phim", time.perf_counter() - t0)
    goi(da, do, "ts_san_sang", {"token": tk, "so_phim": n_phim})
    san_sang.wait()
    bat_dau.wait()
    dau = time.time()
    pb = {0: 0, 1: 0, 2: 0}
    ke_luu = 0
    de2 = [c for c in (g.get("de2") or {}).get("cau", [])][:2]
    lt = [c for c in (g.get("lt") or {}).get("cau", [])][:3]
    while not het.is_set() and time.time() - dau < cfg["giay"]:
        t = time.time() - dau
        t_lt = cfg["giay_lt"] if lt else 0   # thứ tự 0.4: lý thuyết (0) -> 5 câu có phim (2) -> câu tự đọc phim (1)
        t_2 = t_lt + (cfg["giay_phan_2"] if de2 else 0)
        phan = 0 if t < t_lt else (2 if t < t_2 else 1)
        goi(da, do, "ts_tt", {"token": tk})
        if time.time() >= ke_luu:
            pb[phan] += 1
            tl = ({"a": {}, "b": [], "c": {}, "d": {}} if phan == 1 else {c["id"]: c["phuong_an"][0][0] for c in (lt if phan == 0 else de2)})
            goi(da, do, "ts_luu", {"token": tk, "phan": phan, "pb": pb[phan], "tra_loi": tl, "luc_uoc": time.time(), "cuoi": False})
            ke_luu = time.time() + cfg["luu_moi"]
        het.wait(cfg["hoi_moi"])


def chay(da, thi_sinh, so_may, giay, dot=1, pin_gt="", ma_vao="", cfg=None, in_=print):
    cfg = {"giay": giay, "giay_lt": 960, "giay_phan_2": 480, "giay_lam": 600, "luu_moi": 5, "hoi_moi": 1, **(cfg or {})}
    do = Do()
    ts = thi_sinh[:so_may]
    if len(ts) < so_may:
        in_(f"CẢNH BÁO: chỉ có {len(ts)} thí sinh cho {so_may} máy")
    gt = goi(da, do, "nv_vao", {"vai": "giam_thi", "pin": pin_gt, "ten": "thu_tai"})
    if not gt:
        raise SystemExit("Giám thị không vào được: " + "; ".join(do.loi[:3]))
    tg = gt["token"]
    goi(da, do, "gt_lenh", {"token": tg, "lenh": "nhan_dk"})
    if goi(da, do, "gt_lenh", {"token": tg, "lenh": "mo_vao", "dot": dot, "tu": "chua_mo"}) is None:
        raise SystemExit("Không Mở vào được: " + "; ".join(do.loi[-3:]))
    ma_vao = ma_vao or tim(goi(da, do, "gt_tt", {"token": tg}), "ma_vao")
    if not ma_vao:
        raise SystemExit("Không đọc được mã vào đợt từ gt_tt; chạy lại với --ma_vao")
    san_sang, bat_dau, het = threading.Barrier(len(ts) + 1), threading.Event(), threading.Event()
    luong = [threading.Thread(target=may_gia, args=(da, do, x, ma_vao, san_sang, bat_dau, het, cfg), daemon=True) for x in ts]
    for l in luong:
        l.start()
    san_sang.wait()
    in_(f"{len(ts)} máy đã vào và tải xong; bấm Bắt đầu")
    goi(da, do, "gt_lenh", {"token": tg, "lenh": "bat_dau", "dot": dot, "tu": "mo_vao", "xac_nhan": True})
    bat_dau.set()
    for l in luong:
        l.join(giay + 60)
    het.set()
    return bao_cao(do, in_)


def bao_cao(do, in_=print):
    in_("thao tác · số lần · trung bình · p95 · lớn nhất (giây)")
    lon_nhat = 0
    for ten, ds in sorted(do.ds.items()):
        s = sorted(ds)
        in_(f"{ten} · {len(ds)} · {statistics.mean(ds):.3f} · {s[int(0.95 * (len(s) - 1))]:.3f} · {s[-1]:.3f}")
        if ten not in ("ts_phim", "tai_xong_goi_va_phim", "ts_goi"):
            lon_nhat = max(lon_nhat, s[-1])
    ok = not do.loi and lon_nhat < 1
    in_(f"Lỗi: {len(do.loi)}" + (" · ví dụ: " + "; ".join(do.loi[:3]) if do.loi else ""))
    in_(f"Chậm nhất (không kể tải phim): {lon_nhat:.3f} giây · " + ("ĐẠT" if ok else "KHÔNG ĐẠT"))
    return ok


def doc_thi_sinh(tep):
    with open(tep, encoding="utf-8-sig", newline="") as f:
        return [{"ma_hv": r["ma_hv"].strip().upper(), "may": r["may"].strip().zfill(2)} for r in csv.DictReader(f, delimiter=";")]


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--du_an", default="thu", choices=("thu",))
    ap.add_argument("--de", required=True)
    ap.add_argument("--so_may", type=int, required=True, choices=(30, 50, 100))
    ap.add_argument("--giay", type=int, default=1080)
    ap.add_argument("--dot", type=int, default=1)
    ap.add_argument("--thi_sinh")
    ap.add_argument("--pin_giam_thi")
    ap.add_argument("--ma_vao", default="")
    ap.add_argument("--khong_giu_noi", action="store_true", help="mỗi lời gọi một kết nối mới (kiểu cũ, chậm hơn trình duyệt thật)")
    a = ap.parse_args(argv)
    pin = a.pin_giam_thi
    if not pin:
        f = GOC / "BI_MAT" / "pin_thu.txt"
        pin = next((x.split(":", 1)[1].strip() for x in f.read_text(encoding="utf-8").splitlines() if x.startswith("giam_thi:")), "") if f.exists() else ""
    if not pin:
        raise SystemExit("Thiếu PIN giám thị (--pin_giam_thi hay BI_MAT/pin_thu.txt)")
    from du_an import DuAn
    if "--khong_giu_noi" not in sys.argv:
        DuAn._gui = _gui_giu_noi
    da = DuAn("thu")
    da.chan_thu_xq()
    ok = chay(da, doc_thi_sinh(a.thi_sinh or Path(a.de) / "thi_sinh.csv"), a.so_may, a.giay, a.dot, pin, a.ma_vao)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
