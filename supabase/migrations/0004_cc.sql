-- 0004: hàm công cụ laptop (gói O3), CHỈ khóa bí mật (service_role). Chạy lại được nhiều lần. Cần 0001–0003 trước.

-- cc_nap({chi_doc?, buoi, dot[], de_cong_khai[], thi_sinh[], cau_dao[], cau_phim[]}) (O0 9.4, định dạng đã chốt cho gói laptop)
create or replace function public.cc_nap(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  bu jsonb := d -> 'buoi'; r record; v_mat text; v_cu text; n_ts int; n_cd int; n_cp int; n_de int; n_dot int;
begin
  if coalesce(d ->> 'chi_doc', 'false') = 'true' then
    return jsonb_build_object(
      'dot_tt', coalesce((select jsonb_agg(jsonb_build_object('so', t.so, 'tt', t.tt, 'lt_bat', t.lt_bat) order by t.so) from xq.dot_tt t), '[]'::jsonb),
      'ma_co_bai', coalesce((select jsonb_agg(b.ma_hv order by b.ma_hv) from xq.bai b), '[]'::jsonb),
      'phim', coalesce((select jsonb_agg(jsonb_build_object('ten', p.ten, 'sha', p.sha) order by p.ten) from xq.phim p), '[]'::jsonb));
  end if;
  if jsonb_typeof(bu) is distinct from 'object' or jsonb_typeof(d -> 'dot') is distinct from 'array'
     or jsonb_typeof(d -> 'de_cong_khai') is distinct from 'array' or jsonb_typeof(d -> 'thi_sinh') is distinct from 'array'
     or jsonb_typeof(d -> 'cau_dao') is distinct from 'array' or jsonb_typeof(d -> 'cau_phim') is distinct from 'array' then
    return xq.loi(400, 'Thiếu khối buoi, dot, de_cong_khai, thi_sinh, cau_dao hoặc cau_phim');
  end if;
  perform xq.khoa_chung();
  -- 1. đợt đã mở hay đã chạy: không được đổi de, cau, lt, cũng không được mất
  for r in select t.so, dd.de, dd.cau, dd.lt from xq.dot_tt t join xq.dot dd on dd.so = t.so where t.tt <> 'chua_mo' order by t.so loop
    if not exists (select 1 from jsonb_to_recordset(d -> 'dot') as x(so int, de text, cau text, lt text)
                    where x.so = r.so and x.de is not distinct from r.de and x.cau is not distinct from r.cau and x.lt is not distinct from r.lt) then
      return xq.loi(409, format('Đợt %s đã mở hoặc đã chạy: không đổi hay bỏ đề, bộ câu, bộ lý thuyết của đợt', r.so));
    end if;
  end loop;
  -- 2. mã đã có bài không được mất; đợt của bài phải còn
  select string_agg(b.ma_hv, ', ' order by b.ma_hv) into v_mat from xq.bai b
   where not exists (select 1 from jsonb_to_recordset(d -> 'thi_sinh') as x(ma_hv text) where x.ma_hv = b.ma_hv);
  if v_mat is not null then return xq.loi(409, 'Bản mới làm mất mã đã có bài: ' || v_mat); end if;
  if exists (select 1 from xq.bai b where not exists (select 1 from jsonb_to_recordset(d -> 'dot') as x(so int) where x.so = b.dot)) then
    return xq.loi(409, 'Bản mới bỏ đợt của bài đã có');
  end if;
  select ma_buoi into v_cu from xq.buoi where id = 1;
  if v_cu is not null and v_cu <> (bu ->> 'ma_buoi') and (exists (select 1 from xq.su_kien) or exists (select 1 from xq.bai)) then
    return xq.loi(409, 'Đổi mã buổi khi còn dữ liệu: dùng cc_lam_moi trước');
  end if;
  -- 3. thay toàn bộ cấu hình trong một giao dịch
  insert into xq.buoi (id, ma_buoi, ngay, giay_lam, giay_phan_2, an_han_giay, may_thi, may_du_phong, nguong_roi_giay,
                       loi_chung, canh_bao, nap_luc, giay_lt, diem_lt)
  values (1, bu ->> 'ma_buoi', bu ->> 'ngay', (bu ->> 'giay_lam')::int, coalesce((bu ->> 'giay_phan_2')::int, 0),
          coalesce((bu ->> 'an_han_giay')::int, 30), coalesce((bu ->> 'may_thi')::int, 25),
          coalesce(array(select jsonb_array_elements_text(bu -> 'may_du_phong')), '{}'::text[]),
          coalesce((bu ->> 'nguong_roi_giay')::int, 30), coalesce(bu -> 'loi_chung', '[]'::jsonb),
          coalesce(bu -> 'canh_bao', '[]'::jsonb), xq.gio(), (bu ->> 'giay_lt')::int, bu -> 'diem_lt')
  on conflict (id) do update set ma_buoi = excluded.ma_buoi, ngay = excluded.ngay, giay_lam = excluded.giay_lam,
    giay_phan_2 = excluded.giay_phan_2, an_han_giay = excluded.an_han_giay, may_thi = excluded.may_thi,
    may_du_phong = excluded.may_du_phong, nguong_roi_giay = excluded.nguong_roi_giay, loi_chung = excluded.loi_chung,
    canh_bao = excluded.canh_bao, nap_luc = excluded.nap_luc, giay_lt = excluded.giay_lt, diem_lt = excluded.diem_lt;
  delete from xq.dot where so not in (select x.so from jsonb_to_recordset(d -> 'dot') as x(so int));
  insert into xq.dot (so, ten, nhom, de, cau, gio, loi, sha_de, sha_khoa, sha_cau, sha_khoa_cau, lt, sha_lt, sha_khoa_lt)
  select x.so, x.ten, x.nhom, x.de, x.cau, x.gio, coalesce(x.loi, '[]'::jsonb), x.sha_de, x.sha_khoa, x.sha_cau, x.sha_khoa_cau,
         x.lt, x.sha_lt, x.sha_khoa_lt
    from jsonb_to_recordset(d -> 'dot') as x(so int, ten text, nhom text, de text, cau text, gio text, loi jsonb, sha_de text,
                                              sha_khoa text, sha_cau text, sha_khoa_cau text, lt text, sha_lt text, sha_khoa_lt text)
  on conflict (so) do update set ten = excluded.ten, nhom = excluded.nhom, de = excluded.de, cau = excluded.cau, gio = excluded.gio,
    loi = excluded.loi, sha_de = excluded.sha_de, sha_khoa = excluded.sha_khoa, sha_cau = excluded.sha_cau,
    sha_khoa_cau = excluded.sha_khoa_cau, lt = excluded.lt, sha_lt = excluded.sha_lt, sha_khoa_lt = excluded.sha_khoa_lt;
  insert into xq.dot_tt (so) select so from xq.dot on conflict (so) do nothing;
  update xq.dot_tt t set lt_bat = false where t.lt_bat and exists (select 1 from xq.dot dd where dd.so = t.so and dd.lt is null);
  delete from xq.de_cong_khai where true;
  insert into xq.de_cong_khai (ma_de, noi_dung, phim, rong, cao, sha)
  select x.ma_de, x.noi_dung, x.phim, x.rong, x.cao, x.sha
    from jsonb_to_recordset(d -> 'de_cong_khai') as x(ma_de text, noi_dung jsonb, phim text, rong int, cao int, sha text);
  delete from xq.thi_sinh where true;
  insert into xq.thi_sinh (ma_hv, ho_ten, nhom, may)
  select x.ma_hv, x.ho_ten, x.nhom, x.may from jsonb_to_recordset(d -> 'thi_sinh') as x(ma_hv text, ho_ten text, nhom text, may text);
  delete from xq.cau_dao where true;
  insert into xq.cau_dao (ma_hv, ma_bo, noi_dung)
  select x.ma_hv, x.ma_bo, x.noi_dung from jsonb_to_recordset(d -> 'cau_dao') as x(ma_hv text, ma_bo text, noi_dung jsonb);
  delete from xq.cau_phim where true;
  insert into xq.cau_phim (ma_bo, cau, phim)
  select x.ma_bo, x.cau, x.phim from jsonb_to_recordset(d -> 'cau_phim') as x(ma_bo text, cau text, phim text);
  n_dot := jsonb_array_length(d -> 'dot'); n_de := jsonb_array_length(d -> 'de_cong_khai'); n_ts := jsonb_array_length(d -> 'thi_sinh');
  n_cd := jsonb_array_length(d -> 'cau_dao'); n_cp := jsonb_array_length(d -> 'cau_phim');
  return jsonb_build_object('ok', true, 'so', jsonb_build_object('dot', n_dot, 'de', n_de, 'thi_sinh', n_ts, 'cau_dao', n_cd, 'cau_phim', n_cp));
end $$;

-- cc_nap_phim({ten, kieu, b64, rong, cao, sha}): chèn hay thay một phim
create or replace function public.cc_nap_phim(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(d ->> 'ten', '') !~ '^[A-Za-z0-9_.-]{1,80}$' or coalesce(d ->> 'b64', '') = '' or coalesce(d ->> 'kieu', '') = '' then
    return xq.loi(400, 'Phim cần ten, kieu, b64');
  end if;
  insert into xq.phim (ten, kieu, du_lieu, rong, cao, sha)
  values (d ->> 'ten', d ->> 'kieu', decode(d ->> 'b64', 'base64'), (d ->> 'rong')::int, (d ->> 'cao')::int, d ->> 'sha')
  on conflict (ten) do update set kieu = excluded.kieu, du_lieu = excluded.du_lieu, rong = excluded.rong, cao = excluded.cao, sha = excluded.sha;
  return '{"ok": true}'::jsonb;
end $$;

-- cc_dat_pin({vai, pin}): đặt PIN (bcrypt), xóa phiên của vai đó
create or replace function public.cc_dat_pin(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if d ->> 'vai' is null or d ->> 'vai' not in ('giam_thi', 'quan_ly') then return xq.loi(400, 'Vai không hợp lệ'); end if;
  if coalesce(d ->> 'pin', '') = '' then return xq.loi(400, 'PIN rỗng'); end if;
  perform xq.khoa_chung();
  insert into xq.nhan_vien (vai, pin_bam, dat_luc)
  values (d ->> 'vai', extensions.crypt(d ->> 'pin', extensions.gen_salt('bf')), xq.gio())
  on conflict (vai) do update set pin_bam = excluded.pin_bam, dat_luc = excluded.dat_luc;
  delete from xq.phien_nv where vai = d ->> 'vai';
  return '{"ok": true}'::jsonb;
end $$;

-- cc_keo_ve({tu}) -> {dong: [e (n > tu), tối đa 2000, theo n], tong}
create or replace function public.cc_keo_ve(d jsonb) returns jsonb
language sql security definer set search_path = '' as $$
  select jsonb_build_object(
    'dong', coalesce((select jsonb_agg(q.e order by q.n) from (select n, e from xq.su_kien
                       where n > coalesce(xq.nguyen(d -> 'tu', 0, 1000000000000), 0) order by n limit 2000) q), '[]'::jsonb),
    'tong', (select coalesce(max(n), 0) from xq.su_kien))
$$;

-- cc_lam_moi({ma_buoi, da_keo_toi}): xóa trạng thái buổi khi đã kéo hết (giữ cấu hình, PIN)
create or replace function public.cc_lam_moi(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_n bigint; v_ma text;
begin
  perform xq.khoa_chung();
  select ma_buoi into v_ma from xq.buoi where id = 1;
  if v_ma is distinct from (d ->> 'ma_buoi') then return xq.loi(409, 'Mã buổi không khớp, không xóa gì'); end if;
  select coalesce(max(n), 0) into v_n from xq.su_kien;
  if xq.nguyen(d -> 'da_keo_toi', 0, 1000000000000) is distinct from v_n then
    return xq.loi(409, format('Chưa kéo về hết (nhật ký tới %s), không xóa gì', v_n), jsonb_build_object('tong', v_n));
  end if;
  delete from xq.den_muon where true; delete from xq.bai where true; delete from xq.yeu_cau where true; delete from xq.token_ts where true; delete from xq.xu_ly_tam where true;
  delete from xq.su_kien where true; delete from xq.token_tam where true; delete from xq.phien_nv where true; delete from xq.dieu_khien where true; delete from xq.dem_sai where true;
  delete from xq.lien_lac where true; delete from xq.mat_lien_lac where true; delete from xq.dot_tt where true;
  insert into xq.dot_tt (so) select so from xq.dot;
  return jsonb_build_object('ok', true, 'da_xoa_toi', v_n);
end $$;

-- cc_xoa_ho_ten({ma_buoi}): họ tên rỗng cho mọi thí sinh (QO1), giữ mã học viên, nhóm, máy
create or replace function public.cc_xoa_ho_ten(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_ma text; v_n int;
begin
  perform xq.khoa_chung();
  select ma_buoi into v_ma from xq.buoi where id = 1;
  if v_ma is distinct from (d ->> 'ma_buoi') then return xq.loi(409, 'Mã buổi không khớp, không xóa gì'); end if;
  update xq.thi_sinh set ho_ten = '' where true;
  get diagnostics v_n = row_count;
  return jsonb_build_object('ok', true, 'so', v_n);
end $$;

-- ===== quyền: chỉ service_role =====
revoke execute on all functions in schema xq from public, anon, authenticated;
revoke execute on function public.cc_nap(jsonb), public.cc_nap_phim(jsonb), public.cc_dat_pin(jsonb), public.cc_keo_ve(jsonb),
  public.cc_lam_moi(jsonb), public.cc_xoa_ho_ten(jsonb) from public, anon, authenticated;
grant execute on function public.cc_nap(jsonb), public.cc_nap_phim(jsonb), public.cc_dat_pin(jsonb), public.cc_keo_ve(jsonb),
  public.cc_lam_moi(jsonb), public.cc_xoa_ho_ten(jsonb) to service_role;
