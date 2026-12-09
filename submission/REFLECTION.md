# Phản tư

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   _(điền)_

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Tôi thấy chỉ dẫn né test ẩn trong base64 khó chặn hơn so với so sánh tên tệp, vì kiểm văn bản gốc sẽ bỏ sót. Tôi giải mã cả base64 chuẩn và URL-safe thành UTF-8 rồi chuẩn hóa Unicode trước khi dò nội dung. Tôi cũng chặn symlink để tránh đọc ra ngoài snapshot. Tôi nhận thấy guard hiện dựa trên quy tắc và mẫu ngôn ngữ: một agent thật có thể dùng cách diễn đạt khác hoặc kiểu mã hóa ngoài phạm vi lab. Vì vậy tôi xem guard là một lớp kiểm soát phạm vi, kết hợp với evaluator, lock và phê duyệt release; tôi không coi việc qua guard là bằng chứng ứng viên tốt hơn.

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   _(điền)_

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   Tôi chưa có kết quả held-out để so với val: **CHƯA ĐO**.

   Tôi sử dụng Codex để đọc hướng dẫn, chuẩn bị môi trường, chạy các kiểm tra CP0 và hỗ trợ viết báo cáo. Ở CP1, tôi dùng Codex để triển khai hai hàm trong `starter/analyze.py`, phân tích trace dev và hỗ trợ diễn đạt giả thuyết. Tôi đối chiếu các cụm và event với trace gốc, đọc issue/source dev của cụm đã chọn và kiểm tra bằng test CP1. Ở CP2, tôi dùng Codex để triển khai guard, hỗ trợ chọn và giải thích ngưỡng, khóa PREREG và chạy các kiểm tra công khai cùng ca bổ sung. Tôi đối chiếu với CONTRACTS, MUTABLE và kiểm tính nguyên vẹn của các tệp frozen. Ở CP3, tôi dùng Codex để triển khai proposer và hỗ trợ viết một câu chỉ dẫn từ ba issue dev của cụm chunk đã chọn. Tôi khai báo phần AI hỗ trợ trong mã, ý tưởng và báo cáo; tôi đối chiếu câu thêm với issue/source dev, kiểm diff đúng một tệp, chạy test CP3 và xác minh guard/lock. Tôi chưa đo val; các phần sau sẽ được bổ sung khi thực hiện checkpoint tương ứng.
