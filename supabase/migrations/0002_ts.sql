-- 0002: hàm thí sinh (gói O2). Chạy lại được nhiều lần. Cần 0001 trước.
-- Quy ước: tham số hàm phụ trợ xq.* có tiền tố p_, biến cục bộ hàm public.* có tiền tố v_ (tránh trùng tên cột).
-- Lỗi nghiệp vụ trả JSON {ma, loi, ...} (xq.loi), không ném ngoại lệ (O0 4.2); riêng ts_phim dùng sqlstate PT4xx.

-- ===== tiện ích =====
create or replace function xq.so(v jsonb) returns double precision
language sql immutable set search_path = '' as $$
  select case when jsonb_typeof(v) = 'number' then (v #>> '{}')::double precision end
$$;

-- Số nguyên trong [lo, hi], không thì null.
create or replace function xq.nguyen(v jsonb, lo bigint, hi bigint) returns bigint
language sql immutable set search_path = '' as $$
  select case when jsonb_typeof(v) = 'number' and (v #>> '{}') ~ '^-?[0-9]{1,15}$'
              then case when (v #>> '{}')::bigint between lo and hi then (v #>> '{}')::bigint end end
$$;

create or replace function xq.r3(x double precision) returns double precision
language sql immutable set search_path = '' as $$ select round(x::numeric, 3)::double precision $$;

-- Mã số n chữ số (ngẫu nhiên mật mã).
create or replace function xq.ma_so(p_n int) returns text
language sql volatile set search_path = '' as $$
  select lpad((((get_byte(b, 0)::bigint << 24) | (get_byte(b, 1) << 16) | (get_byte(b, 2) << 8) | get_byte(b, 3))
              % (10 ^ p_n)::bigint)::text, p_n, '0')
    from (select extensions.gen_random_bytes(4) b) x
$$;

create or replace function xq.dem_sai_con(p_khoa text) returns int
language sql stable set search_path = '' as $$
  select coalesce((select floor(cho_den - xq.gio())::int + 1 from xq.dem_sai where khoa = p_khoa and cho_den > xq.gio()), 0)
$$;

create or replace function xq.dem_sai_them(p_khoa text, p_nguong int, p_giay int) returns void
language plpgsql set search_path = '' as $$
declare s int;
begin
  select n + 1 into s from xq.dem_sai where khoa = p_khoa;
  s := coalesce(s, 1);
  insert into xq.dem_sai (khoa, n, cho_den)
  values (p_khoa, case when s >= p_nguong then 0 else s end, case when s >= p_nguong then xq.gio() + p_giay else 0 end)
  on conflict (khoa) do update set n = excluded.n, cho_den = excluded.cho_den;
end $$;

create or replace function xq.dem_sai_xoa(p_khoa text) returns void
language sql set search_path = '' as $$ delete from xq.dem_sai where khoa = p_khoa $$;

-- Máy thi vừa liên lạc; mất liên lạc quá 15 giây thì ghi khoảng mất (P6 B5).
create or replace function xq.bao_lien_lac(p_may text, p_hv text) returns void
language plpgsql set search_path = '' as $$
declare t double precision; g double precision := xq.gio();
begin
  select cuoi into t from xq.lien_lac where may = p_may;
  if t is not null and g - t > 15 then
    insert into xq.mat_lien_lac (ma_hv, tu, den) values (p_hv, t, g)
    on conflict (ma_hv) do update set tu = excluded.tu, den = excluded.den;
  end if;
  insert into xq.lien_lac (may, cuoi) values (p_may, g) on conflict (may) do update set cuoi = excluded.cuoi;
end $$;

-- Hạn của từng phần (0 lý thuyết, 1 câu tự đọc phim, 2 năm câu có phim).
create or replace function xq.han_p(b xq.bai, p_p int) returns double precision
language sql immutable set search_path = '' as $$
  select case p_p when 0 then b.han0 when 1 then b.han else coalesce(b.han2, b.han) end
$$;

-- Phần hiện tại tính từ giờ g: 0, 1, 2, "het"; null khi chưa Bắt đầu.
create or replace function xq.phan_hien(b xq.bai, g double precision) returns jsonb
language sql immutable set search_path = '' as $$
  select case when b.tt = 'da_vao' or b.han is null then null
              when b.han0 is not null and g < b.han0 then to_jsonb(0)
              when g < b.han then to_jsonb(1)
              when g < coalesce(b.han2, b.han) then to_jsonb(2)
              else '"het"'::jsonb end
$$;

-- Bài khớp token: token_ts có dòng, không ngắt, không bị từ chối, và bai.token = token.
create or replace function xq.bai_token(p_token text) returns xq.bai
language sql stable set search_path = '' as $$
  select b.* from xq.token_ts t join xq.bai b on b.ma_hv = t.ma_hv and b.token = t.token
   where t.token = p_token and t.ngat is null and not t.tu_choi limit 1
$$;

-- ===== xq.tick (ĐT3 3.4): bài mở lại, bài kéo dài của đợt đã khóa, quá han2 + AH thì khóa =====
create or replace function xq.tick() returns void
language plpgsql set search_path = '' as $$
declare r record; g double precision := xq.gio(); ah int := xq.an_han();
begin
  if not exists (select 1 from xq.bai b join xq.dot_tt t on t.so = b.dot
                  where b.tt = 'dang_lam' and t.tt = 'da_khoa' and (b.mo_lai is not null or b.keo_dai)
                    and g > coalesce(b.han2, b.han) + ah) then
    return;
  end if;
  perform xq.khoa_chung();
  for r in select b.ma_hv from xq.bai b join xq.dot_tt t on t.so = b.dot
            where b.tt = 'dang_lam' and t.tt = 'da_khoa' and (b.mo_lai is not null or b.keo_dai)
              and g > coalesce(b.han2, b.han) + ah order by b.ma_hv loop
    perform xq.ghi('khoa_bai', jsonb_build_object('ma_hv', r.ma_hv));
    update xq.bai set tt = 'da_khoa' where ma_hv = r.ma_hv;
  end loop;
end $$;

-- ===== kiểm bài làm =====
-- Danh sách (mảng) trong danh mục: là mảng, đủ ngắn, không trùng, mọi phần tử có trong danh mục (phần tử đầu mỗi dòng là mã).
create or replace function xq.kiem_dsach(p_ds jsonb, p_dm jsonb, p_toi_da int) returns boolean
language sql immutable set search_path = '' as $$
  select case when jsonb_typeof(p_ds) is distinct from 'array' then false
              when jsonb_array_length(p_ds) > p_toi_da then false
              else (select count(distinct e) = count(*) from jsonb_array_elements(p_ds) e)
               and not exists (select 1 from jsonb_array_elements(p_ds) e
                                where not exists (select 1 from jsonb_array_elements(p_dm) n where n -> 0 = e)) end
$$;

-- Bản SQL của cham.kiem_tra_loi (cham.py 244-307). Trả sach (bản làm sạch) hoặc loi (câu lỗi giống bản Python).
-- Khác bản Python một chỗ: jsonb không giữ thứ tự khóa, nên khi tầng a có nhiều ô sai thì báo ô đầu theo thứ tự chữ cái.
create or replace function xq.kiem_tra_loi(p_tl jsonb, p_ma_de text, out sach jsonb, out loi text)
language plpgsql stable set search_path = '' as $$
declare
  dk xq.de_cong_khai; ch jsonb; gh jsonb; a jsonb; b jsonb; c jsonb; d jsonb;
  ra_a jsonb := '{}'; ra_b jsonb := '[]'; ra_c jsonb := '{}';
  k text; v jsonb; p jsonb; opts jsonb; ds text; ct jsonb; vi jsonb; kl jsonb; x double precision; y double precision;
begin
  select * into dk from xq.de_cong_khai where ma_de = p_ma_de;
  if dk.ma_de is null then loi := 'Không có đề này'; return; end if;
  ch := dk.noi_dung -> 'chung'; gh := ch -> 'gioi_han';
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
    if not (x between 0 and dk.rong and y between 0 and dk.cao) then loi := 'Dấu nằm ngoài ảnh'; return; end if;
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

-- Bản SQL của phan2.kiem_tra_loi2: {id câu: id phương án}, đọc câu và phương án từ một dòng cau_dao của bộ.
create or replace function xq.kiem_tra_loi2(p_tl jsonb, p_ma_bo text, out sach jsonb, out loi text)
language plpgsql stable set search_path = '' as $$
declare bo jsonb; k text; v jsonb; ra jsonb := '{}'; opts jsonb;
begin
  if jsonb_typeof(p_tl) is distinct from 'object' then loi := 'bài làm phần 2 phải là một bảng {câu: phương án}'; return; end if;
  select noi_dung -> 'cau' into bo from xq.cau_dao where ma_bo = p_ma_bo limit 1;
  for k, v in select key, value from jsonb_each(p_tl) order by key loop
    opts := null;
    select c -> 'phuong_an' into opts from jsonb_array_elements(bo) c where c ->> 'id' = k;
    if opts is null then loi := format('câu ''%s'' không có trong bộ câu', k); return; end if;
    if v = 'null'::jsonb or v = '""'::jsonb then continue; end if;
    if jsonb_typeof(v) <> 'string' or not exists (select 1 from jsonb_array_elements(opts) o where o ->> 0 = v #>> '{}') then
      loi := format('phương án %s không có trong câu ''%s''',
                    case when jsonb_typeof(v) = 'string' then quote_literal(v #>> '{}') else v::text end, k);
      return;
    end if;
    ra := ra || jsonb_build_object(k, v);
  end loop;
  sach := ra;
end $$;

-- Bộ lý thuyết cùng dạng {câu: phương án}, dùng chung luật với phần 2.
create or replace function xq.kiem_tra_loi_lt(p_tl jsonb, p_ma_bo text, out sach jsonb, out loi text)
language sql stable set search_path = '' as $$
  select k.sach, k.loi from xq.kiem_tra_loi2(p_tl, p_ma_bo) k
$$;

-- ===== thao tác trạng thái dùng chung =====
-- Đổi token của bài; token cũ bị ngắt (khi ngat_den có giá trị) hay xóa.
create or replace function xq.doi_token(p_hv text, p_moi text, p_may text, p_ngat text) returns void
language plpgsql set search_path = '' as $$
declare cu text;
begin
  select token into cu from xq.bai where ma_hv = p_hv;
  if cu is not null and cu <> p_moi then
    if p_ngat is not null then update xq.token_ts set ngat = p_ngat where token = cu;
    else delete from xq.token_ts where token = cu; end if;
  end if;
  update xq.bai set token = p_moi where ma_hv = p_hv;
  insert into xq.token_ts (token, ma_hv, may, yc, ngat, tu_choi) values (p_moi, p_hv, p_may, null, null, false)
  on conflict (token) do update set ma_hv = excluded.ma_hv, may = excluded.may, yc = null, ngat = null, tu_choi = false;
end $$;

create or replace function xq.tao_bai(p_hv text, p_dot int, p_de text, p_may text, p_token text, p_han0 double precision,
                                       p_han double precision, p_han2 double precision, p_luc double precision) returns void
language plpgsql set search_path = '' as $$
begin
  insert into xq.bai (ma_hv, dot, de, may, token, tt, han0, han, han2, vao_luc)
  values (p_hv, p_dot, p_de, p_may, p_token, case when p_han is not null then 'dang_lam' else 'da_vao' end, p_han0, p_han, p_han2, p_luc);
  insert into xq.token_ts (token, ma_hv, may, yc, ngat, tu_choi) values (p_token, p_hv, p_may, null, null, false)
  on conflict (token) do update set ma_hv = excluded.ma_hv, may = excluded.may, yc = null, ngat = null, tu_choi = false;
end $$;

-- Yêu cầu vào mới (khac_nhom, vao_muon, doi_may); yêu cầu chờ cũ của mã bị hủy.
create or replace function xq.yc_moi(p_hv text, p_may text, p_dot int, p_de text, p_token text, p_loai text) returns jsonb
language plpgsql set search_path = '' as $$
declare k bigint; e jsonb;
begin
  select coalesce(max((s.e ->> 'id')::bigint), 0) + 1 into k from xq.su_kien s where s.loai = 'yc_moi';
  e := xq.ghi('yc_moi', jsonb_build_object('id', k, 'loai_yc', p_loai, 'ma_hv', p_hv, 'may', p_may, 'dot', p_dot, 'de', p_de, 'token', p_token));
  update xq.yeu_cau set tt = 'huy' where ma_hv = p_hv and tt = 'cho';
  insert into xq.yeu_cau (id, loai, ma_hv, may, dot, de, token, luc, tt)
  values (k, p_loai, p_hv, p_may, p_dot, p_de, p_token, (e ->> 'luc')::double precision, 'cho');
  insert into xq.token_ts (token, ma_hv, may, yc, ngat, tu_choi) values (p_token, p_hv, p_may, k, null, false)
  on conflict (token) do update set ma_hv = excluded.ma_hv, may = excluded.may, yc = excluded.yc, ngat = null, tu_choi = false;
  return jsonb_build_object('token', p_token, 'trang_thai', 'cho_duyet');
end $$;

-- Áp một bản lưu của phần p (0, 1, 2) vào bài; bản đến muộn không mới hơn thì hết cần duyệt (P6 A3).
create or replace function xq.ap_luu(p_hv text, p_p int, p_pb int, p_tl jsonb, p_luc_uoc double precision,
                                      p_cuoi boolean, p_luc double precision) returns void
language plpgsql set search_path = '' as $$
declare pre text := case p_p when 0 then 'p0_' when 2 then 'p2_' else '' end;
begin
  execute format('update xq.bai set %I = $1, %I = $2, %I = $3, %I = $4 where ma_hv = $5',
                 pre || 'pb', pre || 'tra_loi', pre || 'nhan_luc', pre || 'luc_uoc') using p_pb, p_tl, p_luc, p_luc_uoc, p_hv;
  if p_cuoi then execute format('update xq.bai set %I = true where ma_hv = $1', pre || 'nhan_cuoi') using p_hv; end if;
  update xq.den_muon set duyet = false where ma_hv = p_hv and phan = p_p and duyet is null and pb <= p_pb;
end $$;

-- ===== hàm thí sinh =====

-- 5.1 ts_vao({may, ma_hv, ma_vao}) -> {token, ho_ten, ma_hv}
create or replace function public.ts_vao(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; v_may text; v_hv text; v_vao text; ts xq.thi_sinh; b xq.bai; k int; st xq.dot_tt;
  v_che text; rieng boolean; tk text; cho int;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio();
  v_may := trim(coalesce(d ->> 'may', ''));
  v_hv := upper(trim(coalesce(d ->> 'ma_hv', '')));
  v_vao := trim(coalesce(d ->> 'ma_vao', ''));
  if not xq.may_hop_le(v_may) then return xq.loi(400, 'Số máy không hợp lệ'); end if;
  insert into xq.lien_lac (may, cuoi) values (v_may, g) on conflict (may) do update set cuoi = excluded.cuoi;
  cho := xq.dem_sai_con('vao:' || v_may);
  if cho > 0 then return xq.loi(429, format('Nhập sai mã vào đợt nhiều lần, chờ %s giây', cho)); end if;
  select * into ts from xq.thi_sinh where ma_hv = v_hv;
  if ts.ma_hv is null then return xq.loi(404, 'Không có mã này'); end if;
  select * into b from xq.bai where ma_hv = v_hv;
  k := xq.dot_hien();
  if k is not null then select * into st from xq.dot_tt where so = k; end if;
  rieng := b.ma_hv is not null and b.mo_lai is not null and not coalesce((b.mo_lai ->> 'vao')::boolean, false) and b.tt = 'dang_lam';
  if rieng and v_vao = (b.mo_lai ->> 'ma_vao') then
    v_che := 'mo_lai';
  elsif b.ma_hv is not null and b.tt = 'da_khoa' then
    return xq.loi(409, format('Mã này đã làm bài ở đợt %s', b.dot));
  elsif k is null then
    if rieng then
      perform xq.dem_sai_them('vao:' || v_may, 10, 30);
      return xq.loi(403, 'Mã vào riêng chưa đúng');
    end if;
    return xq.loi(423, 'Đợt chưa mở');
  elsif v_vao is distinct from st.ma_vao then
    perform xq.dem_sai_them('vao:' || v_may, 10, 30);
    return xq.loi(403, 'Mã vào đợt chưa đúng');
  elsif b.ma_hv is not null then
    if b.dot <> k then return xq.loi(403, 'Mã vào riêng chưa đúng'); end if;
    v_che := case when b.may = v_may then 'tiep' else 'doi_may' end;
  else
    v_che := 'moi';
  end if;
  perform xq.dem_sai_xoa('vao:' || v_may);
  if v_che <> 'tiep' and (xq.may_ban(v_may, v_hv)).ma_hv is not null then
    return xq.loi(409, format('Máy %s đang có người làm', v_may));
  end if;
  tk := xq.ma_ngau_nhien(9);
  delete from xq.token_tam where het <= g;
  insert into xq.token_tam (token, ma_hv, may, che_do, het, dot, truoc_bd)
  values (tk, v_hv, v_may, v_che, g + 120, k, k is not null and st.tt = 'mo_vao');
  return jsonb_build_object('token', tk, 'ho_ten', ts.ho_ten, 'ma_hv', v_hv);
end $$;

-- 5.2 ts_xac_nhan({token, dung}) -> {trang_thai: "huy"} | {token, trang_thai}
create or replace function public.ts_xac_nhan(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; t xq.token_tam; b xq.bai; tk text; k int; dt xq.dot; st xq.dot_tt; ts xq.thi_sinh; e jsonb;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio();
  delete from xq.token_tam where token = coalesce(d ->> 'token', '') returning * into t;
  if t.token is null or t.het < g then return xq.loi(401, 'Quá hạn xác nhận, nhập lại mã'); end if;
  if d -> 'dung' is distinct from 'true'::jsonb then return jsonb_build_object('trang_thai', 'huy'); end if;
  delete from xq.token_tam where ma_hv = t.ma_hv;   -- hủy mọi token tạm khác của cùng mã (P6 A1)
  tk := xq.ma_ngau_nhien(16);
  select * into b from xq.bai where ma_hv = t.ma_hv;
  if (xq.may_ban(t.may, t.ma_hv)).ma_hv is not null then return xq.loi(409, format('Máy %s đang có người làm', t.may)); end if;
  if t.che_do = 'mo_lai' then
    if not (b.ma_hv is not null and b.mo_lai is not null and not coalesce((b.mo_lai ->> 'vao')::boolean, false)) then
      return xq.loi(409, 'Bài này không còn mở lại');
    end if;
    e := xq.ghi('mo_lai_vao', jsonb_build_object('ma_hv', t.ma_hv, 'may', t.may, 'token', tk));
    update xq.bai set ls = ls || jsonb_build_array(jsonb_build_object('tu', coalesce(b.may, b.may_cu), 'den', t.may, 'pb', b.pb,
                                                                       'luc', e -> 'luc', 'ai', 'mo_lai')),
                      may = t.may, mo_lai = mo_lai || '{"vao": true}'::jsonb
     where ma_hv = t.ma_hv;
    perform xq.doi_token(t.ma_hv, tk, t.may, t.may);
    return jsonb_build_object('token', tk, 'trang_thai', 'dang_lam');
  end if;
  -- chế độ tính lại từ trạng thái bây giờ (P6 A1)
  if b.ma_hv is not null and b.tt = 'da_khoa' then return xq.loi(409, format('Mã này đã làm bài ở đợt %s', b.dot)); end if;
  if b.ma_hv is not null and b.tt in ('da_vao', 'dang_lam') and b.may = t.may then
    e := xq.ghi('ts_tiep', jsonb_build_object('ma_hv', t.ma_hv, 'may', t.may, 'token', tk));
    perform xq.doi_token(t.ma_hv, tk, t.may, null);
    return jsonb_build_object('token', tk, 'trang_thai', b.tt);
  end if;
  k := xq.dot_hien();
  if k is null or k is distinct from t.dot or (b.ma_hv is not null and b.dot <> k) then
    return xq.loi(423, 'Đợt đã đổi, nhập lại mã');
  end if;
  select * into dt from xq.dot where so = k;
  select * into st from xq.dot_tt where so = k;
  if b.ma_hv is not null then return xq.yc_moi(t.ma_hv, t.may, k, dt.de, tk, 'doi_may'); end if;
  select * into ts from xq.thi_sinh where ma_hv = t.ma_hv;
  if dt.nhom is not null and ts.nhom is distinct from dt.nhom then
    return xq.yc_moi(t.ma_hv, t.may, k, dt.de, tk, 'khac_nhom');
  end if;
  if st.tt = 'mo_vao' then
    e := xq.ghi('vao', jsonb_build_object('ma_hv', t.ma_hv, 'dot', k, 'de', dt.de, 'may', t.may, 'token', tk,
                                           'han0', null, 'han', null, 'han2', null));
    perform xq.tao_bai(t.ma_hv, k, dt.de, t.may, tk, null, null, null, (e ->> 'luc')::double precision);
    return jsonb_build_object('token', tk, 'trang_thai', 'da_vao');
  end if;
  if t.truoc_bd then
    e := xq.ghi('vao', jsonb_build_object('ma_hv', t.ma_hv, 'dot', k, 'de', dt.de, 'may', t.may, 'token', tk,
                                           'han0', st.han0, 'han', st.han, 'han2', st.han2));
    perform xq.tao_bai(t.ma_hv, k, dt.de, t.may, tk, st.han0, st.han, st.han2, (e ->> 'luc')::double precision);
    return jsonb_build_object('token', tk, 'trang_thai', 'dang_lam');
  end if;
  return xq.yc_moi(t.ma_hv, t.may, k, dt.de, tk, 'vao_muon');
end $$;

-- 5.3 ts_tt({token?, pb?, pb2?, pb0?})
create or replace function public.ts_tt(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; tk text; info xq.token_ts; b xq.bai; y xq.yeu_cau; r jsonb; k int; dt xq.dot; st xq.dot_tt;
  pb_may int; pb2_may int; pb0_may int; kp jsonb := '{}'; ep boolean; v_ma_buoi text;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio();
  select ma_buoi into v_ma_buoi from xq.buoi where id = 1;
  tk := coalesce(d ->> 'token', '');
  if tk = '' then
    k := xq.dot_hien();
    return jsonb_build_object('gio', g, 'ma_buoi', v_ma_buoi,
                              'dot', case when k is null then null
                                          else jsonb_build_object('so', k, 'trang_thai', (select tt from xq.dot_tt where so = k)) end);
  end if;
  select * into info from xq.token_ts where token = tk;
  if info.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if info.ngat is not null then
    return jsonb_build_object('gio', g, 'lenh', 'ngat', 'ghi_chu', format('Bài đã chuyển sang máy %s', info.ngat));
  end if;
  if info.tu_choi then
    return jsonb_build_object('gio', g, 'lenh', 'ngat', 'ghi_chu', 'Giám thị chưa đồng ý cho vào. Hỏi giám thị.');
  end if;
  perform xq.bao_lien_lac(info.may, info.ma_hv);
  select * into b from xq.bai where ma_hv = info.ma_hv;
  if info.yc is not null then select * into y from xq.yeu_cau where id = info.yc; end if;
  r := jsonb_build_object('gio', g, 'ma_buoi', v_ma_buoi, 'ma_hv', info.ma_hv, 'may', info.may,
                          'ho_ten', (select ho_ten from xq.thi_sinh where ma_hv = info.ma_hv));
  if y.id is not null and y.tt = 'cho' then
    return r || jsonb_build_object('dot', jsonb_build_object('so', y.dot, 'trang_thai', (select tt from xq.dot_tt where so = y.dot)),
                                   'bai', jsonb_build_object('trang_thai', 'cho_duyet'));
  end if;
  if y.id is not null and y.tt = 'huy' then
    return r || jsonb_build_object('lenh', 'ngat', 'ghi_chu', 'Yêu cầu vào này đã bị hủy (đợt đã khóa hoặc bạn đã yêu cầu ở máy khác)');
  end if;
  if b.ma_hv is null or b.token is distinct from tk then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  select * into dt from xq.dot where so = b.dot;
  select * into st from xq.dot_tt where so = b.dot;
  pb_may := case when (d ->> 'pb') ~ '^[0-9]{1,9}$' then (d ->> 'pb')::int else 0 end;
  pb2_may := case when (d ->> 'pb2') ~ '^[0-9]{1,9}$' then (d ->> 'pb2')::int else 0 end;
  pb0_may := case when (d ->> 'pb0') ~ '^[0-9]{1,9}$' then (d ->> 'pb0')::int else 0 end;
  r := r || jsonb_build_object('dot', jsonb_build_object('so', b.dot, 'trang_thai', st.tt),
    'bai', jsonb_build_object('trang_thai', b.tt, 'han', b.han, 'han2', b.han2, 'han0', b.han0, 'phan', xq.phan_hien(b, g),
      'pb_nhan', b.pb, 'nhan_luc', b.nhan_luc,
      'den_muon', exists (select 1 from xq.den_muon where ma_hv = b.ma_hv and phan = 1 and duyet is null),
      'pb2_nhan', b.p2_pb, 'nhan2_luc', b.p2_nhan_luc,
      'den_muon2', exists (select 1 from xq.den_muon where ma_hv = b.ma_hv and phan = 2 and duyet is null),
      'pb0_nhan', b.p0_pb, 'nhan0_luc', b.p0_nhan_luc,
      'den_muon0', exists (select 1 from xq.den_muon where ma_hv = b.ma_hv and phan = 0 and duyet is null),
      'san_sang', b.san_sang_luc is not null, 'co_phan_2', dt.cau is not null,
      'co_lt', case when b.tt = 'da_vao' then coalesce(st.lt_bat, false) else b.han0 is not null end));
  if b.tt in ('dang_lam', 'da_khoa') then
    if b.pb > pb_may then kp := kp || jsonb_build_object('pb', b.pb, 'tra_loi', b.tra_loi); end if;
    if b.p2_pb > pb2_may then kp := kp || jsonb_build_object('p2', jsonb_build_object('pb', b.p2_pb, 'tra_loi', b.p2_tra_loi)); end if;
    if b.p0_pb > pb0_may then kp := kp || jsonb_build_object('lt', jsonb_build_object('pb', b.p0_pb, 'tra_loi', b.p0_tra_loi)); end if;
    if kp <> '{}'::jsonb then r := r || jsonb_build_object('khoi_phuc', kp); end if;
  end if;
  if b.tt = 'da_khoa' then
    ep := exists (select 1 from xq.xu_ly_tam x where x.may = b.may and x.luc >= coalesce(st.khoa_luc, 0));
    if (b.pb >= pb_may and b.p2_pb >= pb2_may and b.p0_pb >= pb0_may) or ep then
      r := r || jsonb_build_object('lenh', 'xoa_tam', 'ep', ep);
    end if;
  end if;
  return r;
end $$;

-- 5.4 ts_goi({token}) -> {de, de2, lt, phim}
create or replace function public.ts_goi(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision := xq.gio(); ah int := xq.an_han(); b xq.bai; dt xq.dot; st xq.dot_tt;
  v_de jsonb; v_de2 jsonb; v_lt jsonb; v_phim jsonb; lt_on boolean;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  b := xq.bai_token(coalesce(d ->> 'token', ''));
  if b.ma_hv is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if b.tt not in ('da_vao', 'dang_lam') or (b.han is not null and g > coalesce(b.han2, b.han) + ah) then
    return xq.loi(423, 'Chưa có phim');
  end if;
  select * into dt from xq.dot where so = b.dot;
  select * into st from xq.dot_tt where so = b.dot;
  if b.han is null or g <= b.han + ah then
    select noi_dung into v_de from xq.de_cong_khai where ma_de = b.de;
  end if;
  if dt.cau is not null then
    select noi_dung into v_de2 from xq.cau_dao where ma_hv = b.ma_hv and ma_bo = dt.cau;
  end if;
  lt_on := case when b.tt = 'da_vao' then coalesce(st.lt_bat, false) else b.han0 is not null end;
  if lt_on and dt.lt is not null and (b.han0 is null or g <= b.han0 + ah) then
    select noi_dung into v_lt from xq.cau_dao where ma_hv = b.ma_hv and ma_bo = dt.lt;
  end if;
  v_phim := case when b.han is null or g <= b.han + ah then '[""]'::jsonb else '[]'::jsonb end
            || coalesce((select jsonb_agg(c -> 'id' order by n) from jsonb_array_elements(v_de2 -> 'cau') with ordinality as t(c, n)
                          where exists (select 1 from xq.cau_phim cp where cp.ma_bo = dt.cau and cp.cau = c ->> 'id')), '[]'::jsonb);
  return jsonb_build_object('de', v_de, 'de2', v_de2, 'lt', v_lt, 'phim', v_phim);
end $$;

-- 5.4 ts_phim(token, cau) -> byte ảnh; lỗi dùng sqlstate PT401, PT404, PT423 (PostgREST đổi thành mã HTTP)
create or replace function public.ts_phim(token text, cau text default '') returns public."application/octet-stream"
language plpgsql security definer set search_path = '' as $$
declare
  g double precision := xq.gio(); ah int := xq.an_han(); b xq.bai; dt xq.dot; v_ten text; v_du bytea;
begin
  b := xq.bai_token(coalesce(token, ''));
  if b.ma_hv is null then raise sqlstate 'PT401' using message = 'Phiên không còn, nhập lại mã'; end if;
  if b.tt not in ('da_vao', 'dang_lam') or (b.han is not null and g > coalesce(b.han2, b.han) + ah) then
    raise sqlstate 'PT423' using message = 'Chưa có phim';
  end if;
  select * into dt from xq.dot where so = b.dot;
  if coalesce(cau, '') = '' then
    if b.han is not null and g > b.han + ah then raise sqlstate 'PT423' using message = 'Chưa có phim'; end if;
    select phim into v_ten from xq.de_cong_khai where ma_de = b.de;
  else
    if cau !~ '^[a-z0-9_]{1,12}$' then raise sqlstate 'PT404' using message = 'Không có phim này'; end if;
    select cp.phim into v_ten from xq.cau_phim cp where cp.ma_bo = dt.cau and cp.cau = ts_phim.cau;
  end if;
  select p.du_lieu into v_du from xq.phim p where p.ten = v_ten;
  if v_du is null then raise sqlstate 'PT404' using message = 'Không có phim này'; end if;
  return v_du;
end $$;

-- 5.5 ts_san_sang({token, so_phim}) -> {ok}
create or replace function public.ts_san_sang(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare b xq.bai;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  b := xq.bai_token(coalesce(d ->> 'token', ''));
  if b.ma_hv is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if b.tt not in ('da_vao', 'dang_lam') then return xq.loi(423, 'Chưa có phim'); end if;
  update xq.bai set san_sang_luc = xq.gio() where ma_hv = b.ma_hv;
  return '{"ok": true}'::jsonb;
end $$;

-- 5.6 ts_luu({token, phan, pb, tra_loi, luc_uoc, cuoi}) -> {pb_nhan, nhan_luc}
create or replace function public.ts_luu(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; ah int; info xq.token_ts; b xq.bai; dt xq.dot; p int; v_pb int; v_tl jsonb; v_loi text;
  v_luc_uoc double precision; v_cuoi boolean; han_p double precision; j jsonb; pre text; pb_p int; nl_p double precision;
  nc_p boolean; ev text; ev_dm text; e jsonb;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio(); ah := xq.an_han();
  select * into info from xq.token_ts where token = coalesce(d ->> 'token', '');
  if info.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if info.ngat is not null then return xq.loi(410, format('Bài đã chuyển sang máy %s', info.ngat)); end if;
  if info.tu_choi or (info.yc is not null and exists (select 1 from xq.yeu_cau where id = info.yc and tt = 'cho')) then
    return xq.loi(409, 'Chờ giám thị duyệt');
  end if;
  select * into b from xq.bai where ma_hv = info.ma_hv;
  if b.ma_hv is null or b.token is distinct from info.token then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  perform xq.bao_lien_lac(info.may, info.ma_hv);
  p := case when d ->> 'phan' is null or d -> 'phan' = 'null'::jsonb then 1 else xq.nguyen(d -> 'phan', 0, 2) end;
  if p is null then return xq.loi(400, 'Phần không hợp lệ'); end if;
  v_pb := xq.nguyen(d -> 'pb', 1, 100000);
  if v_pb is null then return xq.loi(400, 'Số bản không hợp lệ'); end if;
  if b.tt = 'da_vao' then return xq.loi(423, 'Chưa bắt đầu'); end if;
  select * into dt from xq.dot where so = b.dot;
  if p = 0 and b.han0 is null then return xq.loi(400, 'Đợt này không có phần lý thuyết'); end if;
  if p = 2 and dt.cau is null then return xq.loi(400, 'Đợt này không có phần 2'); end if;
  if p = 2 and g < b.han - 5 then return xq.loi(423, 'Phần 2 chưa mở'); end if;
  if p = 1 and b.han0 is not null and g < b.han0 - 5 then return xq.loi(423, 'Phần đọc phim chưa mở'); end if;
  if p = 1 then select k.sach, k.loi into v_tl, v_loi from xq.kiem_tra_loi(d -> 'tra_loi', b.de) k;
  elsif p = 2 then select k.sach, k.loi into v_tl, v_loi from xq.kiem_tra_loi2(d -> 'tra_loi', dt.cau) k;
  else select k.sach, k.loi into v_tl, v_loi from xq.kiem_tra_loi_lt(d -> 'tra_loi', dt.lt) k; end if;
  if v_loi is not null then return xq.loi(400, v_loi); end if;
  v_luc_uoc := xq.so(d -> 'luc_uoc');
  v_cuoi := d -> 'cuoi' = 'true'::jsonb;
  j := to_jsonb(b);
  pre := case p when 0 then 'p0_' when 2 then 'p2_' else '' end;
  pb_p := (j ->> (pre || 'pb'))::int; nl_p := (j ->> (pre || 'nhan_luc'))::double precision;
  nc_p := (j ->> (pre || 'nhan_cuoi'))::boolean;
  han_p := coalesce(xq.han_p(b, p), 0);
  ev := case p when 0 then 'luu_lt' when 2 then 'luu2' else 'luu' end;
  ev_dm := case p when 0 then 'den_muon_lt' when 2 then 'den_muon2' else 'den_muon' end;
  if b.tt = 'da_khoa' or g > han_p + ah then
    if v_pb <= pb_p then return jsonb_build_object('pb_nhan', pb_p, 'nhan_luc', nl_p); end if;
    if not exists (select 1 from xq.den_muon where ma_hv = b.ma_hv and phan = p and pb = v_pb) then
      e := xq.ghi(ev_dm, jsonb_build_object('ma_hv', b.ma_hv, 'pb', v_pb, 'tra_loi', v_tl, 'luc_uoc', v_luc_uoc,
                                            'mat_tu', (select tu from xq.mat_lien_lac where ma_hv = b.ma_hv)));
      insert into xq.den_muon (ma_hv, phan, pb, tra_loi, luc, luc_uoc, mat_tu)
      values (b.ma_hv, p, v_pb, v_tl, (e ->> 'luc')::double precision, v_luc_uoc, (select tu from xq.mat_lien_lac where ma_hv = b.ma_hv));
    end if;
    return xq.loi(409, 'Bài đã gửi sau giờ, chờ Ban tổ chức duyệt', '{"den_muon": true}'::jsonb);
  end if;
  if v_pb > pb_p then
    e := xq.ghi(ev, jsonb_build_object('ma_hv', b.ma_hv, 'pb', v_pb, 'tra_loi', v_tl, 'luc_uoc', v_luc_uoc, 'cuoi', v_cuoi));
    perform xq.ap_luu(b.ma_hv, p, v_pb, v_tl, v_luc_uoc, v_cuoi, (e ->> 'luc')::double precision);
  elsif v_cuoi and v_pb = pb_p and not coalesce(nc_p, false) then
    e := xq.ghi(ev, jsonb_build_object('ma_hv', b.ma_hv, 'pb', v_pb, 'tra_loi', j -> (pre || 'tra_loi'),
                                       'luc_uoc', (j ->> (pre || 'luc_uoc'))::double precision, 'cuoi', true));
    perform xq.ap_luu(b.ma_hv, p, v_pb, j -> (pre || 'tra_loi'), (j ->> (pre || 'luc_uoc'))::double precision, true, (e ->> 'luc')::double precision);
  end if;
  j := to_jsonb((select x from xq.bai x where x.ma_hv = b.ma_hv));
  return jsonb_build_object('pb_nhan', (j ->> (pre || 'pb'))::int, 'nhan_luc', (j ->> (pre || 'nhan_luc'))::double precision);
end $$;

-- 5.7 ts_su_kien({token, loai, ly_do, tong_giay_may}) -> {}
create or replace function public.ts_su_kien(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; info xq.token_ts; b xq.bai; v_loai text; v_ly text; v_tong double precision; e jsonb;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio();
  select * into info from xq.token_ts where token = coalesce(d ->> 'token', '');
  if info.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  v_loai := d ->> 'loai';
  if v_loai is null or v_loai not in ('roi', 'quay_lai') then return xq.loi(400, 'Loại sự kiện không hợp lệ'); end if;
  v_ly := case when d ->> 'ly_do' in ('an_trang', 'mat_focus', 'thoat_toan_man_hinh') then d ->> 'ly_do' end;
  v_tong := xq.so(d -> 'tong_giay_may');
  select * into b from xq.bai where ma_hv = info.ma_hv;
  if info.ngat is not null or info.tu_choi or b.ma_hv is null or b.token is distinct from info.token or b.tt <> 'dang_lam' then
    return '{}'::jsonb;   -- chỉ tính khi bài đang làm
  end if;
  e := xq.ghi('roi_man_hinh', jsonb_build_object('ma_hv', b.ma_hv, 'kieu', v_loai, 'ly_do', v_ly, 'tong_giay_may', v_tong,
                                                  'phan', xq.phan_hien(b, g)));
  if v_loai = 'roi' then
    update xq.bai set roi_lan = roi_lan + 1,
                      roi_ly_do = case when roi_tu is null then v_ly else roi_ly_do end,
                      roi_tu = coalesce(roi_tu, g)
     where ma_hv = b.ma_hv;
  else
    update xq.bai set roi_giay = roi_giay + case when roi_tu is not null then greatest(g - roi_tu, 0) else 0 end, roi_tu = null
     where ma_hv = b.ma_hv;
  end if;
  if v_tong is not null then update xq.bai set roi_giay = greatest(roi_giay, v_tong) where ma_hv = b.ma_hv; end if;
  return '{}'::jsonb;
end $$;

-- ===== quyền (O0 3.3): đúng danh sách hàm thí sinh cho khóa công khai =====
revoke execute on all functions in schema xq from public, anon, authenticated;
revoke execute on function public.ts_vao(jsonb), public.ts_xac_nhan(jsonb), public.ts_tt(jsonb), public.ts_goi(jsonb),
  public.ts_phim(text, text), public.ts_san_sang(jsonb), public.ts_luu(jsonb), public.ts_su_kien(jsonb)
  from public, anon, authenticated;
grant execute on function public.ts_vao(jsonb), public.ts_xac_nhan(jsonb), public.ts_tt(jsonb), public.ts_goi(jsonb),
  public.ts_phim(text, text), public.ts_san_sang(jsonb), public.ts_luu(jsonb), public.ts_su_kien(jsonb)
  to anon;
