-- 0005: bản 0.4 (O0 mục 17.1, 17.2). Thứ tự phần: lý thuyết (0) -> 5 câu có phim (2) -> câu tự đọc phim (1, luôn cuối).
-- Mốc: han0 = hết lý thuyết, han2 = hết 5 câu có phim, han = hết câu tự đọc phim = MỐC CUỐI của bài. Thêm ba cột thời gian riêng đợt.
-- Chạy lại được nhiều lần. Cần 0001-0004 trước. Nếu chạy lại 0002, 0003 hay 0004 thì phải chạy lại 0005 sau đó (và 9000 nếu chạy lại 0001).

alter table xq.dot add column if not exists giay_lt int;
alter table xq.dot add column if not exists giay_phan_2 int;
alter table xq.dot add column if not exists giay_lam int;

-- Thời gian từng phần của đợt: lấy của đợt, không có thì của buổi. Phần 2 chỉ có khi đợt có bộ câu.
create or replace function xq.giay_lt(p_dot int) returns int
language sql stable set search_path = '' as $$
  select coalesce(d.giay_lt, b.giay_lt, 0) from xq.dot d cross join xq.buoi b where d.so = p_dot and b.id = 1
$$;

create or replace function xq.giay_p2(p_dot int) returns int
language sql stable set search_path = '' as $$
  select case when d.cau is not null then coalesce(d.giay_phan_2, b.giay_phan_2, 0) else 0 end
    from xq.dot d cross join xq.buoi b where d.so = p_dot and b.id = 1
$$;

create or replace function xq.giay_p1(p_dot int) returns int
language sql stable set search_path = '' as $$
  select coalesce(d.giay_lam, b.giay_lam, 0) from xq.dot d cross join xq.buoi b where d.so = p_dot and b.id = 1
$$;

-- Mốc nối tiếp từ t0: m0 hết lý thuyết (null khi tắt), m2 hết 5 câu có phim, m1 hết câu tự đọc phim (mốc cuối).
-- Phần không có mặt dài 0 giây: mốc của nó bằng mốc phần đứng trước.
create or replace function xq.moc_phan(p_t0 double precision, p_dot int, p_lt boolean,
                                       out m0 double precision, out m2 double precision, out m1 double precision)
language plpgsql stable set search_path = '' as $$
begin
  m0 := case when p_lt then xq.r3(p_t0 + xq.giay_lt(p_dot)) end;
  m2 := xq.r3(coalesce(m0, p_t0) + xq.giay_p2(p_dot));
  m1 := xq.r3(m2 + xq.giay_p1(p_dot));
end $$;

-- Danh sách mã phần có mặt theo thứ tự làm.
create or replace function xq.thu_tu(p_lt boolean, p_cau boolean) returns jsonb
language sql immutable set search_path = '' as $$
  select (case when p_lt then '[0]'::jsonb else '[]'::jsonb end) || (case when p_cau then '[2]'::jsonb else '[]'::jsonb end) || '[1]'::jsonb
$$;

-- Hạn của từng phần (0 lý thuyết, 2 năm câu có phim, 1 câu tự đọc phim = mốc cuối).
create or replace function xq.han_p(b xq.bai, p_p int) returns double precision
language sql immutable set search_path = '' as $$
  select case p_p when 0 then b.han0 when 1 then b.han else coalesce(b.han2, b.han) end
$$;

-- Phần hiện tại tính từ giờ g: 0, 2, 1, "het"; null khi chưa Bắt đầu.
create or replace function xq.phan_hien(b xq.bai, g double precision) returns jsonb
language sql immutable set search_path = '' as $$
  select case when b.tt = 'da_vao' or b.han is null then null
              when b.han0 is not null and g < b.han0 then to_jsonb(0)
              when b.han2 is not null and g < b.han2 then to_jsonb(2)
              when g < b.han then to_jsonb(1)
              else '"het"'::jsonb end
$$;

-- Gia hạn (17.1): mốc nào còn chưa tới lúc p_luc thì dời, mốc cuối luôn dời. Đang ở phần k thì dời mốc phần k và mọi phần sau;
-- đang ở ân hạn hay sau mốc cuối thì chỉ dời mốc cuối.
drop function if exists xq.loai_gia_han(xq.bai, double precision);
drop function if exists xq.ap_gia_han(text, int, text);
create or replace function xq.ap_gia_han(p_hv text, p_them int, p_luc double precision) returns void
language sql set search_path = '' as $$
  update xq.bai set gia_han = gia_han + p_them,
                    han0 = case when han0 is not null and p_luc < han0 then han0 + p_them else han0 end,
                    han2 = case when han2 is not null and p_luc < han2 then han2 + p_them else han2 end,
                    han = han + p_them
   where ma_hv = p_hv
$$;

-- Mốc cuối + AH có vượt ngưỡng bài kéo dài không: bat_dau + các phần có mặt + 180.
drop function if exists xq.qua_nguong(double precision, int, boolean);
create or replace function xq.qua_nguong(p_han double precision, p_dot int, p_lt boolean) returns boolean
language sql stable set search_path = '' as $$
  select p_han + xq.an_han() > t.bat_dau + (case when p_lt then xq.giay_lt(p_dot) else 0 end) + xq.giay_p1(p_dot) + xq.giay_p2(p_dot) + 180
    from xq.dot_tt t where t.so = p_dot
$$;


-- xq.tick: bài mở lại, bài kéo dài của đợt đã khóa, quá mốc cuối + AH thì khóa
create or replace function xq.tick() returns void
language plpgsql set search_path = '' as $$
declare r record; g double precision := xq.gio(); ah int := xq.an_han();
begin
  if not exists (select 1 from xq.bai b join xq.dot_tt t on t.so = b.dot
                  where b.tt = 'dang_lam' and t.tt = 'da_khoa' and (b.mo_lai is not null or b.keo_dai)
                    and g > b.han + ah) then
    return;
  end if;
  perform xq.khoa_chung();
  for r in select b.ma_hv from xq.bai b join xq.dot_tt t on t.so = b.dot
            where b.tt = 'dang_lam' and t.tt = 'da_khoa' and (b.mo_lai is not null or b.keo_dai)
              and g > b.han + ah order by b.ma_hv loop
    perform xq.ghi('khoa_bai', jsonb_build_object('ma_hv', r.ma_hv));
    update xq.bai set tt = 'da_khoa' where ma_hv = r.ma_hv;
  end loop;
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

create or replace function public.ts_goi(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision := xq.gio(); ah int := xq.an_han(); b xq.bai; dt xq.dot; st xq.dot_tt;
  v_de jsonb; v_de2 jsonb; v_lt jsonb; v_phim jsonb; lt_on boolean;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  b := xq.bai_token(coalesce(d ->> 'token', ''));
  if b.ma_hv is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  if b.tt not in ('da_vao', 'dang_lam') or (b.han is not null and g > b.han + ah) then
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

create or replace function public.ts_phim(token text, cau text default '') returns public."application/octet-stream"
language plpgsql security definer set search_path = '' as $$
declare
  g double precision := xq.gio(); ah int := xq.an_han(); b xq.bai; dt xq.dot; v_ten text; v_du bytea;
begin
  b := xq.bai_token(coalesce(token, ''));
  if b.ma_hv is null then raise sqlstate 'PT401' using message = 'Phiên không còn, nhập lại mã'; end if;
  if b.tt not in ('da_vao', 'dang_lam') or (b.han is not null and g > b.han + ah) then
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
  if p = 2 and b.han0 is not null and g < b.han0 - 5 then return xq.loi(423, 'Phần 2 chưa mở'); end if;
  if p = 1 and b.han2 is not null and g < b.han2 - 5 then return xq.loi(423, 'Phần đọc phim chưa mở'); end if;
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

create or replace function public.gt_tt(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; nv record; bu xq.buoi; k int; k2 int; dt xq.dot; st xq.dot_tt; hien jsonb; dots jsonb; luoi jsonb := '[]';
  v_yc jsonb; v_chua_vao jsonb; cxl text[]; v_may text; b xq.bai; dtb xq.dot; lan double precision; rw jsonb;
  hanc double precision; last_nhan boolean; rtt text; y xq.yeu_cau; tm xq.token_tam; dk_tok text; dk_ai text;
  v_san jsonb; v_kd jsonb; roi_t double precision; ph jsonb;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio();
  select * into nv from xq.nv_kiem(d ->> 'token', 'giam_thi');
  if nv.r_loi is not null then return nv.r_loi; end if;
  select * into bu from xq.buoi where id = 1;
  k := xq.dot_xem();
  select coalesce(jsonb_agg(jsonb_build_object(
      'so', dd.so, 'ten', coalesce(dd.ten, 'Đợt ' || dd.so), 'nhom', nullif(dd.nhom, '')::int, 'gio', dd.gio,
      'trang_thai', coalesce(t.tt, 'chua_mo'), 'bat_dau', t.bat_dau, 'han', t.han, 'khoa_luc', t.khoa_luc,
      'lt_bat', coalesce(t.lt_bat, false), 'co_lt', dd.lt is not null, 'co_phan_2', dd.cau is not null,
      'so_bai', (select count(*) from xq.bai b2 left join xq.thi_sinh ts on ts.ma_hv = b2.ma_hv
                  where b2.dot = dd.so and coalesce(ts.nhom, '') <> '0'),
      'loi', case when jsonb_array_length(dd.loi) > 0 or jsonb_array_length(bu.loi_chung) > 0
                  then '["Đề, khóa hoặc danh sách có lỗi: báo quản lý xem ở giao diện quản lý"]'::jsonb else '[]'::jsonb end
    ) order by dd.so), '[]'::jsonb)
    into dots from xq.dot dd left join xq.dot_tt t on t.so = dd.so;
  if k is not null then
    select * into dt from xq.dot where so = k;
    select * into st from xq.dot_tt where so = k;
    hien := jsonb_build_object('so', k, 'trang_thai', st.tt, 'ma_vao', st.ma_vao, 'bat_dau', st.bat_dau, 'han', st.han,
      'han2', st.han2, 'han0', st.han0, 'gia_han', st.gia_han, 'giay_lam', xq.giay_p1(k), 'giay_lt', xq.giay_lt(k),
      'giay_phan_2', xq.giay_p2(k), 'an_han', bu.an_han_giay, 'lt_bat', st.lt_bat, 'co_lt', dt.lt is not null,
      'co_phan_2', dt.cau is not null,
      'thu_tu', xq.thu_tu(case when st.tt in ('dang_lam', 'da_khoa') then st.han0 is not null else coalesce(st.lt_bat, false) end, dt.cau is not null));
  end if;
  -- máy còn bài chưa gửi lúc khóa đợt mà giám thị chưa bấm "đã xử lý bài tạm" (P6 #15, N2)
  select coalesce(array_agg(distinct m), '{}'::text[]) into cxl
    from xq.dot_tt t, jsonb_array_elements_text(t.chua_nhan) m
   where t.tt = 'da_khoa' and t.khoa_luc is not null
     and coalesce((select x.luc from xq.xu_ly_tam x where x.may = m), 0) < t.khoa_luc
     and not exists (select 1 from xq.bai bb where bb.may = m and bb.vao_luc > t.khoa_luc);
  for v_may in select unnest(xq.tat_ca_may()) loop
    select * into b from xq.bai bb
     where bb.may = v_may and ((k is not null and bb.dot = k)
                               or (bb.tt = 'dang_lam' and (coalesce((bb.mo_lai ->> 'vao')::boolean, false) or bb.keo_dai)))
     order by (bb.dot = k) desc nulls last limit 1;
    select cuoi into lan from xq.lien_lac where may = v_may;
    rw := jsonb_build_object('may', v_may, 'tt', 'trong', 'can_xu_ly', v_may = any (cxl));
    if b.ma_hv is not null then
      select * into dtb from xq.dot where so = b.dot;
      hanc := b.han;
      last_nhan := b.nhan_cuoi;
      rtt := b.tt;
      if b.tt = 'dang_lam' and g > hanc then rtt := case when last_nhan then 'da_nhan_cuoi' else 'het_gio' end; end if;
      roi_t := b.roi_giay + case when b.roi_tu is not null then g - b.roi_tu else 0 end;
      ph := xq.phan_hien(b, g);
      rw := rw || jsonb_build_object('tt', rtt, 'ma_hv', b.ma_hv, 'dot', b.dot,
        'ho_ten', (select ho_ten from xq.thi_sinh where ma_hv = b.ma_hv),
        'pb', b.pb, 'pb2', b.p2_pb, 'pb0', b.p0_pb, 'nhan_luc', b.nhan_luc, 'han', b.han, 'han2', b.han2, 'han0', b.han0,
        'gia_han', b.gia_han, 'phan', case when ph = '0'::jsonb then '"LT"'::jsonb else ph end,
        'nhan_cuoi2', b.p2_nhan_cuoi,
        'thu_tu', xq.thu_tu(case when b.tt = 'da_vao' then coalesce((select t2.lt_bat from xq.dot_tt t2 where t2.so = b.dot), false) else b.han0 is not null end, dtb.cau is not null), 'san_sang', b.san_sang_luc is not null, 'keo_dai', b.keo_dai,
        'roi', b.roi_lan, 'roi_lan', b.roi_lan, 'roi_cuoi', b.roi_tu, 'roi_giay', round(roi_t::numeric, 1),
        'dang_roi', b.roi_tu is not null, 'vuot_nguong', roi_t > bu.nguong_roi_giay,
        'den_muon', (select count(*) from xq.den_muon where ma_hv = b.ma_hv and duyet is null));
      if b.tt in ('da_vao', 'dang_lam') and (lan is null or g - lan > 15) then
        rw := rw || jsonb_build_object('tt', 'mat_ket_noi', 'mat_giay', case when lan is null then null else floor(g - lan)::int end);
      end if;
    else
      select * into y from xq.yeu_cau where may = v_may and tt = 'cho' order by id desc limit 1;
      if y.id is not null then
        rw := rw || jsonb_build_object('tt', 'cho_duyet', 'ma_hv', y.ma_hv, 'ho_ten', (select ho_ten from xq.thi_sinh where ma_hv = y.ma_hv));
      else
        select * into tm from xq.token_tam where may = v_may and het > g limit 1;
        if tm.token is not null then
          rw := rw || jsonb_build_object('tt', 'cho_xac_nhan', 'ma_hv', tm.ma_hv, 'ho_ten', (select ho_ten from xq.thi_sinh where ma_hv = tm.ma_hv));
        end if;
      end if;
    end if;
    luoi := luoi || jsonb_build_array(rw);
  end loop;
  select coalesce(jsonb_agg(jsonb_build_object('id', yy.id, 'loai', yy.loai, 'ma_hv', yy.ma_hv, 'ho_ten', ts.ho_ten, 'may', yy.may,
           'may_cu', bb.may, 'dot', yy.dot, 'luc', yy.luc) order by yy.id), '[]'::jsonb) into v_yc
    from xq.yeu_cau yy left join xq.thi_sinh ts on ts.ma_hv = yy.ma_hv left join xq.bai bb on bb.ma_hv = yy.ma_hv where yy.tt = 'cho';
  if k is not null and dt.nhom is not null then
    select coalesce(jsonb_agg(jsonb_build_object('ma_hv', t.ma_hv, 'ho_ten', t.ho_ten, 'may', t.may) order by t.ma_hv), '[]'::jsonb) into v_chua_vao
      from xq.thi_sinh t where t.nhom = dt.nhom and not exists (select 1 from xq.bai bb where bb.ma_hv = t.ma_hv);
  else
    v_chua_vao := '[]'::jsonb;
  end if;
  select token into dk_tok from xq.dieu_khien where id = 1;
  select ten into dk_ai from xq.phien_nv where token = dk_tok and het > g;
  k2 := xq.dot_hien();
  if k2 is not null then
    select jsonb_build_object('so', count(*) filter (where san_sang_luc is not null), 'co_nguoi', count(*)) into v_san
      from xq.bai where dot = k2 and tt in ('da_vao', 'dang_lam');
  end if;
  select coalesce(jsonb_agg(jsonb_build_object('dot', bb.dot, 'may', bb.may, 'ma_hv', bb.ma_hv, 'ho_ten', ts.ho_ten,
           'han', bb.han, 'han2', bb.han) order by bb.may), '[]'::jsonb) into v_kd
    from xq.bai bb left join xq.thi_sinh ts on ts.ma_hv = bb.ma_hv where bb.keo_dai and bb.tt = 'dang_lam';
  return jsonb_build_object('gio', g, 'buoi', bu.ma_buoi, 'dot_hien', hien, 'dots', dots, 'luoi', luoi, 'yeu_cau', v_yc,
    'chua_vao', v_chua_vao, 'dk', jsonb_build_object('ai', dk_ai, 'la_toi', dk_tok is not distinct from (d ->> 'token')),
    'san_sang', v_san, 'nguong_roi_giay', bu.nguong_roi_giay, 'keo_dai', v_kd);
end $$;

create or replace function public.gt_lenh(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; ah int; nv record; v_lenh text; v_ai text; tk text; v_err jsonb; bu xq.buoi;
  k int; dt xq.dot; st xq.dot_tt; b xq.bai; y xq.yeu_cau; e jsonb; them int; v_ly text; v_han0 double precision;
  v_han double precision; v_han2 double precision; v_loi jsonb; nh double precision; v_chi2 jsonb; v_ca0 jsonb;
  v_may text; v_gh double precision; v_kd jsonb; v_kd_hv text[]; v_chua text[]; v_mc jsonb := '{}'; v_dung text[]; v_code text;
  r record; v_hv text; v_loai text; dong_y boolean; v_tu text;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio(); ah := xq.an_han(); tk := d ->> 'token';
  select * into nv from xq.nv_kiem(tk, 'giam_thi');
  if nv.r_loi is not null then return nv.r_loi; end if;
  v_ai := nv.r_vai || ':' || nv.r_ten;
  select * into bu from xq.buoi where id = 1;
  v_lenh := d ->> 'lenh';

  if v_lenh = 'nhan_dk' then
    insert into xq.dieu_khien (id, token) values (1, tk) on conflict (id) do update set token = excluded.token;
    return '{"ok": true}'::jsonb;
  end if;

  if v_lenh in ('mo_vao', 'bat_dau', 'khoa_dot', 'gia_han_dot', 'dat_lt') then
    if v_lenh <> 'dat_lt' or nv.r_vai <> 'quan_ly' then
      v_err := xq.nhan_dk(tk);
      if v_err is not null then return v_err; end if;
    end if;
    k := xq.nguyen(d -> 'dot', 0, 1000000);
    select * into dt from xq.dot where so = k;
    if dt.so is null then return xq.loi(400, 'Không có đợt này'); end if;
    select * into st from xq.dot_tt where so = k;

    if v_lenh = 'dat_lt' then
      if coalesce(st.tt, 'chua_mo') <> 'chua_mo' then return xq.loi(409, 'Đợt đã mở, không đổi được phần lý thuyết'); end if;
      if dt.lt is null then return xq.loi(409, 'Đợt này chưa gán đề lý thuyết'); end if;
      if jsonb_typeof(d -> 'bat') is distinct from 'boolean' then return xq.loi(400, 'Thiếu bật hay tắt (bat)'); end if;
      perform xq.ghi('dat_lt', jsonb_build_object('dot', k, 'bat', d -> 'bat', 'ai', v_ai));
      update xq.dot_tt set lt_bat = (d -> 'bat' = 'true'::jsonb) where so = k;
      return '{"ok": true}'::jsonb;
    end if;

    if v_lenh = 'gia_han_dot' then
      if st.tt <> 'dang_lam' then return xq.loi(409, 'Đợt không đang làm bài'); end if;
      them := xq.phut(d, 30);
      if them is null then return xq.loi(400, 'Số phút gia hạn từ 1 đến 30'); end if;
      v_ly := trim(coalesce(d ->> 'ly_do', ''));
      if v_ly = '' then return xq.loi(400, 'Nhập lý do gia hạn'); end if;
      v_err := xq.han_cu_loi(d, st.han);
      if v_err is not null then return v_err; end if;
      perform xq.ghi('gia_han_dot', jsonb_build_object('dot', k, 'them', them, 'ly_do', left(v_ly, 200), 'ai', v_ai));
      for r in select bb.ma_hv from xq.bai bb where bb.dot = k and bb.tt = 'dang_lam' loop
        perform xq.ap_gia_han(r.ma_hv, them, g);
      end loop;
      update xq.dot_tt set gia_han = gia_han + them,
             han0 = case when han0 is not null and g < han0 then han0 + them else han0 end,
             han2 = case when han2 is not null and g < han2 then han2 + them else han2 end,
             han = han + them
       where so = k returning han into nh;
      return jsonb_build_object('ok', true, 'qua_phut_21', coalesce(xq.qua_nguong(nh, k, st.han0 is not null), false));
    end if;

    -- mo_vao, bat_dau, khoa_dot: đúng trạng thái đợt lúc bấm (chống bấm đúp)
    v_tu := case v_lenh when 'mo_vao' then 'chua_mo' when 'bat_dau' then 'mo_vao' else 'dang_lam' end;
    if d ->> 'tu' is distinct from v_tu or st.tt is distinct from v_tu then
      return xq.loi(409, 'Đợt đã đổi trạng thái (có thể bấm đúp). Tải lại giao diện.', jsonb_build_object('trang_thai', st.tt));
    end if;

    if v_lenh = 'mo_vao' then
      if xq.dot_hien() is not null then return xq.loi(409, 'Còn một đợt khác đang mở hoặc đang làm'); end if;
      if exists (select 1 from xq.dot dd left join xq.dot_tt t on t.so = dd.so where dd.so < k and coalesce(t.tt, 'chua_mo') <> 'da_khoa') then
        return xq.loi(409, 'Đợt trước chưa khóa');
      end if;
      select coalesce(jsonb_agg(distinct x), '[]'::jsonb) into v_loi
        from (select jsonb_array_elements(bu.loi_chung) x union all select jsonb_array_elements(dt.loi)) q;
      if jsonb_array_length(v_loi) > 0 then   -- chi tiết chỉ gửi cho quản lý (P6 G1)
        return xq.loi(409, 'Đề, khóa hoặc danh sách của đợt này có lỗi: '
                        || case when nv.r_vai = 'quan_ly'
                                then (select string_agg(x ->> 'tep' || ' ' || coalesce(x ->> 'truong', ''), '; ') from (select x from jsonb_array_elements(v_loi) x limit 3) q)
                                else 'báo quản lý xem chi tiết ở giao diện quản lý' end,
                      case when nv.r_vai = 'quan_ly' then jsonb_build_object('chi_tiet', v_loi) else '{}'::jsonb end);
      end if;
      e := xq.ghi('mo_vao', jsonb_build_object('dot', k, 'ma_vao', xq.ma_so(6), 'sha_de', dt.sha_de, 'sha_khoa', dt.sha_khoa,
             'sha_cau', dt.sha_cau, 'sha_khoa_cau', dt.sha_khoa_cau, 'sha_lt', dt.sha_lt, 'sha_khoa_lt', dt.sha_khoa_lt,
             'lt_bat', coalesce(st.lt_bat, false), 'ai', v_ai));
      update xq.dot_tt set tt = 'mo_vao', ma_vao = e ->> 'ma_vao', mo_luc = (e ->> 'luc')::double precision where so = k;
      return '{"ok": true}'::jsonb;
    end if;

    if v_lenh = 'bat_dau' then
      select array_agg(bb.may order by bb.may) into v_chua from xq.bai bb where bb.dot = k and bb.tt = 'da_vao' and bb.san_sang_luc is null;
      if v_chua is not null and d -> 'xac_nhan' is distinct from 'true'::jsonb then
        return xq.loi(409, 'Còn máy chưa báo sẵn sàng: ' || array_to_string(v_chua, ', '),
                      jsonb_build_object('chua_san_sang', to_jsonb(v_chua), 'can_xac_nhan', true));
      end if;
      select m.m0, m.m2, m.m1 into v_han0, v_han2, v_han from xq.moc_phan(g, k, coalesce(st.lt_bat, false)) m;
      e := xq.ghi('bat_dau', jsonb_build_object('dot', k, 'han0', v_han0, 'han', v_han, 'han2', v_han2, 'ai', v_ai));
      update xq.dot_tt set tt = 'dang_lam', bat_dau = (e ->> 'luc')::double precision, han0 = v_han0, han = v_han, han2 = v_han2 where so = k;
      update xq.bai set tt = 'dang_lam', han0 = v_han0, han = v_han, han2 = v_han2 where dot = k and tt = 'da_vao';
      return '{"ok": true}'::jsonb;
    end if;

    -- khoa_dot (ĐT3 3.4)
    select b2.may, b2.han + ah into v_may, v_gh from xq.bai b2
     where b2.dot = k and b2.tt = 'dang_lam' and g <= b2.han + ah and b2.may <> all (bu.may_du_phong)
     order by 2 desc limit 1;
    if v_may is not null then
      return xq.loi(409, format('Máy %s còn làm tới %s. Đổi người này sang máy dự phòng rồi khóa đợt', v_may,
                                to_char(to_timestamp(v_gh) at time zone 'Asia/Ho_Chi_Minh', 'HH24:MI:SS')),
                    jsonb_build_object('con_giay', floor(v_gh - g)::int + 1, 'may', v_may));
    end if;
    select coalesce(jsonb_agg(jsonb_build_object('may', b2.may, 'ma_hv', b2.ma_hv, 'ho_ten', ts.ho_ten, 'han', b2.han, 'han2', b2.han)
                              order by b2.may), '[]'::jsonb),
           coalesce(array_agg(b2.ma_hv order by b2.ma_hv), '{}'::text[])
      into v_kd, v_kd_hv from xq.bai b2 left join xq.thi_sinh ts on ts.ma_hv = b2.ma_hv
     where b2.dot = k and b2.tt = 'dang_lam' and g <= b2.han + ah and b2.may = any (bu.may_du_phong);
    if jsonb_array_length(v_kd) > 0 and d -> 'xac_nhan_keo_dai' is distinct from 'true'::jsonb then
      return xq.loi(409, 'Còn bài đang làm ở máy dự phòng, sẽ được giữ lại làm tiếp. Xác nhận rồi khóa đợt.',
                    jsonb_build_object('keo_dai', v_kd, 'can_xac_nhan', true));
    end if;
    select coalesce(array_agg(b2.may order by b2.may), '{}'::text[]) into v_chua from xq.bai b2 join xq.dot dd on dd.so = b2.dot
     where b2.dot = k and b2.tt = 'dang_lam' and not (b2.ma_hv = any (v_kd_hv))
       and not coalesce(b2.nhan_cuoi, false);
    if array_length(v_chua, 1) > 0 and d -> 'xac_nhan' is distinct from 'true'::jsonb then
      return xq.loi(409, 'Còn máy chưa báo đã nhận bản cuối: ' || array_to_string(v_chua, ', '),
                    jsonb_build_object('chua_nhan', to_jsonb(v_chua), 'can_xac_nhan', true));
    end if;
    select coalesce(array_agg(ma_cham), '{}'::text[]) into v_dung from xq.bai where ma_cham is not null;
    for r in select ma_hv from xq.bai where dot = k and ma_cham is null order by ma_hv loop
      loop
        v_code := '';
        for i in 1..4 loop v_code := v_code || substr('abcdefghjkmnpqrstuvwxyz23456789', 1 + floor(random() * 31)::int, 1); end loop;
        exit when not (v_code = any (v_dung));
      end loop;
      v_dung := v_dung || v_code;
      v_mc := v_mc || jsonb_build_object(r.ma_hv, v_code);
    end loop;
    e := xq.ghi('khoa_dot', jsonb_build_object('dot', k, 'ma_cham', v_mc, 'chua_nhan', to_jsonb(v_chua), 'keo_dai', to_jsonb(v_kd_hv), 'ai', v_ai));
    update xq.dot_tt set tt = 'da_khoa', khoa_luc = (e ->> 'luc')::double precision, chua_nhan = to_jsonb(v_chua) where so = k;
    update xq.bai set tt = 'da_khoa' where dot = k and tt in ('da_vao', 'dang_lam') and not (ma_hv = any (v_kd_hv));
    update xq.bai set keo_dai = true where ma_hv = any (v_kd_hv);
    update xq.bai set ma_cham = v_mc ->> ma_hv where dot = k and ma_cham is null;
    update xq.yeu_cau set tt = 'huy' where dot = k and tt = 'cho';
    return '{"ok": true}'::jsonb;
  end if;

  if v_lenh = 'duyet' then
    select * into y from xq.yeu_cau where id = xq.nguyen(d -> 'yeu_cau', 0, 1000000000000);
    if y.id is null or y.tt <> 'cho' then return xq.loi(409, 'Yêu cầu này đã được xử lý'); end if;
    dong_y := d -> 'dong_y' = 'true'::jsonb;
    select * into b from xq.bai where ma_hv = y.ma_hv;
    if dong_y and y.loai <> 'doi_may' and b.ma_hv is not null then   -- P6 A2: mã đã có bài thì không bao giờ tạo bài mới
      perform xq.ghi('duyet', jsonb_build_object('yc', y.id, 'dong_y', false, 'han0', null, 'han', null, 'han2', null, 'gio_rieng', false, 'ai', v_ai));
      update xq.yeu_cau set tt = 'tu_choi', ai = v_ai, luc_duyet = xq.gio() where id = y.id;
      update xq.token_ts set tu_choi = true, yc = null where token = y.token;
      return xq.loi(409, format('Mã này đã có bài ở máy %s; yêu cầu này đã bị hủy', coalesce(b.may, 'khác')));
    end if;
    if dong_y and y.loai = 'doi_may' and (b.ma_hv is null or b.tt not in ('da_vao', 'dang_lam')) then
      perform xq.ghi('duyet', jsonb_build_object('yc', y.id, 'dong_y', false, 'han0', null, 'han', null, 'han2', null, 'gio_rieng', false, 'ai', v_ai));
      update xq.yeu_cau set tt = 'tu_choi', ai = v_ai, luc_duyet = xq.gio() where id = y.id;
      update xq.token_ts set tu_choi = true, yc = null where token = y.token;
      return xq.loi(409, 'Bài này không còn đang làm; yêu cầu đổi máy đã bị hủy');
    end if;
    if dong_y then
      select * into st from xq.dot_tt where so = y.dot;
      if st.tt is distinct from 'mo_vao' and st.tt is distinct from 'dang_lam' then return xq.loi(409, 'Đợt đã khóa'); end if;
      if (xq.may_ban(y.may, y.ma_hv)).ma_hv is not null then return xq.loi(409, format('Máy %s đang có người làm', y.may)); end if;
      if y.loai <> 'doi_may' and st.tt = 'dang_lam' then
        if d -> 'gio_rieng' = 'true'::jsonb then
          select * into dt from xq.dot where so = y.dot;
          select m.m0, m.m2, m.m1 into v_han0, v_han2, v_han from xq.moc_phan(g, y.dot, st.han0 is not null) m;
        else
          v_han0 := st.han0; v_han := st.han; v_han2 := st.han2;
        end if;
      end if;
    end if;
    e := xq.ghi('duyet', jsonb_build_object('yc', y.id, 'dong_y', dong_y, 'han0', v_han0, 'han', v_han, 'han2', v_han2,
                                            'gio_rieng', d -> 'gio_rieng' = 'true'::jsonb, 'ai', v_ai));
    update xq.yeu_cau set tt = case when dong_y then 'dong_y' else 'tu_choi' end, ai = v_ai, luc_duyet = (e ->> 'luc')::double precision where id = y.id;
    if not dong_y then
      update xq.token_ts set tu_choi = true, yc = null where token = y.token;
    elsif y.loai = 'doi_may' then
      update xq.bai set ls = ls || jsonb_build_array(jsonb_build_object('tu', b.may, 'den', y.may, 'pb', b.pb, 'luc', e -> 'luc', 'ai', v_ai))
       where ma_hv = y.ma_hv;
      perform xq.doi_token(y.ma_hv, y.token, y.may, y.may);
      update xq.bai set may = y.may where ma_hv = y.ma_hv;
    else
      perform xq.tao_bai(y.ma_hv, y.dot, y.de, y.may, y.token, v_han0, v_han, v_han2, (e ->> 'luc')::double precision);
    end if;
    return '{"ok": true}'::jsonb;
  end if;

  if v_lenh = 'gia_han' then
    select * into b from xq.bai where ma_hv = upper(trim(coalesce(d ->> 'bai', '')));
    if b.ma_hv is null or b.tt <> 'dang_lam' or g > b.han + ah then
      return xq.loi(409, 'Bài này không còn gia hạn được');
    end if;
    them := xq.phut(d, 10);
    if them is null then return xq.loi(400, 'Số phút gia hạn từ 1 đến 10'); end if;
    v_ly := trim(coalesce(d ->> 'ly_do', ''));
    if v_ly = '' then return xq.loi(400, 'Nhập lý do gia hạn'); end if;
    v_err := xq.han_cu_loi(d, b.han);
    if v_err is not null then return v_err; end if;
    perform xq.ghi('gia_han', jsonb_build_object('ma_hv', b.ma_hv, 'them', them, 'ly_do', left(v_ly, 200), 'ai', v_ai));
    perform xq.ap_gia_han(b.ma_hv, them, g);
    select * into b from xq.bai where ma_hv = b.ma_hv;
    return jsonb_build_object('ok', true, 'qua_phut_21', coalesce(xq.qua_nguong(b.han, b.dot, b.han0 is not null), false));
  end if;

  if v_lenh = 'da_xu_ly_tam' then
    v_may := coalesce(d ->> 'may', '');
    if not xq.may_hop_le(v_may) then return xq.loi(400, 'Số máy không hợp lệ'); end if;
    e := xq.ghi('da_xu_ly_tam', jsonb_build_object('may', v_may, 'ai', v_ai));
    insert into xq.xu_ly_tam (may, luc) values (v_may, (e ->> 'luc')::double precision)
    on conflict (may) do update set luc = excluded.luc;
    return '{"ok": true}'::jsonb;
  end if;

  return xq.loi(400, 'Lệnh không có');
end $$;

create or replace function public.ql_lenh(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  g double precision; nv record; v_lenh text; v_ai text; b xq.bai; dt xq.dot; st xq.dot_tt; ts xq.thi_sinh; e jsonb; v_hv text; v_ly text;
  p0 double precision; p1 double precision; p2 double precision; base double precision; h0 double precision; h1 double precision;
  h2 double precision; v_ma_vao text; dm xq.den_muon; v_p int; v_pb int; pb_p int; j jsonb; pre text; v_ok boolean; t jsonb;
  r1 text; r2 text; r0 text; v_ds text[]; v_tl jsonb; v_loi text; v_mc text; v_dung text[]; x2 jsonb; xl jsonb; v_msg text; v_res jsonb;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  g := xq.gio();
  select * into nv from xq.nv_kiem(d ->> 'token', 'quan_ly');
  if nv.r_loi is not null then return nv.r_loi; end if;
  if nv.r_vai <> 'quan_ly' then return xq.loi(403, 'Vai này không dùng lệnh đó'); end if;
  v_ai := 'quan_ly:' || nv.r_ten;
  v_lenh := d ->> 'lenh';

  if v_lenh = 'mo_lai_bai' then
    v_hv := upper(trim(coalesce(d ->> 'ma_hv', '')));
    select * into b from xq.bai where ma_hv = v_hv;
    if b.ma_hv is null or b.tt <> 'da_khoa' then return xq.loi(409, 'Chỉ mở lại được bài đã khóa'); end if;
    v_ly := trim(coalesce(d ->> 'ly_do', ''));
    if v_ly = '' then return xq.loi(400, 'Nhập lý do mở lại bài'); end if;
    p0 := case when d ? 'phut_0' then xq.so(d -> 'phut_0') else 0 end;
    p1 := case when d ? 'phut_1' then xq.so(d -> 'phut_1') when d ? 'phut' then xq.so(d -> 'phut') else 0 end;
    p2 := case when d ? 'phut_2' then xq.so(d -> 'phut_2') else 0 end;
    if p0 is null or p1 is null or p2 is null or not (p0 between 0 and 60 and p1 between 0 and 60 and p2 between 0 and 60)
       or p0 + p1 + p2 <= 0 then
      return xq.loi(400, 'Số phút từ 0 đến 60 cho từng phần, ít nhất một số lớn hơn 0');
    end if;
    select * into dt from xq.dot where so = b.dot;
    base := g; h0 := null;
    if p0 > 0 and dt.lt is not null then h0 := xq.r3(base + 60 * p0); base := h0; end if;
    h2 := xq.r3(base + case when dt.cau is not null then 60 * p2 else 0 end);
    h1 := xq.r3(h2 + 60 * p1);
    v_ma_vao := xq.ma_so(6);
    e := xq.ghi('mo_lai', jsonb_build_object('ma_hv', v_hv, 'ma_vao', v_ma_vao, 'han0', h0, 'han', h1, 'han2', h2,
                'phut_0', p0, 'phut_1', p1, 'phut_2', p2, 'ly_do', left(v_ly, 200), 'ai', v_ai));
    update xq.bai set tt = 'dang_lam', han0 = h0, han = h1, han2 = h2, may_cu = may, may = null,
           mo_lai = jsonb_build_object('ma_vao', v_ma_vao, 'luc', e -> 'luc', 'vao', false, 'ly_do', left(v_ly, 200))
     where ma_hv = v_hv;
    return jsonb_build_object('ok', true, 'ma_vao', v_ma_vao);
  end if;

  if v_lenh = 'duyet_den_muon' then
    v_hv := upper(trim(coalesce(d ->> 'bai', '')));
    v_p := case when d ? 'phan' then xq.nguyen(d -> 'phan', 0, 2) else 1 end;
    v_pb := xq.nguyen(d -> 'pb', 0, 1000000000);
    select * into dm from xq.den_muon where ma_hv = v_hv and phan = v_p and pb = v_pb and duyet is null;
    if v_p is null or v_pb is null or dm.ma_hv is null then return xq.loi(409, 'Không có bản đến muộn này đang chờ'); end if;
    select * into b from xq.bai where ma_hv = v_hv;
    j := to_jsonb(b);
    pre := case v_p when 0 then 'p0_' when 2 then 'p2_' else '' end;
    pb_p := (j ->> (pre || 'pb'))::int;
    v_ok := d -> 'dong_y' = 'true'::jsonb;
    if v_ok and v_pb <= pb_p then
      return xq.loi(409, format('Bài đang có bản %s, mới hơn hoặc bằng bản %s này. Chỉ nhận được bản mới hơn.', pb_p, v_pb));
    end if;
    perform xq.ghi(case v_p when 0 then 'duyet_den_muon_lt' when 2 then 'duyet_den_muon2' else 'duyet_den_muon' end,
                   jsonb_build_object('ma_hv', v_hv, 'pb', v_pb, 'dong_y', v_ok, 'ai', v_ai));
    update xq.den_muon set duyet = (v_ok and v_pb > pb_p) where ma_hv = v_hv and phan = v_p and pb = v_pb;
    if v_ok and v_pb > pb_p then
      execute format('update xq.bai set %I = $1, %I = $2, %I = $3, %I = true where ma_hv = $4',
                     pre || 'pb', pre || 'tra_loi', pre || 'nhan_luc', case v_p when 0 then 'muon0' when 2 then 'muon2' else 'muon' end)
        using v_pb, dm.tra_loi, dm.luc, v_hv;
      update xq.den_muon set duyet = false where ma_hv = v_hv and phan = v_p and duyet is null and pb < v_pb;
    end if;
    return '{"ok": true}'::jsonb;
  end if;

  if v_lenh = 'nap_tep_bai' then
    t := case when jsonb_typeof(d -> 'tep') = 'object' then d -> 'tep' else '{}'::jsonb end;
    v_hv := upper(trim(coalesce(t ->> 'ma_hv', '')));
    select * into b from xq.bai where ma_hv = v_hv;
    x2 := case when jsonb_typeof(t -> 'p2') = 'object' then t -> 'p2' end;
    xl := case when jsonb_typeof(t -> 'lt') = 'object' then t -> 'lt' end;
    if b.ma_hv is null then
      -- Máy chủ chưa có bài của mã trong tệp: tạo bài đã khóa từ tệp (P6 lượt 2, N1)
      select * into ts from xq.thi_sinh where ma_hv = v_hv;
      if ts.ma_hv is null or ts.nhom = '0' then
        return xq.loi(409, 'Máy chủ không có bài của mã này và mã không có trong danh sách thi');
      end if;
      select * into dt from xq.dot where nhom = ts.nhom order by so limit 1;
      if dt.so is null then return xq.loi(409, format('Không có đợt nào cho nhóm %s, không tạo được bài từ tệp', ts.nhom)); end if;
      select * into st from xq.dot_tt where so = dt.so;
      if st.tt in ('mo_vao', 'dang_lam') then
        return xq.loi(409, format('Đợt %s đang mở trên máy chủ này; cho học viên vào lại và làm tiếp, không nạp tệp', dt.so));
      end if;
      if xq.so(t -> 'luc_uoc') is null or xq.nguyen(t -> 'pb', 1, 100000) is null then return xq.loi(400, 'Tệp thiếu pb hoặc luc_uoc'); end if;
      select k.sach, k.loi into v_tl, v_loi from xq.kiem_tra_loi(t -> 'tra_loi', dt.de) k;
      if v_loi is not null then return xq.loi(400, v_loi); end if;
      if x2 is not null then
        if dt.cau is null then return xq.loi(400, 'Đợt này không có phần 2'); end if;
        if xq.nguyen(x2 -> 'pb', 1, 100000) is null or xq.so(x2 -> 'luc_uoc') is null then return xq.loi(400, 'Tệp thiếu pb hoặc luc_uoc của phần 2'); end if;
        select k.sach, k.loi into x2, v_loi from xq.kiem_tra_loi2(x2 -> 'tra_loi', dt.cau) k;
        if v_loi is not null then return xq.loi(400, v_loi); end if;
      end if;
      if xl is not null then
        if dt.lt is null then return xq.loi(400, 'Đợt này không có phần lý thuyết'); end if;
        if xq.nguyen(xl -> 'pb', 1, 100000) is null or xq.so(xl -> 'luc_uoc') is null then return xq.loi(400, 'Tệp thiếu pb hoặc luc_uoc của phần lý thuyết'); end if;
        select k.sach, k.loi into xl, v_loi from xq.kiem_tra_loi_lt(xl -> 'tra_loi', dt.lt) k;
        if v_loi is not null then return xq.loi(400, v_loi); end if;
      end if;
      if d -> 'tao_bai' is distinct from 'true'::jsonb then
        return xq.loi(409, format('Máy chủ này chưa có bài của %s. Tạo bài đã khóa ở đợt %s từ tệp%s? Gửi tao_bai để xác nhận.',
                                  v_hv, dt.so, case when coalesce(st.tt, 'chua_mo') = 'chua_mo' then ' và đánh dấu đợt này đã khóa' else '' end),
                      '{"can_tao_bai": true}'::jsonb);
      end if;
      select coalesce(array_agg(ma_cham), '{}'::text[]) into v_dung from xq.bai where ma_cham is not null;
      loop
        v_mc := '';
        for i in 1..4 loop v_mc := v_mc || substr('abcdefghjkmnpqrstuvwxyz23456789', 1 + floor(random() * 31)::int, 1); end loop;
        exit when not (v_mc = any (v_dung));
      end loop;
      e := xq.ghi('bai_tu_tep', jsonb_build_object('ma_hv', v_hv, 'dot', dt.so, 'de', dt.de,
             'may', case when xq.may_hop_le(coalesce(t ->> 'may', '')) then t ->> 'may' else '' end, 'token', coalesce(t ->> 'token', ''),
             'pb', t -> 'pb', 'tra_loi', v_tl, 'luc_uoc', t -> 'luc_uoc', 'ma_cham', v_mc,
             'p2', case when x2 is null then null else jsonb_build_object('pb', t -> 'p2' -> 'pb', 'tra_loi', x2, 'luc_uoc', t -> 'p2' -> 'luc_uoc') end,
             'lt', case when xl is null then null else jsonb_build_object('pb', t -> 'lt' -> 'pb', 'tra_loi', xl, 'luc_uoc', t -> 'lt' -> 'luc_uoc') end,
             'ai', v_ai));
      if coalesce(st.tt, 'chua_mo') = 'chua_mo' then
        update xq.dot_tt set tt = 'da_khoa', khoa_luc = (e ->> 'luc')::double precision, chua_nhan = '[]' where so = dt.so;
      end if;
      insert into xq.bai (ma_hv, dot, de, may, token, tt, han, han2, han0, vao_luc, pb, tra_loi, nhan_luc, luc_uoc, nhan_cuoi, ma_cham)
      values (v_hv, dt.so, dt.de, nullif(e ->> 'may', ''), nullif(e ->> 'token', ''), 'da_khoa', (t ->> 'luc_uoc')::double precision, null, null,
              (e ->> 'luc')::double precision, (t ->> 'pb')::int, v_tl, (e ->> 'luc')::double precision, (t ->> 'luc_uoc')::double precision, true, v_mc);
      if x2 is not null then
        update xq.bai set p2_pb = (t -> 'p2' ->> 'pb')::int, p2_tra_loi = x2, p2_nhan_luc = (e ->> 'luc')::double precision,
               p2_luc_uoc = (t -> 'p2' ->> 'luc_uoc')::double precision, p2_nhan_cuoi = true where ma_hv = v_hv;
      end if;
      if xl is not null then
        update xq.bai set p0_pb = (t -> 'lt' ->> 'pb')::int, p0_tra_loi = xl, p0_nhan_luc = (e ->> 'luc')::double precision,
               p0_luc_uoc = (t -> 'lt' ->> 'luc_uoc')::double precision, p0_nhan_cuoi = true where ma_hv = v_hv;
      end if;
      if nullif(e ->> 'token', '') is not null then
        insert into xq.token_ts (token, ma_hv, may) values (e ->> 'token', v_hv, nullif(e ->> 'may', ''))
        on conflict (token) do nothing;
      end if;
      return jsonb_build_object('ok', true, 'tao_bai', true, 'dot', dt.so);
    end if;
    if b.token is distinct from (t ->> 'token') then return xq.loi(409, 'Token trong tệp không khớp bài nào'); end if;
    v_res := '{}'::jsonb; v_msg := null;
    if t ? 'pb' or (x2 is null and xl is null) then
      r1 := xq.nap_tep_phan(b, 1, t, v_ai);
      v_res := v_res || jsonb_build_object('phan_1', r1);
    end if;
    select * into b from xq.bai where ma_hv = v_hv;
    if x2 is not null then r2 := xq.nap_tep_phan(b, 2, x2, v_ai); v_res := v_res || jsonb_build_object('phan_2', r2); end if;
    select * into b from xq.bai where ma_hv = v_hv;
    if xl is not null then r0 := xq.nap_tep_phan(b, 0, xl, v_ai); v_res := v_res || jsonb_build_object('phan_0', r0); end if;
    if 'nhan' in (coalesce(r1, ''), coalesce(r2, ''), coalesce(r0, '')) then return v_res || '{"ok": true}'::jsonb; end if;
    return xq.loi(409, case when x2 is null and xl is null then r1
                            else concat_ws('; ', 'Phần 1: ' || r1, 'Phần 2: ' || r2, 'Phần lý thuyết: ' || r0) end, v_res);
  end if;

  if v_lenh = 'xoa_bai_thu' then
    select coalesce(array_agg(b2.ma_hv order by b2.ma_hv), '{}'::text[]) into v_ds
      from xq.bai b2 join xq.thi_sinh t2 on t2.ma_hv = b2.ma_hv where t2.nhom = '0';
    if array_length(v_ds, 1) > 0 then
      perform xq.ghi('xoa_bai_thu', jsonb_build_object('ma_hv', to_jsonb(v_ds), 'ai', v_ai));
      delete from xq.token_ts where ma_hv = any (v_ds);
      delete from xq.yeu_cau where ma_hv = any (v_ds);
      delete from xq.bai where ma_hv = any (v_ds);
    end if;
    return jsonb_build_object('ok', true, 'so_bai', coalesce(array_length(v_ds, 1), 0));
  end if;

  return xq.loi(400, 'Lệnh không có');
end $$;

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
  insert into xq.dot (so, ten, nhom, de, cau, gio, loi, sha_de, sha_khoa, sha_cau, sha_khoa_cau, lt, sha_lt, sha_khoa_lt,
                      giay_lt, giay_phan_2, giay_lam)
  select x.so, x.ten, x.nhom, x.de, x.cau, x.gio, coalesce(x.loi, '[]'::jsonb), x.sha_de, x.sha_khoa, x.sha_cau, x.sha_khoa_cau,
         x.lt, x.sha_lt, x.sha_khoa_lt, x.giay_lt, x.giay_phan_2, x.giay_lam
    from jsonb_to_recordset(d -> 'dot') as x(so int, ten text, nhom text, de text, cau text, gio text, loi jsonb, sha_de text,
                                              sha_khoa text, sha_cau text, sha_khoa_cau text, lt text, sha_lt text, sha_khoa_lt text,
                                              giay_lt int, giay_phan_2 int, giay_lam int)
  on conflict (so) do update set ten = excluded.ten, nhom = excluded.nhom, de = excluded.de, cau = excluded.cau, gio = excluded.gio,
    loi = excluded.loi, sha_de = excluded.sha_de, sha_khoa = excluded.sha_khoa, sha_cau = excluded.sha_cau,
    sha_khoa_cau = excluded.sha_khoa_cau, lt = excluded.lt, sha_lt = excluded.sha_lt, sha_khoa_lt = excluded.sha_khoa_lt,
    giay_lt = excluded.giay_lt, giay_phan_2 = excluded.giay_phan_2, giay_lam = excluded.giay_lam;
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

-- ===== quyền (O0 3.3) =====
revoke execute on all functions in schema xq from public, anon, authenticated;
revoke execute on function public.ts_tt(jsonb), public.ts_goi(jsonb), public.ts_phim(text, text), public.ts_luu(jsonb),
  public.gt_tt(jsonb), public.gt_lenh(jsonb), public.ql_lenh(jsonb), public.cc_nap(jsonb) from public, anon, authenticated;
grant execute on function public.ts_tt(jsonb), public.ts_goi(jsonb), public.ts_phim(text, text), public.ts_luu(jsonb),
  public.gt_tt(jsonb), public.gt_lenh(jsonb), public.ql_lenh(jsonb) to anon;
grant execute on function public.cc_nap(jsonb) to service_role;
