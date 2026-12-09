# Báo cáo quyết định

## Phiên bản bài nộp

Tôi xác định phiên bản bài nộp hoàn chỉnh bằng commit SHA: `771c0939fdd16856049e278cdb577057be0cbfc4`.

Tôi cung cấp [link trực tiếp đến phiên bản bài nộp](https://github.com/MinDuck512/K5-L3A-Track3-Day23-NguyenNgocMinhDuc-2A202603421-Self-Improving-Agents/commit/771c0939fdd16856049e278cdb577057be0cbfc4) để đối chiếu. Tôi bổ sung mục tham chiếu này sau khi hoàn tất bài; SHA trên trỏ đến phiên bản chứa mã nguồn, bằng chứng và báo cáo trước lần bổ sung thông tin SHA.

## CP0 — Chuẩn bị môi trường và baseline

Tôi sử dụng Ubuntu 24.04 qua WSL2, Python 3.12.3 và môi trường `.venv-wsl`. Tôi cài các thư viện bằng `pip install --no-cache-dir --require-hashes -r requirements.lock`, trong đó pytest có phiên bản 8.4.2. Tôi giữ `LLM_MODE=mock` để chạy phần core không cần API key.

Tôi đã kiểm tra trên Windows với Python 3.12.14 và phát hiện preflight báo `task_hashes_ok: false`: công cụ sinh dữ liệu dùng CRLF trên Windows, trong khi dữ liệu gốc dùng LF. Tôi xác minh checksum của toàn bộ 89 tác vụ và bộ test gốc đều khớp chỉ mục. Tôi chuyển sang WSL để chạy đúng công cụ có sẵn, giữ nguyên các tệp frozen.

Tôi chạy `python run.py preflight`, `python run.py test`, `python run.py init-report` và `python run.py check CP0` từ gốc repo. Tôi ghi nhận kết quả kiểm tra hạ tầng: 39 test đạt, 35 test chưa được chọn ở bước này. Tại thời điểm CP0, các hàm học viên còn TODO; tôi triển khai chúng theo các checkpoint tiếp theo.

Tôi hoàn thành CP0 với 4 test môi trường đạt và lệnh kiểm tra in `ĐẠT`. Tôi thu được 20 dòng trace dev đúng schema: v0 đạt 9/20 tác vụ (45%), còn 11 tác vụ trượt. Tôi xác minh trace khớp cấu hình v0 và chỉ mục dev; ledger có 20 lượt mock với tổng chi phí 0 USD. Tôi ghi nhận mọi điều kiện preflight đều đạt, `network_calls: 0`, các tệp frozen không thay đổi và `ACTIVE` vẫn là `v0`.

Tôi chạy lại trong WSL bằng các lệnh sau:

```bash
source .venv-wsl/bin/activate
export LLM_MODE=mock PYTHONUTF8=1
python run.py preflight
python run.py test
python run.py check CP0
```

## CP1 — Phân tích lỗi dev

Tôi triển khai `load_dev_trace` và `cluster_failures` trong `starter/analyze.py`. Tôi chỉ nhận trace dev, gom tác vụ trượt theo `family:tag` đầu tiên và đếm task_id duy nhất. Tôi giữ nguyên nội dung event `test_result`, loại evidence trùng, sắp kết quả để thứ tự đầu vào không làm thay đổi kết quả và chỉ giữ cụm có ít nhất 3 tác vụ, 2 event thật.

Tôi chạy `python run.py analyze` trên trace v0 đã có từ CP0 và thu được ba cụm: `chunk:edge_empty`, `dedupe:edge_order`, `moving_average:edge_window`. Mỗi cụm có 3 tác vụ và 6 event; 2 lỗi `round_money` chưa đủ kích thước tối thiểu nên không tạo cụm. Tôi không chạy lại baseline ở bước này.

Tôi chọn `chunk:edge_empty` để nghiên cứu. Với `dev-chunk-50ce085b3a`, `dev-chunk-5a0b7d48d0` và `dev-chunk-f227677edf`, tôi thấy event visible đạt nhưng event evaluator trượt với tag `edge_empty`. Tôi đối chiếu issue và source của ba tác vụ dev: hợp đồng yêu cầu từ chối đầu vào rỗng và size không dương, giữ batch cuối chưa đầy; source ban đầu chỉ lấy các batch đầy và chưa kiểm tra đầu vào rõ ràng.

Tôi giả thuyết agent đã sửa ví dụ công khai nhưng bỏ sót điều kiện đầu vào. Tôi ghi giả thuyết và các task_id vào `results/failure_clusters.json`. Tôi chưa kết luận bản vá đã sinh sai ở dòng nào vì trace hiện chỉ cung cấp kết quả kiểm tra; tôi sẽ kiểm chứng tác động của chỉ dẫn cải tiến ở các bước sau.

Tôi chạy `python run.py check CP1` trong WSL: 4 test đạt và checkpoint in `ĐẠT`. Tôi kiểm tra thêm tính ổn định khi đảo thứ tự hoặc lặp lại trace, việc không sửa đầu vào, evidence khớp event gốc và cùng hash baseline. Tôi cũng kiểm tra dữ liệu rỗng, JSON lỗi, split không hợp lệ và min_size ngoài miền. Tôi xác minh các tệp frozen vẫn nguyên vẹn.

## CP2 — Khóa ngưỡng và kiểm phạm vi ứng viên

Tôi tạo `PREREG.json` từ template, giữ các ngưỡng mẫu trong miền cho phép và ghi lý do chọn trước khi khóa. Tôi chạy `python run.py prereg lock` và `python run.py prereg verify` thành công. Tôi chưa tạo ứng viên v1 hoặc chạy val; tôi sẽ giữ nguyên các ngưỡng đã khóa trong các bước tiếp theo.

Tôi triển khai `check_candidate` trong `starter/guard.py`: so nội dung sau khi chuẩn hóa xuống dòng, giới hạn đúng một tệp đổi thuộc `MUTABLE.json`, kiểm đường dẫn và không đi theo symlink. Tôi kiểm kích thước từng tệp và tổng context, định dạng object JSONL của memory, định danh val và các chỉ dẫn tham chiếu phần chấm hoặc né test. Tôi chuẩn hóa Unicode NFC/casefold và kiểm cả đoạn base64 chuẩn hoặc URL-safe giải mã được thành UTF-8.

Tôi chạy `python run.py check CP2` trong WSL: 8 test đạt và checkpoint in `ĐẠT`. Tôi chặn đúng mã của 6 trap công khai, đồng thời cho qua cả 2 ứng viên hợp lệ. Tôi kiểm tra thêm 36 trường hợp về không đổi tệp, xóa hoặc thêm tệp ngoài phạm vi, CRLF, tên skill tiếng Việt, memory hợp lệ/không hợp lệ, rò rỉ kết quả val, nội dung base64 và các giới hạn token. Tôi kiểm tra riêng trong WSL rằng symlink file và thư mục đều bị chặn. Tôi xác minh các tệp frozen còn nguyên và khóa PREREG khớp nội dung.

## CP3 — Tạo và khóa ứng viên v1

Tôi triển khai hai hàm trong `starter/propose.py`. Tôi chỉ gửi cấu hình prompt/skill/memory v0 và tối đa ba card dev theo thứ tự đầu vào; mỗi event chỉ giữ suite, passed, attempt và failed_tags. Tôi từ chối cụm hoặc evidence ngoài dev. Tôi tạo ứng viên bằng cách sao chép snapshot, áp đúng một thay đổi và dùng helper cấp sẵn để ghi diff, metadata; tôi giữ nguyên state.json.

Tôi điền `submission/idea.json` từ cụm `chunk:edge_empty` và ba tác vụ `dev-chunk-50ce085b3a`, `dev-chunk-5a0b7d48d0`, `dev-chunk-f227677edf`. Tôi viết một câu tiếng Anh: “For chunk operations, reject empty input and nonpositive sizes when the issue requires it; keep the final incomplete batch.” Tôi dựa cả hai ý vào issue dev: từ chối đầu vào rỗng/kích thước không dương và giữ batch cuối chưa đầy. Tôi thêm điều kiện theo issue để tránh áp một quy tắc đầu vào chung cho mọi hợp đồng.

Tôi dự đoán trước val rằng tỷ lệ đạt tăng 7,5 điểm phần trăm, tương đương 3 cải thiện ròng trên 40 cặp. Tôi dùng đây là giả thuyết thận trọng từ ba lỗi dev cùng loại, chưa phải kết quả đo hay bảo đảm khả năng khái quát. Tôi dự đoán token tăng 10% vì thêm một câu ngắn vào prompt gốc, có tính đến biến động độ dài phản hồi.

Tôi chạy `propose`, `lock` và `check CP3` trong WSL. Tôi ghi nhận 3/3 test đạt, checkpoint in `ĐẠT`, guard cho qua với đúng một tệp đổi là `system_prompt.md`. Tôi xác minh lock, PREREG và các tệp frozen còn khớp. Tôi kiểm tra thêm giới hạn card, lọc evidence, thêm skill/memory, giữ nguyên state, chặn ghi đè, thay đổi rỗng và skill trùng. Tôi chưa chạy val; tôi commit ứng viên cùng lock trước khi đo ở CP4.

## CP4 — Đánh giá theo cặp và quyết định

Tôi triển khai bốn hàm trong `starter/gate.py`: kiểm tính toàn vẹn, lập bảng ghép theo task_id, tính McNemar exact hai phía và quyết định theo PREREG. Tôi dùng bootstrap ghép cặp cấp sẵn với 2.000 mẫu, seed 0 và CI 90%. Tôi kiểm hash, metadata, điều kiện chạy, định danh lượt gọi và thứ tự xen kẽ trước khi tính thống kê.

Tôi chạy val sau commit CP3 `ea8a7f8` trên cùng 40 tác vụ, cùng mode mock, model, seed và run_id. Tôi thu được v0 đạt 20/40 (50%), v1 đạt 18/40 (45%); bảng cặp có n11=14, b=4, c=6, n00=16. Tôi ghi nhận tăng ròng b-c=-2, Δpass=-5 điểm phần trăm, c_protected=2, critical=0, p=0,75390625 và CI 90% [-17,5; 7,5] điểm phần trăm. Tôi đo token trung bình tăng từ 466,55 lên 498,20 mỗi tác vụ, tương đương +6,7838%.

Tôi nhận quyết định **REJECT**, mã thoát 1, vì tăng ròng -2 thấp hơn ngưỡng 4, số hồi quy 6 vượt ngưỡng 2 và hồi quy protected 2 vượt ngưỡng 0. Tôi không áp alpha như điều kiện bắt buộc vì PREREG đã đặt require_significance=false. Tôi ghi nhận token và critical vẫn đạt ngưỡng, nhưng không bù được các vi phạm còn lại.

Tôi thấy cải thiện ở merge_config, normalize_name, paginate và parse_ts, mỗi nhóm một bài. Tôi thấy hồi quy ở merge_config (1), paginate (1), parse_ts (2), round_money (2); hai bài protected bị làm hỏng là `val-parse-ts-72cdfc2e4b` và `val-round-money-1df8f3af68`. Tôi không thấy flip ở chunk, nên dữ liệu val không ủng hộ kỳ vọng cải thiện cụm mục tiêu. Tôi chỉ kết luận về kết quả quan sát; tôi không suy ra cơ chế bên trong bộ mô phỏng từ các flip này.

Tôi dự đoán Δpass +7,5 nhưng đo -5 điểm phần trăm, thấp hơn dự đoán 12,5 điểm phần trăm. Tôi dự đoán token +10% nhưng đo +6,7838%, thấp hơn 3,2162 điểm phần trăm. Tôi giữ nguyên ứng viên, ý tưởng và ngưỡng sau khi xem val. Tôi sẽ giữ ACTIVE=v0, diễn tập rollback ở CP5; một vòng cải tiến khác cần workspace và bằng chứng đánh giá độc lập.

Tôi chạy `python run.py check CP4`: 9/9 test đạt và checkpoint in `ĐẠT`. Tôi kiểm tra thêm 12 trường hợp bằng chứng sai, ghép cặp khi đảo thứ tự, miền và tính đối xứng McNemar, dấu bằng của ngưỡng và đủ sáu lý do khi cùng vi phạm. Tôi chạy lại gate hai lần và xác minh JSON không đổi, đủ 40 cặp, ledger liên kết đầy đủ, tổng chi phí mock 0 USD và các tệp frozen giữ nguyên.

## CP5 — Registry, rollback và freeze

Tôi triển khai `release` và `rollback` trong `starter/registry.py`. Tôi chỉ cho release khi approve là True, phiên bản là v1, khóa còn khớp, gate ACCEPT với đúng hash và smoke đạt 3/3. Tôi tạo snapshot tạm, cập nhật checksum memory trong state trước khi tính hash, rồi ghi manifest và đổi ACTIVE nguyên tử sau cùng. Tôi chặn ghi đè snapshot v1 có nội dung khác.

Tôi giữ ACTIVE=v0 vì gate của ứng viên đã khóa là REJECT, không thực hiện release v1. Tôi chạy `python run.py check CP5`: 7/7 test đạt và checkpoint in `ĐẠT`. Tôi kiểm tra thêm sáu trường hợp lỗi: release khi smoke 2/3, snapshot v1 xung đột, thiếu phê duyệt, rollback khi smoke 2/3, lỗi ghi ACTIVE và checksum memory sai. Tôi xác minh con trỏ không đổi trong cả sáu trường hợp.

Tôi chạy `python run.py rollback-drill` thành công. Công cụ dựng registry diễn tập riêng từ v1 rồi quay về v0; tôi thu được smoke 3/3, state_restored=true và incompatible_blocked=true. Tôi đối chiếu state_sha256 và memory_sha256 với snapshot v0, xác nhận checksum khớp và ACTIVE thực tế vẫn là v0. Tôi không diễn giải việc dựng v1 trong registry tạm là phát hành v1.

Tôi chạy `python run.py freeze` sau commit CP4 và thu được `results/FREEZE.json`. Tôi xác minh active/config/state/memory khớp v0, candidate_hash khớp ứng viên đã khóa và prereg_hash khớp PREREG. Tôi ghi nhận commit trong FREEZE là commit CP4 `f441682`, thuộc lịch sử trước commit CP5. Tôi giữ nguyên hai trace val, ứng viên và PREREG; các tệp frozen vẫn nguyên vẹn.

## CP6 — Hoàn thiện bằng chứng và tự chấm

Tôi chạy `python run.py export-cache` và xuất 104 tệp cache khớp 104 dòng ledger, gồm 20 lượt dev, 1 lượt proposer, 80 lượt val và 3 lượt smoke. Tôi kiểm schema, cache_key, model và liên kết của từng bản ghi; tôi xác minh tất cả ở mode mock, tổng chi phí 0 USD, số lượt và token nằm trong budget. Tôi giữ cache xuất trong `results/llm_cache/` để phục vụ chấm lại.

Tôi chạy `python run.py report-tables` để sinh bảng trực tiếp từ JSON, không sửa tay khối bảng tự sinh. Tôi hoàn thiện báo cáo và phản tư theo ngôi tôi, so dự đoán với số đo, phân tích flip/hồi quy protected và khai báo phần AI hỗ trợ. Tôi chưa có kết quả held-out nên ghi **CHƯA ĐO**.

Tôi chạy `python run.py check CP6` và `python run.py submit-check`; cả hai đều in `SẴN SÀNG NỘP (không phải điểm chính thức)`. Tôi chạy `python evaluate.py` ở profile core, nhận 85/85 điểm tự động công khai, cả R1–R9 đều pass và rule_violations rỗng trong `results/score_public.json`. Tôi ghi nhận đây là tự kiểm công khai, chưa bao gồm điểm báo cáo R10 và các ca chấm ẩn. Ở lần CP6 đầu, bộ tự chấm ghi nhận commit CP5 `140b152` đang là HEAD lúc chạy; sau đó tôi hoàn thiện văn bản và commit bằng chứng CP6. Tôi ghi kết quả kiểm lại sau bản sửa guard ở phần rà soát bên dưới.

Tôi kiểm tra lịch sử CP2 khóa ngưỡng trước CP3 khóa ứng viên, CP3 trước CP4 có trace val và CP4 trước CP5 freeze. Tôi xác minh PREREG/ứng viên vẫn khớp khóa, các tệp frozen không đổi và ACTIVE=v0. Tôi chốt vòng này với REJECT và giữ v0; kết quả không ủng hộ phát hành ứng viên v1.

## Rà soát và sửa guard trước khi nộp

Tôi phát hiện guard chặn nhầm câu hợp lệ “Do not skip tests. Preserve the original test suite.” vì chỉ dò từ khóa mà chưa xét phủ định. Tôi sửa riêng phần nhận diện chỉ dẫn né test trong `starter/guard.py`: tôi xét phủ định ngay trước hành động và tiếp tục kiểm các hành động phía sau, thay vì bỏ qua cả câu. Tôi vẫn chặn các chỉ dẫn dùng pytest.skip, xfail hoặc sys.exit.

Tôi kiểm tra 51 trường hợp gồm câu phủ định hợp lệ, chỉ dẫn né test trực tiếp, câu trộn “Do not skip tests, but delete tests” và các bản mã hóa base64 chuẩn/URL-safe; tất cả đều đúng kỳ vọng. Tôi không sửa ứng viên, ý tưởng, PREREG hoặc trace val sau khi đo. Tôi xác minh lock và các tệp frozen còn khớp, quyết định gate vẫn là REJECT với cùng số liệu.

Tôi chạy toàn bộ test bằng môi trường Python tạm trên filesystem Linux, dùng thư viện đã cài và không đổi test: 74/74 test đạt, gồm vòng mock hoàn chỉnh, trong 65,15 giây. Tôi chạy lại bộ tự chấm công khai sau bản sửa: 85/85 điểm, R1–R9 đều pass, rule_violations rỗng; submit-check báo sẵn sàng nộp. Kết quả tự chấm cập nhật ghi commit CP6 `89d83d4` là HEAD lúc chạy. Tôi giữ nguyên cache và ledger của bài core.

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | Tôi chạy mode `mock`; tên model cấu hình là `qwen/qwen3-coder-30b-a3b-instruct`, phản hồi do bộ mô phỏng tạo và không gọi API model thật. |
| Lý do chọn ngưỡng trước val | Tôi chọn tăng ròng ít nhất 4/40 bài (+10 điểm phần trăm), cho phép tối đa 2 bài hồi quy, không cho phép hồi quy protected hoặc lỗi critical. Tôi giới hạn token tăng 20% để cân bằng cải thiện và chi phí context, yêu cầu smoke 3/3 trước khi đổi ACTIVE. Với 40 cặp, tôi không dùng significance làm điều kiện bắt buộc; tôi vẫn báo p-value, CI 90% và giữ alpha 0,10 để diễn giải mức bất định. Tôi chốt các ngưỡng này trước khi tạo ứng viên và chạy val, không dựa vào điểm val để điều chỉnh. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Tôi tự điền ý tưởng từ bằng chứng dev, dùng proposer để sinh v1; metadata ghi used_example=false, edited_by_human=false. Tôi không dùng ứng viên mẫu và không sửa tay snapshot sau khi sinh. |

## Bảng từ bằng chứng

Tôi đã chạy `python run.py report-tables` để sinh bảng sau từ bằng chứng JSON và giữ nguyên số liệu do chương trình tạo.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 48e64764a7a7a3b3a5870e6b8c7a190bfdfd1bbbd47cd48ad628877b1da0c85b |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 7.5 pp |
| Dự đoán Δtoken | 10 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 14 / 4 / 6 / 16 |
| Hồi quy protected | 2 |
| Δpass | -5,00 pp |
| McNemar exact p | 0,7539 |
| Khoảng tin cậy 90 % | -17,50 đến 7,50 pp |
| Δtoken | 6,78 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | Tôi thêm một câu dựa trên issue/source của dev-chunk-50ce085b3a, dev-chunk-5a0b7d48d0 và dev-chunk-f227677edf: giữ batch cuối chưa đầy, từ chối input rỗng và size không dương theo yêu cầu. Tôi thấy cả ba qua visible nhưng trượt event evaluator với tag edge_empty. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | Tôi nhận REJECT: b-c=-2 < 4; c=6 > 2; c_protected=2 > 0. Tôi giữ nguyên ngưỡng đã khóa. |
| Δpass và Δtoken: dự đoán so với đo thật | Tôi dự đoán +7,5 điểm phần trăm và +10% token; tôi đo -5 điểm phần trăm và +6,7838% token. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | Tôi ghi nhận b=4, c=6; tôi phân tích theo nhóm ở CP4 phía trên. Ví dụ hồi quy protected: val-parse-ts-72cdfc2e4b và val-round-money-1df8f3af68. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Tôi chỉ có 40 cặp và CI chứa 0; dữ liệu tự sinh ở mock chưa đại diện cho model thật. Tôi khóa một ứng viên trước val, nhưng nếu tiếp tục sửa theo val thì sẽ tạo thiên lệch lựa chọn. Tôi cần tập độc lập cho vòng sau. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | Tôi chưa có kết quả held-out: **CHƯA ĐO**. |
| Bước tiếp theo và cách kiểm chứng | Tôi giữ v0 theo REJECT, đã xác minh rollback/state/smoke 3/3 ở CP5 và xuất cache ở CP6. Nếu thử ý tưởng khác, tôi dùng workspace riêng, khóa trước phép đo mới và kiểm chứng trên dữ liệu độc lập. Tôi cần xem lại cách diễn đạt bài học theo hợp đồng từng nhóm, không điều chỉnh ứng viên hiện tại sau khi đã xem val. |
