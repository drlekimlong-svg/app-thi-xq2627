# -*- coding: utf-8 -*-
"""Kiểm doi_chieu_th.js và tong_hop_th.js bằng node so với APP_THI/cham.py và phan_tich.tong_hop_de (đặc tả trang thực hành 7.2).
Không gọi Supabase, không ghi gì vào APP_THI. Chạy: python -X utf8 kiem_online/kiem_doi_chieu_th.py [--so 500] [--hat 7]"""
import argparse
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
GOC = Path(__file__).resolve().parents[1]
APP_THI = GOC.parents[1] / "APP_THI"
sys.path[:0] = [str(APP_THI), str(GOC / "cong_cu_online")]
import cham  # noqa: E402
import cham_mau  # noqa: E402
import phan_tich  # noqa: E402
import th_chung  # noqa: E402

WEB = GOC / "web_online"
NODE = r"""
const fs = require('fs'), path = require('path');
const [, f, web] = process.argv;
const DC = require(path.join(web, 'doi_chieu_th.js')), TH = require(path.join(web, 'tong_hop_th.js'));
const g = JSON.parse(fs.readFileSync(f, 'utf8'));
const xet = g.bai.map(x => DC.xet(x.tl, g.khoa[x.khoa], g.chung));
const tong = g.nhom.map(n => TH.tinh(n.ds, g.khoa[n.khoa], g.chung, n.de));
fs.writeFileSync(f + '.ra', JSON.stringify({xet, tong}));
"""


def nap_bo():
    """[(tên, chung, khóa đầy đủ, đề)]: ba khóa đề giả và khóa mẫu P13."""
    dg = GOC / "kiem_online" / "de_gia"
    chung = json.loads((dg / "chung.json").read_text("utf-8"))
    bo = []
    for t in ("TH1", "TH2", "TH3"):
        bo.append((t, chung, json.loads((dg / "khoa" / f"{t}.json").read_text("utf-8")), json.loads((dg / "de" / f"{t}.json").read_text("utf-8"))))
    bo.append(("MAU", cham_mau.CHUNG, cham_mau.KHOA, {"tinh_huong": "Khóa mẫu", **cham_mau.DE}))
    return bo


def bai_ngau_nhien(rd, chung, khoa, de):
    gh = chung["gioi_han"]
    tl = {"a": {}, "b": [], "c": {}, "d": {}}
    for o in chung["tang_a"]:
        if rd.random() > 0.12:
            tl["a"][o["id"]] = rd.choice(o["lua_chon"])[0]
    dh = khoa["b"]["dau_hieu"]
    for _ in range(rd.randint(0, gh["so_dau"] + 1)):
        nhan = rd.choice(chung["nhan_dau"])[0]
        if dh and rd.random() < 0.75:
            h = rd.choice(dh)
            if h.get("nhan_nhan") and rd.random() < 0.7:
                nhan = rd.choice(h["nhan_nhan"])
            if h["vong"]:
                v = rd.choice(h["vong"])
                if rd.random() < 0.15:
                    x, y = v["x"] + v["r"], v["y"]          # đúng mép vòng
                else:
                    k = rd.random() * 1.35 * v["r"]
                    ang = rd.random() * 6.2832
                    x, y = round(v["x"] + k * __import__("math").cos(ang)), round(v["y"] + k * __import__("math").sin(ang))
            else:
                x, y = rd.randint(0, de["phim"]["rong"]), rd.randint(0, de["phim"]["cao"])
        else:
            x, y = rd.randint(0, de["phim"]["rong"]), rd.randint(0, de["phim"]["cao"])
        tl["b"].append({"x": x, "y": y, "nhan": nhan})
    kc = khoa["c"]
    cho_vd = [m for m, _ in chung["van_de"]]
    gd = list((kc["van_de"].get("gan_dung") or {}).keys())
    r = rd.random()
    if r > 0.1:
        tl["c"]["van_de"] = rd.choice(kc["van_de"]["dung"]) if r < 0.4 else rd.choice(gd) if gd and r < 0.65 else rd.choice(cho_vd)
    if rd.random() > 0.1:
        tl["c"]["tin_cay"] = rd.choice(chung["tin_cay"])[0]
    tl["c"]["chua_tra_loi"] = rd.sample([m for m, _ in chung["chua_tra_loi"]], rd.randint(0, 3))
    tl["d"]["viec"] = rd.sample(list(khoa["d"]["viec"]), rd.randint(0, min(5, len(khoa["d"]["viec"]))))
    tl["d"]["ket_luan"] = "kết luận thử" if rd.random() > 0.3 else ""
    return tl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--so", type=int, default=500)
    ap.add_argument("--hat", type=int, default=7)
    ar = ap.parse_args()
    rd = random.Random(ar.hat)
    bo = nap_bo()
    mau_bai = (cham_mau.BAI, "MAU")        # bài mẫu KH lượng giá 0.3 mục 5.8
    khoa_hv = {t: th_chung.khoa_hv(k) for t, _, k, _ in bo}
    chung_hv = {t: th_chung.chung_hv(c) for t, c, _, _ in bo}
    # DoiChieu cần gioi_han, tang_a, nhan_dau... của chung: dùng chung_hv của từng bộ; các bộ có cùng danh mục thì gộp một tệp chung được.
    bai, nhom = [mau_bai], {}
    for i in range(ar.so):
        t, c, k, d = bo[i % len(bo)]
        bai.append((bai_ngau_nhien(rd, c, k, d), t))
    ch = {t: c for t, c, _, _ in bo}
    kq_py, loi = [], []
    for tl, t in bai:
        _, c, k, _d = next(x for x in bo if x[0] == t)
        kq_py.append(cham.cham(tl, k, c, d_tay=cham.F(0)))
    # node nhận từng chung riêng: ghi mỗi bộ một lần chạy
    ket_qua = {}
    with tempfile.TemporaryDirectory() as tmp:
        for t, c, k, d in bo:
            ds = [tl for tl, tt in bai if tt == t]
            f = Path(tmp) / f"{t}.json"
            f.write_text(json.dumps({"chung": chung_hv[t], "khoa": {t: khoa_hv[t]}, "bai": [{"khoa": t, "tl": tl} for tl in ds],
                                     "nhom": [{"khoa": t, "ds": ds, "de": {"tinh_huong": d.get("tinh_huong", ""), "rong": d["phim"]["rong"], "cao": d["phim"]["cao"]}}]}), "utf-8")
            r = subprocess.run(["node", "-e", NODE, str(f), str(WEB)], capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                print(r.stderr)
                sys.exit(1)
            ket_qua[t] = json.loads(Path(str(f) + ".ra").read_text("utf-8"))
    tong_so = dat = 0

    def chk(ok, msg):
        nonlocal tong_so, dat
        tong_so += 1
        if ok:
            dat += 1
        else:
            loi.append(msg)

    lech_tim = lech_do_hai = 0
    for t, c, k, d in bo:
        idx = [i for i, (tl, tt) in enumerate(bai) if tt == t]
        for j, i in enumerate(idx):
            tl, kq, py = bai[i][0], ket_qua[t]["xet"][j], kq_py[i]
            ci = py["chi_tiet"]
            a_js = {o for o, v in kq["a"].items() if v == "dung"}
            chk(a_js == set(ci["a_dung"]), f"{t}#{j} a_dung {a_js} ≠ {ci['a_dung']}")
            chk(all(kq["a"][o["id"]] == "khong_cham" for o in c["tang_a"] if k["a"]["o"][o["id"]].get("khong_cham")), f"{t}#{j} khong_cham")
            n = c["gioi_han"]["so_dau"]
            chk([x["loai"] for x in kq["b"]["dau"]] == [x["loai"] for x in ci["b_dau"]] and len(kq["b"]["dau"]) == min(len(tl["b"]), n), f"{t}#{j} b_dau {kq['b']['dau']} ≠ {ci['b_dau']}")
            tim_js = {h for h, v in kq["b"]["tim"].items() if v}
            if tim_js != set(ci["b_duoc"]):
                lech_tim += 1
                co_hai = any(len(x["dh"]) >= 2 for x in kq["b"]["dau"])
                lech_do_hai += co_hai
                chk(co_hai and set(ci["b_duoc"]) <= tim_js, f"{t}#{j} tim lệch không do dấu trúng ≥2 dấu hiệu: {tim_js} vs {ci['b_duoc']}")
            c1, c2, c3 = (float(x) for x in ci["c"])
            vd = kq["c"]["van_de"]
            chk((vd == "dung") == (c1 == 1) and (vd == "gan_dung") == (0 < c1 < 1) and (vd in ("sai", "trong")) == (c1 == 0), f"{t}#{j} c1 {vd} vs {c1}")
            chk((kq["c"]["tin_cay"] == "dung") == (c2 == 0.5), f"{t}#{j} c2")
            ct = list(kq["c"]["chua_tra_loi"].values())
            chk(("nen" in ct and "khong_nen" not in ct) == (c3 == 0.5), f"{t}#{j} c3 {ct} vs {c3}")
            chk(set(kq["d"]["chon"]) == set(ci["d_chon"]) and all(kq["d"]["chon"][m] == k["d"]["viec"][m]["nhan"] for m in kq["d"]["chon"]), f"{t}#{j} d_chon")
            chk(set(kq["d"]["thieu"]) == {m for m, x in k["d"]["viec"].items() if x["nhan"] == "can_lam"} - set(kq["d"]["chon"]), f"{t}#{j} d_thieu")
        # tổng hợp: so với phan_tich.tong_hop_de
        ds = [bai[i] for i in idx]
        tt_gia = {"bai": {i: {"ma_hv": f"HV{i}", "de": t, "tra_loi": tl, "tt": "da_khoa", "ma_cham": None} for i, (tl, _) in enumerate(ds)}, "ck": {}}
        bo_gia = SimpleNamespace(chung=c, khoa={t: k}, de={t: d}, thi_sinh={}, loi_chung=None)
        py = phan_tich.tong_hop_de(tt_gia, bo_gia, t)
        js = ket_qua[t]["tong"][0]
        chk(js["so_bai"] == py["so_bai"] and js["rong"] == py["rong"] and js["cao"] == py["cao"], f"{t} so_bai")
        gan = lambda x: abs(x - 0) < 1  # noqa: E731
        for oj, op in zip(js["tang_a"], py["tang_a"]):
            chk(oj["khong_cham"] == op["khong_cham"] and oj["bo_trong"]["dem"] == op["bo_trong"]["dem"] and
                all(a["dem"] == b["dem"] and a["dat"] == b["dat"] and abs(a["ti_le"] - b["ti_le"]) < 2e-4 for a, b in zip(oj["lua_chon"], op["lua_chon"])), f"{t} tang_a {op['id']}")
        key = lambda x: (x["x"], x["y"], x["nhan"], x["loai"])  # noqa: E731
        chk(sorted(js["tang_b"]["dau"], key=key) == sorted(py["tang_b"]["dau"], key=key), f"{t} tang_b.dau")
        chk(sorted((x["nhan"], x["dem"]) for x in js["tang_b"]["nhan_sai"]) == sorted((x["nhan"], x["dem"]) for x in py["tang_b"]["nhan_sai"]), f"{t} nhan_sai")
        for hj, hp in zip(js["tang_b"]["dau_hieu"], py["tang_b"]["dau_hieu"]):
            chk(hj["id"] == hp["id"] and hj["khong_tru"] == hp["khong_tru"], f"{t} dau_hieu {hp['id']}")
            if hp["ti_le_tim"] is None:
                chk(hj["ti_le_tim"] is None, f"{t} ti_le_tim null {hp['id']}")
            else:
                chk(hj["ti_le_tim"] + 2e-4 >= hp["ti_le_tim"], f"{t} ti_le_tim {hp['id']}: js {hj['ti_le_tim']} < py {hp['ti_le_tim']}")
        for kk in ("van_de", "tin_cay", "chua_tra_loi"):
            chk(all(a["dem"] == b["dem"] and a["dat"] == b["dat"] and abs(a["ti_le"] - b["ti_le"]) < 2e-4 for a, b in zip(js["tang_c"][kk], py["tang_c"][kk])) and len(js["tang_c"][kk]) == len(py["tang_c"][kk]), f"{t} tang_c.{kk}")
        chk(all(a["ma"] == b["ma"] and a["dem"] == b["dem"] and a["nhan_khoa"] == b["nhan_khoa"] and abs(a["ti_le"] - b["ti_le"]) < 2e-4 for a, b in zip(js["tang_d"]["viec"], py["tang_d"]["viec"])), f"{t} tang_d")
        chk([(m["o"], m["so_bai"]) for m in js["mau_thuan"]] == [(m["o"], m["so_bai"]) for m in py["mau_thuan"]], f"{t} mau_thuan")
        chk("diem" not in json.dumps(js, ensure_ascii=False), f"{t} tong_hop có chữ 'diem'")
    # bài mẫu 5.8: có ra kết quả hợp lý
    xm = ket_qua["MAU"]["xet"][0]
    chk(xm["c"]["van_de"] == "dung" and [x["loai"] for x in xm["b"]["dau"]] == [x["loai"] for x in kq_py[0]["chi_tiet"]["b_dau"]], "bài mẫu 5.8")
    # mã việc ngoài khóa → ngoai_khoa (không có ở cham.py nên kiểm riêng)
    k0 = khoa_hv["TH1"]
    r = subprocess.run(["node", "-e", "const D=require(process.argv[1]);const [c,k]=JSON.parse(require('fs').readFileSync(process.argv[2],'utf8'));console.log(JSON.stringify(D.xet({d:{viec:['khong_co_ma']}},k,c).d))",
                        str(WEB / "doi_chieu_th.js"), str(_ghi_tam(chung_hv["TH1"], k0))], capture_output=True, text=True, encoding="utf-8")
    chk('"khong_co_ma":"ngoai_khoa"' in r.stdout, "ngoai_khoa: " + r.stdout + r.stderr)
    for m in loi[:30]:
        print("LỖI", m)
    print(f"kiem_doi_chieu_th: {dat}/{tong_so} đạt ({len(bai)} bài, hạt {ar.hat}); ti_le_tim lệch {lech_tim} bài, trong đó {lech_do_hai} do dấu trúng ≥2 dấu hiệu")
    sys.exit(0 if dat == tong_so else 1)


def _ghi_tam(c, k):
    f = Path(tempfile.gettempdir()) / "kiem_dc_th_tam.json"
    f.write_text(json.dumps([c, k]), "utf-8")
    return f


if __name__ == "__main__":
    main()
