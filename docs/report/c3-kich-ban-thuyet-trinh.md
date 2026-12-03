# Kịch bản thuyết trình C3: AI review mã so với người review

Đi theo bộ slide mẫu HUST `c3-slides-hust.pptx` (20 slide; slide 20 là dự phòng cho hỏi đáp), bảo vệ 05/12/2026, **một người trình bày**. Chỉ đọc phần chính: khoảng **10 phút**. Đọc cả phần **Mở rộng**: khoảng **14 phút**. Đây là ước tính từ số chữ, chưa bấm giờ; nói chậm hoặc dừng chỉ vào bảng sẽ lâu hơn. Chữ trong ngoặc vuông là chỉ dẫn, không đọc.

**Mốc đồng hồ** (thời điểm nên nói xong slide):

| Xong slide | Bản ngắn | Bản đầy đủ |
|---|---|---|
| 5 | 2:10 | 2:25 |
| 9 | 4:40 | 6:15 |
| 12 | 6:55 | 9:35 |
| 16 | 8:55 | 12:10 |
| 19 | 10:25 | 13:55 |

---

### Slide 1 · Mở đầu (5 giây)

[Slide logo trường. Chào ngắn, rồi chuyển sang bìa.]

### Slide 2 · Bìa (25 giây)

Kính chào thầy cô và các anh chị. Nhóm em gồm năm người, xin trình bày đề tài C3: so sánh AI review mã với người review, trên pull request của các dự án Java mã nguồn mở. Câu hỏi trung tâm của nhóm rất thực tế: AI review có bắt được những gì người review bắt được không, và trong những gì AI nói ra, bao nhiêu phần không trùng với người?

### Slide 3 · Bối cảnh (35 giây)

Các công cụ AI review đã đi vào quy trình làm việc thật. Nhóm chọn ba nghiên cứu gần nhất làm điểm tựa. SWE-PRBench cho thấy AI chỉ bắt lại 15 đến 31% nhận xét của người, nhưng phần lớn dữ liệu là Python, Java chỉ có 15 pull request. SWR-Bench báo precision của hầu hết công cụ dưới 10%, cũng chỉ trên Python và không kiểm định thống kê. AACR-Bench có Java và có nhãn chuyên gia, trong đó 74% vấn đề hợp lệ là do AI đề xuất, nhưng không so sánh người với AI.

### Slide 4 · Khoảng trống (35 giây, thêm 15 giây nếu đọc phần mở rộng)

Từ đó nhóm xác định năm khoảng trống: Java gần như chưa được khảo sát; góp ý không khớp thường bị coi luôn là sai; thiếu kiểm định có ghép cặp; giám khảo LLM ít được kiểm chứng; và chưa có mốc so sánh với người.

Em xin nói rõ ngay mức độ đạt được. Nhóm làm được khoảng trống một, ba và năm. Khoảng trống bốn mới làm một phần, vì chỉ kiểm tra chéo bằng mô hình khác. Khoảng trống hai chưa lấp được, vì nhóm không chấm tay; nhóm chỉ đo được tỉ lệ không khớp.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Về lý do chọn Java: ngôn ngữ này rất phổ biến trong phần mềm doanh nghiệp, trong khi các benchmark chính gần như chỉ có Python. Nhóm cũng có sẵn nhãn chuyên gia cho Java từ AACR-Bench, nên có điểm tựa để đo cả người lẫn AI.

### Slide 5 · Câu hỏi nghiên cứu (30 giây)

Nhóm đặt sáu câu hỏi. RQ1 đo mức trùng khớp với người. RQ2 đo góp ý không khớp. Hai câu này là yêu cầu chính của đề. Bốn câu mở rộng gồm: RQ3 so sánh Claude với GPT; RQ4 xem AI mạnh yếu ở loại vấn đề nào; RQ5 so độ phủ của người và AI; và RQ6 xem cho AI tự đọc mã nguồn có giúp gì không. Em xin bắt đầu với dữ liệu.

### Slide 6 · Dữ liệu (50 giây, thêm 35 giây nếu đọc phần mở rộng)

Nhóm dùng ba bộ dữ liệu, mỗi bộ một vai trò. D1 lấy phần Java của AACR-Bench, gồm 25 pull request và 158 vấn đề hợp lệ đã được chuyên gia xác minh, trong đó 48 vấn đề do người nêu. Có năm pull request của keycloak phải bỏ vì commit gốc không còn trên GitHub.

D2 là bộ nhóm tự thu thập từ Flink, Iceberg, Kafka và Trino, gồm 56 pull request với 143 nhận xét của người. Các pull request này được tạo sau mốc dữ liệu huấn luyện của cả hai mô hình, nên mô hình không thể đã học trước.

D3 gồm 15 pull request từ SWE-PRBench, chỉ dùng để xem pipeline của nhóm có cho kết quả cùng cỡ với nghiên cứu đã công bố hay không.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Em nói thêm về cách thu thập D2, vì đây là phần nhóm tự làm. Nhóm duyệt 1.949 pull request theo thứ tự xáo trộn có cố định seed, để người khác lặp lại được cùng một mẫu. Phần lớn bị loại vì có quá ít nhận xét thực chất; một số bị loại vì chủ yếu là bot hoặc diff quá lớn. Mỗi repo lấy 15 pull request đạt chuẩn, sau bước phân loại còn 56. Tên người review được thay bằng mã ẩn danh. Nhận xét của người được một mô hình phân loại tự động, đây là điểm khác với D1, nơi có chuyên gia xác minh.

### Slide 7 · Quy trình (45 giây, thêm 25 giây nếu đọc phần mở rộng)

Quy trình đi qua năm bước. Đầu tiên lấy pull request ở commit trước khi tác giả sửa theo review, và chỉ đưa diff, không đưa tiêu đề hay thảo luận, để tránh lộ đáp án. Thứ hai, hai mô hình là Claude Sonnet 5.5 và GPT gpt-6.2-sol review với cùng một prompt. Thứ ba, đầu ra là danh sách góp ý có tên file, số dòng và nội dung. Thứ tư, Claude làm giám khảo, ghép góp ý AI với nhận xét của người, còn GPT chấm lại 20% để kiểm tra chéo. Cuối cùng là tính chỉ số.

Mỗi mô hình chạy hai chế độ. Chế độ diff chỉ được xem phần thay đổi. Chế độ agent được tự đọc mã nguồn, nhưng chỉ có quyền đọc.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Về chỉ số: recall là số vấn đề tham chiếu được khớp chia cho tổng số vấn đề. Tỉ lệ không khớp là số góp ý AI không ghép được với vấn đề nào, chia cho tổng số góp ý. Khoảng tin cậy được tính bằng cách lấy mẫu lại theo pull request. Trong mỗi đợt, chỉ số chính dùng lần chạy đầu tiên; riêng D1 ở chế độ diff được chạy ba lần để xem cùng một máy có dao động bao nhiêu.

### Slide 8 · Pilot và kiểm soát (25 giây)

Trước khi chạy chính, nhóm chạy thử trên 8 pull request riêng và tìm ra năm lỗi. Ví dụ, bước ẩn danh đã làm hỏng annotation Java, và Claude ở chế độ agent đoán sai đường dẫn khiến 6 trên 8 lượt bị loại. Tất cả được sửa trước khi chạy chính. Nhóm cũng đóng băng prompt và có hơn 330 bài kiểm thử tự động.

### Slide 9 · Ba đợt chạy (30 giây, thêm 25 giây nếu đọc phần mở rộng)

Một điểm nhóm muốn nhấn mạnh: toàn bộ thực nghiệm, 439 lượt review mỗi đợt, được ba thành viên trong nhóm chạy riêng, cùng mã và cùng dữ liệu. Nhóm đã tính lại bảng kết quả từ dữ liệu thô và khớp hoàn toàn. Các đợt dùng phiên bản công cụ và máy khác nhau, và dùng chung tập pull request, nên chúng cho biết kết quả có ổn định không, chứ không làm tăng cỡ mẫu. Sau đây là kết quả.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Cụ thể, đợt đầu dùng Claude Code 2.1.195, hai đợt sau dùng các bản từ 2.1.330 đến 2.1.334. Một đợt dùng Codex 0.166 thay vì 0.172, và một đợt chạy trên macOS. Đây là khác biệt so với kế hoạch, nên nhóm ghi nó vào phần giới hạn.

### Slide 10 · RQ1, trùng khớp (40 giây, thêm 20 giây nếu đọc phần mở rộng)

Chỉ số ở đây là recall: trong số vấn đề người đã nêu, bao nhiêu phần được ít nhất một góp ý AI bắt trúng. Các thanh là trung bình ba đợt.

Trên D1, Claude đạt khoảng 36 đến 39%, GPT khoảng 17 đến 18%. Trên D2, cả hai thấp hơn hẳn, Claude 15 đến 17%, GPT 13 đến 14%. Trên D3, Claude đạt trung bình 18%, nằm trong khoảng SWE-PRBench công bố, dù một đợt thấp hơn khoảng này. Tóm lại, AI chỉ bắt lại khoảng 10 đến 40% những gì người đã nêu.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Vì sao D2 thấp hơn D1? Có hai cách giải thích. Một là cách tạo đáp án khác nhau: D1 là vấn đề đã được chuyên gia xác nhận, còn D2 là nhận xét được lọc tự động. Hai là D2 ra đời sau mốc huấn luyện, nên mô hình không thể đã thấy trước. Nghiên cứu này chưa tách được hai nguyên nhân.

### Slide 11 · RQ2, góp ý không khớp (35 giây)

Chiều ngược lại: trong số góp ý của AI, bao nhiêu không khớp với vấn đề nào người đã nêu? Trên D1 là 51 đến 70%, trên D2 là 73 đến 83%, và tỉ lệ này khá ổn định giữa ba đợt.

Em xin lưu ý: đây **không phải** tỉ lệ nhiễu. Trong số góp ý không khớp có thể có lỗi thật mà người bỏ sót. Nó chỉ là cận trên của tỉ lệ nhiễu. Muốn tách hai phần này cần người chấm tay, và nhóm chưa làm, nên ghi là chưa đánh giá.

### Slide 12 · RQ3, so sánh mô hình (60 giây, thêm 40 giây nếu đọc phần mở rộng)

Mỗi ô trong bảng là chênh lệch recall Claude trừ GPT, kèm hai p-value. Số thứ nhất từ phép hoán vị theo cụm pull request. Số thứ hai đã hiệu chỉnh Holm, tức là siết chặt hơn vì nhóm kiểm định bốn phép cùng lúc.

Trên D1, Claude cao hơn ở cả ba đợt và cả hai chế độ, chênh từ 17 đến 28 điểm phần trăm, p thô đều dưới 0,05. Tuy nhiên sau hiệu chỉnh trên cả bốn phép, chỉ một đợt đạt ý nghĩa cho cả hai chế độ. Vì vậy nhóm nói: lợi thế của Claude trên D1 lặp lại được, còn mức ý nghĩa thì phụ thuộc cách hiệu chỉnh.

Trên D2, đợt đầu tiên cho p bằng 0,032 ở chế độ agent, nhưng hai đợt sau không thấy khác biệt, p là 0,91 và 0,97. Nếu chỉ chạy một lần, nhóm đã có thể kết luận sai. Với D2, nhóm kết luận là chưa đủ bằng chứng.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Em giải thích thêm về cách kiểm định. Các vấn đề trong cùng một pull request không độc lập với nhau. Vì vậy nhóm tráo nhãn hai mô hình theo cả pull request, lặp lại nhiều lần, rồi xem chênh lệch thật có nằm ngoài những gì ngẫu nhiên tạo ra hay không. Xét từng vấn đề trên D1 chế độ diff, số vấn đề chỉ Claude bắt được so với chỉ GPT bắt được lần lượt ở ba đợt là 13 so với 2, 12 so với 1, và 10 so với 2. Cũng cần lưu ý Claude viết nhiều góp ý hơn GPT khoảng 1,7 đến 1,9 lần ở cấu hình này, nên một phần lợi thế có thể đến từ số lượng.

### Slide 13 · RQ4, loại vấn đề (40 giây, thêm 15 giây nếu đọc phần mở rộng)

Trên D2, AI bắt lỗi logic khá nhất, trung bình khoảng 28 đến 41%. Kiểm thử và thiết kế là hai loại người nêu nhiều nhất, nhưng AI chỉ bắt được khoảng 8 đến 15%. Có thể vì hai loại này đòi hỏi hiểu ý đồ và quy ước của dự án.

Trên D1, khoảng cách giữa hai mô hình rõ nhất ở nhóm bảo trì và dễ đọc: Claude bắt 7 đến 8 trong 30 vấn đề, GPT chỉ bắt 1. Nhiều ô chỉ có vài vấn đề, nên nhóm coi đây là quan sát khám phá.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Một chi tiết trên D1: với lỗi code, Claude bắt được 7 trong 11 vấn đề ở cả ba đợt, còn GPT bắt được từ 3 đến 5. Ở nhóm hiệu năng thì hai mô hình thay nhau hơn kém, nên nhóm không rút ra kết luận.

### Slide 14 · RQ5, người và AI (30 giây)

Trên D1 có tập 158 vấn đề đã được chuyên gia xác minh, gộp cả nguồn người và AI. Người review gốc phủ 30%, Claude phủ 38 đến 42%, GPT 16 đến 22%.

Nhóm **không** kết luận AI giỏi hơn người. Lý do là 110 trong 158 vấn đề vốn do các mô hình AI đề xuất, gồm cả các đời cũ của Claude và GPT, nên tập này thiên về AI.

### Slide 15 · RQ6, chế độ agent (20 giây)

Cho AI tự đọc mã nguồn có giúp không? Ở cả ba đợt, không chênh lệch recall nào có ý nghĩa thống kê; mọi p từ 0,32 trở lên, và chiều tăng giảm còn đổi giữa các đợt. Với dữ liệu của nhóm, chưa thấy việc đọc thêm mã giúp AI trùng với người nhiều hơn.

### Slide 16 · Kiểm chứng giám khảo (30 giây, thêm 20 giây nếu đọc phần mở rộng)

Vì dùng LLM làm giám khảo, nhóm cho một mô hình khác họ chấm lại 20%. Trên D1, hai giám khảo đồng thuận cao, kappa từ 0,82 đến 1. Với góp ý của Claude, giám khảo GPT khớp bằng hoặc nhiều hơn giám khảo Claude, nên không thấy dấu hiệu thiên vị mô hình cùng họ. Trên D2, số lần khớp quá ít nên kappa không ổn định. Và nhóm chưa đối chiếu giám khảo với người.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Kappa là mức đồng ý sau khi đã trừ phần trùng nhau do ngẫu nhiên, bằng 1 là hoàn toàn thống nhất. Trên D2 có ô kappa bằng 0 trong khi hai giám khảo vẫn đồng ý ở 96% vấn đề. Lý do là chỉ có một lần khớp, và hai giám khảo lệch đúng ở lần đó.

### Slide 17 · Mối đe dọa (40 giây, thêm 15 giây nếu đọc phần mở rộng)

Nhóm xin nêu thẳng các giới hạn. Thứ nhất, không có nhãn người, nên chưa biết tỉ lệ nhiễu thật. Thứ hai, ba đợt chạy khác phiên bản công cụ và máy, nên không tách được nguyên nhân dao động. Thứ ba, D2 chỉ đủ lực phát hiện chênh lệch khoảng 13 điểm. Thứ tư, dữ liệu D1 có trước mốc huấn luyện, nên có thể mô hình đã thấy, mà lợi thế của Claude lại chỉ rõ trên D1. Thứ năm, nhóm chạy qua công cụ dòng lệnh, nên kết quả là của mô hình cộng công cụ. Cuối cùng, tập gộp của D1 thiên về AI.

> **Mở rộng** *(bỏ nếu chỉ có 10 phút)*: Ngoài ra còn hai điểm nhỏ. Codex không ghi lại lệnh đọc file, nên với GPT ở chế độ agent nhóm không chứng minh được từ log là nó chỉ đọc trong thư mục mã nguồn. Và bộ D3 có nhiều tham chiếu không có số dòng, giám khảo phải ghép theo tên file và nội dung.

### Slide 18 · Kết luận (40 giây)

Tổng kết lại. AI bắt lại khoảng một phần mười đến hai phần năm vấn đề người đã nêu, nên chưa thay được người review. Trên D1, Claude cao hơn GPT ở cả ba đợt; trên D2 chưa đủ bằng chứng. Cho AI tự đọc mã chưa giúp rõ rệt. Và AI bắt được ít ở kiểm thử và thiết kế.

Bài học nhóm rút ra về phương pháp: với mô hình ngôn ngữ, một lần chạy cho p dưới 0,05 vẫn có thể không lặp lại. Hướng tiếp theo là chấm tay để tách nhiễu thật, thêm mô hình, mở rộng dữ liệu và chạy qua API.

### Slide 19 · Hỏi đáp (10 giây)

Phần trình bày của nhóm đến đây là hết. Nhóm em xin cảm ơn và rất mong nhận câu hỏi của thầy cô.

---

## Câu hỏi có thể gặp

**1. Vì sao không chấm tay?**
Nhóm đã bỏ bước này. [Nếu nhóm có lý do cụ thể thì nói thật ở đây.] Hệ quả: nhóm chỉ báo tỉ lệ không khớp, không gọi đó là tỉ lệ nhiễu, và chưa kiểm chứng giám khảo với người. Công cụ lấy mẫu và hướng dẫn chấm đã có, đó là việc tiếp theo.

**2. Đề yêu cầu đo nhiễu, vậy nhóm đã đo chưa?**
Mới đo được cận trên: tỉ lệ góp ý không khớp. Tỉ lệ nhiễu thật chưa đánh giá.

**3. Sau hiệu chỉnh Holm đợt 1 không còn ý nghĩa, sao vẫn nói Claude hơn?**
Theo hiệu chỉnh trên bốn phép, đợt 1 cho 0,061 và 0,074, tức là chưa đạt 0,05. Điều nhóm dựa vào là cả ba đợt cùng chiều, chênh lệch 17 đến 28 điểm và p thô đều dưới 0,05. Nhóm không nói đây là kết luận chắc chắn ở mọi cách hiệu chỉnh.

**4. Claude hơn có phải vì viết nhiều góp ý hơn?**
Có thể một phần. Trên D1 chế độ diff, Claude viết nhiều hơn khoảng 1,7 đến 1,9 lần. Nhóm chưa kiểm định để tách ảnh hưởng này.

**5. Hoán vị theo cụm pull request là gì, sao không dùng McNemar?**
Các vấn đề trong cùng một pull request không độc lập với nhau. Phép hoán vị tráo nhãn hai mô hình theo cả pull request rồi xem chênh lệch quan sát có bất thường không. McNemar coi từng vấn đề là độc lập, nên nhóm chỉ dùng để tham khảo.

**6. Ba đợt sao không gộp lại cho mẫu lớn hơn?**
Vì dùng cùng tập pull request. Gộp lại là đếm một pull request ba lần, p-value sẽ nhỏ đi một cách giả tạo.

**7. Giám khảo là Claude, có thiên vị Claude không?**
Giám khảo GPT chấm lại 20% và không khớp ít hơn cho góp ý của Claude. Hạn chế: mẫu nhỏ và chưa đối chiếu với người.

**8. Mô hình đã học dữ liệu chưa?**
D1 có thể. D2 gồm pull request tạo sau mốc 06/2026. Recall trên D2 thấp hơn, nhưng hai bộ còn khác nhau ở cách tạo đáp án, nên không quy hết cho rò rỉ.

**9. Vì sao ba đợt ra số khác nhau?**
Mô hình không tất định, và phiên bản công cụ, máy cũng khác. Nhóm không tách được hai nguyên nhân. Riêng D2, recall lệch tới 7 điểm giữa các đợt.

**10. Làm sao biết agent thật sự đọc mã?**
Ở đợt 1, log của Claude ghi 75 lệnh đọc trên D1 và 256 trên D2, đều trong thư mục mã nguồn. Codex không ghi lệnh đọc; nhóm chỉ suy ra từ lượng token đầu vào lớn hơn nhiều, và đây là một giới hạn.

**11. Nhận xét trong D2 ai xác nhận là hợp lệ?**
Được một mô hình phân loại và lọc tự động, chưa có người xác minh. Đây là khác biệt so với D1.

**12. Vì sao chỉ có hai mô hình, vì sao chạy qua CLI?**
DeepSeek được để lại cho bước sau theo quyết định của nhóm. CLI dùng gói đăng ký nên không tốn phí API, đổi lại không cố định được temperature.

**13. Vì sao không dùng BLEU để so góp ý?**
BLEU đo trùng chữ. Hai câu khác chữ vẫn có thể nói cùng một lỗi, nên nhóm dùng giám khảo ghép theo nội dung.

## Số nên thuộc

| Nội dung | Số |
|---|---|
| Dữ liệu | D1 25 PR / 48 vấn đề gốc người / 158 hợp lệ · D2 56 PR / 143 · D3 15 PR / 41 |
| Số lượt review mỗi đợt | 439 |
| Recall D1 (Claude; GPT) | 36–39%; 17–18% |
| Recall D2 (Claude; GPT) | 15–17%; 13–14% |
| Không khớp | D1 51–70% · D2 73–83% |
| Claude − GPT trên D1 | +17 đến +28 điểm |
| Độ phủ tập gộp D1 | Người 30% · Claude 38–42% · GPT 16–22% |
| Kappa D1 | 0,82–1,00 |

## Điều chỉnh khi đang nói

- Đến slide 9 mà đã chậm hơn mốc quá 1 phút: bỏ các phần mở rộng còn lại, trừ phần ở slide 12.
- Chỉ còn khoảng 7 phút: trình bày slide 2, 5, 6, 7, 10, 11, 12, 18; các slide còn lại để dành cho hỏi đáp.
- Luôn giữ hai câu: tỉ lệ không khớp **không phải** tỉ lệ nhiễu (slide 11), và trên D2 **chưa đủ bằng chứng** (slide 12).

## Trước buổi bảo vệ

- Tập một lượt có bấm giờ và so với bảng mốc đồng hồ.
- Các thành viên khác cũng nên đọc phần "Câu hỏi có thể gặp" nếu được cùng trả lời.
