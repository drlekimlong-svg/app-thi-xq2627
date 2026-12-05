-- 0006: ts_tt (không token) trả thêm may_thi, may_du_phong, may_dang_dung cho trang chọn máy (index.html).
-- Thân hàm chép nguyên từ 0005_thu_tu.sql, chỉ đổi nhánh không token. Chạy sau 0005.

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

revoke execute on function public.ts_tt(jsonb) from public, anon, authenticated;
grant execute on function public.ts_tt(jsonb) to anon;
