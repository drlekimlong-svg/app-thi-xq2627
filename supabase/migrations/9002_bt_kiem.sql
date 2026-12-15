-- 9002: hàm thử cho bài tập về nhà (kiem_bt.py). Chỉ service_role. Chỉ chạm lược đồ bt (không đụng xq, th, ls).
-- Dự án thử nay là dự án thật: chỉ chạy kiem_bt.py khi bt chưa có bài thật (trước khi nạp thật), vì kiem_bt_xoa_het xóa sạch bt.

-- d: {"lech": số} đặt độ lệch (giây); {"tha": true} về giờ thật; {} chỉ đọc. Không đụng xq.gio(), th.gio().
create or replace function public.kiem_bt_gio(d jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce((d ->> 'tha')::boolean, false) then
    update bt.dong_ho set lech = 0 where id = 1;
  elsif d ? 'lech' then
    update bt.dong_ho set lech = coalesce((d ->> 'lech')::double precision, 0) where id = 1;
  end if;
  return jsonb_build_object('gio', bt.gio(), 'giai_doan', bt.giai_doan());
end $$;

-- Xóa mọi bảng bt, kể cả cấu hình; thả đồng hồ.
create or replace function public.kiem_bt_xoa_het(d jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform pg_advisory_xact_lock(26272);
  delete from bt.bai where true; delete from bt.token where true; delete from bt.dem_sai where true;
  delete from bt.hoc_vien where true; delete from bt.bai_tap where true; delete from bt.anh where true;
  delete from bt.cau_hinh where true;
  update bt.dong_ho set lech = 0 where id = 1;
  return jsonb_build_object('ok', true);
end $$;

revoke execute on function public.kiem_bt_gio(jsonb), public.kiem_bt_xoa_het(jsonb) from public, anon, authenticated;
grant execute on function public.kiem_bt_gio(jsonb), public.kiem_bt_xoa_het(jsonb) to service_role;
