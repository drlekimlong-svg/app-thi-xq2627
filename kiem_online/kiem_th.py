"""Phép kiểm trang thực hành (gói T1) trên dự án thử: KT01–KT13 của DAC_TA_TRANG_THUC_HANH_v0.1.md mục 7.1.
Dùng: python -X utf8 kiem_th.py
Dùng đề giả kiem_online/de_gia (TH1–TH3), 70 học viên giả; đầu và cuối đều xóa sạch lược đồ th. Không ghi bảng xq.
PIN quản trị phòng sinh ngẫu nhiên trong bộ nhớ, không in, không lưu."""
import base64
import hashlib
import json
import random
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "cong_cu_online"))
from du_an import DuAn  # noqa: E402
from th_chung import chung_hv, khoa_hv, quet_cam  # noqa: E402

GIA = Path(__file__).resolve().parent / "de_gia"
da = DuAn("thu")
dat = tong = 0
TL = []        # mọi trả lời của hàm gọi bằng khóa công khai (KT06)
L = 0.0        # độ lệch đồng hồ th hiện tại (giây)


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
    if not bi:
        TL.append(kq)
    return ma, kq


def goi(ten, d=None):
    ma, kq = rpc(ten, d)
    return kq if ma == 200 else {"ma": ma, "loi": f"HTTP {ma}", "_http": kq}


def cc(ten, d=None):
    ma, kq = rpc(ten, d, bi=True)
    if ma != 200:
        raise SystemExit(f"{ten} HTTP {ma}: {kq}")
    return kq


def loi(kq, ma):
    return isinstance(kq, dict) and kq.get("ma") == ma


def tot(kq):
    return isinstance(kq, dict) and "ma" not in kq


def anh(token, so):
    ma, _, b = da.rest("rpc/th_phim", "cong_khai", "POST", {"token": token, "so": so}, {"Accept": "application/octet-stream"}, tho=True)
    return ma, b


def toi(giay):
    global L
    L += giay
    cc("kiem_th_gio", {"lech": L})


# ---------------- dữ liệu giả
CH = json.loads((GIA / "chung.json").read_text(encoding="utf-8"))
PHIM, SHA, CO = [], {}, {}
for m in ("TH1", "TH2", "TH3"):
    de = json.loads((GIA / "de" / f"{m}.json").read_text(encoding="utf-8"))
    k = json.loads((GIA / "khoa" / f"{m}.json").read_text(encoding="utf-8"))
    p = de["phim"]
    PHIM.append({"ma": m, "de": {"tinh_huong": de["tinh_huong"], "rong": p["rong"], "cao": p["cao"]}, "khoa_hv": khoa_hv(k),
                 "giang": {"a": f"Ghi chú giảng giả {m}"}, "anh": p["tep"]})
    SHA[m] = hashlib.sha256((GIA / "phim" / p["tep"]).read_bytes()).hexdigest()
    CO[m] = (p["rong"], p["cao"])
B1, B2 = "XQ2627-TH-GIA1", "XQ2627-TH-GIA2"
DS_PHIM = ["TH1", "TH2", "TH3"]
HV = [{"ma_hv": f"HVG{i:03d}", "ho_ten": f"Học viên giả {i:03d}", "buoi_dk": B1 if i <= 10 else B2} for i in range(1, 71)]
NAP = {"chung": chung_hv(CH), "phut_l1": 10, "phut_l2": 15, "an_han_giay": 30,
       "buoi": [{"ma": B1, "ten": "Buổi giả 1", "ngay": "2026-12-15", "phim": DS_PHIM}, {"ma": B2, "ten": "Buổi giả 2", "ngay": "2026-12-17", "phim": DS_PHIM}],
       "phim": PHIM, "hoc_vien": HV}
TB_A, TB_B = "a" * 16, "b" * 16


def bai_ngau(r, ma_phim):
    rong, cao = CO[ma_phim]
    a = {o["id"]: r.choice(o["lua_chon"])[0] for o in CH["tang_a"] if r.random() < .9}
    b = [{"x": r.randint(0, rong), "y": r.randint(0, cao), "nhan": r.choice(CH["nhan_dau"])[0]} for _ in range(r.randint(0, 5))]
    c = {"van_de": r.choice(CH["van_de"])[0], "tin_cay": r.choice(CH["tin_cay"])[0],
         "chua_tra_loi": r.sample([x[0] for x in CH["chua_tra_loi"]], r.randint(0, 2))}
    d = {"viec": r.sample([x[0] for x in CH["viec"]], r.randint(0, 3)), "ket_luan": "Phim gợi ý tắc ruột non, đề nghị chụp CT có cản quang."}
    return {"a": a, "b": b, "c": c, "d": d}


R = random.Random(2627)
xq_truoc = sql("select (select count(*) from xq.bai) b, (select count(*) from xq.su_kien) s, (select count(*) from xq.thi_sinh) t, (select ma_buoi from xq.buoi where id = 1) m")[0]

# ---------------- dựng
cc("kiem_th_xoa_het")
kiem("gói nạp sạch (không điểm, không mã kho, không barem)", not quet_cam(NAP), quet_cam(NAP))
kq = cc("cc_th_dat_pin", {"pin": "123456"})
kiem("cc_th_dat_pin trước khi nạp: 409", loi(kq, 409), kq)
kq = cc("cc_th_nap", NAP)
kiem("cc_th_nap chạy, báo thiếu 3 ảnh", tot(kq) and len(kq["canh_bao"]) == 3, kq)
for x in PHIM:
    b = (GIA / "phim" / x["anh"]).read_bytes()
    kq = cc("cc_th_nap_anh", {"ten": x["anh"], "kieu": "image/png", "b64": base64.b64encode(b).decode(), "sha": SHA[x["ma"]]})
kiem("cc_th_nap_anh chạy, sha khớp", tot(kq) and kq["sha"] == SHA["TH3"], kq)
kq = cc("cc_th_nap_anh", {"ten": "0000000000000000.png", "kieu": "image/png", "b64": "AAAA", "sha": "00"})
kiem("cc_th_nap_anh sai sha: 400", loi(kq, 400), kq)
PIN = f"{secrets.randbelow(10**6):06d}"
kiem("cc_th_dat_pin chạy", tot(cc("cc_th_dat_pin", {"pin": PIN})))

# ---------------- KT01
BANG = ["cau_hinh", "buoi", "nhip", "phim", "anh", "hoc_vien", "token", "bai", "phien_qt", "dem_sai", "dong_ho"]
co = {r["tablename"] for r in sql("select tablename from pg_tables where schemaname = 'th'")}
kiem("KT01 đủ bảng th", set(BANG) == co, co)
kiem("KT01 RLS bật trên mọi bảng th", sql("select count(*) filter (where not rowsecurity) n from pg_tables where schemaname = 'th'")[0]["n"] == 0)
kiem("KT01 không chính sách RLS nào trên th", sql("select count(*) n from pg_policies where schemaname = 'th'")[0]["n"] == 0)
r = sql("select has_schema_privilege('anon','th','usage') a, has_schema_privilege('authenticated','th','usage') b")[0]
kiem("KT01 anon, authenticated không quyền trên lược đồ th", not r["a"] and not r["b"], r)
bi = [(t, h) for t in BANG for h in ({}, {"Accept-Profile": "th"}) if da.rest(t + "?select=*&limit=1", dau=h)[0] == 200]
kiem("KT01 đọc thẳng bảng th bằng khóa công khai bị từ chối", not bi, bi)

# ---------------- KT02
MONG = sorted(["th_tt", "th_vao", "th_xac_nhan", "th_goi", "th_phim", "th_luu", "th_dap_an", "th_qt_vao", "th_qt_tt", "th_qt_lenh", "th_qt_tong_hop"])
ds = sql("""select n.nspname || '.' || p.proname ten from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where (n.nspname = 'th' or (n.nspname = 'public' and (p.proname like 'th\\_%' or p.proname like 'cc\\_th\\_%' or p.proname like 'kiem\\_th\\_%')))
              and has_function_privilege('anon', p.oid, 'execute') order by 1""")
kiem("KT02 anon chạy được đúng 11 hàm th_*", sorted(x["ten"].split(".")[1] for x in ds) == MONG and all(x["ten"].startswith("public.") for x in ds), ds)
ds = sql("""select p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where (n.nspname = 'th' or p.proname like 'th\\_%' or p.proname like 'cc\\_th\\_%' or p.proname like 'kiem\\_th\\_%')
              and has_function_privilege('authenticated', p.oid, 'execute')""")
kiem("KT02 authenticated không chạy được hàm nào của trang thực hành", ds == [], ds)
for h in ("cc_th_nap", "cc_th_nap_anh", "cc_th_dat_pin", "cc_th_keo_ve", "cc_th_xoa", "kiem_th_gio", "kiem_th_xoa_het"):
    ma, _ = rpc(h, {})
    kiem(f"KT02 {h} bằng khóa công khai bị từ chối", ma >= 400, ma)
kiem("KT02 cc_th_keo_ve, kiem_th_gio chạy bằng khóa bí mật", tot(cc("cc_th_keo_ve")) and "gio" in cc("kiem_th_gio"))

# ---------------- KT03 nhịp, vào buổi
kq = goi("th_tt")
kiem("KT03 th_tt chưa chọn buổi: buoi null", tot(kq) and kq["buoi"] is None, kq)
kiem("KT03 th_vao chưa chọn buổi: 423", loi(goi("th_vao", {"ma_hv": "HVG001", "ma_vao": "000000"}), 423))
kiem("KT03 th_qt_vao sai PIN: 403", loi(goi("th_qt_vao", {"pin": "999999" if PIN != "999999" else "888888"}), 403))
kq = goi("th_qt_vao", {"pin": PIN})
QT = kq.get("token")
kiem("KT03 th_qt_vao đúng PIN cấp phiên", tot(kq) and QT, kq)


def qt_tt():
    return goi("th_qt_tt", {"token": QT})


def lenh(ten, n=None, **kw):
    if n is None:
        nh = qt_tt().get("nhip")
        n = nh["n"] if nh else 0
    return goi("th_qt_lenh", {"token": QT, "lenh": ten, "n": n, **kw})


kiem("KT03 th_qt_tt token sai: 401", loi(goi("th_qt_tt", {"token": "x"}), 401))
kiem("KT03 mo_vao khi chưa chọn buổi: 409", loi(lenh("mo_vao"), 409))
kiem("KT03 chon_buoi buổi không có: 400", loi(lenh("chon_buoi", buoi="KHONG_CO"), 400))
kq = lenh("chon_buoi", buoi=B1)
kiem("KT03 chon_buoi", tot(kq) and kq["buoi"]["ma"] == B1 and kq["nhip"] is None, kq)
kiem("KT03 th_vao buổi chưa mở: 423", loi(goi("th_vao", {"ma_hv": "HVG001", "ma_vao": "000000"}), 423))
kq = lenh("mo_vao")
MA_VAO = kq.get("buoi", {}).get("ma_vao", "")
kiem("KT03 mo_vao: mã vào 6 chữ số, nhịp (1, 1, cho)", tot(kq) and len(MA_VAO) == 6 and MA_VAO.isdigit()
     and (kq["nhip"]["so"], kq["nhip"]["luot"], kq["nhip"]["tt"]) == (1, 1, "cho"), kq)
kiem("KT03 mo_vao lần hai: 409", loi(lenh("mo_vao"), 409))
kiem("KT03 chon_buoi khi đang có buổi mở: 409", loi(lenh("chon_buoi", buoi=B2), 409))
kq = goi("th_tt")
kiem("KT03 th_tt không token: buổi đang mở", tot(kq) and kq["buoi"]["tt"] == "mo" and "nhip" not in kq, kq)

# ---------------- KT07 (phần vào), KT10 (phim)
kiem("KT07 th_vao sai mã vào: 403", loi(goi("th_vao", {"ma_hv": "HVG001", "ma_vao": "x"}), 403))
kq = goi("th_vao", {"ma_hv": "hvg001 ", "ma_vao": MA_VAO})
kiem("KT07 th_vao đúng: trả họ tên, không cấp token", tot(kq) and kq["ma_hv"] == "HVG001" and kq["ho_ten"] == "Học viên giả 001" and "token" not in kq, kq)
kq = goi("th_xac_nhan", {"ma_hv": "HVG001", "ma_vao": MA_VAO, "thiet_bi": TB_A})
A = kq.get("token")
kiem("KT07 th_xac_nhan cấp token, kèm buổi", tot(kq) and A and kq["buoi"]["ma"] == B1, kq)
kq = goi("th_tt", {"token": A})
kiem("KT03 th_tt có token: nhịp, họ tên, nhan rỗng", tot(kq) and kq["nhip"]["tt"] == "cho" and kq["ho_ten"] == "Học viên giả 001" and kq["nhan"] == {}, kq)
kq = goi("th_goi", {"token": A})
kiem("KT03 th_goi: danh mục không barem, 3 phim đúng thứ tự, bài rỗng",
     tot(kq) and "barem" not in kq["chung"] and "tang_a" in kq["chung"] and [p["so"] for p in kq["phim"]] == [1, 2, 3]
     and kq["phim"][0]["rong"] == CO["TH1"][0] and kq["bai"] == {}, kq)
ma, b = anh(A, 1)
kiem("KT10 th_phim trả đúng byte phim 1", ma == 200 and hashlib.sha256(b).hexdigest() == SHA["TH1"], ma)
ma, b = anh(A, 3)
kiem("KT10 th_phim trả đúng byte phim 3", ma == 200 and hashlib.sha256(b).hexdigest() == SHA["TH3"], ma)
kiem("KT10 th_phim phim 4: 404", anh(A, 4)[0] == 404)
kiem("KT10 th_phim token sai: 401", anh("x", 1)[0] == 401)
ma, b = anh(QT, 2)
kiem("KT10 th_phim bằng token quản trị phòng", ma == 200 and hashlib.sha256(b).hexdigest() == SHA["TH2"], ma)
goi("th_tt", {"token": A, "tai": 3})
kq = qt_tt()
kiem("KT03 th_qt_tt đếm đã vào 1, đã tải đủ 1", tot(kq) and kq["dem"]["da_vao"] == 1 and kq["dem"]["da_tai_du"] == 1 and kq["buoi"]["ma_vao"] == MA_VAO, kq)
BAI1 = bai_ngau(R, "TH1")
kiem("KT04 th_luu trước khi bắt đầu: 423", loi(goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 1, "tra_loi": BAI1}), 423))

# ---------------- KT03 lệnh
n0 = qt_tt()["nhip"]["n"]
kiem("KT03 bat_dau gửi n cũ: 409", loi(lenh("bat_dau", n=n0 + 5, phut=10), 409))
kiem("KT03 bat_dau 0 phút: 400", loi(lenh("bat_dau", phut=0), 400))
kiem("KT03 bat_dau 2,5 phút: 400", loi(lenh("bat_dau", phut=2.5), 400))
kiem("KT03 bat_dau 61 phút: 400", loi(lenh("bat_dau", phut=61), 400))
kq = lenh("bat_dau", n=n0, phut=10)
kiem("KT03 bat_dau 10 phút", tot(kq) and kq["nhip"]["tt"] == "lam" and abs(kq["nhip"]["han"] - kq["nhip"]["bat_dau"] - 600) < 1, kq)
kiem("KT03 bấm bat_dau hai lần (cùng n): 409", loi(lenh("bat_dau", n=n0, phut=10), 409))
kiem("KT03 mo_luot_2 khi lượt 1 đang làm: 409", loi(lenh("mo_luot_2", phut=15), 409))
kiem("KT03 mo_dap_an khi lượt 1 đang làm: 409", loi(lenh("mo_dap_an"), 409))
kiem("KT03 sang_phim khi chưa đáp án: 409", loi(lenh("sang_phim"), 409))

# ---------------- KT04 lưu
kq = goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 1, "tra_loi": BAI1})
kiem("KT04 th_luu trong lượt", tot(kq) and kq["pb_nhan"] == 1, kq)
kq = goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 1, "tra_loi": {"a": {}, "b": [], "c": {}, "d": {}}})
kv = cc("cc_th_keo_ve", {"buoi": B1})
kiem("KT04 pb không mới hơn: không ghi đè, không lỗi", tot(kq) and kq["pb_nhan"] == 1 and kv["bai"][0]["tra_loi"]["c"].get("van_de") == BAI1["c"]["van_de"], kq)
kq = goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 3, "tra_loi": BAI1})
kiem("KT04 pb 3 ghi được", tot(kq) and kq["pb_nhan"] == 3, kq)
kiem("KT04 lượt 2 chưa mở: 423", loi(goi("th_luu", {"token": A, "so": 1, "luot": 2, "pb": 1, "tra_loi": BAI1}), 423))
kiem("KT04 phim 2 chưa mở: 423", loi(goi("th_luu", {"token": A, "so": 2, "luot": 1, "pb": 1, "tra_loi": BAI1}), 423))
kiem("KT04 nhãn dấu không có: 400", loi(goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 9, "tra_loi": {"b": [{"x": 1, "y": 1, "nhan": "khong_co_nhan"}]}}), 400))
kiem("KT04 dấu ngoài ảnh: 400", loi(goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 9, "tra_loi": {"b": [{"x": 5000, "y": 1, "nhan": CH["nhan_dau"][0][0]}]}}), 400))
kiem("KT04 6 dấu: 400", loi(goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 9, "tra_loi": {"b": [{"x": 1, "y": 1, "nhan": CH["nhan_dau"][0][0]}] * 6}}), 400))
kiem("KT04 thiếu pb: 400", loi(goi("th_luu", {"token": A, "so": 1, "luot": 1, "tra_loi": BAI1}), 400))
kq = qt_tt()
kiem("KT03 th_qt_tt: nhan 1-1 = 1, không ai chưa lưu", tot(kq) and kq["dem"]["nhan"] == {"1-1": 1} and kq["chua_luu"] == [], kq)
kiem("KT05 th_dap_an trước mo_dap_an: 423", loi(goi("th_dap_an", {"token": A, "so": 1}), 423))
kiem("KT05 th_qt_tong_hop trước mo_dap_an: 423", loi(goi("th_qt_tong_hop", {"token": QT, "so": 1, "luot": 1}), 423))
kq = lenh("khoa")
kiem("KT03 khoa sớm", tot(kq) and kq["nhip"]["tt"] == "khoa", kq)
kiem("KT03 khoa lần hai: 409", loi(lenh("khoa"), 409))
kq = goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 4, "tra_loi": BAI1})
kiem("KT04 trong ân hạn sau khi khóa: vẫn nhận", tot(kq) and kq["pb_nhan"] == 4, kq)
toi(31)
kq = goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 5, "tra_loi": BAI1})
kiem("KT04 quá ân hạn: 423 đã khóa", loi(kq, 423) and "khóa" in kq.get("loi", ""), kq)
kq = lenh("gia_han", phut=1)
kiem("KT09 gia_han mở lại lượt vừa khóa", tot(kq) and kq["nhip"]["tt"] == "lam", kq)
kiem("KT09 lưu được sau gia hạn", tot(goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 6, "tra_loi": BAI1})))
lenh("khoa")
kq = lenh("mo_luot_2", phut=15)
kiem("KT03 mo_luot_2", tot(kq) and (kq["nhip"]["luot"], kq["nhip"]["tt"]) == (2, "lam"), kq)
kq = goi("th_luu", {"token": A, "so": 1, "luot": 1, "pb": 7, "tra_loi": BAI1})
kiem("KT04 lượt 1 khi đã sang lượt 2: 423 đã khóa", loi(kq, 423) and "khóa" in kq.get("loi", ""), kq)
BAI2 = bai_ngau(R, "TH1")
kiem("KT04 lưu lượt 2", tot(goi("th_luu", {"token": A, "so": 1, "luot": 2, "pb": 1, "tra_loi": BAI2})))

# ---------------- KT07 thiết bị B
kq = goi("th_vao", {"ma_hv": "HVG001", "ma_vao": MA_VAO})
kiem("KT07 th_vao thiết bị B không ngắt A", tot(kq) and "ngat" not in goi("th_tt", {"token": A}), kq)
B = goi("th_xac_nhan", {"ma_hv": "HVG001", "ma_vao": MA_VAO, "thiet_bi": TB_B}).get("token")
kq = goi("th_tt", {"token": A})
kiem("KT07 th_xac_nhan thiết bị B ngắt A", B and kq.get("ngat") == "Bài đã chuyển sang thiết bị khác", kq)
kiem("KT07 th_luu của A: 410", loi(goi("th_luu", {"token": A, "so": 1, "luot": 2, "pb": 9, "tra_loi": BAI2}), 410))
kiem("KT07 th_goi của A: 410", loi(goi("th_goi", {"token": A}), 410))
kiem("KT10 th_phim token bị ngắt: 401", anh(A, 1)[0] == 401)
kq = goi("th_goi", {"token": B})
kiem("KT07 thiết bị B nhận bài đã lưu của A", tot(kq) and kq["bai"].get("1-1", {}).get("pb") == 6 and kq["bai"].get("1-2", {}).get("pb") == 1, kq)

# ---------------- KT05 đáp án
lenh("khoa")
kq = lenh("mo_dap_an")
kiem("KT03 mo_dap_an", tot(kq) and kq["nhip"]["tt"] == "dap_an", kq)
kq = goi("th_dap_an", {"token": B, "so": 1})
kiem("KT05 th_dap_an phim 1: khóa không điểm, ghi chú giảng, hai bài",
     tot(kq) and set(kq["khoa"]) == {"a", "b", "c", "d"} and kq["giang"] == {"a": "Ghi chú giảng giả TH1"}
     and kq["bai"]["1"]["pb"] == 6 and kq["bai"]["2"]["pb"] == 1 and kq["khoa"] == PHIM[0]["khoa_hv"], kq)
kiem("KT05 th_dap_an phim 2 chưa tới: 423", loi(goi("th_dap_an", {"token": B, "so": 2}), 423))
kq = goi("th_qt_tong_hop", {"token": QT, "so": 1, "luot": 1})
kiem("KT05 th_qt_tong_hop: một bài, không mã, không họ tên", tot(kq) and len(kq["bai"]) == 1 and "HVG001" not in json.dumps(kq, ensure_ascii=False)
     and "Học viên giả" not in json.dumps(kq, ensure_ascii=False) and kq["de"]["rong"] == CO["TH1"][0]
     and "tang_a" in kq["chung"] and "barem" not in kq["chung"], kq)
kiem("KT05 th_qt_tong_hop phim 2: 423", loi(goi("th_qt_tong_hop", {"token": QT, "so": 2, "luot": 1}), 423))
kiem("KT05 th_qt_tong_hop thiếu lượt: 400", loi(goi("th_qt_tong_hop", {"token": QT, "so": 1}), 400))
kiem("KT09 gia_han sau mo_dap_an: 409", loi(lenh("gia_han", phut=1), 409))
kq = lenh("sang_phim")
kiem("KT03 sang_phim: (2, 1, cho)", tot(kq) and (kq["nhip"]["so"], kq["nhip"]["luot"], kq["nhip"]["tt"]) == (2, 1, "cho"), kq)
kiem("KT05 phim 1 vẫn xem được đáp án sau khi sang phim 2", tot(goi("th_dap_an", {"token": B, "so": 1})))

# ---------------- hết giờ tự khóa
lenh("bat_dau", phut=1)
toi(61)
kq = goi("th_tt", {"token": B})
kiem("KT03 hết giờ: th_tt báo đã khóa", tot(kq) and kq["nhip"]["tt"] == "khoa", kq)
kiem("KT03 khoa khi lượt đã hết giờ: 409", loi(lenh("khoa"), 409))
kiem("KT04 hết giờ nhưng còn ân hạn 30 giây: vẫn nhận", tot(goi("th_luu", {"token": B, "so": 2, "luot": 1, "pb": 1, "tra_loi": bai_ngau(R, "TH2")})))
toi(31)
kiem("KT04 quá hạn + ân hạn: 423", loi(goi("th_luu", {"token": B, "so": 2, "luot": 1, "pb": 2, "tra_loi": bai_ngau(R, "TH2")}), 423))
kiem("KT03 mo_luot_2 sau khi hết giờ", tot(lenh("mo_luot_2", phut=1)))

# ---------------- KT08 đếm sai
kq = [goi("th_vao", {"ma_hv": "HVG002", "ma_vao": "x"}) for _ in range(10)]
kiem("KT08 mã vào sai 10 lần: 10 lần 403", all(loi(x, 403) for x in kq), [x.get("ma") for x in kq])
kiem("KT08 lần 11: 429", loi(goi("th_vao", {"ma_hv": "HVG002", "ma_vao": MA_VAO}), 429))
kiem("KT08 người khác không bị khóa theo", tot(goi("th_vao", {"ma_hv": "HVG003", "ma_vao": MA_VAO})))
kq = [goi("th_qt_vao", {"pin": "x"}) for _ in range(5)]
kiem("KT08 PIN sai 5 lần: 403", all(loi(x, 403) for x in kq), [x.get("ma") for x in kq])
kiem("KT08 PIN lần 6 (đúng PIN): 429", loi(goi("th_qt_vao", {"pin": PIN}), 429))
kq = [goi("th_vao", {"ma_hv": f"KHONGCO{i}", "ma_vao": MA_VAO}) for i in range(30)]
kiem("KT08 mã học viên không có 30 lần: 404", all(loi(x, 404) for x in kq), [x.get("ma") for x in kq])
kiem("KT08 lần 31 (mã đúng): 429 theo địa chỉ", loi(goi("th_vao", {"ma_hv": "HVG004", "ma_vao": MA_VAO}), 429))
toi(61)
kiem("KT08 hết 60 giây: PIN đúng vào lại được", tot(goi("th_qt_vao", {"pin": PIN})))
kiem("KT08 hết 60 giây: vào lại được", tot(goi("th_vao", {"ma_hv": "HVG004", "ma_vao": MA_VAO})))

# ---------------- kết thúc buổi 1
kq = lenh("ket_thuc")
kiem("KT03 ket_thuc", tot(kq) and kq["buoi"]["tt"] == "xong", kq)
kiem("KT03 th_vao buổi đã kết thúc: 410", loi(goi("th_vao", {"ma_hv": "HVG005", "ma_vao": MA_VAO}), 410))
kiem("KT04 th_luu buổi đã kết thúc: 423", loi(goi("th_luu", {"token": B, "so": 2, "luot": 2, "pb": 1, "tra_loi": bai_ngau(R, "TH2")}), 423))
kiem("KT05 sau kết thúc vẫn xem đáp án phim 1", tot(goi("th_dap_an", {"token": B, "so": 1})))
kiem("KT10 sau kết thúc vẫn tải được phim", anh(B, 1)[0] == 200)

# ---------------- KT12 nạp lại
so_bai = len(cc("cc_th_keo_ve", {"buoi": B1})["bai"])
kq = cc("cc_th_nap", NAP)
kiem("KT12 nạp lại giữ bài", tot(kq) and kq["canh_bao"] == [] and len(cc("cc_th_keo_ve", {"buoi": B1})["bai"]) == so_bai, kq)
DOI = json.loads(json.dumps(NAP))
DOI["buoi"][0]["phim"] = ["TH3", "TH2", "TH1"]
kiem("KT12 đổi phim của buổi đã có bài: 409", loi(cc("cc_th_nap", DOI), 409))
DOI["ep"] = True
kiem("KT12 đổi phim với ep: chạy", tot(cc("cc_th_nap", DOI)))
kiem("KT12 trả lại phim cũ với ep", tot(cc("cc_th_nap", {**NAP, "ep": True})))

# ---------------- KT11 buổi giả 70 học viên
kq = lenh("chon_buoi", buoi=B2)
kiem("KT11 chọn buổi 2 sau khi buổi 1 kết thúc", tot(kq) and kq["buoi"]["ma"] == B2, kq)
MV2 = lenh("mo_vao")["buoi"]["ma_vao"]


def vao(h):
    x = goi("th_xac_nhan", {"ma_hv": h["ma_hv"], "ma_vao": MV2, "thiet_bi": secrets.token_hex(8)})
    return x.get("token")


with ThreadPoolExecutor(20) as ex:
    TK = list(ex.map(vao, HV))
kiem("KT11 70 học viên vào cùng lúc", all(TK) and len(set(TK)) == 70, sum(1 for t in TK if not t))


def luu_all(ds, so, luot):
    def mot(t):
        return goi("th_luu", {"token": t, "so": so, "luot": luot, "pb": 1, "tra_loi": bai_ngau(random.Random(t + str(so) + str(luot)), DS_PHIM[so - 1])})
    with ThreadPoolExecutor(20) as ex:
        return list(ex.map(mot, ds))


ok11 = True
for so in (1, 2, 3):
    lenh("bat_dau", phut=10)
    a = luu_all(TK[:35], so, 1)
    cl = len(qt_tt()["chua_luu"])
    b = luu_all(TK[35:], so, 1)
    lenh("khoa")
    lenh("mo_luot_2", phut=15)
    c = luu_all(TK, so, 2)
    lenh("khoa")
    lenh("mo_dap_an")
    d = [goi("th_dap_an", {"token": t, "so": so}) for t in TK[:3]]
    ok = all(tot(x) for x in a + b + c + d) and cl == 35
    kiem(f"KT11 phim {so}: 70 bài lượt 1, 70 bài lượt 2, còn 35 người chưa lưu giữa lượt", ok, (cl, [x for x in a + b + c + d if not tot(x)][:3]))
    ok11 &= ok
    if so < 3:
        lenh("sang_phim")
kq = qt_tt()
kiem("KT11 th_qt_tt đếm đủ 6 × 70 bài", tot(kq) and kq["dem"]["nhan"] == {f"{s}-{l}": 70 for s in (1, 2, 3) for l in (1, 2)}, kq.get("dem"))
kiem("KT11 cc_th_keo_ve buổi 2: 420 bài", len(cc("cc_th_keo_ve", {"buoi": B2})["bai"]) == 420)
kq = goi("th_qt_tong_hop", {"token": QT, "so": 3, "luot": 2})
kiem("KT11 th_qt_tong_hop phim 3 lượt 2: 70 bài", tot(kq) and len(kq["bai"]) == 70, kq)
kiem("KT03 sang_phim sau phim 3: 409", loi(lenh("sang_phim"), 409))
lenh("ket_thuc")

# ---------------- KT06 quét mọi trả lời
cam = [(i, c) for i, x in enumerate(TL) for c in quet_cam(x)]
kiem(f"KT06 {len(TL)} trả lời không có điểm, mức trừ, mã thẻ, mã kho, barem", not cam, cam[:5])

# ---------------- KT13 tách biệt app thi
src = sql("""select n.nspname || '.' || p.proname ten, p.prosrc s from pg_proc p join pg_namespace n on n.oid = p.pronamespace
             where n.nspname = 'th' or (n.nspname = 'public' and (p.proname like 'th\\_%' or p.proname like 'cc\\_th\\_%' or p.proname like 'kiem\\_th\\_%'))""")
dung = [x["ten"] for x in src if any(t in x["s"] for t in ("xq.gio", "xq.khoa_chung", "xq.dem_sai", "xq.ghi", "xq.bai", "xq.buoi", "xq.tick"))]
kiem("KT13 hàm thực hành không dùng đồng hồ, khóa chung, bảng của app thi", not dung and len(src) > 20, dung)
lech_xq = sql("select xq.gio() - extract(epoch from now()) d")[0]["d"]
toi(5000)
lech_xq2 = sql("select xq.gio() - extract(epoch from now()) d")[0]["d"]
kiem("KT13 đồng hồ giả của th không đổi xq.gio()", abs(lech_xq2 - lech_xq) < 2, (lech_xq, lech_xq2))
cc("kiem_th_gio", {"tha": True})

# ---------------- dọn
kiem("KT12 cc_th_xoa thiếu tham số: 400", loi(cc("cc_th_xoa", {}), 400))
cc("cc_th_xoa", {"ho_ten": True})
kiem("KT12 cc_th_xoa ho_ten: không còn họ tên", all(h["ho_ten"] is None for h in cc("cc_th_keo_ve")["hoc_vien"]))
cc("kiem_th_xoa_het")
r = sql("select (select count(*) from th.bai) + (select count(*) from th.token) + (select count(*) from th.buoi) + (select count(*) from th.cau_hinh) n")[0]
kiem("dọn: lược đồ th sạch", r["n"] == 0, r)
xq_sau = sql("select (select count(*) from xq.bai) b, (select count(*) from xq.su_kien) s, (select count(*) from xq.thi_sinh) t, (select ma_buoi from xq.buoi where id = 1) m")[0]
kiem("KT13 bảng app thi không đổi (bài, sự kiện, thí sinh, mã buổi)", xq_sau == xq_truoc, (xq_truoc, xq_sau))

print(f"đạt {dat}/{tong}")
sys.exit(0 if dat == tong else 1)
