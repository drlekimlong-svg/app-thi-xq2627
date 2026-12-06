/* Cấu hình dự án. Chọn bằng ?du_an=thu hoặc ?du_an=that (mặc định: that). ?gia_lap=1 nạp máy chủ giả thay mọi lời gọi.
   Chỉ để khóa CÔNG KHAI (sb_publishable_…): khóa này vốn được phép nằm trong trang. TUYỆT ĐỐI không dán khóa bí mật (sb_secret_…) vào đây. */
(function () {
  var q = new URLSearchParams(location.search);
  var CH = {
    thu: {url: 'https://jcyscxggjlsnlmjxtqrn.supabase.co', khoa: 'sb_publishable_5M9lZXfHG7KaLEl4242KeQ_d8UM3KN0'},
    // Dự án thật: điền địa chỉ và khóa công khai sau khi anh Long cho tạo dự án (gói O1 bước dự án thật).
    that: {url: '', khoa: ''}
  };
  // ?du_an=thu|that chọn rõ; không ghi thì dùng dự án thật, riêng khi dự án thật chưa điền thì dùng dự án thử
  var ten = q.get('du_an') === 'thu' || q.get('du_an') === 'that' ? q.get('du_an') : (CH.that.url ? 'that' : 'thu');
  window.CAU_HINH = Object.assign({ten: ten}, CH[ten]);
  window.GIA_LAP = null;
  if (q.get('gia_lap') === '1') document.write('<script src="gia_lap.js?v=20261206a"><\/script>');
})();
