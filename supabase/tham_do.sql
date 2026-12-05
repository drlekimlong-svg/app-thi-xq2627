-- Thăm dò O1 (chỉ dự án thử). Tạo hàm thăm dò; xóa bằng tham_do_xoa.sql.
-- (d) hàm không cấp quyền gì thêm: xem anon có tự chạy được không.
create or replace function public.tham_do_d() returns int
language sql security definer set search_path = '' as $$ select 1 $$;

-- (a) trả bytea
create or replace function public.tham_do_a() returns bytea
language sql security definer set search_path = '' as $$ select '\x89504e470d0a1a0a'::bytea $$;
grant execute on function public.tham_do_a() to anon;

-- (c) chỉ báo tên đầu có mặt
create or replace function public.tham_do_c() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare h jsonb := coalesce(nullif(current_setting('request.headers', true), '')::jsonb, '{}');
begin
  return jsonb_build_object(
    'cf_connecting_ip', h ? 'cf-connecting-ip',
    'x_forwarded_for', h ? 'x-forwarded-for',
    'x_real_ip', h ? 'x-real-ip',
    'ten_dau', (select jsonb_agg(k order by k) from jsonb_object_keys(h) k));
end $$;
grant execute on function public.tham_do_c() to anon;

-- (b) hàm thường để thử đầu apikey / Authorization
create or replace function public.tham_do_b(d jsonb) returns jsonb
language sql security definer set search_path = '' as $$ select jsonb_build_object('ok', true) $$;
grant execute on function public.tham_do_b(jsonb) to anon;

select has_function_privilege('anon', 'public.tham_do_d()', 'execute') as anon_tu_chay_duoc;

-- (a2) bytea qua miền "application/octet-stream" (PostgREST: Accept octet-stream chỉ chạy với miền này)
create domain public."application/octet-stream" as bytea;
create or replace function public.tham_do_e() returns public."application/octet-stream"
language sql security definer set search_path = '' as $$ select '\x89504e470d0a1a0a'::public."application/octet-stream" $$;
grant execute on function public.tham_do_e() to anon;
notify pgrst, 'reload schema';
