-- 0001: lược đồ xq (O0 0.3 mục 3, 15.4) và hàm phụ trợ. Chạy lại được nhiều lần.
-- Nếu đã chạy 9000_kiem.sql (dự án thử) thì chạy lại 9000 sau 0001, vì 0001 đặt lại xq.gio() về giờ thật.

create extension if not exists pgcrypto with schema extensions;
create schema if not exists xq;

-- Không hàm mới nào tự cấp quyền chạy cho public, anon, authenticated (Supabase mặc định có cấp).
alter default privileges revoke execute on functions from public;
alter default privileges in schema public revoke execute on functions from public, anon, authenticated;
alter default privileges in schema xq revoke execute on functions from public, anon, authenticated;
alter default privileges in schema xq revoke all on tables from public, anon, authenticated;
do $$ begin
  -- cùng quy tắc cho vai supabase_admin (nếu vai hiện tại được phép)
  begin
    alter default privileges for role postgres in schema public revoke execute on functions from public, anon, authenticated;
    alter default privileges for role postgres revoke execute on functions from public;
  exception when others then null;
  end;
end $$;

revoke all on schema xq from public, anon, authenticated;

-- Miền để PostgREST trả byte thô khi gọi với Accept: application/octet-stream (thăm dò O1 (a)).
do $$ begin
  if not exists (select 1 from pg_type t join pg_namespace n on n.oid = t.typnamespace
                 where n.nspname = 'public' and t.typname = 'application/octet-stream') then
    create domain public."application/octet-stream" as bytea;
  end if;
end $$;

-- ===== Cấu hình, nạp từ laptop =====
create table if not exists xq.buoi (
  id int primary key default 1 check (id = 1),
  ma_buoi text not null,
  ngay text,
  giay_lam int not null,
  giay_phan_2 int not null default 0,
  an_han_giay int not null default 30,
  may_thi int not null default 25,
  may_du_phong text[] not null default '{}',
  nguong_roi_giay int not null default 30,
  loi_chung jsonb not null default '[]',
  canh_bao jsonb not null default '[]',
  nap_luc double precision,
  giay_lt int,
  diem_lt jsonb
);

create table if not exists xq.dot (
  so int primary key,
  ten text,
  nhom text,
  de text,
  cau text,
  gio text,
  loi jsonb not null default '[]',
  sha_de text, sha_khoa text, sha_cau text, sha_khoa_cau text,
  lt text, sha_lt text, sha_khoa_lt text
);

create table if not exists xq.de_cong_khai (
  ma_de text primary key,
  noi_dung jsonb not null,
  phim text,
  rong int,
  cao int,
  sha text
);

create table if not exists xq.cau_dao (
  ma_hv text not null,
  ma_bo text not null,
  noi_dung jsonb not null,
  primary key (ma_hv, ma_bo)
);

create table if not exists xq.cau_phim (
  ma_bo text not null,
  cau text not null,
  phim text not null,
  primary key (ma_bo, cau)
);

create table if not exists xq.phim (
  ten text primary key,
  kieu text not null,
  du_lieu bytea not null,
  rong int,
  cao int,
  sha text
);

create table if not exists xq.thi_sinh (
  ma_hv text primary key,
  ho_ten text,
  nhom text,
  may text
);

create table if not exists xq.nhan_vien (
  vai text primary key check (vai in ('giam_thi', 'quan_ly')),
  pin_bam text not null,
  dat_luc double precision
);

-- ===== Trạng thái buổi thi (chỉ hàm ghi) =====
create table if not exists xq.dot_tt (
  so int primary key references xq.dot (so) on delete cascade,
  tt text not null default 'chua_mo' check (tt in ('chua_mo', 'mo_vao', 'dang_lam', 'da_khoa')),
  ma_vao text,
  mo_luc double precision,
  bat_dau double precision,
  han double precision,
  han2 double precision,
  khoa_luc double precision,
  gia_han double precision not null default 0,
  chua_nhan jsonb not null default '[]',
  lt_bat boolean not null default false,
  han0 double precision
);

create table if not exists xq.bai (
  ma_hv text primary key,
  dot int references xq.dot (so) on delete cascade,
  de text,
  may text,
  may_cu text,
  token text,
  tt text not null default 'da_vao' check (tt in ('da_vao', 'dang_lam', 'da_khoa')),
  han double precision,
  han2 double precision,
  han0 double precision,
  pb int not null default 0,
  tra_loi jsonb,
  nhan_luc double precision,
  luc_uoc double precision,
  nhan_cuoi boolean not null default false,
  p2_pb int not null default 0,
  p2_tra_loi jsonb,
  p2_nhan_luc double precision,
  p2_luc_uoc double precision,
  p2_nhan_cuoi boolean not null default false,
  p0_pb int not null default 0,
  p0_tra_loi jsonb,
  p0_nhan_luc double precision,
  p0_luc_uoc double precision,
  p0_nhan_cuoi boolean not null default false,
  gia_han double precision not null default 0,
  vao_luc double precision,
  muon boolean not null default false,
  muon2 boolean not null default false,
  muon0 boolean not null default false,
  ma_cham text,
  mo_lai jsonb,
  keo_dai boolean not null default false,
  ls jsonb not null default '[]',
  san_sang_luc double precision,
  roi_lan int not null default 0,
  roi_giay double precision not null default 0,
  roi_tu double precision,
  roi_ly_do text
);

create table if not exists xq.den_muon (
  ma_hv text not null references xq.bai (ma_hv) on delete cascade,
  phan int not null check (phan in (0, 1, 2)),
  pb int not null,
  tra_loi jsonb,
  luc double precision,
  luc_uoc double precision,
  mat_tu double precision,
  duyet boolean,
  primary key (ma_hv, phan, pb)
);

create table if not exists xq.yeu_cau (
  id bigint primary key,
  loai text not null check (loai in ('khac_nhom', 'vao_muon', 'doi_may')),
  ma_hv text not null,
  may text,
  dot int,
  de text,
  token text,
  luc double precision,
  tt text not null default 'cho' check (tt in ('cho', 'dong_y', 'tu_choi', 'huy')),
  ai text,
  luc_duyet double precision
);

create table if not exists xq.token_ts (
  token text primary key,
  ma_hv text,
  may text,
  yc bigint,
  ngat text,
  tu_choi boolean not null default false
);

create table if not exists xq.xu_ly_tam (
  may text primary key,
  luc double precision
);

create table if not exists xq.su_kien (
  n bigint primary key,
  luc double precision not null,
  loai text not null,
  e jsonb not null
);

-- ===== Phụ trợ, không ghi nhật ký =====
create table if not exists xq.token_tam (
  token text primary key,
  ma_hv text,
  may text,
  che_do text,
  het double precision,
  dot int,
  truoc_bd boolean
);

create table if not exists xq.phien_nv (
  token text primary key,
  vai text not null,
  ten text,
  luc double precision,
  het double precision
);

create table if not exists xq.dieu_khien (
  id int primary key default 1 check (id = 1),
  token text
);

create table if not exists xq.dem_sai (
  khoa text primary key,
  n int not null default 0,
  cho_den double precision
);

create table if not exists xq.lien_lac (
  may text primary key,
  cuoi double precision
);

create table if not exists xq.mat_lien_lac (
  ma_hv text primary key,
  tu double precision,
  den double precision
);

-- ===== Chỉ mục =====
create index if not exists bai_dot_idx on xq.bai (dot);
create index if not exists bai_may_idx on xq.bai (may);
create index if not exists bai_token_idx on xq.bai (token);
create index if not exists yeu_cau_cho_idx on xq.yeu_cau (ma_hv) where tt = 'cho';
create index if not exists den_muon_cho_idx on xq.den_muon (ma_hv) where duyet is null;

-- ===== RLS: bật trên mọi bảng, không chính sách nào; không quyền cho vai API =====
do $$ declare t text; begin
  for t in select tablename from pg_tables where schemaname = 'xq' loop
    execute format('alter table xq.%I enable row level security', t);
  end loop;
end $$;
revoke all on all tables in schema xq from public, anon, authenticated;
revoke all on all sequences in schema xq from public, anon, authenticated;

-- ===== Hàm phụ trợ =====
create or replace function xq.gio() returns double precision
language sql stable set search_path = '' as $$
  select extract(epoch from now())::double precision
$$;

create or replace function xq.khoa_chung() returns void
language sql set search_path = '' as $$
  select pg_advisory_xact_lock(2627)
$$;

-- Lấy lại khóa chung nếu chưa giữ (lấy lại trong cùng giao dịch là không đổi gì).
create or replace function xq.ghi(loai text, du_lieu jsonb default '{}') returns jsonb
language plpgsql set search_path = '' as $$
declare
  k bigint;
  t double precision;
  s jsonb;
begin
  perform xq.khoa_chung();
  select coalesce(max(n), 0) + 1 into k from xq.su_kien;
  t := round(xq.gio()::numeric, 3)::double precision;
  s := coalesce(du_lieu, '{}'::jsonb) || jsonb_build_object('n', k, 'luc', t, 'loai', loai);
  insert into xq.su_kien (n, luc, loai, e) values (k, t, loai, s);
  return s;
end $$;

create or replace function xq.loi(ma int, thong_bao text, them jsonb default '{}') returns jsonb
language sql immutable set search_path = '' as $$
  select coalesce(them, '{}'::jsonb) || jsonb_build_object('ma', ma, 'loi', thong_bao)
$$;

create or replace function xq.an_han() returns int
language sql stable set search_path = '' as $$
  select coalesce((select an_han_giay from xq.buoi where id = 1), 30)
$$;

-- Địa chỉ người gọi, chỉ để đếm sai PIN.
create or replace function xq.ip() returns text
language plpgsql stable set search_path = '' as $$
declare
  h jsonb := coalesce(nullif(current_setting('request.headers', true), '')::jsonb, '{}');
  x text;
begin
  x := nullif(trim(h ->> 'cf-connecting-ip'), '');
  if x is null then
    x := nullif(trim(split_part(coalesce(h ->> 'x-forwarded-for', ''), ',', 1)), '');
  end if;
  return coalesce(x, '');
end $$;

create or replace function xq.ma_ngau_nhien(so_byte int default 16) returns text
language sql volatile set search_path = '' as $$
  select translate(encode(extensions.gen_random_bytes(so_byte), 'base64'), E'+/=\n', '-_')
$$;

create or replace function xq.tat_ca_may() returns text[]
language sql stable set search_path = '' as $$
  select coalesce(
    (select array(select to_char(i, 'FM00') from generate_series(1, b.may_thi) i) || b.may_du_phong
       from xq.buoi b where b.id = 1),
    '{}'::text[])
$$;

create or replace function xq.may_hop_le(may text) returns boolean
language sql stable set search_path = '' as $$
  select coalesce(may ~ '^[0-9]{2}$' and may = any (xq.tat_ca_may()), false)
$$;

create or replace function xq.dot_hien() returns int
language sql stable set search_path = '' as $$
  select so from xq.dot_tt where tt in ('mo_vao', 'dang_lam') order by so limit 1
$$;

-- Đợt hiện, không có thì đợt chưa mở đầu tiên, không có thì đợt khóa cuối (đợt chưa có dòng dot_tt coi như chưa mở).
create or replace function xq.dot_xem() returns int
language sql stable set search_path = '' as $$
  select coalesce(
    xq.dot_hien(),
    (select d.so from xq.dot d left join xq.dot_tt t on t.so = d.so
      where coalesce(t.tt, 'chua_mo') = 'chua_mo' order by d.so limit 1),
    (select so from xq.dot_tt where tt = 'da_khoa' order by so desc limit 1))
$$;

-- Bài đang giữ máy; bài mở lại chưa vào máy không giữ máy cũ; bài kéo dài vẫn giữ.
create or replace function xq.may_ban(may text, tru text default null) returns xq.bai
language sql stable set search_path = '' as $$
  select b.* from xq.bai b
   where b.may = $1
     and b.tt in ('da_vao', 'dang_lam')
     and b.ma_hv is distinct from $2
     and (b.dot is not distinct from xq.dot_hien()
          or coalesce((b.mo_lai ->> 'vao')::boolean, false)
          or b.keo_dai)
   limit 1
$$;
