-- 9001: chỉ cho dự án THỬ. Đồng hồ giả và xóa sạch lược đồ th cho phép kiểm trang thực hành. KHÔNG chạy trên dự án thật.

-- d: {"lech": số} đặt độ lệch (giây); {"tha": true} về giờ thật; {} chỉ đọc. Không đụng đồng hồ của app thi (xq.gio).
create or replace function public.kiem_th_gio(d jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce((d ->> 'tha')::boolean, false) then
    update th.dong_ho set lech = 0 where id = 1;
  elsif d ? 'lech' then
    update th.dong_ho set lech = coalesce((d ->> 'lech')::double precision, 0) where id = 1;
  end if;
  return jsonb_build_object('gio', th.gio());
end $$;

-- Xóa mọi bảng th, kể cả cấu hình; thả đồng hồ.
create or replace function public.kiem_th_xoa_het(d jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform pg_advisory_xact_lock(26271);
  delete from th.bai where true; delete from th.token where true; delete from th.nhip where true; delete from th.phien_qt where true;
  delete from th.dem_sai where true; delete from th.hoc_vien where true; delete from th.buoi where true; delete from th.phim where true;
  delete from th.anh where true; delete from th.cau_hinh where true;
  update th.dong_ho set lech = 0 where id = 1;
  return jsonb_build_object('ok', true);
end $$;

revoke execute on function public.kiem_th_gio(jsonb), public.kiem_th_xoa_het(jsonb) from public, anon, authenticated;
grant execute on function public.kiem_th_gio(jsonb), public.kiem_th_xoa_het(jsonb) to service_role;
