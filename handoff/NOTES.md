# Bàn giao đợt chạy C3

- Commit mã: 16ac137e5c552978c436d14e476c637c68b0f98c (nhánh docs/c3-experiment-guide; mã chạy khớp mốc 1914117)
- SHA-256 gói đầu vào: fabd9aa77b41ef3214edf5718f3b02c87540ea83ae7c6976605c05039f153fe6
- Claude Code: 2.1.333 (mốc hướng dẫn: 2.1.195), model claude-sonnet-5-5
- Codex CLI: 0.172.0, model gpt-6.2-sol
- Giám khảo chính: claude. Giám khảo phụ: gpt (32 file chấm chéo)
- Ma trận: 439 review, 439 judgment chính, 32 judgment phụ, đều qua kiểm tra số lượng và trạng thái

## Lệch so với hướng dẫn
- Claude Code 2.1.333, không phải 2.1.195; chưa báo điều phối.
- Review Claude chạy bằng hai tài khoản: tài khoản mặc định cho 117 lượt đầu (D3 15, D1 diff 75, D2 diff 2) và tài khoản claude-work cho phần còn lại.
- Chạy bằng macOS/zsh, không dùng PowerShell; các khối lệnh được chuyển sang script tương đương.
- GPT D1/D2 agent: lần đầu lỗi git fetch quá 120 giây (mạng), đã chạy lại và hoàn tất; kết quả cuối hợp lệ.
- Không có rejected_attempts.jsonl.

## Holm cho RQ3 (4 kiểm định chính)
D1/agent p=0.014599 holm=0.043796; D1/diff p=0.001000 holm=0.004000; D2/agent p=0.912909 holm=0.961304; D2/diff p=0.480652 holm=0.961304

## Còn lại
- Không có lỗi tồn tại. Chỉ số nhiễu thật, người bỏ sót, precision hiệu chỉnh: chưa đánh giá (không chấm tay).
- Kappa giám khảo phụ tính trên mẫu nhỏ; D2/gpt kappa 0.51.
