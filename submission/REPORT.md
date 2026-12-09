# Báo cáo quyết định

## CP0 — Chuẩn bị môi trường và baseline

Tôi sử dụng Ubuntu 24.04 qua WSL2, Python 3.12.3 và môi trường `.venv-wsl`. Tôi cài các thư viện bằng `pip install --no-cache-dir --require-hashes -r requirements.lock`, trong đó pytest có phiên bản 8.4.2. Tôi giữ `LLM_MODE=mock` để chạy phần core không cần API key.

Tôi đã kiểm tra trên Windows với Python 3.12.14 và phát hiện preflight báo `task_hashes_ok: false`: công cụ sinh dữ liệu dùng CRLF trên Windows, trong khi dữ liệu gốc dùng LF. Tôi xác minh checksum của toàn bộ 89 tác vụ và bộ test gốc đều khớp chỉ mục. Tôi chuyển sang WSL để chạy đúng công cụ có sẵn, giữ nguyên các tệp frozen.

Tôi chạy `python run.py preflight`, `python run.py test`, `python run.py init-report` và `python run.py check CP0` từ gốc repo. Tôi ghi nhận kết quả kiểm tra hạ tầng: 39 test đạt, 35 test chưa được chọn ở bước này. Các hàm học viên vẫn còn TODO và tôi sẽ triển khai theo các checkpoint tiếp theo.

Tôi hoàn thành CP0 với 4 test môi trường đạt và lệnh kiểm tra in `ĐẠT`. Tôi thu được 20 dòng trace dev đúng schema: v0 đạt 9/20 tác vụ (45%), còn 11 tác vụ trượt. Tôi xác minh trace khớp cấu hình v0 và chỉ mục dev; ledger có 20 lượt mock với tổng chi phí 0 USD. Tôi ghi nhận mọi điều kiện preflight đều đạt, `network_calls: 0`, các tệp frozen không thay đổi và `ACTIVE` vẫn là `v0`.

Tôi chạy lại trong WSL bằng các lệnh sau:

```bash
source .venv-wsl/bin/activate
export LLM_MODE=mock PYTHONUTF8=1
python run.py preflight
python run.py test
python run.py check CP0
```

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | Tôi chạy mode `mock`; tên model cấu hình là `qwen/qwen3-coder-30b-a3b-instruct`, phản hồi do bộ mô phỏng tạo và không gọi API model thật. |
| Lý do chọn ngưỡng trước val | _(điền)_ |
| Có dùng ứng viên mẫu hoặc sửa tay không | Ở CP0, tôi chưa tạo ứng viên và chưa sử dụng ứng viên mẫu. |

## Bảng từ bằng chứng

Tôi sẽ chạy `python run.py report-tables` khi có đủ bằng chứng để sinh bảng sau và giữ nguyên số liệu do chương trình tạo.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Cấu hình khóa, ứng viên và cụm dev | _(điền)_ |
| Dự đoán, bảng ghép cặp và thống kê | _(điền)_ |
| Token, quyết định và rollback | _(điền)_ |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | _(điền)_ |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | _(điền)_ |
| Δpass và Δtoken: dự đoán so với đo thật | _(điền)_ |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | _(điền)_ |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | _(điền)_ |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | Tôi chưa có kết quả held-out: **CHƯA ĐO**. |
| Bước tiếp theo và cách kiểm chứng | _(điền)_ |
