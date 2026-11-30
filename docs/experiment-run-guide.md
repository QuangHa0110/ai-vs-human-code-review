# Hướng dẫn chạy thực nghiệm C3 theo nhóm

C3 đo mức độ Claude và GPT phát hiện lại các vấn đề đã được ghi nhận khi review pull request. **Mỗi thành viên tự chạy trọn đợt thực nghiệm trên cả D1, D2 và D3**, từ review đến chấm bằng mô hình và phân tích. Cả nhóm dùng chung bản mã và dữ liệu đầu vào. Mỗi người lưu kết quả riêng để đối chiếu giữa các đợt chạy. Hướng dẫn dùng PowerShell trên Windows, từ thư mục gốc của repo.

## 1. Nhận mã và dữ liệu chung

Người điều phối gửi URL repo nội bộ, commit, mã thành viên (`r1` đến `r5`) và một gói ZIP đầu vào có SHA-256. Nếu commit thực nghiệm chưa có trên remote, người điều phối cung cấp riêng bản checkout hoặc Git bundle nội bộ chứa commit đó. Nhánh `docs/c3-experiment-guide` dùng để đọc và góp ý hướng dẫn. Gói dữ liệu giữ nguyên cây thư mục bên dưới, gồm toàn bộ JSON và `_meta.json` của từng bộ. D2 cần cả dữ liệu thu thập lẫn dữ liệu đã phân loại.

```text
data/
  prs/D1/          25 PR từ AACR-Bench
  prs/D2/          60 PR thu thập
  prs/D3/          15 PR từ SWE-PRBench
  classified/D2/  56 PR giữ lại để chạy
```

Mỗi người bắt đầu trong một bản checkout riêng với gói đầu vào trên. Giữ đường dẫn tương đối `data` và bắt đầu với `data/reviews/`, `data/judgments/` và `results/review-cache/` chưa có dữ liệu, vì pipeline sẽ tiếp tục từ các kết quả đã lưu nếu tìm thấy. Khi tiếp tục đợt chạy đang dở, dùng lại bản checkout và kết quả của chính mình.

## 2. Thiết lập trên máy chạy

Cần Git, Python 3.11 trở lên, `uv`, Claude Code CLI và Codex CLI. Chạy các lệnh sau trong bản clone hoặc bản checkout có commit thực nghiệm. Nếu nhận Git bundle `c3-experiment.bundle`, dùng `git fetch .\c3-experiment.bundle refs/heads/exp/c3-run-1205` trong bản clone trước. Commit dưới đây gồm prompt giám khảo đã chỉnh và phần phân tích đợt chạy chính.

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

Đăng nhập cả hai CLI bằng tài khoản gói đăng ký của mình. Đợt chính dùng Claude Code **2.1.195** và Codex CLI **0.172.0**. Nếu phiên bản đang dùng khác, báo người điều phối để thống nhất cách ghi nhận phiên bản khi so sánh. Giữ cùng phiên bản, mô hình và prompt khi chạy tiếp đợt của mình. Gói đầu vào đã chuẩn bị sẵn nên các bước review, judge và analyze không cần điền GitHub token, API key hay salt.

```powershell
uv run c3 --help
claude --version
codex --version
```

Nếu CLI chỉ được tìm thấy qua `.cmd` hoặc `c3` báo lỗi preflight trên Windows, trỏ biến môi trường PowerShell tới executable thật của CLI rồi kiểm tra lại. Ví dụ:

```powershell
$env:C3_CLAUDE_BIN = 'C:\duong-dan-thuc\claude.exe'
& $env:C3_CLAUDE_BIN --version
```

Dùng `C3_CODEX_BIN` tương ứng cho Codex. Chế độ `agent` cần tải mã nguồn các repo GitHub về thư mục tạm để đọc tại commit review.

## 3. Chạy review

Mỗi thành viên chạy tất cả cấu hình dưới đây. Đây là ma trận của đợt gốc, tổng cộng **439 lượt review trên mỗi máy**.

| Bộ | Claude | GPT | Số lượt review |
|---|---|---|---:|
| D1 | `diff` 3 lần, `agent` 1 lần | `diff` 3 lần, `agent` 1 lần | 200 |
| D2 | `diff` 1 lần, `agent` 1 lần | `diff` 1 lần, `agent` 1 lần | 224 |
| D3 | `diff` 1 lần | Ngoài ma trận D3 | 15 |

Chạy cả khối PowerShell sau. Giữ `$matrix` trong phiên PowerShell để dùng tiếp ở mục 4. Nếu mở terminal mới, chép lại phần khai báo `$matrix`.

```powershell
$matrix = @(
    @{Dataset='D3'; Reviewer='claude'; Mode='diff';  Runs=1}
    @{Dataset='D1'; Reviewer='claude'; Mode='diff';  Runs=3}
    @{Dataset='D1'; Reviewer='claude'; Mode='agent'; Runs=1}
    @{Dataset='D1'; Reviewer='gpt';    Mode='diff';  Runs=3}
    @{Dataset='D1'; Reviewer='gpt';    Mode='agent'; Runs=1}
    @{Dataset='D2'; Reviewer='claude'; Mode='diff';  Runs=1}
    @{Dataset='D2'; Reviewer='claude'; Mode='agent'; Runs=1}
    @{Dataset='D2'; Reviewer='gpt';    Mode='diff';  Runs=1}
    @{Dataset='D2'; Reviewer='gpt';    Mode='agent'; Runs=1}
)

foreach ($job in $matrix) {
    uv run c3 review --dataset $job.Dataset --reviewer $job.Reviewer --mode $job.Mode --runs $job.Runs
    if ($LASTEXITCODE -ne 0) { throw "Review failed for $($job.Dataset)/$($job.Reviewer)/$($job.Mode)" }
}
```

Khi mất kết nối, hết lượt hoặc tiến trình bị ngắt, chạy lại đúng lệnh sau khi xử lý nguyên nhân. Kết quả hợp lệ được giữ lại; các lượt lỗi được thử lại khi chạy lại `review`. Nếu gặp `fingerprint mismatch`, báo điều phối và đối chiếu commit, phiên bản CLI, cấu hình, input và đường dẫn trước khi làm tiếp. Giữ log `rejected_attempts.jsonl` nếu có.

Chạy kiểm tra sau trước khi sang bước `judge`. Nếu có thư mục thiếu file hoặc có review lỗi, xử lý các dòng được báo rồi chạy lại khối review.

```powershell
$expected = @{D1=25; D2=56; D3=15}
$invalid = @(
    foreach ($job in $matrix) {
        foreach ($run in 1..($job.Runs)) {
            $folder = "data/reviews/$($job.Dataset)/$($job.Reviewer)/$($job.Mode)/run$run"
            $files = @(Get-ChildItem -LiteralPath $folder -File -Filter '*.json' -ErrorAction SilentlyContinue)
            if ($files.Count -ne $expected[$job.Dataset]) {
                "$folder has $($files.Count) files, expected $($expected[$job.Dataset])"
            }
            foreach ($file in $files) {
                $review = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
                if ($null -ne $review.error -or $review.parse_error -ne $false) {
                    "$folder/$($file.Name) error=$($review.error) parse_error=$($review.parse_error)"
                }
            }
        }
    }
)
if ($invalid.Count -gt 0) { throw ($invalid -join [Environment]::NewLine) }
'All 439 review records passed the count and status checks.'
```

`comments: []` là kết quả hợp lệ khi `error` là `null` và `parse_error` là `false`.

## 4. Chạy giám khảo và phân tích trên máy mình

Mỗi thành viên dùng Claude làm giám khảo chính cho toàn bộ review do mình chạy. Khối sau dùng `$matrix` ở mục 3.

```powershell
foreach ($job in $matrix) {
    foreach ($run in 1..($job.Runs)) {
        uv run c3 judge --judge claude --dataset $job.Dataset --reviewer $job.Reviewer --mode $job.Mode --run $run
        if ($LASTEXITCODE -ne 0) { throw "Judge failed for $($job.Dataset)/$($job.Reviewer)/$($job.Mode)/run$run" }
    }
}
```

Sau đó dùng GPT làm giám khảo phụ trên mẫu D1/D2, chế độ `diff`, lần 1. Với seed chung, mỗi reviewer có 5 PR được chấm chéo ở D1 và 11 PR ở D2, tổng cộng 32 lượt chấm chéo cho mỗi thành viên.

```powershell
foreach ($dataset in 'D1', 'D2') {
    foreach ($reviewer in 'claude', 'gpt') {
        uv run c3 judge --judge gpt --dataset $dataset --reviewer $reviewer --mode diff --run 1 --validation-only
        if ($LASTEXITCODE -ne 0) { throw "Judge failed for $dataset/$reviewer/diff/run1" }
    }
}
```

Kiểm tra dòng tổng kết của `judge`. `judged` phải bằng số PR của cấu hình hoặc của mẫu chấm chéo. Hai trường `skipped_run_error` và `skipped_parse_error` phải bằng 0. Nếu bị ngắt, chạy lại cùng lệnh sau khi xử lý nguyên nhân. Nếu review phải chạy lại sau khi đã chấm, cập nhật cả judgment và mọi bài chấm tay phụ thuộc vào review đó.

```powershell
uv run c3 analyze
```

Kiểm tra `rq1_rq2.csv` trong `results/`. Khi mọi lượt đầy đủ, `n_valid_judgment` là 75 cho mỗi cấu hình D1/diff, 25 cho mỗi D1/agent, 56 cho mỗi cấu hình D2 và 15 cho D3. Kiểm tra `rq3_variability.csv`, `rq6_context.csv` và `judge_agreement.csv` để xác nhận đủ lần chạy lặp, cặp diff/agent và mẫu chấm chéo.

**Khi bàn giao**, mỗi người gửi một ZIP riêng theo mã thành viên, ví dụ `c3-r1.zip`. Giữ các đường dẫn `data/reviews/`, `data/judgments/` và các bảng CSV trong `results/`. Giữ `_meta.json` của judgment và log lượt bị loại. Ghi kèm commit, SHA-256 của gói đầu vào, phiên bản hai CLI và lỗi còn lại nếu có. Gửi qua kênh nội bộ và loại `.env`, thông tin đăng nhập, `review-cache` và khóa chấm mù khỏi ZIP. Người điều phối giải nén mỗi ZIP vào một thư mục riêng theo mã thành viên và so sánh các bảng CSV giữa các đợt chạy. Hai người có thể tạo cùng đường dẫn artifact nhưng nội dung khác nhau, nên mỗi đợt cần giữ nguyên bộ review và judgment đi cùng nhau.

## 5. Chấm tay cho đợt dùng trong báo cáo nhóm

### Chuẩn bị gói chấm

Sau khi mọi người đã tự chạy và phân tích ở mục 4, chọn đợt chạy làm nguồn cho phần chấm tay của báo cáo nhóm. Nhãn được gắn với fingerprint của review từ đợt đã chọn. Nếu cần chấm tay một đợt khác, xuất gói riêng từ review và judgment của đợt đó.

**Với đợt chạy gốc**, gói hiệu chuẩn có 20 mục và gói D2 có 80 mục, chia đều giữa hai reviewer. Gói D1 cũ có 71 mục của Claude. Người điều phối xuất lại D1 trước khi gửi bài chấm để có đủ **116 mục** theo giám khảo chính, gồm 71 của Claude và 45 của GPT.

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

`analyze --labels-dir` ghi lại các bảng của đợt được chọn trong `results/`. Đối chiếu trạng thái nhãn trong `rq1_rq2.csv`. Mẫu D2 được báo là `sampled_estimate`. Các chỉ số cần nhãn cho `agent` có thể còn trống vì đợt chấm tay này lấy góp ý `diff`. Bản nháp báo cáo nằm tại `docs/report/c3-report.md` trong bản checkout thực nghiệm.
