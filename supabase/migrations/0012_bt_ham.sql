-- 0012: hàm công khai của bài tập về nhà (DAC_TA_BAI_TAP_VE_NHA_v0.2.md mục 3, 4). Chạy sau 0011. Chạy lại được.
-- Lỗi nghiệp vụ trả trong JSON {ma, loi} (HTTP 200); riêng bt_phim dùng mã HTTP như th_phim.
-- Đáp án (bt.bai_tap.kin) và phim chú thích chỉ ra qua bt_gui, bt_dap_an, bt_phim(…, 'chu_thich') khi bt.duoc_xem().
-- bt_tt là hàm trạng thái: luôn trả giai_doan (kể cả chua_nap, dong) để trang hiện đúng giao diện; các hàm học viên khác trả 423/410.

-- ===== phụ trợ =====
create or replace function bt.gd_loi(gd text) returns jsonb
language sql stable set search_path = '' as $$
  select case gd when 'chua_nap' then xq.loi(423, 'Chưa có bài tập về nhà')
                 when 'dong' then xq.loi(410, 'Bài tập về nhà đã đóng') end
$$;

-- "20:30 ngày 15/12" theo giờ Việt Nam
create or replace function bt.gio_chu(p double precision) returns text
language sql stable set search_path = '' as $$
  select to_char(to_timestamp(p) at time zone 'Asia/Ho_Chi_Minh', 'HH24:MI "ngày" DD/MM')
$$;

create or replace function bt.duoc_xem(p_hv text, p_ma text, gd text) returns boolean
language sql stable set search_path = '' as $$
  select gd = 'het_han' or exists (select 1 from bt.bai x where x.ma_hv = p_hv and x.ma = p_ma and x.gui_luc is not null)
$$;

create or replace function bt.tt_bai(b bt.bai, gd text) returns text
language sql stable set search_path = '' as $$
  select case when b.gui_luc is not null then 'da_gui'
              when gd in ('het_han', 'dong') then 'het_han'
              when b.ma_hv is null then 'chua_lam'
              else 'dang_lam' end
$$;

-- Kiểm tra_loi theo cau_hinh.buoc (mục 4.1). Trả null nếu đúng, chữ lỗi nếu sai.
create or replace function bt.kiem_tl(p_tl jsonb, p_buoc jsonb) returns text
language plpgsql stable set search_path = '' as $$
declare k text; v jsonb; td int;
begin
  if jsonb_typeof(p_tl) is distinct from 'object' then return 'Bài sai khuôn: bài làm không phải đối tượng'; end if;
  for k, v in select key, value from jsonb_each(p_tl) loop
    select (b ->> 'toi_da')::int into td from jsonb_array_elements(p_buoc) b where b ->> 'id' = k;
    if td is null then return format('Bài sai khuôn: %s, không có bước này', k); end if;
    if jsonb_typeof(v) <> 'string' then return format('Bài sai khuôn: %s, không phải chữ', k); end if;
    if char_length(v #>> '{}') > td then return format('Bài sai khuôn: %s, quá %s ký tự', k, td); end if;
  end loop;
  return null;
end $$;

-- Kiểm vào (bt_vao, bt_xac_nhan). Trả {ma_hv, ho_ten} hoặc lỗi {ma, loi}.
create or replace function bt.kiem_vao(d jsonb) returns jsonb
language plpgsql set search_path = '' as $$
declare gd text; c bt.cau_hinh; v_ip text; cho int; v_hv text; hv bt.hoc_vien;
begin
  gd := bt.giai_doan();
  if gd in ('chua_nap', 'dong') then return bt.gd_loi(gd); end if;
  select * into c from bt.cau_hinh where id = 1;
  if gd = 'chua_mo' then return xq.loi(423, 'Bài tập về nhà mở lúc ' || bt.gio_chu(c.mo)); end if;
  v_ip := xq.ip();
  cho := bt.dem_sai_con('ip:' || v_ip);
  if cho > 0 then return xq.loi(429, format('Nhập sai nhiều lần, chờ %s giây rồi thử lại', cho)); end if;
  v_hv := upper(trim(coalesce(d ->> 'ma_hv', '')));
  select * into hv from bt.hoc_vien where ma_hv = v_hv;
  if v_hv = '' or hv.ma_hv is null then
    perform bt.dem_sai_them('ip:' || v_ip, 30, 60);
    return xq.loi(404, 'Không có mã học viên này');
  end if;
  cho := bt.dem_sai_con('vao:' || v_hv);
  if cho > 0 then return xq.loi(429, format('Nhập sai mã bài tập nhiều lần, chờ %s giây rồi thử lại', cho)); end if;
  if c.ma_bt is null or coalesce(d ->> 'ma_bt', '') is distinct from c.ma_bt then
    perform bt.dem_sai_them('vao:' || v_hv, 10, 30);
    perform bt.dem_sai_them('ip:' || v_ip, 30, 60);
    return xq.loi(403, 'Mã bài tập chưa đúng');
  end if;
  perform bt.dem_sai_xoa('vao:' || v_hv);
  return jsonb_build_object('ma_hv', hv.ma_hv, 'ho_ten', hv.ho_ten);
end $$;

-- ===== học viên =====
create or replace function public.bt_tt(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; gd text; c bt.cau_hinh; tk bt.token; r jsonb;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  g := bt.gio(); gd := bt.giai_doan();
  select * into c from bt.cau_hinh where id = 1;
  r := jsonb_build_object('gio', g, 'giai_doan', gd, 'mo', c.mo, 'han', c.han, 'xem_den', c.xem_den);
  if coalesce(d ->> 'token', '') = '' or gd in ('chua_nap', 'dong') then return r; end if;
  select * into tk from bt.token t where t.token = d ->> 'token';
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  return r || jsonb_build_object(
    'ma_hv', tk.ma_hv,
    'ho_ten', (select h.ho_ten from bt.hoc_vien h where h.ma_hv = tk.ma_hv),
    'bai', coalesce((select jsonb_agg(jsonb_build_object('ma', p.ma, 'thu_tu', p.thu_tu, 'tieu_de', p.cong ->> 'tieu_de',
                                                        'tt', bt.tt_bai(x, gd), 'pb', x.pb, 'luu_luc', x.luu_luc, 'gui_luc', x.gui_luc)
                                      order by p.thu_tu, p.ma)
                       from bt.bai_tap p left join bt.bai x on x.ma = p.ma and x.ma_hv = tk.ma_hv), '[]'::jsonb));
end $$;

create or replace function public.bt_vao(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r jsonb;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  r := bt.kiem_vao(d);
  if r ? 'ma' then return r; end if;
  return jsonb_build_object('ma_hv', r -> 'ma_hv', 'ho_ten', r -> 'ho_ten');   -- không cấp token
end $$;

create or replace function public.bt_xac_nhan(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r jsonb; v_tb text; tk text;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  r := bt.kiem_vao(d);
  if r ? 'ma' then return r; end if;
  v_tb := case when coalesce(d ->> 'thiet_bi', '') ~ '^[0-9a-f]{16}$' then d ->> 'thiet_bi' end;
  tk := xq.ma_ngau_nhien(16);
  insert into bt.token (token, ma_hv, thiet_bi, luc) values (tk, r ->> 'ma_hv', v_tb, bt.gio());   -- không ngắt token cũ
  return jsonb_build_object('token', tk, 'ma_hv', r -> 'ma_hv', 'ho_ten', r -> 'ho_ten');
end $$;

create or replace function public.bt_goi(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare gd text; tk bt.token;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  gd := bt.giai_doan();
  if gd in ('chua_nap', 'dong') then return bt.gd_loi(gd); end if;
  select * into tk from bt.token t where t.token = coalesce(d ->> 'token', '');
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  return jsonb_build_object(
    'buoc', (select c.buoc from bt.cau_hinh c where c.id = 1),
    'bai_tap', coalesce((select jsonb_agg(jsonb_build_object('ma', p.ma, 'thu_tu', p.thu_tu, 'tieu_de', p.cong ->> 'tieu_de',
                                                            'tinh_huong', p.cong ->> 'tinh_huong',
                                                            'rong', (p.cong ->> 'rong')::int, 'cao', (p.cong ->> 'cao')::int)
                                          order by p.thu_tu, p.ma) from bt.bai_tap p), '[]'::jsonb),
    'bai', coalesce((select jsonb_object_agg(x.ma, jsonb_build_object('pb', x.pb, 'tra_loi', x.tra_loi, 'luu_luc', x.luu_luc,
                                                                      'gui_luc', x.gui_luc, 'tu_danh_gia', x.tu_danh_gia))
                       from bt.bai x where x.ma_hv = tk.ma_hv), '{}'::jsonb));
end $$;

-- Gọi POST rpc/bt_phim thân {token, ma, loai} với Accept: application/octet-stream. loai: 'goc' | 'chu_thich'.
create or replace function public.bt_phim(token text, ma text, loai text) returns public."application/octet-stream"
language plpgsql security definer set search_path = '' as $$
declare gd text; tk bt.token; p bt.bai_tap; v_du bytea;
begin
  gd := bt.giai_doan();
  if gd = 'dong' then raise sqlstate 'PT410' using message = 'Bài tập về nhà đã đóng'; end if;
  select * into tk from bt.token t where t.token = coalesce(bt_phim.token, '');
  if tk.token is null then raise sqlstate 'PT401' using message = 'Phiên không còn, nhập lại mã'; end if;
  select * into p from bt.bai_tap x where x.ma = bt_phim.ma;
  if p.ma is null or coalesce(bt_phim.loai, '') not in ('goc', 'chu_thich') then
    raise sqlstate 'PT404' using message = 'Không có phim này';
  end if;
  if bt_phim.loai = 'chu_thich' and not bt.duoc_xem(tk.ma_hv, p.ma, gd) then
    raise sqlstate 'PT423' using message = 'Gửi bài để xem phim có chú thích';
  end if;
  select a.du_lieu into v_du from bt.anh a where a.ten = case when bt_phim.loai = 'goc' then p.anh else p.anh_chu_thich end;
  if v_du is null then raise sqlstate 'PT404' using message = 'Không có phim này'; end if;
  return v_du;
end $$;

create or replace function public.bt_luu(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; gd text; tk bt.token; c bt.cau_hinh; x bt.bai; v_ma text; v_pb int; v_loi text;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  g := bt.gio(); gd := bt.giai_doan();
  if gd in ('chua_nap', 'dong') then return bt.gd_loi(gd); end if;
  select * into tk from bt.token t where t.token = coalesce(d ->> 'token', '');
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  v_ma := coalesce(d ->> 'ma', '');
  if not exists (select 1 from bt.bai_tap p where p.ma = v_ma) then return xq.loi(404, 'Không có bài này'); end if;
  if jsonb_typeof(d -> 'pb') is distinct from 'number' then return xq.loi(400, 'Thiếu pb'); end if;
  v_pb := (d ->> 'pb')::numeric::int;
  perform pg_advisory_xact_lock(hashtext('bt:' || tk.ma_hv || ':' || v_ma));   -- lưu và gửi cùng bài chạy lần lượt
  select * into x from bt.bai b where b.ma_hv = tk.ma_hv and b.ma = v_ma;
  if x.gui_luc is not null then return xq.loi(409, 'Bài đã gửi, không sửa được nữa'); end if;
  if gd <> 'mo' then return xq.loi(423, 'Đã hết hạn gửi'); end if;
  select * into c from bt.cau_hinh where id = 1;
  v_loi := bt.kiem_tl(coalesce(d -> 'tra_loi', '{}'::jsonb), c.buoc);
  if v_loi is not null then return xq.loi(400, v_loi); end if;
  insert into bt.bai (ma_hv, ma, pb, tra_loi, luu_luc, thiet_bi)
  values (tk.ma_hv, v_ma, v_pb, coalesce(d -> 'tra_loi', '{}'::jsonb), g, tk.thiet_bi)
  on conflict (ma_hv, ma) do update
    set pb = excluded.pb, tra_loi = excluded.tra_loi, luu_luc = excluded.luu_luc, thiet_bi = excluded.thiet_bi
    where bt.bai.pb < excluded.pb;   -- bản cũ hơn bản đã nhận: không ghi đè, không báo lỗi
  return (select jsonb_build_object('pb_nhan', b.pb, 'luu_luc', b.luu_luc) from bt.bai b where b.ma_hv = tk.ma_hv and b.ma = v_ma);
end $$;

create or replace function public.bt_gui(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; gd text; tk bt.token; c bt.cau_hinh; x bt.bai; p bt.bai_tap; v_ma text; v_pb int; v_tl jsonb; v_loi text;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  g := bt.gio(); gd := bt.giai_doan();
  if gd in ('chua_nap', 'dong') then return bt.gd_loi(gd); end if;
  select * into tk from bt.token t where t.token = coalesce(d ->> 'token', '');
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  v_ma := coalesce(d ->> 'ma', '');
  select * into p from bt.bai_tap b where b.ma = v_ma;
  if p.ma is null then return xq.loi(404, 'Không có bài này'); end if;
  perform pg_advisory_xact_lock(hashtext('bt:' || tk.ma_hv || ':' || v_ma));
  select * into x from bt.bai b where b.ma_hv = tk.ma_hv and b.ma = v_ma;
  if x.gui_luc is null then
    if gd <> 'mo' then return xq.loi(423, 'Đã hết hạn gửi'); end if;
    v_pb := case when jsonb_typeof(d -> 'pb') = 'number' then (d ->> 'pb')::numeric::int else 0 end;
    if x.ma_hv is null or v_pb > x.pb then   -- bản gửi kèm mới hơn bản đã nhận: ghi bản gửi kèm
      v_tl := coalesce(d -> 'tra_loi', '{}'::jsonb);
      select * into c from bt.cau_hinh where id = 1;
      v_loi := bt.kiem_tl(v_tl, c.buoc);
      if v_loi is not null then return xq.loi(400, v_loi); end if;
      insert into bt.bai (ma_hv, ma, pb, tra_loi, luu_luc, thiet_bi) values (tk.ma_hv, v_ma, v_pb, v_tl, g, tk.thiet_bi)
      on conflict (ma_hv, ma) do update
        set pb = excluded.pb, tra_loi = excluded.tra_loi, luu_luc = excluded.luu_luc, thiet_bi = excluded.thiet_bi;
    end if;
    update bt.bai b set gui_luc = g where b.ma_hv = tk.ma_hv and b.ma = v_ma;
    select * into x from bt.bai b where b.ma_hv = tk.ma_hv and b.ma = v_ma;
  end if;
  -- đã gửi (lần này hay trước đó): trả bài thật sự đã gửi và đáp án
  return jsonb_build_object('gui_luc', x.gui_luc, 'bai', jsonb_build_object('pb', x.pb, 'tra_loi', x.tra_loi), 'dap_an', p.kin);
end $$;

create or replace function public.bt_dap_an(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare gd text; tk bt.token; p bt.bai_tap; x bt.bai;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  gd := bt.giai_doan();
  if gd in ('chua_nap', 'dong') then return bt.gd_loi(gd); end if;
  select * into tk from bt.token t where t.token = coalesce(d ->> 'token', '');
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  select * into p from bt.bai_tap b where b.ma = coalesce(d ->> 'ma', '');
  if p.ma is null then return xq.loi(404, 'Không có bài này'); end if;
  if not bt.duoc_xem(tk.ma_hv, p.ma, gd) then return xq.loi(423, 'Gửi bài để xem đáp án'); end if;
  select * into x from bt.bai b where b.ma_hv = tk.ma_hv and b.ma = p.ma;
  return jsonb_build_object('dap_an', p.kin,
    'bai', case when x.ma_hv is null then null
                else jsonb_build_object('pb', x.pb, 'tra_loi', x.tra_loi, 'gui_luc', x.gui_luc, 'tu_danh_gia', x.tu_danh_gia) end);
end $$;

create or replace function public.bt_tu_danh_gia(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare g double precision; gd text; tk bt.token; p bt.bai_tap; c bt.cau_hinh; k text; v jsonb;
begin
  if octet_length(coalesce(d, '{}'::jsonb)::text) > 65536 then return xq.loi(413, 'Dữ liệu quá lớn'); end if;
  g := bt.gio(); gd := bt.giai_doan();
  if gd in ('chua_nap', 'dong') then return bt.gd_loi(gd); end if;
  select * into tk from bt.token t where t.token = coalesce(d ->> 'token', '');
  if tk.token is null then return xq.loi(401, 'Phiên không còn, nhập lại mã'); end if;
  select * into p from bt.bai_tap b where b.ma = coalesce(d ->> 'ma', '');
  if p.ma is null then return xq.loi(404, 'Không có bài này'); end if;
  if not bt.duoc_xem(tk.ma_hv, p.ma, gd) then return xq.loi(423, 'Gửi bài để xem đáp án'); end if;
  if jsonb_typeof(d -> 'danh_gia') is distinct from 'object' then return xq.loi(400, 'Thiếu danh_gia'); end if;
  select * into c from bt.cau_hinh where id = 1;
  for k, v in select key, value from jsonb_each(d -> 'danh_gia') loop
    if not exists (select 1 from jsonb_array_elements(c.buoc) b where b ->> 'id' = k) then
      return xq.loi(400, format('Không có bước %s', k));
    end if;
    if jsonb_typeof(v) <> 'string' or (v #>> '{}') not in ('khop', 'mot_phan', 'chua_khop') then
      return xq.loi(400, format('Đánh giá bước %s không hợp lệ', k));
    end if;
  end loop;
  insert into bt.bai (ma_hv, ma, pb, tra_loi, tu_danh_gia, danh_gia_luc, thiet_bi)
  values (tk.ma_hv, p.ma, 0, '{}'::jsonb, d -> 'danh_gia', g, tk.thiet_bi)   -- người vào sau hạn, chưa có bài: tạo dòng
  on conflict (ma_hv, ma) do update set tu_danh_gia = excluded.tu_danh_gia, danh_gia_luc = excluded.danh_gia_luc;
  return jsonb_build_object('ok', true, 'danh_gia_luc', g);
end $$;

-- ===== laptop (chỉ khóa bí mật) =====
-- d: {cau_hinh: {mo, han, xem_den, an_han_giay, buoc}, bai_tap: [{ma, thu_tu, cong, anh, kin, anh_chu_thich}], hoc_vien: [{ma_hv, ho_ten}], ep}
create or replace function public.cc_bt_nap(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare ch jsonb; x jsonb; v_ma text; cb jsonb := '[]'; ids_moi text[]; ids_cu text[]; ma_moi text[]; ma_hv_moi text[]; n_giu int;
begin
  perform pg_advisory_xact_lock(26272);
  ch := d -> 'cau_hinh';
  if jsonb_typeof(ch) is distinct from 'object' or jsonb_typeof(ch -> 'buoc') is distinct from 'array'
     or jsonb_typeof(ch -> 'mo') is distinct from 'number' or jsonb_typeof(ch -> 'han') is distinct from 'number'
     or jsonb_typeof(ch -> 'xem_den') is distinct from 'number' then
    return xq.loi(400, 'Thiếu cau_hinh (mo, han, xem_den, buoc)');
  end if;
  if not ((ch ->> 'mo')::double precision < (ch ->> 'han')::double precision
          and (ch ->> 'han')::double precision < (ch ->> 'xem_den')::double precision) then
    return xq.loi(400, 'Cần mo < han < xem_den');
  end if;
  if jsonb_typeof(d -> 'bai_tap') is distinct from 'array' or jsonb_typeof(d -> 'hoc_vien') is distinct from 'array' then
    return xq.loi(400, 'Thiếu bai_tap hay hoc_vien');
  end if;
  -- kiểm bước
  ids_moi := array(select b ->> 'id' from jsonb_array_elements(ch -> 'buoc') b);
  if coalesce(array_length(ids_moi, 1), 0) = 0
     or exists (select 1 from jsonb_array_elements(ch -> 'buoc') b
                 where coalesce(b ->> 'id', '') = '' or jsonb_typeof(b -> 'toi_da') is distinct from 'number'
                    or (b ->> 'toi_da')::int not between 1 and 2000)
     or (select count(distinct u) from unnest(ids_moi) u) <> array_length(ids_moi, 1) then
    return xq.loi(400, 'buoc sai khuôn (id rỗng hay trùng, toi_da ngoài 1–2000)');
  end if;
  -- kiểm bài
  for x in select value from jsonb_array_elements(d -> 'bai_tap') loop
    if coalesce(x ->> 'ma', '') !~ '^BT[0-9]{1,2}$' or jsonb_typeof(x -> 'thu_tu') is distinct from 'number'
       or jsonb_typeof(x -> 'cong') is distinct from 'object' or jsonb_typeof(x -> 'kin') is distinct from 'object'
       or coalesce(x ->> 'anh', '') = '' or coalesce(x ->> 'anh_chu_thich', '') = '' then
      return xq.loi(400, format('Bài %s thiếu trường', coalesce(x ->> 'ma', '?')));
    end if;
  end loop;
  ma_moi := array(select e ->> 'ma' from jsonb_array_elements(d -> 'bai_tap') e);
  -- đổi danh sách bước hay bỏ một bài đã có người làm: phải có ep
  select array(select b ->> 'id' from jsonb_array_elements(c.buoc) b) into ids_cu from bt.cau_hinh c where c.id = 1;
  if not coalesce((d ->> 'ep')::boolean, false) then
    if ids_cu is not null and ids_cu is distinct from ids_moi and exists (select 1 from bt.bai) then
      return xq.loi(409, 'Đã có bài làm, không đổi danh sách bước được (gửi ep: true nếu chắc)');
    end if;
    if exists (select 1 from bt.bai y where not (y.ma = any (ma_moi))) then
      return xq.loi(409, 'Có bài đã có người làm mà không còn trong gói (gửi ep: true nếu chắc)');
    end if;
  end if;
  -- ghi
  insert into bt.cau_hinh (id, mo, han, xem_den, an_han_giay, buoc, nap_luc)
  values (1, (ch ->> 'mo')::double precision, (ch ->> 'han')::double precision, (ch ->> 'xem_den')::double precision,
          coalesce((ch ->> 'an_han_giay')::int, 120), ch -> 'buoc', bt.gio())
  on conflict (id) do update set mo = excluded.mo, han = excluded.han, xem_den = excluded.xem_den,
                                 an_han_giay = excluded.an_han_giay, buoc = excluded.buoc, nap_luc = excluded.nap_luc;
  delete from bt.bai y where not (y.ma = any (ma_moi));   -- chỉ tới đây khi không có bài như vậy, hay có ep
  delete from bt.bai_tap p where not (p.ma = any (ma_moi));
  for x in select value from jsonb_array_elements(d -> 'bai_tap') loop
    insert into bt.bai_tap (ma, thu_tu, cong, anh, kin, anh_chu_thich)
    values (x ->> 'ma', (x ->> 'thu_tu')::int, x -> 'cong', x ->> 'anh', x -> 'kin', x ->> 'anh_chu_thich')
    on conflict (ma) do update set thu_tu = excluded.thu_tu, cong = excluded.cong, anh = excluded.anh,
                                   kin = excluded.kin, anh_chu_thich = excluded.anh_chu_thich;
    if not exists (select 1 from bt.anh a where a.ten = x ->> 'anh') then
      cb := cb || to_jsonb(format('Bài %s: chưa có ảnh %s (gửi cc_bt_nap_anh)', x ->> 'ma', x ->> 'anh'));
    end if;
    if not exists (select 1 from bt.anh a where a.ten = x ->> 'anh_chu_thich') then
      cb := cb || to_jsonb(format('Bài %s: chưa có ảnh chú thích %s (gửi cc_bt_nap_anh)', x ->> 'ma', x ->> 'anh_chu_thich'));
    end if;
  end loop;
  for x in select value from jsonb_array_elements(d -> 'hoc_vien') loop
    v_ma := upper(trim(coalesce(x ->> 'ma_hv', '')));
    if v_ma = '' then continue; end if;
    insert into bt.hoc_vien (ma_hv, ho_ten) values (v_ma, x ->> 'ho_ten')
    on conflict (ma_hv) do update set ho_ten = excluded.ho_ten;
  end loop;
  ma_hv_moi := array(select upper(trim(e ->> 'ma_hv')) from jsonb_array_elements(d -> 'hoc_vien') e);
  select count(*) into n_giu from bt.hoc_vien h where not (h.ma_hv = any (ma_hv_moi));
  if n_giu > 0 then cb := cb || to_jsonb(format('%s học viên có trên máy chủ mà không có trong tệp mới: vẫn giữ', n_giu)); end if;
  return jsonb_build_object('ok', true, 'canh_bao', cb,
                            'co_ma', (select c.ma_bt is not null from bt.cau_hinh c where c.id = 1),   -- chỉ báo có hay chưa, không trả mã
                            'so_bai_tap', (select count(*) from bt.bai_tap), 'so_hoc_vien', (select count(*) from bt.hoc_vien));
end $$;

create or replace function public.cc_bt_nap_anh(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_du bytea; v_sha text;
begin
  if coalesce(d ->> 'ten', '') !~ '^[0-9a-f]{16}\.(jpg|jpeg|png)$' then return xq.loi(400, 'Tên ảnh không hợp lệ'); end if;
  if coalesce(d ->> 'kieu', '') not in ('image/jpeg', 'image/png') then return xq.loi(400, 'Kiểu ảnh không hợp lệ'); end if;
  v_du := decode(coalesce(d ->> 'b64', ''), 'base64');
  if octet_length(v_du) = 0 then return xq.loi(400, 'Ảnh rỗng'); end if;
  v_sha := encode(extensions.digest(v_du, 'sha256'), 'hex');
  if d ? 'sha' and d ->> 'sha' is distinct from v_sha then return xq.loi(400, 'SHA-256 không khớp'); end if;
  insert into bt.anh (ten, kieu, du_lieu, sha) values (d ->> 'ten', d ->> 'kieu', v_du, v_sha)
  on conflict (ten) do update set kieu = excluded.kieu, du_lieu = excluded.du_lieu, sha = excluded.sha;
  return jsonb_build_object('ok', true, 'sha', v_sha);
end $$;

create or replace function public.cc_bt_dat_ma(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(d ->> 'ma', '') !~ '^[0-9]{6}$' then return xq.loi(400, 'Mã bài tập phải là 6 chữ số'); end if;
  if not exists (select 1 from bt.cau_hinh where id = 1) then return xq.loi(409, 'Chưa nạp cấu hình (cc_bt_nap)'); end if;
  update bt.cau_hinh set ma_bt = d ->> 'ma' where id = 1;
  return jsonb_build_object('ok', true);
end $$;

create or replace function public.cc_bt_keo_ve(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  return jsonb_build_object(
    'gio', bt.gio(),
    'cau_hinh', (select jsonb_build_object('mo', c.mo, 'han', c.han, 'xem_den', c.xem_den, 'an_han_giay', c.an_han_giay, 'buoc', c.buoc)
                   from bt.cau_hinh c where c.id = 1),   -- không có ma_bt
    'bai_tap', coalesce((select jsonb_agg(jsonb_build_object('ma', p.ma, 'thu_tu', p.thu_tu, 'tieu_de', p.cong ->> 'tieu_de') order by p.thu_tu, p.ma)
                           from bt.bai_tap p), '[]'::jsonb),
    'bai', coalesce((select jsonb_agg(to_jsonb(x) order by x.ma, x.ma_hv) from bt.bai x), '[]'::jsonb),
    'hoc_vien', coalesce((select jsonb_agg(jsonb_build_object('ma_hv', h.ma_hv, 'ho_ten', h.ho_ten) order by h.ma_hv) from bt.hoc_vien h), '[]'::jsonb),
    'token', coalesce((select jsonb_agg(jsonb_build_object('ma_hv', t.ma_hv, 'thiet_bi', t.thiet_bi, 'luc', t.luc) order by t.luc)
                         from bt.token t), '[]'::jsonb));
end $$;

create or replace function public.cc_bt_xoa(d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform pg_advisory_xact_lock(26272);
  if coalesce((d ->> 'tat_ca')::boolean, false) then
    delete from bt.bai where true; delete from bt.token where true; delete from bt.dem_sai where true;
    delete from bt.hoc_vien where true; delete from bt.bai_tap where true; delete from bt.anh where true;
  elsif coalesce((d ->> 'ho_ten')::boolean, false) then
    update bt.hoc_vien set ho_ten = null where true;
  else
    return xq.loi(400, 'Gửi {ho_ten: true} hay {tat_ca: true}');
  end if;
  return jsonb_build_object('ok', true);
end $$;

-- ===== quyền =====
revoke execute on all functions in schema bt from public, anon, authenticated;
revoke execute on function public.bt_tt(jsonb), public.bt_vao(jsonb), public.bt_xac_nhan(jsonb), public.bt_goi(jsonb),
  public.bt_phim(text, text, text), public.bt_luu(jsonb), public.bt_gui(jsonb), public.bt_dap_an(jsonb), public.bt_tu_danh_gia(jsonb),
  public.cc_bt_nap(jsonb), public.cc_bt_nap_anh(jsonb), public.cc_bt_dat_ma(jsonb), public.cc_bt_keo_ve(jsonb), public.cc_bt_xoa(jsonb)
  from public, anon, authenticated;
grant execute on function public.bt_tt(jsonb), public.bt_vao(jsonb), public.bt_xac_nhan(jsonb), public.bt_goi(jsonb),
  public.bt_phim(text, text, text), public.bt_luu(jsonb), public.bt_gui(jsonb), public.bt_dap_an(jsonb), public.bt_tu_danh_gia(jsonb)
  to anon;
grant execute on function public.cc_bt_nap(jsonb), public.cc_bt_nap_anh(jsonb), public.cc_bt_dat_ma(jsonb), public.cc_bt_keo_ve(jsonb),
  public.cc_bt_xoa(jsonb)
  to service_role;
