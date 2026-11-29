# Bàn giao chấm tay — ngày 02/12/2026

Người chấm dùng mã `r1`–`r5`, không dùng tên thật trong file. Mỗi mục được **hai người** chấm độc lập. Không ai được nhìn thấy mô hình nào sinh ra góp ý.

## File gửi cho từng người

| Mã | Hiệu chuẩn (làm trước) | Mẫu D1 | Mẫu D2 |
|---|---|---|---|
| r1 | `results/calibration/rater-01.json` | `results/annotation-d1/rater-01.json` | `results/annotation-d2/rater-01.json` |
| r2 | `…/rater-02.json` | `…/rater-02.json` | `…/rater-02.json` |
| r3 | `…/rater-03.json` | `…/rater-03.json` | `…/rater-03.json` |
| r4 | `…/rater-04.json` | `…/rater-04.json` | `…/rater-04.json` |
| r5 | `…/rater-05.json` | `…/rater-05.json` | `…/rater-05.json` |

- **Số mục:**
  - Hiệu chuẩn: 20 mục (8 mục/người).
  - D1: 71 mục, gồm mọi góp ý AI không khớp với vấn đề hợp lệ, lần chạy 1, chế độ diff (28 mục/người).
  - D2: 80 mục, 40 mỗi mô hình (32 mục/người).
- **Gửi kèm** `docs/annotation-guide.md` (cách ghi nhãn).
- **Tuyệt đối không gửi** `results/annotation-private/` và `results/annotation-private-d2/`. Hai thư mục này chứa đáp án và tên mô hình.

## Cách chấm

Với mỗi `item_id`, thêm vào `labels` một nhãn: `valid` (hợp lệ), `noise` (nhiễu, kèm nguyên nhân `cause`) hoặc `insufficient` (không đủ thông tin). Có thể mở `pr_url` để xem diff và thread review. Không sửa `items`. Gửi lại file với nguyên tên `rater-0N.json`.

## Trình tự trong ngày

1. **Hiệu chuẩn.** Mỗi người chấm file hiệu chuẩn rồi nộp lại vào `results/calibration-labels/`, cùng thư mục `assignments/` copy từ `results/calibration/`. Sau đó chạy:
   ```
   uv run c3 calibration-kappa --labels-dir results/calibration-labels
   ```
   Nếu kappa gộp (`pooled.kappa`) ≥ 0,6 thì chuyển sang bước 2. Nếu dưới 0,6, cả nhóm xem các mục lệch, làm rõ hướng dẫn rồi mới chấm tiếp. Báo cáo cả hai con số.
2. **Chấm mẫu D1 và D2.** Nộp lại vào `results/labels-d1/` và `results/labels-d2/`, cùng thư mục `assignments/` tương ứng.
3. **Phân xử.** Một người không chấm mục đó điền file phân xử cho các mục hai người lệch nhau. Phải ghi `missed_by_human` cho **mọi** mục (người review gốc có bỏ sót vấn đề này không).
4. **Ghép nhãn**, mỗi bộ dữ liệu một lần:
   ```
   uv run c3 merge-labels --labels-dir results/labels-d1 --adjudication results/adjudication-d1.json
   uv run c3 merge-labels --labels-dir results/labels-d2 --private-dir results/annotation-private-d2 --adjudication results/adjudication-d2.json
   ```
   Lệnh `analyze` chỉ đọc một file `adjudicated_labels.json`. Vì vậy cần gộp mảng `items` của hai file trên vào `results/labels/adjudicated_labels.json`, rồi chạy `uv run c3 analyze --labels-dir results/labels`.

Bước gộp ở cuối bước 4 chưa có lệnh riêng. Nhờ Claude làm khi đã có nhãn.
