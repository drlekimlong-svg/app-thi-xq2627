"""Phần dùng chung của trang thực hành (DAC_TA_TRANG_THUC_HANH_v0.1.md mục 6.1, 6.2): khóa không điểm và quét gói trước khi gửi.
Dùng ở nap_thuc_hanh.py (gói T3) và kiem_online/kiem_th.py."""
import re

CAM_KHOA = {"diem", "tru_moi_dau", "tru_toi_da", "the", "ca", "nguoi_soan", "trang_thai", "phien_ban", "barem", "nguon", "nhom"}
CAM_CHU = re.compile(r"PH\d{4}|XQB-LG")


def chung_hv(c):
    """Danh mục chung gửi lên Supabase: bỏ barem (trang thực hành không có điểm) và số phiên bản."""
    return {k: v for k, v in c.items() if k not in ("barem", "phien_ban")}


def khoa_hv(k):
    """Khóa đầy đủ (khuôn cham.kiem_khoa) → khóa gửi lên Supabase: bỏ điểm, mức trừ, nhóm việc, mã thẻ, người soạn."""
    a = {i: {"dat": list(o.get("dat", [])), **({"khong_cham": True} if o.get("khong_cham") else {})} for i, o in k["a"]["o"].items()}
    b = [{"id": h["id"], "ten": h["ten"], "nhan_nhan": list(h.get("nhan_nhan") or []), "vong": [{"x": v["x"], "y": v["y"], "r": v["r"]} for v in h["vong"]],
          **({"khong_tru": True} if h.get("khong_tru") else {})} for h in k["b"]["dau_hieu"]]
    kc = k["c"]
    c = {"van_de": {"dung": list(kc["van_de"]["dung"]), "gan_dung": sorted((kc["van_de"].get("gan_dung") or {}).keys())},
         "tin_cay": {"dat": list(kc["tin_cay"]["dat"])},
         "chua_tra_loi": {"can_it_nhat_mot": list(kc["chua_tra_loi"]["can_it_nhat_mot"]), "khong_duoc_chon": list(kc["chua_tra_loi"].get("khong_duoc_chon") or [])}}
    d = {"viec": {m: x["nhan"] for m, x in k["d"]["viec"].items()}, "ket_luan": {"mau": (k["d"].get("ket_luan") or {}).get("mau", "")}}
    return {"a": {"o": a}, "b": {"dau_hieu": b}, "c": c, "d": d}


def quet_cam(x, duong="$"):
    """Danh sách chỗ có khóa cấm hay chuỗi cấm (mã kho phim, mã câu đề lượng giá). Rỗng là sạch."""
    ra = []
    if isinstance(x, dict):
        for k, v in x.items():
            if k in CAM_KHOA:
                ra.append(f"{duong}.{k}")
            ra += quet_cam(v, f"{duong}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            ra += quet_cam(v, f"{duong}[{i}]")
    elif isinstance(x, str) and CAM_CHU.search(x):
        ra.append(f"{duong}: {CAM_CHU.search(x).group(0)}")
    return ra


if __name__ == "__main__":   # tự kiểm nhỏ
    k = {"a": {"o": {"a1": {"dat": ["dung"]}, "a2": {"dat": ["co"], "khong_cham": True}}},
         "b": {"tru_moi_dau": 0.175, "tru_toi_da": 0.75, "dau_hieu": [{"id": "b1", "ten": "Quai", "nhan_nhan": ["q"], "diem": 1, "vong": [{"x": 1, "y": 2, "r": 3}]},
                                                                      {"id": "b2", "ten": "Sỏi", "nhan_nhan": [], "diem": 0, "khong_tru": True, "vong": []}]},
         "c": {"van_de": {"dung": ["t"], "gan_dung": {"u": 0.5}}, "tin_cay": {"dat": ["ro"]}, "chua_tra_loi": {"can_it_nhat_mot": ["n"], "khong_duoc_chon": ["k"]}},
         "d": {"viec": {"ct": {"nhan": "can_lam", "diem": 1, "nhom": "ct"}, "mo": {"nhan": "co_hai", "diem": -0.5}}, "ket_luan": {"mau": "Câu mẫu", "tieu_chi_viec": "x"}},
         "the": "P13", "nguoi_soan": ["a"]}
    h = khoa_hv(k)
    assert not quet_cam(h), quet_cam(h)
    assert h["a"]["o"]["a2"] == {"dat": ["co"], "khong_cham": True} and h["c"]["van_de"]["gan_dung"] == ["u"]
    assert h["d"]["viec"] == {"ct": "can_lam", "mo": "co_hai"} and h["b"]["dau_hieu"][1]["khong_tru"] is True
    assert set(quet_cam(k)) >= {"$.the", "$.nguoi_soan", "$.b.tru_moi_dau"} and quet_cam({"x": "ảnh PH0099"})
    assert not quet_cam(chung_hv({"barem": {"a": 2.5}, "phien_ban": "0.1", "gioi_han": {"so_dau": 5}}))
    print("th_chung: tự kiểm đạt")
