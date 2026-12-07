-- 0009: hàm công khai của trang thực hành (DAC_TA_TRANG_THUC_HANH_v0.1.md mục 3, 4). Chạy sau 0008. Chạy lại được. CHỈ dự án thử.
-- Lỗi nghiệp vụ trả trong JSON {ma, loi} (HTTP 200); riêng th_phim dùng mã HTTP như ts_phim. Không lấy xq.khoa_chung().

-- ===== phụ trợ dùng chung của 0009 =====
-- Kiểm vào buổi (dùng cho th_vao và th_xac_nhan). Trả {ma_hv, ho_ten, buoi} hoặc lỗi {ma, loi}.
create or replace function th.kiem_vao(d jsonb) returns jsonb
language plpgsql set search_path = '' as $$
declare b th.buoi; v_hv text; v_ip text; cho int; hv th.hoc_vien;
begin
  b := th.buoi_hien();
  if b.ma is null or b.tt = 'chua_mo' then return xq.loi(423, 'Chưa mở buổi thực hành'); end if;
  if b.tt = 'xong' then return xq.loi(410, 'Buổi thực hành đã kết thúc'); end if;
  v_ip := xq.ip();
  cho := th.dem_sai_con('ip:' || v_ip);
  if cho > 0 then return xq.loi(429, format('Nhập sai nhiều lần, chờ %s giây rồi thử lại', cho)); end if;
  v_hv := upper(trim(coalesce(d ->> 'ma_hv', '')));
  select * into hv from th.hoc_vien where ma_hv = v_hv;
  if v_hv = '' or hv.ma_hv is null then
    perform th.dem_sai_them('ip:' || v_ip, 30, 60);
    return xq.loi(404, 'Không có mã học viên này');
  end if;
  -- đếm sai mã vào theo mã học viên: nhiều máy dùng 5G có thể chung một địa chỉ ra ngoài
  cho := th.dem_sai_con('vao:' || v_hv);
  if cho > 0 then return xq.loi(429, format('Nhập sai mã vào nhiều lần, chờ %s giây rồi thử lại', cho)); end if;
  if coalesce(d ->> 'ma_vao', '') is distinct from b.ma_vao then
    perform th.dem_sai_them('vao:' || v_hv, 10, 30);
    return xq.loi(403, 'Mã vào chưa đúng');
  end if;
  perform th.dem_sai_xoa('vao:' || v_hv);
  return jsonb_build_object('ma_hv', hv.ma_hv, 'ho_ten', hv.ho_ten, 'buoi', jsonb_build_object('ma', b.ma, 'ten', b.ten));
end $$;

-- ===== học viên =====
create or replace function public.th_tt(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; b th.buoi; nh th.nhip; tk th.token; r jsonb;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  g := th.gio();
  b := th.buoi_hien();
  r := jsonb_build_object('gio', g, 'buoi', case when b.ma is null then null else jsonb_build_object('ma', b.ma, 'ten', b.ten, 'tt', b.tt) end);
  if coalesce(d ->> 'token', '') = '' then return r; end if;
  select * into tk from th.token t where t.token = d ->> 'token';
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if tk.ngat is not null then return r || jsonb_build_object('ngat', tk.ngat); end if;
  if jsonb_typeof(d -> 'tai') = 'number' then
    update th.token t set tai = greatest(t.tai, least(greatest((d ->> 'tai')::numeric, 0), 3)::int) where t.token = tk.token;
  end if;
  select * into b from th.buoi where ma = tk.buoi;
  select * into nh from th.nhip where buoi = tk.buoi;
  return jsonb_build_object(
    'gio', g,
    'buoi', jsonb_build_object('ma', b.ma, 'ten', b.ten, 'tt', b.tt),
    'ma_hv', tk.ma_hv,
    'ho_ten', (select h.ho_ten from th.hoc_vien h where h.ma_hv = tk.ma_hv),
    'nhip', th.nhip_json(nh),
    'nhan', coalesce((select jsonb_object_agg(x.so || '-' || x.luot, x.pb) from th.bai x where x.buoi = tk.buoi and x.ma_hv = tk.ma_hv), '{}'::jsonb));
end $$;

create or replace function public.th_vao(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r jsonb;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  r := th.kiem_vao(d);
  if r ? 'ma' then return r; end if;
  return jsonb_build_object('ma_hv', r -> 'ma_hv', 'ho_ten', r -> 'ho_ten');   -- không cấp token, không ngắt ai
end $$;

create or replace function public.th_xac_nhan(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r jsonb; v_hv text; v_buoi text; v_tb text; tk text;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  r := th.kiem_vao(d);
  if r ? 'ma' then return r; end if;
  v_hv := r ->> 'ma_hv'; v_buoi := r -> 'buoi' ->> 'ma';
  perform pg_advisory_xact_lock(hashtext('th_hv:' || v_hv));   -- hai thiết bị cùng mã bấm cùng lúc: lần lượt
  v_tb := case when coalesce(d ->> 'thiet_bi', '') ~ '^[0-9a-f]{16}$' then d ->> 'thiet_bi' end;
  update th.token t set ngat = 'Bài đã chuyển sang thiết bị khác' where t.buoi = v_buoi and t.ma_hv = v_hv and t.ngat is null;
  tk := xq.ma_ngau_nhien(16);
  insert into th.token (token, buoi, ma_hv, thiet_bi, luc) values (tk, v_buoi, v_hv, v_tb, th.gio());
  return jsonb_build_object('token', tk, 'ma_hv', v_hv, 'ho_ten', r -> 'ho_ten', 'buoi', r -> 'buoi');
end $$;

create or replace function public.th_goi(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare tk th.token; b th.buoi;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  select * into tk from th.token t where t.token = coalesce(d ->> 'token', '');
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if tk.ngat is not null then return xq.loi(410, tk.ngat); end if;
  select * into b from th.buoi where ma = tk.buoi;
  return jsonb_build_object(
    'chung', (select c.chung from th.cau_hinh c where c.id = 1),
    'phim', coalesce((select jsonb_agg(jsonb_build_object('so', u.i, 'tinh_huong', p.de ->> 'tinh_huong',
                                                          'rong', (p.de ->> 'rong')::int, 'cao', (p.de ->> 'cao')::int) order by u.i)
                        from unnest(b.phim) with ordinality as u(ma, i) join th.phim p on p.ma = u.ma), '[]'::jsonb),
    'bai', coalesce((select jsonb_object_agg(x.so || '-' || x.luot, jsonb_build_object('pb', x.pb, 'tra_loi', x.tra_loi))
                       from th.bai x where x.buoi = tk.buoi and x.ma_hv = tk.ma_hv), '{}'::jsonb));
end $$;

-- Gọi POST rpc/th_phim thân {token, so} với Accept: application/octet-stream. Nhận token học viên hoặc token quản trị phòng.
create or replace function public.th_phim(token text, so int) returns public."application/octet-stream"
language plpgsql security definer set search_path = '' as $$
declare tk th.token; b th.buoi; v_du bytea;
begin
  select * into tk from th.token t where t.token = coalesce(th_phim.token, '');
  if tk.token is not null then
    if tk.ngat is not null then raise sqlstate 'PT401' using message = 'Phiên không còn, nhập lại mã'; end if;
    select * into b from th.buoi x where x.ma = tk.buoi;
  elsif th.la_qt(th_phim.token) then
    b := th.buoi_hien();
  else
    raise sqlstate 'PT401' using message = 'Phiên không còn, nhập lại mã';
  end if;
  if b.ma is null or b.tt = 'chua_mo' then raise sqlstate 'PT423' using message = 'Chưa có phim'; end if;
  if th_phim.so is null or th_phim.so < 1 or th_phim.so > coalesce(array_length(b.phim, 1), 0) then
    raise sqlstate 'PT404' using message = 'Không có phim này';
  end if;
  select a.du_lieu into v_du from th.phim p join th.anh a on a.ten = p.anh where p.ma = b.phim[th_phim.so];
  if v_du is null then raise sqlstate 'PT404' using message = 'Không có phim này'; end if;
  return v_du;
end $$;

create or replace function public.th_luu(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; tk th.token; b th.buoi; nh th.nhip; c th.cau_hinh; ph th.phim; kt record;
  v_so int; v_luot int; v_pb int; v_tl jsonb;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  g := th.gio();
  select * into tk from th.token t where t.token = coalesce(d ->> 'token', '');
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if tk.ngat is not null then return xq.loi(410, tk.ngat); end if;
  if jsonb_typeof(d -> 'so') is distinct from 'number' or jsonb_typeof(d -> 'luot') is distinct from 'number'
     or jsonb_typeof(d -> 'pb') is distinct from 'number' then
    return xq.loi(400, 'Thiếu so, luot hay pb');
  end if;
  v_so := (d ->> 'so')::numeric::int; v_luot := (d ->> 'luot')::numeric::int; v_pb := (d ->> 'pb')::numeric::int;
  select * into b from th.buoi where ma = tk.buoi;
  select * into nh from th.nhip where buoi = tk.buoi;
  select * into c from th.cau_hinh where id = 1;
  if b.tt <> 'mo' then return xq.loi(423, 'Buổi thực hành đã kết thúc'); end if;
  if nh.buoi is null or (v_so, v_luot) > (nh.so, nh.luot) or (v_so = nh.so and v_luot = nh.luot and nh.tt = 'cho') then
    return xq.loi(423, 'Lượt này chưa mở');
  end if;
  if v_so <> nh.so or v_luot <> nh.luot or nh.tt not in ('lam', 'khoa') or g > nh.han + c.an_han_giay then
    return xq.loi(423, 'Lượt này đã khóa');
  end if;
  select * into ph from th.phim where ma = b.phim[v_so];
  select * into kt from th.kiem_tra_loi(d -> 'tra_loi', c.chung, (ph.de ->> 'rong')::int, (ph.de ->> 'cao')::int);
  if kt.loi is not null then return xq.loi(400, kt.loi); end if;
  v_tl := kt.sach;
  insert into th.bai (buoi, ma_hv, so, luot, pb, tra_loi, luc_nhan, thiet_bi)
  values (tk.buoi, tk.ma_hv, v_so, v_luot, v_pb, v_tl, g, tk.thiet_bi)
  on conflict (buoi, ma_hv, so, luot) do update
    set pb = excluded.pb, tra_loi = excluded.tra_loi, luc_nhan = excluded.luc_nhan, thiet_bi = excluded.thiet_bi
    where th.bai.pb < excluded.pb;   -- bản cũ hơn bản đã nhận: không ghi đè, không báo lỗi
  return (select jsonb_build_object('pb_nhan', x.pb, 'luc_nhan', x.luc_nhan) from th.bai x
           where x.buoi = tk.buoi and x.ma_hv = tk.ma_hv and x.so = v_so and x.luot = v_luot);
end $$;

create or replace function public.th_dap_an(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare tk th.token; b th.buoi; ph th.phim; v_so int;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  select * into tk from th.token t where t.token = coalesce(d ->> 'token', '');
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if tk.ngat is not null then return xq.loi(410, tk.ngat); end if;
  if jsonb_typeof(d -> 'so') is distinct from 'number' then return xq.loi(400, 'Thiếu so'); end if;
  v_so := (d ->> 'so')::numeric::int;
  if not th.toi_dap_an(tk.buoi, v_so) then return xq.loi(423, 'Chưa tới lúc mở đáp án'); end if;
  select * into b from th.buoi where ma = tk.buoi;
  select * into ph from th.phim where ma = b.phim[v_so];
  if ph.ma is null then return xq.loi(404, 'Không có phim này'); end if;
  return jsonb_build_object('khoa', ph.khoa_hv, 'giang', ph.giang,
    'bai', jsonb_build_object(
      '1', (select jsonb_build_object('pb', x.pb, 'tra_loi', x.tra_loi) from th.bai x where x.buoi = tk.buoi and x.ma_hv = tk.ma_hv and x.so = v_so and x.luot = 1),
      '2', (select jsonb_build_object('pb', x.pb, 'tra_loi', x.tra_loi) from th.bai x where x.buoi = tk.buoi and x.ma_hv = tk.ma_hv and x.so = v_so and x.luot = 2)));
end $$;

-- ===== quản trị phòng =====
create or replace function public.th_qt_vao(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; v_ip text; cho int; v_bam text; tk text;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  g := th.gio();
  v_ip := xq.ip();
  cho := th.dem_sai_con('pin:' || v_ip);
  if cho > 0 then return xq.loi(429, format('Nhập sai PIN quá nhiều lần, chờ %s giây rồi thử lại', cho)); end if;
  select c.pin_bam into v_bam from th.cau_hinh c where c.id = 1;
  if v_bam is null or coalesce(d ->> 'pin', '') = '' or v_bam <> extensions.crypt(d ->> 'pin', v_bam) then
    perform th.dem_sai_them('pin:' || v_ip, 5, 60);
    return xq.loi(403, 'Sai PIN');
  end if;
  perform th.dem_sai_xoa('pin:' || v_ip);
  delete from th.phien_qt q where q.het <= g;
  tk := xq.ma_ngau_nhien(16);
  insert into th.phien_qt (token, luc, het) values (tk, g, g + 12 * 3600);
  return jsonb_build_object('token', tk);
end $$;

create or replace function public.th_qt_tt(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; c th.cau_hinh; b th.buoi; nh th.nhip; v_tt text;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  if not th.la_qt(d ->> 'token') then return xq.loi(401, 'Phiên quản trị không còn, nhập lại PIN'); end if;
  g := th.gio();
  select * into c from th.cau_hinh where id = 1;
  b := th.buoi_hien();
  select * into nh from th.nhip where buoi = b.ma;
  v_tt := th.tt_hl(nh);
  return jsonb_build_object(
    'gio', g,
    'buoi_hien', c.buoi_hien,
    'ds_buoi', coalesce((select jsonb_agg(jsonb_build_object('ma', x.ma, 'ten', x.ten, 'ngay', x.ngay, 'tt', x.tt) order by x.ngay, x.ma) from th.buoi x), '[]'::jsonb),
    'buoi', case when b.ma is null then null else jsonb_build_object('ma', b.ma, 'ten', b.ten, 'tt', b.tt, 'ma_vao', b.ma_vao) end,
    'nhip', th.nhip_json(nh),
    'phut_l1', c.phut_l1, 'phut_l2', c.phut_l2,
    'dem', jsonb_build_object(
      'da_vao', (select count(distinct t.ma_hv) from th.token t where t.buoi = b.ma and t.ngat is null),
      'da_tai_du', (select count(distinct t.ma_hv) from th.token t where t.buoi = b.ma and t.ngat is null and t.tai >= coalesce(array_length(b.phim, 1), 3)),
      'nhan', coalesce((select jsonb_object_agg(q.k, q.dem) from (select x.so || '-' || x.luot k, count(*) dem from th.bai x where x.buoi = b.ma group by 1) q), '{}'::jsonb)),
    'chua_luu', case when nh.buoi is null or v_tt not in ('lam', 'khoa') then '[]'::jsonb
                     else coalesce((select jsonb_agg(jsonb_build_object('ma_hv', t.ma_hv, 'ho_ten', h.ho_ten) order by t.ma_hv)
                                      from (select distinct t0.ma_hv from th.token t0 where t0.buoi = b.ma and t0.ngat is null) t
                                      left join th.hoc_vien h on h.ma_hv = t.ma_hv
                                     where not exists (select 1 from th.bai x where x.buoi = b.ma and x.ma_hv = t.ma_hv and x.so = nh.so and x.luot = nh.luot)), '[]'::jsonb) end);
end $$;

create or replace function public.th_qt_lenh(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; b th.buoi; nh th.nhip; v_lenh text; v_tt text; v_phut int; v_ma text;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  if not th.la_qt(d ->> 'token') then return xq.loi(401, 'Phiên quản trị không còn, nhập lại PIN'); end if;
  perform pg_advisory_xact_lock(26271);   -- lệnh quản trị phòng chạy lần lượt
  g := th.gio();
  v_lenh := coalesce(d ->> 'lenh', '');
  b := th.buoi_hien();

  if v_lenh = 'chon_buoi' then
    if b.ma is not null and b.tt = 'mo' then return xq.loi(409, 'Đang có buổi mở; kết thúc buổi đó trước'); end if;
    if not exists (select 1 from th.buoi x where x.ma = d ->> 'buoi') then return xq.loi(400, 'Không có buổi này'); end if;
    update th.cau_hinh set buoi_hien = d ->> 'buoi' where id = 1;
    b := th.buoi_hien();
    select * into nh from th.nhip where buoi = b.ma;
    return jsonb_build_object('ok', true, 'buoi', jsonb_build_object('ma', b.ma, 'ten', b.ten, 'tt', b.tt), 'nhip', th.nhip_json(nh));
  end if;

  if b.ma is null then return xq.loi(409, 'Chưa chọn buổi'); end if;

  if v_lenh = 'mo_vao' then
    if b.tt <> 'chua_mo' then return xq.loi(409, 'Buổi này đã mở hay đã kết thúc'); end if;
    v_ma := lpad(floor(random() * 1000000)::int::text, 6, '0');
    update th.buoi set tt = 'mo', ma_vao = v_ma, mo_luc = g where ma = b.ma;
    insert into th.nhip (buoi, so, luot, tt, n) values (b.ma, 1, 1, 'cho', 0)
      on conflict (buoi) do update set so = 1, luot = 1, tt = 'cho', bat_dau = null, han = null, n = th.nhip.n + 1;
    select * into nh from th.nhip where buoi = b.ma;
    return jsonb_build_object('ok', true, 'buoi', jsonb_build_object('ma', b.ma, 'ten', b.ten, 'tt', 'mo', 'ma_vao', v_ma), 'nhip', th.nhip_json(nh));
  end if;

  if b.tt <> 'mo' then return xq.loi(409, 'Buổi này chưa mở hay đã kết thúc'); end if;
  select * into nh from th.nhip where buoi = b.ma;
  if nh.buoi is null then return xq.loi(409, 'Buổi chưa có nhịp'); end if;
  if jsonb_typeof(d -> 'n') is distinct from 'number' or (d ->> 'n')::numeric::int <> nh.n then
    return xq.loi(409, 'Trạng thái đã đổi, tải lại');
  end if;
  v_tt := th.tt_hl(nh);
  if v_lenh in ('bat_dau', 'mo_luot_2', 'gia_han') then
    if jsonb_typeof(d -> 'phut') is distinct from 'number' or (d ->> 'phut')::numeric <> floor((d ->> 'phut')::numeric)
       or (d ->> 'phut')::numeric not between 1 and 60 then
      return xq.loi(400, 'Số phút phải là số nguyên 1–60');
    end if;
    v_phut := (d ->> 'phut')::numeric::int;
  end if;

  if v_lenh = 'bat_dau' then
    if not (v_tt = 'cho' and nh.luot = 1) then return xq.loi(409, 'Chỉ bắt đầu được lượt 1 của phim đang chờ'); end if;
    update th.nhip set tt = 'lam', bat_dau = g, han = g + v_phut * 60, n = n + 1 where buoi = b.ma;
  elsif v_lenh = 'khoa' then
    if v_tt <> 'lam' then return xq.loi(409, 'Không có lượt nào đang làm'); end if;
    update th.nhip set tt = 'khoa', han = g, n = n + 1 where buoi = b.ma;
  elsif v_lenh = 'mo_luot_2' then
    if not (v_tt = 'khoa' and nh.luot = 1) then return xq.loi(409, 'Chỉ mở lượt 2 khi lượt 1 đã khóa'); end if;
    update th.nhip set luot = 2, tt = 'lam', bat_dau = g, han = g + v_phut * 60, n = n + 1 where buoi = b.ma;
  elsif v_lenh = 'mo_dap_an' then
    if not (v_tt = 'khoa' and nh.luot = 2) then return xq.loi(409, 'Chỉ mở đáp án khi lượt 2 đã khóa'); end if;
    update th.nhip set tt = 'dap_an', n = n + 1 where buoi = b.ma;
  elsif v_lenh = 'sang_phim' then
    if nh.tt <> 'dap_an' then return xq.loi(409, 'Chỉ sang phim sau khi đã mở đáp án'); end if;
    if nh.so >= coalesce(array_length(b.phim, 1), 3) then return xq.loi(409, 'Đã hết phim; bấm Kết thúc buổi'); end if;
    update th.nhip set so = so + 1, luot = 1, tt = 'cho', bat_dau = null, han = null, n = n + 1 where buoi = b.ma;
  elsif v_lenh = 'gia_han' then
    if v_tt not in ('lam', 'khoa') then return xq.loi(409, 'Chỉ cộng phút cho lượt đang làm hay vừa khóa'); end if;
    update th.nhip set tt = 'lam', han = greatest(han, g) + v_phut * 60, n = n + 1 where buoi = b.ma;
  elsif v_lenh = 'ket_thuc' then
    update th.nhip set tt = case when tt = 'lam' then 'khoa' else tt end,
                       han = case when tt = 'lam' then least(han, g) else han end, n = n + 1 where buoi = b.ma;
    update th.buoi set tt = 'xong', xong_luc = g where ma = b.ma;
  else
    return xq.loi(400, 'Lệnh không hợp lệ');
  end if;
  select * into b from th.buoi where ma = b.ma;
  select * into nh from th.nhip where buoi = b.ma;
  return jsonb_build_object('ok', true, 'buoi', jsonb_build_object('ma', b.ma, 'ten', b.ten, 'tt', b.tt, 'ma_vao', b.ma_vao), 'nhip', th.nhip_json(nh));
end $$;

create or replace function public.th_qt_tong_hop(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare b th.buoi; ph th.phim; v_so int; v_luot int;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  if not th.la_qt(d ->> 'token') then return xq.loi(401, 'Phiên quản trị không còn, nhập lại PIN'); end if;
  if jsonb_typeof(d -> 'so') is distinct from 'number' or coalesce(d ->> 'luot', '') not in ('1', '2') then return xq.loi(400, 'Thiếu so hay luot'); end if;
  v_so := (d ->> 'so')::numeric::int; v_luot := (d ->> 'luot')::int;
  b := th.buoi_hien();
  if b.ma is null or not th.toi_dap_an(b.ma, v_so) then return xq.loi(423, 'Chưa tới lúc mở đáp án'); end if;
  select * into ph from th.phim where ma = b.phim[v_so];
  return jsonb_build_object('de', ph.de, 'khoa', ph.khoa_hv, 'chung', (select c.chung from th.cau_hinh c where c.id = 1),
    'bai', coalesce((select jsonb_agg(x.tra_loi order by random()) from th.bai x where x.buoi = b.ma and x.so = v_so and x.luot = v_luot), '[]'::jsonb));
end $$;

-- ===== laptop (chỉ khóa bí mật) =====
-- d: {chung, phut_l1, phut_l2, an_han_giay, buoi: [{ma, ten, ngay, phim: [3 mã]}], phim: [{ma, de, khoa_hv, giang, anh}], hoc_vien: [{ma_hv, ho_ten, buoi_dk}], ep}
create or replace function public.cc_th_nap(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare x jsonb; v_ma text; v_phim text[]; cu text[]; cb jsonb := '[]'; ma_ds text[];
begin
  perform pg_advisory_xact_lock(26271);
  if jsonb_typeof(d -> 'chung') is distinct from 'object' then return xq.loi(400, 'Thiếu chung'); end if;
  if jsonb_typeof(d -> 'buoi') is distinct from 'array' or jsonb_typeof(d -> 'phim') is distinct from 'array'
     or jsonb_typeof(d -> 'hoc_vien') is distinct from 'array' then
    return xq.loi(400, 'Thiếu buoi, phim hay hoc_vien');
  end if;
  -- kiểm trước khi ghi
  for x in select value from jsonb_array_elements(d -> 'phim') loop
    if coalesce(x ->> 'ma', '') !~ '^[A-Z0-9]{2,8}$' or jsonb_typeof(x -> 'de') is distinct from 'object'
       or jsonb_typeof(x -> 'khoa_hv') is distinct from 'object' or coalesce(x ->> 'anh', '') = '' then
      return xq.loi(400, format('Phim %s thiếu trường', coalesce(x ->> 'ma', '?')));
    end if;
  end loop;
  for x in select value from jsonb_array_elements(d -> 'buoi') loop
    v_phim := array(select jsonb_array_elements_text(x -> 'phim'));
    if coalesce(x ->> 'ma', '') = '' or coalesce(array_length(v_phim, 1), 0) <> 3 then
      return xq.loi(400, format('Buổi %s phải có đúng 3 phim', coalesce(x ->> 'ma', '?')));
    end if;
    if exists (select 1 from unnest(v_phim) m where m not in (select p ->> 'ma' from jsonb_array_elements(d -> 'phim') p)
                                                and m not in (select ma from th.phim)) then
      return xq.loi(400, format('Buổi %s dùng phim chưa nạp', x ->> 'ma'));
    end if;
    select phim into cu from th.buoi where ma = x ->> 'ma';
    if cu is not null and cu is distinct from v_phim and exists (select 1 from th.bai y where y.buoi = x ->> 'ma')
       and not coalesce((d ->> 'ep')::boolean, false) then
      return xq.loi(409, format('Buổi %s đã có bài, không đổi phim được (gửi ep: true nếu chắc)', x ->> 'ma'));
    end if;
  end loop;
  -- ghi
  insert into th.cau_hinh (id, chung, phut_l1, phut_l2, an_han_giay, nap_luc)
  values (1, d -> 'chung', coalesce((d ->> 'phut_l1')::int, 10), coalesce((d ->> 'phut_l2')::int, 15), coalesce((d ->> 'an_han_giay')::int, 30), th.gio())
  on conflict (id) do update set chung = excluded.chung, phut_l1 = excluded.phut_l1, phut_l2 = excluded.phut_l2,
                                 an_han_giay = excluded.an_han_giay, nap_luc = excluded.nap_luc;
  for x in select value from jsonb_array_elements(d -> 'phim') loop
    insert into th.phim (ma, de, khoa_hv, giang, anh) values (x ->> 'ma', x -> 'de', x -> 'khoa_hv', x -> 'giang', x ->> 'anh')
    on conflict (ma) do update set de = excluded.de, khoa_hv = excluded.khoa_hv, giang = excluded.giang, anh = excluded.anh;
    if not exists (select 1 from th.anh a where a.ten = x ->> 'anh') then
      cb := cb || to_jsonb(format('Phim %s: chưa có ảnh %s (gửi cc_th_nap_anh)', x ->> 'ma', x ->> 'anh'));
    end if;
  end loop;
  for x in select value from jsonb_array_elements(d -> 'buoi') loop
    insert into th.buoi (ma, ten, ngay, phim) values (x ->> 'ma', x ->> 'ten', x ->> 'ngay', array(select jsonb_array_elements_text(x -> 'phim')))
    on conflict (ma) do update set ten = excluded.ten, ngay = excluded.ngay, phim = excluded.phim;
  end loop;
  for x in select value from jsonb_array_elements(d -> 'hoc_vien') loop
    v_ma := upper(trim(coalesce(x ->> 'ma_hv', '')));
    if v_ma = '' then continue; end if;
    insert into th.hoc_vien (ma_hv, ho_ten, buoi_dk) values (v_ma, x ->> 'ho_ten', nullif(x ->> 'buoi_dk', ''))
    on conflict (ma_hv) do update set ho_ten = excluded.ho_ten, buoi_dk = excluded.buoi_dk;
  end loop;
  ma_ds := array(select upper(trim(e ->> 'ma_hv')) from jsonb_array_elements(d -> 'hoc_vien') e);
  delete from th.hoc_vien h where not (h.ma_hv = any (ma_ds)) and not exists (select 1 from th.bai y where y.ma_hv = h.ma_hv);
  return jsonb_build_object('ok', true, 'canh_bao', cb);
end $$;

create or replace function public.cc_th_nap_anh(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_du bytea; v_sha text;
begin
  if coalesce(d ->> 'ten', '') !~ '^[0-9a-f]{16}\.(jpg|jpeg|png)$' then return xq.loi(400, 'Tên ảnh không hợp lệ'); end if;
  if coalesce(d ->> 'kieu', '') not in ('image/jpeg', 'image/png') then return xq.loi(400, 'Kiểu ảnh không hợp lệ'); end if;
  v_du := decode(coalesce(d ->> 'b64', ''), 'base64');
  if octet_length(v_du) = 0 then return xq.loi(400, 'Ảnh rỗng'); end if;
  v_sha := encode(extensions.digest(v_du, 'sha256'), 'hex');
  if d ? 'sha' and d ->> 'sha' is distinct from v_sha then return xq.loi(400, 'SHA-256 không khớp'); end if;
  insert into th.anh (ten, kieu, du_lieu, sha) values (d ->> 'ten', d ->> 'kieu', v_du, v_sha)
  on conflict (ten) do update set kieu = excluded.kieu, du_lieu = excluded.du_lieu, sha = excluded.sha;
  return jsonb_build_object('ok', true, 'sha', v_sha);
end $$;

create or replace function public.cc_th_dat_pin(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(d ->> 'pin', '') !~ '^[0-9]{6}$' then return xq.loi(400, 'PIN phải là 6 chữ số'); end if;
  if not exists (select 1 from th.cau_hinh where id = 1) then return xq.loi(409, 'Chưa nạp cấu hình (cc_th_nap)'); end if;
  update th.cau_hinh set pin_bam = extensions.crypt(d ->> 'pin', extensions.gen_salt('bf')) where id = 1;
  delete from th.phien_qt where true;
  return jsonb_build_object('ok', true);
end $$;

create or replace function public.cc_th_keo_ve(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_b text := nullif(coalesce(d ->> 'buoi', ''), '');
begin
  return jsonb_build_object(
    'gio', th.gio(),
    'buoi', coalesce((select jsonb_agg(to_jsonb(x) order by x.ma) from th.buoi x where v_b is null or x.ma = v_b), '[]'::jsonb),
    'nhip', coalesce((select jsonb_agg(to_jsonb(x)) from th.nhip x where v_b is null or x.buoi = v_b), '[]'::jsonb),
    'bai', coalesce((select jsonb_agg(to_jsonb(x) order by x.buoi, x.ma_hv, x.so, x.luot) from th.bai x where v_b is null or x.buoi = v_b), '[]'::jsonb),
    'hoc_vien', coalesce((select jsonb_agg(to_jsonb(x) order by x.ma_hv) from th.hoc_vien x), '[]'::jsonb),
    'token', coalesce((select jsonb_agg(jsonb_build_object('buoi', x.buoi, 'ma_hv', x.ma_hv, 'thiet_bi', x.thiet_bi, 'luc', x.luc, 'tai', x.tai, 'ngat', x.ngat) order by x.luc)
                         from th.token x where v_b is null or x.buoi = v_b), '[]'::jsonb));
end $$;

create or replace function public.cc_th_xoa(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform pg_advisory_xact_lock(26271);
  if coalesce((d ->> 'tat_ca')::boolean, false) then
    delete from th.bai where true; delete from th.token where true; delete from th.nhip where true; delete from th.phien_qt where true;
    delete from th.dem_sai where true; delete from th.hoc_vien where true; delete from th.buoi where true; delete from th.phim where true;
    delete from th.anh where true;
    update th.cau_hinh set buoi_hien = null, pin_bam = null where id = 1;
  elsif coalesce((d ->> 'ho_ten')::boolean, false) then
    update th.hoc_vien set ho_ten = null where true;
  else
    return xq.loi(400, 'Gửi {ho_ten: true} hay {tat_ca: true}');
  end if;
  return jsonb_build_object('ok', true);
end $$;

-- ===== quyền =====
revoke execute on all functions in schema th from public, anon, authenticated;
revoke execute on function public.th_tt(jsonb), public.th_vao(jsonb), public.th_xac_nhan(jsonb), public.th_goi(jsonb),
  public.th_phim(text, int), public.th_luu(jsonb), public.th_dap_an(jsonb), public.th_qt_vao(jsonb), public.th_qt_tt(jsonb),
  public.th_qt_lenh(jsonb), public.th_qt_tong_hop(jsonb),
  public.cc_th_nap(jsonb), public.cc_th_nap_anh(jsonb), public.cc_th_dat_pin(jsonb), public.cc_th_keo_ve(jsonb), public.cc_th_xoa(jsonb)
  from public, anon, authenticated;
grant execute on function public.th_tt(jsonb), public.th_vao(jsonb), public.th_xac_nhan(jsonb), public.th_goi(jsonb),
  public.th_phim(text, int), public.th_luu(jsonb), public.th_dap_an(jsonb), public.th_qt_vao(jsonb), public.th_qt_tt(jsonb),
  public.th_qt_lenh(jsonb), public.th_qt_tong_hop(jsonb)
  to anon;
grant execute on function public.cc_th_nap(jsonb), public.cc_th_nap_anh(jsonb), public.cc_th_dat_pin(jsonb), public.cc_th_keo_ve(jsonb),
  public.cc_th_xoa(jsonb)
  to service_role;
