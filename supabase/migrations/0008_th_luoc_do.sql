-- 0008: lược đồ th cho trang thực hành (DAC_TA_TRANG_THUC_HANH_v0.1.md mục 2). Chạy lại được nhiều lần. CHỈ dự án thử.
-- Cần 0001 (pgcrypto, xq.loi, xq.ip, xq.ma_ngau_nhien) và 0002 (xq.kiem_dsach) đã chạy. Không đụng bảng xq.

create schema if not exists th;
alter default privileges in schema th revoke execute on functions from public, anon, authenticated;
alter default privileges in schema th revoke all on tables from public, anon, authenticated;
revoke all on schema th from public, anon, authenticated;

create table if not exists th.cau_hinh (
  id int primary key default 1 check (id = 1),
  chung jsonb not null,
  phut_l1 int not null default 10,
  phut_l2 int not null default 15,
  an_han_giay int not null default 30,
  pin_bam text,
  buoi_hien text,
  nap_luc double precision
);

create table if not exists th.buoi (
  ma text primary key,
  ten text,
  ngay text,
  phim text[] not null,
  tt text not null default 'chua_mo' check (tt in ('chua_mo', 'mo', 'xong')),
  ma_vao text,
  mo_luc double precision,
  xong_luc double precision
);

create table if not exists th.nhip (
  buoi text primary key references th.buoi (ma) on delete cascade,
  so int not null check (so between 1 and 3),
  luot int not null check (luot in (1, 2)),
  tt text not null check (tt in ('cho', 'lam', 'khoa', 'dap_an')),
  bat_dau double precision,
  han double precision,
  n int not null default 0
);

create table if not exists th.phim (
  ma text primary key,
  de jsonb not null,        -- {tinh_huong, rong, cao}
  khoa_hv jsonb not null,   -- khóa không điểm (đặc tả 6.2)
  giang jsonb,
  anh text not null
);

create table if not exists th.anh (
  ten text primary key,
  kieu text not null,
  du_lieu bytea not null,
  sha text
);

create table if not exists th.hoc_vien (
  ma_hv text primary key,
  ho_ten text,
  buoi_dk text
);

create table if not exists th.token (
  token text primary key,
  buoi text,
  ma_hv text,
  thiet_bi text,
  luc double precision,
  tai int not null default 0,
  ngat text                 -- null: còn dùng; có chữ: lý do bị ngắt
);

create table if not exists th.bai (
  buoi text not null,
  ma_hv text not null,
  so int not null,
  luot int not null,
  pb int not null,
  tra_loi jsonb not null,
  luc_nhan double precision,
  thiet_bi text,
  primary key (buoi, ma_hv, so, luot)
);

create table if not exists th.phien_qt (
  token text primary key,
  luc double precision,
  het double precision
);

create table if not exists th.dem_sai (
  khoa text primary key,
  n int not null default 0,
  cho_den double precision
);

create table if not exists th.dong_ho (
  id int primary key default 1 check (id = 1),
  lech double precision not null default 0
);
insert into th.dong_ho (id) values (1) on conflict do nothing;

create index if not exists th_token_hv_idx on th.token (buoi, ma_hv);
create index if not exists th_bai_luot_idx on th.bai (buoi, so, luot);

do $$ declare t text; begin
  for t in select tablename from pg_tables where schemaname = 'th' loop
    execute format('alter table th.%I enable row level security', t);
  end loop;
end $$;
revoke all on all tables in schema th from public, anon, authenticated;
revoke all on all sequences in schema th from public, anon, authenticated;

-- ===== Hàm phụ trợ (không gọi được từ ngoài) =====
-- Đồng hồ riêng của buổi thực hành: không theo đồng hồ giả của app thi (xq.gio).
create or replace function th.gio() returns double precision
language sql stable set search_path = '' as $$
  select extract(epoch from now())::double precision + coalesce((select lech from th.dong_ho where id = 1), 0)
$$;

create or replace function th.dem_sai_con(p_khoa text) returns int
language sql stable set search_path = '' as $$
  select coalesce((select floor(cho_den - th.gio())::int + 1 from th.dem_sai where khoa = p_khoa and cho_den > th.gio()), 0)
$$;

create or replace function th.dem_sai_them(p_khoa text, p_nguong int, p_giay int) returns void
language plpgsql set search_path = '' as $$
declare s int;
begin
  select n + 1 into s from th.dem_sai where khoa = p_khoa;
  s := coalesce(s, 1);
  insert into th.dem_sai (khoa, n, cho_den)
  values (p_khoa, case when s >= p_nguong then 0 else s end, case when s >= p_nguong then th.gio() + p_giay else 0 end)
  on conflict (khoa) do update set n = excluded.n, cho_den = excluded.cho_den;
end $$;

create or replace function th.dem_sai_xoa(p_khoa text) returns void
language sql set search_path = '' as $$ delete from th.dem_sai where khoa = p_khoa $$;

-- Trạng thái hiệu lực: lượt đang làm mà quá hạn thì coi như đã khóa (đặc tả mục 3).
create or replace function th.tt_hl(nh th.nhip) returns text
language sql stable set search_path = '' as $$
  select case when nh.tt = 'lam' and th.gio() > nh.han then 'khoa' else nh.tt end
$$;

create or replace function th.buoi_hien() returns th.buoi
language sql stable set search_path = '' as $$
  select b.* from th.buoi b join th.cau_hinh c on c.buoi_hien = b.ma where c.id = 1
$$;

-- Phim p_so của buổi đã tới bước đáp án.
create or replace function th.toi_dap_an(p_buoi text, p_so int) returns boolean
language sql stable set search_path = '' as $$
  select exists (select 1 from th.nhip nh where nh.buoi = p_buoi and (p_so < nh.so or (p_so = nh.so and nh.tt = 'dap_an')))
$$;

create or replace function th.la_qt(p_token text) returns boolean
language sql stable set search_path = '' as $$
  select exists (select 1 from th.phien_qt q where q.token = coalesce(p_token, '') and q.het > th.gio())
$$;

create or replace function th.nhip_json(nh th.nhip) returns jsonb
language sql stable set search_path = '' as $$
  select case when nh.buoi is null then null
              else jsonb_build_object('so', nh.so, 'luot', nh.luot, 'tt', th.tt_hl(nh), 'bat_dau', nh.bat_dau, 'han', nh.han, 'n', nh.n) end
$$;

-- Bản chép xq.kiem_tra_loi (0002) đọc danh mục và cỡ phim từ tham số thay vì xq.de_cong_khai.
create or replace function th.kiem_tra_loi(p_tl jsonb, ch jsonb, p_rong int, p_cao int, out sach jsonb, out loi text)
language plpgsql stable set search_path = '' as $$
declare
  gh jsonb; a jsonb; b jsonb; c jsonb; d jsonb;
  ra_a jsonb := '{}'; ra_b jsonb := '[]'; ra_c jsonb := '{}';
  k text; v jsonb; p jsonb; opts jsonb; ds text; ct jsonb; vi jsonb; kl jsonb; x double precision; y double precision;
begin
  gh := ch -> 'gioi_han';
  if jsonb_typeof(p_tl) is distinct from 'object' then loi := 'Bài làm không đúng khuôn'; return; end if;
  -- tầng a
  a := case when p_tl ? 'a' then p_tl -> 'a' else '{}'::jsonb end;
  if jsonb_typeof(a) <> 'object' then loi := 'Tầng a không đúng khuôn'; return; end if;
  for k, v in select key, value from jsonb_each(a) order by key loop
    opts := null;
    select o -> 'lua_chon' into opts from jsonb_array_elements(ch -> 'tang_a') o where o ->> 'id' = k;
    if opts is null then loi := format('Ô %s không có ở tầng a', k); return; end if;
    if v = 'null'::jsonb or v = '""'::jsonb then continue; end if;
    if jsonb_typeof(v) <> 'string' or not exists (select 1 from jsonb_array_elements(opts) l where l ->> 0 = v #>> '{}') then
      loi := format('Lựa chọn của ô %s không hợp lệ', k); return;
    end if;
    ra_a := ra_a || jsonb_build_object(k, v);
  end loop;
  -- tầng b
  b := case when p_tl ? 'b' then p_tl -> 'b' else '[]'::jsonb end;
  if jsonb_typeof(b) <> 'array' then loi := 'Tầng b không đúng khuôn'; return; end if;
  if jsonb_array_length(b) > (gh ->> 'so_dau')::int then loi := format('Tối đa %s dấu', gh ->> 'so_dau'); return; end if;
  for p in select value from jsonb_array_elements(b) loop
    if jsonb_typeof(p) <> 'object' or jsonb_typeof(p -> 'x') is distinct from 'number' or jsonb_typeof(p -> 'y') is distinct from 'number' then
      loi := 'Dấu trên phim không đúng khuôn'; return;
    end if;
    x := (p ->> 'x')::double precision; y := (p ->> 'y')::double precision;
    if not (x between 0 and p_rong and y between 0 and p_cao) then loi := 'Dấu nằm ngoài ảnh'; return; end if;
    if not exists (select 1 from jsonb_array_elements(ch -> 'nhan_dau') n where n -> 0 = p -> 'nhan') then
      loi := 'Nhãn của dấu không hợp lệ'; return;
    end if;
    ra_b := ra_b || jsonb_build_array(jsonb_build_object('x', p -> 'x', 'y', p -> 'y', 'nhan', p -> 'nhan'));
  end loop;
  -- tầng c
  c := case when p_tl ? 'c' then p_tl -> 'c' else '{}'::jsonb end;
  if jsonb_typeof(c) <> 'object' then loi := 'Tầng c không đúng khuôn'; return; end if;
  foreach ds in array array['van_de', 'tin_cay'] loop
    v := c -> ds;
    if v is null or v = 'null'::jsonb or v = '""'::jsonb then continue; end if;
    if not exists (select 1 from jsonb_array_elements(ch -> ds) n where n -> 0 = v) then
      loi := format('Lựa chọn %s không hợp lệ', ds); return;
    end if;
    ra_c := ra_c || jsonb_build_object(ds, v);
  end loop;
  ct := case when c ? 'chua_tra_loi' then c -> 'chua_tra_loi' else '[]'::jsonb end;
  if not xq.kiem_dsach(ct, ch -> 'chua_tra_loi', (gh ->> 'so_chua_tra_loi')::int) then
    loi := format('Điều chưa trả lời được: chọn tối đa %s, mỗi mục một lần', gh ->> 'so_chua_tra_loi'); return;
  end if;
  ra_c := ra_c || jsonb_build_object('chua_tra_loi', ct);
  -- tầng d
  d := case when p_tl ? 'd' then p_tl -> 'd' else '{}'::jsonb end;
  if jsonb_typeof(d) <> 'object' then loi := 'Tầng d không đúng khuôn'; return; end if;
  vi := case when d ? 'viec' then d -> 'viec' else '[]'::jsonb end;
  if not xq.kiem_dsach(vi, ch -> 'viec', (gh ->> 'so_viec')::int) then
    loi := format('Việc xử trí: chọn tối đa %s, mỗi việc một lần', gh ->> 'so_viec'); return;
  end if;
  kl := case when d ? 'ket_luan' then d -> 'ket_luan' else '""'::jsonb end;
  if jsonb_typeof(kl) <> 'string' or char_length(kl #>> '{}') > (gh ->> 'ket_luan_ky_tu')::int then
    loi := format('Câu kết luận tối đa %s ký tự', gh ->> 'ket_luan_ky_tu'); return;
  end if;
  sach := jsonb_build_object('a', ra_a, 'b', ra_b, 'c', ra_c, 'd', jsonb_build_object('viec', vi, 'ket_luan', kl));
end $$;

revoke execute on all functions in schema th from public, anon, authenticated;
