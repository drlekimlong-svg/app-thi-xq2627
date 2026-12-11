"""Đọc cấu hình dự án Supabase và gọi Management API, REST, RPC. Chỉ thư viện chuẩn.

Bí mật nằm ở APP THI ONLINE/BI_MAT/ (tính từ vị trí tệp này); không bao giờ in ra.
"""
import http.client
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]  # .../APP THI ONLINE
BI_MAT = GOC / "BI_MAT"
UA = "xq2627-cong-cu/1.0"


class DuAn:
    def __init__(self, ten, cho_phep_that=False):
        if ten not in ("thu", "that"):
            raise SystemExit("Dự án phải là 'thu' hoặc 'that'")
        if ten == "that" and not cho_phep_that:
            raise SystemExit("Từ chối dự án thật: cần cờ --cho_phep_that (chỉ khi anh đồng ý trong khung chat)")
        self.ten = ten
        c = json.loads((BI_MAT / f"du_an_{ten}.json").read_text(encoding="utf-8"))
        self.url = c["url"].rstrip("/")
        self.ma = c["ma_du_an"]
        self._cong_khai = c["khoa_cong_khai"]
        self._bi_mat = c["khoa_bi_mat"]
        self._truy_cap = (BI_MAT / "ma_truy_cap_supabase.txt").read_text(encoding="utf-8").strip()

    def chan_thu_xq(self):
        """Gọi ở công cụ ghi lược đồ xq (nạp, làm mới, kiểm, thử tải) khi đi đường 'thu'.

        Từ 11/12/2026 anh cho dùng dự án thử làm dự án thật: BI_MAT/du_an_that.json trỏ cùng mã dự án.
        Khi đó đường 'thu' ghi thẳng vào buổi thi thật, nên phải đi 'that' kèm --cho_phep_that.
        Công cụ trang thực hành (lược đồ th) không gọi hàm này."""
        f = BI_MAT / "du_an_that.json"
        if self.ten == "thu" and f.exists() and json.loads(f.read_text(encoding="utf-8"))["ma_du_an"] == self.ma:
            raise SystemExit("Dự án thử đã thành dự án thật (11/12/2026): công cụ thử XQ bị chặn; "
                             "nạp thật dùng --du_an that --cho_phep_that, chỉ khi anh đồng ý trong khung chat")

    def _gui(self, url, than, dau, phuong_thuc="POST"):
        dau = {"User-Agent": UA, **dau}
        data = None if than is None else json.dumps(than).encode("utf-8")
        if data is not None:
            dau.setdefault("Content-Type", "application/json")
        r = urllib.request.Request(url, data=data, headers=dau, method=phuong_thuc)
        # mạng tới Supabase thỉnh thoảng đứt giữa chừng (SSL EOF, reset): dự án thử thì thử lại tối đa 3 lần;
        # dự án thật không tự thử lại, vì lệnh ghi có thể đã chạy xong trước khi đứt
        so_lan = 4 if self.ten == "thu" else 1
        for lan in range(so_lan):
            try:
                with urllib.request.urlopen(r, timeout=60) as f:
                    return f.status, dict(f.headers), f.read()
            except urllib.error.HTTPError as e:
                return e.code, dict(e.headers), e.read()
            except (urllib.error.URLError, ConnectionError, http.client.RemoteDisconnected):
                if lan == so_lan - 1:
                    raise
                time.sleep(2)

    def sql(self, cau):
        """Chạy SQL qua Management API; trả (mã, kết quả JSON hoặc chữ)."""
        ma, _, b = self._gui(f"https://api.supabase.com/v1/projects/{self.ma}/database/query",
                             {"query": cau}, {"Authorization": f"Bearer {self._truy_cap}"})
        return ma, _doc(b)

    def rest(self, duong, khoa="cong_khai", phuong_thuc="GET", than=None, dau=None, tho=False):
        """Gọi /rest/v1/<duong> với apikey công khai hay bí mật. Trả (mã, đầu, nội dung)."""
        k = self._bi_mat if khoa == "bi_mat" else self._cong_khai
        d = {"apikey": k, **(dau or {})}
        ma, h, b = self._gui(f"{self.url}/rest/v1/{duong}", than, d, phuong_thuc)
        return ma, h, (b if tho else _doc(b))

    def rpc(self, ten, d=None, khoa="cong_khai", dau=None, tho=False):
        return self.rest(f"rpc/{ten}", khoa, "POST", {"d": d if d is not None else {}}, dau, tho)


def _doc(b):
    t = b.decode("utf-8", "replace")
    try:
        return json.loads(t)
    except ValueError:
        return t
