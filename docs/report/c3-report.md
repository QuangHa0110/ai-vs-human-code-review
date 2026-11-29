# AI review mã so với người review: nghiên cứu thực nghiệm trên pull request của các dự án Java mã nguồn mở

Đề tài C3, Chuyên đề 1, Thạc sỹ Khoa học Máy tính · Nhóm 5 người · Bản ngày 30/11/2026, bảo vệ 05/12/2026.

> **Trạng thái số liệu.** Mọi con số dưới đây đến từ `results/` sau đợt chạy chính 29–30/11/2026 (lần chạy 1, giám khảo chính là Claude). Nhãn chấm tay của nhóm sẽ có sau buổi chấm ngày 02/12, nên các chỉ số cần nhãn (tỉ lệ nhiễu thật, tỉ lệ người bỏ sót, precision hiệu chỉnh, kappa giám khảo–người) **chưa có** trong bản này và được đánh dấu "chờ nhãn".

## Tóm tắt

Nhóm chạy hai mô hình AI, Claude Sonnet 5.5 (qua Claude Code CLI) và GPT gpt-6.2-sol (qua Codex CLI), làm người review trên pull request (PR) Java đã có nhận xét của người. Mỗi mô hình chạy ở hai chế độ: chỉ đọc diff, và agent (được tự đọc repo ở commit gốc, chỉ đọc). Dữ liệu gồm ba bộ:
- **D1:** 25 PR từ AACR-Bench, có nhãn chuyên gia.
- **D2:** 56 PR mới thu thập, tạo sau mốc dữ liệu huấn luyện của cả hai mô hình.
- **D3:** 15 PR từ SWE-PRBench, dùng để hiệu chuẩn với kết quả đã công bố.

Một mô hình làm giám khảo, ghép góp ý AI với vấn đề người đã nêu; giám khảo được kiểm tra chéo bằng mô hình họ khác.

Kết quả chính:
1. **AI bắt lại 10–40% vấn đề người đã nêu.**
   - Claude: 39,6% trên D1, 17,5–21,0% trên D2.
   - GPT: 16,7% trên D1, 10,5–11,2% trên D2.
   - Trên D3, Claude đạt 24,4%, nằm trong khoảng 15–31% mà SWE-PRBench công bố.
2. **Phần lớn góp ý AI không khớp với vấn đề nào người đã nêu:** 53–62% trên D1 và 75–81% trên D2. Chưa thể gọi tất cả là nhiễu: nhóm sẽ chấm tay một mẫu để tách nhiễu thật khỏi lỗi người bỏ sót.
3. **Claude bắt được nhiều hơn GPT.** Chênh lệch là +24 điểm phần trăm trên D1 (chế độ diff, p = 0,015, kiểm định hoán vị theo cụm PR) và +11 điểm trên D2 (chế độ agent, p = 0,032). Chênh lệch này lớn hơn nhiều so với độ dao động giữa 3 lần chạy (độ lệch chuẩn recall ≤ 0,026). Tuy vậy, sau hiệu chỉnh Holm trên cả 4 phép so sánh, không còn so sánh nào dưới 0,05.
4. **Cho AI tự đọc repo (agent) không cải thiện có ý nghĩa** so với chỉ đọc diff: chênh lệch recall từ −6 đến +3,5 điểm, mọi p ≥ 0,32.
5. **Trên tập vấn đề hợp lệ của D1 đã gộp người và AI (158 vấn đề), người review gốc chỉ phủ 30,4%, còn Claude phủ 41,8%.** Con số này là độ phủ *tương đối* trên tập gộp. Nó cũng thiên về AI, vì 70% vấn đề trong tập do chính các mô hình AI đề xuất (xem mục 6).

## 1. Bối cảnh và khoảng trống

Review mã là khâu tốn công trong phát triển phần mềm, và các công cụ AI review (CodeRabbit, Copilot review, Claude Code, Codex) đang được dùng rộng rãi. Câu hỏi thực tế là: AI review có bắt được những gì người review bắt được không, và có bao nhiêu góp ý AI chỉ là nhiễu?

Các nghiên cứu gần nhất (chi tiết trong `docs/related-work.md`):
- **SWE-PRBench** (2026): AI bắt lại 15–31% nhận xét của người. Dữ liệu 69% là Python, chỉ 15 PR Java. Nghiên cứu này không kiểm tra liệu góp ý không khớp có phải lỗi người bỏ sót, và chỉ kiểm chứng giám khảo bằng rubric.
- **SWR-Bench** (FSE 2026): precision của hầu hết công cụ dưới 10%. Chỉ có Python, không kiểm định thống kê, và coi mọi góp ý không khớp là sai.
- **AACR-Bench** (2026): đáp án gộp nhận xét người với góp ý AI đã được 80 kỹ sư xác minh. Có Java, nhưng không phân tích theo góc người so với AI.

Đề tài nhắm vào năm khoảng trống:
1. **Java** gần như chưa được khảo sát.
2. **Phân rã nhiễu:** góp ý AI không khớp là nhiễu thật hay lỗi người bỏ sót.
3. **Kiểm định thống kê có ghép cặp** giữa các mô hình, có tính độ dao động giữa các lần chạy.
4. **Kiểm chứng giám khảo LLM** bằng giám khảo khác họ và bằng nhãn người.
5. **Baseline của người** trên một tập vấn đề hợp lệ do chuyên gia xác minh.

## 2. Câu hỏi nghiên cứu

- **RQ1 — Trùng khớp:** AI phát hiện lại được bao nhiêu phần trăm vấn đề người review đã nêu?
- **RQ2 — Nhiễu:** Bao nhiêu phần trăm góp ý AI là nhiễu, và trong số góp ý không khớp, bao nhiêu là lỗi hợp lệ người bỏ sót?
- **RQ3 — So sánh mô hình:** Claude và GPT có khác nhau có ý nghĩa thống kê không, khi đã tính độ dao động giữa các lần chạy?
- **RQ4 — Loại vấn đề:** AI mạnh và yếu ở loại vấn đề nào?
- **RQ5 — Người so với AI:** Trên tập vấn đề hợp lệ đã gộp, độ phủ của người review so với từng mô hình ra sao?
- **RQ6 — Ngữ cảnh:** Khi được tự đọc repo (agent) thay vì chỉ đọc diff, trùng khớp và nhiễu thay đổi thế nào?

## 3. Dữ liệu

| Bộ | Nguồn | PR | Vấn đề tham chiếu | Ghi chú |
|---|---|---|---|---|
| **D1** | AACR-Bench v1, phần Java (elasticsearch, dbeaver, kestra, spring-ai-alibaba) | 25 | 158 hợp lệ (48 gốc người, 110 gốc AI), 38 "negative" | Nhãn chuyên gia. Bỏ 5 PR keycloak vì commit gốc không còn trên GitHub (404). |
| **D2** | Thu thập mới từ apache/flink, apache/iceberg, apache/kafka, trinodb/trino; PR tạo 01/08–20/11/2026 | 56 (thu 60, giữ 56 sau phân loại) | 143 nhận xét người hợp lệ | Tạo **sau** mốc dữ liệu huấn luyện của cả hai mô hình (06/2026), nên không thể đã được học. |
| **D3** | SWE-PRBench, phần đánh giá (3 Java + 12 Python) | 15 | 41 (29 không có số dòng); 4 PR không có tham chiếu | Chỉ để hiệu chuẩn với kết quả đã công bố. |

**Thu thập D2.**
- Tìm PR theo từng tháng, rồi đánh giá theo thứ tự xáo trộn có seed cố định, dừng khi đủ 15 PR đạt chuẩn mỗi repo. Cách này cho ra một mẫu ngẫu nhiên lặp lại được.
- Đã đánh giá 1.949 PR. Lý do loại: quá ít nhận xét thực chất (1.824), tỉ lệ bot cao (38), diff Java quá lớn (27).
- Mô hình phân loại từng nhận xét người theo loại vấn đề và loại nhận xét không hợp lệ. Phân bố: kiểm thử 54, thiết kế 38, lỗi logic 18, phong cách 18, xử lý lỗi 8, hiệu năng 7.

**Ẩn danh.**
- Tên đăng nhập GitHub của người review được thay bằng mã giả (`reviewer_xxxxxxxx`) có salt bí mật.
- Pilot phát hiện bộ ẩn danh làm hỏng annotation Java (`@Nullable`), thẻ Javadoc và decorator Python. Lỗi đã được sửa và cả ba bộ được nạp lại (mục 4.5).

## 4. Phương pháp

### 4.1 Người review AI

| Mô hình | Công cụ | Phiên bản |
|---|---|---|
| Claude Sonnet 5.5 (`claude-sonnet-5-5`) | Claude Code CLI (gói đăng ký) | 2.1.195 |
| GPT gpt-6.2-sol | Codex CLI (gói đăng ký) | 0.172.0 |

- **Prompt:** dùng chung cho hai mô hình, không chỉnh riêng cho mô hình nào. Prompt chỉ chứa diff, không chứa tiêu đề, mô tả PR hay thảo luận, để tránh lộ đáp án.
- **Đầu ra:** mảng JSON `{file, line, comment, category}`. Nếu không đọc được JSON, hệ thống thử lại tối đa 3 lần.
- **Chế độ diff:** chạy trong thư mục tạm rỗng và không có công cụ đọc file.
- **Chế độ agent:** chạy trong bản checkout của commit gốc (trước khi sửa theo review) và chỉ được dùng công cụ đọc (Read/Glob/Grep). Mọi lệnh gọi công cụ ngoài bản checkout hoặc có quyền ghi đều bị ghi lại và loại.
- **Số lần chạy:** mọi cấu hình chạy 1 lần. Riêng D1 chế độ diff chạy 3 lần để đo độ dao động. Chỉ số chính chỉ dùng lần chạy 1.

### 4.2 Giám khảo

- **Giám khảo chính:** Claude. Mỗi PR nhận danh sách vấn đề tham chiếu và danh sách góp ý AI, rồi trả về các cặp `[ref_id, ai_index]` cùng nói về một vấn đề.
- **Giám khảo phụ:** GPT (khác họ), chấm lại 20% PR được chọn ngẫu nhiên. Mục đích là kiểm tra hiện tượng "chấm họ nhà mình".
- **Kiểm chứng với người:** nhóm sẽ chấm tay (mục 4.4).

### 4.3 Chỉ số và kiểm định

- **Recall:** số vấn đề tham chiếu được ít nhất một góp ý AI khớp, chia cho tổng số vấn đề tham chiếu. Tính gộp trên mọi PR. Khoảng tin cậy 95% bằng bootstrap theo PR.
- **Tỉ lệ không khớp:** số góp ý AI không khớp với vấn đề tham chiếu nào, chia cho tổng số góp ý AI. Đây là **cận trên** của tỉ lệ nhiễu.
- **RQ3:**
  - Kiểm định chính: hoán vị theo cụm PR, đổi nhãn mô hình trong từng PR.
  - Kiểm định khám phá: McNemar chính xác trên từng vấn đề tham chiếu.
  - Kết luận chỉ khi chênh lệch giữa mô hình vượt độ dao động giữa các lần chạy.
- **RQ6:** chênh lệch recall gộp giữa agent và diff trên cùng PR, kèm p-value hoán vị theo cụm PR.
- **Đồng thuận giám khảo:** tỉ lệ đồng ý và kappa Cohen trên từng vấn đề tham chiếu (được khớp hay không).

### 4.4 Chấm tay (ngày 02/12)

- **Hướng dẫn chấm:** `docs/annotation-guide.md`. Mỗi mục được **hai người** chấm độc lập và không biết mô hình nào sinh ra góp ý. Mục lệch nhau do người thứ ba phân xử.
- **Hiệu chuẩn:** 20 mục, chỉ chấm tiếp khi kappa gộp ≥ 0,6.
- **Mẫu cần chấm:**
  - D1: 71 góp ý không khớp (lần chạy 1, chế độ diff).
  - D2: 80 góp ý, 40 mỗi mô hình.
- **Nhãn:** `valid`, `noise` (kèm nguyên nhân) hoặc `insufficient`, cộng thêm `missed_by_human`.

### 4.5 Pilot và đóng băng prompt

Pilot chạy 8 PR D2 tháng 07/2026, không trùng với tập chính. Pilot tìm ra năm lỗi và tất cả đã được sửa trước khi chạy chính:
1. Bộ ẩn danh làm hỏng văn bản tham chiếu.
2. Claude agent đoán đường dẫn tuyệt đối, khiến 6/8 lượt bị loại. Sau khi prompt nói rõ chỉ dùng đường dẫn tương đối, không còn lượt nào bị loại.
3. Giám khảo viết giải thích trước JSON.
4. Giám khảo không chạy tiếp được sau khi bị ngắt.
5. Giám khảo thỉnh thoảng báo lỗi, nên được cho thử lại 3 lần.

Prompt được đóng băng ở tag `prompt-freeze-1205`. Prompt giám khảo được siết thêm một lần trong lúc chạy chính (yêu cầu chép `ref_id` nguyên văn); prompt review không đổi.

**Lực thống kê.** Với α = 0,05/3 và lực 0,8, D2 hiện có (56 PR, 143 vấn đề) chỉ phát hiện được chênh lệch recall khoảng **13 điểm phần trăm**. Thiết kế ban đầu nhắm 10 điểm và cần khoảng 116 PR.

### 4.6 Thay đổi so với thiết kế ban đầu

Các thay đổi được ghi trong `docs/specs/2026-11-29-c3-run-scope-1205.md`:
- Chưa chạy DeepSeek, chỉ còn hai mô hình. Vì vậy RQ3 chuyển từ Cochran's Q sang một cặp Claude–GPT.
- D2 giảm còn khoảng 60 PR.
- Chỉ D1 chế độ diff được chạy 3 lần.

## 5. Kết quả

Số góp ý AI ở lần chạy 1:

| Bộ | Claude (diff) | Claude (agent) | GPT (diff) | GPT (agent) |
|---|---|---|---|---|
| D1 | 133 | 133 | 73 | 66 |
| D2 | 116 | 130 | 77 | 78 |
| D3 | 81 | — | — | — |

Claude agent gọi 75 lệnh đọc trên D1 và 256 lệnh trên D2, tất cả đều trong bản checkout. Mọi cấu hình kết thúc với 0 lỗi chạy và 0 lỗi đọc JSON.

### RQ1 — Trùng khớp với người

![Recall theo cấu hình](../../results/rq1_recall.png)

| Bộ | Mô hình | Recall, diff [KTC 95%] | Recall, agent [KTC 95%] |
|---|---|---|---|
| D1 (48 vấn đề gốc người) | Claude | **0,396** [0,231; 0,590] | 0,333 [0,190; 0,514] |
| D1 | GPT | 0,167 [0,067; 0,311] | 0,167 [0,057; 0,320] |
| D2 (143 vấn đề) | Claude | 0,175 [0,110; 0,248] | **0,210** [0,137; 0,288] |
| D2 | GPT | 0,112 [0,067; 0,162] | 0,105 [0,060; 0,154] |
| D3 (41 vấn đề) | Claude | 0,244 [0,086; 0,500] | — |

- D3 khớp với khoảng 15–31% của SWE-PRBench, nên pipeline cho kết quả cùng cỡ với nghiên cứu đã công bố.
- Recall trên D2 thấp hơn hẳn D1. Có hai giải thích có thể:
  - D1 là các vấn đề người đã nêu *và* được chuyên gia xác minh, còn D2 là nhận xét thô được lọc tự động.
  - D2 nằm sau mốc dữ liệu huấn luyện, nên mô hình không thể đã thấy các PR này (mục 6).

### RQ2 — Nhiễu

Tỉ lệ góp ý AI không khớp với vấn đề tham chiếu nào:

| Bộ | Claude diff | Claude agent | GPT diff | GPT agent |
|---|---|---|---|---|
| D1 | 0,534 | 0,564 | 0,616 | 0,621 |
| D2 | 0,802 | 0,754 | 0,792 | 0,808 |
| D3 | 0,889 | — | — | — |

Đây chỉ là **cận trên** của tỉ lệ nhiễu. Ở D1, tập tham chiếu đã chứa cả vấn đề hợp lệ do AI đề xuất, nên tỉ lệ không khớp thấp hơn hẳn D2. **Việc tách nhiễu thật khỏi lỗi người bỏ sót chờ nhãn ngày 02/12**: tỉ lệ nhiễu thật, tỉ lệ người bỏ sót, precision hiệu chỉnh.

### RQ3 — So sánh Claude và GPT

| Bộ | Chế độ | Chênh recall (Claude − GPT) | p hoán vị | Holm trong bộ | Holm cả 4 | McNemar (chỉ Claude / chỉ GPT), p |
|---|---|---|---|---|---|---|
| D1 | diff | +0,243 | 0,015 | 0,031 | 0,074 | 13 / 2, p = 0,007 |
| D1 | agent | +0,188 | 0,025 | 0,031 | 0,074 | 9 / 1, p = 0,021 |
| D2 | diff | +0,071 | 0,127 | 0,127 | 0,127 | 18 / 9, p = 0,122 |
| D2 | agent | +0,110 | 0,032 | 0,064 | 0,074 | 24 / 9, p = 0,014 |

**Độ dao động giữa 3 lần chạy** (D1, chế độ diff):

| Mô hình | Độ lệch chuẩn recall | Jaccard trung bình của tập vấn đề được khớp |
|---|---|---|
| Claude | 0,026 | 0,88 |
| GPT | 0,000 | 0,96 |

Chênh lệch giữa hai mô hình (0,24) lớn gấp khoảng 9 lần độ lệch chuẩn này. Ba lần chạy GPT là chạy lại thật, không phải lấy từ cache: kết quả thô khác nhau ở cả 25 PR, chỉ có recall giữ nguyên.

**Diễn giải.**
- Trên D1, Claude bắt được nhiều hơn GPT ở cả hai chế độ, kể cả khi hiệu chỉnh Holm trong bộ D1.
- Trên D2, xu hướng cùng chiều nhưng yếu hơn, và chênh lệch 7–11 điểm nằm dưới ngưỡng 13 điểm mà D2 đủ lực phát hiện.
- Nếu hiệu chỉnh Holm trên cả 4 phép so sánh, không còn kết quả nào dưới 0,05. Vì vậy kết luận nhóm đưa ra là: "Claude có recall cao hơn GPT trên D1; trên D2 chưa đủ bằng chứng".
- Một phần chênh lệch đến từ số góp ý: Claude viết nhiều hơn GPT khoảng 1,5–2 lần (133 so với 73 trên D1).

### RQ4 — Loại vấn đề

D1, theo loại vấn đề của AACR-Bench (chế độ diff):

| Loại | Số vấn đề | Claude | GPT |
|---|---|---|---|
| Lỗi code (Code Defect) | 11 | 7 (64%) | 3 (27%) |
| Bảo trì và dễ đọc | 30 | 8 (27%) | 1 (3%) |
| Hiệu năng | 6 | 3 (50%) | 4 (67%) |
| Bảo mật | 1 | 1 | 0 |

D2, theo loại của nhóm (recall, Claude diff / Claude agent / GPT diff / GPT agent):

| Loại | Số vấn đề | Claude diff | Claude agent | GPT diff | GPT agent |
|---|---|---|---|---|---|
| Kiểm thử | 54 | 0,17 | 0,15 | 0,07 | 0,09 |
| Thiết kế / bảo trì | 38 | 0,11 | 0,21 | 0,11 | 0,08 |
| Lỗi logic | 18 | 0,22 | 0,33 | 0,33 | 0,28 |
| Phong cách / đặt tên / tài liệu | 18 | 0,28 | 0,22 | 0,06 | 0,11 |
| Xử lý lỗi | 8 | 0,25 | 0,38 | 0,13 | 0,00 |
| Hiệu năng | 7 | 0,14 | 0,14 | 0,00 | 0,00 |

- AI bắt **lỗi code/logic** tốt nhất, và yếu nhất ở **kiểm thử** (người hay yêu cầu thêm test) và **thiết kế**. Hai loại này đòi hỏi hiểu ý đồ và quy ước của dự án.
- Chế độ agent giúp Claude ở thiết kế (0,11 → 0,21) và lỗi logic (0,22 → 0,33), nhưng mỗi ô chỉ có vài vấn đề, nên đây là quan sát khám phá.
- Loại của D1 chưa được ánh xạ sang loại của nhóm, nên chỉ số "recall bỏ phong cách" trên D1 bằng recall đầy đủ.

### RQ5 — Người so với AI trên tập gộp (D1)

Tập gồm 158 vấn đề hợp lệ do chuyên gia AACR-Bench xác minh, gộp nguồn người và AI:

| Bên | Độ phủ (diff) | Độ phủ (agent) |
|---|---|---|
| Người review gốc | 0,304 (48/158), precision 0,828 | như diff |
| Claude | 0,418 | 0,424 |
| GPT | 0,184 | 0,158 |

- Người review gốc nêu 58 nhận xét, trong đó 48 được chuyên gia xác nhận hợp lệ (precision 0,83).
- Claude phủ nhiều vấn đề hơn người, nhưng tập này **thiên về AI**: 110/158 vấn đề do 6 mô hình AI đề xuất, trong đó có các phiên bản Claude và GPT cũ. Vì vậy đây là độ phủ tương đối, không được hiểu là "AI giỏi hơn người".
- Precision của AI trên tập này sẽ có sau khi có nhãn.

### RQ6 — Ngữ cảnh: agent so với diff

| Bộ | Mô hình | Δ recall (agent − diff) | p | Δ tỉ lệ không khớp | Δ số góp ý / PR |
|---|---|---|---|---|---|
| D1 | Claude | −0,063 | 0,32 | +0,030 | 0 |
| D1 | GPT | 0,000 | 1,00 | +0,005 | −0,28 |
| D2 | Claude | +0,035 | 0,37 | −0,048 | +0,25 |
| D2 | GPT | −0,007 | 0,94 | +0,015 | +0,02 |

Không thay đổi nào có ý nghĩa. Cho AI đọc thêm repo không làm tăng trùng khớp với người một cách rõ rệt. Điều này phù hợp với SWE-PRBench (thêm ngữ cảnh, recall giảm) và AACR-Bench (agent có precision cao nhưng recall thấp).

### Kiểm chứng giám khảo

Giám khảo phụ GPT chấm lại 20% PR (chế độ diff):

| Bộ | Góp ý của | Số vấn đề | Tỉ lệ đồng ý | Kappa |
|---|---|---|---|---|
| D1 (5 PR) | Claude | 23 | 0,913 | 0,82 |
| D1 (5 PR) | GPT | 23 | 1,000 | 1,00 |
| D2 (11 PR) | Claude | 28 | 0,964 | 0,87 |
| D2 (11 PR) | GPT | 28 | 1,000 | 1,00 |

- Hai giám khảo khác họ đồng thuận cao, kappa 0,82–1,00.
- Khi lệch, giám khảo GPT khớp **nhiều hơn** cho góp ý của Claude (11 so với 9 trên D1). Như vậy không thấy dấu hiệu giám khảo Claude ưu ái góp ý của Claude.
- Mẫu nhỏ (5 và 11 PR). Kappa giữa giám khảo và người sẽ có sau ngày 02/12.

## 6. Mối đe dọa đến tính hợp lệ

1. **Lực thống kê thấp trên D2.** 56 PR chỉ đủ phát hiện chênh lệch khoảng 13 điểm, nên các chênh lệch 7–11 điểm trên D2 chưa thể kết luận.
2. **Rò rỉ dữ liệu huấn luyện ở D1.** PR của AACR-Bench (12/2024–12/2025) nằm trước mốc huấn luyện (06/2026), nên mô hình có thể đã thấy PR hoặc bản sửa. D2 được thu thập sau mốc để kiểm soát yếu tố này, và recall trên D2 thấp hơn hẳn. Đây có thể là dấu hiệu D1 bị thổi phồng, nhưng D1 và D2 còn khác nhau ở cách tạo đáp án.
3. **Tập gộp D1 thiên về AI.** 70% vấn đề hợp lệ do mô hình AI đề xuất, nên độ phủ của AI trên RQ5 được lợi.
4. **CLI thay cho API.** Chạy qua Claude Code và Codex CLI bằng gói đăng ký nên không đặt được temperature hay seed, và prompt hệ thống của công cụ khác nhau. Kết quả phản ánh "mô hình + công cụ", không phải mô hình thuần.
5. **Codex không ghi lệnh đọc file.** Codex CLI 0.172 chỉ ghi `agent_message`, không ghi `command_execution`, kể cả ở chế độ agent. Tuy vậy, GPT agent dùng trung vị 86 nghìn token đầu vào so với 22 nghìn ở chế độ diff, nên rõ ràng có đọc file.
   - Không thể kiểm chứng từ log rằng GPT agent chỉ đọc trong bản checkout. Thư mục làm việc chính là bản checkout, nên khả năng đọc ra ngoài thấp.
   - Với chế độ diff, việc GPT không đọc file dựa vào thư mục tạm rỗng, cùng với lượng token dư (token đầu vào trừ đi kích thước diff) gần như không đổi giữa các PR (13–18 nghìn).
6. **Giám khảo LLM.** Mẫu kiểm chứng chéo nhỏ, và kappa với người chưa có. Prompt giám khảo được siết một lần trong lúc chạy chính; mọi đánh giá dùng prompt cũ đã bị bỏ và chạy lại.
7. **D3 có 29/41 tham chiếu không có số dòng.** Giám khảo chỉ dựa vào tên file và nội dung để ghép. D3 có 12/15 PR là Python.
8. **Chỉ một lần chạy cho phần lớn cấu hình.** Độ dao động chỉ được đo trên D1 chế độ diff.
9. **Nhãn chấm tay chưa có.** RQ2 (phân rã nhiễu), precision hiệu chỉnh và kappa giám khảo–người phụ thuộc buổi chấm ngày 02/12. Người chấm là thành viên nhóm, nhưng không biết mô hình nào sinh góp ý, được hiệu chuẩn bằng ngưỡng kappa và có phân xử.

## 7. Kết luận và hướng phát triển

Trên PR Java, AI review bắt lại khoảng 1/6 đến 2/5 vấn đề người đã nêu. Claude Sonnet 5.5 bắt được nhiều hơn GPT gpt-6.2-sol một cách nhất quán, nhưng chỉ có ý nghĩa thống kê chắc chắn trên D1. Cho AI tự đọc repo không giúp gì rõ rệt. Phần lớn góp ý AI không trùng với người; nhóm sẽ dùng nhãn chấm tay để biết bao nhiêu trong số đó là nhiễu thật và bao nhiêu là lỗi người bỏ sót.

**Hướng phát triển:**
- Thêm DeepSeek để có ba mô hình như thiết kế ban đầu (Cochran's Q).
- Mở rộng D2 lên khoảng 120 PR để đủ lực phát hiện chênh lệch 10 điểm.
- Chạy 3 lần cho mọi cấu hình.
- Ánh xạ loại vấn đề của AACR-Bench sang loại của nhóm.
- Chạy bằng API (đặt được temperature và seed) để tách ảnh hưởng của công cụ CLI.

## Phụ lục: tái lập

- **Mã nguồn:** `src/c3/`; 332 bài kiểm thử pass.
- **Dữ liệu và kết quả:**
  - `data/` (đã ẩn danh).
  - `results/*.csv`: `rq1_rq2`, `rq3_pairwise`, `rq3_variability`, `rq4_by_category`, `rq5_pooled`, `rq6_context`, `judge_agreement`, `power.json`.
- **Ghi chú quy trình:**
  - `docs/pilot-notes.md` (pilot và chạy chính).
  - `docs/annotation-guide.md` và `docs/annotation-handoff-1202.md` (chấm tay).
- **Lệnh phân tích:** `uv run c3 analyze`. Sau khi có nhãn: `uv run c3 analyze --labels-dir results/labels`.
