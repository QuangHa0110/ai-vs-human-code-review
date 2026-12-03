# Kết quả thực nghiệm C3

Đợt chạy bổ sung trên các tập D1, D2 và D3 của nhóm. Pipeline xác minh 439 review,
439 lượt chấm chính bằng Claude và 32 lượt chấm chéo bằng GPT.

- Commit thực nghiệm `16ac137e5c552978c436d14e476c637c68b0f98c`. Các file chạy khớp mốc `1914117`.
- SHA-256 đầu vào `fabd9aa77b41ef3214edf5718f3b02c87540ea83ae7c6976605c05039f153fe6`.
- Claude CLI `2.1.195 (Claude Code)` với `claude-sonnet-5-5`.
- Codex CLI `codex-cli 0.172.0` với `gpt-6.2-sol`.
- Chạy trên Linux bằng Bash. Các cấu hình độc lập chạy song song khi tiếp tục đợt.
- Các lần tải lại Git dùng snapshot nông đã xác minh đúng SHA. Các lượt hợp lệ được giữ lại khi khôi phục sau lỗi kết nối hoặc hết credit.

## RQ1 và RQ2

| Tập | Model | Chế độ | Recall | Tỷ lệ không khớp |
| --- | --- | --- | ---: | ---: |
| D1 | claude | `agent` | 33.3% | 55.5% |
| D1 | claude | `diff` | 39.6% | 55.7% |
| D1 | gpt | `agent` | 16.7% | 71.2% |
| D1 | gpt | `diff` | 18.8% | 62.2% |
| D2 | claude | `agent` | 18.9% | 78.0% |
| D2 | claude | `diff` | 21.0% | 74.1% |
| D2 | gpt | `agent` | 16.8% | 83.2% |
| D2 | gpt | `diff` | 13.3% | 79.1% |
| D3 | claude | `diff` | 31.7% | 85.5% |

Các chỉ số chính dùng lần 1 của mỗi cấu hình. RQ2 đo tỷ lệ góp ý AI chưa ghép được
với tham chiếu. Nhiễu thật, vấn đề người review bỏ sót và precision hiệu chỉnh
chưa được đánh giá bằng chấm tay trong đợt này.

Xem [các bảng CSV](csv/) để đối chiếu số liệu và khoảng tin cậy.

## RQ3

Hiệu chỉnh Holm đồng thời cho bốn kiểm định chính.

| Tập | Chế độ | p | p hiệu chỉnh |
| --- | --- | ---: | ---: |
| D1 | `agent` | 0.0245 | 0.07349 |
| D1 | `diff` | 0.0035 | 0.014 |
| D2 | `agent` | 0.5109 | 0.5109 |
| D2 | `diff` | 0.08899 | 0.178 |
