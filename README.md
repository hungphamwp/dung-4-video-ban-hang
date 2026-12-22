# Dựng 1 video quay liền thành 4 video bán hàng

Skill cho Claude Code. Đưa vào 1 video người thật cầm sản phẩm nói, nhận về 4 video dọc 1080x1920 khác nhau về đoạn mở đầu, thứ tự cảnh, tiêu đề và độ dài, có phụ đề tiếng Việt bật từng từ theo giọng nói.

**Mới dùng Claude lần đầu:** xem [file PDF hướng dẫn](Huong-dan-Claude-va-cai-skill.pdf), từ mua gói đến ra video đầu tiên.

## Cài đặt

Mở Claude Code (thẻ **Code** trong ứng dụng Claude trên máy tính) và dán:

```
Cài giúp mình skill ở https://github.com/hungphamwp/dung-4-video-ban-hang : tải về, chép thư mục skills/dung-4-video-ban-hang vào .claude/skills trong thư mục người dùng của mình. Sau đó đọc SKILL.md, làm Bước 0 để chuẩn bị máy, rồi báo mình khi xong.
```

Cài tay: bấm **Code → Download ZIP**, giải nén, chép thư mục `skills/dung-4-video-ban-hang` vào:
- Mac: `~/.claude/skills/`
- Windows: `C:\Users\<tên máy>\.claude\skills\`

## Cập nhật bản mới

Đã cài trước đó thì dán vào Claude Code:

```
Cập nhật skill dung-4-video-ban-hang trong .claude/skills của mình bằng bản mới nhất ở https://github.com/hungphamwp/dung-4-video-ban-hang , thay toàn bộ thư mục cũ.
```

## Sử dụng

Mở thư mục có video trong Claude Code rồi nhắn:

```
/dung-4-video-ban-hang Dựng file video.mp4 thành 4 video bán hàng. Sản phẩm: ... Giá: ... Khách đặt hàng ở: giỏ hàng góc trái.
```

Claude đưa 4 phương án để duyệt, sau đó mới dựng. Video được xử lý ngay trên máy. Lời thoại và ảnh khung hình được gửi cho Claude để lập phương án. Video gốc giữ nguyên.

Các font Montserrat, Playfair Display, Anton, Phudu, Be Vietnam Pro dùng theo giấy phép SIL OFL 1.1. HPB Media, [hmarketing.vn](https://hmarketing.vn)
