# -*- coding: utf-8 -*-
"""Phép kiểm O5 cho công cụ laptop, KHÔNG MẠNG (chỉ localhost) và không gọi Supabase: ap_dung2, keo_ve, dong_bo_len, diem_online,
phan_tich_p2, may_chu_laptop. Dữ liệu giả: kiem_online/de_gia (chạy tao_de_gia_p2.py trước nếu thiếu).
Chạy:  python -X utf8 kiem_laptop.py
"""
import copy
import io
import json
import re
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path

sys.dont_write_bytecode = True
DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parent / "cong_cu_online"))
import phan2  # noqa: E402
import cham  # noqa: E402
import nap_de  # noqa: E402
import trang_thai as tts  # noqa: E402
import keo_ve  # noqa: E402
import dong_bo_len  # noqa: E402
import diem_online  # noqa: E402
import phan_tich_p2  # noqa: E402
import thu_tai  # noqa: E402
import may_chu_laptop  # noqa: E402
import may_chu  # noqa: E402
import lenh_p4  # noqa: E402
import cham_mau  # noqa: E402

DE_GIA = DAY / "de_gia"
DE_THU = DAY.parents[2] / "LUONG_GIA_NOI_BO" / "DE_THU_APP"   # chỉ đọc
KQ = []
T = 1_000_000.0
AI = "giam_thi:gt"


def kiem(ten, ok, chi_tiet=""):
    KQ.append(bool(ok))
    print(("  đạt  " if ok else "  HỎNG ") + ten + (f"  [{chi_tiet}]" if chi_tiet and not ok else ""), flush=True)


def doc_bang_diem(txt):
    """Bản chép sang Python của docBangDiem (App thành viên) và quy tắc nhap_diem_dot: [(mã, điểm, ghi chú)]."""
    dong = [d for d in re.split(r"\r?\n", txt) if d.strip()]
    if not dong:
        return []
    dau = dong[0]
    sep = "\t" if "\t" in dau else (";" if dau.count(";") > dau.count(",") else ",")
    rows = [[c.strip() for c in d.split(sep)] for d in dong]
    try:
        float(rows[0][1].replace(",", "."))
    except (ValueError, IndexError):
        rows = rows[1:]
    out = []
    for r in rows:
        diem = float(r[1].replace(",", "."))
        if not 0 <= diem <= 10:
            raise AssertionError(f"điểm ngoài thang: {r}")
        out.append((r[0].upper(), diem, r[2] if len(r) > 2 else ""))
    return out


# ---------------------------------------------------------------- dựng nhật ký giả theo O0 8.2, 15.4
class NK:
    def __init__(self):
        self.ds, self.moc = [], {}

    def them(self, loai, luc, **kw):
        self.ds.append({"n": len(self.ds) + 1, "luc": luc, "loai": loai, **kw})

    def danh_dau(self, ten):
        self.moc[ten] = len(self.ds)


def kich_ban(bo):
    """Ba đợt: 1 (có lý thuyết, 7 bài: gia hạn từng phần, bản đến muộn, bài kéo dài, mở lại, nạp tệp), 2 (bài từ tệp), 7 (K116)."""
    nk = NK()
    nhom = lambda k: sorted((t for t in bo.thi_sinh.values() if t["nhom"] == k), key=lambda t: t["may"])
    may = {t["ma_hv"]: t["may"] for t in bo.thi_sinh.values()}
    a, b, c, d, e, f, g = [t["ma_hv"] for t in nhom(1)[:7]]
    h = nhom(2)[0]["ma_hv"]
    x1, x2, x3 = [t["ma_hv"] for t in nhom(7)[:3]]
    tk = lambda ma: f"tk_{ma}"
    nk.them("dat_lt", T - 300, dot=1, bat=True, ai=AI)
    nk.them("dat_lt", T - 299, dot=2, bat=True, ai=AI)
    nk.them("mo_vao", T - 200, dot=1, ma_vao="123456", sha_de="s1", sha_khoa="s2", sha_cau="s3", sha_khoa_cau="s4", sha_lt="s5", sha_khoa_lt="s6", ai=AI)
    for i, ma in enumerate([a, b, c, d, e, g]):
        nk.them("vao", T - 100 + i, ma_hv=ma, dot=1, de="TH1", may=may[ma], token=tk(ma))
    nk.them("bat_dau", T, dot=1, han0=T + 960, han2=T + 1440, han=T + 2040, ai=AI)
    nk.them("vao", T + 100, ma_hv=f, dot=1, de="TH1", may=may[f], token=tk(f), han0=T + 960, han2=T + 1440, han=T + 2040)
    nk.danh_dau("sau_bat_dau")
    k_lt = phan2.nap_bo_lt(DE_GIA)["khoa"]["LT1"]["dap_an"]
    dung_lt = lambda n: {f"k{i:02d}": k_lt[f"k{i:02d}"][0] for i in range(1, n + 1)}
    bo_lt = phan2.nap_bo_lt(DE_GIA)["lt"]["LT1"]
    sai_lt = next(p[0] for p in bo_lt["cau"][1]["phuong_an"] if p[0] not in k_lt["k02"])   # một phương án sai hợp lệ của k02
    nk.them("luu_lt", T + 200, ma_hv=a, pb=1, tra_loi=dung_lt(1), luc_uoc=T + 199)
    nk.them("luu_lt", T + 400, ma_hv=d, pb=3, tra_loi=dung_lt(1), luc_uoc=T + 399)
    nk.them("gia_han", T + 300, ma_hv=a, them=120, ly_do="x", ai=AI)
    nk.them("gia_han_dot", T + 500, dot=1, them=30, ly_do="x", ai=AI)
    nk.them("luu", T + 800, ma_hv=g, pb=1, tra_loi={}, luc_uoc=T + 799)
    nk.them("luu", T + 900, ma_hv=a, pb=1, tra_loi={}, luc_uoc=T + 899)
    nk.them("gia_han", T + 1000, ma_hv=b, them=60, ly_do="x", ai=AI)
    nk.them("den_muon_lt", T + 1010, ma_hv=d, pb=5, tra_loi={"k01": k_lt["k01"][0], "k02": sai_lt}, luc_uoc=T + 1009, mat_tu=None)
    nk.them("duyet_den_muon_lt", T + 1100, ma_hv=d, pb=5, dong_y=True, ai=AI)
    nk.danh_dau("truoc_gia_han_dot_2")
    nk.them("gia_han_dot", T + 1600, dot=1, them=60, ly_do="x", ai=AI)
    nk.them("gia_han", T + 1700, ma_hv=c, them=90, ly_do="x", ai=AI)
    nk.them("luu2", T + 1750, ma_hv=e, pb=1, tra_loi={"f1": "p2"}, luc_uoc=T + 1749)
    nk.them("luu2", T + 1800, ma_hv=a, pb=1, tra_loi={"f1": "p1"}, luc_uoc=T + 1799)
    nk.danh_dau("truoc_khoa_1")
    ma_cham = {ma: f"m{i:03d}" for i, ma in enumerate([a, b, c, d, e, f, g])}
    nk.them("khoa_dot", T + 2000, dot=1, ma_cham=ma_cham, chua_nhan=[], keo_dai=[f], ai=AI)
    nk.danh_dau("sau_khoa_1")
    nk.them("nap_tep_bai", T + 2050, ma_hv=a, pb=2, tra_loi={}, luc_uoc=T + 1500, cuoi=True)
    nk.them("nap_tep_bai2", T + 2050, ma_hv=a, pb=3, tra_loi={"f1": "p2", "f2": "p1"}, luc_uoc=T + 1500, cuoi=True)
    nk.them("nap_tep_bai_lt", T + 2050, ma_hv=a, pb=2, tra_loi=dung_lt(12), luc_uoc=T + 900, cuoi=True)
    nk.them("bai_tu_tep", T + 2060, ma_hv=h, dot=2, de="TH1", may=may[h], token=tk(h), pb=1, tra_loi={}, luc_uoc=T + 500, ma_cham="mh01", ai=AI,
            p2={"pb": 4, "tra_loi": {"f1": "p2"}, "luc_uoc": T + 500}, lt={"pb": 2, "tra_loi": dung_lt(3), "luc_uoc": T + 500})
    nk.them("mo_lai", T + 2100, ma_hv=g, ma_vao="654321", han0=T + 2700, han2=T + 2880, han=T + 3180, phut_0=10, phut_1=5, phut_2=3, ly_do="x", ai=AI)
    nk.them("mo_lai_vao", T + 2110, ma_hv=g, may="26", token="tk_g2")
    nk.them("den_muon2", T + 2200, ma_hv=e, pb=2, tra_loi={"f1": "p1"}, luc_uoc=T + 2199, mat_tu=None)
    nk.them("duyet_den_muon2", T + 2210, ma_hv=e, pb=2, dong_y=False, ai=AI)
    nk.danh_dau("truoc_khoa_bai")
    nk.them("khoa_bai", T + 2200, ma_hv=f)
    nk.them("khoa_bai", T + 3300, ma_hv=g)
    nk.danh_dau("het_dot_1_2")
    # đợt 7 (bài mẫu K116: điểm 4 tầng 7,00 với câu kết luận 0,5)
    bai4 = cham.kiem_tra_loi(cham_mau.BAI, bo.chung, bo.de["TH4"])
    dung2 = [{"f1": "p3", "f2": "p1", "f3": "p4", "f4": "p4"}, {"f1": "p1", "f2": "p2", "f3": "p1", "f4": "p1", "f5": "p2"},
             {"f1": "p3", "f2": "p1", "f3": "p2", "f4": "p4", "f5": "p1"}]
    t7 = T + 4000
    nk.them("mo_vao", t7 - 100, dot=7, ma_vao="777777", ai=AI)
    for ma in (x1, x2, x3):
        nk.them("vao", t7 - 50, ma_hv=ma, dot=7, de="TH4", may=may[ma], token=tk(ma))
    nk.them("bat_dau", t7, dot=7, han2=t7 + 480, han=t7 + 1080, ai=AI)
    for ma, p2 in zip((x1, x2, x3), dung2):
        nk.them("luu", t7 + 100, ma_hv=ma, pb=1, tra_loi=bai4, luc_uoc=t7 + 99)
        nk.them("luu2", t7 + 700, ma_hv=ma, pb=1, tra_loi=p2, luc_uoc=t7 + 699, cuoi=True)
    nk.them("khoa_dot", t7 + 1200, dot=7, ma_cham={x1: "q001", x2: "q002", x3: "q003"}, chua_nhan=[], keo_dai=[], ai=AI)
    nk.danh_dau("het")
    return nk, {"a": a, "b": b, "c": c, "d": d, "e": e, "f": f, "g": g, "h": h, "x": (x1, x2, x3), "ma_cham_x": {x1: "q001", x2: "q002", x3: "q003"}, "bai4": bai4}


def ck(ma_cham, bai, luc):
    return {"loai": "ck_cham", "luc": luc, "ma_cham": ma_cham, "luot": 1, "diem": 0.5, "ten": "x", "kl_h": cham.kl_hash(bai)}


def ap(ds, day_du=True):
    tt = tts.tt_moi()
    for e in ds:
        _cu = phan2._AP_CU
        _cu(tt, e)
        if day_du:
            phan2.ap_dung2(tt, e)
    return tt


def ghi_log(thu_muc, ds, ten="nhat_ky.jsonl"):
    Path(thu_muc).mkdir(parents=True, exist_ok=True)
    (Path(thu_muc) / ten).write_bytes(b"".join(keo_ve.dong_json(e).encode("utf-8") for e in ds))


def noi_ck(ds, ban):
    """Thêm ck_cham lượt 1 cho 3 bài đợt 7 (sự kiện chỉ có trên laptop), đánh lại n."""
    ra = [dict(e) for e in ds]
    for ma, mc in ban["ma_cham_x"].items():
        e = ck(mc, ban["bai4"], T + 6000)
        e["n"] = ra[-1]["n"] + 1
        ra.append(e)
    return ra


def sai_lt_k02(nk):
    return next(e for e in nk.ds if e["loai"] == "den_muon_lt")["tra_loi"]["k02"]


# ---------------------------------------------------------------- A. ap_dung2
def kiem_ap_dung2(bo, nk, ban):
    print("A. ap_dung2, dung_lai")
    a, b, c, d, e, f, g, h = (ban[k] for k in "abcdefgh")
    tt = ap(nk.ds[:nk.moc["sau_bat_dau"]])
    dt = tt["dot"]["1"]
    kiem("bat_dau (thứ tự 0.4): đợt có han0, han2, han nối tiếp và lt_bat", (dt["han0"], dt["han2"], dt["han"], dt["lt_bat"]) == (T + 960, T + 1440, T + 2040, True), dt)
    kiem("bat_dau: bài đã vào đủ ba mốc, trạng thái dang_lam", all((x["han0"], x["han2"], x["han"], x["tt"]) == (T + 960, T + 1440, T + 2040, "dang_lam") for x in tt["bai"].values()))
    kiem("vao sau Bắt đầu (bài f): ba mốc theo sự kiện", (tt["bai"][f]["han0"], tt["bai"][f]["han2"], tt["bai"][f]["han"]) == (T + 960, T + 1440, T + 2040))
    kiem("dat_lt đợt 2 bật trước Mở vào", tt["dot"]["2"]["lt_bat"] is True and tt["dot"]["1"]["sha_lt"] == "s5")
    tt = ap(nk.ds[:nk.moc["truoc_khoa_1"]])
    mo = lambda ma: (tt["bai"][ma]["han0"], tt["bai"][ma]["han2"], tt["bai"][ma]["han"])
    kiem("gia_han lúc đang lý thuyết (a): dời cả han0, han2, han (+120, +30; han thêm +60 lần hai)", mo(a) == (T + 1110, T + 1590, T + 2250), mo(a))
    kiem("gia_han ở phần 2 (b, luc ≥ han0): han0 đứng yên, han2 và han dời", mo(b) == (T + 990, T + 1530, T + 2190), mo(b))
    kiem("gia_han ở phần 1 (c, luc ≥ han2): chỉ han dời (+60 +90)", mo(c) == (T + 990, T + 1470, T + 2220), mo(c))
    kiem("gia_han_dot lần hai (luc ≥ han2): chỉ han + 60 (d, e, g, f)", all(mo(m) == (T + 990, T + 1470, T + 2130) for m in (d, e, g, f)), [mo(m) for m in (d, e, g, f)])
    kiem("gia_han_dot mức đợt: han0 +30, han2 +30 (lần một), han +30 +60", (tt["dot"]["1"]["han0"], tt["dot"]["1"]["han2"], tt["dot"]["1"]["han"]) == (T + 990, T + 1470, T + 2130))
    cu = ap(nk.ds[:nk.moc["truoc_khoa_1"]], day_du=False)
    kiem("ap_dung cũ một mình cho cùng mốc cuối han (mốc cuối luôn dời, không còn lệch O0 8.3)", cu["bai"][c]["han"] == T + 2220 and tt["bai"][c]["han"] == T + 2220)
    kiem("luu_lt, den_muon_lt + duyet_den_muon_lt: bản 5 thay bản 3, đánh dấu muon", (tt["bai"][d]["p0"]["pb"], tt["bai"][d]["p0"]["muon"]) == (5, True)
         and tt["bai"][d]["p0"]["den_muon"][0]["duyet"] is True and tt["bai"][d]["p0"]["tra_loi"]["k02"] == sai_lt_k02(nk))
    kiem("luu, luu2, luu_lt vào đúng khối: phần 1, 2, lý thuyết tách nhau", tt["bai"][a]["pb"] == 1 and tt["bai"][a]["p2"]["pb"] == 1 and tt["bai"][a]["p0"]["pb"] == 1 and tt["bai"][e]["p0"]["pb"] == 0)
    tt = ap(nk.ds[:nk.moc["sau_khoa_1"]])
    kiem("khoa_dot keo_dai: bài f vẫn dang_lam, keo_dai (sửa lệch 2); bài khác đã khóa", tt["bai"][f]["tt"] == "dang_lam" and tt["bai"][f]["keo_dai"] and tt["dot"]["1"]["tt"] == "da_khoa"
         and all(tt["bai"][m]["tt"] == "da_khoa" for m in (a, b, c, d, e, g)))
    kiem("ap_dung cũ một mình khóa luôn bài kéo dài", ap(nk.ds[:nk.moc["sau_khoa_1"]], day_du=False)["bai"][f]["tt"] == "da_khoa")
    kiem("ma_cham cấp cho cả bài kéo dài", tt["bai"][f]["ma_cham"] == "m005")
    tt = ap(nk.ds[:nk.moc["truoc_khoa_bai"]])
    kiem("nap_tep_bai, nap_tep_bai2, nap_tep_bai_lt: từng phần có bản mới và nhan_cuoi", tt["bai"][a]["pb"] == 2 and tt["bai"][a]["p2"]["pb"] == 3 and tt["bai"][a]["p0"]["pb"] == 2
         and tt["bai"][a]["p2"]["nhan_cuoi"] and tt["bai"][a]["p0"]["nhan_cuoi"])
    hh = tt["bai"][h]
    kiem("bai_tu_tep: p2 và lý thuyết có dữ liệu, bài khóa, đợt 2 khóa", hh["tt"] == "da_khoa" and hh["p2"]["pb"] == 4 and hh["p0"]["pb"] == 2 and tt["dot"]["2"]["tt"] == "da_khoa" and hh["han2"] == hh["han"])
    gg = tt["bai"][g]
    kiem("mo_lai: han0, han2, han theo sự kiện, máy mới, không phải bài kéo dài", (gg["tt"], gg["han0"], gg["han2"], gg["han"], gg["may"], gg["keo_dai"]) == ("dang_lam", T + 2700, T + 2880, T + 3180, "26", False), gg)
    kiem("den_muon2 rồi duyệt từ chối: p2 vẫn pb 1, bản đến muộn thành False", tt["bai"][e]["p2"]["pb"] == 1 and tt["bai"][e]["p2"]["den_muon"][0]["duyet"] is False)
    kiem("bài f còn là bài kéo dài trước khoa_bai", tt["bai"][f]["tt"] == "dang_lam" and tt["bai"][f]["keo_dai"])
    tt = ap(nk.ds[:nk.moc["het_dot_1_2"]])
    kiem("khoa_bai: bài kéo dài và bài mở lại thành da_khoa", tt["bai"][f]["tt"] == "da_khoa" and tt["bai"][g]["tt"] == "da_khoa")
    kiem("tt['n'] đi theo sự kiện, tt['n_mang'] chỉ khi có", tt["n"] == nk.moc["het_dot_1_2"] and "n_mang" not in tt)
    e2 = {**nk.ds[0], "n": 99, "n_mang": 7}
    t2 = ap(nk.ds[:1] + [e2])
    kiem("n_mang được ghi nhớ", t2["n_mang"] == 7)
    # dung_lai từ tệp
    with tempfile.TemporaryDirectory() as tmp:
        ghi_log(tmp, nk.ds)
        t3 = phan2.dung_lai(tmp)
        kiem("dung_lai từ nhat_ky.jsonl = áp từng sự kiện", t3 == ap(nk.ds))
        (Path(tmp) / "nhat_ky.jsonl").write_bytes((Path(tmp) / "nhat_ky.jsonl").read_bytes() + b'{"n": 9999, "lo')
        kiem("dung_lai bỏ dòng cuối hỏng", phan2.dung_lai(tmp) == t3)
        ghi_log(tmp, nk.ds[:5] + nk.ds[6:])
        try:
            phan2.dung_lai(tmp)
            kiem("dung_lai báo n không liên tục", False)
        except RuntimeError as ex:
            kiem("dung_lai báo n không liên tục", "không liên tục" in str(ex))
        (Path(tmp) / "nhat_ky.jsonl").unlink()
        ghi_log(tmp, nk.ds, "nhat_ky_online.jsonl")
        kiem("dung_lai đọc được nhat_ky_online.jsonl", phan2.dung_lai(tmp) == t3)
    # dữ liệu cũ (không có han2): gia_han giữ han2 = han
    cu = [{"n": 1, "luc": T, "loai": "vao", "ma_hv": "X", "dot": 1, "de": "TH1", "may": "01", "token": "t"},
          {"n": 2, "luc": T, "loai": "bat_dau", "dot": 1, "han": T + 600, "ai": AI},
          {"n": 3, "luc": T + 10, "loai": "gia_han", "ma_hv": "X", "them": 60, "ly_do": "x", "ai": AI}]
    tc = ap(cu)
    kiem("nhật ký trước 0.3: han2 = han, vẫn dời theo gia_han", (tc["bai"]["X"]["han"], tc["bai"]["X"]["han2"], tc["bai"]["X"]["han0"]) == (T + 660, T + 660, None))
    # nhật ký trước 0.4 (thứ tự cũ 0, 1, 2; gia_han2, chi_han2): vẫn đọc như cũ
    cu4 = [{"n": 1, "luc": T, "loai": "vao", "ma_hv": "X", "dot": 1, "de": "TH1", "may": "01", "token": "t"},
           {"n": 2, "luc": T, "loai": "vao", "ma_hv": "Y", "dot": 1, "de": "TH1", "may": "02", "token": "u"},
           {"n": 3, "luc": T + 1, "loai": "bat_dau", "dot": 1, "han0": T + 960, "han": T + 1560, "han2": T + 2040, "ai": AI},
           {"n": 4, "luc": T + 1600, "loai": "gia_han_dot", "dot": 1, "them": 60, "ly_do": "x", "ai": AI, "chi_han2": ["X", "Y"], "ca_han0": []},
           {"n": 5, "luc": T + 1700, "loai": "gia_han2", "ma_hv": "Y", "them": 90, "ly_do": "x", "ai": AI}]
    t4 = ap(cu4)
    kiem("nhật ký cũ có gia_han2, chi_han2: han đứng yên, chỉ han2 dời (cách đọc thứ tự cũ)",
         (t4["bai"]["X"]["han"], t4["bai"]["X"]["han2"], t4["bai"]["Y"]["han"], t4["bai"]["Y"]["han2"], t4["dot"]["1"]["han"], t4["dot"]["1"]["han2"])
         == (T + 1560, T + 2100, T + 1560, T + 2190, T + 1560, T + 2100), t4)
    tts_cu = tts.ap_dung
    may_chu_laptop.cai()
    kiem("may_chu_laptop.cai: ap_dung thành bản đầy đủ, gọi hai lần vẫn an toàn", tts.ap_dung is phan2.ap_dung_day_du and (may_chu_laptop.cai() or True) and tts.ap_dung._cu is tts_cu)
    kiem("sự kiện lạ (roi_man_hinh): ap_dung2 không lỗi, chỉ tăng n", ap(nk.ds[:3] + [{"n": 4, "luc": T, "loai": "roi_man_hinh", "ma_hv": "X", "kieu": "roi"}])["n"] == 4)


# ---------------------------------------------------------------- B. keo_ve
def kiem_keo_ve(nk):
    print("B. keo_ve")
    ds = nk.ds

    def nguon_tu(dsx):
        return lambda tu: {"dong": [e for e in dsx if e["n"] > tu][:keo_ve.TOI_DA], "tong": dsx[-1]["n"]}
    with tempfile.TemporaryDirectory() as tmp:
        ra = Path(tmp) / "buoi"
        moi, tong = keo_ve.keo(nguon_tu(ds[:40]), ra)
        tep = ra / "nhat_ky_online.jsonl"
        dong = tep.read_text(encoding="utf-8").splitlines()
        kiem("kéo lần đầu: đủ dòng, giữ nguyên n, tong đúng", moi == 40 and tong == 40 and [json.loads(x)["n"] for x in dong] == list(range(1, 41)))
        kiem("dòng ghi giống NhatKy.ghi (không khoảng trắng thừa, tiếng Việt giữ nguyên)", dong[0] == json.dumps(ds[0], ensure_ascii=False, separators=(",", ":")))
        moi, _ = keo_ve.keo(nguon_tu(ds[:40]), ra)
        kiem("kéo lại: không ghi trùng", moi == 0 and len(tep.read_text(encoding="utf-8").splitlines()) == 40)
        moi, _ = keo_ve.keo(nguon_tu(ds), ra)
        kiem("kéo tiếp từ chỗ cũ", moi == len(ds) - 40 and len(tep.read_text(encoding="utf-8").splitlines()) == len(ds))
        kiem("tệp dựng lại được trạng thái", phan2.dung_lai(ra) == ap(ds))
        # lệch
        ra2 = Path(tmp) / "lech"
        keo_ve.keo(nguon_tu(ds[:10]), ra2)
        thieu = [e for e in ds if e["n"] <= 10 or e["n"] >= 13]
        try:
            keo_ve.keo(lambda tu: {"dong": [e for e in thieu if e["n"] > tu], "tong": ds[-1]["n"]}, ra2)
            kiem("n không liên tục thì dừng", False)
        except keo_ve.LechLienTuc:
            kiem("n không liên tục thì dừng và không ghi dòng sau chỗ lệch", len((ra2 / "nhat_ky_online.jsonl").read_text(encoding="utf-8").splitlines()) == 10)
        # dòng cuối hỏng
        ra3 = Path(tmp) / "hong"
        keo_ve.keo(nguon_tu(ds[:10]), ra3)
        with open(ra3 / "nhat_ky_online.jsonl", "ab") as f:
            f.write(b'{"n":11,"lu')
        keo_ve.keo(nguon_tu(ds[:20]), ra3)
        kiem("dòng cuối hỏng bị cắt rồi kéo lại đủ", [json.loads(x)["n"] for x in (ra3 / "nhat_ky_online.jsonl").read_text(encoding="utf-8").splitlines()] == list(range(1, 21)))
        # nhiều trang
        nhieu = [{"n": i, "luc": float(i), "loai": "da_xu_ly_tam", "may": "01"} for i in range(1, 4501)]
        moi, tong = keo_ve.keo(nguon_tu(nhieu), Path(tmp) / "nhieu")
        kiem("4500 sự kiện qua 3 trang", moi == 4500 and tong == 4500)
        # da_co thấp hơn cuối tệp (laptop mất vài dòng): khi_co gọi lại, tệp không ghi trùng
        goi = []
        keo_ve.keo(nguon_tu(ds), ra, da_co=30, khi_co=goi.append)
        kiem("da_co < cuối tệp: khi_co nhận đúng các n > da_co, tệp không đổi", [e["n"] for e in goi] == list(range(31, len(ds) + 1)) and len(tep.read_text(encoding="utf-8").splitlines()) == len(ds))


# ---------------------------------------------------------------- C. dong_bo_len
def kiem_dong_bo():
    print("C. dong_bo_len --chi_kiem")
    for ten, de in (("de_gia", DE_GIA), ("DE_THU_APP", DE_THU)):
        with redirect_stdout(io.StringIO()) as o:
            goi = dong_bo_len.chay("thu", de, chi_kiem=True)
        s = json.dumps(goi, ensure_ascii=False)
        kiem(f"{ten}: dựng gói không lỗi, in tóm tắt, không có lỗi chặn", "Cỡ gói" in o.getvalue() and not goi["buoi"]["loi_chung"] and not any(d["loi"] for d in goi["dot"]))
        cam = ['"dap_an"', '"nguon"', "XQB-LG", '"khoa"', '"khoa_cau"', '"khoa_lt"', '"ban_soan"', '"mau_thuan"', '"barem"']
        kiem(f"{ten}: gói không chứa chữ khóa/đáp án", not [x for x in cam if x in s], [x for x in cam if x in s])
        nguon = []
        for thu in ("khoa_cau", "khoa_lt"):
            for p in (Path(de) / thu).glob("*.json"):
                nguon += list((json.loads(p.read_text(encoding="utf-8")).get("nguon") or {}).values())
        kiem(f"{ten}: không một giá trị `nguon` nào của khóa nằm trong gói ({len(nguon)} giá trị)", nguon and not [x for x in nguon if x in s])
        bo, cau, lt = nap_de.Bo(de), phan2.nap_bo_cau(de), phan2.nap_bo_lt(de)
        ma_buoi = bo.buoi["ma_buoi"]
        # 11/12: mỗi thí sinh chỉ có bộ của đợt nhóm mình, đợt ngay sau và đợt bù. de_gia: đợt 1–2 CP1+LT1, 3–4 CP2, 5–6 CP3, 7–8 và bù (đợt 9) CP4;
        # nhóm 1: {CP1, LT1, CP4}; 2: {CP1, LT1, CP2, CP4}; 3: {CP2, CP4}; 4: {CP2, CP3, CP4}; 5: {CP3, CP4}; 6: {CP3, CP4}; 7, 8: {CP4}
        # (25 người mỗi nhóm); nhóm 0 (5 người, không có đợt) nhận cả 5 bộ → 475. DE_THU_APP: mọi đợt CT1+LT1 → 60 × 2.
        mong = {"de_gia": 25 * (3 + 4 + 2 + 3 + 2 + 2 + 1 + 1) + 5 * 5, "DE_THU_APP": 60 * 2}[ten]
        kiem(f"{ten}: cau_dao chỉ có bộ của đợt nhóm mình, đợt ngay sau, đợt bù ({mong} dòng)", len(goi["cau_dao"]) == mong, len(goi["cau_dao"]))
        if ten == "de_gia":
            bo_cua = lambda n: {x["ma_bo"] for x in goi["cau_dao"] if x["ma_hv"] == next(t for t in bo.thi_sinh.values() if t["nhom"] == n)["ma_hv"]}
            kiem("de_gia: nhóm 2 có CP1, LT1, CP2, CP4; nhóm 3 có CP2, CP4; nhóm 7 chỉ có CP4; nhóm 0 có mọi bộ",
                 bo_cua(2) == {"CP1", "LT1", "CP2", "CP4"} and bo_cua(3) == {"CP2", "CP4"} and bo_cua(7) == {"CP4"}
                 and bo_cua(0) == {"CP1", "CP2", "CP3", "CP4", "LT1"}, (bo_cua(2), bo_cua(3), bo_cua(7), bo_cua(0)))
        r = next(x for x in goi["cau_dao"] if x["ma_bo"] in cau["cau"])
        kiem(f"{ten}: cau_dao đúng từng byte với phan2.cau_cho_may_thi", r["noi_dung"] == phan2.cau_cho_may_thi(cau["cau"][r["ma_bo"]], r["ma_hv"], ma_buoi))
        r = next((x for x in goi["cau_dao"] if x["ma_bo"] in lt["lt"]), None)
        kiem(f"{ten}: bộ lý thuyết trong cau_dao đúng với phan2.lt_cho_may_thi, không có phim", r and r["noi_dung"] == phan2.lt_cho_may_thi(lt["lt"][r["ma_bo"]], r["ma_hv"], ma_buoi) and "rong" not in r["noi_dung"]["cau"][0])
        kiem(f"{ten}: de_cong_khai.noi_dung = nap_de.de_cho_may_thi, sha phim", all(x["noi_dung"] == nap_de.de_cho_may_thi(bo.de[x["ma_de"]], bo.chung) and len(x["sha"]) == 64 for x in goi["de_cong_khai"]))
        kiem(f"{ten}: dot.loi, buoi.loi_chung chỉ có tep, truong", all(set(x) == {"tep", "truong"} for d in goi["dot"] for x in d["loi"]))
        kiem(f"{ten}: buoi có giay_lt, giay_phan_2, diem, diem_lt, nguong_roi_giay", goi["buoi"]["giay_lt"] == 960 and goi["buoi"]["giay_phan_2"] == 480 and goi["buoi"]["diem_lt"] == {"moi_cau": 0.5}
             and goi["buoi"]["nguong_roi_giay"] == 30 and goi["buoi"]["diem"]["moi_cau_phim"] == 0.6)
    # quét
    bi = copy.deepcopy(goi)
    bi["de_cong_khai"][0]["noi_dung"]["khoa"] = {"x": 1}
    for ten, sua in (("khóa JSON khoa", bi), ("dap_an", {**copy.deepcopy(goi), "x": [{"dap_an": 1}]}), ("XQB-LG", {**copy.deepcopy(goi), "x": ["a XQB-LG-F1-1"]})):
        try:
            dong_bo_len.quet(sua)
            kiem(f"quet dừng khi có {ten}", False)
        except SystemExit:
            kiem(f"quet dừng khi có {ten}", True)
    # luật chặn
    g = goi
    co = {t["ma_hv"] for t in g["thi_sinh"]}
    kiem("chan_nap: chưa đợt nào chạy thì cho phép", not dong_bo_len.chan_nap(g, {"dot_tt": [{"so": 1, "tt": "chua_mo", "lt_bat": False}], "ma_co_bai": []}))
    kiem("chan_nap: đợt đã mở mà đợt bị bỏ trong bộ mới thì chặn", dong_bo_len.chan_nap(g, {"dot_tt": [{"so": 99, "tt": "da_khoa", "lt_bat": False}], "ma_co_bai": []}))
    kiem("chan_nap: mã đã có bài mà không còn trong thi_sinh thì chặn", dong_bo_len.chan_nap(g, {"dot_tt": [], "ma_co_bai": ["KHONGCO"]}))
    kiem("chan_nap: mã còn đủ thì cho phép", not dong_bo_len.chan_nap(g, {"dot_tt": [{"so": 1, "tt": "dang_lam", "lt_bat": True}], "ma_co_bai": sorted(co)[:3]}))
    xau = copy.deepcopy(g)
    xau["dot"][0]["loi"] = [{"tep": "de/TH4.json", "truong": "phim.tep"}]
    kiem("chan_nap: đợt đã chạy mà đề có lỗi trong bộ mới thì chặn", dong_bo_len.chan_nap(xau, {"dot_tt": [{"so": xau["dot"][0]["so"], "tt": "da_khoa"}], "ma_co_bai": []}))
    g2 = copy.deepcopy(g)
    g2["dot"][1]["lt"] = None
    kiem("chan_nap: bật lý thuyết mà bộ mới bỏ bộ lt của đợt thì chặn (DE_THU_APP đợt 2 bị bỏ lt)",
         any("lý thuyết" in x for x in dong_bo_len.chan_nap(g2, {"dot_tt": [{"so": 2, "tt": "mo_vao", "lt_bat": True}], "ma_co_bai": []})))
    kiem("DE_THU_APP (17.4): 8 đợt nhóm 1–8 giờ 07:30 cách 25 phút, mọi đợt TH4, CT1, LT1; đợt 2 giay_phan_2 = giay_lam = 300, đợt khác để buổi",
         [d["so"] for d in g["dot"]] == list(range(1, 9)) and [d["gio"] for d in g["dot"]][:3] == ["07:30", "07:55", "08:20"]
         and all((d["de"], d["cau"], d["lt"]) == ("TH4", "CT1", "LT1") for d in g["dot"])
         and [(d["giay_lt"], d["giay_phan_2"], d["giay_lam"]) for d in g["dot"]] == [(None, None, None), (None, 300, 300)] + [(None, None, None)] * 6, g["dot"][:2])
    kiem("DE_THU_APP (17.4): 60 thí sinh THU01–THU60, nhóm 1 máy 01–30, nhóm 2 máy 01–30; may_thi 30, máy dự phòng 31, 32",
         len(g["thi_sinh"]) == 60 and {(t["nhom"], t["may"]) for t in g["thi_sinh"]} == {(n, f"{m:02d}") for n in (1, 2) for m in range(1, 31)}
         and g["buoi"]["may_thi"] == 30 and g["buoi"]["may_du_phong"] == ["31", "32"] and g["buoi"]["ma_buoi"] == "XQ2627-THU")
    # chạy với máy chủ giả: thứ tự gọi, phim chỉ gửi khi mới, PIN
    ban_goi = []

    class Gia:
        def __init__(self, phim_co):
            self.phim_co = phim_co

        def rpc(self, ten, d=None, khoa="cong_khai", **kw):
            ban_goi.append((ten, d, khoa))
            if ten == "cc_nap" and d.get("chi_doc"):
                return 200, {}, {"dot_tt": [], "ma_co_bai": [], "phim": self.phim_co}
            return 200, {}, {"ok": True}
    with tempfile.TemporaryDirectory() as tmp:
        goi, phim, _ = dong_bo_len.dung_goi(DE_THU)
        co = [{"ten": t, "sha": nap_de.sha(f)} for t, f in phim.items()]
        co[0]["sha"] = "doi"   # phim đổi nội dung
        with redirect_stdout(io.StringIO()) as o:
            dong_bo_len.chay("thu", DE_THU, pin=True, da=Gia(co[:-1]), bi_mat=tmp)   # phim cuối chưa có
        ten = [x[0] for x in ban_goi]
        pins = [x[1] for x in ban_goi if x[0] == "cc_dat_pin"]
        f = Path(tmp) / "pin_thu.txt"
        kiem("chay: chi_doc trước, cc_nap sau, rồi phim, rồi PIN; khóa bí mật cho mọi lệnh cc_", ten[:2] == ["cc_nap", "cc_nap"] and ban_goi[0][1] == {"chi_doc": True} and all(x[2] == "bi_mat" for x in ban_goi))
        kiem("chay: chỉ gửi phim đổi hay mới (2 trên 6)", ten.count("cc_nap_phim") == 2, ten.count("cc_nap_phim"))
        kiem("chay --pin: giám thị 8 chữ số, quản lý 10 ký tự, ghi BI_MAT, đặt qua cc_dat_pin",
             [p["vai"] for p in pins] == ["giam_thi", "quan_ly"] and re.fullmatch(r"\d{8}", pins[0]["pin"]) and len(pins[1]["pin"]) == 10 and f.is_file()
             and pins[0]["pin"] in f.read_text(encoding="utf-8") and pins[1]["pin"] in f.read_text(encoding="utf-8"))
        kiem("chay: gói gửi lên không có chữ khóa", not [x for x in ('"dap_an"', "XQB-LG", '"nguon"') if x in json.dumps(ban_goi[1][1], ensure_ascii=False)])
        ban_goi.clear()
        with redirect_stdout(io.StringIO()):
            dong_bo_len.chay("thu", DE_THU, chi_kiem=True, pin=True, da=Gia([]), bi_mat=tmp)
        kiem("--chi_kiem: không gọi gì cả, kể cả --pin", ban_goi == [])
    try:
        from du_an import DuAn
        DuAn("that")
        kiem("dự án thật cần --cho_phep_that", False)
    except SystemExit:
        kiem("dự án thật cần --cho_phep_that", True)


# ---------------------------------------------------------------- D. diem_online
def tao_de_nho(tmp):
    """Chép de_gia, giữ ba đợt dùng trong kịch bản (1, 2, 7)."""
    d = Path(tmp) / "de"
    shutil.copytree(DE_GIA, d)
    b = json.loads((d / "buoi.json").read_text(encoding="utf-8"))
    b["dot"] = [x for x in b["dot"] if x["so"] in (1, 2, 7)]
    (d / "buoi.json").write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")
    return d


def kiem_diem(nk, ban):
    print("D. diem_online")
    ds = noi_ck(nk.ds, ban)
    with tempfile.TemporaryDirectory() as tmp:
        de = tao_de_nho(tmp)
        dl = Path(tmp) / "dl"
        ghi_log(dl, ds)
        nc = diem_online.NguCanh(de, dl)
        kiem("không có lỗi chặn khi mọi thứ xong", nc.chan_xuat() == [], nc.chan_xuat())
        ra = nc.xuat(dl, now=T)
        nd = ra["thuc_hanh"][1]
        txt = nd.decode("utf-8-sig")
        x1, x2, x3 = ban["x"]
        dong = txt.split("\r\n")
        kiem("CSV thực hành: BOM, CRLF, tiêu đề 5 cột, dấu tách ;", nd[:3] == b"\xef\xbb\xbf" and dong[0] == "Mã học viên;Điểm;Ghi chú;Điểm 4 tầng;Số câu có phim đúng" and txt.endswith("\r\n"))
        kiem("bài mẫu K116: 3 câu đúng → 6,70; 0 → 4,90; 5 → 7,90 (4 tầng 7,00)", f"{x1};6,70;;7,00;3" in dong and f"{x2};4,90;;7,00;0" in dong and f"{x3};7,90;;7,00;5" in dong, dong)
        rows = doc_bang_diem(txt)
        kiem("K117 docBangDiem: đọc đúng mã, điểm, ghi chú rỗng, cột 4–5 không ảnh hưởng", dict((m, d) for m, d, _ in rows)[x1] == 6.7 and all(g == "" for _, _, g in rows) and len(rows) == len(dong) - 2)
        lt = ra["ly_thuyet"][1].decode("utf-8-sig").split("\r\n")
        kiem("CSV lý thuyết riêng: tiêu đề 3 cột, a = 12 câu đúng 6,00", lt[0] == "Mã học viên;Điểm;Ghi chú" and f"{ban['a']};6,00;" in lt, lt)
        kiem("lý thuyết: d dùng bản đến muộn được duyệt (1 đúng, 1 sai = 0,50); h từ tệp 1,50; bài không làm 0,00",
             f"{ban['d']};0,50;" in lt and f"{ban['h']};1,50;" in lt and f"{ban['b']};0,00;" in lt)
        kiem("lý thuyết: chỉ bài của đợt bật lt (không có bài đợt 7), 8 dòng", len(doc_bang_diem("\r\n".join(lt))) == 8 and not any(m in "".join(lt) for m in ban["x"]))
        kiem("CSV lý thuyết đọc bằng docBangDiem", {m for m, _, _ in doc_bang_diem("\r\n".join(lt))} >= {ban["a"], ban["h"]})
        tx = (dl / "xuat").glob("*.txt")
        kiem("có tệp .txt kèm cho từng CSV, ghi phiên bản khóa và công thức", len(list(tx)) == 2 and "Khóa bộ câu có phim CP4: phiên bản 1" in next((dl / "xuat").glob("diem_thuc_hanh_*.txt")).read_text(encoding="utf-8"))
        # điểm của bài a (đợt 1): 2 câu CP1 đúng (f1 p2, f2 p1)
        r = next(x for x in nc.bang_diem() if x["ma_hv"] == ban["a"])
        kiem("bài a: số câu có phim đúng 2 theo bản nạp từ tệp", r["so_dung"] == 2 and r["lt"]["so_dung"] == 12)

        def thu_chan(sua_ds=None, sua_de=None, mong=None, ten=""):
            with tempfile.TemporaryDirectory() as t2:
                de2 = tao_de_nho(t2)
                if sua_de:
                    sua_de(de2)
                d2 = Path(t2) / "dl"
                moi_ds = [dict(x) for x in (sua_ds(ds) if sua_ds else ds)]
                for i, x in enumerate(moi_ds, 1):   # đánh lại n sau khi bỏ sự kiện
                    x["n"] = i
                ghi_log(d2, moi_ds)
                n2 = diem_online.NguCanh(de2, d2)
                try:
                    n2.xuat(d2)
                    kiem(f"chặn: {ten}", False)
                except diem_online.Chan as e:
                    kiem(f"chặn: {ten}", mong in " ".join(e.ds) and not (d2 / "xuat").exists(), e.ds)
                tam = n2.xuat(d2, tam=True)
                kiem(f"  --tam vẫn xuất khi {ten}", "_TAM" in tam["thuc_hanh"][0].name and (d2 / "xuat").exists())

        def them(*moi):
            def f(d):
                ra = [dict(e) for e in d]
                for k in moi:
                    e = dict(k)
                    e["n"] = ra[-1]["n"] + 1
                    ra.append(e)
                return ra
            return f
        a, e_ = ban["a"], ban["e"]
        thu_chan(them({"loai": "den_muon", "luc": T + 7000, "ma_hv": a, "pb": 9, "tra_loi": {}, "luc_uoc": T}), mong="bản đến muộn", ten="bản đến muộn phần 1")
        thu_chan(them({"loai": "den_muon2", "luc": T + 7000, "ma_hv": a, "pb": 9, "tra_loi": {"f1": "p1"}, "luc_uoc": T}), mong="bản đến muộn", ten="bản đến muộn phần 2")
        thu_chan(them({"loai": "den_muon_lt", "luc": T + 7000, "ma_hv": e_, "pb": 9, "tra_loi": {"k01": "p1"}, "luc_uoc": T}), mong="(lý thuyết)", ten="bản đến muộn lý thuyết")
        thu_chan(lambda d: [dict(x) for x in d if not (x["loai"] == "khoa_bai" and x["ma_hv"] == ban["f"])], mong="bài kéo dài", ten="bài kéo dài chưa khóa")
        thu_chan(lambda d: [dict(x) for x in d if x["loai"] != "khoa_dot" or x["dot"] != 7], mong="Đợt 7 chưa khóa", ten="đợt chưa khóa")
        thu_chan(lambda d: [dict(x) for x in d if x["loai"] != "ck_cham"][:], mong="câu kết luận chưa chấm", ten="câu kết luận chưa chấm lượt 1")

        def hong_khoa_cau(de2):
            p = de2 / "khoa_cau" / "CP4.json"
            k = json.loads(p.read_text(encoding="utf-8"))
            k["dap_an"].pop("f3")
            p.write_text(json.dumps(k), encoding="utf-8")
        thu_chan(sua_de=hong_khoa_cau, mong="không chấm được", ten="khóa phần 2 có lỗi")

        def hong_khoa_lt(de2):
            p = de2 / "khoa_lt" / "LT1.json"
            k = json.loads(p.read_text(encoding="utf-8"))
            k["dap_an"]["k01"] = ["p9"]
            p.write_text(json.dumps(k), encoding="utf-8")
        thu_chan(sua_de=hong_khoa_lt, mong="không chấm được", ten="khóa lý thuyết có lỗi")
        # dòng lệnh
        with redirect_stdout(io.StringIO()) as o:
            diem_online.main(["--de", str(de), "--du_lieu", str(dl)])
        kiem("diem_online.main: in bảng điểm và ghi CSV", "Đã ghi" in o.getvalue() and "6,70" in o.getvalue())
        ghi_log(Path(tmp) / "dl3", [dict(x, n=i) for i, x in enumerate([y for y in ds if y["loai"] != "khoa_dot" or y["dot"] != 7], 1)])   # đợt 7 chưa khóa
        try:
            with redirect_stdout(io.StringIO()) as o:
                diem_online.main(["--de", str(de), "--du_lieu", str(Path(tmp) / "dl3")])
            kiem("diem_online.main thoát mã 2 khi bị chặn", False)
        except SystemExit as ex:
            kiem("diem_online.main thoát mã 2 khi bị chặn và in lý do", ex.code == 2 and "CHẶN" in o.getvalue())
        # bản tạm: câu kết luận chưa chấm tính 0
        tam = diem_online.NguCanh(de, dl)
        ds_khong_ck = Path(tmp) / "dl2"
        ghi_log(ds_khong_ck, [x for x in ds if x["loai"] != "ck_cham"])
        n3 = diem_online.NguCanh(de, ds_khong_ck)
        r3 = n3.xuat(ds_khong_ck, tam=True)["thuc_hanh"][1].decode("utf-8-sig").split("\r\n")
        kiem("bản tạm: câu kết luận chưa chấm tính 0 (6,50 × 0,7 + 0,6 × 3 = 6,35)", f"{x1};6,35;;6,50;3" in r3, r3)
    return ds


# ---------------------------------------------------------------- E. phan_tich_p2
def kiem_phan_tich():
    print("E. phan_tich_p2")
    with tempfile.TemporaryDirectory() as tmp:
        de = Path(tmp) / "de"
        shutil.copytree(DE_GIA, de)
        dl = Path(tmp) / "dl"
        ghi_log(dl, [{"n": 1, "luc": T, "loai": "da_xu_ly_tam", "may": "01"}])
        nc = diem_online.NguCanh(de, dl)
        bo, cau, lt = nc.bo, nc.cau, nc.lt
        dap = {m: cau["khoa"][m]["dap_an"] for m in cau["cau"]}
        dap_lt = lt["khoa"]["LT1"]["dap_an"]
        sai = lambda m, cid: next(p[0] for p in next(c for c in cau["cau"][m]["cau"] if c["id"] == cid)["phuong_an"] if p[0] not in dap[m][cid])
        dot_cua = {d["so"]: d for d in bo.buoi["dot"]}
        tt = nc.tt
        ma_buoi = bo.buoi["ma_buoi"]
        vt5 = {}
        for so in range(1, 9):
            d = dot_cua[so]
            ts = sorted((t for t in bo.thi_sinh.values() if t["nhom"] == so), key=lambda t: t["may"])[:25]
            tt["dot"][str(so)] = {"tt": "da_khoa", "lt_bat": bool(d.get("lt"))}
            for i, t in enumerate(ts):
                m = d["cau"]
                tl = {}
                for k, c in enumerate(cau["cau"][m]["cau"]):
                    cid = c["id"]
                    if m == "CP1" and cid == "f1":
                        ty = 10 if so == 1 else 20      # câu f1 CP1: dễ hơn hẳn ở đợt chẵn
                    else:
                        ty = 12                         # các câu khác: 12/25 ở cả hai đợt
                    tl[cid] = dap[m][cid][0] if i < ty else sai(m, cid)
                if m == "CP2":                          # bỏ trống câu ở vị trí 5 mà thí sinh thấy
                    cuoi = phan2._xep(cau["cau"][m], t["ma_hv"], ma_buoi)[4][0]["id"]
                    tl.pop(cuoi)
                p0 = {}
                if d.get("lt"):
                    sai_k01 = next(p[0] for p in lt["lt"]["LT1"]["cau"][0]["phuong_an"] if p[0] not in dap_lt["k01"])
                    p0 = {"k01": dap_lt["k01"][0] if (so == 1 and i < 10) or (so == 2 and i < 20) else sai_k01}
                tt["bai"][t["ma_hv"]] = {"ma_hv": t["ma_hv"], "dot": so, "de": d["de"], "tt": "da_khoa", "tra_loi": {}, "ma_cham": None, "den_muon": [], "keo_dai": False,
                                         "han0": None, "han2": None, "p2": {"pb": 1, "tra_loi": tl, "den_muon": []}, "p0": {"pb": 1, "tra_loi": p0, "den_muon": []}}
        kq = phan_tich_p2.phan_tich_p2(nc)
        f1 = next(r for r in kq["theo_cau"] if r["bo"] == "CP1" and r["cau"] == "f1")
        kiem("theo câu: số người, tỉ lệ đúng khớp 0,1% (CP1 f1: 30/50 = 0,6)", f1["n"] == 50 and f1["ti_le_dung"] == 0.6, f1)
        kiem("theo câu: tỉ lệ chọn phương án theo chữ A–D của tệp (đáp án p2 = B 0,6; sai p1 = A 0,4)", "A=0.4" in f1["ti_le_chon"] and "B=0.6" in f1["ti_le_chon"] and f1["ti_le_bo_trong"] == 0, f1["ti_le_chon"])
        f2 = next(r for r in kq["theo_cau"] if r["bo"] == "CP1" and r["cau"] == "f2")
        kiem("theo câu: câu thường 24/50 = 0,48", f2["ti_le_dung"] == 0.48)
        kiem("lẻ – chẵn: báo đúng câu CP1 f1 chênh 0,4, không báo câu khác", any("CP1 câu f1" in c for c in kq["canh_bao"]) and not any("CP1 câu f2" in c for c in kq["canh_bao"]), kq["canh_bao"])
        kiem("lẻ – chẵn: hiệu trung bình CP1 chẵn − lẻ = 0,4 (không quá 1, không báo)", any(r["bo"] == "CP1" and r["cau"] == "(trung bình)" and abs(r["hieu"] - 0.4) < 1e-9 for r in kq["le_chan"]) and not any("hiệu trung bình" in c for c in kq["canh_bao"]))
        kiem("theo vị trí: 5 hàng; vị trí 5 bỏ trống 50/200 = 0,25 và có cảnh báo; vị trí 1–4 bằng 0", [r["ti_le_bo_trong"] for r in kq["theo_vi_tri"]] == [0, 0, 0, 0, 0.25] and any("vị trí 5" in c for c in kq["canh_bao"]), kq["theo_vi_tri"])
        lt1 = next(r for r in kq["ly_thuyet_theo_cau"] if r["cau"] == "k01")
        kiem("lý thuyết theo câu: k01 đúng 30/50 = 0,6", lt1["n"] == 50 and lt1["ti_le_dung"] == 0.6, lt1)
        kiem("theo đợt: 8 đợt × 25 bài", len(kq["theo_dot"]) == 8 and all(r["n"] == 25 for r in kq["theo_dot"]))
        md = phan_tich_p2.ra_md(kq)
        kiem("ra_md có ghi chú cố định và không có họ tên", "không tách được với lộ đề" in md and "Thí sinh giả" not in md)
        x = phan_tich_p2.ghi_xuat(kq, dl)
        kiem("ghi_xuat: md và CSV từng bảng", (x / "phan_tich_p2.md").is_file() and (x / "phan_tich_p2_theo_cau.csv").is_file())


# ---------------------------------------------------------------- F. may_chu_laptop
def goi_http(cong, ph, phuong_thuc="GET", than=None):
    r = urllib.request.Request(f"http://127.0.0.1:{cong}{ph}", data=None if than is None else json.dumps(than).encode("utf-8"), method=phuong_thuc,
                               headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=10) as f:
            return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def kiem_laptop(nk, ban):
    print("F. may_chu_laptop (nguồn giả)")
    ds = nk.ds
    with tempfile.TemporaryDirectory() as tmp:
        de = tao_de_nho(tmp)
        ch = may_chu.doc_cau_hinh(str(Path(tmp) / "cau_hinh.json"))
        nguon_ds = {"ds": ds[:nk.moc["sau_khoa_1"]]}
        goi_n = {"n": 0}

        def nguon(tu):
            goi_n["n"] += 1
            return {"dong": [e for e in nguon_ds["ds"] if e["n"] > tu][:2000], "tong": nguon_ds["ds"][-1]["n"]}
        dl, onl = Path(tmp) / "dl", Path(tmp) / "onl"
        app = may_chu_laptop.AppLaptop(de, dl, ch, nguon=nguon, thu_muc_online=onl)
        n1 = app.keo_mot_lan()
        dong = [json.loads(x) for x in (dl / "nhat_ky.jsonl").read_text(encoding="utf-8").splitlines()]
        kiem("kéo lần đầu: chèn đủ sự kiện, n laptop 1…N, n_mang giữ n của mạng", n1 == len(nguon_ds["ds"]) and [x["n"] for x in dong] == list(range(1, n1 + 1)) and [x["n_mang"] for x in dong] == list(range(1, n1 + 1)))
        kiem("trạng thái laptop khớp ap_dung + ap_dung2, bài kéo dài còn dang_lam", app.tt["bai"][ban["f"]]["tt"] == "dang_lam" and app.tt["bai"][ban["f"]]["keo_dai"] and app.tt["n_mang"] == n1)
        kiem("ghi cả bản sao nhat_ky_online.jsonl, n giữ nguyên", len((onl / "nhat_ky_online.jsonl").read_text(encoding="utf-8").splitlines()) == n1)
        # sự kiện chấm của laptop ghi xen vào
        e_ck = app.ghi("ck_cham", ma_cham="m000", luot=1, diem=0.5, ten="x")
        kiem("sự kiện chấm của laptop vào cùng nhật ký, n nối tiếp, không có n_mang", e_ck["n"] == n1 + 1 and "n_mang" not in e_ck)
        nguon_ds["ds"] = ds[:nk.moc["truoc_khoa_bai"]]
        n2 = app.keo_mot_lan()
        dong = [json.loads(x) for x in (dl / "nhat_ky.jsonl").read_text(encoding="utf-8").splitlines()]
        kiem("kéo tiếp: n laptop nối sau ck_cham, n_mang tiếp tục từ n mạng", n2 == nk.moc["truoc_khoa_bai"] - n1 and [x["n"] for x in dong] == list(range(1, len(dong) + 1)) and dong[-1]["n_mang"] == nk.moc["truoc_khoa_bai"])
        kiem("n_mang không có lỗ, không trùng", [x["n_mang"] for x in dong if "n_mang" in x] == list(range(1, nk.moc["truoc_khoa_bai"] + 1)))
        dai = app.dai_keo()
        kiem("dải: 'Đã kéo về lúc …, tới sự kiện số N'; không vàng", dai["chu"].startswith("Đã kéo về lúc") and f"số {nk.moc['truoc_khoa_bai']}" in dai["chu"] and not dai["vang"], dai)
        kiem("ql_tt có dải trong canh_bao và khối keo_ve", app.ql_tt()["canh_bao"][0].startswith("Đã kéo về lúc") and app.ql_tt()["keo_ve"]["n_mang"] == nk.moc["truoc_khoa_bai"])
        luc_dong = app.keo_luc
        app.dong = luc_dong + 200
        kiem("quá 3 phút không kéo thì dải vàng", app.dai_keo()["vang"] and "QUÁ 3 PHÚT" in app.dai_keo()["chu"])
        app.dong = None
        # tick không ghi gì
        n_truoc = app.tt["n"]
        app.dong = T + 99999
        app.tick()
        kiem("tick của laptop không ghi gì (bài mở lại quá hạn không bị tự khóa)", app.tt["n"] == n_truoc and app.tt["bai"][ban["g"]]["tt"] == "dang_lam")
        # sửa phim
        s = lenh_p4._san_sang(app, "TH1")
        kiem("sửa phim: còn bài kéo dài/mở lại của đề thì chưa mở", not s["san_sang"] and ("kéo dài" in (s["ly_do"] or "") or "mở lại" in (s["ly_do"] or "")), s)
        # bật lại, không kéo trùng
        app2 = may_chu_laptop.AppLaptop(de, dl, ch, nguon=nguon, thu_muc_online=onl)
        kiem("bật lại: dựng lại từ nhật ký, n_mang nhớ được", app2.tt["n_mang"] == nk.moc["truoc_khoa_bai"] and app2.tt["n"] == n_truoc)
        so_dong = len((dl / "nhat_ky.jsonl").read_text(encoding="utf-8").splitlines())
        kiem("bật lại: kéo lần đầu không chèn trùng", app2.keo_mot_lan() == 0 and len((dl / "nhat_ky.jsonl").read_text(encoding="utf-8").splitlines()) == so_dong)
        nguon_ds["ds"] = ds
        moi = len(ds) - nk.moc["truoc_khoa_bai"]
        kiem(f"có thêm {moi} sự kiện thì kéo đúng chừng đó", app2.keo_mot_lan() == moi and app2.tt["bai"][ban["f"]]["tt"] == "da_khoa")
        s = lenh_p4._san_sang(app2, "TH1")
        kiem("sửa phim: hết bài kéo dài thì sẵn sàng", s["san_sang"], s)
        # lỗi mạng: không chèn, báo lỗi
        def hong(tu):
            raise OSError("mất mạng giả")
        app2.nguon = hong
        kiem("nguồn lỗi: không chèn gì, ghi lỗi để dải báo", app2.keo_mot_lan() == 0 and "mất mạng giả" in (app2.keo_loi or ""))
        # HTTP: chặn lệnh đổi trạng thái
        may_chu_laptop.XuLyLaptop.app = app2
        srv = may_chu.MayChu(("127.0.0.1", 0), may_chu_laptop.XuLyLaptop)
        cong = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            cac = [("POST /api/ts/vao", goi_http(cong, "/api/ts/vao", "POST", {"may": "01"})),
                   ("POST /api/ts/luu", goi_http(cong, "/api/ts/luu", "POST", {})),
                   ("GET /api/ts/tt", goi_http(cong, "/api/ts/tt?token=x")),
                   ("POST /api/gt", goi_http(cong, "/api/gt", "POST", {"token": "x", "lenh": "mo_vao"})),
                   ("POST /api/ql mo_lai_bai", goi_http(cong, "/api/ql", "POST", {"token": "x", "lenh": "mo_lai_bai"})),
                   ("POST /api/ql duyet_den_muon", goi_http(cong, "/api/ql", "POST", {"token": "x", "lenh": "duyet_den_muon"})),
                   ("POST /api/ql nap_tep_bai", goi_http(cong, "/api/ql", "POST", {"token": "x", "lenh": "nap_tep_bai"})),
                   ("POST /api/ql xoa_bai_thu", goi_http(cong, "/api/ql", "POST", {"token": "x", "lenh": "xoa_bai_thu"}))]
            kiem("lệnh đổi trạng thái thi trả 403 'Làm việc này trên app thi trên mạng'", all(k == 403 and nd.get("loi") == may_chu_laptop.CHAN for _, (k, nd) in cac), [(t, k) for t, (k, _) in cac])
            ma, tk = goi_http(cong, "/api/vao", "POST", {"vai": "quan_ly", "pin": ch["pin_quan_ly"], "ten": "kiem"})
            kiem("quản lý vào được (laptop)", ma == 200 and tk.get("token"), (ma, tk))
            ma, nd = goi_http(cong, f"/api/ql/tt?token={tk['token']}")
            kiem("GET /api/ql/tt trả dải 'Đã kéo về' (đường quản lý còn chạy)", ma == 200 and nd["canh_bao"][0].startswith(("Đã kéo", "Chưa kéo")), (ma, str(nd)[:120]))
            ma, nd = goi_http(cong, "/api/ql", "POST", {"token": tk["token"], "lenh": "sao_luu"})
            kiem("lệnh quản lý không đổi trạng thái thi (sao_luu) vẫn chạy", ma == 200 and nd.get("ok"), (ma, nd))
            ma, nd = goi_http(cong, f"/api/ql/diem?token={tk['token']}")
            kiem("bảng điểm của máy chủ cũ vẫn chạy trên trạng thái đã kéo về", ma == 200 and len(nd["dong"]) > 0, (ma, str(nd)[:100]))
        finally:
            srv.shutdown()
            srv.server_close()
            for x in (app, app2):
                if x.nk.f:
                    x.nk.f.close()


# ---------------------------------------------------------------- G. thu_tai với máy chủ giả (chỉ chạy mã, không phải thử tải thật)
def kiem_thu_tai():
    print("G. thu_tai (chạy thử logic với DuAn giả; KHÔNG gọi mạng, KHÔNG phải thử tải thật)")
    dem = {}

    class DuAnGia:
        def rpc(self, ten, d=None, khoa="cong_khai", **kw):
            dem[ten] = dem.get(ten, 0) + 1
            if ten == "nv_vao":
                return 200, {}, {"token": "gt"}
            if ten == "gt_tt":
                return 200, {}, {"dots": [{"so": 1, "ma_vao": "123456"}]}
            if ten == "ts_vao":
                return 200, {}, {"token": "tam"}
            if ten == "ts_xac_nhan":
                return 200, {}, {"token": "tk", "trang_thai": "da_vao"}
            if ten == "ts_goi":
                return 200, {}, {"de": {}, "de2": {"cau": [{"id": "f1", "phuong_an": [["p1", "a"]]}]}, "phim": ["", "f1"]}
            return 200, {}, {"ok": True}

        def rest(self, duong, khoa, phuong_thuc, than, dau, tho=False):
            dem["ts_phim_http"] = dem.get("ts_phim_http", 0) + 1
            return 200, {}, b"\x00"
    ts = [{"ma_hv": f"HV{i:03d}", "may": f"{i:02d}"} for i in range(1, 7)]
    with redirect_stdout(io.StringIO()) as o:
        ok = thu_tai.chay(DuAnGia(), ts, 6, 2, cfg={"luu_moi": 0.5, "hoi_moi": 0.3})
    kiem("6 máy giả chạy 2 giây: không lỗi, báo cáo ĐẠT, mỗi máy vào, tải 2 mục, báo sẵn sàng", ok and dem["ts_vao"] == 6 and dem["ts_phim_http"] == 12 and dem["ts_san_sang"] == 6 and dem["ts_luu"] >= 6 and dem["ts_tt"] >= 6, dem)
    kiem("báo cáo có số đo từng thao tác", "ts_tt ·" in o.getvalue() and "Chậm nhất" in o.getvalue())
    kiem("thu_tai.py chỉ nhận dự án thử", "choices=(\"thu\",)" in Path(thu_tai.__file__).read_text(encoding="utf-8"))


def main():
    if not (DE_GIA / "cau").is_dir():
        sys.exit("Thiếu de_gia: chạy tao_de_gia_p2.py trước")
    bo = nap_de.Bo(DE_GIA)
    nk, ban = kich_ban(bo)
    for ten, f in (("A", lambda: kiem_ap_dung2(bo, nk, ban)), ("B", lambda: kiem_keo_ve(nk)), ("C", kiem_dong_bo), ("D", lambda: kiem_diem(nk, ban)),
                   ("E", kiem_phan_tich), ("F", lambda: kiem_laptop(nk, ban)), ("G", kiem_thu_tai)):
        try:
            f()
        except Exception as e:
            import traceback
            traceback.print_exc()
            kiem(f"nhóm {ten} chạy hết không ném lỗi", False, repr(e))
    print(f"\nđạt {sum(KQ)}/{len(KQ)}")
    sys.exit(0 if all(KQ) else 1)


if __name__ == "__main__":
    main()
