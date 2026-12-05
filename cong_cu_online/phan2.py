# -*- coding: utf-8 -*-
"""Phần 2 (5 câu có phim) của app thi XQ2627 trên mạng: đảo, nạp và kiểm bộ câu, kiểm bài, chấm, điểm.
Theo ĐT3 (APP_THI/DAC_TA_KY_THUAT_APP_THI_v0.3.md) mục 2, 6, 7. Dùng lại nap_de, cham của APP_THI (không chép lại, không sửa)."""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # không để __pycache__ trong APP_THI
APP_THI = Path(__file__).resolve().parents[3] / "APP_THI"
if str(APP_THI) not in sys.path:
    sys.path.insert(0, str(APP_THI))

import cham  # noqa: E402
import nap_de  # noqa: E402
import trang_thai as _tts  # noqa: E402

ID = re.compile(r"^[a-z0-9_]{1,12}$")
HE_SO_MAC_DINH = {"he_so_4_tang": 0.7, "moi_cau_phim": 0.6}


def dao(hat, n):
    a = list(range(n))
    for i in range(n - 1, 0, -1):
        h = hashlib.sha256(f"{hat}#{i}".encode("utf-8")).digest()
        j = int.from_bytes(h[:8], "big") % (i + 1)
        a[i], a[j] = a[j], a[i]
    return a


def _xep(bo, ma_hv, ma_buoi):
    """[(câu, phương án đã đảo)] theo thứ tự thí sinh sẽ thấy; hạt giống dùng chung cho phim và lý thuyết."""
    thu_tu = dao(f"{ma_buoi}|{bo['ma_bo']}|{ma_hv}|cau", len(bo["cau"]))
    return [(bo["cau"][i], bo["cau"][i]["phuong_an"] if bo["cau"][i].get("giu_thu_tu") else
             [bo["cau"][i]["phuong_an"][j] for j in dao(f"{ma_buoi}|{bo['ma_bo']}|{ma_hv}|{bo['cau'][i]['id']}", len(bo["cau"][i]["phuong_an"]))])
            for i in thu_tu]


def cau_cho_may_thi(bo, ma_hv, ma_buoi):
    return {"cau": [{"id": c["id"], "cau_dan": c["cau_dan"], "rong": c["phim"]["rong"], "cao": c["phim"]["cao"],
                     "phuong_an": [list(p) for p in pa]} for c, pa in _xep(bo, ma_hv, ma_buoi)]}


def lt_cho_may_thi(bo, ma_hv, ma_buoi):
    """Như cau_cho_may_thi nhưng không có phim (bộ lý thuyết 20 câu)."""
    return {"cau": [{"id": c["id"], "cau_dan": c["cau_dan"], "phuong_an": [list(p) for p in pa]}
                    for c, pa in _xep(bo, ma_hv, ma_buoi)]}


# ---------------------------------------------------------------- nạp và kiểm (ĐT3 2.1–2.4)
def _kiem_cau_chung(c, k, ids, loi):
    """id, cau_dan, phuong_an của một câu (dùng cho cả câu phim và câu lý thuyết); trả tên trường tg."""
    cid = c.get("id")
    tg = f"cau[{k}]" if not isinstance(cid, str) else f"cau.{cid}"
    if not isinstance(cid, str) or not ID.match(cid):
        loi(tg + ".id", "sai luật ^[a-z0-9_]{1,12}$")
    elif ids.count(cid) > 1:
        loi(tg + ".id", "trùng trong bộ")
    if not isinstance(c.get("cau_dan"), str) or not c["cau_dan"].strip():
        loi(tg + ".cau_dan", "rỗng")
    pa = c.get("phuong_an")
    if not isinstance(pa, list) or not 2 <= len(pa) <= 6:
        loi(tg + ".phuong_an", "phải có 2–6 phương án")
    else:
        pid = []
        for p in pa:
            if not (isinstance(p, list) and len(p) == 2 and isinstance(p[0], str) and isinstance(p[1], str)):
                loi(tg + ".phuong_an", "mỗi phương án phải là [id, chữ]"); continue
            if not ID.match(p[0]):
                loi(tg + ".phuong_an", f"id '{p[0]}' sai luật")
            pid.append(p[0])
        for x in set(pid):
            if pid.count(x) > 1:
                loi(tg + ".phuong_an", f"id '{x}' trùng trong câu")
    return tg


def _kiem_cau(bo, ten, t, loi):
    """loi(truong, ly_do) cho tệp cau/<ten>.json."""
    if not isinstance(bo, dict):
        loi("-", "phải là một đối tượng JSON {…}"); return
    if bo.get("ma_bo") != ten:
        loi("ma_bo", f"phải trùng tên tệp ({ten})")
    cs = bo.get("cau")
    if not isinstance(cs, list) or len(cs) != 5:
        loi("cau", f"phải có đúng 5 câu (đang có {len(cs) if isinstance(cs, list) else 'không phải danh sách'})")
        if not isinstance(cs, list):
            return
    ids = [c.get("id") if isinstance(c, dict) else None for c in cs]
    for k, c in enumerate(cs):
        if not isinstance(c, dict):
            loi(f"cau[{k}]", "phải là một đối tượng"); continue
        tg = _kiem_cau_chung(c, k, ids, loi)
        ph = c.get("phim")
        tep = ph.get("tep") if isinstance(ph, dict) else None
        if not isinstance(tep, str) or not tep or tep != Path(tep).name:
            loi(tg + ".phim.tep", "thiếu hoặc không phải tên tệp"); continue
        f = t / "phim" / tep
        if not f.is_file():
            loi(tg + ".phim.tep", f"thiếu tệp phim/{tep}"); continue
        kt = nap_de.kich_thuoc_anh(f)
        if kt is None:
            loi(tg + ".phim.tep", f"không đọc được kích thước của {tep}")
        elif (ph.get("rong"), ph.get("cao")) != tuple(kt):
            loi(tg + ".phim", f"rong × cao khai {ph.get('rong')} × {ph.get('cao')}, ảnh thật {kt[0]} × {kt[1]}")


def _kiem_khoa(kh, ten, bo, loi):
    if not isinstance(kh, dict):
        loi("-", "phải là một đối tượng JSON {…}"); return
    if kh.get("ma_bo") != ten:
        loi("ma_bo", f"phải trùng tên tệp ({ten})")
    da = kh.get("dap_an")
    if not isinstance(da, dict):
        loi("dap_an", "thiếu hoặc không phải đối tượng"); return
    if not isinstance(kh.get("phien_ban"), int) or isinstance(kh.get("phien_ban"), bool):
        loi("phien_ban", "phải là số nguyên")
    cs = {c["id"]: c for c in (bo or {}).get("cau", []) if isinstance(c, dict) and isinstance(c.get("id"), str)}
    if bo is not None:
        for cid in cs:
            if cid not in da:
                loi(f"dap_an.{cid}", "thiếu câu")
        for cid in da:
            if cid not in cs:
                loi(f"dap_an.{cid}", "câu không có trong bộ")
    for cid, ds in da.items():
        if not isinstance(ds, list) or not ds:
            loi(f"dap_an.{cid}", "phải là danh sách không rỗng"); continue
        if cid in cs and isinstance(cs[cid].get("phuong_an"), list):
            co = {p[0] for p in cs[cid]["phuong_an"] if isinstance(p, list) and p}
            for x in ds:
                if x not in co:
                    loi(f"dap_an.{cid}", f"phương án '{x}' không có trong câu")


def nap_bo_cau(thu_muc_de):
    """Đọc cau/, khoa_cau/, buoi.json. Không ném lỗi: mọi lỗi vào loi = [{tep, truong, ly_do}].
    loi_chung chặn mọi đợt; loi_bo[ma_bo] chặn đợt dùng bộ đó."""
    t = Path(thu_muc_de)
    r = {"cau": {}, "khoa": {}, "buoi": {}, "diem": None, "diem_mac_dinh": False,
         "loi": [], "loi_chung": [], "loi_bo": {}, "sha_cau": {}, "sha_khoa": {}}

    def them(ds, tep, truong, ly_do):
        x = {"tep": tep, "truong": truong, "ly_do": ly_do}
        r["loi"].append(x)
        ds.append(x)

    def doc(p):
        try:
            return nap_de.doc_json(p)
        except (OSError, ValueError) as e:
            raise ValueError(f"không đọc được: {e}")

    ten_cau = {p.stem for p in (t / "cau").glob("*.json")} if (t / "cau").is_dir() else set()
    ten_khoa = {p.stem for p in (t / "khoa_cau").glob("*.json")} if (t / "khoa_cau").is_dir() else set()
    for ten in sorted(ten_cau | ten_khoa):
        ds = r["loi_bo"].setdefault(ten, [])
        if not nap_de.MA_DE.match(ten):
            them(ds, f"cau/{ten}.json", "tên tệp", "sai luật ^[A-Z0-9]{2,8}$")
        bo = None
        if ten in ten_cau:
            p = t / "cau" / f"{ten}.json"
            r["sha_cau"][ten] = nap_de.sha(p)
            try:
                bo = doc(p)
                _kiem_cau(bo, ten, t, lambda tr, ly, ds=ds, ten=ten: them(ds, f"cau/{ten}.json", tr, ly))
                if isinstance(bo, dict):
                    r["cau"][ten] = bo
            except ValueError as e:
                them(ds, f"cau/{ten}.json", "-", str(e)); bo = None
        else:
            them(ds, f"cau/{ten}.json", "-", "thiếu tệp (chỉ có khoa_cau)")
        if ten in ten_khoa:
            p = t / "khoa_cau" / f"{ten}.json"
            r["sha_khoa"][ten] = nap_de.sha(p)
            try:
                kh = doc(p)
                _kiem_khoa(kh, ten, bo if isinstance(bo, dict) else None,
                           lambda tr, ly, ds=ds, ten=ten: them(ds, f"khoa_cau/{ten}.json", tr, ly))
                if isinstance(kh, dict):
                    r["khoa"][ten] = kh
            except ValueError as e:
                them(ds, f"khoa_cau/{ten}.json", "-", str(e))
        else:
            them(ds, f"khoa_cau/{ten}.json", "-", "thiếu tệp")

    # buoi.json: khối cau của đợt, giay_phan_2, diem
    try:
        b = doc(t / "buoi.json")
        if not isinstance(b, dict):
            raise ValueError("phải là một đối tượng JSON {…}")
        r["buoi"] = b
        dots = [d for d in b.get("dot", []) if isinstance(d, dict)]
        for d in dots:
            if d.get("cau") is not None:
                if d["cau"] not in r["cau"]:
                    them(r["loi_bo"].setdefault(d["cau"], []), "buoi.json", f"dot {d.get('so')}.cau", f"trỏ tới bộ '{d['cau']}' không có tệp cau/")
                if not isinstance(b.get("giay_phan_2"), int) or isinstance(b.get("giay_phan_2"), bool) or b["giay_phan_2"] <= 0:
                    them(r["loi_bo"].setdefault(d["cau"], []), "buoi.json", "giay_phan_2", f"đợt {d.get('so')} có cau mà thiếu giay_phan_2")
        dm = b.get("diem")
        if not isinstance(dm, dict) or "he_so_4_tang" not in dm or "moi_cau_phim" not in dm:
            them(r["loi_chung"], "buoi.json", "diem", "thiếu khối diem {he_so_4_tang, moi_cau_phim}")
            r["diem_mac_dinh"] = True
        else:
            try:
                if cham.F(dm["he_so_4_tang"]) * 10 + cham.F(dm["moi_cau_phim"]) * 5 != 10:
                    them(r["loi_chung"], "buoi.json", "diem", "lệch công thức: he_so_4_tang × 10 + moi_cau_phim × 5 phải bằng 10")
                else:
                    r["diem"] = dm
            except ValueError as e:
                them(r["loi_chung"], "buoi.json", "diem", f"không phải số: {e}")
    except ValueError as e:
        them(r["loi_chung"], "buoi.json", "-", str(e))
    if r["diem"] is None:
        r["diem"] = dict(HE_SO_MAC_DINH)
    return r


# ---------------------------------------------------------------- kiểm bài, chấm (ĐT3 7)
def kiem_tra_loi2(tra_loi2, bo):
    """{id câu: id phương án}; rỗng hay None là bỏ trống. Sai id: ValueError (tiếng Việt). Trả bản làm sạch."""
    if not isinstance(tra_loi2, dict):
        raise ValueError("bài làm phần 2 phải là một bảng {câu: phương án}")
    cs = {c["id"]: {p[0] for p in c["phuong_an"]} for c in bo["cau"]}
    ra = {}
    for k, v in tra_loi2.items():
        if k not in cs:
            raise ValueError(f"câu '{k}' không có trong bộ câu")
        if v is None or v == "":
            continue
        if not isinstance(v, str) or v not in cs[k]:
            raise ValueError(f"phương án {v!r} không có trong câu '{k}'")
        ra[k] = v
    return ra


def cham2(tra_loi2, bo, khoa_cau):
    dung = [c["id"] for c in bo["cau"] if tra_loi2.get(c["id"]) in khoa_cau["dap_an"][c["id"]]]
    trong = [c["id"] for c in bo["cau"] if not tra_loi2.get(c["id"])]
    return {"so_dung": len(dung), "dung": dung, "trong": trong, "chon": tra_loi2}  # bỏ trống tính sai, không trừ điểm


def diem_th(tong_4_tang, so_dung, diem):
    """Điểm thực hành đọc phim (Fraction); None khi chưa có điểm 4 tầng."""
    if tong_4_tang is None:
        return None
    d = diem or HE_SO_MAC_DINH
    return cham.F(d["he_so_4_tang"]) * cham.F(tong_4_tang) + cham.F(d["moi_cau_phim"]) * so_dung


# ---------------------------------------------------------------- bộ lý thuyết 20 câu (không phim)
SO_CAU_LT = 20


def _kiem_lt(bo, ten, loi):
    if not isinstance(bo, dict):
        loi("-", "phải là một đối tượng JSON {…}"); return
    if bo.get("ma_bo") != ten:
        loi("ma_bo", f"phải trùng tên tệp ({ten})")
    cs = bo.get("cau")
    if not isinstance(cs, list) or len(cs) != SO_CAU_LT:
        loi("cau", f"phải có đúng {SO_CAU_LT} câu (đang có {len(cs) if isinstance(cs, list) else 'không phải danh sách'})")
        if not isinstance(cs, list):
            return
    ids = [c.get("id") if isinstance(c, dict) else None for c in cs]
    for k, c in enumerate(cs):
        if not isinstance(c, dict):
            loi(f"cau[{k}]", "phải là một đối tượng"); continue
        tg = _kiem_cau_chung(c, k, ids, loi)
        if "giu_thu_tu" in c and not isinstance(c["giu_thu_tu"], bool):
            loi(tg + ".giu_thu_tu", "phải là true hoặc false")


def nap_bo_lt(thu_muc_de):
    """Đọc lt/, khoa_lt/ và khối lt của đợt trong buoi.json. Không ném lỗi; cùng dạng kết quả với nap_bo_cau:
    {"lt", "khoa", "buoi", "diem_lt", "loi", "loi_chung", "loi_bo", "sha_lt", "sha_khoa"}."""
    t = Path(thu_muc_de)
    r = {"lt": {}, "khoa": {}, "buoi": {}, "diem_lt": None, "loi": [], "loi_chung": [], "loi_bo": {}, "sha_lt": {}, "sha_khoa": {}}

    def them(ds, tep, truong, ly_do):
        x = {"tep": tep, "truong": truong, "ly_do": ly_do}
        r["loi"].append(x)
        ds.append(x)

    def ten_tep(thu):
        return {p.stem for p in (t / thu).glob("*.json")} if (t / thu).is_dir() else set()

    ten_lt, ten_khoa = ten_tep("lt"), ten_tep("khoa_lt")
    for ten in sorted(ten_lt | ten_khoa):
        ds = r["loi_bo"].setdefault(ten, [])
        if not nap_de.MA_DE.match(ten):
            them(ds, f"lt/{ten}.json", "tên tệp", "sai luật ^[A-Z0-9]{2,8}$")
        bo = None
        for thu, co, ra, sha in (("lt", ten in ten_lt, r["lt"], r["sha_lt"]), ("khoa_lt", ten in ten_khoa, r["khoa"], r["sha_khoa"])):
            tep = f"{thu}/{ten}.json"
            if not co:
                them(ds, tep, "-", "thiếu tệp"); continue
            p = t / thu / f"{ten}.json"
            sha[ten] = nap_de.sha(p)
            try:
                x = nap_de.doc_json(p)
            except (OSError, ValueError) as e:
                them(ds, tep, "-", f"không đọc được: {e}"); continue
            lg = lambda tr, ly, tep=tep, ds=ds: them(ds, tep, tr, ly)
            if thu == "lt":
                _kiem_lt(x, ten, lg); bo = x if isinstance(x, dict) else None
            else:
                _kiem_khoa(x, ten, bo, lg)
            if isinstance(x, dict):
                ra[ten] = x

    try:
        b = nap_de.doc_json(t / "buoi.json")
        if not isinstance(b, dict):
            raise ValueError("phải là một đối tượng JSON {…}")
        r["buoi"] = b
        dung = [d for d in b.get("dot", []) if isinstance(d, dict) and d.get("lt") is not None]
        for d in dung:
            if d["lt"] not in r["lt"]:
                them(r["loi_bo"].setdefault(d["lt"], []), "buoi.json", f"dot {d.get('so')}.lt", f"trỏ tới bộ '{d['lt']}' không có tệp lt/")
        if dung:
            try:
                dm = b.get("diem_lt")
                if not isinstance(dm, dict) or "moi_cau" not in dm:
                    them(r["loi_chung"], "buoi.json", "diem_lt", "thiếu khối diem_lt {moi_cau}")
                elif cham.F(dm["moi_cau"]) * SO_CAU_LT != 10:
                    them(r["loi_chung"], "buoi.json", "diem_lt", f"lệch công thức: moi_cau × {SO_CAU_LT} phải bằng 10")
                else:
                    r["diem_lt"] = dm
            except ValueError as e:
                them(r["loi_chung"], "buoi.json", "diem_lt", f"không phải số: {e}")
    except (OSError, ValueError) as e:
        them(r["loi_chung"], "buoi.json", "-", f"không đọc được: {e}")
    return r


def cham_lt(tra_loi, bo, khoa):
    """Số câu lý thuyết đúng; bỏ trống tính sai. tra_loi đã qua kiem_tra_loi2 (dùng chung: cùng dạng {câu: phương án})."""
    return sum(1 for c in bo["cau"] if tra_loi.get(c["id"]) in khoa["dap_an"][c["id"]])


def diem_lt(so_dung, diem):
    """Điểm lý thuyết (Fraction) = moi_cau × số câu đúng."""
    return cham.F(diem["moi_cau"]) * so_dung


# ---------------------------------------------------------------- trạng thái đầy đủ (O0 8.2, 8.3, 15.3, 15.4)
# Dựng trên trạng thái do trang_thai.ap_dung cũ đã áp; thêm cho từng bài han0, han2, p0 (lý thuyết), p2, keo_dai;
# cho từng đợt han0, han2, lt_bat; sửa chỗ lệch ở 8.3 (bài kéo dài bị khóa sớm); bản 0.4 (17.1): thứ tự 0 → 2 → 1, han là mốc cuối,
# gia_han và gia_han_dot theo luật mới; vẫn đọc được nhật ký cũ có gia_han2, chi_han2, ca_han0.
_AP_CU = getattr(_tts.ap_dung, "_cu", _tts.ap_dung)  # bản gốc, kể cả khi may_chu_laptop đã thay ap_dung bằng ap_dung_day_du
_PHAN = {"luu2": ("luu", "p2"), "nap_tep_bai2": ("luu", "p2"), "den_muon2": ("den_muon", "p2"), "duyet_den_muon2": ("duyet", "p2"),
         "luu_lt": ("luu", "p0"), "nap_tep_bai_lt": ("luu", "p0"), "den_muon_lt": ("den_muon", "p0"), "duyet_den_muon_lt": ("duyet", "p0")}


def _khoi():
    return {"pb": 0, "tra_loi": {}, "nhan_luc": None, "luc_uoc": None, "nhan_cuoi": None, "den_muon": [], "muon": False}


def _dm(b):
    b.setdefault("han0", None)
    b.setdefault("han2", None)   # None: chưa Bắt đầu, hoặc dữ liệu cũ (đọc là han)
    b.setdefault("keo_dai", False)
    for k in ("p0", "p2"):
        b.setdefault(k, _khoi())


def _dot(tt, so):
    d = _tts.dot_cua(tt, so)
    d.setdefault("lt_bat", False)
    d.setdefault("han0", None)
    d.setdefault("han2", None)
    return d


def _dich(x, luc, them):
    """Gia hạn 17.1 cho một bài hay một đợt, sau khi ap_dung cũ đã dời han (mốc cuối, luôn dời): han0 và han2 chỉ dời khi lúc luc chưa tới.
    Đang ở ân hạn hay sau mốc cuối thì chỉ han dời."""
    if x["han2"] is None:   # dữ liệu cũ không có han2: han2 = han
        x["han2"] = x["han"]
    elif luc < x["han2"]:
        x["han2"] += them
    if x["han0"] is not None and luc < x["han0"]:
        x["han0"] += them


def _luu_khoi(k, e):
    k["pb"], k["tra_loi"], k["nhan_luc"], k["luc_uoc"] = e["pb"], e["tra_loi"], e["luc"], e.get("luc_uoc")
    if e.get("cuoi"):
        k["nhan_cuoi"] = e["luc"]
    for x in k["den_muon"]:   # bản đến muộn không mới hơn bản vừa nhận thì không còn gì để duyệt (P6 A3), áp riêng từng phần
        if x["duyet"] is None and x["pb"] <= e["pb"]:
            x["duyet"] = False


def ap_dung2(tt, e):
    """Áp thêm một sự kiện, SAU khi trang_thai.ap_dung cũ đã áp cùng sự kiện đó. Tất định, không đọc giờ."""
    k = e["loai"]
    for b in tt["bai"].values():
        _dm(b)
    if "n_mang" in e:
        tt["n_mang"] = e["n_mang"]
    if k in _PHAN:
        hanh, ph = _PHAN[k]
        kh = tt["bai"][e["ma_hv"]][ph]
        if hanh == "luu":
            _luu_khoi(kh, e)
        elif hanh == "den_muon":
            kh["den_muon"].append({"pb": e["pb"], "tra_loi": e["tra_loi"], "luc": e["luc"], "luc_uoc": e.get("luc_uoc"), "mat_tu": e.get("mat_tu"), "duyet": None})
        else:
            for x in kh["den_muon"]:
                if x["pb"] == e["pb"] and x["duyet"] is None:
                    x["duyet"] = bool(e["dong_y"]) and x["pb"] > kh["pb"]   # không bao giờ lùi về bản cũ hơn
                    if x["duyet"]:
                        kh.update(pb=x["pb"], tra_loi=x["tra_loi"], nhan_luc=x["luc"], muon=True)
                        for y in kh["den_muon"]:
                            if y["duyet"] is None and y["pb"] < x["pb"]:
                                y["duyet"] = False
    elif k == "mo_vao":
        d = _dot(tt, e["dot"])
        for t in ("sha_cau", "sha_khoa_cau", "sha_lt", "sha_khoa_lt"):
            d[t] = e.get(t)
    elif k == "dat_lt":
        _dot(tt, e["dot"])["lt_bat"] = bool(e["bat"])
    elif k == "bat_dau":
        d = _dot(tt, e["dot"])
        d["han0"], d["han2"] = e.get("han0"), e.get("han2", e["han"])
        for b in tt["bai"].values():   # bài vừa chuyển da_vao -> dang_lam: chưa có han2
            if b["dot"] == e["dot"] and b["tt"] == "dang_lam" and b["han2"] is None:
                b["han0"], b["han2"] = d["han0"], d["han2"]
    elif k == "vao":
        b = tt["bai"][e["ma_hv"]]
        if b["token"] == e["token"] and b["vao_luc"] == e["luc"] and e.get("han"):   # bài do chính sự kiện này tạo
            b["han0"], b["han2"] = e.get("han0"), e.get("han2", e["han"])
    elif k == "duyet":
        yc = tt["yc"][str(e["yc"])]
        b = tt["bai"].get(yc["ma_hv"])
        if e["dong_y"] and yc["loai"] != "doi_may" and b and b["vao_luc"] == e["luc"] and b["token"] == yc["token"] and e.get("han"):
            b["han0"], b["han2"] = e.get("han0"), e.get("han2", e["han"])
    elif k == "mo_lai":
        b = tt["bai"][e["ma_hv"]]
        b["han0"], b["han2"], b["keo_dai"] = e.get("han0"), e.get("han2", e["han"]), False
    elif k == "khoa_dot":   # sửa lệch 2: bài kéo dài vẫn đang làm tới khi có khoa_bai
        for ma in e.get("keo_dai") or []:
            b = tt["bai"].get(ma)
            if b:
                b["tt"], b["keo_dai"] = "dang_lam", True
    elif k == "gia_han2":   # nhật ký trước 0.4 (thứ tự cũ 0, 1, 2): chỉ dời han2, mốc cuối của thứ tự cũ
        b = tt["bai"][e["ma_hv"]]
        b["han2"] = (b["han"] if b["han2"] is None else b["han2"]) + e["them"]
        b["gia_han"] += e["them"]
    elif k == "gia_han":   # 17.1: ap_dung cũ đã dời han (mốc cuối); dời thêm han0, han2 nếu lúc luc chúng chưa tới
        _dich(tt["bai"][e["ma_hv"]], e["luc"], e["them"])
    elif k == "gia_han_dot":
        them, luc = e["them"], e["luc"]
        d = _dot(tt, e["dot"])
        if "chi_han2" in e or "ca_han0" in e:   # nhật ký trước 0.4 (thứ tự cũ): giữ cách đọc cũ
            if d["han"] is not None and luc >= d["han"] - them:   # sửa lệch 1 ở mức đợt: đợt đã qua han thì han đứng yên
                d["han"] -= them
            d["han2"] = d["han"] if d["han2"] is None else d["han2"] + them
            if d["han0"] is not None and luc < d["han0"]:
                d["han0"] += them
            chi2, ca0 = set(e.get("chi_han2") or []), set(e.get("ca_han0") or [])
            for b in tt["bai"].values():
                if b["dot"] != e["dot"] or b["tt"] != "dang_lam":
                    continue
                if b["ma_hv"] in chi2:   # sửa lệch 1: ap_dung cũ cộng nhầm vào han
                    b["han"] -= them
                b["han2"] = b["han"] if b["han2"] is None else b["han2"] + them
                if b["ma_hv"] in ca0 and b["han0"] is not None:
                    b["han0"] += them
        else:
            _dich(d, luc, them)
            for b in tt["bai"].values():
                if b["dot"] == e["dot"] and b["tt"] == "dang_lam":
                    _dich(b, luc, them)
    elif k == "bai_tu_tep":
        b = tt["bai"].get(e["ma_hv"])
        if b and b["vao_luc"] == e["luc"] and b["nhan_luc"] == e["luc"] and b["pb"] == e["pb"]:   # bài do chính sự kiện này tạo
            b["han2"] = b["han"]
            for t, ph in (("p2", "p2"), ("lt", "p0")):
                if e.get(t):
                    b[ph].update(pb=e[t]["pb"], tra_loi=e[t]["tra_loi"], nhan_luc=e["luc"], luc_uoc=e[t].get("luc_uoc"), nhan_cuoi=e["luc"])


def ap_dung_day_du(tt, e):
    _AP_CU(tt, e)
    ap_dung2(tt, e)


ap_dung_day_du._cu = _AP_CU


def doc_nhat_ky(duong_dan):
    """Đọc một tệp nhật ký: danh sách sự kiện, kiểm n liên tục; dòng cuối hỏng thì bỏ qua. Lỗi giữa tệp: RuntimeError."""
    dong = [d for d in Path(duong_dan).read_bytes().split(b"\n") if d.strip()]
    ds, truoc = [], 0
    for i, d in enumerate(dong, 1):
        try:
            e = json.loads(d)
            n = e["n"]
        except (ValueError, KeyError, TypeError):
            if i == len(dong):
                break
            raise RuntimeError(f"Nhật ký hỏng ở dòng {i} (giữa tệp)")
        if truoc and n != truoc + 1:
            raise RuntimeError(f"Nhật ký không liên tục ở dòng {i}: n = {n}, sau n = {truoc}")
        truoc = n
        ds.append(e)
    return ds


def dung_lai(thu_muc_du_lieu):
    """Trạng thái đầy đủ (ap_dung cũ + ap_dung2) dựng từ nhật ký trong thư mục: nhat_ky.jsonl (laptop) hoặc nhat_ky_online.jsonl (keo_ve)."""
    p = Path(thu_muc_du_lieu)
    log = next((p / t for t in ("nhat_ky.jsonl", "nhat_ky_online.jsonl") if (p / t).is_file()), None)
    if log is None:
        raise FileNotFoundError(f"Không có nhat_ky.jsonl hay nhat_ky_online.jsonl trong {p}")
    tt = _tts.tt_moi()
    for e in doc_nhat_ky(log):
        ap_dung_day_du(tt, e)
    return tt
