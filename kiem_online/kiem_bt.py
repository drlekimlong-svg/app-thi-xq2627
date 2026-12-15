"""Phép kiểm mục Bài tập về nhà (gói B1) trên dự án thử: KB01–KB13 của DAC_TA_BAI_TAP_VE_NHA_v0.2.md mục 7.
Dùng: python -X utf8 kiem_bt.py
Dùng đề giả kiem_online/de_gia_bt (2 bài, 200 học viên giả). Đầu và cuối chỉ gọi kiem_bt_xoa_het. Không ghi lược đồ xq, th.
Mã bài tập sinh ngẫu nhiên trong bộ nhớ, không in, không lưu. Giờ các giai đoạn đặt bằng đồng hồ giả kiem_bt_gio.
KHÔNG chạy từ 17:00 tới 20:30 các ngày thực hành 15, 17, 19/12 và hỏi phiên app thi, phiên trang thực hành trước."""
import base64
import copy
import hashlib
import json
import re
import secrets
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "cong_cu_online"))
from du_an import DuAn  # noqa: E402
import nap_bai_tap  # noqa: E402

GIA = Path(__file__).resolve().parent / "de_gia_bt"
da = DuAn("thu")
dat = tong = 0
TL = []        # mọi trả lời của hàm gọi bằng khóa công khai, trừ bt_gui, bt_dap_an khi thành công (KB06)
L = 0.0        # độ lệch đồng hồ bt hiện tại (giây)


def kiem(ten, ok, ct=""):
    global dat, tong
    tong += 1
    dat += bool(ok)
    print(("ĐẠT " if ok else "LỖI ") + ten + (f"  [{str(ct)[:300]}]" if not ok else ""), flush=True)


def sql(q):
    ma, kq = da.sql(q)
    if ma not in (200, 201):
        raise SystemExit(f"SQL lỗi {ma}: {kq}")
    return kq


def rpc(ten, d=None, bi=False):
    ma, _, kq = da.rpc(ten, d if d is not None else {}, khoa="bi_mat" if bi else "cong_khai")
    return ma, kq


def tot(kq):
    return isinstance(kq, dict) and "ma" not in kq


def loi(kq, ma):
    return isinstance(kq, dict) and kq.get("ma") == ma


def goi(ten, d=None):
    """Hàm học viên bằng khóa công khai; lỗi HTTP ngoài 200 đổi thành {'ma': HTTP}."""
    ma, kq = rpc(ten, d)
    kq = kq if ma == 200 else {"ma": ma, "loi": f"HTTP {ma}", "_http": kq}
    if ten not in ("bt_gui", "bt_dap_an") or not tot(kq):
        TL.append(kq)
    return kq


def cc(ten, d=None):
    ma, kq = rpc(ten, d, bi=True)
    if ma != 200:
        raise SystemExit(f"{ten} HTTP {ma}: {kq}")
    return kq


def phim(token, ma, loai):
    ma_http, _, b = da.rest("rpc/bt_phim", "cong_khai", "POST", {"token": token, "ma": ma, "loai": loai}, {"Accept": "application/octet-stream"}, tho=True)
    return ma_http, b


def dat_gio(giay):
    global L
    L = giay
    cc("kiem_bt_gio", {"lech": L})


def toi(giay):
    dat_gio(L + giay)


def chuoi(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from chuoi(v)
    elif isinstance(x, list):
        for v in x:
            yield from chuoi(v)


# ---------------- dữ liệu giả: gói dựng đúng như nap_bai_tap.py, giờ đổi sang tương đối quanh T0
NAP, ANH, LOI_NAP, _, _ = nap_bai_tap.dung_goi(GIA)
if LOI_NAP:
    raise SystemExit(f"Đề giả không đạt: {LOI_NAP[:3]}")
T0 = time.time()
MO, HAN, XEM, AN = T0 + 10000, T0 + 20000, T0 + 30000, 120
NAP["cau_hinh"].update({"mo": MO, "han": HAN, "xem_den": XEM, "an_han_giay": AN})
CHUA_MO, TRONG, HET_HAN, DONG = 0, 12000, 25000, 35000      # độ lệch đồng hồ ứng với từng giai đoạn
IDS = [b["id"] for b in NAP["cau_hinh"]["buoc"]]
TD = {b["id"]: b["toi_da"] for b in NAP["cau_hinh"]["buoc"]}
KIN = {b["ma"]: b["kin"] for b in NAP["bai_tap"]}
BT1, BT2 = "BT1", "BT2"
SHA_F = {t: hashlib.sha256(f.read_bytes()).hexdigest() for t, f in ANH.items()}
GOC_ANH = {b["ma"]: b["anh"] for b in NAP["bai_tap"]}
CT_ANH = {b["ma"]: b["anh_chu_thich"] for b in NAP["bai_tap"]}
LEAK = {s for k in KIN.values() for s in chuoi(k) if len(s) >= 8}
MA_BT = f"{secrets.randbelow(10**6):06d}"
MA_SAI = f"{(int(MA_BT) + 1) % 10**6:06d}"
TB = {c: c * 16 for c in "abcdef"}
SENT = set()      # (ma_hv, ma) đã gửi thành công


def tl(tag):
    return {i: f"Bài giả {tag} bước {i}" for i in IDS}


def luu(tk, ma, pb, tra):
    return goi("bt_luu", {"token": tk, "ma": ma, "pb": pb, "tra_loi": tra})


def gui(tk, ma, pb, tra, hv=None):
    kq = goi("bt_gui", {"token": tk, "ma": ma, "pb": pb, "tra_loi": tra})
    if tot(kq) and hv:
        SENT.add((hv, ma))
    return kq


def vao(hv, tb="a"):
    kq = goi("bt_xac_nhan", {"ma_hv": hv, "ma_bt": MA_BT, "thiet_bi": TB[tb]})
    return kq.get("token") if tot(kq) else None


def bai_cua(tk, ma):
    kq = goi("bt_goi", {"token": tk})
    return (kq.get("bai") or {}).get(ma, {}) if tot(kq) else {}


def tt_cua(tk, ma):
    kq = goi("bt_tt", {"token": tk})
    return next((b for b in kq.get("bai", []) if b["ma"] == ma), {}) if tot(kq) else {}


SQL_DEM = """select schemaname || '.' || tablename t,
  (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', schemaname, tablename), false, true, '')))[1]::text::bigint n
  from pg_tables where schemaname in ('xq', 'th') and tablename <> 'dem_sai' order by 1"""

# ---------------- dựng
cc("kiem_bt_xoa_het")
truoc = {r["t"]: r["n"] for r in sql(SQL_DEM)}

kq = goi("bt_tt")
kiem("KB03 chưa nạp: bt_tt báo chua_nap (hay 423)", (tot(kq) and kq.get("giai_doan") == "chua_nap") or loi(kq, 423), kq)
kiem("KB03 chưa nạp: bt_vao 423", loi(goi("bt_vao", {"ma_hv": "HVG001", "ma_bt": MA_BT}), 423))
kq = cc("cc_bt_nap", NAP)
kiem("cc_bt_nap chạy, trả canh_bao là danh sách", tot(kq) and isinstance(kq.get("canh_bao"), list), kq)
for t, f in sorted(ANH.items()):
    b = f.read_bytes()
    kq = cc("cc_bt_nap_anh", {"ten": t, "kieu": "image/jpeg", "b64": base64.b64encode(b).decode(), "sha": SHA_F[t]})
kiem("cc_bt_nap_anh chạy, đủ 4 ảnh", tot(kq) and len(ANH) == 4, kq)
kiem("cc_bt_nap_anh sai sha: 400", loi(cc("cc_bt_nap_anh", {"ten": "0000000000000000.jpg", "kieu": "image/jpeg", "b64": "AAAA", "sha": "00"}), 400))
kiem("cc_bt_nap_anh kiểu ngoài jpeg, png: 400", loi(cc("cc_bt_nap_anh", {"ten": "0000000000000001.gif", "kieu": "image/gif", "b64": "AAAA", "sha": hashlib.sha256(b"\0\0\0").hexdigest()}), 400))
kiem("cc_bt_dat_ma mã 5 chữ số: 400", loi(cc("cc_bt_dat_ma", {"ma": "12345"}), 400))
kiem("cc_bt_dat_ma mã có chữ: 400", loi(cc("cc_bt_dat_ma", {"ma": "12345a"}), 400))
kiem("cc_bt_dat_ma chạy", tot(cc("cc_bt_dat_ma", {"ma": MA_BT})))

# ---------------- KB01
BANG = ["cau_hinh", "bai_tap", "anh", "hoc_vien", "token", "bai", "dem_sai", "dong_ho"]
co = {r["tablename"] for r in sql("select tablename from pg_tables where schemaname = 'bt'")}
kiem("KB01 đủ bảng bt", set(BANG) == co, co)
kiem("KB01 RLS bật trên mọi bảng bt", sql("select count(*) filter (where not rowsecurity) n from pg_tables where schemaname = 'bt'")[0]["n"] == 0)
kiem("KB01 không chính sách RLS nào trên bt", sql("select count(*) n from pg_policies where schemaname = 'bt'")[0]["n"] == 0)
r = sql("select has_schema_privilege('anon','bt','usage') a, has_schema_privilege('authenticated','bt','usage') b")[0]
kiem("KB01 anon, authenticated không quyền trên lược đồ bt", not r["a"] and not r["b"], r)
bi = [(t, h) for t in BANG for h in ({}, {"Accept-Profile": "bt"}) if da.rest(t + "?select=*&limit=1", dau=h)[0] == 200]
kiem("KB01 đọc thẳng bảng bt bằng khóa công khai bị từ chối", not bi, bi)

# ---------------- KB02
MONG = sorted(["bt_tt", "bt_vao", "bt_xac_nhan", "bt_goi", "bt_phim", "bt_luu", "bt_gui", "bt_dap_an", "bt_tu_danh_gia"])
LOC = "(n.nspname = 'bt' or (n.nspname = 'public' and (p.proname like 'bt\\_%' or p.proname like 'cc\\_bt\\_%' or p.proname like 'kiem\\_bt\\_%')))"
ds = sql(f"select n.nspname || '.' || p.proname ten from pg_proc p join pg_namespace n on n.oid = p.pronamespace where {LOC} and has_function_privilege('anon', p.oid, 'execute') order by 1")
kiem("KB02 anon chạy được đúng 9 hàm bt_* (đều ở public)", sorted(x["ten"].split(".")[1] for x in ds) == MONG and all(x["ten"].startswith("public.") for x in ds), ds)
ds = sql(f"select p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace where {LOC} and has_function_privilege('authenticated', p.oid, 'execute')")
kiem("KB02 authenticated không chạy được hàm bt nào", ds == [], ds)
for h in ("cc_bt_nap", "cc_bt_nap_anh", "cc_bt_dat_ma", "cc_bt_keo_ve", "cc_bt_xoa", "kiem_bt_gio", "kiem_bt_xoa_het"):
    ma, _ = rpc(h, {})
    kiem(f"KB02 {h} bằng khóa công khai bị từ chối", ma >= 400, ma)
kiem("KB02 cc_bt_keo_ve, kiem_bt_gio chạy bằng khóa bí mật", tot(cc("cc_bt_keo_ve")) and tot(cc("kiem_bt_gio")))
dat_gio(CHUA_MO)

# ---------------- KB03 giai đoạn
kq = goi("bt_tt")
kiem("KB03 chua_mo: bt_tt báo giai đoạn và mốc giờ", tot(kq) and kq["giai_doan"] == "chua_mo" and abs(kq["mo"] - MO) < 1 and abs(kq["han"] - HAN) < 1 and abs(kq["xem_den"] - XEM) < 1, kq)
kiem("KB03 chua_mo: bt_vao 423", loi(goi("bt_vao", {"ma_hv": "HVG001", "ma_bt": MA_BT}), 423))
kiem("KB03 chua_mo: bt_xac_nhan 423", loi(goi("bt_xac_nhan", {"ma_hv": "HVG001", "ma_bt": MA_BT, "thiet_bi": TB["a"]}), 423))
dat_gio(TRONG)
kq = goi("bt_tt")
kiem("KB03 mo: bt_tt giai đoạn mo", tot(kq) and kq["giai_doan"] == "mo", kq)
kq = goi("bt_vao", {"ma_hv": "hvg001 ", "ma_bt": MA_BT})
kiem("KB03 mo: bt_vao trả họ tên, mã chuẩn hóa chữ hoa", tot(kq) and kq["ma_hv"] == "HVG001" and kq["ho_ten"] == "Học viên giả 001", kq)
kiem("KB03 mo: bt_vao không cấp token", tot(kq) and "token" not in kq, kq)
kiem("KB04 bt_vao với mã bài tập sai: 403", loi(goi("bt_vao", {"ma_hv": "HVG099", "ma_bt": MA_SAI}), 403))

# ---------------- KB04 hai thiết bị, KB05 lưu
H1 = "HVG001"
tA, tB = vao(H1, "a"), vao(H1, "b")
kiem("KB04 bt_xac_nhan hai thiết bị cùng mã: hai token khác nhau", tA and tB and tA != tB)
kiem("KB04 cả hai token còn dùng", all(tot(goi("bt_tt", {"token": t})) and goi("bt_tt", {"token": t}).get("ma_hv") == H1 for t in (tA, tB)))
kq = goi("bt_tt", {"token": tA})
kiem("KB04 bt_tt có token: họ tên, hai bài chua_lam", tot(kq) and kq["ho_ten"] == "Học viên giả 001" and [(b["ma"], b["tt"]) for b in kq["bai"]] == [(BT1, "chua_lam"), (BT2, "chua_lam")], kq)
X1, X2, X3 = tl("X1"), tl("X2"), tl("X3")
kiem("KB04 lưu xen kẽ: A pb1, B pb2, A pb3", all(tot(luu(t, BT1, p, x)) for t, p, x in ((tA, 1, X1), (tB, 2, X2), (tA, 3, X3))))
kq = luu(tB, BT1, 2, X2)
b = bai_cua(tA, BT1)
kiem("KB04 B gửi lại pb2 cũ: không ghi đè, giữ pb3 của A", tot(kq) and kq["pb_nhan"] == 3 and b.get("pb") == 3 and b.get("tra_loi") == X3, (kq, b))
kq = goi("bt_goi", {"token": tB})
kiem("KB04 token B nhận bài pb3 của A", tot(kq) and kq["bai"][BT1]["pb"] == 3 and kq["bai"][BT1]["tra_loi"] == X3, kq)
kiem("KB04 bt_tt sau khi lưu: BT1 đang làm, có pb và luu_luc", tt_cua(tA, BT1).get("tt") == "dang_lam" and tt_cua(tA, BT1).get("pb") == 3 and tt_cua(tA, BT1).get("luu_luc"))
kq = goi("bt_goi", {"token": tA})
kiem("KB04 bt_goi: bài không có khóa kin, đúng khuôn, đủ 7 bước", tot(kq) and [x["id"] for x in kq["buoc"]] == IDS
     and all(set(x) == {"ma", "thu_tu", "tieu_de", "tinh_huong", "rong", "cao"} for x in kq["bai_tap"]) and "kin" not in json.dumps(kq) and "chu_giai" not in json.dumps(kq), kq)

# KB05
kq = luu(tA, BT2, 5, X1)
kiem("KB05 bt_luu nhận: pb_nhan, luu_luc", tot(kq) and kq["pb_nhan"] == 5 and kq["luu_luc"], kq)
kq = luu(tA, BT2, 3, X2)
kiem("KB05 pb cũ không ghi đè, không lỗi", tot(kq) and kq["pb_nhan"] == 5 and bai_cua(tA, BT2).get("tra_loi") == X1, kq)
kiem("KB05 khóa lạ: 400", loi(luu(tA, BT2, 6, {"b9": "x"}), 400))
kiem("KB05 giá trị không phải chuỗi: 400", loi(luu(tA, BT2, 6, {"b1": 5}), 400))
kiem("KB05 giá trị null: 400", loi(luu(tA, BT2, 6, {"b1": None}), 400))
kiem("KB05 tra_loi không phải đối tượng: 400", loi(luu(tA, BT2, 6, ["x"]), 400))
kiem("KB05 quá toi_da 1 ký tự: 400", loi(luu(tA, BT2, 6, {"b7": "x" * (TD["b7"] + 1)}), 400))
kiem("KB05 đúng toi_da (chữ nhiều byte, đếm ký tự): nhận, không cắt", tot(luu(tA, BT2, 6, {"b7": "ế" * TD["b7"], "b1": "Không ghi nhận"})) and bai_cua(tA, BT2)["tra_loi"]["b7"] == "ế" * TD["b7"])
kiem("KB05 thân quá 64 KB: 413", loi(luu(tA, BT2, 7, {"b1": "x" * 70000}), 413))
kiem("KB05 bài không có: 404", loi(luu(tA, "BT9", 1, X1), 404))
kiem("KB05 token sai: 401", loi(luu("x", BT1, 1, X1), 401))
kiem("KB05 bt_tt token sai: 401", loi(goi("bt_tt", {"token": "x"}), 401))

# ---------------- KB06 trước khi gửi; KB07 gửi; KB09 phim
H2, H3 = "HVG002", "HVG003"
t2, t3 = vao(H2), vao(H3)
kiem("KB06 H2 chưa làm: BT1 chua_lam", tt_cua(t2, BT1).get("tt") == "chua_lam")
XA, YA = tl("H2-lưu"), tl("H2-gửi")
luu(t2, BT1, 3, XA)
kiem("KB06 trước khi gửi: bt_dap_an 423", loi(goi("bt_dap_an", {"token": t2, "ma": BT1}), 423))
ma_h, _ = phim(t2, BT1, "chu_thich")
kiem("KB06 trước khi gửi: bt_phim chu_thich 423", ma_h == 423, ma_h)
kiem("KB06 trước khi gửi: bt_tu_danh_gia 423", loi(goi("bt_tu_danh_gia", {"token": t2, "ma": BT1, "danh_gia": {"b1": "khop"}}), 423))
ma_h, b = phim(t2, BT1, "goc")
kiem("KB06 phim gốc xem được trước khi gửi, đúng byte", ma_h == 200 and hashlib.sha256(b).hexdigest() == SHA_F[GOC_ANH[BT1]], ma_h)
kiem("KB07 bt_gui sai khuôn: 400, chưa đặt gui_luc", loi(goi("bt_gui", {"token": t3, "ma": BT2, "pb": 1, "tra_loi": {"b9": "x"}}), 400) and tt_cua(t3, BT2).get("tt") == "chua_lam")
kiem("KB07 bt_gui token sai: 401", loi(goi("bt_gui", {"token": "x", "ma": BT1, "pb": 1, "tra_loi": XA}), 401))
kiem("KB07 bt_gui bài không có: 404", loi(goi("bt_gui", {"token": t2, "ma": "BT9", "pb": 1, "tra_loi": XA}), 404))
g1 = gui(t2, BT1, 3, YA, H2)           # pb bằng bản đã lưu: giữ bản đã lưu
kiem("KB07 bt_gui: đặt gui_luc, trả bài thật sự đã gửi và đáp án", tot(g1) and g1["gui_luc"] and g1["bai"]["pb"] == 3 and g1["bai"]["tra_loi"] == XA
     and g1["dap_an"]["buoc"] == KIN[BT1]["buoc"] and g1["dap_an"]["chu_giai"] == KIN[BT1]["chu_giai"] and g1["dap_an"].get("ghi_chu") == KIN[BT1]["ghi_chu"], g1)
g2 = gui(t2, BT1, 9, tl("H2-gửi-lại"), H2)
kiem("KB07 gửi lần hai: cùng gui_luc, bài không đổi, trả lại đáp án", tot(g2) and g2["gui_luc"] == g1.get("gui_luc") and g2["bai"]["tra_loi"] == XA and g2["bai"]["pb"] == 3 and g2["dap_an"] == g1["dap_an"], g2)
kiem("KB07 sau gửi: bt_luu 409", loi(luu(t2, BT1, 20, tl("sau")), 409))
kiem("KB07 sau gửi: bt_tt da_gui, gui_luc khớp", tt_cua(t2, BT1).get("tt") == "da_gui" and tt_cua(t2, BT1).get("gui_luc") == g1.get("gui_luc"))
kiem("KB07 sau gửi: bt_goi có gui_luc, vẫn không có kin", bai_cua(t2, BT1).get("gui_luc") == g1.get("gui_luc") and "kin" not in json.dumps(goi("bt_goi", {"token": t2})))
XB, YB = tl("H2-BT2-lưu"), tl("H2-BT2-gửi")
luu(t2, BT2, 5, XB)
g = gui(t2, BT2, 2, YB, H2)
kiem("KB07 pb trong lệnh gửi cũ hơn bản đã lưu: giữ bản đã lưu", tot(g) and g["bai"]["pb"] == 5 and g["bai"]["tra_loi"] == XB, g)
g = gui(t3, BT1, 1, tl("H3-1"), H3)
kiem("KB07 gửi thẳng khi chưa lưu: ghi bản gửi kèm", tot(g) and g["bai"]["tra_loi"] == tl("H3-1"), g)
luu(t3, BT2, 2, tl("H3-2a"))
g = gui(t3, BT2, 4, tl("H3-2b"), H3)
kiem("KB07 pb trong lệnh gửi mới hơn: ghi bản gửi kèm", tot(g) and g["bai"]["pb"] == 4 and g["bai"]["tra_loi"] == tl("H3-2b"), g)
kq = goi("bt_dap_an", {"token": t2, "ma": BT2})
kiem("KB08 sau gửi: bt_dap_an trả đáp án và bài", tot(kq) and kq["dap_an"]["buoc"] == KIN[BT2]["buoc"] and kq["bai"]["tra_loi"] == XB and kq["bai"]["tu_danh_gia"] in (None, {}), kq)
kiem("KB08 bt_dap_an bài không có: 404", loi(goi("bt_dap_an", {"token": t2, "ma": "BT9"}), 404))
DG = {"b1": "khop", "b2": "mot_phan", "b3": "chua_khop"}
kq = goi("bt_tu_danh_gia", {"token": t2, "ma": BT1, "danh_gia": DG})
kiem("KB08 bt_tu_danh_gia sau gửi: ok, danh_gia_luc", tot(kq) and kq.get("ok") and kq.get("danh_gia_luc"), kq)
kiem("KB08 tự đánh giá đọc lại đúng", goi("bt_dap_an", {"token": t2, "ma": BT1})["bai"]["tu_danh_gia"] == DG)
kiem("KB08 tự đánh giá: khóa lạ 400", loi(goi("bt_tu_danh_gia", {"token": t2, "ma": BT1, "danh_gia": {"b9": "khop"}}), 400))
kiem("KB08 tự đánh giá: giá trị lạ 400", loi(goi("bt_tu_danh_gia", {"token": t2, "ma": BT1, "danh_gia": {"b1": "tot"}}), 400))
kiem("KB08 tự đánh giá lần hai ghi đè cả đối tượng", tot(goi("bt_tu_danh_gia", {"token": t2, "ma": BT1, "danh_gia": {"b4": "khop"}})) and goi("bt_dap_an", {"token": t2, "ma": BT1})["bai"]["tu_danh_gia"] == {"b4": "khop"})
# KB09
for ma in (BT1, BT2):
    for loai, tep in (("goc", GOC_ANH[ma]), ("chu_thich", CT_ANH[ma])):
        ma_h, b = phim(t2, ma, loai)
        kiem(f"KB09 bt_phim {ma} {loai}: đúng byte (SHA khớp tệp nạp)", ma_h == 200 and hashlib.sha256(b).hexdigest() == SHA_F[tep], ma_h)
kiem("KB09 token sai: HTTP 401", phim("x", BT1, "goc")[0] == 401)
kiem("KB09 loai lạ: HTTP 404", phim(t2, BT1, "la")[0] == 404)
kiem("KB09 bài không có: HTTP 404", phim(t2, "BT9", "goc")[0] == 404)

# ---------------- KB10 đếm sai (đồng hồ giả xóa cửa sổ đếm)
H10 = "HVG010"
toi(61)
kq = [goi("bt_vao", {"ma_hv": H10, "ma_bt": MA_SAI}) for _ in range(10)]
kiem("KB10 mã bài tập sai 10 lần với một mã học viên: 10 lần 403", all(loi(x, 403) for x in kq), [x.get("ma") for x in kq])
kq = goi("bt_vao", {"ma_hv": H10, "ma_bt": MA_BT})
kiem("KB10 lần 11 (mã đúng): 429, báo số giây", loi(kq, 429) and "giây" in kq.get("loi", ""), kq)
kiem("KB10 mã học viên khác vẫn vào được", tot(goi("bt_vao", {"ma_hv": "HVG011", "ma_bt": MA_BT})))
toi(61)
kq = [goi("bt_vao", {"ma_hv": f"KHONGCO{i}", "ma_bt": MA_BT}) for i in range(30)]
# bộ đếm theo địa chỉ cộng dồn cả lần sai mã bài tập ở trên (như th.dem_sai), nên có thể khóa trước lần thứ 30
kiem("KB10 mã học viên không có 30 lần: 404 rồi 429 khi đủ ngưỡng địa chỉ", all(loi(x, 404) or loi(x, 429) for x in kq)
     and sum(loi(x, 404) for x in kq) >= 10 and loi(kq[-1], 429), [x.get("ma") for x in kq])
kiem("KB10 lần 31 (mã đúng): 429 theo địa chỉ", loi(goi("bt_vao", {"ma_hv": "HVG012", "ma_bt": MA_BT}), 429))
toi(61)
kiem("KB10 hết 60 giây: vào lại được", tot(goi("bt_vao", {"ma_hv": "HVG012", "ma_bt": MA_BT})))

# ---------------- KB08 sau hạn
H4, H5 = "HVG004", "HVG005"
t4 = vao(H4)
X4 = tl("H4")
luu(t4, BT1, 2, X4)
dat_gio(HET_HAN)
kq = goi("bt_tt")
kiem("KB03 het_han: bt_tt giai đoạn het_han", tot(kq) and kq["giai_doan"] == "het_han", kq)
kiem("KB03 het_han: bt_vao vào được", tot(goi("bt_vao", {"ma_hv": H4, "ma_bt": MA_BT})))
kiem("KB03 het_han: bt_luu 423", loi(luu(t4, BT1, 5, tl("muộn")), 423))
kiem("KB03 het_han: bt_gui 423", loi(goi("bt_gui", {"token": t4, "ma": BT1, "pb": 5, "tra_loi": tl("muộn")}), 423))
kiem("KB08 chưa gửi, hết hạn: bt_tt het_han, bản đã lưu được giữ", tt_cua(t4, BT1).get("tt") == "het_han" and bai_cua(t4, BT1).get("tra_loi") == X4)
kq = goi("bt_dap_an", {"token": t4, "ma": BT1})
kiem("KB08 chưa gửi, hết hạn: xem được bt_dap_an kèm bài đã lưu", tot(kq) and kq["dap_an"]["buoc"] == KIN[BT1]["buoc"] and kq["bai"]["tra_loi"] == X4, kq)
ma_h, b = phim(t4, BT1, "chu_thich")
kiem("KB08 chưa gửi, hết hạn: phim chú thích xem được, đúng byte", ma_h == 200 and hashlib.sha256(b).hexdigest() == SHA_F[CT_ANH[BT1]], ma_h)
kiem("KB08 chưa gửi, hết hạn: tự đánh giá được", tot(goi("bt_tu_danh_gia", {"token": t4, "ma": BT1, "danh_gia": {"b1": "mot_phan"}})))
t5 = vao(H5)
kiem("KB08 người chưa từng vào: vào được sau hạn, hai bài het_han", t5 and tt_cua(t5, BT1).get("tt") == "het_han" and tt_cua(t5, BT2).get("tt") == "het_han", t5)
kq = goi("bt_dap_an", {"token": t5, "ma": BT2})
kiem("KB08 người chưa từng làm: xem đáp án, bai null hay trống", tot(kq) and kq["dap_an"]["buoc"] == KIN[BT2]["buoc"], kq)
kq = goi("bt_tu_danh_gia", {"token": t5, "ma": BT2, "danh_gia": {"b1": "khop", "b2": "chua_khop"}})
kiem("KB08 người chưa từng làm: tự đánh giá được", tot(kq) and kq.get("ok"), kq)
kq = goi("bt_dap_an", {"token": t5, "ma": BT2})
kiem("KB08 tự đánh giá tạo dòng pb 0, tra_loi trống", tot(kq) and kq["bai"] and kq["bai"]["pb"] == 0 and kq["bai"]["tu_danh_gia"] == {"b1": "khop", "b2": "chua_khop"} and not kq["bai"]["tra_loi"], kq)
kiem("KB08 người gửi đúng hạn vẫn xem lại được đáp án", tot(goi("bt_dap_an", {"token": t2, "ma": BT1})))

# ---------------- KB11 khóa giả 200 học viên × 2 bài (đồng hồ giả về giai đoạn mo)
dat_gio(TRONG + 600)   # sau mọi khóa đếm sai của KB10 (đặt theo đồng hồ giả quanh TRONG), vẫn trong giai đoạn mo
HV = [h["ma_hv"] for h in NAP["hoc_vien"]]


def vao_luu(hv):
    tk = vao(hv, "c")
    if not tk:
        return "khong_token"
    kq = [luu(tk, ma, 1, tl(f"{hv}-{ma}")) for ma in (BT1, BT2)]
    return "ok" if all(tot(x) or loi(x, 409) for x in kq) else str(kq)[:200]


with ThreadPoolExecutor(20) as ex:
    kq = list(ex.map(vao_luu, HV))
kiem("KB11 200 học viên vào và lưu 2 bài mỗi người", kq.count("ok") == 200 and len(HV) == 200, [x for x in kq if x != "ok"][:3])
for hv in HV[20:80]:   # 60 người gửi cả hai bài
    tk = vao(hv, "c")
    for ma in (BT1, BT2):
        gui(tk, ma, 1, tl(f"{hv}-{ma}"), hv)
kv = cc("cc_bt_keo_ve")
ds = {(r["ma_hv"], r["ma"]) for r in kv["bai"]}
kiem("KB11 cc_bt_keo_ve: đủ 400 bài, không trùng", len(kv["bai"]) == 400 and len(ds) == 400 and ds == {(h, m) for h in HV for m in (BT1, BT2)}, (len(kv["bai"]), len(ds)))
kiem("KB11 đếm khớp: 200 học viên, token ≥ 200, số bài đã gửi khớp bộ đếm của phép kiểm", len(kv["hoc_vien"]) == 200 and len(kv["token"]) >= 200
     and sum(1 for r in kv["bai"] if r["gui_luc"] is not None) == len(SENT), (len(kv["hoc_vien"]), len(kv["token"]), len(SENT)))

# ---------------- KB12 nạp lại, xóa họ tên, kéo về
so_bai = len(kv["bai"])
kq = cc("cc_bt_nap", NAP)
kiem("KB12 cc_bt_nap lần hai giữ bài, không cảnh báo", tot(kq) and kq["canh_bao"] == [] and len(cc("cc_bt_keo_ve")["bai"]) == so_bai, kq)
DOI = copy.deepcopy(NAP)
DOI["cau_hinh"]["buoc"][0]["id"] = "x1"
kiem("KB12 đổi id bước khi có bài: 409", loi(cc("cc_bt_nap", DOI), 409))
DOI["ep"] = True
kiem("KB12 đổi id bước với ep: chạy", tot(cc("cc_bt_nap", DOI)))
kiem("KB12 trả lại id cũ với ep", tot(cc("cc_bt_nap", {**NAP, "ep": True})))
BO = copy.deepcopy(NAP)
BO["bai_tap"] = [b for b in BO["bai_tap"] if b["ma"] == BT1]
kiem("KB12 bỏ một bài đã có người lưu: 409", loi(cc("cc_bt_nap", BO), 409))
kiem("KB12 sau các lần ép, bài vẫn còn nguyên", len(cc("cc_bt_keo_ve")["bai"]) == so_bai)
kv = cc("cc_bt_keo_ve")
kiem("KB12 cc_bt_keo_ve không có ma_bt (không khóa, không giá trị bằng mã)", "ma_bt" not in json.dumps(kv) and MA_BT not in [s for s in chuoi(kv)], list(kv["cau_hinh"]))
kiem("KB12 cc_bt_xoa thiếu tham số: 400", loi(cc("cc_bt_xoa", {}), 400))

# ---------------- KB03 đóng
dat_gio(DONG)
kq = goi("bt_tt")
kiem("KB03 dong: bt_tt không token báo giai đoạn dong (để trang hiện đã đóng)", tot(kq) and kq["giai_doan"] == "dong", kq)
kq = goi("bt_tt", {"token": t2})
kiem("KB03 dong: bt_tt có token 410 (hay giai đoạn dong)", loi(kq, 410) or (tot(kq) and kq.get("giai_doan") == "dong"), kq)
for ten, d in (("bt_vao", {"ma_hv": H2, "ma_bt": MA_BT}), ("bt_xac_nhan", {"ma_hv": H2, "ma_bt": MA_BT, "thiet_bi": TB["a"]}), ("bt_goi", {"token": t2}),
               ("bt_luu", {"token": t2, "ma": BT1, "pb": 99, "tra_loi": {}}), ("bt_gui", {"token": t2, "ma": BT1, "pb": 99, "tra_loi": {}}),
               ("bt_dap_an", {"token": t2, "ma": BT1}), ("bt_tu_danh_gia", {"token": t2, "ma": BT1, "danh_gia": {"b1": "khop"}})):
    kiem(f"KB03 dong: {ten} 410", loi(goi(ten, d), 410))
kiem("KB03 dong: bt_phim HTTP 410", phim(t2, BT1, "goc")[0] == 410)

# ---------------- KB06 quét mọi trả lời
cam = [(i, k[:40]) for i, x in enumerate(TL) for r in chuoi(x) for k in LEAK if k in r]
kiem(f"KB06 {len(TL)} trả lời của hàm học viên (trừ bt_gui, bt_dap_an thành công) không chứa chuỗi đáp án nào của kin", not cam and len(LEAK) >= 14, cam[:5])
kiem("KB06 không trả lời nào của hàm học viên có mã bài tập", not [i for i, x in enumerate(TL) if MA_BT in list(chuoi(x))])
kiem("KB06 không trả lời nào của hàm học viên có khóa kin, chu_giai, ghi_chu", not [i for i, x in enumerate(TL) if re.search(r'"(kin|chu_giai|ghi_chu)"', json.dumps(x, ensure_ascii=False))])

# ---------------- KB13 tách biệt
src = sql(f"select n.nspname || '.' || p.proname ten, p.prosrc s from pg_proc p join pg_namespace n on n.oid = p.pronamespace where {LOC}")
CHO_PHEP = {"loi", "ip", "ma_ngau_nhien"}


def vi_pham(s):
    s = re.sub(r"--[^\n]*", "", s)
    return [m for m in re.findall(r"(?<![\w.])(?:xq|th)\.\w+", s) if not (m.startswith("xq.") and m[3:] in CHO_PHEP)]


dung = {x["ten"]: vi_pham(x["s"]) for x in src if vi_pham(x["s"])}
kiem("KB13 hàm bt không nhắc xq., th. ngoài xq.loi, xq.ip, xq.ma_ngau_nhien (xq.gio, xq.khoa_chung, bảng xq/th)", not dung and len(src) >= 20, dung or len(src))
gio_xq = sql("select xq.gio() - extract(epoch from now()) d")[0]["d"]
co_th = sql("select to_regprocedure('th.gio()') is not null c")[0]["c"]
gio_th = sql("select th.gio() - extract(epoch from now()) d")[0]["d"] if co_th else 0
toi(5000)
gio_xq2 = sql("select xq.gio() - extract(epoch from now()) d")[0]["d"]
gio_th2 = sql("select th.gio() - extract(epoch from now()) d")[0]["d"] if co_th else 0
kiem("KB13 đồng hồ giả của bt không đổi xq.gio(), th.gio()", abs(gio_xq2 - gio_xq) < 2 and abs(gio_th2 - gio_th) < 2, (gio_xq, gio_xq2, gio_th, gio_th2))
cc("kiem_bt_gio", {"tha": True})
kq = cc("kiem_bt_gio")
kiem("KB13 kiem_bt_gio {tha:true} về 0", tot(kq) and abs(kq.get("lech", 0)) < 1e-6, kq)

# ---------------- dọn
kq = cc("cc_bt_xoa", {"ho_ten": True})
kiem("KB12 cc_bt_xoa ho_ten: ok, không còn họ tên", tot(kq) and all(h["ho_ten"] is None for h in cc("cc_bt_keo_ve")["hoc_vien"]), kq)
cc("kiem_bt_xoa_het")
r = sql("select " + " + ".join(f"(select count(*) from bt.{t})" for t in BANG if t != "dong_ho") + " n, (select coalesce(max(lech), 0) from bt.dong_ho) l")[0]
kiem("dọn: lược đồ bt sạch, đồng hồ giả về 0", r["n"] == 0 and r["l"] == 0, r)
sau = {x["t"]: x["n"] for x in sql(SQL_DEM)}
kiem("KB13 số dòng các bảng xq, th không đổi trước và sau", sau == truoc, {k: (truoc.get(k), sau.get(k)) for k in set(truoc) | set(sau) if truoc.get(k) != sau.get(k)})

print(f"đạt {dat}/{tong}")
sys.exit(0 if dat == tong else 1)
