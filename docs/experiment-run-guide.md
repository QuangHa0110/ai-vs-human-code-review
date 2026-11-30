# Hướng dẫn chạy thực nghiệm C3 theo nhóm

C3 đo mức độ Claude và GPT phát hiện lại các vấn đề đã được ghi nhận khi review pull request. Nhóm dùng chung một bản dữ liệu và chia việc theo cấu hình chạy. Hướng dẫn dùng PowerShell trên Windows, từ thư mục gốc của repo.

## 1. Nhận phần việc và dữ liệu

Đợt chạy chính đã có kết quả lưu. Nếu đang hoàn thiện báo cáo hiện tại, dùng kết quả đã lưu để chấm tay và phân tích theo mục 5. Chỉ chạy các cấu hình được giao khi cần bổ sung kết quả hoặc tái lập đợt chạy.

| Vai trò đề xuất | Việc phụ trách | Điều kiện bắt đầu |
|---|---|---|
| r1 | Chạy Claude review | Có gói dữ liệu và Claude CLI |
| r2 | Chạy GPT review | Có gói dữ liệu và Codex CLI |
| r3 | Chạy Claude làm giám khảo chính | Đã nhận đủ review cho cấu hình tương ứng |
| r4 | Chạy GPT làm giám khảo phụ | Đã nhận review D1/D2 ở chế độ `diff`, lần 1 |
| r5 | Điều phối dữ liệu, nhận kết quả, giao bài chấm tay và tổng hợp | Giữ bản dữ liệu chung và phân công cho từng người |

Người điều phối gửi URL repo nội bộ, commit, vai trò và một gói ZIP đầu vào có SHA-256. Nếu commit thực nghiệm chưa có trên remote, người điều phối cung cấp riêng bản checkout hoặc Git bundle nội bộ chứa commit đó. Nhánh `docs/c3-experiment-guide` dùng để đọc và góp ý hướng dẫn. Gói dữ liệu giữ nguyên cây thư mục bên dưới, gồm toàn bộ JSON và `_meta.json` của từng bộ. D2 cần cả dữ liệu thu thập lẫn dữ liệu đã phân loại.

```text
data/
  prs/D1/          25 PR từ AACR-Bench
  prs/D2/          60 PR thu thập
  prs/D3/          15 PR từ SWE-PRBench
  classified/D2/  56 PR giữ lại để chạy
```

Nếu chỉ chạy một bộ, có thể nhận riêng các thư mục tương ứng. Giữ nguyên đường dẫn tương đối `data` ở mọi máy. Pipeline ghi và đối chiếu trường `source` theo cách hệ điều hành biểu diễn đường dẫn, nên lượt chạy cần gộp với kết quả Windows cũng dùng Windows. Tái lập từ đầu thì dùng bản checkout riêng với gói đầu vào trên. Khi tiếp tục lượt đang dở, dùng lại thư mục và kết quả của chính lượt đó.

## 2. Thiết lập trên máy chạy

Cần Git, Python 3.11 trở lên, `uv` và CLI phù hợp với phần việc. Chạy các lệnh sau trong bản clone hoặc bản checkout có commit thực nghiệm. Nếu nhận Git bundle `c3-experiment.bundle`, dùng `git fetch .\c3-experiment.bundle refs/heads/exp/c3-run-1205` trong bản clone trước. Commit dưới đây gồm prompt giám khảo đã chỉnh và phần phân tích đợt chạy chính.

```powershell
git switch --detach 33471bdbb1dcf81d9d52fb41e7415e9cc7c0ce84
uv sync --locked --extra dev
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Get-FileHash .\c3-input.zip -Algorithm SHA256
```

`c3-input.zip` là tên dùng trong ví dụ. So SHA-256 với giá trị người điều phối gửi rồi giải nén vào gốc repo. Đặt các dòng sau trong `.env` và kiểm tra biến cùng tên trong PowerShell nếu CLI đọc cấu hình khác dự kiến. Biến môi trường của shell được ưu tiên hơn `.env`.

```dotenv
C3_DATA_DIR=data
C3_RESULTS_DIR=results
C3_SEED=20261121
C3_GPT_BACKEND=codex_cli
C3_MODEL_CLAUDE=claude-sonnet-5-5
C3_MODEL_GPT=gpt-6.2-sol
C3_JUDGE_PRIMARY=claude
C3_JUDGE_SECONDARY=gpt
```

Đăng nhập CLI bằng tài khoản gói đăng ký được phân công. Đợt chính dùng Claude Code **2.1.195** và Codex CLI **0.172.0**. Nếu phiên bản đang dùng khác, báo người điều phối trước khi chạy chung đợt để thống nhất cách ghi nhận phiên bản. Giữ cùng phiên bản, mô hình và prompt khi chạy tiếp một cấu hình. Gói đầu vào đã chuẩn bị sẵn nên các bước review, judge và analyze không cần điền GitHub token, API key hay salt.

```powershell
uv run c3 --help
claude --version   # Người chạy Claude
codex --version    # Người chạy GPT
```

Nếu CLI chỉ được tìm thấy qua `.cmd` hoặc `c3` báo lỗi preflight trên Windows, trỏ biến môi trường PowerShell tới executable thật của CLI rồi kiểm tra lại. Ví dụ:

```powershell
$env:C3_CLAUDE_BIN = 'C:\duong-dan-thuc\claude.exe'
& $env:C3_CLAUDE_BIN --version
```

Dùng `C3_CODEX_BIN` tương ứng cho Codex. Chế độ `agent` cần tải mã nguồn các repo GitHub về thư mục tạm để đọc tại commit review.

## 3. Chạy review

Chạy từng lệnh thuộc phần việc được giao. D1 dùng `--runs 3` cho `diff` để chạy cả lần 1–3. Nếu cần bàn giao lần 1 sớm cho giám khảo, chạy lệnh đó với `--runs 1` trước, rồi chạy lại với `--runs 3` để bổ sung lần 2 và 3.

```powershell
# r1 — Claude
uv run c3 review --dataset D3 --reviewer claude --mode diff --runs 1
uv run c3 review --dataset D1 --reviewer claude --mode diff --runs 3
uv run c3 review --dataset D1 --reviewer claude --mode agent --runs 1
uv run c3 review --dataset D2 --reviewer claude --mode diff --runs 1
uv run c3 review --dataset D2 --reviewer claude --mode agent --runs 1

# r2 — GPT
uv run c3 review --dataset D1 --reviewer gpt --mode diff --runs 3
uv run c3 review --dataset D1 --reviewer gpt --mode agent --runs 1
uv run c3 review --dataset D2 --reviewer gpt --mode diff --runs 1
uv run c3 review --dataset D2 --reviewer gpt --mode agent --runs 1
```

Khi mất kết nối, hết lượt hoặc tiến trình bị ngắt, chạy lại đúng lệnh sau khi xử lý nguyên nhân. Kết quả hợp lệ được giữ lại; các lượt lỗi được thử lại khi chạy lại `review`. Nếu gặp `fingerprint mismatch`, báo điều phối và đối chiếu commit, phiên bản CLI, cấu hình, input và đường dẫn trước khi làm tiếp. Giữ log `rejected_attempts.jsonl` nếu có.

Kiểm tra mỗi thư mục `runN` có 25 JSON cho D1, 56 cho D2 hoặc 15 cho D3. Ví dụ kiểm tra D2 GPT diff lần 1:

```powershell
$files = @(Get-ChildItem 'data/reviews/D2/gpt/diff/run1' -File -Filter '*.json' -ErrorAction Stop)
$files.Count
$files | ForEach-Object {
    $review = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($null -ne $review.error -or $review.parse_error -ne $false) {
        [pscustomobject]@{ PR = $review.pr_id; Error = $review.error; ParseError = $review.parse_error }
    }
}
```

Kiểm tra đủ số file và xử lý các dòng lỗi trước khi báo hoàn tất. `comments: []` là kết quả hợp lệ khi `error` là `null` và `parse_error` là `false`.

## 4. Chạy giám khảo và nộp kết quả

Giám khảo giải nén các gói review đã nhận vào đúng vị trí `data/reviews/`. Giám khảo chính chạy từng cấu hình đã nhận đủ review. Ví dụ dưới đây chấm D1/Claude/diff cả ba lần và D3/Claude/diff lần 1. Với các cấu hình còn lại ở mục 3, dùng đúng `--dataset`, `--reviewer`, `--mode` và `--run 1`.

```powershell
foreach ($run in 1..3) {
    uv run c3 judge --judge claude --dataset D1 --reviewer claude --mode diff --run $run
    if ($LASTEXITCODE -ne 0) { throw "Judge failed for D1/claude/diff/run$run" }
}
uv run c3 judge --judge claude --dataset D3 --reviewer claude --mode diff --run 1
```

D1/GPT/diff cũng chấm đủ `--run 1`, `--run 2` và `--run 3`. Giám khảo phụ chỉ chấm mẫu kiểm tra của D1/D2, chế độ `diff`, lần 1. Với seed chung, mỗi reviewer có 5 PR được chấm chéo ở D1 và 11 PR ở D2.

```powershell
foreach ($dataset in 'D1', 'D2') {
    foreach ($reviewer in 'claude', 'gpt') {
        uv run c3 judge --judge gpt --dataset $dataset --reviewer $reviewer --mode diff --run 1 --validation-only
        if ($LASTEXITCODE -ne 0) { throw "Judge failed for $dataset/$reviewer/diff/run1" }
    }
}
```

Kiểm tra dòng tổng kết của `judge`: `judged` phải bằng số PR được giao và hai trường `skipped_run_error`, `skipped_parse_error` phải bằng 0. Nếu bị ngắt, chạy lại cùng lệnh sau khi xử lý nguyên nhân. Nếu review phải chạy lại sau khi đã chấm, báo điều phối để cập nhật cả judgment và mọi bài chấm tay phụ thuộc vào review đó.

**Khi bàn giao**, nén các thư mục của cấu hình mình chạy, giữ đường dẫn từ `data/` để giải nén đúng chỗ. Review nằm ở `data/reviews/<bộ>/<reviewer>/<chế độ>/`; judgment nằm ở `data/judgments/<bộ>/<giám khảo>/<reviewer>/<chế độ>/runN/`. Giữ `_meta.json` của judgment và log lượt bị loại. Kèm mã thành viên, commit, cấu hình đã chạy, phiên bản CLI, số PR hợp lệ và lỗi còn lại nếu có. Khi hai gói có cùng đường dẫn nhưng nội dung khác nhau, người điều phối đối chiếu với người chạy trước khi gộp. Gửi qua kênh nội bộ của nhóm. Loại `.env`, thông tin đăng nhập, `review-cache` và khóa chấm mù khỏi gói bàn giao.

## 5. Chấm tay và tổng hợp

### Chuẩn bị gói chấm

**Với kết quả hiện tại**, gói hiệu chuẩn có 20 mục và gói D2 có 80 mục, chia đều giữa hai reviewer. Gói D1 cũ có 71 mục của Claude. Người điều phối xuất lại D1 trước khi gửi bài chấm để có đủ **116 mục** theo giám khảo chính, gồm 71 của Claude và 45 của GPT.

Để xuất bài, dùng một bản checkout Windows riêng với `C3_DATA_DIR=data`. Copy dữ liệu đầu vào, các thư mục review `diff/run1` cần dùng và thư mục giám khảo chính `data/judgments/<bộ>/claude/` vào đúng vị trí. Giữ judgment GPT trên máy tổng hợp. `sample` bỏ qua cả PR nếu thấy hai giám khảo trả về tập ghép khác nhau, nên bản checkout dùng để xuất bài chỉ cần judgment chính. Chạy lệnh D1 bên dưới, kiểm tra `items` trong dòng tổng kết, rồi chuyển gói `annotation-d1-full` và khóa riêng tương ứng về máy điều phối. Với một đợt tái lập, tạo đủ ba gói từ kết quả của đợt đó.

```powershell
uv run c3 sample --dataset D1 --reviewers 'claude,gpt' --raters 'r1,r2,r3,r4,r5' --output-dir results/annotation-d1-full --private-dir results/annotation-private-d1-full
```

Nếu cần tạo lại gói hiệu chuẩn và D2 trong đợt tái lập, chạy thêm:

```powershell
uv run c3 calibration-set --n 20 --raters 'r1,r2,r3,r4,r5' --output-dir results/calibration
uv run c3 sample --dataset D2 --reviewers 'claude,gpt' --per-reviewer 40 --raters 'r1,r2,r3,r4,r5' --output-dir results/annotation-d2 --private-dir results/annotation-private-d2
```

### Chấm và ghép nhãn

**Mỗi thành viên** nhận ba file có cùng tên `rater-0N.json` nhưng thuộc ba bộ khác nhau. Chấm bộ hiệu chuẩn trước. Với D1/D2, thêm nhãn cho từng `item_id` trong `labels`, giữ nguyên `items`, rồi gửi lại file theo từng bộ. Hai người chấm độc lập mỗi mục. Nếu chọn `noise`, điền `cause` theo danh sách trong hướng dẫn. [Hướng dẫn ghi nhãn](annotation-guide.md)

**Người điều phối** copy `assignments/` từ từng gói sang thư mục nhận bài tương ứng và giữ khóa riêng. Chạy hiệu chuẩn trước và dùng ngưỡng `pooled.kappa >= 0.6` đã thống nhất. Người phân xử chốt bất đồng và ghi `missed_by_human` dạng boolean cho mọi mục. Với vấn đề mới hợp lệ ở D1, dùng chung một `issue_id` cho các góp ý nói về cùng vấn đề. Giải quyết các mục `insufficient` trước khi ghép nhãn báo cáo.

```powershell
uv run c3 calibration-kappa --labels-dir results/calibration-labels
uv run c3 merge-labels --labels-dir results/labels-d1 --private-dir results/annotation-private-d1-full --adjudication results/adjudication-d1.json
uv run c3 merge-labels --labels-dir results/labels-d2 --private-dir results/annotation-private-d2 --adjudication results/adjudication-d2.json
```

Sau khi hai lệnh `merge-labels` thành công, chạy đoạn sau để tạo một file UTF-8 mà `analyze` có thể đọc:

```powershell
@'
import json
from pathlib import Path

schema = "c3-adjudication-v1"
items = []
for folder, dataset in [("labels-d1", "D1"), ("labels-d2", "D2")]:
    source = Path("results") / folder / "adjudicated_labels.json"
    payload = json.loads(source.read_text(encoding="utf-8"))
    if payload.get("schema") != schema or not payload.get("items"):
        raise SystemExit(f"Invalid or empty labels: {source}")
    if any(item.get("dataset") != dataset for item in payload["items"]):
        raise SystemExit(f"Dataset mismatch: {source}")
    items.extend(payload["items"])

target = Path("results/labels/adjudicated_labels.json")
target.parent.mkdir(parents=True, exist_ok=True)
with target.open("x", encoding="utf-8") as output:
    json.dump({"schema": schema, "items": items}, output, ensure_ascii=False, indent=2)
'@ | uv run python -
if ($LASTEXITCODE -ne 0) { throw 'Label bundle creation failed' }
uv run c3 analyze --labels-dir results/labels
```

Có thể chạy `uv run c3 analyze` trước khi nhận nhãn. `analyze` ghi lại các bảng trong `results/`. Sau khi chạy, đối chiếu `rq1_rq2.csv` với số cấu hình và số lượt hợp lệ đã bàn giao. Khi mọi lượt đầy đủ, số judgment chính là 75 cho mỗi cấu hình D1/diff (25 PR × 3 lần), 25 cho mỗi D1/agent, 56 cho mỗi D2 và 15 cho D3. Kiểm tra `rq3_variability.csv`, `rq6_context.csv` và `judge_agreement.csv` để xác nhận đủ lần chạy lặp, cặp diff/agent và mẫu chấm chéo. Mẫu D2 được báo là `sampled_estimate`. Các chỉ số cần nhãn cho `agent` có thể còn trống vì đợt chấm tay này lấy góp ý `diff`. Bản nháp báo cáo nằm tại `docs/report/c3-report.md` trong bản checkout thực nghiệm.
