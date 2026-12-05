"""Dùng: python -X utf8 chay_sql.py <thu|that> <tệp.sql>… [--cho_phep_that]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from du_an import DuAn


def main(a):
    that = "--cho_phep_that" in a
    a = [x for x in a if x != "--cho_phep_that"]
    if len(a) < 2:
        raise SystemExit(__doc__)
    da = DuAn(a[0], that)
    for t in a[1:]:
        ma, kq = da.sql(Path(t).read_text(encoding="utf-8"))
        ok = ma in (200, 201)
        print(("ĐẠT " if ok else "LỖI ") + t, ma)
        if not ok or kq not in ([], None):
            print(kq if not isinstance(kq, list) else kq[:20])
        if not ok:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
