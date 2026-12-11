"""Phép kiểm gói O1 trên dự án thử. Dùng: python -X utf8 kiem_o1.py"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cong_cu_online"))
from du_an import DuAn

da = DuAn("thu")
da.chan_thu_xq()
dat = tong = 0


def kiem(ten, ok, chi_tiet=""):
    global dat, tong
    tong += 1
    dat += bool(ok)
    print(("ĐẠT " if ok else "LỖI ") + ten + (f"  [{chi_tiet}]" if chi_tiet and not ok else ""))


def sql(q):
    ma, kq = da.sql(q)
    if ma not in (200, 201):
        raise SystemExit(f"SQL lỗi {ma}: {kq}")
    return kq


BANG = ["buoi", "dot", "de_cong_khai", "cau_dao", "cau_phim", "phim", "thi_sinh", "nhan_vien", "dot_tt", "bai", "den_muon",
        "yeu_cau", "token_ts", "xu_ly_tam", "su_kien", "token_tam", "phien_nv", "dieu_khien", "dem_sai", "lien_lac",
        "mat_lien_lac", "kiem_dong_ho"]
COT = {"buoi": ["giay_lt", "diem_lt", "nguong_roi_giay", "loi_chung"], "dot": ["lt", "sha_lt", "sha_khoa_lt", "sha_khoa_cau"],
       "dot_tt": ["lt_bat", "han0", "han2", "chua_nhan"],
       "bai": ["han0", "p0_pb", "p0_tra_loi", "p0_nhan_luc", "p0_luc_uoc", "p0_nhan_cuoi", "muon0", "roi_ly_do", "keo_dai"],
       "den_muon": ["phan", "duyet", "mat_tu"], "su_kien": ["n", "e"], "kiem_dong_ho": ["dong", "lech"]}

# --- bảng, cột, RLS
co = {r["tablename"] for r in sql("select tablename from pg_tables where schemaname='xq'")}
kiem("đủ bảng xq", set(BANG) <= co, str(set(BANG) - co))
cot = {}
for r in sql("select table_name t, column_name c from information_schema.columns where table_schema='xq'"):
    cot.setdefault(r["t"], set()).add(r["c"])
thieu = {t: [c for c in cs if c not in cot.get(t, ())] for t, cs in COT.items()}
thieu = {t: c for t, c in thieu.items() if c}
kiem("đủ cột (mục 15.4 và các cột chính)", not thieu, str(thieu))
rls = sql("select count(*) filter (where not rowsecurity) as tat from pg_tables where schemaname='xq'")[0]["tat"]
kiem("RLS bật trên mọi bảng xq", rls == 0, f"{rls} bảng tắt")
kiem("không chính sách RLS nào", sql("select count(*) n from pg_policies where schemaname='xq'")[0]["n"] == 0)
kiem("anon, authenticated không quyền trên lược đồ xq",
     not sql("select has_schema_privilege('anon','xq','usage') a, has_schema_privilege('authenticated','xq','usage') b")[0]["a"]
     and not sql("select has_schema_privilege('authenticated','xq','usage') b")[0]["b"])

# --- KO01: đọc thẳng bảng bằng khóa công khai
bi = []
for b in BANG:
    for dau in ({}, {"Accept-Profile": "xq"}):
        ma, _, nd = da.rest(b + "?select=*&limit=1", dau=dau)
        if ma == 200:
            bi.append((b, dau))
kiem("KO01 đọc thẳng mọi bảng bằng khóa công khai bị từ chối", not bi, str(bi))

# --- KO02: hàm anon chạy được
ds = sql("""select n.nspname||'.'||p.proname as ten from pg_proc p join pg_namespace n on n.oid=p.pronamespace
            where n.nspname in ('public','xq') and p.prorettype <> 'event_trigger'::regtype and has_function_privilege('anon', p.oid, 'execute')""")
# từ O2+O3 anon được đúng 16 hàm ở bảng O0 3.3 (kiem_ham.py kiểm đủ danh sách); ở đây chỉ chặn hàm lạ
CHO_PHEP = {f"public.{t}" for t in ("ts_vao", "ts_xac_nhan", "ts_tt", "ts_goi", "ts_phim", "ts_san_sang", "ts_luu", "ts_su_kien",
                                     "nv_vao", "gt_tt", "gt_lenh", "ql_tt", "ql_den_muon", "ql_danh_sach", "ql_nhat_ky", "ql_lenh")}
la = sorted({x["ten"] for x in ds} - CHO_PHEP)
kiem("KO02 hàm anon chạy được trong public, xq: chỉ trong bảng O0 3.3", not la, str(la))
ds2 = sql("""select n.nspname||'.'||p.proname as ten from pg_proc p join pg_namespace n on n.oid=p.pronamespace
             where n.nspname in ('public','xq') and p.prorettype <> 'event_trigger'::regtype and has_function_privilege('authenticated', p.oid, 'execute')""")
kiem("KO02 hàm authenticated chạy được: rỗng", not ds2, str(ds2))

# --- kiem_*: khóa công khai bị từ chối, khóa bí mật chạy
for h in ("kiem_gio", "kiem_trang_thai", "kiem_xoa_het", "kiem_ghi_thu"):
    ma, _, nd = da.rpc(h, {})
    kiem(f"{h} bằng khóa công khai bị từ chối", ma >= 400, str(ma))
    ma, _, nd = da.rpc(h, {}, khoa="bi_mat")
    kiem(f"{h} bằng khóa bí mật chạy", ma == 200, f"{ma} {str(nd)[:100]}")

# --- đồng hồ giả
ma, _, kq = da.rpc("kiem_gio", {"dong": 1000.5}, khoa="bi_mat")
kiem("đồng hồ giả đặt được", ma == 200 and kq["gio"] == 1000.5, str(kq))
ma, _, kq = da.rpc("kiem_gio", {"dong": None, "lech": 60}, khoa="bi_mat")
kiem("đồng hồ lệch +60 giây", ma == 200 and isinstance(kq, dict) and kq["gio"] > sql("select extract(epoch from now())::float8 g")[0]["g"] + 50, str(kq))
ma, _, kq = da.rpc("kiem_gio", {"tha": True}, khoa="bi_mat")
g = sql("select extract(epoch from now())::float8 g")[0]["g"]
kiem("thả đồng hồ về giờ thật", ma == 200 and abs(kq["gio"] - g) < 5, str(kq))

# --- hàm phụ trợ
da.rpc("kiem_xoa_het", {}, khoa="bi_mat")
sql("""insert into xq.buoi (id, ma_buoi, giay_lam, may_thi, may_du_phong) values (1,'T',1200,25,'{26,27}');
       insert into xq.dot (so, ten) values (1,'Đợt 1'),(2,'Đợt 2');""")
r = sql("""select xq.may_hop_le('01') a, xq.may_hop_le('25') b, xq.may_hop_le('26') c, xq.may_hop_le('28') d, xq.may_hop_le('00') e,
           xq.may_hop_le('1') f, xq.may_hop_le(null) g, array_length(xq.tat_ca_may(),1) n, xq.an_han() ah,
           xq.dot_hien() h, xq.dot_xem() x""")[0]
kiem("may_hop_le, tat_ca_may, an_han", [r[k] for k in "abcdefg"] == [True, True, True, False, False, False, False] and r["n"] == 27 and r["ah"] == 30, str(r))
kiem("dot_hien rỗng, dot_xem = đợt chưa mở đầu", r["h"] is None and r["x"] == 1, str(r))
sql("insert into xq.dot_tt (so, tt) values (1,'dang_lam'),(2,'chua_mo')")
sql("insert into xq.bai (ma_hv, dot, may, tt) values ('A',1,'03','dang_lam'),('B',2,'04','dang_lam'),('C',2,'05','dang_lam')")
sql("update xq.bai set keo_dai = true where ma_hv = 'B'; update xq.bai set mo_lai = '{\"vao\": true}' where ma_hv = 'C'")
r = sql("""select xq.dot_hien() h, xq.dot_xem() x, (xq.may_ban('03')).ma_hv m3, (xq.may_ban('03','A')).ma_hv m3t,
           (xq.may_ban('04')).ma_hv m4, (xq.may_ban('05')).ma_hv m5, (xq.may_ban('06')).ma_hv m6""")[0]
kiem("dot_hien, dot_xem, may_ban (đợt hiện, kéo dài, mở lại)",
     (r["h"], r["x"], r["m3"], r["m3t"], r["m4"], r["m5"], r["m6"]) == (1, 1, "A", None, "B", "C", None), str(r))
r = sql("select xq.ma_ngau_nhien(16) a, xq.ma_ngau_nhien(16) b, xq.ip() ip, xq.loi(423,'x','{\"k\":1}') l")[0]
kiem("ma_ngau_nhien (22 ký tự, an toàn đường dẫn), ip, loi",
     len(r["a"]) == 22 and r["a"] != r["b"] and all(c.isalnum() or c in "-_" for c in r["a"]) and r["ip"] == ""
     and r["l"] == {"k": 1, "ma": 423, "loi": "x"}, str(r))
da.rpc("kiem_xoa_het", {}, khoa="bi_mat")

# --- KO07 thu nhỏ: 20 lời gọi song song, n liên tục
ma, _, _ = da.rpc("kiem_xoa_het", {}, khoa="bi_mat")


def ghi(i):
    return da.rpc("kiem_ghi_thu", {"i": i, "tuy": "x"}, khoa="bi_mat")


with ThreadPoolExecutor(20) as ex:
    kq = list(ex.map(ghi, range(20)))
ns = sorted(k[2]["n"] for k in kq if k[0] == 200)
kiem("KO07 thu nhỏ: 20 lời gọi song song, n = 1…20 không trùng", ns == list(range(1, 21)), str(ns))
e = kq[0][2]
kiem("sự kiện có n, luc, loai và trường của du_lieu", {"n", "luc", "loai", "i", "tuy"} <= set(e) and e["loai"] == "kiem_thu", str(e))
ma, _, tt = da.rpc("kiem_trang_thai", {}, khoa="bi_mat")
kiem("kiem_trang_thai trả su_kien đủ 20 dòng, e khớp cột n",
     ma == 200 and len(tt["su_kien"]) == 20 and all(x["e"]["n"] == x["n"] and x["e"]["luc"] == x["luc"] for x in tt["su_kien"]), str(ma))
da.rpc("kiem_xoa_het", {}, khoa="bi_mat")
ma, _, tt = da.rpc("kiem_trang_thai", {}, khoa="bi_mat")
kiem("kiem_xoa_het xóa sạch", ma == 200 and not tt["su_kien"] and not tt["bai"] and sql("select count(*) n from xq.buoi")[0]["n"] == 0)

# --- byte thô (thăm dò a): miền application/octet-stream đã có
kiem("miền public.\"application/octet-stream\" có sẵn",
     sql("select count(*) n from pg_type where typname='application/octet-stream'")[0]["n"] == 1)

print(f"đạt {dat}/{tong}")
sys.exit(0 if dat == tong else 1)
