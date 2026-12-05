# -*- coding: utf-8 -*-
"""Bảng điểm và CSV điểm cho app thi trên mạng (O0 mục 9.3, 15.5; ĐT3 mục 7.3, 9). Chạy trên laptop, sau khi kéo dữ liệu về.

  python -X utf8 diem_online.py --de <DE_TREN_APP> --du_lieu <thư mục có nhat_ky.jsonl hay nhat_ky_online.jsonl> [--tam]

Ra <du_lieu>/xuat/: diem_thuc_hanh_<giờ>.csv (+ .txt), và diem_ly_thuyet_<giờ>.csv (+ .txt) khi có bài làm lý thuyết trên app.
Không có --tam: chặn xuất (không ghi tệp) khi còn đợt chưa khóa, bài chưa khóa kể cả bài kéo dài, bài không chấm được,
bản đến muộn chưa duyệt ở mọi phần, câu kết luận chưa chấm lượt 1.  --tam: bản tạm, câu kết luận chưa chấm tính 0.
"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phan2  # noqa: E402  (thêm APP_THI vào sys.path)
import cham  # noqa: E402
import nap_de  # noqa: E402

TIEU_DE_TH = "Mã học viên;Điểm;Ghi chú;Điểm 4 tầng;Số câu có phim đúng"
TIEU_DE_LT = "Mã học viên;Điểm;Ghi chú"


class Chan(Exception):
    def __init__(self, ds):
        super().__init__("Chưa xuất được: " + "; ".join(ds))
        self.ds = ds


class NguCanh:
    """Đề, bộ câu, bộ lý thuyết và trạng thái đã dựng lại."""

    def __init__(self, de, du_lieu):
        self.bo, self.cau, self.lt = nap_de.Bo(de), phan2.nap_bo_cau(de), phan2.nap_bo_lt(de)
        self.tt = phan2.dung_lai(du_lieu)

    def dot_tt(self, so):
        return self.tt["dot"].get(str(so)) or {"tt": "chua_mo", "lt_bat": False}

    def bai_that(self):
        return [b for b in self.tt["bai"].values() if (self.bo.thi_sinh.get(b["ma_hv"]) or {}).get("nhom") != 0]

    def ck_l1(self, b):
        """Điểm chấm tay lượt 1 còn hiệu lực (như may_chu.ck_l1)."""
        x = (self.tt["ck"].get(b["ma_cham"] or "") or {}).get("l1")
        return x if cham.ck_hop_le(x, b["tra_loi"]) else None

    def chua_cham(self):
        return [b for b in self.bai_that() if b["tt"] == "da_khoa" and not cham.ket_luan_trong(b["tra_loi"]) and not self.ck_l1(b)]

    def den_muon_cho(self):
        """[(mã, phần, số bản)] bản đến muộn chưa duyệt, mọi phần."""
        ra = []
        for b in self.bai_that():
            for ten, ds in (("phần 1", b["den_muon"]), ("lý thuyết", b["p0"]["den_muon"]), ("phần 2", b["p2"]["den_muon"])):
                n = sum(1 for x in ds if x["duyet"] is None)
                if n:
                    ra.append((b["ma_hv"], ten, n))
        return ra

    # ---- điểm một bài
    def diem_bai(self, b, tam=False):
        bo = self.bo
        r = {"ma_hv": b["ma_hv"], "dot": b["dot"], "de": b["de"], "trang_thai": b["tt"], "loi": None, "tong": None, "so_dung": 0, "co_p2": False,
             "diem_th": None, "lt": None, "chi_tiet": None}
        khoa = bo.khoa.get(b["de"])
        if khoa is None or bo.loi_chung or bo.loi_de.get(b["de"]):
            r["loi"] = "đề hoặc khóa có lỗi"
        else:
            ck = self.ck_l1(b)
            d_tay = cham.F(ck["diem"]) if ck else (cham.Fraction(0) if tam else None)
            try:
                kq = cham.cham(b["tra_loi"], khoa, bo.chung, d_tay)
                r["tong"], r["chi_tiet"] = kq["tong"], kq
            except (KeyError, TypeError, ValueError, ZeroDivisionError):
                r["loi"] = "đề hoặc khóa có lỗi"
        d = bo.dot(b["dot"]) or {}
        ten = d.get("cau")
        if ten:
            r["co_p2"] = True
            bo2, kh2 = self.cau["cau"].get(ten), self.cau["khoa"].get(ten)
            if self.cau["loi_chung"] or self.cau["loi_bo"].get(ten) or not bo2 or not kh2:
                r["loi"] = "bộ câu có phim hoặc khóa phần 2 có lỗi"
            else:
                try:
                    r["so_dung"] = phan2.cham2(phan2.kiem_tra_loi2(b["p2"]["tra_loi"], bo2), bo2, kh2)["so_dung"]
                except ValueError:
                    r["loi"] = "bài làm phần 2 không hợp lệ"
        if r["loi"] is None and r["tong"] is not None:
            r["diem_th"] = phan2.diem_th(r["tong"], r["so_dung"], self.cau["diem"])
        lt = d.get("lt")
        if lt and self.dot_tt(b["dot"]).get("lt_bat"):
            b_lt, k_lt = self.lt["lt"].get(lt), self.lt["khoa"].get(lt)
            if self.lt["loi_chung"] or self.lt["loi_bo"].get(lt) or not b_lt or not k_lt or not self.lt["diem_lt"]:
                r["loi"] = r["loi"] or "bộ lý thuyết hoặc khóa lý thuyết có lỗi"
                r["lt"] = {"so_dung": None, "diem": None}
            else:
                try:
                    n = phan2.cham_lt(phan2.kiem_tra_loi2(b["p0"]["tra_loi"], b_lt), b_lt, k_lt)
                    r["lt"] = {"so_dung": n, "diem": phan2.diem_lt(n, self.lt["diem_lt"])}
                except ValueError:
                    r["loi"] = r["loi"] or "bài làm lý thuyết không hợp lệ"
                    r["lt"] = {"so_dung": None, "diem": None}
        return r

    def bang_diem(self, tam=False):
        return [self.diem_bai(b, tam) for b in sorted(self.bai_that(), key=lambda b: b["ma_hv"])]

    # ---- chặn xuất chính thức
    def chan_xuat(self, rows=None):
        bo, chan = self.bo, []
        rows = rows if rows is not None else self.bang_diem(False)
        bai = self.bai_that()
        for c in bo.buoi.get("dot", []):
            co = any(b["dot"] == c["so"] for b in bai)
            if (c["nhom"] is not None or co) and self.dot_tt(c["so"])["tt"] != "da_khoa":
                chan.append(f"Đợt {c['so']} chưa khóa")
        chua = sorted(b["ma_hv"] for b in bai if b["tt"] != "da_khoa")
        if chua:
            kd = sorted(b["ma_hv"] for b in bai if b["tt"] != "da_khoa" and b.get("keo_dai"))
            chan.append(f"Còn {len(chua)} bài chưa khóa (đang làm, đang mở lại hoặc kéo dài): " + ", ".join(chua[:5]) + (f"; trong đó bài kéo dài: {', '.join(kd[:5])}" if kd else ""))
        khong = sorted(r["ma_hv"] for r in rows if r["trang_thai"] == "da_khoa" and r["loi"])
        if khong:
            chan.append(f"{len(khong)} bài không chấm được vì đề hoặc khóa có lỗi: " + ", ".join(khong[:5]))
        cho = self.den_muon_cho()
        if cho:
            chan.append(f"Còn {sum(n for _, _, n in cho)} bản đến muộn chưa duyệt: " + ", ".join(f"{m} ({ph})" for m, ph, _ in cho[:5]))
        cc = self.chua_cham()
        if cc:
            chan.append(f"Còn {len(cc)} câu kết luận chưa chấm lượt 1")
        return chan

    # ---- tệp
    def xuat(self, thu_muc_du_lieu, tam=False, now=None):
        """Ghi CSV và .txt vào <du_lieu>/xuat. Chặn (Chan) thì không ghi gì. Trả {"thuc_hanh": (đường dẫn, nội dung bytes), "ly_thuyet": … hay None}."""
        rows = self.bang_diem(tam)
        if not tam:
            chan = self.chan_xuat(rows)
            if chan:
                raise Chan(chan)
        now = time.time() if now is None else now
        ten = time.strftime("%Y%m%d_%H%M%S", time.localtime(now)) + ("_TAM" if tam else "")
        xuat = Path(thu_muc_du_lieu) / "xuat"
        xuat.mkdir(parents=True, exist_ok=True)
        luc = time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(now))
        khoa = [f"Khóa đề {m}: phiên bản {k.get('phien_ban')}" for m, k in sorted(self.bo.khoa.items())]
        khoa += [f"Khóa bộ câu có phim {m}: phiên bản {k.get('phien_ban')}" for m, k in sorted(self.cau["khoa"].items())]
        khoa += [f"Khóa lý thuyết {m}: phiên bản {k.get('phien_ban')}" for m, k in sorted(self.lt["khoa"].items())]
        ra = {}

        def ghi(nhan, tieu_de, dong, cong_thuc):
            nd = b"\xef\xbb\xbf" + ("\r\n".join([tieu_de] + dong) + "\r\n").encode("utf-8")
            p = xuat / f"{nhan}_{ten}.csv"
            p.write_bytes(nd)
            vb = [f"Xuất lúc {luc}", f"Số dòng điểm: {len(dong)}" + (" (BẢN TẠM)" if tam else ""),
                  f"Số bài thật trong dữ liệu: {len(rows)} (đã khóa: {sum(1 for r in rows if r['trang_thai'] == 'da_khoa')}); đối chiếu với số dòng trên", cong_thuc] + khoa
            (xuat / f"{nhan}_{ten}.txt").write_text("\n".join(vb) + "\n", encoding="utf-8")
            return p, nd

        dm = self.cau["diem"]
        th = [f"{r['ma_hv']};{cham.lam_tron(r['diem_th'])};;{cham.lam_tron(r['tong'])};{r['so_dung']}"
              for r in rows if r["trang_thai"] == "da_khoa" and r["diem_th"] is not None]
        ra["thuc_hanh"] = ghi("diem_thuc_hanh", TIEU_DE_TH, th,
                              f"Điểm = {dm['he_so_4_tang']} × điểm 4 tầng + {dm['moi_cau_phim']} × số câu có phim đúng (thang 10, làm tròn nửa lên 2 chữ số)")
        lt = [f"{r['ma_hv']};{cham.lam_tron(r['lt']['diem'])};" for r in rows
              if r["trang_thai"] == "da_khoa" and r["lt"] and r["lt"]["diem"] is not None]
        ra["ly_thuyet"] = ghi("diem_ly_thuyet", TIEU_DE_LT, lt,
                              f"Điểm lý thuyết = {self.lt['diem_lt']['moi_cau']} × số câu đúng (20 câu, thang 10)") if lt else None
        return ra


def in_bang(ngu_canh, tam, in_=print):
    in_("Mã học viên · đợt · 4 tầng · số câu có phim đúng · điểm thực hành · lý thuyết (đúng/điểm) · trạng thái")
    for r in ngu_canh.bang_diem(tam):
        lt = "-" if not r["lt"] else (f"{r['lt']['so_dung']}/{cham.lam_tron(r['lt']['diem'])}" if r["lt"]["diem"] is not None else "lỗi")
        in_(f"{r['ma_hv']} · {r['dot']} · {cham.lam_tron(r['tong']) if r['tong'] is not None else 'chưa đủ'} · {r['so_dung'] if r['co_p2'] else 'không có'} · "
            f"{cham.lam_tron(r['diem_th']) if r['diem_th'] is not None else 'chưa đủ'} · {lt} · {r['trang_thai']}" + (f" · LỖI: {r['loi']}" if r["loi"] else ""))


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--de", required=True)
    ap.add_argument("--du_lieu", required=True)
    ap.add_argument("--tam", action="store_true")
    a = ap.parse_args(argv)
    nc = NguCanh(a.de, a.du_lieu)
    in_bang(nc, a.tam)
    try:
        ra = nc.xuat(a.du_lieu, a.tam)
    except Chan as e:
        print("CHẶN: " + "\n  - ".join([""] + e.ds))
        raise SystemExit(2)
    for k, v in ra.items():
        if v:
            print(f"Đã ghi {v[0]}")


if __name__ == "__main__":
    main()
