"""Phép kiểm gói O2 + O3 trên dự án thử: hàm thí sinh, giám thị, quản lý, công cụ (0002–0004).
Dùng: python -X utf8 kiem_ham.py        (in "đạt x/y"; xóa và nạp lại dữ liệu kiểm của dự án thử, đồng hồ giả qua kiem_gio)
Gọi hàm qua REST như trình duyệt (khóa công khai) và như công cụ laptop (khóa bí mật). Đề giả: kiem_online/de_gia."""
import copy
import json
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parent / "cong_cu_online"))
from du_an import DuAn  # noqa: E402
import nap_gia  # noqa: E402
import phan2  # noqa: E402
import cham  # noqa: E402

da = DuAn("thu")
da.chan_thu_xq()
T0 = 1_900_000_000.0
GT_PIN, QL_PIN = "12345678", "QL12345678"
DAT = TONG = 0
LOG = []          # mọi trả lời của hàm gọi bằng khóa công khai (quét lộ khóa)
CH = json.loads((DAY / "de_gia" / "chung.json").read_text(encoding="utf-8-sig"))
RNG = random.Random(2627)


def kiem(ten, ok, ct=""):
    global DAT, TONG
    TONG += 1
    DAT += bool(ok)
    print(("  đạt  " if ok else "  HỎNG ") + ten + (f"   [{str(ct)[:300]}]" if not ok and ct != "" else ""), flush=True)


def R(ten, d=None):
    """Hàm gọi bằng khóa công khai."""
    ma, _, kq = da.rpc(ten, d)
    LOG.append(json.dumps(kq, ensure_ascii=False))
    return kq if ma == 200 else {"_http": ma, "kq": kq}


def S(ten, d=None):
    ma, _, kq = da.rpc(ten, d, khoa="bi_mat")
    return kq if ma == 200 else {"_http": ma, "kq": kq}


def gio(t):
    S("kiem_gio", {"dong": T0 + t})


def gio_abs(x):
    S("kiem_gio", {"dong": x})


def st():
    return S("kiem_trang_thai")


def bai(hv):
    return next((b for b in st()["bai"] if b["ma_hv"] == hv), None)


def evs(loai=None):
    e = [x["e"] for x in sorted(st()["su_kien"], key=lambda x: x["n"])]
    return [x for x in e if loai is None or x["loai"] == loai]


def ok_(j):
    return isinstance(j, dict) and "ma" not in j and "_http" not in j


def loi(j, ma, sub=None):
    return isinstance(j, dict) and j.get("ma") == ma and (sub is None or sub in j.get("loi", ""))


def rel(x):
    return x - T0


# ---------------------------------------------------------------- bài làm ngẫu nhiên
def tl1(rng, rong=1000, cao=1250):
    gh = CH["gioi_han"]
    ra = {"a": {o["id"]: rng.choice(o["lua_chon"])[0] for o in CH["tang_a"] if rng.random() < 0.8},
          "b": [{"x": round(rng.uniform(0, rong), 2), "y": round(rng.uniform(0, cao), 2), "nhan": rng.choice(CH["nhan_dau"])[0]}
                for _ in range(rng.randint(0, gh["so_dau"]))],
          "c": {"chua_tra_loi": [x[0] for x in rng.sample(CH["chua_tra_loi"], rng.randint(0, gh["so_chua_tra_loi"]))]},
          "d": {"viec": [x[0] for x in rng.sample(CH["viec"], rng.randint(0, gh["so_viec"]))],
                "ket_luan": "".join(rng.choice("abcdế ơưđ.") for _ in range(rng.randint(0, 120)))}}
    if rng.random() < 0.8:
        ra["c"]["van_de"] = rng.choice(CH["van_de"])[0]
    if rng.random() < 0.8:
        ra["c"]["tin_cay"] = rng.choice(CH["tin_cay"])[0]
    return ra


def tl_nho(rng):
    """Bài làm hợp lệ không có dấu trên phim (an toàn cho mọi kích thước ảnh)."""
    x = tl1(rng)
    x["b"] = []
    return x


def tl_cau(de2):
    return {c["id"]: RNG.choice(c["phuong_an"])[0] for c in de2["cau"]}


def tl_lt(lt):
    return {c["id"]: RNG.choice(c["phuong_an"])[0] for c in lt["cau"]}


# ---------------------------------------------------------------- người dùng
TOK, TAM = {}, {}
G = G2 = Q = None


def vao(hv, may, ma_vao, dung=True, tb=None):
    j = R("ts_vao", {"may": may, "ma_hv": hv, "ma_vao": ma_vao, **({"thiet_bi": tb} if tb else {})})
    if not ok_(j):
        return j
    x = R("ts_xac_nhan", {"token": j["token"], "dung": dung, **({"thiet_bi": tb} if tb else {})})
    TAM[hv] = j["token"]
    if ok_(x) and x.get("token"):
        TOK[hv] = x["token"]
    return x


def luu(hv, phan, pb, tl, **kw):
    d = {"token": TOK[hv], "pb": pb, "tra_loi": tl, "luc_uoc": kw.pop("luc_uoc", 1.0)}
    if phan is not None:
        d["phan"] = phan
    d.update(kw)
    return R("ts_luu", d)


def gt(lenh, **kw):
    return R("gt_lenh", {"token": G, "lenh": lenh, **kw})


def ql(lenh, **kw):
    return R("ql_lenh", {"token": Q, "lenh": lenh, **kw})


def ma_vao_hien():
    return R("gt_tt", {"token": G})["dot_hien"]["ma_vao"]


def tt_ts(hv, **kw):
    return R("ts_tt", {"token": TOK[hv], **kw})


def ban_dau_dot(k):
    """Hạn han0, han, han2 của đợt k theo kiem_trang_thai."""
    r = next(x for x in st()["dot_tt"] if x["so"] == k)
    return r


def gia_han_mong(b, g, them):
    """Hạn của bài sau gia hạn them giây lúc g, theo O0 17.1 (độc lập với SQL): dời mốc của phần đang làm và mọi phần sau;
    đang ở ân hạn hay sau mốc cuối thì chỉ dời mốc cuối (han luôn dời)."""
    r = dict(b)
    if b["han0"] is not None and g < b["han0"]:
        loai = "han0"; r["han0"] += them; r["han2"] += them
    elif g < b["han2"]:
        loai = "han2"; r["han2"] += them
    else:
        loai = "han"
    r["han"] += them
    return loai, r


def gan(a, b, dung=0.002):
    return a is not None and b is not None and abs(a - b) <= dung


# ================================================================ các nhóm phép kiểm
def thiet_lap():
    print("== Thiết lập: xóa, nạp đề giả, đặt PIN")
    S("kiem_xoa_het")
    kq = nap_gia.nap(da)
    kiem("cc_nap: ok và đếm đúng (đợt, đề, thí sinh, cau_dao, cau_phim)",
         ok_(kq) and kq["so"] == {"dot": 5, "de": 3, "thi_sinh": 19, "cau_dao": 76, "cau_phim": 15}, kq)
    for vai, pin in (("giam_thi", GT_PIN), ("quan_ly", QL_PIN)):
        kiem(f"cc_dat_pin {vai}", ok_(S("cc_dat_pin", {"vai": vai, "pin": pin})))
    kiem("cc_dat_pin: vai lạ và PIN rỗng bị từ chối", loi(S("cc_dat_pin", {"vai": "cham", "pin": "x"}), 400)
         and loi(S("cc_dat_pin", {"vai": "giam_thi", "pin": ""}), 400))
    # bảng quyền (KO02)
    ma, kq = da.sql("""select p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace
        where n.nspname in ('public','xq') and p.prorettype <> 'event_trigger'::regtype
          and has_function_privilege('anon', p.oid, 'execute') order by 1""")
    mong = sorted(["ts_vao", "ts_xac_nhan", "ts_tt", "ts_goi", "ts_phim", "ts_san_sang", "ts_luu", "ts_su_kien", "nv_vao",
                   "gt_tt", "gt_lenh", "ql_tt", "ql_den_muon", "ql_danh_sach", "ql_nhat_ky", "ql_lenh"])
    thuc = sorted(x["proname"] for x in kq) if ma in (200, 201) else kq
    kiem("KO02 hàm anon chạy được đúng 16 hàm của bảng O0 3.3", thuc == mong, thuc)
    ma, kq = da.sql("""select p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace
        where n.nspname in ('public','xq') and p.prorettype <> 'event_trigger'::regtype
          and has_function_privilege('authenticated', p.oid, 'execute') order by 1""")
    kiem("KO02 hàm authenticated chạy được: rỗng", kq == [], kq)
    ma, kq = da.sql("""select p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace
        where n.nspname = 'public' and (p.proname like 'cc\\_%' or p.proname like 'kiem\\_%')
          and not has_function_privilege('service_role', p.oid, 'execute')""")
    kiem("KO02 cc_*, kiem_* chạy được bằng khóa bí mật", kq == [], kq)
    bi = [h for h in ("cc_nap", "cc_nap_phim", "cc_dat_pin", "cc_keo_ve", "cc_lam_moi", "cc_xoa_ho_ten")
          if da.rpc(h, {})[0] == 200]
    kiem("cc_* bằng khóa công khai bị từ chối", not bi, bi)


def dang_nhap():
    global G, G2, Q
    print("== nv_vao")
    gio(0)
    j = R("nv_vao", {"vai": "cham", "pin": "x"})
    kiem("nv_vao: vai laptop bị từ chối", loi(j, 400, "chỉ dùng trên laptop"), j)
    kiem("nv_vao: vai lạ", loi(R("nv_vao", {"vai": "x", "pin": "1"}), 400, "Vai không hợp lệ"))
    j = R("nv_vao", {"vai": "giam_thi", "pin": GT_PIN, "ten": "GT1"})
    kiem("nv_vao giám thị đúng PIN", ok_(j) and j["vai"] == "giam_thi" and j["ten"] == "GT1" and j["token"], j)
    G = j["token"]
    G2 = R("nv_vao", {"vai": "giam_thi", "pin": GT_PIN, "ten": "GT2"})["token"]
    Q = R("nv_vao", {"vai": "quan_ly", "pin": QL_PIN, "ten": "QL"})["token"]
    kiem("giám thị không dùng hàm quản lý (403)", loi(R("ql_tt", {"token": G}), 403), R("ql_tt", {"token": G}))
    kiem("không token: 401", loi(R("gt_tt", {}), 401) and loi(R("ql_tt", {"token": "x"}), 401))
    kiem("quản lý dùng được gt_tt", ok_(R("gt_tt", {"token": Q})))
    j = R("gt_tt", {"token": G})
    kiem("gt_tt: khung chính (dots, luoi 27 máy, nguong_roi_giay, keo_dai, san_sang)",
         ok_(j) and len(j["dots"]) == 5 and len(j["luoi"]) == 27 and j["nguong_roi_giay"] == 30 and j["keo_dai"] == []
         and j["san_sang"] is None and j["dots"][0]["co_lt"] and not j["dots"][1]["co_lt"] and not j["dots"][2]["co_phan_2"], str(j)[:300])
    j = R("ql_tt", {"token": Q})
    kiem("ql_tt: dots, canh_bao, so_bai", ok_(j) and len(j["dots"]) == 5 and j["so_bai"] == 0 and j["dots"][0]["lt"] == "LT1", str(j)[:300])
    kiem("ql_danh_sach nhóm 1: 8 người, theo máy", ok_(R("ql_danh_sach", {"token": Q, "nhom": 1}))
         and len(R("ql_danh_sach", {"token": Q, "nhom": 1})["ds"]) == 8)
    kiem("thân quá 64 KB: 413", loi(R("ts_vao", {"may": "01", "x": "a" * 70000}), 413))


def dot1_vao():
    print("== Đợt 1 (bật lý thuyết): công tắc, mở vào, vào, xác nhận, gói, phim, sẵn sàng, Bắt đầu")
    gio(0)
    kiem("ts_tt không token: chưa có đợt", ok_(R("ts_tt", {})) and R("ts_tt", {})["dot"] is None)
    kiem("ts_vao trước Mở vào: 423", loi(R("ts_vao", {"may": "01", "ma_hv": "HVK101", "ma_vao": "000000"}), 423, "Đợt chưa mở"))
    kiem("KO14 dat_lt đợt không có lt: 409", loi(gt("dat_lt", dot=2, bat=True), 409, "chưa gán đề lý thuyết"), gt("dat_lt", dot=2, bat=True))
    kiem("dat_lt đợt 1 bật", ok_(gt("dat_lt", dot=1, bat=True)))
    kiem("dat_lt thiếu bat: 400", loi(gt("dat_lt", dot=1), 400))
    kiem("gt_tt: lt_bat đợt 1", R("gt_tt", {"token": G})["dots"][0]["lt_bat"] is True)
    kiem("dat_lt tắt rồi bật lại", ok_(gt("dat_lt", dot=1, bat=False)) and ok_(gt("dat_lt", dot=1, bat=True)))
    kiem("quyền điều khiển: máy giám thị khác bị chặn (can_nhan_dk)",
         (lambda j: loi(j, 409) and j.get("can_nhan_dk") is True)(R("gt_lenh", {"token": G2, "lenh": "mo_vao", "dot": 1, "tu": "chua_mo"})))
    gio(100)
    kiem("mo_vao sai trạng thái (tu): 409", loi(gt("mo_vao", dot=1, tu="mo_vao"), 409, "bấm đúp"))
    kiem("mo_vao đợt 1", ok_(gt("mo_vao", dot=1, tu="chua_mo")))
    kiem("mo_vao lần hai (bấm đúp): 409", loi(gt("mo_vao", dot=1, tu="chua_mo"), 409))
    kiem("mo_vao đợt 2 khi đợt 1 mở: 409", loi(gt("mo_vao", dot=2, tu="chua_mo"), 409, "Còn một đợt khác"))
    kiem("KO14 dat_lt sau Mở vào: 409", loi(gt("dat_lt", dot=1, bat=False), 409, "Đợt đã mở"), gt("dat_lt", dot=1, bat=False))
    mv = ma_vao_hien()
    kiem("mã vào 6 chữ số", bool(re.fullmatch(r"\d{6}", mv or "")), mv)
    kiem("ts_tt không token: đợt 1 mo_vao", R("ts_tt", {})["dot"] == {"so": 1, "trang_thai": "mo_vao"})
    # nhập mã
    kiem("ts_vao: số máy sai 400", loi(R("ts_vao", {"may": "99", "ma_hv": "HVK101", "ma_vao": mv}), 400))
    kiem("ts_vao: mã không có 404", loi(R("ts_vao", {"may": "01", "ma_hv": "XXX", "ma_vao": mv}), 404))
    kiem("ts_vao: mã vào sai 403", loi(R("ts_vao", {"may": "01", "ma_hv": "HVK101", "ma_vao": "111111" if mv != "111111" else "222222"}), 403, "Mã vào đợt chưa đúng"))
    j = R("ts_vao", {"may": "01", "ma_hv": "hvk101 ", "ma_vao": mv})
    kiem("ts_vao đúng (chữ thường, thừa khoảng trắng): token, họ tên", ok_(j) and j["ma_hv"] == "HVK101" and "Thí sinh giả" in j["ho_ten"], j)
    kiem("KO04 ts_goi bằng token tạm (chưa Đúng là tôi): 401", loi(R("ts_goi", {"token": j["token"]}), 401))
    kiem("ts_phim bằng token tạm: PT401", da.rest("rpc/ts_phim", "cong_khai", "POST", {"token": j["token"], "cau": ""},
                                                  {"Accept": "application/octet-stream"}, tho=True)[0] == 401)
    x = R("ts_xac_nhan", {"token": j["token"], "dung": False})
    kiem("ts_xac_nhan dung=false: huy", x == {"trang_thai": "huy"}, x)
    kiem("token tạm dùng một lần: xác nhận lại 401", loi(R("ts_xac_nhan", {"token": j["token"], "dung": True}), 401))
    x = vao("HVK101", "01", mv)
    kiem("HVK101 máy 01: da_vao", ok_(x) and x["trang_thai"] == "da_vao" and x["token"], x)
    kiem("máy 01 có người: người khác 409", loi(R("ts_vao", {"may": "01", "ma_hv": "HVK102", "ma_vao": mv}), 409, "Máy 01 đang có người làm"))
    for hv, may in (("HVK102", "02"), ("HVK103", "03"), ("HVK104", "04"), ("HVK105", "05")):
        x = vao(hv, may, mv)
        kiem(f"{hv} máy {may}: da_vao", ok_(x) and x["trang_thai"] == "da_vao", x)
    t = tt_ts("HVK101")
    kiem("ts_tt (da_vao): phan null, co_lt, co_phan_2, chưa sẵn sàng", ok_(t) and t["bai"]["phan"] is None and t["bai"]["co_lt"] is True
         and t["bai"]["co_phan_2"] is True and t["bai"]["san_sang"] is False and t["bai"]["thu_tu"] == [0, 2, 1] and t["dot"]["trang_thai"] == "mo_vao" and "de" not in t, t)
    # tiếp tục cùng máy: ts_tiep, token cũ hết hiệu lực
    cu = TOK["HVK101"]
    x = vao("HVK101", "01", mv)
    kiem("vào lại cùng máy: ts_tiep, token mới", ok_(x) and x["trang_thai"] == "da_vao" and TOK["HVK101"] != cu, x)
    kiem("KO04 token cũ (sau ts_tiep): ts_goi 401, ts_tt 401, ts_luu 401", loi(R("ts_goi", {"token": cu}), 401)
         and loi(R("ts_tt", {"token": cu}), 401) and loi(R("ts_luu", {"token": cu, "pb": 1, "tra_loi": {}}), 401))
    # gói, phim
    g = R("ts_goi", {"token": TOK["HVK101"]})
    kiem("ts_goi: de, de2 (5 câu), lt (20 câu), phim 6 mục không có tên tệp",
         ok_(g) and g["de"]["rong"] == 1000 and len(g["de2"]["cau"]) == 5 and len(g["lt"]["cau"]) == 20
         and g["phim"][0] == "" and sorted(g["phim"][1:]) == ["f1", "f2", "f3", "f4", "f5"], str(g)[:200])
    kiem("ts_goi: câu phần 2 chỉ có id, cau_dan, rong, cao, phuong_an; câu lý thuyết chỉ id, cau_dan, phuong_an",
         all(set(c) == {"id", "cau_dan", "rong", "cao", "phuong_an"} for c in g["de2"]["cau"])
         and all(set(c) == {"id", "cau_dan", "phuong_an"} for c in g["lt"]["cau"]))
    kiem("ts_goi: de có khối chung, không barem, không mau_thuan", "chung" in g["de"] and "barem" not in g["de"]["chung"]
         and "mau_thuan" not in g["de"]["chung"])
    for c in ("", "f1", "f5"):
        ma, h, nd = da.rest("rpc/ts_phim", "cong_khai", "POST", {"token": TOK["HVK101"], "cau": c}, {"Accept": "application/octet-stream"}, tho=True)
        kiem(f"ts_phim cau='{c}': byte PNG", ma == 200 and nd[:8] == b"\x89PNG\r\n\x1a\n" and "octet-stream" in h.get("Content-Type", ""), (ma, nd[:20]))
    for c in ("zz", "../x", "F1", "f1 ", "a" * 13):
        ma, _, nd = da.rest("rpc/ts_phim", "cong_khai", "POST", {"token": TOK["HVK101"], "cau": c}, {"Accept": "application/octet-stream"}, tho=True)
        kiem(f"KO04 ts_phim cau lạ {c!r}: 404", ma == 404, ma)
    kiem("KO04 ts_phim token người khác (token bịa): 401", da.rest("rpc/ts_phim", "cong_khai", "POST", {"token": "bia", "cau": ""},
         {"Accept": "application/octet-stream"}, tho=True)[0] == 401)
    # sẵn sàng, Bắt đầu
    for hv in ("HVK101", "HVK102", "HVK103", "HVK104"):
        kiem(f"ts_san_sang {hv}", R("ts_san_sang", {"token": TOK[hv], "so_phim": 6}) == {"ok": True})
    kiem("ts_san_sang token lạ: 401", loi(R("ts_san_sang", {"token": "bia"}), 401))
    kiem("gt_tt: san_sang {so: 4, co_nguoi: 5}", R("gt_tt", {"token": G})["san_sang"] == {"so": 4, "co_nguoi": 5})
    gio(150)
    j = gt("bat_dau", dot=1, tu="mo_vao")
    kiem("bat_dau khi còn máy chưa sẵn sàng: 409 chua_san_sang ['05'] + can_xac_nhan", loi(j, 409) and j.get("chua_san_sang") == ["05"]
         and j.get("can_xac_nhan") is True, j)
    kiem("bat_dau sai tu: 409", loi(gt("bat_dau", dot=1, tu="chua_mo"), 409, "bấm đúp"))
    kiem("ts_san_sang HVK105", R("ts_san_sang", {"token": TOK["HVK105"], "so_phim": 6}) == {"ok": True})
    kiem("ts_luu trước Bắt đầu: 423 Chưa bắt đầu", loi(luu("HVK101", 1, 1, tl1(RNG)), 423, "Chưa bắt đầu"))
    gio(200)
    kiem("bat_dau đợt 1", ok_(gt("bat_dau", dot=1, tu="mo_vao")))
    d1 = ban_dau_dot(1)
    kiem("KO13 mốc đợt nối tiếp: han0 = t0+960, han2 = han0+480, han = han2+600 (han là mốc cuối)",
         gan(d1["han0"], T0 + 200 + 960) and gan(d1["han2"], T0 + 200 + 1440) and gan(d1["han"], T0 + 200 + 2040), d1)
    b = bai("HVK101")
    kiem("bài da_vao chuyển dang_lam kèm ba hạn", b["tt"] == "dang_lam" and gan(b["han0"], d1["han0"]) and gan(b["han"], d1["han"]) and gan(b["han2"], d1["han2"]), b)
    ev = [e for e in evs("bat_dau")][-1]
    kiem("sự kiện bat_dau có dot, han0, han, han2, ai", {"dot", "han0", "han", "han2", "ai"} <= set(ev), ev)
    j = R("gt_tt", {"token": G})
    h, m1 = j["dot_hien"], next(m for m in j["luoi"] if m["may"] == "01")
    kiem("gt_tt: dot_hien có thu_tu [0, 2, 1], giay_lt, giay_phan_2, giay_lam của đợt; dòng lưới máy 01 có thu_tu",
         h["thu_tu"] == [0, 2, 1] and (h["giay_lt"], h["giay_phan_2"], h["giay_lam"]) == (960, 480, 600) and m1["thu_tu"] == [0, 2, 1], (h, m1))


def dot1_vao_muon():
    print("== Đợt 1: vào muộn, khác nhóm, đổi máy, từ chối")
    mv = ma_vao_hien()
    gio(210)
    x = vao("HVK106", "06", mv)
    kiem("vào muộn (sau Bắt đầu, chưa nhập mã trước): cho_duyet", ok_(x) and x["trang_thai"] == "cho_duyet", x)
    kiem("ts_luu khi chờ duyệt: 409 Chờ giám thị duyệt", loi(luu("HVK106", 1, 1, {}), 409, "Chờ giám thị duyệt"))
    t = tt_ts("HVK106")
    kiem("ts_tt khi chờ duyệt: bai.trang_thai cho_duyet", ok_(t) and t["bai"] == {"trang_thai": "cho_duyet"}, t)
    gio(215)
    x2 = vao("HVK201", "10", mv)
    x3 = vao("HVK001", "11", mv)
    kiem("khác nhóm (nhóm 2, nhóm 0): cho_duyet", x2.get("trang_thai") == "cho_duyet" and x3.get("trang_thai") == "cho_duyet", (x2, x3))
    j = R("gt_tt", {"token": G})
    yc = {y["ma_hv"]: y for y in j["yeu_cau"]}
    kiem("gt_tt.yeu_cau: 3 yêu cầu, đúng loại", set(yc) == {"HVK106", "HVK201", "HVK001"} and yc["HVK106"]["loai"] == "vao_muon"
         and yc["HVK201"]["loai"] == "khac_nhom", j["yeu_cau"])
    gio(220)
    kiem("duyet vào muộn HVK106 (giờ chung)", ok_(gt("duyet", yeu_cau=yc["HVK106"]["id"], dong_y=True)))
    kiem("duyet lại yêu cầu đã xử lý: 409", loi(gt("duyet", yeu_cau=yc["HVK106"]["id"], dong_y=True), 409, "đã được xử lý"))
    kiem("duyet khác nhóm HVK201 (giờ riêng)", ok_(gt("duyet", yeu_cau=yc["HVK201"]["id"], dong_y=True, gio_rieng=True)))
    kiem("duyet HVK001 (nhóm 0)", ok_(gt("duyet", yeu_cau=yc["HVK001"]["id"], dong_y=True)))
    d1 = ban_dau_dot(1)
    b6, b2, b0 = bai("HVK106"), bai("HVK201"), bai("HVK001")
    kiem("vào muộn giờ chung: ba hạn của đợt", gan(b6["han0"], d1["han0"]) and gan(b6["han"], d1["han"]) and gan(b6["han2"], d1["han2"]), b6)
    kiem("vào muộn giờ riêng: han0 = g+960, han2 = +480, han = +600 (nối tiếp từ g)",
         gan(b2["han0"], T0 + 220 + 960) and gan(b2["han2"], T0 + 220 + 1440) and gan(b2["han"], T0 + 220 + 2040), b2)
    t = tt_ts("HVK106")
    kiem("HVK106 sau duyệt: dang_lam (token cũ dùng tiếp), phan 0", ok_(t) and t["bai"]["trang_thai"] == "dang_lam" and t["bai"]["phan"] == 0, t)
    # từ chối
    gio(240)
    x = vao("HVK108", "08", mv)
    y = next(z for z in R("gt_tt", {"token": G})["yeu_cau"] if z["ma_hv"] == "HVK108")
    kiem("duyet từ chối", ok_(gt("duyet", yeu_cau=y["id"], dong_y=False)))
    t = tt_ts("HVK108") if "HVK108" in TOK else R("ts_tt", {"token": x["token"]})
    kiem("sau từ chối: ts_tt lenh ngat", ok_(t) and t.get("lenh") == "ngat", t)
    kiem("sau từ chối: ts_luu 409", loi(R("ts_luu", {"token": x["token"], "pb": 1, "tra_loi": {}}), 409))
    # vào lại và được duyệt
    gio(250)
    x = vao("HVK108", "08", mv)
    y = next(z for z in R("gt_tt", {"token": G})["yeu_cau"] if z["ma_hv"] == "HVK108")
    kiem("HVK108 vào lại, duyệt", x.get("trang_thai") == "cho_duyet" and ok_(gt("duyet", yeu_cau=y["id"], dong_y=True)))
    # đổi máy
    gio(230)
    x = vao("HVK107", "07", mv)
    y = next(z for z in R("gt_tt", {"token": G})["yeu_cau"] if z["ma_hv"] == "HVK107")
    gt("duyet", yeu_cau=y["id"], dong_y=True)
    cu = TOK["HVK107"]
    x = vao("HVK107", "09", mv)
    kiem("đổi máy: ts_vao ở máy khác -> cho_duyet (doi_may)", x.get("trang_thai") == "cho_duyet", x)
    y = next(z for z in R("gt_tt", {"token": G})["yeu_cau"] if z["ma_hv"] == "HVK107")
    kiem("yêu cầu doi_may kèm máy cũ", y["loai"] == "doi_may" and y["may_cu"] == "07" and y["may"] == "09", y)
    kiem("duyet đổi máy", ok_(gt("duyet", yeu_cau=y["id"], dong_y=True)))
    b = bai("HVK107")
    kiem("đổi máy: bài ở máy 09, ls ghi lần đổi", b["may"] == "09" and len(b["ls"]) == 1 and b["ls"][0]["tu"] == "07" and b["ls"][0]["den"] == "09", b)
    kiem("đổi máy: token cũ ts_luu 410", loi(R("ts_luu", {"token": cu, "pb": 1, "tra_loi": {}}), 410, "máy 09"))
    kiem("đổi máy: token cũ ts_tt lenh ngat", R("ts_tt", {"token": cu}).get("lenh") == "ngat")
    kiem("đổi máy: token mới ts_tt chạy", ok_(tt_ts("HVK107")) and tt_ts("HVK107")["may"] == "09")
    j = R("gt_tt", {"token": G})
    luoi = {m["may"]: m for m in j["luoi"]}
    kiem("gt_tt.luoi: máy 07 trống, máy 09 HVK107", luoi["07"]["tt"] == "trong" and luoi["09"]["ma_hv"] == "HVK107", (luoi["07"], luoi["09"]))
    # HVK108 sang máy dự phòng 26
    gio(260)
    x = vao("HVK108", "26", mv)
    y = next(z for z in R("gt_tt", {"token": G})["yeu_cau"] if z["ma_hv"] == "HVK108")
    kiem("HVK108 đổi sang máy dự phòng 26, duyệt", x.get("trang_thai") == "cho_duyet" and ok_(gt("duyet", yeu_cau=y["id"], dong_y=True)))
    kiem("HVK108 ở máy 26", bai("HVK108")["may"] == "26")
    thiet_bi_khac(mv)


def thiet_bi_khac(mv):
    print("== Hai thiết bị cùng mã, cùng máy (0007)")
    hv, may, A, B = "HVK107", "09", "a1" * 8, "b2" * 8
    gio(262)
    kiem("trước khi có thiet_bi: bài cũ thiet_bi null", bai(hv)["thiet_bi"] is None, bai(hv))
    x = vao(hv, may, mv, tb=A)
    kiem("bài cũ (null) + thiet_bi: ts_tiep như cũ, bài ghi thiết bị A", x.get("trang_thai") == "dang_lam" and bai(hv)["thiet_bi"] == A, x)
    cu = TOK[hv]
    x = vao(hv, may, mv, tb=A)
    kiem("cùng thiết bị tải lại: ts_tiep, token mới, token cũ 401", x.get("trang_thai") == "dang_lam" and TOK[hv] != cu
         and loi(R("ts_luu", {"token": cu, "pb": 1, "tra_loi": {}}), 401), x)
    cu = TOK[hv]
    x = vao(hv, may, mv)
    kiem("thiếu thiet_bi (trang cũ): ts_tiep như cũ, thiết bị của bài giữ A", x.get("trang_thai") == "dang_lam" and TOK[hv] != cu and bai(hv)["thiet_bi"] == A, x)
    tkA = TOK[hv]
    n_tiep = len(evs("ts_tiep"))
    kiem("sự kiện ts_tiep có thiet_bi", evs("ts_tiep")[-2]["thiet_bi"] == A and evs("ts_tiep")[-1]["thiet_bi"] is None)
    # B cùng máy: chờ duyệt
    x = vao(hv, may, mv, tb=B)
    tkB = TOK[hv]
    TOK[hv] = tkA
    kiem("thiết bị B cùng mã cùng máy: cho_duyet, không ts_tiep", x.get("trang_thai") == "cho_duyet" and len(evs("ts_tiep")) == n_tiep, x)
    b = bai(hv)
    kiem("bài vẫn token của A, thiết bị A", b["token"] == tkA and b["thiet_bi"] == A, b)
    y = next(z for z in R("gt_tt", {"token": G})["yeu_cau"] if z["ma_hv"] == hv)
    kiem("yêu cầu doi_may cùng máy: may == may_cu == 09", y["loai"] == "doi_may" and y["may"] == may and y["may_cu"] == may, y)
    kiem("sự kiện yc_moi mang thiet_bi B", evs("yc_moi")[-1]["thiet_bi"] == B)
    t = R("ts_tt", {"token": tkB})
    kiem("B chờ: ts_tt bai.trang_thai cho_duyet; ts_luu 409", ok_(t) and t["bai"] == {"trang_thai": "cho_duyet"}
         and loi(R("ts_luu", {"token": tkB, "pb": 1, "tra_loi": {}}), 409), t)
    lt = tl_lt(R("ts_goi", {"token": tkA})["lt"])
    pb = bai(hv)["p0_pb"] + 1
    kiem("trong lúc chờ A vẫn lưu được (phần 0)", ok_(luu(hv, 0, pb, lt)))
    kiem("A ts_tt vẫn chạy, không ngắt", "lenh" not in R("ts_tt", {"token": tkA}))
    # từ chối
    kiem("giám thị từ chối", ok_(gt("duyet", yeu_cau=y["id"], dong_y=False)))
    t = R("ts_tt", {"token": tkB})
    kiem("từ chối: B bị ngắt (Giám thị chưa đồng ý)", t.get("lenh") == "ngat" and "chưa đồng ý" in t.get("ghi_chu", ""), t)
    pb += 1
    kiem("từ chối: A làm tiếp, lưu được, bài vẫn thiết bị A", ok_(luu(hv, 0, pb, lt)) and bai(hv)["thiet_bi"] == A and "lenh" not in R("ts_tt", {"token": tkA}))
    # B vào lại, duyệt
    x = vao(hv, may, mv, tb=B)
    tkB = TOK[hv]
    TOK[hv] = tkA
    y = next(z for z in R("gt_tt", {"token": G})["yeu_cau"] if z["ma_hv"] == hv)
    kiem("B vào lại: cho_duyet, giám thị duyệt", x.get("trang_thai") == "cho_duyet" and ok_(gt("duyet", yeu_cau=y["id"], dong_y=True)), x)
    t = R("ts_tt", {"token": tkA})
    kiem("duyệt: A nhận ngắt 'thiết bị khác'", t.get("lenh") == "ngat" and t.get("ghi_chu") == "Bài đã chuyển sang thiết bị khác", t)
    kiem("duyệt: A ts_luu 410", loi(R("ts_luu", {"token": tkA, "phan": 0, "pb": pb + 1, "tra_loi": lt}), 410))
    TOK[hv] = tkB
    t = tt_ts(hv)
    kiem("duyệt: B ts_tt chạy, bài ghi thiết bị B, vẫn máy 09", ok_(t) and "lenh" not in t and bai(hv)["thiet_bi"] == B and bai(hv)["may"] == may, t)
    kiem("duyệt: B lưu được", ok_(luu(hv, 0, pb + 1, lt)))


def dot1_lt_va_roi():
    print("== Đợt 1: phần lý thuyết, lưu từng phần, rời màn hình (KO11)")
    gio(205)
    t = tt_ts("HVK101")
    d1 = ban_dau_dot(1)
    kiem("ts_tt phần 0 (lý thuyết): han0, han, han2", ok_(t) and t["bai"]["phan"] == 0 and gan(t["bai"]["han0"], d1["han0"]) and t["bai"]["pb0_nhan"] == 0, t)
    g = R("ts_goi", {"token": TOK["HVK101"]})
    lt = tl_lt(g["lt"])
    j = luu("HVK101", 0, 1, lt)
    kiem("ts_luu phần 0 pb 1: nhận", ok_(j) and j["pb_nhan"] == 1 and j["nhan_luc"] is not None, j)
    kiem("ts_luu phần 1 khi lý thuyết còn mở: 423 chưa mở", loi(luu("HVK101", 1, 1, tl1(RNG)), 423, "Phần đọc phim chưa mở"))
    kiem("ts_luu phần 2 chưa mở: 423", loi(luu("HVK101", 2, 1, tl_cau(g["de2"])), 423, "Phần 2 chưa mở"))
    kiem("ts_luu phần lạ: 400", loi(luu("HVK101", 3, 1, {}), 400, "Phần không hợp lệ"))
    kiem("ts_luu phần 0 sai câu: 400 câu lạ", loi(luu("HVK101", 0, 2, {"k99": "p1"}), 400, "không có trong bộ câu"))
    kiem("ts_luu phần 0 sai phương án: 400", loi(luu("HVK101", 0, 2, {"k01": "p9"}), 400, "phương án 'p9' không có trong câu 'k01'"))
    kiem("ts_luu pb = 0: 400 Số bản", loi(luu("HVK101", 0, 0, lt), 400, "Số bản không hợp lệ"))
    kiem("ts_luu pb = 1.5: 400 Số bản", loi(luu("HVK101", 0, 1.5, lt), 400, "Số bản không hợp lệ"))
    kiem("ts_luu pb lặp: trả pb_nhan, không ghi thêm", (lambda n0, j2: ok_(j2) and j2["pb_nhan"] == 1 and len(evs("luu_lt")) == n0)(len(evs("luu_lt")), luu("HVK101", 0, 1, lt)))
    n0 = len(evs("luu_lt"))
    j = luu("HVK101", 0, 1, lt, cuoi=True)
    b = bai("HVK101")
    kiem("ts_luu cuoi=true cùng pb: ghi lại, nhan_cuoi", ok_(j) and b["p0_nhan_cuoi"] is True and len(evs("luu_lt")) == n0 + 1, b)
    ev = evs("luu_lt")[0]
    kiem("sự kiện luu_lt có ma_hv, pb, tra_loi, luc_uoc, cuoi", {"ma_hv", "pb", "tra_loi", "luc_uoc", "cuoi"} <= set(ev), ev)
    # 17.1: phần 2 nhận từ han0 − 5; phần 1 chỉ nhận từ han2 − 5
    g2 = R("ts_goi", {"token": TOK["HVK102"]})
    gio_abs(d1["han0"] - 6)
    kiem("ts_luu phần 2 lúc han0 − 6 (< han0 − 5): 423 chưa mở", loi(luu("HVK102", 2, 1, tl_cau(g2["de2"])), 423, "Phần 2 chưa mở"))
    gio_abs(d1["han0"] - 4)
    j = luu("HVK102", 2, 1, tl_cau(g2["de2"]))
    kiem("ts_luu phần 2 lúc han0 − 4 (≥ han0 − 5): nhận", ok_(j) and j["pb_nhan"] == 1, j)
    kiem("ts_luu phần 1 lúc han0 − 4 (còn xa han2 − 5): 423", loi(luu("HVK102", 1, 1, tl1(RNG)), 423, "Phần đọc phim chưa mở"))
    gio_abs(d1["han2"] - 4)
    j = luu("HVK102", 1, 1, tl1(RNG))
    kiem("ts_luu phần 1 lúc han2 − 4 (≥ han2 − 5): nhận", ok_(j) and j["pb_nhan"] == 1, j)
    # thiếu phan (máy cũ) = phần 1
    j = luu("HVK102", None, 2, tl1(RNG))
    kiem("ts_luu thiếu phan = phần 1", ok_(j) and j["pb_nhan"] == 2, j)
    # sai khuôn bài phần 1: câu lỗi giữ đúng
    j = luu("HVK102", 1, 3, {"a": {"a1": "khong_co_gi"}})
    kiem("ts_luu phần 1 sai lựa chọn: 400 như cham.kiem_tra_loi", loi(j, 400, "Lựa chọn của ô a1 không hợp lệ"), j)
    # rời màn hình (KO11) với HVK104
    print("-- rời màn hình")
    D = "HVK104"
    gio(300)
    ts = lambda loai, ly=None, tong=None: R("ts_su_kien", {"token": TOK[D], "loai": loai, "ly_do": ly, "tong_giay_may": tong})
    kiem("ts_su_kien loại lạ: 400", loi(ts("nhay"), 400))
    kiem("ts_su_kien roi (an_trang)", ts("roi", "an_trang", 0) == {})
    r = next(m for m in R("gt_tt", {"token": G})["luoi"] if m["ma_hv"] == D)
    kiem("gt_tt: dang_roi, roi_lan 1", r["dang_roi"] is True and r["roi_lan"] == 1, r)
    gio(312)
    ts("quay_lai", None, 12)
    gio(320)
    ts("roi", "mat_focus", 12)
    gio(325)
    ts("quay_lai", None, 17)
    r = next(m for m in R("gt_tt", {"token": G})["luoi"] if m["ma_hv"] == D)
    kiem("KO11 sau hai lần rời: roi_giay ≈ 17 ± 1, chưa vượt ngưỡng 30", abs(r["roi_giay"] - 17) <= 1 and not r["vuot_nguong"] and r["roi_lan"] == 2, r)
    gio(339)   # lần rời thứ ba xảy ra trong lúc mất mạng: chỉ có quay_lai kèm tong_giay_may tới sau
    ts("quay_lai", None, 17 + 9)
    r = next(m for m in R("gt_tt", {"token": G})["luoi"] if m["ma_hv"] == D)
    kiem("KO11 lần rời thứ ba: roi_giay ≈ 26 ± 1 (không tính trùng)", abs(r["roi_giay"] - 26) <= 1, r)
    gio(400)
    ts("roi", "an_trang", 26)
    gio(410)
    r = next(m for m in R("gt_tt", {"token": G})["luoi"] if m["ma_hv"] == D)
    kiem("KO11 đang rời: roi_giay ≈ 36 ± 1, vuot_nguong, dang_roi", abs(r["roi_giay"] - 36) <= 1 and r["vuot_nguong"] and r["dang_roi"], r)
    ts("quay_lai", None, 36)
    r = next(m for m in R("gt_tt", {"token": G})["luoi"] if m["ma_hv"] == D)
    kiem("KO11 quay lại: roi_giay ≈ 36, hết dang_roi", abs(r["roi_giay"] - 36) <= 1 and not r["dang_roi"] and r["roi_lan"] == 3, r)
    e = evs("roi_man_hinh")
    kiem("sự kiện roi_man_hinh có ma_hv, kieu, ly_do, tong_giay_may, phan", len(e) == 7 and all({"ma_hv", "kieu", "ly_do", "tong_giay_may", "phan"} <= set(x) for x in e)
         and e[0]["phan"] == 0 and e[0]["kieu"] == "roi" and e[0]["ly_do"] == "an_trang", e[:1])


def gia_han_dot1():
    print("== Đợt 1: gia hạn ở phần 0, 2, 1 và ở ân hạn (KO15, 17.1), gia_han_dot, bài kéo dài")
    kiem("gia_han thiếu han_cu: 400", loi(gt("gia_han", bai="HVK101", phut=2, ly_do="x"), 400, "han_cu"))
    # gia_han_dot lần 1 lúc t=450, mọi bài đang lý thuyết
    gio(450)
    d = ban_dau_dot(1)
    truoc = {b["ma_hv"]: b for b in st()["bai"] if b["tt"] == "dang_lam"}
    kiem("gia_han_dot: lý do rỗng 400, số phút 31 → 400, han_cu lệch 409",
         loi(gt("gia_han_dot", dot=1, phut=3, ly_do="", han_cu=d["han"]), 400, "lý do")
         and loi(gt("gia_han_dot", dot=1, phut=31, ly_do="x", han_cu=d["han"]), 400)
         and loi(gt("gia_han_dot", dot=1, phut=3, ly_do="x", han_cu=d["han"] + 5), 409, "Hạn đã đổi"))
    kiem("gia_han_dot: han_cu = han cũ của bản 0.3 (han2 trước 0.4 không còn là mốc cuối) bị từ chối", loi(gt("gia_han_dot", dot=1, phut=3, ly_do="x", han_cu=d["han2"]), 409, "Hạn đã đổi"))
    j = gt("gia_han_dot", dot=1, phut=3, ly_do="thử", han_cu=d["han"])
    kiem("KO15 gia_han_dot (mọi bài đang lý thuyết): ok", ok_(j) and "qua_phut_21" in j, j)
    sau = {b["ma_hv"]: b for b in st()["bai"] if b["tt"] == "dang_lam"}
    mong = {k: gia_han_mong(truoc[k], T0 + 450, 180)[1] for k in truoc}
    kiem("KO15 gia_han_dot: mọi bài dời cả ba hạn", len(truoc) == 10 and all(all(gan(mong[k][f], sau[k][f]) for f in ("han0", "han2", "han")) for k in truoc),
         [k for k in truoc if truoc[k]["han0"] == sau[k]["han0"]])
    e = evs("gia_han_dot")[-1]
    kiem("sự kiện gia_han_dot: them 180, không còn chi_han2, ca_han0", e["them"] == 180 and "chi_han2" not in e and "ca_han0" not in e, e)
    d2 = ban_dau_dot(1)
    kiem("gia_han_dot dời hạn của đợt (han0, han2, han + 180)", gan(d2["han0"], d["han0"] + 180) and gan(d2["han2"], d["han2"] + 180) and gan(d2["han"], d["han"] + 180), d2)
    # gia_han từng bài: phần 0 (phút 5 của đợt 45 phút)
    gio(500)
    b = bai("HVK101")
    j = gt("gia_han", bai="HVK101", phut=2, ly_do="lý thuyết", han_cu=b["han"])
    kiem("KO15 gia_han ở phần 0: ok, qua_phut_21 đúng theo ngưỡng bat_dau + 960 + 480 + 600 + 180",
         ok_(j) and j.get("qua_phut_21") is ((b["han"] + 120 + 30) > T0 + 200 + 960 + 480 + 600 + 180), j)
    a = bai("HVK101")
    kiem("KO15 gia_han ở phần 0: han0, han2, han cùng +120", all(gan(a[k], b[k] + 120) for k in ("han0", "han2", "han")), (b, a))
    kiem("sự kiện gia_han (một loại duy nhất, không gia_han2)", evs()[-1]["loai"] == "gia_han" and evs()[-1]["them"] == 120)
    kiem("gia_han với han_cu cũ (đã gia hạn rồi): 409", loi(gt("gia_han", bai="HVK101", phut=2, ly_do="x", han_cu=b["han"]), 409, "Hạn đã đổi"))
    kiem("gia_han phut 0, 11: 400", loi(gt("gia_han", bai="HVK101", phut=0, ly_do="x", han_cu=a["han"]), 400)
         and loi(gt("gia_han", bai="HVK101", phut=11, ly_do="x", han_cu=a["han"]), 400))
    kiem("gia_han bài không có: 409", loi(gt("gia_han", bai="KHONGCO", phut=2, ly_do="x", han_cu=1), 409, "không còn gia hạn"))
    # gia_han_dot lần 2 lúc t=1350: bài phần 0 (HVK101, đã gia hạn riêng) lẫn bài phần 2
    gio(1350)
    d = ban_dau_dot(1)
    truoc = {b["ma_hv"]: b for b in st()["bai"] if b["tt"] == "dang_lam"}
    j = gt("gia_han_dot", dot=1, phut=1, ly_do="lần hai", han_cu=d["han"])
    sau = {b["ma_hv"]: b for b in st()["bai"] if b["tt"] == "dang_lam"}
    mong = {k: gia_han_mong(truoc[k], T0 + 1350, 60) for k in truoc}
    kiem("KO15 gia_han_dot lẫn phần 0 và phần 2: từng bài dời đúng mốc", ok_(j) and all(
        all(gan(mong[k][1][f], sau[k][f]) for f in ("han0", "han2", "han")) for k in truoc), [(k, mong[k][0]) for k in mong])
    kiem("gia_han_dot lần 2 có cả bài ở phần 0 và bài ở phần 2", {"han0", "han2"} <= {m[0] for m in mong.values()}, [m[0] for m in mong.values()])
    d3 = ban_dau_dot(1)
    kiem("gia_han_dot lần 2 mức đợt: han0 đứng yên (đã qua), han2 và han +60", gan(d3["han0"], d["han0"]) and gan(d3["han2"], d["han2"] + 60) and gan(d3["han"], d["han"] + 60), d3)
    # ân hạn của phần 0 (han0 < g < han0 + AH): han0 đứng yên, han2 và han dời
    b7 = bai("HVK107")
    gio_abs(b7["han0"] + 10)
    gt("gia_han", bai="HVK107", phut=1, ly_do="ân hạn lý thuyết", han_cu=b7["han"])
    a = bai("HVK107")
    kiem("KO15 gia_han ở ân hạn phần 0: han0 đứng yên, han2 và han +60", gan(a["han0"], b7["han0"]) and gan(a["han2"], b7["han2"] + 60) and gan(a["han"], b7["han"] + 60), (b7, a))
    # phút 20: bài đang ở phần 2 (5 câu có phim)
    gio(1400)
    b = bai("HVK102")
    kiem("HVK102 đang phần 2", gia_han_mong(b, T0 + 1400, 0)[0] == "han2", b)
    gt("gia_han", bai="HVK102", phut=2, ly_do="5 câu", han_cu=b["han"])
    a = bai("HVK102")
    kiem("KO15 gia_han ở phần 2: han0 giữ, han2 và han +120", gan(a["han0"], b["han0"]) and gan(a["han2"], b["han2"] + 120) and gan(a["han"], b["han"] + 120), (b, a))
    # phút 30: bài ở phần 1 (câu tự đọc phim)
    c = bai("HVK103")
    gio_abs(c["han2"] + 10)
    n0 = len(evs("gia_han"))
    gt("gia_han", bai="HVK103", phut=2, ly_do="đọc phim", han_cu=c["han"])
    a = bai("HVK103")
    kiem("KO15 gia_han ở phần 1: chỉ han +120 (han0, han2 giữ), một sự kiện gia_han, không có gia_han2",
         gan(a["han0"], c["han0"]) and gan(a["han2"], c["han2"]) and gan(a["han"], c["han"] + 120) and len(evs("gia_han")) == n0 + 1 and len(evs("gia_han2")) == 0, (c, a))
    # ân hạn của mốc cuối (han < g < han + AH): chỉ han dời
    d4 = bai("HVK104")
    gio_abs(d4["han"] + 10)
    j = gt("gia_han", bai="HVK104", phut=1, ly_do="ân hạn cuối", han_cu=d4["han"])
    a = bai("HVK104")
    kiem("KO15 gia_han ở ân hạn của mốc cuối: chỉ han +60", ok_(j) and gan(a["han0"], d4["han0"]) and gan(a["han2"], d4["han2"]) and gan(a["han"], d4["han"] + 60), (d4, a))
    # qua_phut_21: 10 phút
    j = gt("gia_han", bai="HVK104", phut=10, ly_do="xa", han_cu=a["han"])
    kiem("gia_han 10 phút: qua_phut_21 = true", ok_(j) and j["qua_phut_21"] is True, j)
    # gia_han_dot lần 3: có bài ở phần 2 lẫn bài ở phần 1
    g = T0 + 1900
    gio_abs(g)
    d = ban_dau_dot(1)
    truoc = {b["ma_hv"]: b for b in st()["bai"] if b["tt"] == "dang_lam"}
    j = gt("gia_han_dot", dot=1, phut=1, ly_do="lần ba", han_cu=d["han"])
    sau = {b["ma_hv"]: b for b in st()["bai"] if b["tt"] == "dang_lam"}
    mong = {k: gia_han_mong(truoc[k], g, 60) for k in truoc}
    kinds = {m[0] for m in mong.values()}
    kiem("KO15 gia_han_dot lần 3: có bài ở phần 2 lẫn phần 1, mọi hạn đúng", ok_(j) and {"han2", "han"} <= kinds
         and all(all(gan(mong[k][1][f], sau[k][f]) for f in ("han0", "han2", "han")) for k in truoc), (kinds, j))


def pha_va_den_muon_dot1():
    print("== Đợt 1: chuyển phần đúng mốc, ân hạn từng phần, bản đến muộn (KO13, KO04, KO08)")
    E = "HVK105"
    b = bai(E)
    h0, h2, h1 = b["han0"], b["han2"], b["han"]
    t_ = lambda: tt_ts(E)["bai"]["phan"]
    gio_abs(h0 - 20)
    g = R("ts_goi", {"token": TOK[E]})
    lt, de2 = tl_lt(g["lt"]), tl_cau(g["de2"])
    gio_abs(h0 - 1)
    p0 = t_()
    gio_abs(h0 + 0.5)
    pa = t_()
    gio_abs(h2 - 0.5)
    pb_ = t_()
    gio_abs(h2 + 0.5)
    pc = t_()
    gio_abs(h1 - 0.5)
    pd = t_()
    gio_abs(h1 + 0.5)
    pe = t_()
    kiem("KO13 phần chuyển đúng han0, han2, han: 0, 2, 2, 1, 1, het", [p0, pa, pb_, pc, pd, pe] == [0, 2, 2, 1, 1, "het"], [p0, pa, pb_, pc, pd, pe])
    t = tt_ts(E)["bai"]
    kiem("ts_tt: thu_tu [0, 2, 1], han0 < han2 < han", t["thu_tu"] == [0, 2, 1] and t["han0"] < t["han2"] < t["han"], t)
    # phần 0
    gio_abs(h0 + 20)
    kiem("ân hạn phần 0 (han0 + 20): nhận", ok_(luu(E, 0, 2, lt)))
    gio_abs(h0 + 31)
    n_den = len(evs("den_muon_lt"))
    j = luu(E, 0, 3, lt)
    kiem("KO13/KO08 phần 0 sau han0 + AH: 409 den_muon", loi(j, 409, "chờ Ban tổ chức duyệt") and j.get("den_muon") is True, j)
    kiem("KO08 sự kiện den_muon_lt và dòng den_muon vẫn còn sau lỗi", len(evs("den_muon_lt")) == n_den + 1
         and any(x["phan"] == 0 and x["pb"] == 3 and x["duyet"] is None for x in st()["den_muon"] if x["ma_hv"] == E))
    luu(E, 0, 3, lt)
    kiem("bản đến muộn lặp lại không ghi thêm", len(evs("den_muon_lt")) == n_den + 1)
    kiem("pb ≤ pb đang có sau hạn: trả bình thường, không den_muon", ok_(luu(E, 0, 2, lt)) and len(evs("den_muon_lt")) == n_den + 1)
    e = evs("den_muon_lt")[-1]
    kiem("sự kiện den_muon_lt: ma_hv, pb, tra_loi, luc_uoc, mat_tu", {"ma_hv", "pb", "tra_loi", "luc_uoc", "mat_tu"} <= set(e), e)
    t = tt_ts(E)["bai"]
    kiem("ts_tt: den_muon0 true, pb0_nhan 2", t["den_muon0"] is True and t["pb0_nhan"] == 2, t)
    # phần 2 (giữa): các phần sau vẫn phát
    gio_abs(h2 + 20)
    j = luu(E, 2, 1, de2)
    kiem("ân hạn phần 2 (han2 + 20): nhận, pb_nhan 1", ok_(j) and j["pb_nhan"] == 1, j)
    kiem("ts_luu phần 2 sai: 400 phương án", loi(luu(E, 2, 2, {"f1": "p9"}), 400, "phương án 'p9' không có trong câu 'f1'"))
    j = luu(E, 2, 2, de2, cuoi=True)
    kiem("phần 2 cuoi=true", ok_(j) and bai(E)["p2_nhan_cuoi"] is True and bai(E)["p2_pb"] == 2)
    gio_abs(h2 + 31)
    j = luu(E, 2, 3, de2)
    kiem("phần 2 sau han2 + AH: 409 den_muon, sự kiện den_muon2", loi(j, 409) and j.get("den_muon") is True and len(evs("den_muon2")) == 1, j)
    g1 = R("ts_goi", {"token": TOK[E]})
    kiem("KO04 sau han2 + AH (còn phần 1): ts_goi vẫn phát de, de2 và phim", ok_(g1) and g1["de"] is not None and "" in g1["phim"] and len(g1["de2"]["cau"]) == 5, str(g1)[:200])
    ma, _, nd = da.rest("rpc/ts_phim", "cong_khai", "POST", {"token": TOK[E], "cau": "f2"}, {"Accept": "application/octet-stream"}, tho=True)
    kiem("ts_phim phần 2 sau han2 + AH (còn phần 1): 200", ma == 200 and nd[:4] == b"\x89PNG", ma)
    # phần 1 (cuối)
    gio_abs(h1 + 20)
    kiem("ân hạn phần 1 (han + 20): nhận", ok_(luu(E, 1, 4, tl1(RNG))))
    gio_abs(h1 + 31)
    j = luu(E, 1, 5, tl1(RNG))
    luu(E, 1, 6, tl1(RNG))
    kiem("phần 1 sau han + AH: 409 den_muon (hai bản 5, 6)", loi(j, 409) and j.get("den_muon") is True
         and sum(1 for x in st()["den_muon"] if x["ma_hv"] == E and x["phan"] == 1) == 2)
    g2 = R("ts_goi", {"token": TOK[E]})
    kiem("KO04 sau han + AH (mốc cuối): ts_goi 423", loi(g2, 423, "Chưa có phim"), g2)
    for c in ("", "f1"):
        ma, _, nd = da.rest("rpc/ts_phim", "cong_khai", "POST", {"token": TOK[E], "cau": c}, {"Accept": "application/octet-stream"}, tho=True)
        kiem(f"KO04 ts_phim cau={c!r} sau han + AH: 423", ma == 423, ma)
    t = tt_ts(E, pb=0, pb2=0, pb0=0)
    kh = t.get("khoi_phuc", {})
    kiem("ts_tt khôi phục đủ ba phần khi máy chưa có bản", {"pb", "tra_loi", "p2", "lt"} <= set(kh) and kh["p2"]["pb"] == 2 and kh["lt"]["pb"] == 2, kh)
    kiem("ts_tt chưa khóa: không xoa_tam", "lenh" not in t, t)


def khoa_dot1():
    print("== Đợt 1: Khóa đợt (máy chính còn làm, bài kéo dài, chưa nhận bản cuối)")
    bs = [b for b in st()["bai"] if b["dot"] == 1 and b["tt"] == "dang_lam"]
    base_max = max(b["han"] for b in bs if b["ma_hv"] not in ("HVK106", "HVK108"))
    t0 = min(b["han"] for b in bs) - 100
    gio_abs(t0)
    F, J = "HVK106", "HVK108"
    for hv, so in ((F, 2), (J, 3)):
        for _ in range(so):
            b = bai(hv)
            gt("gia_han", bai=hv, phut=10, ly_do="kéo dài", han_cu=b["han"])
    f, j_ = bai(F), bai(J)
    kiem("chuẩn bị: F (máy 06) và J (máy 26) còn làm sau mốc của các bài khác", f["han"] > base_max and j_["han"] > f["han"], (f["han"], j_["han"], base_max))
    gio_abs(base_max + 31)
    j = gt("khoa_dot", dot=1, tu="dang_lam")
    kiem("khoa_dot: bài ở máy chính còn làm -> 409 nêu máy và giờ", loi(j, 409, "Máy 06 còn làm tới") and "dự phòng" in j["loi"], j)
    gio_abs(f["han"] + 31)
    j = gt("khoa_dot", dot=1, tu="dang_lam")
    kiem("khoa_dot: bài ở máy dự phòng -> 409 keo_dai + can_xac_nhan", loi(j, 409) and j.get("can_xac_nhan") is True and j["keo_dai"][0]["ma_hv"] == J
         and j["keo_dai"][0]["may"] == "26", j)
    chua = sorted(b["may"] for b in st()["bai"] if b["dot"] == 1 and b["tt"] == "dang_lam" and b["ma_hv"] != J and not b["nhan_cuoi"])
    j = gt("khoa_dot", dot=1, tu="dang_lam", xac_nhan_keo_dai=True)
    kiem("khoa_dot: chưa nhận bản cuối (phần 1, phần cuối) -> 409 chua_nhan đúng danh sách, không tính bài kéo dài",
         loi(j, 409, "chưa báo đã nhận bản cuối") and j.get("chua_nhan") == chua and j.get("can_xac_nhan") is True and "26" not in chua, (j, chua))
    kiem("dot 1 vẫn dang_lam sau các lần từ chối", ban_dau_dot(1)["tt"] == "dang_lam")
    j = gt("khoa_dot", dot=1, tu="dang_lam", xac_nhan_keo_dai=True, xac_nhan=True)
    kiem("khoa_dot với xác nhận", ok_(j), j)
    bs = {b["ma_hv"]: b for b in st()["bai"] if b["dot"] == 1}
    kiem("sau khóa: mọi bài da_khoa trừ J (dang_lam, keo_dai); ma_cham 4 ký tự duy nhất",
         all(b["tt"] == "da_khoa" for k, b in bs.items() if k != J) and bs[J]["tt"] == "dang_lam" and bs[J]["keo_dai"] is True
         and all(re.fullmatch(r"[a-hj-km-z2-9]{4}", b["ma_cham"] or "") for b in bs.values()) and len({b["ma_cham"] for b in bs.values()}) == len(bs), bs[J])
    e = evs("khoa_dot")[-1]
    kiem("sự kiện khoa_dot: dot, ma_cham, chua_nhan, keo_dai, ai", {"dot", "ma_cham", "chua_nhan", "keo_dai", "ai"} <= set(e) and e["keo_dai"] == [J]
         and e["chua_nhan"] == chua and set(e["ma_cham"]) == set(bs), e)
    j = R("gt_tt", {"token": G})
    kiem("gt_tt.keo_dai nêu J; lưới máy 26 còn J; đợt 1 da_khoa", j["keo_dai"][0]["ma_hv"] == J and next(m for m in j["luoi"] if m["may"] == "26")["ma_hv"] == J
         and j["dots"][0]["trang_thai"] == "da_khoa", j["keo_dai"])
    kiem("sau khóa: ts_goi 423; ts_tt lenh xoa_tam khi máy không có bản mới hơn máy chủ",
         loi(R("ts_goi", {"token": TOK["HVK101"]}), 423) and tt_ts("HVK105", pb=2, pb2=2, pb0=2).get("lenh") == "xoa_tam")
    t = tt_ts("HVK105", pb=100, pb2=100, pb0=100)
    kiem("ts_tt sau khóa: máy có bản mới hơn máy chủ -> không xoa_tam (giữ bài tạm)", "lenh" not in t and "khoi_phuc" not in t, t)
    t = tt_ts("HVK105", pb=0, pb2=0, pb0=0)
    kiem("ts_tt sau khóa: máy chưa có bản -> khoi_phuc đủ ba phần, kèm xoa_tam", "khoi_phuc" in t and t.get("lenh") == "xoa_tam" and {"p2", "lt"} <= set(t["khoi_phuc"]), t)
    gt("da_xu_ly_tam", may="05")
    kiem("ts_tt: giám thị bấm đã xử lý bài tạm -> xoa_tam ep dù máy còn bản chưa gửi", (lambda t: t.get("lenh") == "xoa_tam" and t.get("ep") is True)(tt_ts("HVK105", pb=100, pb2=100, pb0=100)))
    # đợt kế mở vào được ngay; máy 26 còn bài kéo dài
    gio_abs(f["han"] + 40)
    kiem("mo_vao đợt 2 ngay sau khóa đợt 1 (bài kéo dài còn làm)", ok_(gt("mo_vao", dot=2, tu="chua_mo")))
    mv2 = ma_vao_hien()
    j = R("ts_vao", {"may": "26", "ma_hv": "HVK202", "ma_vao": mv2})
    kiem("máy 26 còn bài kéo dài: người đợt kế 409", loi(j, 409, "Máy 26 đang có người làm"), j)
    kiem("HVK201 đã làm bài đợt 1: 409", loi(R("ts_vao", {"may": "13", "ma_hv": "HVK201", "ma_vao": mv2}), 409, "đã làm bài ở đợt 1"))
    # bài kéo dài tự khóa khi quá han2 + AH
    n0 = len(evs("khoa_bai"))
    gio_abs(bai(J)["han"] + 31)
    R("ts_tt", {})
    kiem("tick: bài kéo dài quá han + AH tự khóa, ghi khoa_bai", bai(J)["tt"] == "da_khoa" and len(evs("khoa_bai")) == n0 + 1 and evs("khoa_bai")[-1]["ma_hv"] == J)
    kiem("máy 26 trống sau khi bài kéo dài khóa", next(m for m in R("gt_tt", {"token": G})["luoi"] if m["may"] == "26")["tt"] == "trong")
    return mv2


def dot2(mv2):
    print("== Đợt 2 (không lý thuyết, có phần 2): đếm sai mã vào (KO09), Bắt đầu, phần, song song (KO07)")
    j = None
    for i in range(10):
        j = R("ts_vao", {"may": "20", "ma_hv": "HVK202", "ma_vao": "999999"})
    kiem("sai mã vào đợt 10 lần: lần cuối vẫn 403", loi(j, 403, "Mã vào đợt chưa đúng"), j)
    j = R("ts_vao", {"may": "20", "ma_hv": "HVK202", "ma_vao": mv2})
    kiem("KO09 lần 11 (kể cả mã đúng): 429 chờ", loi(j, 429, "chờ"), j)
    kiem("KO08 bộ đếm vẫn còn sau khi trả lỗi (dem_sai vao:20)", any(x["khoa"] == "vao:20" and x["cho_den"] > 0 for x in st()["dem_sai"]))
    gio_abs(float(S("kiem_gio")["gio"]) + 31)
    kiem("KO09 sau 31 giây: mã đúng vào được", ok_(R("ts_vao", {"may": "20", "ma_hv": "HVK202", "ma_vao": mv2})))
    # đồng hồ về mốc đợt 2
    mo = next(x for x in st()["dot_tt"] if x["so"] == 2)["mo_luc"]
    gio_abs(mo + 60)
    for hv, may in (("HVK202", "12"), ("HVK203", "13"), ("HVK204", "14")):
        x = vao(hv, may, mv2)
        kiem(f"{hv} máy {may} vào đợt 2", ok_(x) and x["trang_thai"] == "da_vao", x)
    g = R("ts_goi", {"token": TOK["HVK202"]})
    kiem("đợt không lý thuyết: ts_goi lt = null, có phim phần 1 và phần 2", g["lt"] is None and len(g["de2"]["cau"]) == 5 and g["phim"][0] == "", str(g)[:150])
    t = tt_ts("HVK202")
    kiem("ts_tt: co_lt false, thu_tu [2, 1]", t["bai"]["co_lt"] is False and t["bai"]["thu_tu"] == [2, 1], t)
    for hv in ("HVK202", "HVK203", "HVK204"):
        R("ts_san_sang", {"token": TOK[hv], "so_phim": 6})
    # bat_dau với xac_nhan khi còn máy chưa sẵn sàng: dùng một người mới chưa sẵn sàng? cả ba đã sẵn sàng
    gio_abs(mo + 100)
    kiem("bat_dau đợt 2", ok_(gt("bat_dau", dot=2, tu="mo_vao")))
    d = ban_dau_dot(2)
    kiem("KO13 đợt không lý thuyết, thời gian riêng đợt (giay_phan_2 = giay_lam = 300): han0 null, han2 = t0 + 300, han = han2 + 300",
         d["han0"] is None and gan(d["han2"], mo + 100 + 300) and gan(d["han"], mo + 100 + 600), d)
    t = tt_ts("HVK202")["bai"]
    kiem("ts_tt đợt không lý thuyết: phần 2 trước, thu_tu [2, 1], han0 null", t["phan"] == 2 and t["han0"] is None and t["thu_tu"] == [2, 1], t)
    j = R("gt_tt", {"token": G})["dot_hien"]
    kiem("gt_tt: dot_hien đợt 2 thu_tu [2, 1], giay_lam 300, giay_phan_2 300", j["thu_tu"] == [2, 1] and (j["giay_lam"], j["giay_phan_2"]) == (300, 300), j)
    gio_abs(mo + 110)
    b4 = bai("HVK204")
    j = gt("gia_han", bai="HVK204", phut=1, ly_do="thử", han_cu=b4["han"])
    kiem("gia_han 1 phút ở phần 2 của đợt không lý thuyết: qua_phut_21 = false; han0 vẫn null, han2 và han +60",
         ok_(j) and j["qua_phut_21"] is False and bai("HVK204")["han0"] is None and gan(bai("HVK204")["han"], b4["han"] + 60)
         and gan(bai("HVK204")["han2"], b4["han2"] + 60), j)
    kiem("đợt không lý thuyết: phần 1 chưa mở lúc đầu (423), phần 2 nhận từ lúc Bắt đầu",
         loi(luu("HVK202", 1, 1, tl_nho(RNG)), 423, "Phần đọc phim chưa mở") and ok_(luu("HVK202", 2, 1, tl_cau(g["de2"]))))
    kiem("ts_luu phần 0 ở đợt không lý thuyết: 400", loi(luu("HVK202", 0, 1, {}), 400, "không có phần lý thuyết"))
    gio_abs(d["han2"] - 0.5)
    p1 = tt_ts("HVK202")["bai"]["phan"]
    gio_abs(d["han2"] + 0.5)
    p2 = tt_ts("HVK202")["bai"]["phan"]
    gio_abs(d["han"] + 0.5)
    p3 = tt_ts("HVK202")["bai"]["phan"]
    kiem("KO13 đợt không lý thuyết: 2, 1, het đúng mốc han2, han", [p1, p2, p3] == [2, 1, "het"], [p1, p2, p3])
    # KO07 song song
    gio_abs(d["han"] - 100)

    def goi(i):
        hv = ("HVK202", "HVK203", "HVK204")[i % 3]
        return luu(hv, 1, i // 3 + 1, tl_nho(random.Random(i)))

    with ThreadPoolExecutor(15) as ex:
        kq = list(ex.map(goi, range(30)))
    kiem("KO07 30 lời gọi ts_luu song song: không lỗi", all(ok_(x) for x in kq), [x for x in kq if not ok_(x)][:2])
    ns = sorted(x["n"] for x in st()["su_kien"])
    kiem("KO07 n liên tục, không lỗ, không trùng", ns == list(range(1, len(ns) + 1)), (ns[0], ns[-1], len(ns)))
    kiem("KO07 mọi bài nhận bản cao nhất (pb 10)", all(bai(hv)["pb"] == 10 for hv in ("HVK202", "HVK203", "HVK204")))
    # khóa đợt 2
    gio_abs(max(b["han"] for b in st()["bai"] if b["dot"] == 2) + 31)
    j = gt("khoa_dot", dot=2, tu="dang_lam")
    kiem("khoa_dot đợt 2 (chưa nhận bản cuối phần 1): 409 chua_nhan", loi(j, 409, "chưa báo đã nhận") and j.get("chua_nhan") == ["12", "13", "14"], j)
    kiem("khoa_dot đợt 2 xác nhận", ok_(gt("khoa_dot", dot=2, tu="dang_lam", xac_nhan=True)))


def dot3():
    print("== Đợt 3 (không có phần 2): phần 1 duy nhất, khóa theo bản cuối phần 1")
    gio(5000)
    gt("mo_vao", dot=3, tu="chua_mo")
    mv = ma_vao_hien()
    for hv, may in (("HVK301", "01"), ("HVK302", "02"), ("HVK303", "03")):
        x = vao(hv, may, mv)
        R("ts_san_sang", {"token": TOK[hv], "so_phim": 1})
    g = R("ts_goi", {"token": TOK["HVK301"]})
    kiem("đợt không có phần 2: de2 null, lt null, phim chỉ ['']", g["de2"] is None and g["lt"] is None and g["phim"] == [""], str(g)[:150])
    t = tt_ts("HVK301")["bai"]
    kiem("ts_tt: co_phan_2 false, thu_tu [1]", t["co_phan_2"] is False and t["thu_tu"] == [1], t)
    gio(5100)
    gt("bat_dau", dot=3, tu="mo_vao")
    d = ban_dau_dot(3)
    kiem("đợt 3 (không lý thuyết, không phần 2): han0 null, han2 = t0 (dài 0), han = t0 + 600",
         d["han0"] is None and gan(d["han2"], d["bat_dau"]) and gan(d["han"], d["bat_dau"] + 600), d)
    kiem("đợt 3: phần hiện tại là phần 1 ngay từ lúc Bắt đầu", tt_ts("HVK301")["bai"]["phan"] == 1)
    kiem("ts_luu phần 2 ở đợt không có phần 2: 400", loi(luu("HVK301", 2, 1, {}), 400, "không có phần 2"))
    j = luu("HVK301", 1, 1, tl_nho(RNG), cuoi=True)
    kiem("phần 1 cuoi=true", ok_(j) and bai("HVK301")["nhan_cuoi"] is True)
    gio_abs(d["han"] + 0.5)
    kiem("sau han: phần 'het' (không có phần 2)", tt_ts("HVK301")["bai"]["phan"] == "het")
    tt_ts("HVK302"); tt_ts("HVK303")
    r = {m["ma_hv"]: m for m in R("gt_tt", {"token": G})["luoi"] if m.get("ma_hv", "").startswith("HVK3")}
    kiem("gt_tt: da_nhan_cuoi (đã gửi bản cuối phần 1), het_gio (chưa)", r["HVK301"]["tt"] == "da_nhan_cuoi" and r["HVK302"]["tt"] == "het_gio", [r["HVK301"]["tt"], r["HVK302"]["tt"]])
    gio_abs(d["han"] + 31)
    j = gt("khoa_dot", dot=3, tu="dang_lam")
    kiem("khoa_dot đợt 3: chua_nhan xét phần 1 (máy 02, 03)", loi(j, 409) and j.get("chua_nhan") == ["02", "03"], j)
    kiem("khoa_dot đợt 3 xác nhận", ok_(gt("khoa_dot", dot=3, tu="dang_lam", xac_nhan=True)))


def sau_khoa():
    print("== Sau khóa: mở lại bài, bản đến muộn, nạp tệp bài, tạo bài từ tệp, xóa bài thử")
    gio(8000)
    # mở lại HVK102 với ba phần
    kiem("mo_lai_bai: không có phút nào: 400", loi(ql("mo_lai_bai", ma_hv="HVK102", phut_0=0, phut_1=0, phut_2=0, ly_do="x"), 400))
    kiem("mo_lai_bai: lý do rỗng 400; bài chưa khóa 409", loi(ql("mo_lai_bai", ma_hv="HVK102", phut_1=3, ly_do=""), 400)
         and loi(ql("mo_lai_bai", ma_hv="HVK999", phut_1=3, ly_do="x"), 409))
    j = ql("mo_lai_bai", ma_hv="HVK102", phut_0=3, phut_1=4, phut_2=2, ly_do="sự cố máy")
    kiem("mo_lai_bai phut_0=3, phut_1=4, phut_2=2: ok, ma_vao 6 số", ok_(j) and re.fullmatch(r"\d{6}", j["ma_vao"]), j)
    ma_mo = j["ma_vao"]
    b = bai("HVK102")
    kiem("mo_lai nối theo thứ tự: han0 = g+180, han2 = han0+120, han = han2+240", b["tt"] == "dang_lam" and gan(b["han0"], T0 + 8000 + 180) and gan(b["han2"], T0 + 8000 + 300)
         and gan(b["han"], T0 + 8000 + 540) and b["may"] is None and b["may_cu"] == "02", b)
    kiem("mo_lai_bai trên bài đang làm: 409", loi(ql("mo_lai_bai", ma_hv="HVK102", phut_1=3, ly_do="x"), 409))
    kiem("mở lại: mã riêng sai 403 'Mã vào riêng chưa đúng'", loi(R("ts_vao", {"may": "02", "ma_hv": "HVK102", "ma_vao": "000001" if ma_mo != "000001" else "000002"}), 403, "Mã vào riêng chưa đúng"))
    x = vao("HVK102", "02", ma_mo)
    kiem("mở lại: mã riêng đúng -> dang_lam", ok_(x) and x["trang_thai"] == "dang_lam", x)
    b = bai("HVK102")
    kiem("mo_lai: vao = true, ls ghi, máy 02", b["may"] == "02" and b["mo_lai"]["vao"] is True and any(h["ai"] == "mo_lai" for h in b["ls"]), b)
    t = tt_ts("HVK102")["bai"]
    kiem("mở lại: ts_tt phần 0", t["phan"] == 0 and gan(t["han0"], b["han0"]), t)
    g = R("ts_goi", {"token": TOK["HVK102"]})
    kiem("mở lại: ts_goi phát lt, de2, phim", ok_(g) and g["lt"] is not None and g["de"] is not None, str(g)[:120])
    j = luu("HVK102", 0, 50, tl_lt(g["lt"]))
    kiem("mở lại: ts_luu phần 0 nhận", ok_(j) and j["pb_nhan"] == 50, j)
    n0 = len(evs("khoa_bai"))
    gio_abs(b["han"] + 31)
    R("ts_tt", {})
    kiem("tick: bài mở lại quá han + AH tự khóa", bai("HVK102")["tt"] == "da_khoa" and len(evs("khoa_bai")) == n0 + 1)
    j = luu("HVK102", 0, 51, tl_lt(g["lt"]))
    kiem("sau khi tự khóa: ts_luu -> 409 den_muon_lt", loi(j, 409) and j.get("den_muon") is True)
    # mở lại chỉ phần 2
    gio(9000)
    j = ql("mo_lai_bai", ma_hv="HVK103", phut_0=0, phut_1=0, phut_2=5, ly_do="chỉ phần 2")
    b = bai("HVK103")
    kiem("mo_lai chỉ phần 2: han0 null, han2 = g + 300, han = han2 (phần 1 dài 0)", ok_(j) and b["han0"] is None and gan(b["han2"], T0 + 9300) and gan(b["han"], T0 + 9300), b)
    e = evs("mo_lai")[-1]
    kiem("sự kiện mo_lai: ma_hv, ma_vao, han, han2, han0, phut_1, phut_2, ly_do, ai", {"ma_hv", "ma_vao", "han", "han2", "han0", "phut_1", "phut_2", "ly_do", "ai"} <= set(e), e)
    x = vao("HVK103", "03", j["ma_vao"])
    j1 = ql("mo_lai_bai", ma_hv="HVK101", phut_0=0, phut_1=2, phut_2=0, ly_do="chỉ phần 1")
    b1 = bai("HVK101")
    kiem("mo_lai chỉ phần 1: han0 null, han2 = g, han = g + 120", ok_(j1) and b1["han0"] is None and gan(b1["han2"], T0 + 9000) and gan(b1["han"], T0 + 9120), b1)
    gio(9010)
    kiem("mở lại chỉ phần 2: phần hiện tại = 2", tt_ts("HVK103")["bai"]["phan"] == 2)
    gio(9400)
    R("ts_tt", {})
    kiem("HVK103 tự khóa sau han2 + AH", bai("HVK103")["tt"] == "da_khoa")
    # bản đến muộn của HVK105 (từ đợt 1)
    print("-- bản đến muộn")
    dm = R("ql_den_muon", {"token": Q})
    ds = [x for x in dm["ds"] if x["ma_hv"] == "HVK105"]
    kiem("ql_den_muon: mỗi (bài, phần) một bản mới nhất, có phần, so_cu, tre_giay", len(ds) == 3 and {x["phan"] for x in ds} == {0, 1, 2}
         and next(x for x in ds if x["phan"] == 1)["pb"] == 6 and next(x for x in ds if x["phan"] == 1)["so_cu"] == 1
         and all(x["tre_giay"] > 0 for x in ds) and all(x["may"] == "05" for x in ds), ds)
    kiem("duyet_den_muon: bản không có -> 409", loi(ql("duyet_den_muon", bai="HVK105", phan=1, pb=99, dong_y=True), 409, "Không có bản đến muộn"))
    kiem("duyet_den_muon phần 1 pb 6: nhận", ok_(ql("duyet_den_muon", bai="HVK105", phan=1, pb=6, dong_y=True)))
    b = bai("HVK105")
    kiem("bài nhận bản đến muộn phần 1: pb 6, muon; bản 5 tự bỏ", b["pb"] == 6 and b["muon"] is True and next(x for x in st()["den_muon"] if x["ma_hv"] == "HVK105" and x["phan"] == 1 and x["pb"] == 5)["duyet"] is False, b)
    kiem("duyet_den_muon phần 2 từ chối", ok_(ql("duyet_den_muon", bai="HVK105", phan=2, pb=3, dong_y=False)) and bai("HVK105")["p2_pb"] == 2)
    kiem("duyet_den_muon phần 0 nhận", ok_(ql("duyet_den_muon", bai="HVK105", phan=0, pb=3, dong_y=True)) and bai("HVK105")["p0_pb"] == 3 and bai("HVK105")["muon0"] is True)
    kiem("sự kiện duyet_den_muon, duyet_den_muon2, duyet_den_muon_lt", [len(evs(x)) for x in ("duyet_den_muon", "duyet_den_muon2", "duyet_den_muon_lt")] == [1, 1, 1])
    # nạp tệp bài
    print("-- nạp tệp bài")
    C = "HVK104"
    b = bai(C)
    tep = {"ma_hv": C, "token": b["token"], "pb": 900, "tra_loi": tl1(RNG), "luc_uoc": b["han"] - 10,
           "p2": {"pb": 90, "tra_loi": {"f1": "p1"}, "luc_uoc": b["han2"] - 10},
           "lt": {"pb": 70, "tra_loi": {"k01": "p1"}, "luc_uoc": b["han0"] + 100}}
    j = ql("nap_tep_bai", tep=tep)
    kiem("nap_tep_bai nhiều phần: phan_1 nhan, phan_2 nhan, phan_0 bị từ chối (sau hạn)", ok_(j) and j["phan_1"] == "nhan" and j["phan_2"] == "nhan" and "sau hạn" in j["phan_0"], j)
    b2 = bai(C)
    kiem("bài sau nạp tệp: pb 900, p2_pb 90, p0 giữ", b2["pb"] == 900 and b2["p2_pb"] == 90 and b2["p0_pb"] == b["p0_pb"], b2)
    kiem("sự kiện nap_tep_bai, nap_tep_bai2 (không có _lt)", len(evs("nap_tep_bai")) == 1 and len(evs("nap_tep_bai2")) == 1 and len(evs("nap_tep_bai_lt")) == 0)
    j = ql("nap_tep_bai", tep=tep)
    kiem("nạp lại tệp cũ: 409 không phần nào được nhận", loi(j, 409) and "không mới hơn" in j["loi"], j)
    kiem("nap_tep_bai token sai: 409", loi(ql("nap_tep_bai", tep={**tep, "token": "bia"}), 409, "Token trong tệp không khớp"))
    tep_lt = {"ma_hv": C, "token": b["token"], "pb": 1, "tra_loi": {}, "luc_uoc": 1, "lt": {"pb": 70, "tra_loi": {"k01": "p1"}, "luc_uoc": b["han0"] - 5}}
    j = ql("nap_tep_bai", tep=tep_lt)
    kiem("nap_tep_bai phần lý thuyết trong hạn: phan_0 nhan, sự kiện nap_tep_bai_lt", ok_(j) and j["phan_0"] == "nhan" and bai(C)["p0_pb"] == 70 and len(evs("nap_tep_bai_lt")) == 1, j)
    # tạo bài từ tệp (đợt 4 chưa mở)
    t4 = {"ma_hv": "HVK401", "token": "tokenngoai", "may": "05", "pb": 7, "tra_loi": tl_nho(RNG), "luc_uoc": T0 + 100, "p2": {"pb": 3, "tra_loi": {"f1": "p2"}, "luc_uoc": T0 + 100}}
    j = ql("nap_tep_bai", tep=t4)
    kiem("bài chưa có trên máy chủ: 409 can_tao_bai", loi(j, 409) and j.get("can_tao_bai") is True, j)
    j = ql("nap_tep_bai", tep=t4, tao_bai=True)
    kiem("tao_bai: ok, dot 4", ok_(j) and j["tao_bai"] is True and j["dot"] == 4, j)
    b = bai("HVK401")
    kiem("bài từ tệp: da_khoa, pb 7, p2_pb 3, đợt 4 da_khoa", b["tt"] == "da_khoa" and b["pb"] == 7 and b["p2_pb"] == 3 and ban_dau_dot(4)["tt"] == "da_khoa", b)
    e = evs("bai_tu_tep")[-1]
    kiem("sự kiện bai_tu_tep có p2", e["p2"]["pb"] == 3 and e["ma_hv"] == "HVK401" and e["dot"] == 4 and {"de", "may", "token", "pb", "tra_loi", "luc_uoc", "ma_cham"} <= set(e), e)
    kiem("nạp tệp cho mã nhóm 0 / không có: 409", loi(ql("nap_tep_bai", tep={**t4, "ma_hv": "HVK001"}), 409) and loi(ql("nap_tep_bai", tep={**t4, "ma_hv": "NOPE"}), 409))
    # xóa bài thử
    j = ql("xoa_bai_thu")
    kiem("xoa_bai_thu: 1 bài (HVK001 nhóm 0)", ok_(j) and j["so_bai"] == 1 and bai("HVK001") is None and len(evs("xoa_bai_thu")) == 1, j)
    kiem("xoa_bai_thu lần hai: 0 bài, không ghi thêm", ql("xoa_bai_thu")["so_bai"] == 0 and len(evs("xoa_bai_thu")) == 1)
    kiem("xoa_bai_thu: token của bài thử bị xóa", not any(x["ma_hv"] == "HVK001" for x in st()["token_ts"]))
    kiem("da_xu_ly_tam: máy lạ 400, máy hợp lệ ok", loi(gt("da_xu_ly_tam", may="99"), 400) and ok_(gt("da_xu_ly_tam", may="05")))
    j = R("ql_nhat_ky", {"token": Q, "tu": 0})
    kiem("ql_nhat_ky: tối đa 200 dòng, tra_loi thay bằng …", ok_(j) and len(j["dong"]) == min(200, j["tong"]) and j["tong"] > 100 and all(x.get("tra_loi", "…") == "…" for x in j["dong"]),
         (len(j.get("dong", [])), j.get("tong"), [x for x in j.get("dong", []) if x.get("tra_loi", "…") != "…"][:1]))
    j = R("ql_nhat_ky", {"token": Q, "tu": 1000000})
    kiem("ql_nhat_ky tu lớn: rỗng, tong đúng", ok_(j) and j["dong"] == [] and j["tong"] > 100)
    kiem("ql_tt: so_den_muon đếm bản chưa duyệt", R("ql_tt", {"token": Q})["so_den_muon"] >= 1)


def dot5_giay_rieng():
    print("== Đợt 5 (lý thuyết, không phần 2, giay_lt = 120, giay_lam = 90 riêng đợt): thu_tu [0, 1], mốc nối tiếp")
    gio(12000)
    kiem("dat_lt đợt 5 bật", ok_(gt("dat_lt", dot=5, bat=True)))
    kiem("mo_vao đợt 5 (đợt 1–4 đã khóa)", ok_(gt("mo_vao", dot=5, tu="chua_mo")))
    mv = ma_vao_hien()
    x = vao("HVK402", "15", mv)
    kiem("HVK402 (nhóm 4) vào đợt 5: cho_duyet (khac_nhom)", x.get("trang_thai") == "cho_duyet", x)
    y = next(z for z in R("gt_tt", {"token": G})["yeu_cau"] if z["ma_hv"] == "HVK402")
    kiem("duyet khác nhóm trước Bắt đầu", ok_(gt("duyet", yeu_cau=y["id"], dong_y=True)))
    t = tt_ts("HVK402")["bai"]
    kiem("ts_tt trước Bắt đầu (lt_bat, không phần 2): thu_tu [0, 1]", t["thu_tu"] == [0, 1] and t["co_lt"] is True and t["co_phan_2"] is False, t)
    R("ts_san_sang", {"token": TOK["HVK402"], "so_phim": 1})
    gio(12100)
    kiem("bat_dau đợt 5", ok_(gt("bat_dau", dot=5, tu="mo_vao")))
    d = ban_dau_dot(5)
    kiem("KO13 đợt 5: han0 = t0 + 120, han2 = han0 (phần 2 dài 0), han = han0 + 90",
         gan(d["han0"], d["bat_dau"] + 120) and gan(d["han2"], d["han0"]) and gan(d["han"], d["han0"] + 90), d)
    j = R("gt_tt", {"token": G})["dot_hien"]
    kiem("gt_tt đợt 5: thu_tu [0, 1], giay_lt 120, giay_lam 90, giay_phan_2 0", j["thu_tu"] == [0, 1] and (j["giay_lt"], j["giay_lam"], j["giay_phan_2"]) == (120, 90, 0), j)
    row = next(m for m in R("gt_tt", {"token": G})["luoi"] if m.get("ma_hv") == "HVK402")
    kiem("gt_tt lưới: dòng HVK402 thu_tu [0, 1]", row["thu_tu"] == [0, 1], row)
    p = []
    for dg in (-1, 1, 89, 91):
        gio_abs(d["han0"] + dg)
        p.append(tt_ts("HVK402")["bai"]["phan"])
    kiem("phần chuyển đúng: 0, 1, 1, het (han0, han)", p == [0, 1, 1, "het"], p)
    gio_abs(d["han0"] - 6)
    kiem("phần 1 lúc han0 − 6 (< han2 − 5 = han0 − 5): 423", loi(luu("HVK402", 1, 1, tl_nho(RNG)), 423, "Phần đọc phim chưa mở"))
    gio_abs(d["han0"] - 4)
    kiem("phần 1 lúc han0 − 4: nhận", ok_(luu("HVK402", 1, 1, tl_nho(RNG))))
    kiem("phần 2 ở đợt không có phần 2: 400", loi(luu("HVK402", 2, 1, {}), 400, "không có phần 2"))
    gio_abs(d["han0"] - 10)
    b = bai("HVK402")
    gt("gia_han", bai="HVK402", phut=1, ly_do="đợt 5 phần 0", han_cu=b["han"])
    a = bai("HVK402")
    kiem("gia_han ở phần 0 của đợt 5: han0, han2, han cùng +60 (han2 vẫn bằng han0)", gan(a["han0"], b["han0"] + 60) and gan(a["han2"], b["han2"] + 60)
         and gan(a["han"], b["han"] + 60) and gan(a["han2"], a["han0"]), (b, a))
    gio_abs(a["han0"] + 5)
    b = a
    gt("gia_han_dot", dot=5, phut=1, ly_do="đợt 5 phần 1", han_cu=ban_dau_dot(5)["han"])
    a = bai("HVK402")
    kiem("gia_han_dot khi đang phần 1: chỉ han +60", gan(a["han0"], b["han0"]) and gan(a["han2"], b["han2"]) and gan(a["han"], b["han"] + 60), (b, a))
    gio_abs(a["han"] + 31)
    kiem("khoa_dot đợt 5 (bài đã qua mốc cuối + AH, xác nhận bản cuối)", ok_(gt("khoa_dot", dot=5, tu="dang_lam", xac_nhan=True)))


def pin_va_dang_nhap_lai():
    print("== KO09 sai PIN 5 lần; cc_dat_pin xóa phiên")
    gio(20000)
    r = [R("nv_vao", {"vai": "giam_thi", "pin": "00000000"}) for _ in range(5)]
    kiem("5 lần sai PIN: 403 Sai PIN", all(loi(x, 403, "Sai PIN") for x in r), r)
    j = R("nv_vao", {"vai": "giam_thi", "pin": GT_PIN})
    kiem("KO09 lần 6 (kể cả PIN đúng): 429", loi(j, 429, "chờ"), j)
    kiem("KO08 bộ đếm sai PIN còn sau khi trả lỗi", any(x["khoa"].startswith("pin:") and x["cho_den"] > 0 for x in st()["dem_sai"]))
    gio(20061)
    j = R("nv_vao", {"vai": "giam_thi", "pin": GT_PIN, "ten": "GT3"})
    kiem("KO09 sau 60 giây: PIN đúng vào được", ok_(j) and j["ten"] == "GT3", j)
    tk = j["token"]
    S("cc_dat_pin", {"vai": "giam_thi", "pin": "87654321"})
    kiem("cc_dat_pin xóa mọi phiên của vai", loi(R("gt_tt", {"token": tk}), 401) and loi(R("gt_tt", {"token": G}), 401))
    kiem("PIN cũ không còn, PIN mới vào được", loi(R("nv_vao", {"vai": "giam_thi", "pin": GT_PIN}), 403)
         and ok_(R("nv_vao", {"vai": "giam_thi", "pin": "87654321", "ten": ""})))
    kiem("ql_tt vẫn chạy (phiên quản lý không bị xóa)", ok_(R("ql_tt", {"token": Q})))


def ko06():
    print("== KO06 xq.kiem_tra_loi so với cham.kiem_tra_loi (300 bài ngẫu nhiên)")
    rng = random.Random(606)
    gh = CH["gioi_han"]
    rong, cao = 1000, 1250
    de = {"phim": {"rong": rong, "cao": cao}}
    id_a = [o["id"] for o in CH["tang_a"]]

    def dot_bien(x, rng, k=None):
        k = rng.randrange(27) if k is None else k
        if k == 0: return rng.choice([[], "x", None, 5])
        x = copy.deepcopy(x)
        if k == 1: x["a"] = rng.choice([5, [], "x", None])
        elif k == 2: x["a"]["o_la"] = "dung"
        elif k == 3: x["a"][rng.choice(id_a)] = rng.choice(["zzz", 5, True, [], {}])
        elif k == 4: x["b"] = rng.choice([{}, "x", None, 5])
        elif k == 5: x["b"] = [{"x": 1, "y": 1, "nhan": CH["nhan_dau"][0][0]}] * (gh["so_dau"] + 1)
        elif k == 6: x["b"] = [rng.choice([5, "x", [], None])]
        elif k == 7:
            x["b"] = [{"x": rng.choice(["1", None, True]), "y": 1, "nhan": CH["nhan_dau"][0][0]}]
        elif k == 8: x["b"] = [{"y": 1, "nhan": CH["nhan_dau"][0][0]}]
        elif k == 9: x["b"] = [{"x": rng.choice([-1, rong + 1, 5000]), "y": 3, "nhan": CH["nhan_dau"][0][0]}]
        elif k == 10: x["b"] = [{"x": 3, "y": cao + 0.5, "nhan": CH["nhan_dau"][0][0]}]
        elif k == 11: x["b"] = [{"x": 3, "y": 3, "nhan": rng.choice(["la", 5, None])}]
        elif k == 12: x["b"] = [{"x": 3, "y": 3}]
        elif k == 13: x["c"] = rng.choice([[], "x", None, 5])
        elif k == 14: x["c"]["van_de"] = rng.choice(["zzz", 5, [], {}])
        elif k == 15: x["c"]["tin_cay"] = rng.choice(["zzz", 5, True])
        elif k == 16: x["c"]["chua_tra_loi"] = rng.choice(["x", None, {}, 5])
        elif k == 17: x["c"]["chua_tra_loi"] = [CH["chua_tra_loi"][0][0]] * 2
        elif k == 18: x["c"]["chua_tra_loi"] = [m[0] for m in CH["chua_tra_loi"][:gh["so_chua_tra_loi"] + 1]]
        elif k == 19: x["c"]["chua_tra_loi"] = ["la_hoac"]
        elif k == 20: x["d"] = rng.choice([[], "x", None, 5])
        elif k == 21: x["d"]["viec"] = rng.choice(["x", None, {}, 5])
        elif k == 22: x["d"]["viec"] = [m[0] for m in CH["viec"][:gh["so_viec"] + 1]]
        elif k == 23: x["d"]["viec"] = [CH["viec"][0][0], CH["viec"][0][0]]
        elif k == 24: x["d"]["ket_luan"] = rng.choice([5, None, [], True])
        elif k == 25: x["d"]["ket_luan"] = "ế" * (gh["ket_luan_ky_tu"] + 1)
        else:
            for t in rng.sample("abcd", rng.randint(1, 3)):
                x.pop(t, None)
            x["d"] = x.get("d", {})
            if rng.random() < 0.5:
                x["d"] = {"ket_luan": "ế" * gh["ket_luan_ky_tu"]}
        return x

    def tang(k):   # tầng của đột biến k (chỉ ghép hai lỗi khác tầng; k = 26 là bỏ khóa, không ghép)
        return 0 if k == 0 else 1 if k <= 3 else 2 if k <= 12 else 3 if k <= 19 else 4 if k <= 25 else 5

    ca = []
    for i in range(300):
        x = tl1(rng, rong, cao)
        if i % 4 == 0:
            ca.append(x)
        else:
            k1 = rng.randrange(27)
            y = dot_bien(x, rng, k1)
            if rng.random() < 0.25 and isinstance(y, dict) and tang(k1) in (1, 2, 3, 4):   # hai lỗi ở hai tầng khác nhau
                k2 = rng.randrange(1, 26)
                if tang(k2) != tang(k1):
                    try:
                        y = dot_bien(y, rng, k2)
                    except (KeyError, TypeError, AttributeError):
                        pass
            ca.append(y)
    mong, ca_ok = [], []
    for x in ca:
        try:
            mong.append({"sach": cham.kiem_tra_loi(x, CH, de), "loi": None})
        except ValueError as e:
            mong.append({"sach": None, "loi": str(e)})
        except Exception:
            continue   # bản Python tự lỗi (không phải câu báo): bỏ ca này
        ca_ok.append(x)
    ca = ca_ok
    ma, kq = da.sql("select jsonb_agg(jsonb_build_object('sach', k.sach, 'loi', k.loi) order by t.i) r from jsonb_array_elements($kq$"
                    + json.dumps(ca, ensure_ascii=False) + "$kq$::jsonb) with ordinality t(c, i), lateral xq.kiem_tra_loi(t.c, 'TH1') k")
    ok = ma in (200, 201)
    thuc = kq[0]["r"] if ok else kq
    lech = [i for i in range(len(ca)) if not ok or thuc[i] != mong[i]] if ok else list(range(len(ca)))
    kiem(f"KO06 xq.kiem_tra_loi: {len(ca)} bài (300 sinh ra), cùng kết quả và cùng câu lỗi", ok and not lech and len(ca) >= 280,
         (lech[:3], [(ca[i], mong[i], thuc[i]) for i in lech[:1]]) if ok else kq)
    soloi = sum(1 for x in mong if x["loi"])
    kiem("KO06 mẫu có cả bài hợp lệ lẫn bài sai khuôn, nhiều loại câu lỗi khác nhau", 40 < soloi < 260 and len({x["loi"] for x in mong if x["loi"]}) >= 15, (soloi, len({x["loi"] for x in mong if x["loi"]})))
    # kiem_tra_loi2 / lt
    bo2 = phan2.nap_bo_cau(DAY / "de_gia")["cau"]["CP1"]
    ca2 = []
    for i in range(100):
        k = rng.randrange(8)
        x = {c["id"]: rng.choice(c["phuong_an"])[0] for c in bo2["cau"] if rng.random() < 0.8}
        if k == 0: x = rng.choice([[], "x", None, 5])
        elif k == 1: x["f9"] = "p1"
        elif k == 2: x["f1"] = "p9"
        elif k == 3: x["f2"] = rng.choice([5, 2.5])
        elif k == 4: x["f3"] = rng.choice([None, ""])
        ca2.append(x)
    mong2 = []
    for x in ca2:
        try:
            mong2.append({"sach": phan2.kiem_tra_loi2(x, bo2), "loi": None})
        except ValueError as e:
            mong2.append({"sach": None, "loi": str(e)})
    ma, kq = da.sql("select jsonb_agg(jsonb_build_object('sach', k.sach, 'loi', k.loi) order by t.i) r from jsonb_array_elements($kq$"
                    + json.dumps(ca2, ensure_ascii=False) + "$kq$::jsonb) with ordinality t(c, i), lateral xq.kiem_tra_loi2(t.c, 'CP1') k")
    thuc2 = kq[0]["r"] if ma in (200, 201) else kq
    lech = [i for i in range(100) if thuc2[i] != mong2[i]] if ma in (200, 201) else [0]
    kiem("KO06 xq.kiem_tra_loi2: 100 bài, cùng kết quả và câu lỗi", not lech, [(ca2[i], mong2[i], thuc2[i]) for i in lech[:1]])
    ma, kq = da.sql("select (xq.kiem_tra_loi_lt('{\"k01\":\"p1\"}'::jsonb, 'LT1')).sach s, (xq.kiem_tra_loi_lt('{\"k99\":\"p1\"}'::jsonb, 'LT1')).loi l")
    kiem("kiem_tra_loi_lt dùng cùng luật", ma in (200, 201) and kq[0]["s"] == {"k01": "p1"} and "không có trong bộ câu" in kq[0]["l"], kq)
    # KO10: cau_dao so với tính lại
    ma, kq = da.sql("select ma_hv, ma_bo, noi_dung from xq.cau_dao")
    bo_all = phan2.nap_bo_cau(DAY / "de_gia")["cau"]
    blt = phan2.nap_bo_lt(DAY / "de_gia")["lt"]
    sai = [x["ma_hv"] for x in kq if x["noi_dung"] != (phan2.cau_cho_may_thi(bo_all[x["ma_bo"]], x["ma_hv"], nap_gia.MA_BUOI) if x["ma_bo"] in bo_all
                                                       else phan2.lt_cho_may_thi(blt[x["ma_bo"]], x["ma_hv"], nap_gia.MA_BUOI))]
    kiem("KO10 cau_dao trên mạng = phan2.cau_cho_may_thi tính lại (76 dòng)", len(kq) == 76 and not sai, sai[:3])


def quet_lo_khoa():
    print("== KO03 quét lộ khóa")
    cam = ["dap_an", "nguon", "giu_thu_tu", "ma_bo", "XQB-LG"]
    tep = sorted({p.name for p in (DAY / "de_gia" / "phim").iterdir()})
    toan = "\n".join(LOG)
    thay = [c for c in cam if re.search(r"(?<![a-z_])" + re.escape(c) + r"(?![a-z_])", toan)]
    kiem(f"KO03 mọi trả lời của hàm công khai ({len(LOG)} lời gọi): không có {', '.join(cam)}", not thay, thay)
    kiem("KO03 mọi trả lời: không có tên tệp phim", not [t for t in tep if t[:16] in toan], [t for t in tep if t[:16] in toan][:3])
    # các cột nội dung trong mọi bảng (trừ cột tên tệp phim cần có để phát phim)
    q = " union all ".join([
        "select 'de_cong_khai.noi_dung' c, count(*) n from xq.de_cong_khai where noi_dung::text ~ '(dap_an|\mnguon\M|giu_thu_tu|XQB-LG)'",
        "select 'cau_dao.noi_dung', count(*) from xq.cau_dao where noi_dung::text ~ '(dap_an|\mnguon\M|giu_thu_tu|ma_bo|XQB-LG|\"phim\")'",
        "select 'su_kien.e', count(*) from xq.su_kien where e::text ~ '(dap_an|\mnguon\M|giu_thu_tu|ma_bo|XQB-LG)'",
        "select 'bai', count(*) from xq.bai b where to_jsonb(b)::text ~ '(dap_an|\mnguon\M|giu_thu_tu|XQB-LG)'",
        "select 'den_muon', count(*) from xq.den_muon x where to_jsonb(x)::text ~ '(dap_an|\mnguon\M|giu_thu_tu|XQB-LG)'",
        "select 'dot', count(*) from xq.dot x where to_jsonb(x)::text ~ '(dap_an|\mnguon\M|giu_thu_tu|XQB-LG)'",
        "select 'buoi', count(*) from xq.buoi x where to_jsonb(x)::text ~ '(dap_an|\mnguon\M|giu_thu_tu|XQB-LG)'"])
    ma, kq = da.sql(q)
    kiem("KO03 trong cơ sở dữ liệu: không bảng nào chứa khóa, nguồn, mã bộ, mã câu ngân hàng", ma in (200, 201) and all(x["n"] == 0 for x in kq), kq)
    # nội dung phát cho thí sinh không chứa khóa


def kiem_su_kien():
    print("== Sự kiện: tên và trường (O0 8.2, 15.4), n liên tục")
    ev = evs()
    ns = [e["n"] for e in ev]
    kiem("n liên tục 1…N, mọi sự kiện có n, luc, loai", ns == list(range(1, len(ns) + 1)) and all({"n", "luc", "loai"} <= set(e) for e in ev), (ns[:3], ns[-3:]))
    yeu = {"mo_vao": {"dot", "ma_vao", "sha_de", "sha_khoa", "sha_cau", "sha_khoa_cau", "ai"}, "bat_dau": {"dot", "han", "han2", "han0", "ai"},
           "khoa_dot": {"dot", "ma_cham", "chua_nhan", "keo_dai", "ai"}, "vao": {"ma_hv", "dot", "de", "may", "token", "han", "han2", "han0", "thiet_bi"},
           "ts_tiep": {"ma_hv", "may", "token", "thiet_bi"}, "mo_lai_vao": {"ma_hv", "may", "token", "thiet_bi"},
           "yc_moi": {"id", "loai_yc", "ma_hv", "may", "dot", "de", "token", "thiet_bi"}, "duyet": {"yc", "dong_y", "han", "han2", "han0", "gio_rieng", "ai"},
           "luu": {"ma_hv", "pb", "tra_loi", "luc_uoc", "cuoi"}, "luu2": {"ma_hv", "pb", "tra_loi", "luc_uoc", "cuoi"},
           "luu_lt": {"ma_hv", "pb", "tra_loi", "luc_uoc", "cuoi"}, "den_muon": {"ma_hv", "pb", "tra_loi", "luc_uoc", "mat_tu"},
           "den_muon2": {"ma_hv", "pb", "tra_loi", "luc_uoc", "mat_tu"}, "den_muon_lt": {"ma_hv", "pb", "tra_loi", "luc_uoc", "mat_tu"},
           "duyet_den_muon": {"ma_hv", "pb", "dong_y", "ai"}, "duyet_den_muon2": {"ma_hv", "pb", "dong_y", "ai"}, "duyet_den_muon_lt": {"ma_hv", "pb", "dong_y", "ai"},
           "nap_tep_bai": {"ma_hv", "pb", "tra_loi", "luc_uoc", "cuoi"}, "nap_tep_bai2": {"ma_hv", "pb", "tra_loi", "luc_uoc", "cuoi"},
           "nap_tep_bai_lt": {"ma_hv", "pb", "tra_loi", "luc_uoc", "cuoi"}, "gia_han": {"ma_hv", "them", "ly_do", "ai"},
           "gia_han_dot": {"dot", "them", "ly_do", "ai"}, "mo_lai": {"ma_hv", "ma_vao", "han", "han2", "han0", "phut_1", "phut_2", "ly_do", "ai"},
           "bai_tu_tep": {"ma_hv", "dot", "de", "may", "token", "pb", "tra_loi", "luc_uoc", "ma_cham", "p2", "lt"}, "khoa_bai": {"ma_hv"},
           "xoa_bai_thu": {"ma_hv"}, "da_xu_ly_tam": {"may"}, "roi_man_hinh": {"ma_hv", "kieu", "ly_do", "tong_giay_may", "phan"}, "dat_lt": {"dot", "bat", "ai"}}
    thieu = {l: [] for l in yeu}
    co = {e["loai"] for e in ev}
    hong = [(e["loai"], sorted(yeu[e["loai"]] - set(e))) for e in ev if e["loai"] in yeu and not yeu[e["loai"]] <= set(e)]
    kiem("mọi sự kiện có đủ trường theo O0 8.2, 15.4", not hong, hong[:3])
    kiem("đã ghi đủ mọi loại sự kiện của O0 (trừ ck_*, sk_*)", not (set(yeu) - co), sorted(set(yeu) - co))
    la = co - set(yeu)
    kiem("không có loại sự kiện ngoài danh sách O0", not la, la)


def cong_cu():
    print("== cc_*: cc_nap (chặn), cc_keo_ve, cc_lam_moi (KO12), cc_xoa_ho_ten")
    d, phim, _ = nap_gia.dung_cau_hinh()
    # đổi de của đợt đã mở: chặn
    d1 = copy.deepcopy(d)
    d1["dot"][0]["de"] = "TH2"
    j = S("cc_nap", d1)
    kiem("cc_nap đổi đề của đợt đã chạy: 409, không đổi gì", loi(j, 409, "Đợt 1"), j)
    d1 = copy.deepcopy(d); d1["dot"][0]["lt"] = None
    kiem("cc_nap bỏ bộ lý thuyết của đợt đã chạy: 409", loi(S("cc_nap", d1), 409))
    d1 = copy.deepcopy(d); d1["thi_sinh"] = [t for t in d1["thi_sinh"] if t["ma_hv"] != "HVK101"]
    j = S("cc_nap", d1)
    kiem("cc_nap làm mất mã đã có bài: 409", loi(j, 409, "HVK101"), j)
    d1 = copy.deepcopy(d); d1["dot"] = d1["dot"][1:]
    kiem("cc_nap bỏ đợt đã chạy: 409", loi(S("cc_nap", d1), 409))
    kiem("cc_nap thiếu khối: 400", loi(S("cc_nap", {"buoi": {}}), 400))
    j = S("cc_nap", {"chi_doc": True})
    kiem("cc_nap chi_doc: dot_tt, ma_co_bai, phim", ok_(j) and len(j["dot_tt"]) == 5 and "HVK101" in j["ma_co_bai"] and len(j["phim"]) == 18
         and j["dot_tt"][0] == {"so": 1, "tt": "da_khoa", "lt_bat": True}, (len(j.get("phim", [])), j.get("dot_tt"), len(j.get("ma_co_bai", []))))
    d1 = copy.deepcopy(d); d1["dot"][1]["gio"] = "09:00"; d1["buoi"]["ngay"] = "2026-12-27"
    kiem("cc_nap đổi giờ đợt (không đổi de, cau, lt): nhận", ok_(S("cc_nap", d1)) and R("gt_tt", {"token": Q})["dots"][1]["gio"] == "09:00")
    kiem("cc_nap giữ trạng thái đợt cũ", ban_dau_dot(1)["tt"] == "da_khoa" and bai("HVK101") is not None)
    ma, kq = da.sql("select so, giay_lt, giay_phan_2, giay_lam from xq.dot order by so")
    kiem("17.2 cc_nap lưu thời gian riêng đợt: đợt 2 (null, 300, 300), đợt 5 (120, null, 90), đợt khác null",
         ma in (200, 201) and [(x["so"], x["giay_lt"], x["giay_phan_2"], x["giay_lam"]) for x in kq]
         == [(1, None, None, None), (2, None, 300, 300), (3, None, None, None), (4, None, None, None), (5, 120, None, 90)], kq)
    # cc_keo_ve
    j = S("cc_keo_ve", {"tu": 0})
    kiem("cc_keo_ve tu 0: tối đa 2000 dòng theo n, tong đúng", ok_(j) and len(j["dong"]) == min(2000, j["tong"]) and [e["n"] for e in j["dong"]] == list(range(1, len(j["dong"]) + 1)), j["tong"])
    tong = j["tong"]
    j2 = S("cc_keo_ve", {"tu": tong - 3})
    kiem("cc_keo_ve tu = tong − 3: đúng 3 dòng cuối", [e["n"] for e in j2["dong"]] == [tong - 2, tong - 1, tong])
    # KO12
    j = S("cc_lam_moi", {"ma_buoi": nap_gia.MA_BUOI, "da_keo_toi": tong - 1})
    kiem("KO12 cc_lam_moi khi chưa kéo hết: 409, không xóa gì", loi(j, 409, "Chưa kéo về hết") and S("cc_keo_ve", {"tu": 0})["tong"] == tong, j)
    kiem("cc_lam_moi sai mã buổi: 409", loi(S("cc_lam_moi", {"ma_buoi": "KHAC", "da_keo_toi": tong}), 409))
    kiem("cc_xoa_ho_ten sai mã buổi: 409", loi(S("cc_xoa_ho_ten", {"ma_buoi": "KHAC"}), 409))
    j = S("cc_xoa_ho_ten", {"ma_buoi": nap_gia.MA_BUOI})
    kiem("cc_xoa_ho_ten: ok, số thí sinh, họ tên rỗng, mã giữ nguyên", ok_(j) and j["so"] == 19, j)
    ma, kq = da.sql("select count(*) filter (where ho_ten = '') k, count(*) n, count(*) filter (where nhom is not null and may is not null) m from xq.thi_sinh")
    kiem("thi_sinh: 19 dòng, họ tên rỗng, nhóm và máy giữ nguyên", kq[0] == {"k": 19, "n": 19, "m": 19}, kq)
    j = S("cc_lam_moi", {"ma_buoi": nap_gia.MA_BUOI, "da_keo_toi": tong})
    kiem("cc_lam_moi khi đã kéo hết: ok", ok_(j) and j["da_xoa_toi"] == tong, j)
    ma, kq = da.sql("select (select count(*) from xq.su_kien) s, (select count(*) from xq.bai) b, (select count(*) from xq.dot_tt where tt <> 'chua_mo') t, "
                    "(select count(*) from xq.dot_tt) d, (select count(*) from xq.nhan_vien) nv, (select count(*) from xq.cau_dao) cd, (select count(*) from xq.phien_nv) pn")
    kiem("cc_lam_moi: xóa trạng thái (nhật ký, bài, phiên), giữ cấu hình và PIN, dot_tt về chua_mo",
         kq[0] == {"s": 0, "b": 0, "t": 0, "d": 5, "nv": 2, "cd": 76, "pn": 0}, kq)
    kiem("sau cc_lam_moi: phiên cũ hết, vào lại bằng PIN", loi(R("ql_tt", {"token": Q}), 401) and ok_(R("nv_vao", {"vai": "quan_ly", "pin": QL_PIN, "ten": "q"})))
    j = R("ts_vao", {"may": "01", "ma_hv": "HVK101", "ma_vao": "123456"})
    kiem("sau cc_lam_moi: ts_vao -> 423 Đợt chưa mở", loi(j, 423), j)


def main():
    print(f"Dự án thử {da.ma}. Phép kiểm O2 + O3.", flush=True)
    t0 = time.time()
    thiet_lap()
    dang_nhap()
    dot1_vao()
    dot1_vao_muon()
    dot1_lt_va_roi()
    gia_han_dot1()
    pha_va_den_muon_dot1()
    mv2 = khoa_dot1()
    dot2(mv2)
    dot3()
    sau_khoa()
    dot5_giay_rieng()
    ko06()
    pin_va_dang_nhap_lai()
    quet_lo_khoa()
    kiem_su_kien()
    cong_cu()
    S("kiem_gio", {"tha": True})
    S("kiem_xoa_het")
    print(f"\nđạt {DAT}/{TONG}   ({time.time() - t0:.0f} giây)")
    return 0 if DAT == TONG else 1


if __name__ == "__main__":
    sys.exit(main())
