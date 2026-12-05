# -*- coding: utf-8 -*-
"""Phân tích phần 2 (ĐT3 mục 10) và bảng theo câu cho lý thuyết (O0 15.5). Chỉ mã học viên, không họ tên.

  python -X utf8 phan_tich_p2.py --de <DE_TREN_APP> --du_lieu <thư mục nhật ký>

Ra <du_lieu>/xuat/phan_tich_p2.md và một CSV cho mỗi bảng.
"""
import csv
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phan2  # noqa: E402  (thêm APP_THI vào sys.path)
import phan_tich  # noqa: E402
from diem_online import NguCanh  # noqa: E402

GHI_CHU = "Đợt chẵn vừa làm lý thuyết trước, chênh lệch lẻ – chẵn không tách được với lộ đề (KH 2.2)."
CHENH_CAU = 0.20   # một câu chênh quá ngưỡng này giữa đợt lẻ và chẵn thì báo
CHENH_TB = 1       # hiệu trung bình số câu đúng quá ngưỡng này thì báo


def _chu(bo, c_id):
    """{id phương án: chữ A–D theo thứ tự trong tệp}."""
    c = next(x for x in bo["cau"] if x["id"] == c_id)
    return {p[0]: chr(65 + i) for i, p in enumerate(c["phuong_an"])}


def _tl(b, khoi, bo):
    try:
        return phan2.kiem_tra_loi2(b[khoi]["tra_loi"], bo)
    except ValueError:
        return None


def _bang_cau(bai_theo_bo, bo_cua, khoa_cua, khoi, nhan):
    """Mỗi bộ × câu: số người, tỉ lệ đúng, tỉ lệ bỏ trống, tỉ lệ chọn từng phương án, tương quan câu (0/1) với điểm 4 tầng (None khi không có)."""
    rows = []
    for ma_bo, ds in sorted(bai_theo_bo.items()):
        bo, kh = bo_cua[ma_bo], khoa_cua[ma_bo]
        tl_ds = [(b, t) for b, t in ((b, _tl(b, khoi, bo)) for b, _ in ds) if t is not None]
        diem = {b["ma_hv"]: d for b, d in ds}
        for c in bo["cau"]:
            n = len(tl_ds)
            if not n:
                continue
            chu = _chu(bo, c["id"])
            cn = Counter(t.get(c["id"]) or "_bo_trong" for _, t in tl_ds)
            dung = [1 if t.get(c["id"]) in kh["dap_an"][c["id"]] else 0 for _, t in tl_ds]
            xs = [(d, float(diem[b["ma_hv"]])) for d, (b, _) in zip(dung, tl_ds) if diem[b["ma_hv"]] is not None]
            rows.append({nhan: ma_bo, "cau": c["id"], "n": n, "ti_le_dung": round(sum(dung) / n, 4), "ti_le_bo_trong": round(cn.get("_bo_trong", 0) / n, 4),
                         "ti_le_chon": "; ".join(f"{chu[p]}={round(cn.get(p, 0) / n, 3)}" for p in chu),
                         "tuong_quan_4_tang": phan_tich._tuong_quan([x for x, _ in xs], [y for _, y in xs]) if len(xs) > 2 else None})
    return rows


def phan_tich_p2(ctx):
    bo, tt, canh_bao = ctx.bo, ctx.tt, []
    ma_buoi = bo.buoi.get("ma_buoi", "")
    dot_cua = {d["so"]: d for d in bo.buoi.get("dot", [])}
    p2, lt, theo_dot = {}, {}, {}
    for b in ctx.bai_that():
        if b["tt"] != "da_khoa":
            continue
        d = dot_cua.get(b["dot"]) or {}
        r = ctx.diem_bai(b, tam=True)   # câu kết luận chưa chấm tính 0, như phan_tich.py
        diem = r["tong"]
        if d.get("cau") and d["cau"] in ctx.cau["cau"] and d["cau"] in ctx.cau["khoa"]:
            p2.setdefault(d["cau"], []).append((b, diem))
        if d.get("lt") and ctx.dot_tt(b["dot"]).get("lt_bat") and d["lt"] in ctx.lt["lt"] and d["lt"] in ctx.lt["khoa"]:
            lt.setdefault(d["lt"], []).append((b, diem))
        theo_dot.setdefault(b["dot"], []).append((b, r))
    kq = {}

    # ---- theo câu (phần 2) và theo câu (lý thuyết)
    kq["theo_cau"] = _bang_cau(p2, ctx.cau["cau"], ctx.cau["khoa"], "p2", "bo")
    kq["ly_thuyet_theo_cau"] = _bang_cau(lt, ctx.lt["lt"], ctx.lt["khoa"], "p0", "bo_lt")

    # ---- theo vị trí hiện
    dem = {k: [0, 0] for k in range(1, 6)}
    for ma_bo, ds in p2.items():
        for b, _ in ds:
            t = _tl(b, "p2", ctx.cau["cau"][ma_bo])
            if t is None:
                continue
            for k, (c, _) in enumerate(phan2._xep(ctx.cau["cau"][ma_bo], b["ma_hv"], ma_buoi), 1):
                dem[k][0] += 1
                dem[k][1] += 0 if t.get(c["id"]) else 1
    kq["theo_vi_tri"] = [{"vi_tri": k, "n": n, "ti_le_bo_trong": round(bt / n, 4) if n else None} for k, (n, bt) in dem.items()]
    if dem[5][0] and dem[5][1] / dem[5][0] > 0.2 and dem[5][1] / dem[5][0] > 2 * (dem[1][1] / dem[1][0] if dem[1][0] else 0):
        canh_bao.append("Câu ở vị trí 5 bỏ trống nhiều hơn hẳn vị trí 1: có thể 8 phút không đủ cho phần 2")

    # ---- lẻ – chẵn
    rows = []
    for ma_bo, ds in sorted(p2.items()):
        so_dung = {}
        for b, _ in ds:
            t = _tl(b, "p2", ctx.cau["cau"][ma_bo])
            if t is None:
                continue
            nhom = "bu" if dot_cua[b["dot"]].get("nhom") is None else ("le" if b["dot"] % 2 else "chan")
            so_dung.setdefault(nhom, []).append((b, t))
        kh = ctx.cau["khoa"][ma_bo]

        def dem_dung(nhom):
            return [sum(1 for c in ctx.cau["cau"][ma_bo]["cau"] if t.get(c["id"]) in kh["dap_an"][c["id"]]) for _, t in so_dung.get(nhom, [])]
        le, chan = dem_dung("le"), dem_dung("chan")
        if le and chan:
            hieu = round(statistics.mean(chan) - statistics.mean(le), 3)
            r = {"bo": ma_bo, "n_le": len(le), "tb_le": round(statistics.mean(le), 3), "n_chan": len(chan), "tb_chan": round(statistics.mean(chan), 3), "hieu": hieu, "cau": "(trung bình)"}
            rows.append(r)
            if abs(hieu) > CHENH_TB:
                canh_bao.append(f"Bộ {ma_bo}: hiệu trung bình số câu đúng chẵn − lẻ là {hieu}, lớn hơn {CHENH_TB}")
            for c in ctx.cau["cau"][ma_bo]["cau"]:
                tl = lambda nh: sum(1 for _, t in so_dung[nh] if t.get(c["id"]) in kh["dap_an"][c["id"]]) / len(so_dung[nh])
                a, z = tl("le"), tl("chan")
                rows.append({"bo": ma_bo, "n_le": len(le), "tb_le": round(a, 4), "n_chan": len(chan), "tb_chan": round(z, 4), "hieu": round(z - a, 4), "cau": c["id"]})
                if abs(z - a) > CHENH_CAU:
                    canh_bao.append(f"Bộ {ma_bo} câu {c['id']}: tỉ lệ đúng chẵn {round(z, 3)}, lẻ {round(a, 3)}, chênh quá {CHENH_CAU}")
        if so_dung.get("bu"):
            bu = dem_dung("bu")
            rows.append({"bo": ma_bo, "n_le": "", "tb_le": "", "n_chan": "", "tb_chan": "", "hieu": "", "cau": f"đợt bù: n = {len(bu)}, trung bình {round(statistics.mean(bu), 3)}"})
    kq["le_chan"] = rows

    # ---- theo đợt
    rows = []
    for so, ds in sorted(theo_dot.items()):
        def tb(khoa_):
            xs = [float(r[khoa_]) for _, r in ds if r[khoa_] is not None]
            return round(statistics.mean(xs), 3) if xs else None
        rows.append({"dot": so, "n": len(ds), "tb_diem_th": tb("diem_th"), "tb_4_tang": tb("tong"), "tb_so_cau_dung": tb("so_dung")})
    kq["theo_dot"] = rows
    kq["canh_bao"] = canh_bao
    return kq


TEN = {"theo_cau": "Phần 2 theo câu", "theo_vi_tri": "Phần 2 theo vị trí câu hiện ra", "le_chan": "Phần 2 lẻ – chẵn", "theo_dot": "Theo đợt",
       "ly_thuyet_theo_cau": "Lý thuyết theo câu"}


def ra_md(kq):
    out = ["# Phân tích phần 2 và lý thuyết XQ2627", "", "Chỉ mã học viên, không họ tên. Mỗi bộ khoảng 50 bài nên chỉ số từng ô chỉ để tham khảo.", "",
           f"Ghi chú cố định: {GHI_CHU}", ""]
    if kq["canh_bao"]:
        out += ["## Cảnh báo", ""] + [f"- {c}" for c in kq["canh_bao"]] + [""]
    for k, t in TEN.items():
        out += [f"## {t}", ""]
        rows = kq.get(k) or []
        if not rows:
            out += ["(không có dữ liệu)", ""]
            continue
        cot = list(rows[0].keys())
        out += ["| " + " | ".join(cot) + " |", "|" + "---|" * len(cot)]
        out += ["| " + " | ".join("" if r.get(c) is None else str(r.get(c)).replace("|", "/") for c in cot) + " |" for r in rows] + [""]
    return "\n".join(out)


def ghi_xuat(kq, thu_muc):
    x = Path(thu_muc) / "xuat"
    x.mkdir(parents=True, exist_ok=True)
    (x / "phan_tich_p2.md").write_text(ra_md(kq), encoding="utf-8")
    for k in TEN:
        rows = kq.get(k) or []
        if rows:
            with open(x / f"phan_tich_p2_{k}.csv", "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter=";")
                w.writeheader()
                w.writerows(rows)
    return x


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--de", required=True)
    ap.add_argument("--du_lieu", required=True)
    a = ap.parse_args(argv)
    kq = phan_tich_p2(NguCanh(a.de, a.du_lieu))
    print(f"Đã ghi {ghi_xuat(kq, a.du_lieu)}")
    for c in kq["canh_bao"]:
        print("CẢNH BÁO:", c)


if __name__ == "__main__":
    main()
