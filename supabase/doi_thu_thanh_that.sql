-- 11/12/2026, anh duyệt trong khung chat: dùng dự án thử (jcyscxggjlsnlmjxtqrn) làm dự án thật, xóa bộ thử.
-- Chạy một lần. Chỉ đụng lược đồ xq và bốn hàm kiem_* của 9000; giữ th (trang thực hành, kiem_th_* của 9001) và ls (Y3, Y6).
begin;
select xq.khoa_chung();

-- 1. Xóa sạch dữ liệu thi thử XQ (buổi, đợt, đề, phim, thí sinh giả, PIN). Không cascade: bảng ngoài xq có khóa ngoại tới xq thì báo lỗi, không xóa lan.
do $$
declare ds text;
begin
  select string_agg(format('xq.%I', tablename), ', ') into ds
  from pg_tables where schemaname = 'xq' and tablename <> 'kiem_dong_ho';
  execute 'truncate table ' || ds;
end $$;

-- 2. Đồng hồ về bản của 0001 (giờ thật), bỏ đồng hồ giả và hàm thử của 9000.
create or replace function xq.gio() returns double precision
language sql stable set search_path = '' as $$
  select extract(epoch from now())::double precision
$$;
drop function public.kiem_gio(jsonb), public.kiem_trang_thai(jsonb), public.kiem_xoa_het(jsonb), public.kiem_ghi_thu(jsonb);
drop table xq.kiem_dong_ho;

commit;
