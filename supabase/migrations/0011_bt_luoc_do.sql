-- 0011: lược đồ bt cho bài tập về nhà (DAC_TA_BAI_TAP_VE_NHA_v0.2.md mục 2). Chạy lại được nhiều lần.
-- Cần 0001 (pgcrypto, xq.loi, xq.ip, xq.ma_ngau_nhien) đã chạy. Không đụng bảng xq, th, ls.

create schema if not exists bt;
alter default privileges in schema bt revoke execute on functions from public, anon, authenticated;
alter default privileges in schema bt revoke all on tables from public, anon, authenticated;
revoke all on schema bt from public, anon, authenticated;

create table if not exists bt.cau_hinh (
  id int primary key default 1 check (id = 1),
  mo double precision not null,
  han double precision not null,
  xem_den double precision not null,
  an_han_giay int not null default 120,
  buoc jsonb not null,          -- [{id, ten, goi_y, toi_da}]
  ma_bt text,                   -- 6 chữ số, chỉ cc_bt_dat_ma ghi, không hàm nào trả ra
  nap_luc double precision
);

create table if not exists bt.bai_tap (
  ma text primary key,
  thu_tu int not null,
  cong jsonb not null,          -- {tieu_de, tinh_huong, rong, cao}
  anh text not null,
  kin jsonb not null,           -- {buoc, ghi_chu, chu_giai, rong, cao}: chỉ ra qua bt_gui, bt_dap_an
  anh_chu_thich text not null
);

create table if not exists bt.anh (
  ten text primary key,
  kieu text not null,
  du_lieu bytea not null,
  sha text
);

create table if not exists bt.hoc_vien (
  ma_hv text primary key,
  ho_ten text
);

create table if not exists bt.token (
  token text primary key,
  ma_hv text not null,
  thiet_bi text,
  luc double precision
);

create table if not exists bt.bai (
  ma_hv text not null,
  ma text not null,
  pb int not null,
  tra_loi jsonb not null,
  luu_luc double precision,
  gui_luc double precision,
  tu_danh_gia jsonb,
  danh_gia_luc double precision,
  thiet_bi text,
  primary key (ma_hv, ma)
);

create table if not exists bt.dem_sai (
  khoa text primary key,
  n int not null default 0,
  cho_den double precision
);

create table if not exists bt.dong_ho (
  id int primary key default 1 check (id = 1),
  lech double precision not null default 0
);
insert into bt.dong_ho (id) values (1) on conflict do nothing;

create index if not exists bt_token_hv_idx on bt.token (ma_hv);
create index if not exists bt_bai_ma_idx on bt.bai (ma);

do $$ declare t text; begin
  for t in select tablename from pg_tables where schemaname = 'bt' loop
    execute format('alter table bt.%I enable row level security', t);
  end loop;
end $$;
revoke all on all tables in schema bt from public, anon, authenticated;
revoke all on all sequences in schema bt from public, anon, authenticated;

-- ===== Hàm phụ trợ (không gọi được từ ngoài) =====
-- Đồng hồ riêng của bài tập về nhà: không theo xq.gio(), th.gio().
create or replace function bt.gio() returns double precision
language sql stable set search_path = '' as $$
  select extract(epoch from now())::double precision + coalesce((select lech from bt.dong_ho where id = 1), 0)
$$;

create or replace function bt.dem_sai_con(p_khoa text) returns int
language sql stable set search_path = '' as $$
  select coalesce((select floor(cho_den - bt.gio())::int + 1 from bt.dem_sai where khoa = p_khoa and cho_den > bt.gio()), 0)
$$;

create or replace function bt.dem_sai_them(p_khoa text, p_nguong int, p_giay int) returns void
language plpgsql set search_path = '' as $$
declare s int;
begin
  select n + 1 into s from bt.dem_sai where khoa = p_khoa;
  s := coalesce(s, 1);
  insert into bt.dem_sai (khoa, n, cho_den)
  values (p_khoa, case when s >= p_nguong then 0 else s end, case when s >= p_nguong then bt.gio() + p_giay else 0 end)
  on conflict (khoa) do update set n = excluded.n, cho_den = excluded.cho_den;
end $$;

create or replace function bt.dem_sai_xoa(p_khoa text) returns void
language sql set search_path = '' as $$ delete from bt.dem_sai where khoa = p_khoa $$;

-- chua_nap (chưa có cau_hinh) · chua_mo · mo (tới han + ân hạn) · het_han (tới xem_den) · dong
create or replace function bt.giai_doan() returns text
language sql stable set search_path = '' as $$
  select case when c.id is null then 'chua_nap'
              when t.g < c.mo then 'chua_mo'
              when t.g <= c.han + c.an_han_giay then 'mo'
              when t.g <= c.xem_den then 'het_han'
              else 'dong' end
  from (select bt.gio() as g) t left join bt.cau_hinh c on c.id = 1
$$;

revoke execute on all functions in schema bt from public, anon, authenticated;
