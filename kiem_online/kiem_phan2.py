# -*- coding: utf-8 -*-
"""Phép kiểm tự chạy cho phan2.py và đoạn JS của xem_cau_p2.py (ĐT3 mục 11: K110, K115, K115b, K116, so dao JS–Python).
Chạy:  python -X utf8 kiem_phan2.py      (cần tao_de_gia_p2.py đã chạy; cần node)"""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parent / "cong_cu_online"))
import phan2  # noqa: E402
import xem_cau_p2  # noqa: E402

DE_GIA = DAY / "de_gia"
KQ = []


def kiem(ten, ok, chi_tiet=""):
    KQ.append(bool(ok))
    print(("  đạt  " if ok else "  HỎNG ") + ten + (f"  [{chi_tiet}]" if chi_tiet and not ok else ""))


def doc(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def ghi(p, d):
    Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def thu(sua):
    """Chép de_gia sang thư mục tạm, áp sua(thu_muc), nạp; trả kết quả nap_bo_cau."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "de"
        shutil.copytree(DE_GIA, d)
        sua(d)
        return phan2.nap_bo_cau(d)


def co(n, tep, truong, bo=None, chung=False):
    """Có lỗi đúng tệp, trường; lỗi nằm đúng chỗ chặn (bộ hoặc chung)."""
    dung = [l for l in n["loi"] if l["tep"] == tep and (l["truong"] == truong or l["truong"].startswith(truong + "."))]
    if chung:
        return bool(dung) and any(l in n["loi_chung"] for l in dung)
    return bool(dung) and bo is not None and any(l in n["loi_bo"].get(bo, []) for l in dung)


def k110():
    print("K110 nạp và kiểm")
    n0 = thu(lambda d: None)
    kiem("đề giả sạch, không lỗi", not n0["loi"], n0["loi"])

    def sua_cau(ma, f):
        def g(d):
            p = d / "cau" / f"{ma}.json"; x = doc(p); f(x); ghi(p, x)
        return g

    def sua_khoa(ma, f):
        def g(d):
            p = d / "khoa_cau" / f"{ma}.json"; x = doc(p); f(x); ghi(p, x)
        return g

    def sua_buoi(f):
        def g(d):
            p = d / "buoi.json"; x = doc(p); f(x); ghi(p, x)
        return g

    def doi_phim(d):
        x = doc(d / "cau" / "CP3.json")
        (d / "phim" / x["cau"][1]["phim"]["tep"]).unlink()

    def mo_sai_ten(d):
        shutil.copy(d / "cau" / "CP1.json", d / "cau" / "cp5.json")

    def dung_xoa_khoa(d):
        (d / "khoa_cau" / "CP2.json").unlink()

    ca = [
        ("bộ 4 câu", sua_cau("CP1", lambda x: x["cau"].pop()), "cau/CP1.json", "cau", "CP1"),
        ("phương án trùng id", sua_cau("CP2", lambda x: x["cau"][0]["phuong_an"][1].__setitem__(0, "p1")), "cau/CP2.json", "cau.f1.phuong_an", "CP2"),
        ("thiếu phim", doi_phim, "cau/CP3.json", "cau.f2.phim.tep", "CP3"),
        ("kích thước phim sai", sua_cau("CP4", lambda x: x["cau"][2]["phim"].__setitem__("rong", 999)), "cau/CP4.json", "cau.f3.phim", "CP4"),
        ("cau_dan rỗng", sua_cau("CP1", lambda x: x["cau"][3].__setitem__("cau_dan", "  ")), "cau/CP1.json", "cau.f4.cau_dan", "CP1"),
        ("id câu sai luật", sua_cau("CP2", lambda x: x["cau"][4].__setitem__("id", "F 5")), "cau/CP2.json", "cau.F 5.id", "CP2"),
        ("id câu trùng", sua_cau("CP3", lambda x: x["cau"][4].__setitem__("id", "f1")), "cau/CP3.json", "cau.f1.id", "CP3"),
        ("1 phương án", sua_cau("CP4", lambda x: x["cau"][0].__setitem__("phuong_an", [["p1", "a"]])), "cau/CP4.json", "cau.f1.phuong_an", "CP4"),
        ("7 phương án", sua_cau("CP1", lambda x: x["cau"][0].__setitem__("phuong_an", [[f"p{i}", "a"] for i in range(7)])), "cau/CP1.json", "cau.f1.phuong_an", "CP1"),
        ("ma_bo khác tên tệp", sua_cau("CP2", lambda x: x.__setitem__("ma_bo", "CP9")), "cau/CP2.json", "ma_bo", "CP2"),
        ("tên tệp sai luật", mo_sai_ten, "cau/cp5.json", "tên tệp", "cp5"),
        ("khóa thiếu câu", sua_khoa("CP3", lambda x: x["dap_an"].pop("f4")), "khoa_cau/CP3.json", "dap_an.f4", "CP3"),
        ("khóa thừa câu", sua_khoa("CP3", lambda x: x["dap_an"].__setitem__("f9", ["p1"])), "khoa_cau/CP3.json", "dap_an.f9", "CP3"),
        ("đáp án không có trong câu", sua_khoa("CP4", lambda x: x["dap_an"].__setitem__("f1", ["p9"])), "khoa_cau/CP4.json", "dap_an.f1", "CP4"),
        ("danh sách đáp án rỗng", sua_khoa("CP1", lambda x: x["dap_an"].__setitem__("f2", [])), "khoa_cau/CP1.json", "dap_an.f2", "CP1"),
        ("khóa ma_bo khác tên tệp", sua_khoa("CP2", lambda x: x.__setitem__("ma_bo", "CP1")), "khoa_cau/CP2.json", "ma_bo", "CP2"),
        ("thiếu tệp khóa", dung_xoa_khoa, "khoa_cau/CP2.json", "-", "CP2"),
        ("đợt trỏ bộ không có", sua_buoi(lambda x: x["dot"][8].__setitem__("cau", "CP9")), "buoi.json", "dot 9.cau", "CP9"),
        ("có cau mà thiếu giay_phan_2", sua_buoi(lambda x: x.pop("giay_phan_2")), "buoi.json", "giay_phan_2", "CP1"),
    ]
    for ten, f, tep, tr, bo in ca:
        n = thu(f)
        kiem(f"{ten}: báo {tep} · {tr}, chặn bộ {bo}", co(n, tep, tr, bo=bo), [l for l in n["loi"]][:3])
    # các bộ khác không bị chặn oan
    n = thu(sua_cau("CP1", lambda x: x["cau"].pop()))
    kiem("lỗi ở CP1 không chặn CP2–CP4", all(not n["loi_bo"].get(m) for m in ("CP2", "CP3", "CP4")))
    n = thu(sua_buoi(lambda x: x["diem"].__setitem__("he_so_4_tang", 0.8)))
    kiem("khối diem lệch công thức: lỗi chung, chặn mọi đợt", co(n, "buoi.json", "diem", chung=True))
    n = thu(sua_buoi(lambda x: x.pop("diem")))
    kiem("thiếu khối diem: lỗi chung, trang vẫn có hệ số mặc định", co(n, "buoi.json", "diem", chung=True) and n["diem_mac_dinh"] and n["diem"]["he_so_4_tang"] == 0.7)
    n = thu(lambda d: shutil.rmtree(d / "cau"))
    kiem("thiếu cả thư mục cau/: không ném lỗi", isinstance(n["loi"], list))
    n = thu(lambda d: (d / "cau" / "CP1.json").write_text("{không phải json", encoding="utf-8"))
    kiem("tệp JSON hỏng: báo lỗi, không ném lỗi", any(l["tep"] == "cau/CP1.json" and l["truong"] == "-" for l in n["loi"]))


def k117():
    print("K117 nạp và kiểm bộ lý thuyết")
    n0 = phan2.nap_bo_lt(DE_GIA)
    kiem("đề giả lý thuyết sạch, không lỗi, có LT1", not n0["loi"] and "LT1" in n0["lt"] and "LT1" in n0["khoa"] and n0["diem_lt"]["moi_cau"] == 0.5, n0["loi"])

    def tl(ma, f):
        def g(d):
            p = d / "lt" / f"{ma}.json"; x = doc(p); f(x); ghi(p, x)
        return g

    def tk(ma, f):
        def g(d):
            p = d / "khoa_lt" / f"{ma}.json"; x = doc(p); f(x); ghi(p, x)
        return g

    def tb(f):
        def g(d):
            p = d / "buoi.json"; x = doc(p); f(x); ghi(p, x)
        return g

    def lam(sua):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "de"
            shutil.copytree(DE_GIA, d)
            sua(d)
            return phan2.nap_bo_lt(d)

    def co_lt(n, tep, truong, bo=None, chung=False):
        dung = [l for l in n["loi"] if l["tep"] == tep and (l["truong"] == truong or l["truong"].startswith(truong + "."))]
        nguon = n["loi_chung"] if chung else n["loi_bo"].get(bo, [])
        return bool(dung) and any(l in nguon for l in dung)

    ca = [
        ("19 câu", tl("LT1", lambda x: x["cau"].pop()), "lt/LT1.json", "cau"),
        ("21 câu", tl("LT1", lambda x: x["cau"].append(dict(x["cau"][0], id="k21"))), "lt/LT1.json", "cau"),
        ("id câu trùng", tl("LT1", lambda x: x["cau"][3].__setitem__("id", "k01")), "lt/LT1.json", "cau.k01.id"),
        ("id câu sai luật", tl("LT1", lambda x: x["cau"][3].__setitem__("id", "K 4")), "lt/LT1.json", "cau.K 4.id"),
        ("phương án trùng id", tl("LT1", lambda x: x["cau"][1]["phuong_an"][1].__setitem__(0, "p1")), "lt/LT1.json", "cau.k02.phuong_an"),
        ("cau_dan rỗng", tl("LT1", lambda x: x["cau"][5].__setitem__("cau_dan", " ")), "lt/LT1.json", "cau.k06.cau_dan"),
        ("giu_thu_tu không phải true/false", tl("LT1", lambda x: x["cau"][4].__setitem__("giu_thu_tu", "co")), "lt/LT1.json", "cau.k05.giu_thu_tu"),
        ("ma_bo khác tên tệp", tl("LT1", lambda x: x.__setitem__("ma_bo", "LT9")), "lt/LT1.json", "ma_bo"),
        ("khóa thiếu câu", tk("LT1", lambda x: x["dap_an"].pop("k20")), "khoa_lt/LT1.json", "dap_an.k20"),
        ("khóa đáp án ngoài câu", tk("LT1", lambda x: x["dap_an"].__setitem__("k03", ["p9"])), "khoa_lt/LT1.json", "dap_an.k03"),
        ("thiếu tệp khóa", lambda d: (d / "khoa_lt" / "LT1.json").unlink(), "khoa_lt/LT1.json", "-"),
        ("đợt trỏ bộ không có", tb(lambda x: x["dot"][0].__setitem__("lt", "LT9")), "buoi.json", "dot 1.lt"),
    ]
    for ten, f, tep, tr in ca:
        n = lam(f)
        bo = "LT9" if ten == "đợt trỏ bộ không có" else "LT1"
        kiem(f"{ten}: báo {tep} · {tr}, chặn bộ {bo}", co_lt(n, tep, tr, bo=bo), n["loi"][:3])
    n = lam(tb(lambda x: x["diem_lt"].__setitem__("moi_cau", 0.4)))
    kiem("diem_lt lệch công thức (0,4 × 20 ≠ 10): lỗi chung", co_lt(n, "buoi.json", "diem_lt", chung=True))
    n = lam(tb(lambda x: x.pop("diem_lt")))
    kiem("thiếu diem_lt khi có đợt dùng lt: lỗi chung", co_lt(n, "buoi.json", "diem_lt", chung=True))
    n = lam(lambda d: shutil.rmtree(d / "lt"))
    kiem("thiếu thư mục lt/: báo thiếu tệp, không ném lỗi", any(l["tep"] == "lt/LT1.json" for l in n["loi"]))
    n = lam(lambda d: (d / "buoi.json").unlink())
    kiem("thiếu buoi.json: lỗi chung, không ném lỗi", any(l["tep"] == "buoi.json" for l in n["loi_chung"]))
    n = lam(lambda d: (d / "lt" / "LT1.json").write_text("{không phải json", encoding="utf-8"))
    kiem("tệp lt hỏng: báo lỗi, không ném lỗi", any(l["tep"] == "lt/LT1.json" and l["truong"] == "-" for l in n["loi"]))


def k118():
    print("K118 đảo, chấm, điểm lý thuyết")
    n = phan2.nap_bo_lt(DE_GIA)
    bo, khoa, dm = n["lt"]["LT1"], n["khoa"]["LT1"], n["diem_lt"]
    a = [phan2.lt_cho_may_thi(bo, "THU03", "XQ2627-THU") for _ in range(4)]
    b = phan2.lt_cho_may_thi(phan2.nap_bo_lt(DE_GIA)["lt"]["LT1"], "THU03", "XQ2627-THU")
    kiem("đảo ổn định: cùng mã, nhiều lần, sau nạp lại: cùng thứ tự", all(x == a[0] for x in a) and b == a[0])
    kiem("mã khác hay buổi khác cho thứ tự khác",
         any(phan2.lt_cho_may_thi(bo, f"THU{i:02d}", "XQ2627-THU") != a[0] for i in range(1, 11))
         and phan2.lt_cho_may_thi(bo, "THU03", "XQ2627-GIA") != a[0])
    ra = a[0]["cau"]
    kiem("gói máy thi: 20 câu, không phim, không lộ khóa, cờ, mã bộ",
         len(ra) == 20 and all(set(c) == {"id", "cau_dan", "phuong_an"} for c in ra) and "ma_bo" not in a[0]
         and sorted(c["id"] for c in ra) == sorted(c["id"] for c in bo["cau"]))
    kiem("thứ tự câu khác thứ tự gốc, mỗi câu còn đủ 4 phương án",
         [c["id"] for c in ra] != [c["id"] for c in bo["cau"]] and all(sorted(p[0] for p in c["phuong_an"]) == ["p1", "p2", "p3", "p4"] for c in ra))
    giu = True
    for i in range(50):
        r = phan2.lt_cho_may_thi(bo, f"HV{i:05d}", "XQ2627-THU")["cau"]
        giu &= [p[0] for c in r if c["id"] == "k05" for p in c["phuong_an"]] == ["p1", "p2", "p3", "p4"]
    kiem("câu giu_thu_tu (k05) không đảo phương án (50 mã)", giu)
    dap = {c["id"]: khoa["dap_an"][c["id"]][0] for c in bo["cau"]}
    kiem("chấm 20/20", phan2.cham_lt(phan2.kiem_tra_loi2(dap, bo), bo, khoa) == 20)
    kiem("chấm 0/20 (chọn toàn phương án sai)", phan2.cham_lt(phan2.kiem_tra_loi2({k: ("p1" if v != "p1" else "p2") for k, v in dap.items()}, bo), bo, khoa) == 0)
    kiem("chấm 0/20 khi bỏ trống", phan2.cham_lt(phan2.kiem_tra_loi2({}, bo), bo, khoa) == 0)
    nua = {k: (v if i % 2 == 0 else "p1" if v != "p1" else "p2") for i, (k, v) in enumerate(dap.items())}
    kiem("chấm 10/20", phan2.cham_lt(phan2.kiem_tra_loi2(nua, bo), bo, khoa) == 10)
    kh2 = copy.deepcopy(khoa)
    sai = "p1" if dap["k01"] != "p1" else "p2"
    kh2["dap_an"]["k01"] = [dap["k01"], sai]
    kiem("câu có hai đáp án được nhận: cả hai đều tính đúng",
         phan2.cham_lt({"k01": sai}, bo, kh2) == 1 and phan2.cham_lt({"k01": dap["k01"]}, bo, kh2) == 1 and phan2.cham_lt({"k01": sai}, bo, khoa) == 0)
    tinh = lambda so: phan2.cham.lam_tron(phan2.diem_lt(so, dm))
    kiem("điểm lý thuyết 20 → 10,00; 0 → 0,00; 13 → 6,50; 7 → 3,50", (tinh(20), tinh(0), tinh(13), tinh(7)) == ("10,00", "0,00", "6,50", "3,50"))
    kiem("làm tròn nửa lên (moi_cau 0,125 × 1 → 0,13)", phan2.cham.lam_tron(phan2.diem_lt(1, {"moi_cau": 0.125})) == "0,13")


def k115():
    print("K115, K115b đảo")
    n = phan2.nap_bo_cau(DE_GIA)
    bo = n["cau"]["CP4"]
    a = [phan2.cau_cho_may_thi(bo, "HV00007", "XQ2627-GIA") for _ in range(5)]
    n2 = phan2.nap_bo_cau(DE_GIA)  # nạp lại như bật lại máy chủ
    b = phan2.cau_cho_may_thi(n2["cau"]["CP4"], "HV00007", "XQ2627-GIA")
    kiem("K115 cùng mã, nhiều lần, sau nạp lại: cùng thứ tự", all(x == a[0] for x in a) and b == a[0])
    kiem("K115 mã khác hay buổi khác cho thứ tự khác (ít nhất một)",
         any(phan2.cau_cho_may_thi(bo, f"HV{i:05d}", "XQ2627-GIA") != a[0] for i in range(1, 20))
         and phan2.cau_cho_may_thi(bo, "HV00007", "THU") != a[0])
    ra = a[0]["cau"]
    kiem("gói máy thi không lộ khóa, mã bộ, tên phim, cờ",
         all(set(c) == {"id", "cau_dan", "rong", "cao", "phuong_an"} for c in ra) and "ma_bo" not in a[0])
    khoa = n["khoa"]["CP4"]["dap_an"]
    dem = {c["id"]: {x: 0 for x in "ABCD"} for c in bo["cau"]}
    giu_ok, tt_goc = True, [c["id"] for c in bo["cau"]]
    khac_tt = set()
    for i in range(200):
        r = phan2.cau_cho_may_thi(bo, f"HV{i:05d}", "XQ2627-LG")["cau"]
        khac_tt.add(tuple(c["id"] for c in r))
        for c in r:
            ids = [p[0] for p in c["phuong_an"]]
            if c["id"] == "f2":
                giu_ok &= ids == ["p1", "p2", "p3", "p4"]
            dem[c["id"]]["ABCD"[ids.index(khoa[c["id"]][0])]] += 1
    bad = {cid: v for cid, v in dem.items() if cid != "f2" and not all(15 <= 100 * x / 200 <= 35 for x in v.values())}
    kiem("K115b phương án đúng rơi mỗi chữ A–D trong 15–35% (từng câu, 200 mã)", not bad, bad)
    kiem("K115b câu giu_thu_tu luôn giữ thứ tự phương án", giu_ok)
    kiem("K115b thứ tự 5 câu đa dạng (nhiều hơn 20 hoán vị trong 200 mã)", len(khac_tt) > 20, len(khac_tt))


def k116():
    print("K116 chấm và điểm")
    n = phan2.nap_bo_cau(DE_GIA)
    bo, khoa, dm = n["cau"]["CP4"], n["khoa"]["CP4"], n["diem"]

    def diem(tl, t4=7):
        tl = phan2.kiem_tra_loi2(tl, bo)
        c = phan2.cham2(tl, bo, khoa)
        return c["so_dung"], phan2.cham.lam_tron(phan2.diem_th(t4, c["so_dung"], dm))

    kiem("3 câu đúng, f5 trống → 6,70", diem({"f1": "p3", "f2": "p1", "f3": "p4", "f4": "p4"}) == (3, "6,70"))
    kiem("0 câu đúng → 4,90", diem({"f1": "p1", "f2": "p2", "f3": "p1", "f4": "p1", "f5": "p2"}) == (0, "4,90"))
    kiem("5 câu đúng → 7,90", diem({"f1": "p3", "f2": "p1", "f3": "p2", "f4": "p4", "f5": "p1"}) == (5, "7,90"))
    kiem("phần 2 trống → 4,90", diem({}) == (0, "4,90"))
    kiem("giá trị rỗng hay None là bỏ trống", diem({"f1": "", "f2": None}) == (0, "4,90"))
    kh2 = copy.deepcopy(khoa)
    kh2["dap_an"]["f1"] = ["p3", "p1"]
    c = phan2.cham2({"f1": "p1"}, bo, kh2)
    c0 = phan2.cham2({"f1": "p3"}, bo, kh2)
    kiem("câu có hai đáp án được nhận: chọn phương án thứ hai vẫn đúng", c["so_dung"] == 1 and c0["so_dung"] == 1 and c["trong"] == ["f2", "f3", "f4", "f5"])
    kiem("chưa có điểm 4 tầng → None", phan2.diem_th(None, 3, dm) is None)
    kiem("làm tròn nửa lên (6,25 × 0,7 + 0,6 = 4,975 → 4,98)", phan2.cham.lam_tron(phan2.diem_th("6.25", 1, dm)) == "4,98")
    for ten, tl in (("câu lạ", {"f9": "p1"}), ("phương án lạ", {"f1": "p9"}), ("không phải bảng", ["f1"]), ("phương án không phải chuỗi", {"f1": 3})):
        try:
            phan2.kiem_tra_loi2(tl, bo); kiem(f"kiem_tra_loi2 từ chối {ten}", False)
        except ValueError as e:
            kiem(f"kiem_tra_loi2 từ chối {ten} (câu báo tiếng Việt)", any(w in str(e) for w in ("câu", "phương án", "bài")), e)


def chay_node(inp):
    with tempfile.TemporaryDirectory() as tmp:
        js, dat = Path(tmp) / "t.js", Path(tmp) / "in.json"
        dat.write_text(json.dumps(inp, ensure_ascii=False), encoding="utf-8")
        js.write_text(xem_cau_p2.JS_LOI + r"""
const fs = require('fs');
(async () => {
  const inp = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), out = {dao: [], cau: [], diem: [], diem_lt: []};
  for (const [hat, n] of inp.dao) out.dao.push(await dao(hat, n));
  for (const [hv, buoi] of inp.cau) out.cau.push(await cauChoMay(inp.bo, hv, buoi));
  for (const [t4, d] of inp.diem) out.diem.push(diemTh(t4, d, inp.he_so));
  for (const [so, m] of inp.diem_lt) out.diem_lt.push(diemLt(so, m));
  console.log(JSON.stringify(out));
})();""", encoding="utf-8")
        r = subprocess.run(["node", str(js), str(dat)], capture_output=True, text=True, encoding="utf-8", timeout=120)
        if r.returncode:
            raise RuntimeError(r.stderr)
        return json.loads(r.stdout)


def so_js():
    print("So dao JS với Python")
    dao_in = [[f"XQ2627-LG|CP{i % 4 + 1}|HV{i:05d}|" + ("cau" if i % 3 == 0 else f"f{i % 5 + 1}"), 2 + i % 5] for i in range(194)]
    dao_in += [["Đợt bù|CPĐ|HV00001|cau", 5], ["a", 1], ["", 6], ["x" * 300, 6], ["ê|ư|ơ", 4], ["XQ2627-GIA|CP4|HV00137|cau", 5]]
    n = phan2.nap_bo_cau(DE_GIA)
    bo = n["cau"]["CP4"]
    bo_js = {"ma_bo": "CP4", "cau": [{"id": c["id"], "giu": bool(c.get("giu_thu_tu")), "pa": c["phuong_an"]} for c in bo["cau"]]}
    cau_in = [[f"HV{i:05d}", "XQ2627-GIA"] for i in range(1, 41)]
    diem_in = [["7", 3], ["7,0", 3], ["0", 0], ["10", 5], ["6,25", 1], ["6.25", 1], ["8,75", 4], ["9,99", 2], ["0,05", 5], ["3,333", 2]]
    dlt_in = [[20, "0.5"], [0, "0.5"], [13, "0.5"], [7, "0.5"], [1, "0.125"], [3, "0.333"], [19, "0.5"]]
    out = chay_node({"dao": dao_in, "bo": bo_js, "cau": cau_in, "diem": diem_in, "diem_lt": dlt_in, "he_so": {"he_so_4_tang": "0.7", "moi_cau_phim": "0.6"}})
    sai = [x for x, j in zip(dao_in, out["dao"]) if phan2.dao(x[0], x[1]) != j]
    kiem(f"dao JS = Python trên {len(dao_in)} hạt giống (gồm chữ Việt, chuỗi dài, n = 1)", not sai, sai[:2])
    py = [[[x["id"], [p[0] for p in x["phuong_an"]]] for x in phan2.cau_cho_may_thi(bo, hv, b)["cau"]] for hv, b in cau_in]
    js = [[[x["id"], x["pa"]] for x in r] for r in out["cau"]]
    kiem(f"cauChoMay JS = cau_cho_may_thi Python trên {len(cau_in)} mã", py == js)
    py_d = [phan2.cham.lam_tron(phan2.diem_th(t.replace(",", "."), d, {"he_so_4_tang": 0.7, "moi_cau_phim": 0.6})) for t, d in diem_in]
    py_l = [phan2.cham.lam_tron(phan2.diem_lt(so, {"moi_cau": m})) for so, m in dlt_in]
    kiem("diemLt JS = diem_lt Python (làm tròn nửa lên)", py_l == out["diem_lt"], (py_l, out["diem_lt"]))
    lt = phan2.nap_bo_lt(DE_GIA)["lt"]["LT1"]
    lt_js = {"ma_bo": "LT1", "cau": [{"id": c["id"], "giu": bool(c.get("giu_thu_tu")), "pa": c["phuong_an"]} for c in lt["cau"]]}
    o2 = chay_node({"dao": [], "bo": lt_js, "cau": cau_in, "diem": [], "diem_lt": [], "he_so": {}})
    py2 = [[[x["id"], [p[0] for p in x["phuong_an"]]] for x in phan2.lt_cho_may_thi(lt, hv, b)["cau"]] for hv, b in cau_in]
    kiem(f"cauChoMay JS = lt_cho_may_thi Python (20 câu) trên {len(cau_in)} mã", py2 == [[[x["id"], x["pa"]] for x in r] for r in o2["cau"]])
    kiem("diemTh JS = diem_th Python (làm tròn nửa lên)", py_d == out["diem"], (py_d, out["diem"]))


if __name__ == "__main__":
    k110(); k117(); k115(); k116(); k118(); so_js()
    print(f"\nđạt {sum(KQ)}/{len(KQ)}")
    sys.exit(0 if all(KQ) else 1)
