-- 0007: chặn hai thiết bị cùng làm một bài (buổi thử 06/12). Chạy sau 0006; chạy lại được nhiều lần.
-- Trình duyệt gửi thêm thiet_bi (16 ký tự hex) trong ts_vao, ts_xac_nhan. Cùng mã, cùng máy nhưng thiết bị khác
-- bài đang giữ thì tạo yêu cầu doi_may chờ giám thị duyệt (thay vì ts_tiep). Thiếu thiet_bi hoặc bài cũ (null): như trước.
-- Thân hàm chép từ 0002 (ts_vao, ts_xac_nhan, các hàm phụ) và 0006 (ts_tt), sửa tối thiểu.

alter table xq.bai add column if not exists thiet_bi text;
alter table xq.token_tam add column if not exists thiet_bi text;
alter table xq.yeu_cau add column if not exists thiet_bi text;

-- đổi chữ ký (thêm tham số cuối): bỏ bản cũ để khỏi trùng tên
drop function if exists xq.doi_token(text, text, text, text);
drop function if exists xq.tao_bai(text, int, text, text, text, double precision, double precision, double precision, double precision);
drop function if exists xq.yc_moi(text, text, int, text, text, text);

-- p_tb null: lấy thiết bị từ yêu cầu mang token này (đường giám thị duyệt, gt_lenh không đổi); không có thì giữ nguyên.
create or replace function xq.doi_token(p_hv text, p_moi text, p_may text, p_ngat text, p_tb text default null) returns void
language plpgsql set search_path = '' as $$
declare cu text; tb text;
begin
  select token into cu from xq.bai where ma_hv = p_hv;
  if cu is not null and cu <> p_moi then
    if p_ngat is not null then update xq.token_ts set ngat = p_ngat where token = cu;
    else delete from xq.token_ts where token = cu; end if;
  end if;
  tb := coalesce(p_tb, (select y.thiet_bi from xq.yeu_cau y where y.token = p_moi order by y.id desc limit 1));
  update xq.bai set token = p_moi, thiet_bi = coalesce(tb, thiet_bi) where ma_hv = p_hv;
  insert into xq.token_ts (token, ma_hv, may, yc, ngat, tu_choi) values (p_moi, p_hv, p_may, null, null, false)
  on conflict (token) do update set ma_hv = excluded.ma_hv, may = excluded.may, yc = null, ngat = null, tu_choi = false;
end $$;

-- Bài tạo từ tệp (ql_lenh) không truyền p_tb và không có yêu cầu: thiet_bi để null.
create or replace function xq.tao_bai(p_hv text, p_dot int, p_de text, p_may text, p_token text, p_han0 double precision,
                                       p_han double precision, p_han2 double precision, p_luc double precision,
                                       p_tb text default null) returns void
language plpgsql set search_path = '' as $$
begin
  insert into xq.bai (ma_hv, dot, de, may, token, tt, han0, han, han2, vao_luc, thiet_bi)
  values (p_hv, p_dot, p_de, p_may, p_token, case when p_han is not null then 'dang_lam' else 'da_vao' end, p_han0, p_han, p_han2, p_luc,
          coalesce(p_tb, (select y.thiet_bi from xq.yeu_cau y where y.token = p_token order by y.id desc limit 1)));
  insert into xq.token_ts (token, ma_hv, may, yc, ngat, tu_choi) values (p_token, p_hv, p_may, null, null, false)
  on conflict (token) do update set ma_hv = excluded.ma_hv, may = excluded.may, yc = null, ngat = null, tu_choi = false;
end $$;

create or replace function xq.yc_moi(p_hv text, p_may text, p_dot int, p_de text, p_token text, p_loai text, p_tb text default null) returns jsonb
language plpgsql set search_path = '' as $$
declare k bigint; e jsonb;
begin
  select coalesce(max((s.e ->> 'id')::bigint), 0) + 1 into k from xq.su_kien s where s.loai = 'yc_moi';
  e := xq.ghi('yc_moi', jsonb_build_object('id', k, 'loai_yc', p_loai, 'ma_hv', p_hv, 'may', p_may, 'dot', p_dot, 'de', p_de, 'token', p_token,
                                           'thiet_bi', p_tb));
  update xq.yeu_cau set tt = 'huy' where ma_hv = p_hv and tt = 'cho';
  insert into xq.yeu_cau (id, loai, ma_hv, may, dot, de, token, luc, tt, thiet_bi)
  values (k, p_loai, p_hv, p_may, p_dot, p_de, p_token, (e ->> 'luc')::double precision, 'cho', p_tb);
  insert into xq.token_ts (token, ma_hv, may, yc, ngat, tu_choi) values (p_token, p_hv, p_may, k, null, false)
  on conflict (token) do update set ma_hv = excluded.ma_hv, may = excluded.may, yc = excluded.yc, ngat = null, tu_choi = false;
  return jsonb_build_object('token', p_token, 'trang_thai', 'cho_duyet');
end $$;

create or replace function public.ts_vao(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; v_may text; v_hv text; v_vao text; ts xq.thi_sinh; b xq.bai; k int; st xq.dot_tt;
  v_che text; rieng boolean; tk text; cho int; v_tb text;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio();
  v_may := trim(coalesce(d ->> 'may', ''));
  v_hv := upper(trim(coalesce(d ->> 'ma_hv', '')));
  v_vao := trim(coalesce(d ->> 'ma_vao', ''));
  v_tb := case when (d ->> 'thiet_bi') ~ '^[0-9a-f]{16}$' then d ->> 'thiet_bi' else null end;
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
  insert into xq.token_tam (token, ma_hv, may, che_do, het, dot, truoc_bd, thiet_bi)
  values (tk, v_hv, v_may, v_che, g + 120, k, k is not null and st.tt = 'mo_vao', v_tb);
  return jsonb_build_object('token', tk, 'ho_ten', ts.ho_ten, 'ma_hv', v_hv);
end $$;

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
    e := xq.ghi('mo_lai_vao', jsonb_build_object('ma_hv', t.ma_hv, 'may', t.may, 'token', tk, 'thiet_bi', t.thiet_bi));
    update xq.bai set ls = ls || jsonb_build_array(jsonb_build_object('tu', coalesce(b.may, b.may_cu), 'den', t.may, 'pb', b.pb,
                                                                       'luc', e -> 'luc', 'ai', 'mo_lai')),
                      may = t.may, mo_lai = mo_lai || '{"vao": true}'::jsonb
     where ma_hv = t.ma_hv;
    perform xq.doi_token(t.ma_hv, tk, t.may, t.may, t.thiet_bi);
    return jsonb_build_object('token', tk, 'trang_thai', 'dang_lam');
  end if;
  -- chế độ tính lại từ trạng thái bây giờ (P6 A1)
  if b.ma_hv is not null and b.tt = 'da_khoa' then return xq.loi(409, format('Mã này đã làm bài ở đợt %s', b.dot)); end if;
  if b.ma_hv is not null and b.tt in ('da_vao', 'dang_lam') and b.may = t.may then
    -- cùng mã, cùng máy nhưng thiết bị khác bài đang giữ: không tự chiếm, chờ giám thị duyệt như đổi máy
    if b.thiet_bi is not null and t.thiet_bi is not null and b.thiet_bi <> t.thiet_bi then
      return xq.yc_moi(t.ma_hv, t.may, b.dot, b.de, tk, 'doi_may', t.thiet_bi);
    end if;
    e := xq.ghi('ts_tiep', jsonb_build_object('ma_hv', t.ma_hv, 'may', t.may, 'token', tk, 'thiet_bi', t.thiet_bi));
    perform xq.doi_token(t.ma_hv, tk, t.may, null, t.thiet_bi);
    return jsonb_build_object('token', tk, 'trang_thai', b.tt);
  end if;
  k := xq.dot_hien();
  if k is null or k is distinct from t.dot or (b.ma_hv is not null and b.dot <> k) then
    return xq.loi(423, 'Đợt đã đổi, nhập lại mã');
  end if;
  select * into dt from xq.dot where so = k;
  select * into st from xq.dot_tt where so = k;
  if b.ma_hv is not null then return xq.yc_moi(t.ma_hv, t.may, k, dt.de, tk, 'doi_may', t.thiet_bi); end if;
  select * into ts from xq.thi_sinh where ma_hv = t.ma_hv;
  if dt.nhom is not null and ts.nhom is distinct from dt.nhom then
    return xq.yc_moi(t.ma_hv, t.may, k, dt.de, tk, 'khac_nhom', t.thiet_bi);
  end if;
  if st.tt = 'mo_vao' then
    e := xq.ghi('vao', jsonb_build_object('ma_hv', t.ma_hv, 'dot', k, 'de', dt.de, 'may', t.may, 'token', tk,
                                           'han0', null, 'han', null, 'han2', null, 'thiet_bi', t.thiet_bi));
    perform xq.tao_bai(t.ma_hv, k, dt.de, t.may, tk, null, null, null, (e ->> 'luc')::double precision, t.thiet_bi);
    return jsonb_build_object('token', tk, 'trang_thai', 'da_vao');
  end if;
  if t.truoc_bd then
    e := xq.ghi('vao', jsonb_build_object('ma_hv', t.ma_hv, 'dot', k, 'de', dt.de, 'may', t.may, 'token', tk,
                                           'han0', st.han0, 'han', st.han, 'han2', st.han2, 'thiet_bi', t.thiet_bi));
    perform xq.tao_bai(t.ma_hv, k, dt.de, t.may, tk, st.han0, st.han, st.han2, (e ->> 'luc')::double precision, t.thiet_bi);
    return jsonb_build_object('token', tk, 'trang_thai', 'dang_lam');
  end if;
  return xq.yc_moi(t.ma_hv, t.may, k, dt.de, tk, 'vao_muon', t.thiet_bi);
end $$;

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
                                          else jsonb_build_object('so', k, 'trang_thai', (select tt from xq.dot_tt where so = k)) end,
                              -- trang chọn máy: mọi số máy hợp lệ và máy đang có người (chỉ số máy, không lộ gì khác)
                              'may_thi', (select coalesce(may_thi, 0) from xq.buoi where id = 1),
                              'may_du_phong', (select coalesce(to_jsonb(may_du_phong), '[]'::jsonb) from xq.buoi where id = 1),
                              'may_dang_dung', (select coalesce(jsonb_agg(distinct m order by m), '[]'::jsonb) from (
                                  select may as m from xq.bai where tt in ('da_vao', 'dang_lam') and may is not null
                                  union select may from xq.token_tam where het > g
                                  union select may from xq.yeu_cau where tt = 'cho') x));
  end if;
  select * into info from xq.token_ts where token = tk;
  if info.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if info.ngat is not null then
    return jsonb_build_object('gio', g, 'lenh', 'ngat', 'ghi_chu',
                              case when info.ngat = info.may then 'Bài đã chuyển sang thiết bị khác'
                                   else format('Bài đã chuyển sang máy %s', info.ngat) end);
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
      'co_lt', case when b.tt = 'da_vao' then coalesce(st.lt_bat, false) else b.han0 is not null end,
      'thu_tu', xq.thu_tu(case when b.tt = 'da_vao' then coalesce(st.lt_bat, false) else b.han0 is not null end, dt.cau is not null)));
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

-- ===== quyền (O0 3.3) =====
revoke execute on all functions in schema xq from public, anon, authenticated;
revoke execute on function public.ts_vao(jsonb), public.ts_xac_nhan(jsonb), public.ts_tt(jsonb) from public, anon, authenticated;
grant execute on function public.ts_vao(jsonb), public.ts_xac_nhan(jsonb), public.ts_tt(jsonb) to anon;
