-- 9000: chỉ cho dự án THỬ. Đồng hồ giả, đọc/xóa trạng thái để kiểm. KHÔNG chạy trên dự án thật.

create table if not exists xq.kiem_dong_ho (
  id int primary key default 1 check (id = 1),
  dong double precision,          -- không null: giờ đứng yên ở giá trị này
  lech double precision not null default 0   -- cộng vào giờ thật khi dong null
);
alter table xq.kiem_dong_ho enable row level security;
revoke all on xq.kiem_dong_ho from public, anon, authenticated;
insert into xq.kiem_dong_ho (id) values (1) on conflict do nothing;

create or replace function xq.gio() returns double precision
language sql stable set search_path = '' as $$
  select coalesce(
    (select dong from xq.kiem_dong_ho where id = 1),
    extract(epoch from now())::double precision + coalesce((select lech from xq.kiem_dong_ho where id = 1), 0))
$$;

-- d: {"dong": số|null, "lech": số} đặt đồng hồ; {"tha": true} thả về giờ thật; {} chỉ đọc.
create or replace function public.kiem_gio(d jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce((d ->> 'tha')::boolean, false) then
    update xq.kiem_dong_ho set dong = null, lech = 0 where id = 1;
  elsif d ? 'dong' or d ? 'lech' then
    update xq.kiem_dong_ho set dong = (d ->> 'dong')::double precision, lech = coalesce((d ->> 'lech')::double precision, 0) where id = 1;
  end if;
  return jsonb_build_object('gio', xq.gio());
end $$;

create or replace function public.kiem_trang_thai(d jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r jsonb := '{}'; t text; v jsonb;
begin
  foreach t in array array['dot_tt', 'bai', 'den_muon', 'yeu_cau', 'token_ts', 'xu_ly_tam', 'su_kien',
                           'token_tam', 'phien_nv', 'dieu_khien', 'dem_sai', 'lien_lac', 'mat_lien_lac'] loop
    execute format('select coalesce(jsonb_agg(to_jsonb(q)), ''[]'') from xq.%I q', t) into v;
    r := r || jsonb_build_object(t, v);
  end loop;
  return r;
end $$;

-- Xóa sạch mọi bảng xq (trạng thái và cấu hình) trừ đồng hồ giả; thả đồng hồ.
create or replace function public.kiem_xoa_het(d jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
declare t text;
begin
  perform xq.khoa_chung();
  for t in select tablename from pg_tables where schemaname = 'xq' and tablename <> 'kiem_dong_ho' loop
    execute format('truncate table xq.%I cascade', t);
  end loop;
  update xq.kiem_dong_ho set dong = null, lech = 0 where id = 1;
  return jsonb_build_object('ok', true);
end $$;

-- Hàm thử KO07: ghi một sự kiện qua xq.ghi (chỉ service_role).
create or replace function public.kiem_ghi_thu(d jsonb default '{}') returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform xq.khoa_chung();
  return xq.ghi('kiem_thu', d);
end $$;

revoke execute on function public.kiem_gio(jsonb), public.kiem_trang_thai(jsonb), public.kiem_xoa_het(jsonb), public.kiem_ghi_thu(jsonb)
  from public, anon, authenticated;
grant execute on function public.kiem_gio(jsonb), public.kiem_trang_thai(jsonb), public.kiem_xoa_het(jsonb), public.kiem_ghi_thu(jsonb)
  to service_role;
