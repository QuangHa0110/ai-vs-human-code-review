# AI review mã so với người review: nghiên cứu thực nghiệm trên pull request của các dự án Java mã nguồn mở

Đề tài C3, Chuyên đề 1, Thạc sỹ Khoa học Máy tính · Nhóm 5 người · Bản ngày 03/12/2026, bảo vệ 05/12/2026.

> **Trạng thái số liệu.** Bản này gồm ba đợt chạy cùng ma trận (439 review mỗi đợt, cùng mã ở mốc `1914117`, cùng gói đầu vào): **đợt 1** (29–30/11) là đợt chính, **đợt 2** và **đợt 3** (02–03/12) là đợt lặp lại. Số của cả ba đợt đã được tính lại từ review và judgment thô, khớp với bảng được nộp của từng đợt. Nhóm **không chấm tay**, nên tỉ lệ nhiễu thật, tỉ lệ người bỏ sót, precision hiệu chỉnh và kappa giữa giám khảo và người được ghi là **chưa đánh giá**.

## Tóm tắt

Nhóm chạy hai mô hình AI, Claude Sonnet 5.5 (qua Claude Code CLI) và GPT gpt-6.2-sol (qua Codex CLI), làm người review trên pull request (PR) Java đã có nhận xét của người. Mỗi mô hình chạy ở hai chế độ: chỉ đọc diff, và agent (được tự đọc repo ở commit gốc, chỉ đọc). Dữ liệu gồm ba bộ:
- **D1:** 25 PR từ AACR-Bench, có nhãn chuyên gia.
- **D2:** 56 PR mới thu thập, tạo sau mốc dữ liệu huấn luyện của cả hai mô hình.
- **D3:** 15 PR từ SWE-PRBench, dùng để hiệu chuẩn với kết quả đã công bố.

Một mô hình làm giám khảo, ghép góp ý AI với vấn đề người đã nêu; giám khảo được kiểm tra chéo bằng mô hình họ khác. Toàn bộ ma trận được ba thành viên chạy riêng.

Kết quả chính:
1. **AI bắt lại khoảng 10–40% vấn đề người đã nêu** (khoảng qua ba đợt trên D1 và D2).
   - Claude, trung bình ba đợt: 36–39% trên D1, 15–17% trên D2.
   - GPT: 17–18% trên D1, 13–14% trên D2.
   - Trên D3, Claude đạt 12–24%; SWE-PRBench công bố 15–31%.
2. **Phần lớn góp ý AI không khớp với vấn đề nào người đã nêu:** 51–70% trên D1 và 73–83% trên D2. Đây là cận trên của tỉ lệ nhiễu, không phải tỉ lệ nhiễu thật.
3. **Trên D1, Claude bắt được nhiều hơn GPT, lặp lại ở cả ba đợt.** Chênh lệch +17 đến +28 điểm phần trăm, mọi p thô < 0,05 (kiểm định hoán vị theo cụm PR). Sau hiệu chỉnh Holm trên cả 4 phép so sánh chính, chỉ đợt 2 còn đạt ý nghĩa cho cả hai chế độ trên D1.
4. **Trên D2 không thấy khác biệt ổn định giữa hai mô hình.** Chênh lệch từ −1,5 đến +11 điểm; một p < 0,05 ở đợt 1 (D2 agent, p = 0,032) không lặp lại ở hai đợt sau (p = 0,91 và 0,97).
5. **Cho AI tự đọc repo (agent) không cải thiện có ý nghĩa** so với chỉ đọc diff, ở cả ba đợt (mọi p ≥ 0,32).
6. **Trên tập vấn đề hợp lệ của D1 đã gộp người và AI (158 vấn đề), người review gốc phủ 30,4%, Claude phủ 38–42%, GPT 16–22%.** Đây là độ phủ *tương đối* trên tập gộp và thiên về AI, vì 70% vấn đề trong tập do các mô hình AI đề xuất.

## 1. Bối cảnh và khoảng trống

Review mã là khâu tốn công trong phát triển phần mềm, và các công cụ AI review (CodeRabbit, Copilot review, Claude Code, Codex) đang được dùng rộng rãi. Câu hỏi thực tế là: AI review có bắt được những gì người review bắt được không, và có bao nhiêu góp ý AI chỉ là nhiễu?

Các nghiên cứu gần nhất (chi tiết trong `docs/related-work.md`):
- **SWE-PRBench** (2026): AI bắt lại 15–31% nhận xét của người. Dữ liệu 69% là Python, chỉ 15 PR Java. Nghiên cứu này không kiểm tra liệu góp ý không khớp có phải lỗi người bỏ sót, và chỉ kiểm chứng giám khảo bằng rubric.
- **SWR-Bench** (FSE 2026): precision của hầu hết công cụ dưới 10%. Chỉ có Python, không kiểm định thống kê, và coi mọi góp ý không khớp là sai.
- **AACR-Bench** (2026): đáp án gộp nhận xét người với góp ý AI đã được 80 kỹ sư xác minh. Có Java, nhưng không phân tích theo góc người so với AI.

Đề tài nhắm vào năm khoảng trống. Cột cuối ghi mức đạt được trong bản này.

| # | Khoảng trống | Mức đạt được |
|---|---|---|
| 1 | **Java** gần như chưa được khảo sát | Đã làm |
| 2 | **Phân rã nhiễu:** góp ý không khớp là nhiễu thật hay lỗi người bỏ sót | **Chưa làm** (cần chấm tay) |
| 3 | **Kiểm định thống kê có ghép cặp** giữa các mô hình, có tính độ dao động | Đã làm, thêm hai đợt lặp lại |
| 4 | **Kiểm chứng giám khảo LLM** | Một phần: giám khảo khác họ; chưa có nhãn người |
| 5 | **Baseline của người** trên tập vấn đề hợp lệ do chuyên gia xác minh | Đã làm trên D1 |

## 2. Câu hỏi nghiên cứu

- **RQ1 — Trùng khớp:** AI phát hiện lại được bao nhiêu phần trăm vấn đề người review đã nêu?
- **RQ2 — Nhiễu:** Bao nhiêu phần trăm góp ý AI không khớp với vấn đề nào người đã nêu? (Câu hỏi ban đầu về nhiễu thật và lỗi người bỏ sót chưa trả lời được.)
- **RQ3 — So sánh mô hình:** Claude và GPT có khác nhau có ý nghĩa thống kê không, và kết quả có lặp lại không?
- **RQ4 — Loại vấn đề:** AI mạnh và yếu ở loại vấn đề nào?
- **RQ5 — Người so với AI:** Trên tập vấn đề hợp lệ đã gộp, độ phủ của người review so với từng mô hình ra sao?
- **RQ6 — Ngữ cảnh:** Khi được tự đọc repo (agent) thay vì chỉ đọc diff, trùng khớp và tỉ lệ không khớp thay đổi thế nào?

## 3. Dữ liệu

| Bộ | Nguồn | PR | Vấn đề tham chiếu | Ghi chú |
|---|---|---|---|---|
| **D1** | AACR-Bench v1, phần Java (elasticsearch, keycloak, dbeaver, kestra, spring-ai-alibaba) | 25 | 158 hợp lệ (48 gốc người, 110 gốc AI), 38 "negative" | Nhãn chuyên gia. Bỏ 5 trong 7 PR keycloak vì commit gốc không còn trên GitHub (404). |
| **D2** | Thu thập mới từ apache/flink, apache/iceberg, apache/kafka, trinodb/trino; PR tạo 01/08–20/11/2026 | 56 (thu 60, giữ 56 sau phân loại) | 143 nhận xét người hợp lệ | Tạo **sau** mốc dữ liệu huấn luyện của cả hai mô hình (06/2026), nên không thể đã được học. |
| **D3** | SWE-PRBench, phần đánh giá (3 Java + 12 Python) | 15 | 41 (29 không có số dòng); 4 PR không có tham chiếu | Chỉ để hiệu chuẩn với kết quả đã công bố. |

**Thu thập D2.**
- Tìm PR theo từng tháng, rồi đánh giá theo thứ tự xáo trộn có seed cố định, dừng khi đủ 15 PR đạt chuẩn mỗi repo. Cách này cho ra một mẫu ngẫu nhiên lặp lại được.
- Đã đánh giá 1.949 PR. Lý do loại: quá ít nhận xét thực chất (1.824), tỉ lệ bot cao (38), diff Java quá lớn (27).
- Mô hình phân loại từng nhận xét người theo loại vấn đề và loại nhận xét không hợp lệ. Phân bố: kiểm thử 54, thiết kế 38, lỗi logic 18, phong cách 18, xử lý lỗi 8, hiệu năng 7.

**Ẩn danh.**
- Tên đăng nhập GitHub của người review được thay bằng mã giả (`reviewer_xxxxxxxx`) có salt bí mật.
- Pilot phát hiện bộ ẩn danh làm hỏng annotation Java (`@Nullable`), thẻ Javadoc và decorator Python. Lỗi đã được sửa và cả ba bộ được nạp lại (mục 4.5).

Ba đợt chạy dùng chung một gói đầu vào đóng băng (`datasets/c3-input.zip`, SHA-256 `fabd9aa7…f153fe6`).

## 4. Phương pháp

### 4.1 Người review AI

| Mô hình | Công cụ | Đợt 1 | Đợt 2 | Đợt 3 |
|---|---|---|---|---|
| Claude Sonnet 5.5 (`claude-sonnet-5-5`) | Claude Code CLI, review | 2.1.195 | 2.1.333 | 2.1.330 (D1, D3); 2.1.334 (D2) |
| Claude (giám khảo) | Claude Code CLI, judge | 2.1.195 | 2.1.333 và 2.1.334 | 2.1.334 |
| GPT gpt-6.2-sol | Codex CLI | 0.172.0 | 0.172.0 | 0.166.0 |

- **Prompt:** dùng chung cho hai mô hình và cho cả ba đợt. Prompt chỉ chứa diff, không chứa tiêu đề, mô tả PR hay thảo luận, để tránh lộ đáp án.
- **Đầu ra:** mảng JSON `{file, line, comment, category}`. Nếu không đọc được JSON, hệ thống thử lại tối đa 3 lần.
- **Chế độ diff:** chạy trong thư mục tạm rỗng và không có công cụ đọc file.
- **Chế độ agent:** chạy trong bản checkout của commit gốc (trước khi sửa theo review) và chỉ được dùng công cụ đọc (Read/Glob/Grep). Mọi lệnh gọi công cụ ngoài bản checkout hoặc có quyền ghi đều bị ghi lại và loại.
- **Số lần chạy trong một đợt:** mọi cấu hình chạy 1 lần. Riêng D1 chế độ diff chạy 3 lần để đo độ dao động. Chỉ số chính chỉ dùng lần chạy 1.

### 4.2 Giám khảo

- **Giám khảo chính:** Claude. Mỗi PR nhận danh sách vấn đề tham chiếu và danh sách góp ý AI, rồi trả về các cặp `[ref_id, ai_index]` cùng nói về một vấn đề.
- **Giám khảo phụ:** GPT (khác họ), chấm lại 20% PR được chọn ngẫu nhiên, chế độ diff. Mục đích là kiểm tra hiện tượng "chấm họ nhà mình".
- **Kiểm chứng với người:** không thực hiện (mục 4.6).

### 4.3 Chỉ số và kiểm định

- **Recall:** số vấn đề tham chiếu được ít nhất một góp ý AI khớp, chia cho tổng số vấn đề tham chiếu. Tính gộp trên mọi PR. Khoảng tin cậy 95% bằng bootstrap theo PR.
- **Tỉ lệ không khớp:** số góp ý AI không khớp với vấn đề tham chiếu nào, chia cho tổng số góp ý AI. Đây là **cận trên** của tỉ lệ nhiễu.
- **RQ3:**
  - Kiểm định chính: hoán vị theo cụm PR, đổi nhãn mô hình trong từng PR.
  - Hiệu chỉnh Holm đồng thời trên 4 phép so sánh chính (D1/D2 × diff/agent). Hiệu chỉnh Holm trong từng bộ được ghi thêm để tham khảo.
  - Kiểm định khám phá: McNemar chính xác trên từng vấn đề tham chiếu.
- **RQ6:** chênh lệch recall gộp giữa agent và diff trên cùng PR, kèm p-value hoán vị theo cụm PR.
- **Đồng thuận giám khảo:** tỉ lệ đồng ý và kappa Cohen trên từng vấn đề tham chiếu (được khớp hay không).

### 4.4 Lặp lại giữa các thành viên

- Mỗi thành viên chạy lại toàn bộ ma trận trên máy riêng theo `docs/experiment-run-guide.md`, rồi nộp review, judgment và bảng kết quả.
- Ba đợt dùng **cùng tập PR**. Chúng đo độ ổn định của phép đo, **không làm tăng cỡ mẫu**. Vì vậy không gộp p-value và không cộng số PR. "Trung bình ba đợt" chỉ là thống kê mô tả.
- **Kiểm tra dữ liệu nộp:**
  - Đủ 439 review, 439 judgment chính và 32 judgment phụ ở mỗi đợt, không có lỗi chạy hay lỗi đọc JSON.
  - Diff đầu vào và prompt hệ thống giống nhau giữa ba đợt.
  - Không có vị trí nào hai đợt cho danh sách góp ý (khác rỗng) giống hệt nhau.
  - Tính lại 9 bảng CSV từ dữ liệu thô khớp hoàn toàn với bảng đã nộp.

### 4.5 Pilot và đóng băng prompt

Pilot chạy 8 PR D2 tháng 07/2026, không trùng với tập chính. Pilot tìm ra năm lỗi và tất cả đã được sửa trước khi chạy chính:
1. Bộ ẩn danh làm hỏng văn bản tham chiếu.
2. Claude agent đoán đường dẫn tuyệt đối, khiến 6/8 lượt bị loại. Sau khi prompt nói rõ chỉ dùng đường dẫn tương đối, không còn lượt nào bị loại.
3. Giám khảo viết giải thích trước JSON.
4. Giám khảo không chạy tiếp được sau khi bị ngắt.
5. Giám khảo thỉnh thoảng báo lỗi, nên được cho thử lại 3 lần.

Prompt được đóng băng ở tag `prompt-freeze-1205`. Prompt giám khảo được siết thêm một lần trong lúc chạy đợt 1 (yêu cầu chép `ref_id` nguyên văn); prompt review không đổi. Hai đợt lặp lại dùng prompt sau khi siết.

**Lực thống kê.** Với α = 0,05/3 và lực 0,8, D2 hiện có (56 PR, 143 vấn đề) chỉ phát hiện được chênh lệch recall khoảng **13 điểm phần trăm**. Thiết kế ban đầu nhắm 10 điểm và cần khoảng 116 PR.

### 4.6 Thay đổi so với thiết kế ban đầu

Các thay đổi về phạm vi chạy được ghi trong `docs/specs/2026-11-29-c3-run-scope-1205.md`:
- Chưa chạy DeepSeek, chỉ còn hai mô hình. Vì vậy RQ3 chuyển từ Cochran's Q sang một cặp Claude–GPT.
- D2 giảm còn khoảng 60 PR.
- Chỉ D1 chế độ diff được chạy 3 lần.

Sau đợt chạy, nhóm quyết định thêm:
- **Bỏ bước chấm tay.** RQ2 chỉ báo cáo tỉ lệ không khớp. Tỉ lệ nhiễu thật, tỉ lệ người bỏ sót, precision hiệu chỉnh và kappa giám khảo–người là **chưa đánh giá**.
- **Thêm các đợt lặp lại** do thành viên khác chạy (mục 4.4).

## 5. Kết quả

Số góp ý AI ở lần chạy 1, theo thứ tự đợt 1 / 2 / 3:

| Bộ | Claude (diff) | Claude (agent) | GPT (diff) | GPT (agent) |
|---|---|---|---|---|
| D1 | 133 / 140 / 124 | 133 / 106 / 108 | 73 / 78 / 74 | 66 / 100 / 75 |
| D2 | 116 / 104 / 70 | 130 / 84 / 67 | 77 / 98 / 79 | 78 / 139 / 109 |
| D3 | 81 / 77 / 65 | — | — | — |

Số góp ý dao động mạnh giữa các đợt, nhất là ở D2 (Claude agent từ 67 đến 130). Trong đợt 1, Claude agent gọi 75 lệnh đọc trên D1 và 256 lệnh trên D2, tất cả đều trong bản checkout.

### RQ1 — Trùng khớp với người

![Recall theo cấu hình, đợt 1](../../results/rq1_recall.png)

| Bộ | Mô hình, chế độ | Đợt 1 [KTC 95%] | Đợt 2 | Đợt 3 | Trung bình |
|---|---|---|---|---|---|
| D1 (48 vấn đề gốc người) | Claude diff | 0,396 [0,231; 0,590] | 0,396 | 0,375 | 0,389 |
| | Claude agent | 0,333 [0,190; 0,514] | 0,375 | 0,375 | 0,361 |
| | GPT diff | 0,167 [0,067; 0,311] | 0,167 | 0,208 | 0,181 |
| | GPT agent | 0,167 [0,057; 0,320] | 0,188 | 0,167 | 0,174 |
| D2 (143 vấn đề) | Claude diff | 0,175 [0,110; 0,248] | 0,175 | 0,112 | 0,154 |
| | Claude agent | 0,210 [0,137; 0,288] | 0,147 | 0,140 | 0,166 |
| | GPT diff | 0,112 [0,067; 0,162] | 0,140 | 0,126 | 0,126 |
| | GPT agent | 0,105 [0,060; 0,154] | 0,161 | 0,147 | 0,138 |
| D3 (41 vấn đề) | Claude diff | 0,244 [0,086; 0,500] | 0,171 | 0,122 | 0,179 |

- Trên D1, các đợt lệch nhau tối đa khoảng 4 điểm. Trên D2, lệch tới 7 điểm.
- Trên D3, hai đợt nằm trong khoảng 15–31% của SWE-PRBench; đợt 3 (0,122) thấp hơn, dù khoảng tin cậy rất rộng [0,000; 0,379]. D3 nhỏ nên chỉ cho biết pipeline ra kết quả cùng cỡ.
- Recall trên D2 thấp hơn hẳn D1. Có hai giải thích có thể:
  - D1 là các vấn đề người đã nêu *và* được chuyên gia xác minh, còn D2 là nhận xét thô được lọc tự động.
  - D2 nằm sau mốc dữ liệu huấn luyện, nên mô hình không thể đã thấy các PR này (mục 6).

### RQ2 — Góp ý không khớp

Tỉ lệ góp ý AI không khớp với vấn đề tham chiếu nào (đợt 1 / 2 / 3):

| Bộ | Claude diff | Claude agent | GPT diff | GPT agent |
|---|---|---|---|---|
| D1 | 0,534 / 0,564 / 0,540 | 0,564 / 0,509 / 0,528 | 0,616 / 0,641 / 0,622 | 0,621 / 0,700 / 0,667 |
| D2 | 0,802 / 0,779 / 0,771 | 0,754 / 0,774 / 0,731 | 0,792 / 0,786 / 0,759 | 0,808 / 0,835 / 0,817 |
| D3 | 0,889 / 0,896 / 0,923 | — | — | — |

- Tỉ lệ này khá ổn định giữa các đợt, dù số góp ý thay đổi nhiều.
- Đây chỉ là **cận trên** của tỉ lệ nhiễu. Ở D1, tập tham chiếu đã chứa cả vấn đề hợp lệ do AI đề xuất, nên tỉ lệ không khớp thấp hơn hẳn D2.
- **Tỉ lệ nhiễu thật, tỉ lệ người bỏ sót và precision hiệu chỉnh: chưa đánh giá.** Nhóm không kết luận bao nhiêu góp ý không khớp là sai.

### RQ3 — So sánh Claude và GPT

Chênh lệch recall Claude − GPT, với p hoán vị (p) và p sau hiệu chỉnh Holm trên 4 phép (H4):

| Bộ, chế độ | Đợt 1 | Đợt 2 | Đợt 3 |
|---|---|---|---|
| D1 diff | +0,243; p 0,015; H4 0,061 | +0,279; p 0,001; H4 0,004 | +0,170; p 0,046; H4 0,139 |
| D1 agent | +0,188; p 0,025; H4 0,074 | +0,192; p 0,015; H4 0,044 | +0,214; p 0,013; H4 0,052 |
| D2 diff | +0,071; p 0,127; H4 0,127 | +0,036; p 0,481; H4 0,961 | −0,015; p 0,604; H4 1,000 |
| D2 agent | +0,110; p 0,032; H4 0,074 | −0,007; p 0,913; H4 0,961 | −0,003; p 0,974; H4 1,000 |

Hiệu chỉnh Holm chỉ trong bộ D1 (diff; agent), để tham khảo: đợt 1 0,031; 0,031 · đợt 2 0,002; 0,015 · đợt 3 0,046; 0,026.

McNemar khám phá trên từng vấn đề (chỉ Claude bắt / chỉ GPT bắt, p):

| Bộ, chế độ | Đợt 1 | Đợt 2 | Đợt 3 |
|---|---|---|---|
| D1 diff | 13 / 2; 0,007 | 12 / 1; 0,003 | 10 / 2; 0,039 |
| D1 agent | 9 / 1; 0,021 | 11 / 2; 0,022 | 11 / 1; 0,006 |
| D2 diff | 18 / 9; 0,122 | 18 / 13; 0,473 | 6 / 8; 0,791 |
| D2 agent | 24 / 9; 0,014 | 15 / 17; 0,860 | 9 / 10; 1,000 |

**Độ dao động giữa 3 lần chạy trong cùng một đợt** (D1, chế độ diff):

| Mô hình | Độ lệch chuẩn recall (đợt 1 / 2 / 3) | Jaccard trung bình của tập vấn đề được khớp |
|---|---|---|
| Claude | 0,026 / 0,026 / 0,000 | 0,88 / 0,81 / 0,89 |
| GPT | 0,000 / 0,017 / 0,020 | 0,96 / 0,93 / 0,92 |

**Diễn giải.**
- **D1:** chiều của chênh lệch giống nhau ở cả ba đợt và cả hai chế độ, và lớn hơn nhiều so với độ dao động trong đợt lẫn giữa các đợt. Mức ý nghĩa phụ thuộc cách hiệu chỉnh: mọi p thô < 0,05, nhưng với Holm trên 4 phép chỉ đợt 2 đạt cho cả hai chế độ.
- **D2:** không có bằng chứng ổn định về khác biệt. Mọi chênh lệch đều dưới ngưỡng 13 điểm mà D2 đủ lực phát hiện.
- **Kết luận của nhóm:** "Trên D1, Claude có recall cao hơn GPT một cách lặp lại được; trên D2 chưa đủ bằng chứng."
- **Số góp ý:** trên D1 chế độ diff, Claude viết nhiều hơn GPT khoảng 1,7–1,9 lần, nên một phần chênh lệch có thể đến từ số lượng. Trên D2 quan hệ này đảo chiều ở hai đợt lặp lại (chế độ agent), cùng lúc với việc chênh lệch recall biến mất. Nhóm chưa kiểm định mối liên hệ này.

### RQ4 — Loại vấn đề

D1, theo loại vấn đề của AACR-Bench. Số vấn đề được khớp ở đợt 1 / 2 / 3:

| Loại | Số vấn đề | Claude diff | GPT diff | Claude agent | GPT agent |
|---|---|---|---|---|---|
| Lỗi code (Code Defect) | 11 | 7 / 7 / 7 | 3 / 4 / 5 | 7 / 7 / 7 | 4 / 4 / 4 |
| Bảo trì và dễ đọc | 30 | 8 / 7 / 7 | 1 / 1 / 1 | 5 / 8 / 7 | 1 / 2 / 1 |
| Hiệu năng | 6 | 3 / 5 / 3 | 4 / 3 / 4 | 3 / 2 / 4 | 3 / 3 / 3 |
| Bảo mật | 1 | 1 / 0 / 1 | 0 / 0 / 0 | 1 / 1 / 0 | 0 / 0 / 0 |

D2, theo loại của nhóm. Recall trung bình ba đợt (thấp nhất–cao nhất):

| Loại | Số vấn đề | Claude diff | Claude agent | GPT diff | GPT agent |
|---|---|---|---|---|---|
| Lỗi logic | 18 | 0,28 (0,22–0,39) | 0,30 (0,17–0,39) | 0,31 (0,28–0,33) | 0,41 (0,28–0,56) |
| Xử lý lỗi | 8 | 0,25 (0,12–0,38) | 0,21 (0,12–0,38) | 0,08 (0,00–0,12) | 0,25 (0,00–0,50) |
| Phong cách / đặt tên / tài liệu | 18 | 0,20 (0,17–0,28) | 0,19 (0,17–0,22) | 0,07 (0,06–0,11) | 0,07 (0,06–0,11) |
| Kiểm thử | 54 | 0,12 (0,07–0,17) | 0,14 (0,13–0,15) | 0,10 (0,07–0,11) | 0,11 (0,09–0,13) |
| Thiết kế / bảo trì | 38 | 0,11 (0,03–0,18) | 0,15 (0,05–0,21) | 0,11 (0,11–0,11) | 0,08 (0,08–0,08) |
| Hiệu năng | 7 | 0,10 (0,00–0,14) | 0,05 (0,00–0,14) | 0,14 (0,00–0,29) | 0,00 (0,00–0,00) |

- Trên D2, **lỗi logic** là loại AI bắt tốt nhất (trung bình cao nhất ở cả bốn cấu hình). **Kiểm thử** và **thiết kế**, hai loại người nêu nhiều nhất, đều thấp (0,08–0,15). Hai loại này đòi hỏi hiểu ý đồ và quy ước của dự án.
- Trên D1, khoảng cách Claude–GPT ổn định nhất ở **bảo trì và dễ đọc** và **lỗi code**; ở hiệu năng thì không nhất quán.
- Nhiều ô chỉ có vài vấn đề, nên đây là quan sát khám phá.
- Loại của D1 chưa được ánh xạ sang loại của nhóm, nên chỉ số "recall bỏ phong cách" trên D1 bằng recall đầy đủ.

### RQ5 — Người so với AI trên tập gộp (D1)

Tập gồm 158 vấn đề hợp lệ do chuyên gia AACR-Bench xác minh, gộp nguồn người và AI:

| Bên | Độ phủ diff (đợt 1 / 2 / 3) | Độ phủ agent (đợt 1 / 2 / 3) |
|---|---|---|
| Người review gốc | 0,304 (48/158), cố định | như diff |
| Claude | 0,418 / 0,405 / 0,418 | 0,424 / 0,380 / 0,392 |
| GPT | 0,184 / 0,177 / 0,184 | 0,158 / 0,222 / 0,171 |

- Người review gốc nêu 58 nhận xét, trong đó 48 được chuyên gia xác nhận hợp lệ (precision 0,83).
- Claude phủ nhiều vấn đề hơn người ở cả ba đợt, nhưng tập này **thiên về AI**: 110/158 vấn đề do 6 mô hình AI đề xuất, trong đó có các phiên bản Claude và GPT cũ. Vì vậy đây là độ phủ tương đối, không được hiểu là "AI giỏi hơn người".
- Precision của AI trên tập này: chưa đánh giá.

### RQ6 — Ngữ cảnh: agent so với diff

Δ recall (agent − diff) và p, kèm Δ tỉ lệ không khớp:

| Bộ, mô hình | Δ recall: đợt 1 | Δ recall: đợt 2 | Δ recall: đợt 3 | Δ không khớp (đợt 1 / 2 / 3) |
|---|---|---|---|---|
| D1 Claude | −0,063 (p 0,32) | −0,021 (p 0,43) | 0,000 (p 1,00) | +0,030 / −0,055 / −0,013 |
| D1 GPT | 0,000 (p 1,00) | +0,021 (p 0,56) | −0,042 (p 0,50) | +0,005 / +0,059 / +0,045 |
| D2 Claude | +0,035 (p 0,37) | −0,028 (p 0,72) | +0,028 (p 0,49) | −0,048 / −0,005 / −0,040 |
| D2 GPT | −0,007 (p 0,94) | +0,021 (p 0,53) | +0,021 (p 0,48) | +0,015 / +0,049 / +0,057 |

- Không thay đổi recall nào có ý nghĩa, và chiều thay đổi đổi dấu giữa các đợt.
- Với GPT, tỉ lệ không khớp ở chế độ agent cao hơn diff ở cả sáu ô; đây là quan sát chưa kiểm định.
- Kết quả phù hợp với SWE-PRBench (thêm ngữ cảnh, recall không tăng) và AACR-Bench (agent có precision cao nhưng recall thấp).

### Kiểm chứng giám khảo

Giám khảo phụ GPT chấm lại 20% PR (chế độ diff). Mỗi ô: kappa (số vấn đề được khớp theo giám khảo chính / phụ):

| Bộ | Góp ý của | Số vấn đề | Đợt 1 | Đợt 2 | Đợt 3 |
|---|---|---|---|---|---|
| D1 (5 PR) | Claude | 23 | 0,82 (9 / 11) | 0,82 (10 / 10) | 1,00 (14 / 14) |
| D1 (5 PR) | GPT | 23 | 1,00 (2 / 2) | 1,00 (2 / 2) | 1,00 (3 / 3) |
| D2 (11 PR) | Claude | 28 | 0,87 (4 / 5) | 1,00 (2 / 2) | 0,00 (0 / 1) |
| D2 (11 PR) | GPT | 28 | 1,00 (1 / 1) | 0,51 (4 / 3) | 0,78 (2 / 3) |

- Trên D1, hai giám khảo khác họ đồng thuận cao (kappa 0,82–1,00).
- Trên D2, số lần khớp quá ít (0–5) nên kappa không ổn định; một lần lệch đủ đưa kappa về 0 dù tỉ lệ đồng ý vẫn là 0,96.
- Với góp ý của Claude, ở cả sáu ô, giám khảo GPT khớp được số vấn đề bằng hoặc nhiều hơn giám khảo Claude. Như vậy không thấy dấu hiệu giám khảo Claude ưu ái góp ý của Claude.
- Đồng thuận giữa hai LLM không thay thế được kiểm chứng với người.

## 6. Mối đe dọa đến tính hợp lệ

1. **Không có nhãn của người.** Không biết bao nhiêu góp ý không khớp là nhiễu thật hay lỗi người bỏ sót, và giám khảo LLM chưa được đối chiếu với người.
2. **Dao động giữa các đợt lớn hơn độ dao động trong đợt.** Độ lệch chuẩn trong đợt (≤ 0,026) chỉ đo trên D1 diff. Giữa các đợt, recall D2 lệch tới 7 điểm.
3. **Các đợt không phải bản sao đúng nghĩa.** Phiên bản CLI, máy, hệ điều hành và tài khoản khác nhau (mục 4.1), nên không tách được ngẫu nhiên của mô hình khỏi ảnh hưởng của công cụ.
   - Đợt 2: review Claude dùng hai tài khoản; chạy trên macOS; một số lượt GPT agent phải chạy lại do `git fetch` quá thời gian.
   - Hướng dẫn yêu cầu báo trước khi dùng phiên bản CLI khác; ghi chú bàn giao của đợt 2 cho biết chưa báo. Ghi chú bàn giao của hai đợt cũng không nêu đủ các phiên bản đã dùng, nên bảng ở mục 4.1 lấy từ metadata trong từng file.
4. **Lực thống kê thấp trên D2.** 56 PR chỉ đủ phát hiện chênh lệch khoảng 13 điểm.
5. **Rò rỉ dữ liệu huấn luyện ở D1.** PR của AACR-Bench (12/2024–12/2025) nằm trước mốc huấn luyện (06/2026), nên mô hình có thể đã thấy PR hoặc bản sửa. D2 được thu thập sau mốc để kiểm soát yếu tố này. Lợi thế của Claude chỉ rõ trên D1, nên không loại trừ được ảnh hưởng của rò rỉ.
6. **Tập gộp D1 thiên về AI.** 70% vấn đề hợp lệ do mô hình AI đề xuất, nên độ phủ của AI trên RQ5 được lợi.
7. **CLI thay cho API.** Không đặt được temperature hay seed của mô hình, và prompt hệ thống của công cụ khác nhau. Kết quả phản ánh "mô hình + công cụ", không phải mô hình thuần.
8. **Codex không ghi lệnh đọc file** (quan sát ở đợt 1, Codex CLI 0.172). Log chỉ có `agent_message`, không có `command_execution`, kể cả ở chế độ agent. GPT agent dùng trung vị 86 nghìn token đầu vào so với 22 nghìn ở chế độ diff, nên rõ ràng có đọc file, nhưng không kiểm chứng được từ log rằng chỉ đọc trong bản checkout. Với chế độ diff, việc GPT không đọc file dựa vào thư mục tạm rỗng và lượng token dư gần như không đổi giữa các PR.
9. **D3 có 29/41 tham chiếu không có số dòng**, và 12/15 PR là Python.

## 7. Kết luận và hướng phát triển

Trên PR Java, AI review bắt lại khoảng 1/10 đến 2/5 vấn đề người đã nêu. Claude Sonnet 5.5 bắt được nhiều hơn GPT gpt-6.2-sol trên D1 ở cả ba đợt chạy; trên D2 không thấy khác biệt ổn định. Cho AI tự đọc repo không giúp gì rõ rệt. Phần lớn góp ý AI không trùng với người, nhưng nghiên cứu này chưa cho biết bao nhiêu trong số đó là nhiễu thật.

Bài học phương pháp: một đợt chạy đơn lẻ có thể cho p < 0,05 mà không lặp lại (D2 agent). Nghiên cứu dùng mô hình qua CLI nên lặp lại toàn bộ phép đo trước khi kết luận.

**Hướng phát triển:**
- Chấm tay một mẫu góp ý không khớp để tách nhiễu thật khỏi lỗi người bỏ sót và kiểm chứng giám khảo. Công cụ lấy mẫu và hướng dẫn chấm đã có (`docs/annotation-guide.md`).
- Thêm DeepSeek để có ba mô hình như thiết kế ban đầu (Cochran's Q).
- Mở rộng D2 lên khoảng 120 PR để đủ lực phát hiện chênh lệch 10 điểm.
- Chạy nhiều lần cho mọi cấu hình, qua API để cố định phiên bản và temperature.
- Ánh xạ loại vấn đề của AACR-Bench sang loại của nhóm.

## Phụ lục: tái lập

- **Mã nguồn:** `src/c3/`; mốc chạy `1914117`; 332 bài kiểm thử pass, 1 bỏ qua.
- **Đợt 1:** `data/` (đã ẩn danh) và `results/*.csv`.
- **Đợt lặp lại:**
  - Đợt 2: gói bàn giao, SHA-256 `9e2e208a4527367b6c9bd8b6dee89afdc470f6b640fea1cc00b25e685c1e8a8a`.
  - Đợt 3: gói bàn giao, SHA-256 `e895828b0d70b411a639e73e0def39617a81cde2aa50c6d9e84a43e9b5feb92d`.
  - Hai gói ZIP được gửi qua kênh nội bộ, không nằm trong Git.
- **Lưu ý khi gộp:** record lưu đường dẫn nguồn theo hệ điều hành đã chạy (`data/prs/D1` hoặc `data\prs\D1`). Phân tích dữ liệu của hai đợt lặp lại trên Windows bằng `c3 analyze` sẽ bỏ mọi record và ra bảng rỗng mà không báo lỗi. Cần chạy trên hệ POSIX, hoặc chỉ đổi cách hiển thị đường dẫn nguồn khi phân tích (không sửa file dữ liệu).
- **Ghi chú quy trình:** `docs/pilot-notes.md`, `docs/experiment-run-guide.md`.
- **Lệnh phân tích:** `uv run c3 analyze`. Hiệu chỉnh Holm trên 4 phép chính tính riêng theo `docs/experiment-run-guide.md`.
