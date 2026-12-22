---
name: dung-4-video-ban-hang
description: Dựng 1 video bán hàng quay liền (one-shot, người thật cầm sản phẩm nói) thành 4 video dọc khác nhau để đăng TikTok, Reels, Shorts, có tiêu đề và phụ đề tiếng Việt. Dùng khi người dùng đưa file video và nhờ "dựng video", "cắt thành 4 video", "làm nhiều bản", "thêm phụ đề", "video bán hàng TikTok", kể cả khi chỉ có 1 file và nói "dựng giúp mình".
---

# Dựng 1 video quay liền thành 4 video bán hàng

Người dùng thường không rành máy tính. Nói tiếng Việt, ngắn, không dùng từ kỹ thuật. Tự chạy lệnh, không bắt họ gõ lệnh.

`<SKILL>` là thư mục chứa file này. Luôn đặt đường dẫn trong dấu ngoặc kép.

## Bước 0. Chuẩn bị máy (chỉ lần đầu)

Chạy `uv --version`. Chưa có thì nói cho người dùng biết sẽ cài công cụ miễn phí `uv` rồi cài:
- Mac: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

Vừa cài xong mà chưa gọi được `uv` thì dùng đường dẫn đầy đủ: Mac `~/.local/bin/uv`, Windows `%USERPROFILE%\.local\bin\uv.exe`. Python, ffmpeg và bộ nhận giọng được tự tải ở lần chạy đầu (khoảng 2 GB), báo trước là lần đầu sẽ lâu.

## Bước 1. Phân tích

```
uv run "<SKILL>/scripts/dung_video.py" phan-tich "<video>"
```

Tạo thư mục `<tên video>-4-ban` cạnh video, gồm `phu-de.json` (lời thoại kèm mốc giây), `tung-tu.json` (mốc của từng từ, không sửa) và `khung-hinh.jpg` (hình kèm mốc giây). Lệnh có thể chạy vài phút: đặt thời gian chờ 10 phút hoặc chạy nền. Máy yếu thì thêm `--model small`, chữ sẽ sai nhiều hơn.

File gửi qua Messenger hoặc Zalo thường bị nén còn 576x1024. Gặp video nhỏ hơn 1080x1920 thì vẫn làm, nhưng báo người dùng gửi file gốc trong điện thoại để nét hơn.

**Phải mở xem `khung-hinh.jpg`** để biết sản phẩm nằm ở đâu, giây nào rõ nhất.

## Bước 2. Sửa phụ đề

Sửa chính tả trong `phu-de.json`: chỉ sửa `chu`, giữ nguyên `tu` và `den`. Máy hay nghe nhầm tiếng miền Nam và từ bán hàng, ví dụ "êm chanh" là "êm chân", "vợ hàng" là "giỏ hàng", "cả xét" là "cả set", "thoại mãi" là "thoải mái".

Dòng nào ngắt đôi 1 từ hay 1 cụm ("thoải" / "mái lắm") thì gộp 2 dòng liền nhau: lấy `tu` của dòng đầu, `den` của dòng sau.

Dòng dài tự chia 2 hàng. Nếu hàng ngắt giữa từ ghép ("đàng" / "hoàng") thì thêm `\n` vào `chu` ở chỗ muốn ngắt. Dòng dài quá 45 ký tự sẽ thành 3 hàng: tách thành 2 dòng, lấy mốc giây của từ trong `tung-tu.json`.

Giữ đúng lời người nói, kể cả tiếng địa phương. Từ nào không chắc, nhất là **giá, chất liệu, size**, thì hỏi người dùng, không đoán.

## Bước 3. Lập 4 bản

| Bản | 3 giây đầu | Thân video | Dài |
|---|---|---|---|
| `1-van-de` | Nỗi lo của khách | Sản phẩm giải quyết ra sao, giá, kêu gọi | 20–30 giây |
| `2-can-canh` | Cận sản phẩm đẹp nhất | Chất liệu, chi tiết, giá, kêu gọi | 15–25 giây |
| `3-cau-hoi` | 1 câu khách hay hỏi | Câu trả lời, bằng chứng, kêu gọi | 15–25 giây |
| `4-ngan` | Giá hoặc điểm mạnh nhất | 2–3 ý ngắn, kêu gọi | 8–15 giây |

Quy tắc:
- 4 bản phải **mở đầu bằng 4 đoạn khác nhau** và khác thứ tự. Chỉ đổi màu chữ hay lật hình thì không tính là bản mới, dễ bị coi là nội dung trùng lặp.
- Cắt đúng ranh giới câu: `tu` và `den` của đoạn lấy theo mốc trong `phu-de.json`. Đọc liền lời của các đoạn phải nghe xuôi, không mở đầu bằng câu cụt.
- Tiêu đề đúng 2 dòng, cách nhau bằng `\n`: dòng 1 là chữ nhỏ dẫn vào, dòng 2 là **ý mạnh nhất, tối đa 16 ký tự**, được phóng to. Chữ càng ngắn càng to và đẹp.
- **Chỉ viết điều có trong lời thoại hoặc người dùng đã nói.** Không bịa giá, khuyến mãi, công dụng, số lượng còn.
- Video nói ít hơn 15 giây thì báo trước là 4 bản sẽ khá giống nhau, gợi ý quay thêm 3–4 cảnh cận.

Cho người dùng xem 4 bản bằng bảng ngắn (tiêu đề, câu mở đầu, độ dài) cùng các từ cần hỏi, chờ đồng ý rồi mới dựng. Họ đã nói "làm luôn" thì dựng luôn.

Ghi `ke-hoach.json` vào cùng thư mục với `phu-de.json`:

```json
{
  "video": "../video.mp4",
  "ban": [
    {
      "ten": "1-van-de",
      "kieu": "gon",
      "tieu_de": "Chụp hình Tết\nsợ đau chân?",
      "tieu_de_giay": 3,
      "chu_cuoi": "Bấm giỏ hàng\ngóc trái",
      "chu_cuoi_giay": 2.2,
      "toc_do": 1.0,
      "phu_de": true,
      "doan": [
        {"tu": 0, "den": 5.94},
        {"tu": 19.98, "den": 22.74, "zoom": 1.25, "x": 0.1, "y": 0.4}
      ]
    }
  ]
}
```

- `kieu`, mỗi bản 1 kiểu:
  - `gon`: chữ đậm gọn gàng, hợp bản nêu vấn đề
  - `tap-chi`: chữ nghiêng mảnh đi với chữ đậm viết hoa, hợp thời trang, cận cảnh
  - `tre`: chữ tròn dày, nhấn hồng, trẻ trung, hợp bản câu hỏi
  - `dam`: chữ cao đậm, nhấn vàng, hợp bản giá
  - Dòng 1 của `tap-chi` và `dam` là chữ nghiêng, số ở đó bị lùn: đưa số xuống dòng 2
- `nhan` (không bắt buộc, đặt trong 1 đoạn, ví dụ `"nhan": [{"tu": 20.2, "den": 22, "x": 0.3, "y": 0.3, "chu": "Đế xuồng", "huong": "phai"}]`): chấm và nét mảnh chỉ vào 1 chi tiết sản phẩm. `x`, `y` từ 0 đến 1 tính trên khung hình đã phóng, `huong` là `phai` hoặc `trai`. Chỉ dùng khi sản phẩm gần như đứng yên trong 1–2 giây, mỗi bản tối đa 2 nhãn, chữ không được đè lên mặt. Người cầm sản phẩm hay lắc tay nên nhãn dễ chỉ trượt: xem lại khung hình đúng giây đó, trượt thì bỏ nhãn.
- `mui_ten`: mũi tên chỉ giỏ hàng góc trái ở cuối video, mặc định bật. Đặt `false` nếu link không nằm góc trái.
- `chinh_mau`: chỉnh tươi nhẹ, mặc định bật. Đặt `false` nếu màu sản phẩm bị lệch so với thật.
- Phụ đề tự bật từng từ theo giọng nói, hình tự làm nét và trôi máy nhẹ, không cần khai báo.
- `zoom` 1 đến 1.6. `x`, `y` từ 0 đến 1 là vùng giữ lại khi phóng: `x` 0 là mép trái, 1 là mép phải. Phóng vào phía có sản phẩm. Xen đoạn phóng với đoạn thường để chỗ cắt trông tự nhiên.
- `toc_do` 0.8 đến 1.3. Trên 1.1 nghe bắt đầu gấp.
- `chu_cuoi` phải khớp với chỗ đặt link thật của người dùng.

## Bước 4. Dựng và tự xem lại

```
uv run "<SKILL>/scripts/dung_video.py" dung "<thư mục>/ke-hoach.json"
```

Thêm `--chi 2-can-canh` để dựng lại 1 bản. Có dòng `CẢNH BÁO` cắt giữa câu thì sửa mốc rồi dựng lại.

**Mở cả 4 ảnh `*-xem.jpg`** và kiểm: tiêu đề không che mặt, sản phẩm không bị cắt mất khi phóng, chữ đúng dấu, chữ cuối hiện đúng lúc, màu sản phẩm giống thật. Sai thì sửa kế hoạch và dựng lại bản đó trước khi báo.

## Bước 5. Bàn giao

Báo nơi lưu 4 file `.mp4`, mỗi bản 1 dòng nội dung, kèm 1 dòng mô tả và 3–5 hashtag cho từng video. Gợi ý thêm nhạc đang thịnh hành ngay trong TikTok, âm lượng khoảng 10% để không át giọng. Nhắc xem lại có tiếng trước khi đăng, và đăng cách nhau thay vì cùng lúc. Skill này không tự đăng bài. Video gốc luôn được giữ nguyên.
