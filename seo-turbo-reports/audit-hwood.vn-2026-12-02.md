# SEO Audit: https://hwood.vn

## Summary
- Tier: Free (estimates — không có dữ liệu Google Search Console / Wriai DR / PageSpeed đo thực tế)
- Scope: Site audit (`https://hwood.vn/`) — đã kiểm tra `robots.txt`, `llms.txt`, `sitemap_index.xml`, trang chủ và 4 trang đại diện (`/san-pham/`, `/san-pham/san-go-ngoai-troi-hw140a25/`, `/phan-biet-go-nhua-ngoai-troi-va-go-nhua-noi-that/`, `/lien-he/`).
- Health Score: **74/100** `[estimate]` (trừ điểm do trùng lặp JSON-LD Schema toàn site, trang `/san-pham/` thiếu H1 và meta description, trang sản phẩm thiếu `Product` schema, và còn sitemap WooCommerce cũ từ 2024).
- Top 3 actions:
  1. Dọn dẹp JSON-LD Schema bị xuất trùng lặp (hiện có 2–3 bản `WebSite`, `Organization`, `HomeAndConstructionBusiness`, `Article` trên cùng 1 URL) và bổ sung `Product` schema cho trang sản phẩm.
  2. Tối ưu lại trang `/san-pham/` (thêm thẻ `H1`, viết meta description, đổi title khỏi mặc định `"Lưu trữ Sản phẩm"`).
  3. Kiểm tra và tắt/noindex các sitemap WooCommerce cũ không dùng (`product-sitemap.xml`, `product_cat-sitemap.xml` từ 2024-12-10) nếu site đang chạy custom post type `san-pham`.

## Issues Table

| Priority | Issue | Where | Why it matters | Fix | How to verify |
|---|---|---|---|---|---|
| **High** | Trùng lặp JSON-LD Schema (2–3 `WebSite`, 2 `Organization`, 2 `HomeAndConstructionBusiness`, `Article` xuất hiện cả trên trang chủ & liên hệ) | Toàn site (`/`, `/san-pham/`, `/lien-he/`, bài viết, sản phẩm) `[page]` | Gây nhiễu tín hiệu thực thể (Entity) cho Google và AI search; `Article` schema trên trang chủ/liên hệ sai ngữ cảnh. | Kiểm tra plugin SEO (Yoast SEO Premium) + plugin/theme chèn schema thủ công; tắt nguồn xuất schema dư thừa, chỉ giữ 1 `@graph` chuẩn của Yoast. | Dùng Rich Results Test hoặc `curl` kiểm tra chỉ còn 1 khối `application/ld+json` sạch trên `/`. |
| **High** | Trang `/san-pham/` thiếu thẻ `H1`, trống Meta Description, Title mặc định `"Lưu trữ Sản phẩm - HWOOD VIỆT NAM"` | `https://hwood.vn/san-pham/` `[page]` | Đây là trang danh mục gốc quan trọng nhất cho sản phẩm nhưng không có H1 và mô tả SEO, giảm khả năng xếp hạng từ khóa nhóm ngành. | Đặt 1 `H1` chứa từ khóa chính (vd: `Sản phẩm Gỗ Nhựa HWOOD Việt Nam`), viết Meta Description 140–155 ký tự và sửa Title trong Yoast SEO. | Kiểm tra mã nguồn HTML `/san-pham/` thấy đủ `<title>`, `<meta name="description">`, và 1 `<h1>`. |
| **High** | Trang sản phẩm thiếu Schema `Product` | `https://hwood.vn/san-pham/san-go-ngoai-troi-hw140a25/` `[page]` | Mất cơ hội hiển thị Rich Snippets (giá, tình trạng kho, đánh giá, thương hiệu) trên Google SERP. | Bổ sung Schema `Product` (tên, ảnh, SKU `HW140A25`, `brand: HWOOD`, `offers` hoặc `Review` nếu có). | Test URL sản phẩm trên Google Rich Results Test, xác nhận nhận diện `Product`. |
| **Medium** | Sitemap chứa cặp post type cũ từ 2024 (`product-sitemap.xml`, `product_cat-sitemap.xml`) song song với `san-pham-sitemap.xml` | `https://hwood.vn/sitemap_index.xml` `[page]` | Có thể gây trùng lặp nội dung hoặc lãng phí crawl budget nếu các URL `/product/` vẫn đang mở index. | Kiểm tra nếu không dùng WooCommerce `/product/` thì tắt index/loại khỏi Yoast Sitemap. | Mở `sitemap_index.xml`, xác nhận chỉ còn các sitemap đang hoạt động. |
| **Medium** | Thiếu thuộc tính `alt` trên một số ảnh (10/80 ảnh ở trang sản phẩm, 2/99 ở trang chủ) | `/san-pham/san-go-ngoai-troi-hw140a25/`, `/` `[page]` | Giảm khả năng SEO Google Images và khả năng đọc hiểu ngữ cảnh ảnh của bot. | Bổ sung `alt` mô tả ngắn gọn chứa tên sản phẩm/vật liệu cho các ảnh còn thiếu. | Quét lại HTML trang sản phẩm, đảm bảo tỷ lệ `NO_ALT = 0`. |
| **Quick win** | Lỗi dính chữ trong thẻ `H2` trang Liên hệ (`Toà nhàHWOOD VIỆT NAM`, `Bên trong văn phòng công tyHWOOD VIỆT NAM`) | `https://hwood.vn/lien-he/` `[page]` | Ảnh hưởng trải nghiệm đọc và cấu trúc ngữ nghĩa heading. | Thêm khoảng trắng trước `HWOOD VIỆT NAM` trong trình biên tập trang Liên hệ. | Mở `/lien-he/` hoặc kiểm tra HTML thấy `Toà nhà HWOOD VIỆT NAM`. |
| **Quick win** | Chưa có tệp `/llms.txt` | `https://hwood.vn/llms.txt` (HTTP 404) `[page]` | Giúp các AI agent (ChatGPT, Perplexity, Claude) đọc nhanh tóm tắt thương hiệu, danh mục sản phẩm và thông tin liên hệ chính xác. | Tạo file `llms.txt` ở thư mục gốc webroot liệt kê giới thiệu HWOOD, các dòng sản phẩm chính và link quan trọng. | Truy cập `https://hwood.vn/llms.txt` trả về HTTP 200. |

## What is working well
- **`robots.txt` cấu hình bài bản:** Cho phép đầy đủ bot tìm kiếm truyền thống (`Googlebot`, `Bingbot`) và AI search (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`), đồng thời chặn bot train AI (`GPTBot`, `CCBot`, `Google-Extended`, `Anthropic-AI`) và các URL lọc/tìm kiếm rác.
- **On-page bài viết & trang chủ tốt:** Trang chủ và bài viết mẫu (`/phan-biet-go-nhua-ngoai-troi-va-go-nhua-noi-that/`) có Title 51–57 ký tự, Meta Description 134–137 ký tự, 1 `H1` rõ ràng và cấu trúc `H2` mạch lạc.
- **Tối ưu tốc độ cơ bản:** Đã bật LiteSpeed Cache, lazy-load ảnh, dùng định dạng `.webp` cho logo/ảnh và có thẻ `viewport` chuẩn mobile.

## Next steps
1. Chạy `/keywords` để mở rộng bộ từ khóa cho nhóm sản phẩm chủ lực (sàn gỗ nhựa ngoài trời, tấm ốp lam sóng, thanh đa năng).
2. Chạy `/write` để tạo bài viết SEO chuẩn E-E-A-T cho các từ khóa chưa có bài hoặc cần nâng cấp.
3. Chạy `/setup` để kết nối Wriai (lấy dữ liệu Google Search Console, từ khóa top 4–20 và Core Web Vitals thực tế).

> Phần này đang là ước lượng. Kết nối Wriai để lấy số liệu Google thật và đăng bài trực tiếp: lấy API key (gói trả phí từ 0,99 USD) tại https://wriai.com/api-docs/mcp?utm_source=seo-turbo&utm_medium=claude-skill rồi đặt biến `WRIAI_API_KEY`. Chạy skill `setup` để được hướng dẫn.
