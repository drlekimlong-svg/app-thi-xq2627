-- 0003: hàm nhân viên (gói O3): nv_vao, gt_*, ql_*. Chạy lại được nhiều lần. Cần 0001, 0002 trước.

-- ===== tiện ích =====
-- Kiểm phiên nhân viên (như can_nv): r_loi null là hợp lệ.
create or replace function xq.nv_kiem(p_token text, p_vai text, out r_vai text, out r_ten text, out r_loi jsonb)
language plpgsql stable set search_path = '' as $$
declare p xq.phien_nv;
begin
  select * into p from xq.phien_nv where token = coalesce(p_token, '') and het > xq.gio();
  if p.token is null then r_loi := xq.loi(401, 'Phiên đã hết, nhập lại PIN'); return; end if;
  r_vai := p.vai; r_ten := p.ten;
  if p.vai <> p_vai and p.vai <> 'quan_ly' then r_loi := xq.loi(403, 'Vai này không dùng lệnh đó'); end if;
end $$;

-- Quyền điều khiển (một máy giám thị tại một lúc). Trả lỗi hoặc null.
create or replace function xq.nhan_dk(p_token text) returns jsonb
language plpgsql set search_path = '' as $$
declare cur text;
begin
  select token into cur from xq.dieu_khien where id = 1;
  if cur is null or not exists (select 1 from xq.phien_nv where token = cur and het > xq.gio()) then
    insert into xq.dieu_khien (id, token) values (1, p_token) on conflict (id) do update set token = excluded.token;
  elsif cur <> p_token then
    return xq.loi(409, 'Máy giám thị khác đang điều khiển', '{"can_nhan_dk": true}'::jsonb);
  end if;
  return null;
end $$;

-- Số phút gia hạn (1..toi_da) đổi ra giây; null nếu sai.
create or replace function xq.phut(d jsonb, p_toi_da int) returns int
language sql immutable set search_path = '' as $$
  select case when xq.so(d -> 'phut') between 1 and p_toi_da then floor(xq.so(d -> 'phut') * 60)::int end
$$;

-- Gia hạn kèm hạn mà người bấm nhìn thấy (P6 B3). Trả lỗi hoặc null.
create or replace function xq.han_cu_loi(d jsonb, p_han double precision) returns jsonb
language sql immutable set search_path = '' as $$
  select case when xq.so(d -> 'han_cu') is null then xq.loi(400, 'Thiếu hạn hiện tại (han_cu); tải lại giao diện giám thị')
              when p_han is null or abs(xq.so(d -> 'han_cu') - p_han) > 0.01
                then xq.loi(409, 'Hạn đã đổi (có thể đã gia hạn rồi). Tải lại giao diện.', jsonb_build_object('han_hien_tai', p_han)) end
$$;

-- Gia hạn một bài lúc luc: 'han0' (đang lý thuyết, dời cả ba hạn), 'han' (đang phần 1, dời han và han2), 'han2' (chỉ han2).
create or replace function xq.loai_gia_han(b xq.bai, p_luc double precision) returns text
language sql immutable set search_path = '' as $$
  select case when b.han0 is not null and p_luc < b.han0 then 'han0' when p_luc < b.han then 'han' else 'han2' end
$$;

create or replace function xq.ap_gia_han(p_hv text, p_them int, p_loai text) returns void
language sql set search_path = '' as $$
  update xq.bai set gia_han = gia_han + p_them,
                    han0 = case when p_loai = 'han0' then han0 + p_them else han0 end,
                    han = case when p_loai in ('han0', 'han') then han + p_them else han end,
                    han2 = coalesce(han2, han) + p_them
   where ma_hv = p_hv
$$;

-- Hạn han2 + AH có vượt ngưỡng bài kéo dài không (ĐT3 3.3 mở rộng ở O0 15.3).
create or replace function xq.qua_nguong(p_han2 double precision, p_dot int, p_lt boolean) returns boolean
language sql stable set search_path = '' as $$
  select p_han2 + xq.an_han() > t.bat_dau + (case when p_lt then coalesce(bu.giay_lt, 0) else 0 end) + bu.giay_lam
                                + (case when d.cau is not null then bu.giay_phan_2 else 0 end) + 180
    from xq.dot_tt t join xq.dot d on d.so = t.so cross join xq.buoi bu where t.so = p_dot and bu.id = 1
$$;

-- Thay tra_loi trong sự kiện bằng "…" khi xem nhật ký.
create or replace function xq.che_nhat_ky(e jsonb) returns jsonb
language sql immutable set search_path = '' as $$
  select (case when e ? 'tra_loi' then e || '{"tra_loi": "…"}'::jsonb else e end)
         || case when jsonb_typeof(e -> 'p2') = 'object' then jsonb_build_object('p2', (e -> 'p2') - 'tra_loi') else '{}'::jsonb end
         || case when jsonb_typeof(e -> 'lt') = 'object' then jsonb_build_object('lt', (e -> 'lt') - 'tra_loi') else '{}'::jsonb end
$$;

-- ===== 6.1 nv_vao({vai, pin, ten}) -> {token, vai, ten} =====
create or replace function public.nv_vao(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; v_vai text; v_ip text; cho int; v_ten text; nv xq.nhan_vien; tk text;
begin
  perform xq.khoa_chung();
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  g := xq.gio();
  v_vai := d ->> 'vai';
  if v_vai in ('sua_phim', 'cham') then return xq.loi(400, 'Vai này chỉ dùng trên laptop'); end if;
  if v_vai is null or v_vai not in ('quan_ly', 'giam_thi') then return xq.loi(400, 'Vai không hợp lệ'); end if;
  v_ip := xq.ip();
  cho := xq.dem_sai_con('pin:' || v_ip);
  if cho > 0 then return xq.loi(429, format('Nhập sai PIN quá nhiều lần, chờ %s giây rồi thử lại', cho)); end if;
  v_ten := left(trim(coalesce(d ->> 'ten', '')), 40);
  select * into nv from xq.nhan_vien where vai = v_vai;
  if nv.vai is null or coalesce(d ->> 'pin', '') = '' or nv.pin_bam <> extensions.crypt(d ->> 'pin', nv.pin_bam) then
    perform xq.dem_sai_them('pin:' || v_ip, 5, 60);
    return xq.loi(403, 'Sai PIN');
  end if;
  perform xq.dem_sai_xoa('pin:' || v_ip);
  delete from xq.phien_nv where het <= g;
  tk := xq.ma_ngau_nhien(16);
  insert into xq.phien_nv (token, vai, ten, luc, het) values (tk, v_vai, coalesce(nullif(v_ten, ''), v_vai), g, g + 12 * 3600);
  return jsonb_build_object('token', tk, 'vai', v_vai, 'ten', coalesce(nullif(v_ten, ''), v_vai));
end $$;

-- ===== 6.2 gt_tt({token}) =====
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
      'han2', st.han2, 'han0', st.han0, 'gia_han', st.gia_han, 'giay_lam', bu.giay_lam, 'giay_lt', bu.giay_lt,
      'giay_phan_2', bu.giay_phan_2, 'an_han', bu.an_han_giay, 'lt_bat', st.lt_bat, 'co_lt', dt.lt is not null,
      'co_phan_2', dt.cau is not null);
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
      hanc := coalesce(b.han2, b.han);
      last_nhan := case when dtb.cau is not null then b.p2_nhan_cuoi else b.nhan_cuoi end;
      rtt := b.tt;
      if b.tt = 'dang_lam' and g > hanc then rtt := case when last_nhan then 'da_nhan_cuoi' else 'het_gio' end; end if;
      roi_t := b.roi_giay + case when b.roi_tu is not null then g - b.roi_tu else 0 end;
      ph := xq.phan_hien(b, g);
      rw := rw || jsonb_build_object('tt', rtt, 'ma_hv', b.ma_hv, 'dot', b.dot,
        'ho_ten', (select ho_ten from xq.thi_sinh where ma_hv = b.ma_hv),
        'pb', b.pb, 'pb2', b.p2_pb, 'pb0', b.p0_pb, 'nhan_luc', b.nhan_luc, 'han', b.han, 'han2', b.han2, 'han0', b.han0,
        'gia_han', b.gia_han, 'phan', case when ph = '0'::jsonb then '"LT"'::jsonb else ph end,
        'nhan_cuoi2', b.p2_nhan_cuoi, 'san_sang', b.san_sang_luc is not null, 'keo_dai', b.keo_dai,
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
           'han2', coalesce(bb.han2, bb.han)) order by bb.may), '[]'::jsonb) into v_kd
    from xq.bai bb left join xq.thi_sinh ts on ts.ma_hv = bb.ma_hv where bb.keo_dai and bb.tt = 'dang_lam';
  return jsonb_build_object('gio', g, 'buoi', bu.ma_buoi, 'dot_hien', hien, 'dots', dots, 'luoi', luoi, 'yeu_cau', v_yc,
    'chua_vao', v_chua_vao, 'dk', jsonb_build_object('ai', dk_ai, 'la_toi', dk_tok is not distinct from (d ->> 'token')),
    'san_sang', v_san, 'nguong_roi_giay', bu.nguong_roi_giay, 'keo_dai', v_kd);
end $$;

-- ===== 6.3 gt_lenh({token, lenh, ...}) =====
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
      v_err := xq.han_cu_loi(d, coalesce(st.han2, st.han));
      if v_err is not null then return v_err; end if;
      select coalesce(jsonb_agg(bb.ma_hv order by bb.ma_hv) filter (where xq.loai_gia_han(bb, g) = 'han2'), '[]'::jsonb),
             coalesce(jsonb_agg(bb.ma_hv order by bb.ma_hv) filter (where xq.loai_gia_han(bb, g) = 'han0'), '[]'::jsonb)
        into v_chi2, v_ca0 from xq.bai bb where bb.dot = k and bb.tt = 'dang_lam';
      perform xq.ghi('gia_han_dot', jsonb_build_object('dot', k, 'them', them, 'ly_do', left(v_ly, 200), 'ai', v_ai,
                                                        'chi_han2', v_chi2, 'ca_han0', v_ca0));
      for r in select bb.ma_hv, xq.loai_gia_han(bb, g) loai from xq.bai bb where bb.dot = k and bb.tt = 'dang_lam' loop
        perform xq.ap_gia_han(r.ma_hv, them, r.loai);
      end loop;
      update xq.dot_tt set gia_han = gia_han + them,
             han0 = case when han0 is not null and g < han0 then han0 + them else han0 end,
             han = case when g < han then han + them else han end,
             han2 = coalesce(han2, han) + them
       where so = k returning han2 into nh;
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
      v_han0 := case when st.lt_bat then xq.r3(g + bu.giay_lt) end;
      v_han := xq.r3(coalesce(v_han0, g) + bu.giay_lam);
      v_han2 := xq.r3(v_han + case when dt.cau is not null then bu.giay_phan_2 else 0 end);
      e := xq.ghi('bat_dau', jsonb_build_object('dot', k, 'han0', v_han0, 'han', v_han, 'han2', v_han2, 'ai', v_ai));
      update xq.dot_tt set tt = 'dang_lam', bat_dau = (e ->> 'luc')::double precision, han0 = v_han0, han = v_han, han2 = v_han2 where so = k;
      update xq.bai set tt = 'dang_lam', han0 = v_han0, han = v_han, han2 = v_han2 where dot = k and tt = 'da_vao';
      return '{"ok": true}'::jsonb;
    end if;

    -- khoa_dot (ĐT3 3.4)
    select b2.may, coalesce(b2.han2, b2.han) + ah into v_may, v_gh from xq.bai b2
     where b2.dot = k and b2.tt = 'dang_lam' and g <= coalesce(b2.han2, b2.han) + ah and b2.may <> all (bu.may_du_phong)
     order by 2 desc limit 1;
    if v_may is not null then
      return xq.loi(409, format('Máy %s còn làm tới %s. Đổi người này sang máy dự phòng rồi khóa đợt', v_may,
                                to_char(to_timestamp(v_gh) at time zone 'Asia/Ho_Chi_Minh', 'HH24:MI:SS')),
                    jsonb_build_object('con_giay', floor(v_gh - g)::int + 1, 'may', v_may));
    end if;
    select coalesce(jsonb_agg(jsonb_build_object('may', b2.may, 'ma_hv', b2.ma_hv, 'ho_ten', ts.ho_ten, 'han2', coalesce(b2.han2, b2.han))
                              order by b2.may), '[]'::jsonb),
           coalesce(array_agg(b2.ma_hv order by b2.ma_hv), '{}'::text[])
      into v_kd, v_kd_hv from xq.bai b2 left join xq.thi_sinh ts on ts.ma_hv = b2.ma_hv
     where b2.dot = k and b2.tt = 'dang_lam' and g <= coalesce(b2.han2, b2.han) + ah and b2.may = any (bu.may_du_phong);
    if jsonb_array_length(v_kd) > 0 and d -> 'xac_nhan_keo_dai' is distinct from 'true'::jsonb then
      return xq.loi(409, 'Còn bài đang làm ở máy dự phòng, sẽ được giữ lại làm tiếp. Xác nhận rồi khóa đợt.',
                    jsonb_build_object('keo_dai', v_kd, 'can_xac_nhan', true));
    end if;
    select coalesce(array_agg(b2.may order by b2.may), '{}'::text[]) into v_chua from xq.bai b2 join xq.dot dd on dd.so = b2.dot
     where b2.dot = k and b2.tt = 'dang_lam' and not (b2.ma_hv = any (v_kd_hv))
       and not coalesce(case when dd.cau is not null then b2.p2_nhan_cuoi else b2.nhan_cuoi end, false);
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
          v_han0 := case when st.han0 is not null then xq.r3(g + bu.giay_lt) end;
          v_han := xq.r3(coalesce(v_han0, g) + bu.giay_lam);
          v_han2 := xq.r3(v_han + case when dt.cau is not null then bu.giay_phan_2 else 0 end);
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
    if b.ma_hv is null or b.tt <> 'dang_lam' or g > coalesce(b.han2, b.han) + ah then
      return xq.loi(409, 'Bài này không còn gia hạn được');
    end if;
    them := xq.phut(d, 10);
    if them is null then return xq.loi(400, 'Số phút gia hạn từ 1 đến 10'); end if;
    v_ly := trim(coalesce(d ->> 'ly_do', ''));
    if v_ly = '' then return xq.loi(400, 'Nhập lý do gia hạn'); end if;
    v_err := xq.han_cu_loi(d, coalesce(b.han2, b.han));
    if v_err is not null then return v_err; end if;
    v_loai := xq.loai_gia_han(b, g);
    perform xq.ghi(case when v_loai = 'han2' then 'gia_han2' else 'gia_han' end,
                   jsonb_build_object('ma_hv', b.ma_hv, 'them', them, 'ly_do', left(v_ly, 200), 'ai', v_ai));
    perform xq.ap_gia_han(b.ma_hv, them, v_loai);
    select * into b from xq.bai where ma_hv = b.ma_hv;
    return jsonb_build_object('ok', true, 'qua_phut_21', coalesce(xq.qua_nguong(coalesce(b.han2, b.han), b.dot, b.han0 is not null), false));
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

-- ===== 6.4 ql_tt, ql_den_muon, ql_danh_sach, ql_nhat_ky =====
create or replace function public.ql_tt(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare nv record; bu xq.buoi; v_dots jsonb; v_loi jsonb;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  select * into nv from xq.nv_kiem(d ->> 'token', 'quan_ly');
  if nv.r_loi is not null then return nv.r_loi; end if;
  select * into bu from xq.buoi where id = 1;
  select coalesce(jsonb_agg(jsonb_build_object('so', dd.so, 'ten', coalesce(dd.ten, 'Đợt ' || dd.so), 'de', dd.de, 'cau', dd.cau, 'lt', dd.lt,
      'lt_bat', coalesce(t.lt_bat, false), 'trang_thai', coalesce(t.tt, 'chua_mo'), 'bat_dau', t.bat_dau, 'khoa_luc', t.khoa_luc,
      'so_bai', (select count(*) from xq.bai b left join xq.thi_sinh ts on ts.ma_hv = b.ma_hv where b.dot = dd.so and coalesce(ts.nhom, '') <> '0'),
      'so_muon', (select count(*) from xq.den_muon dm join xq.bai b on b.ma_hv = dm.ma_hv left join xq.thi_sinh ts on ts.ma_hv = b.ma_hv
                   where b.dot = dd.so and dm.duyet is null and coalesce(ts.nhom, '') <> '0')) order by dd.so), '[]'::jsonb)
    into v_dots from xq.dot dd left join xq.dot_tt t on t.so = dd.so;
  select coalesce(jsonb_agg(distinct x), '[]'::jsonb) into v_loi
    from (select jsonb_array_elements(bu.loi_chung) x union all select jsonb_array_elements(loi) from xq.dot) q;
  return jsonb_build_object('gio', xq.gio(), 'loi', v_loi, 'canh_bao', bu.canh_bao, 'dots', v_dots,
    'so_bai', (select count(*) from xq.bai b left join xq.thi_sinh ts on ts.ma_hv = b.ma_hv where coalesce(ts.nhom, '') <> '0'),
    'so_den_muon', (select count(*) from xq.den_muon where duyet is null),
    'n_nhat_ky', (select coalesce(max(n), 0) from xq.su_kien));
end $$;

create or replace function public.ql_den_muon(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare nv record; ah int := xq.an_han();
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  perform xq.tick();
  select * into nv from xq.nv_kiem(d ->> 'token', 'quan_ly');
  if nv.r_loi is not null then return nv.r_loi; end if;
  return jsonb_build_object('ds', coalesce((
    select jsonb_agg(jsonb_build_object('ma_hv', q.ma_hv, 'may', coalesce(q.may, q.may_cu), 'dot', q.dot, 'phan', q.phan, 'pb', q.pb,
             'luc', q.luc, 'mat_tu', q.mat_tu, 'so_cu', q.so_cu,
             'pb_dang_co', case q.phan when 0 then q.p0_pb when 2 then q.p2_pb else q.pb_bai end,
             'tre_giay', round((q.luc - (xq.han_p(q.b, q.phan) + ah))::numeric, 1)) order by q.luc)
      from (select distinct on (dm.ma_hv, dm.phan) dm.ma_hv, dm.phan, dm.pb, dm.luc, dm.mat_tu, b.may, b.may_cu, b.dot, b.p0_pb, b.p2_pb,
                   b.pb pb_bai, b as b,
                   (select count(*) - 1 from xq.den_muon x where x.ma_hv = dm.ma_hv and x.phan = dm.phan and x.duyet is null) so_cu
              from xq.den_muon dm join xq.bai b on b.ma_hv = dm.ma_hv left join xq.thi_sinh ts on ts.ma_hv = b.ma_hv
             where dm.duyet is null and coalesce(ts.nhom, '') <> '0'
             order by dm.ma_hv, dm.phan, dm.pb desc) q), '[]'::jsonb));
end $$;

create or replace function public.ql_danh_sach(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare nv record;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  select * into nv from xq.nv_kiem(d ->> 'token', 'quan_ly');
  if nv.r_loi is not null then return nv.r_loi; end if;
  return jsonb_build_object('nhom', d -> 'nhom', 'ds', coalesce((
    select jsonb_agg(jsonb_build_object('may', t.may, 'ma_hv', t.ma_hv, 'ho_ten', t.ho_ten) order by t.may)
      from xq.thi_sinh t where t.nhom = (d ->> 'nhom')), '[]'::jsonb));
end $$;

create or replace function public.ql_nhat_ky(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare nv record; v_tu bigint;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  select * into nv from xq.nv_kiem(d ->> 'token', 'quan_ly');
  if nv.r_loi is not null then return nv.r_loi; end if;
  v_tu := coalesce(xq.nguyen(d -> 'tu', 0, 1000000000000), 0);
  return jsonb_build_object('dong', coalesce((select jsonb_agg(xq.che_nhat_ky(q.e) order by q.n)
                                                from (select n, e from xq.su_kien where n > v_tu order by n limit 200) q), '[]'::jsonb),
                            'tong', (select coalesce(max(n), 0) from xq.su_kien));
end $$;

-- ===== 6.5 ql_lenh (chỉ quan_ly) =====
-- Nhận một phần của tệp xuất: trả 'nhan' hoặc câu lý do. Gọi khi đang giữ khóa chung.
create or replace function xq.nap_tep_phan(p_b xq.bai, p_p int, x jsonb, p_ai text) returns text
language plpgsql set search_path = '' as $$
declare dt xq.dot; v_pb int; v_luc double precision; v_tl jsonb; v_loi text; j jsonb := to_jsonb(p_b);
        pre text := case p_p when 0 then 'p0_' when 2 then 'p2_' else '' end; han_p double precision; e jsonb;
begin
  select * into dt from xq.dot where so = p_b.dot;
  if p_p = 0 and p_b.han0 is null then return 'Đợt này không có phần lý thuyết'; end if;
  if p_p = 2 and dt.cau is null then return 'Đợt này không có phần 2'; end if;
  han_p := xq.han_p(p_b, p_p);
  v_luc := xq.so(x -> 'luc_uoc');
  if v_luc is null or v_luc > han_p then
    return case when p_p = 1 then 'Tệp được lưu sau hạn của bài, không nhận. Dùng mở lại bài hoặc duyệt bản đến muộn.'
                else 'Tệp được lưu sau hạn của phần này, không nhận. Dùng mở lại bài hoặc duyệt bản đến muộn.' end;
  end if;
  v_pb := xq.nguyen(x -> 'pb', 1, 100000);
  if v_pb is null or v_pb <= (j ->> (pre || 'pb'))::int then return 'Bản trong tệp không mới hơn bản đang có'; end if;
  if p_p = 1 then select k.sach, k.loi into v_tl, v_loi from xq.kiem_tra_loi(x -> 'tra_loi', p_b.de) k;
  elsif p_p = 2 then select k.sach, k.loi into v_tl, v_loi from xq.kiem_tra_loi2(x -> 'tra_loi', dt.cau) k;
  else select k.sach, k.loi into v_tl, v_loi from xq.kiem_tra_loi_lt(x -> 'tra_loi', dt.lt) k; end if;
  if v_loi is not null then return v_loi; end if;
  e := xq.ghi(case p_p when 0 then 'nap_tep_bai_lt' when 2 then 'nap_tep_bai2' else 'nap_tep_bai' end,
              jsonb_build_object('ma_hv', p_b.ma_hv, 'pb', v_pb, 'tra_loi', v_tl, 'luc_uoc', v_luc, 'cuoi', true));
  perform xq.ap_luu(p_b.ma_hv, p_p, v_pb, v_tl, v_luc, true, (e ->> 'luc')::double precision);
  return 'nhan';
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
    h1 := xq.r3(base + 60 * p1);
    h2 := xq.r3(h1 + case when dt.cau is not null then 60 * p2 else 0 end);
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

-- ===== quyền (O0 3.3) =====
revoke execute on all functions in schema xq from public, anon, authenticated;
revoke execute on function public.nv_vao(jsonb), public.gt_tt(jsonb), public.gt_lenh(jsonb), public.ql_tt(jsonb),
  public.ql_den_muon(jsonb), public.ql_danh_sach(jsonb), public.ql_nhat_ky(jsonb), public.ql_lenh(jsonb)
  from public, anon, authenticated;
grant execute on function public.nv_vao(jsonb), public.gt_tt(jsonb), public.gt_lenh(jsonb), public.ql_tt(jsonb),
  public.ql_den_muon(jsonb), public.ql_danh_sach(jsonb), public.ql_nhat_ky(jsonb), public.ql_lenh(jsonb)
  to anon;
