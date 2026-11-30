# Hướng dẫn chạy thực nghiệm C3 theo nhóm

C3 đo mức độ Claude và GPT phát hiện lại các vấn đề đã được ghi nhận khi review pull request. **Mỗi thành viên tự chạy trọn đợt thực nghiệm trên cả D1, D2 và D3**, từ review đến chấm bằng mô hình và phân tích. Cả nhóm dùng chung bản mã và dữ liệu đầu vào. Mỗi người lưu kết quả riêng để đối chiếu giữa các đợt chạy. Hướng dẫn dùng PowerShell trên Windows, từ thư mục gốc của repo.

**Phạm vi đợt này.** RQ2 đo tỷ lệ góp ý AI không khớp với tập vấn đề tham chiếu. Quy trình kết thúc sau khi mỗi người chạy `analyze` và nộp kết quả. Nhiễu thật, vấn đề hợp lệ bị người review bỏ sót và precision hiệu chỉnh được ghi là **chưa đánh giá** vì đợt này không có bước chấm tay.

## 1. Nhận mã và dữ liệu chung

Người điều phối gửi URL repo và mã thành viên (`r1` đến `r5`). Mỗi thành viên chuẩn bị hai đầu vào dùng chung:

| Đầu vào | Lấy ở đâu | Thành viên sử dụng |
|---|---|---|
| **Mã thực nghiệm** | Nhánh `docs/c3-experiment-guide` trên GitHub. Commit `1914117` chứa bản mã chạy và kiểm thử lấy từ commit `33471bd` của đợt gốc. | Clone nhánh rồi chọn đúng commit theo mục 2. |
| **Dữ liệu thực nghiệm** | ZIP có sẵn tại `datasets/c3-input.zip` khi clone nhánh. Có thể [tải riêng c3-input.zip](https://raw.githubusercontent.com/QuangHa0110/ai-vs-human-code-review/211cafa44d0a6bc35ab5f6123adc8c0ab1d94833/datasets/c3-input.zip) từ commit dữ liệu đã ghim. | Kiểm tra SHA-256 và giải nén từ vị trí `datasets/c3-input.zip` theo mục 2. Cả nhóm dùng đúng tập PR, commit review và nhận xét tham chiếu của đợt gốc. |

D2 cần cả 60 PR đã thu thập và 56 PR đã qua phân loại. Pipeline đối chiếu hai manifest rồi review trên 56 PR được giữ lại. Thành viên bắt đầu từ dữ liệu đã chuẩn bị, nên quy trình chạy không có bước tải benchmark, crawl GitHub hay phân loại lại nhận xét.

```text
data/
  prs/D1/          25 PR từ AACR-Bench
  prs/D2/          60 PR thu thập
  prs/D3/          15 PR từ SWE-PRBench
  classified/D2/  56 PR giữ lại để chạy
```

Mỗi người bắt đầu trong một bản checkout riêng với gói đầu vào trên. Giữ đường dẫn tương đối `data` và bắt đầu với `data/reviews/`, `data/judgments/` và `results/review-cache/` chưa có dữ liệu, vì pipeline sẽ tiếp tục từ các kết quả đã lưu nếu tìm thấy. Khi tiếp tục đợt chạy đang dở, dùng lại bản checkout và kết quả của chính mình.

## 2. Thiết lập trên máy chạy

Cần Git, Python 3.11 trở lên, `uv`, Claude Code CLI và Codex CLI. Mở PowerShell ở thư mục bạn muốn đặt repo rồi chạy khối dưới đây. Các bước tiếp theo chạy trong thư mục `ai-vs-human-code-review` vừa clone. Bạn có thể giữ hướng dẫn trên GitHub để đọc tiếp sau khi checkout commit thực nghiệm.

```powershell
git clone --branch docs/c3-experiment-guide --single-branch https://github.com/QuangHa0110/ai-vs-human-code-review.git
if ($LASTEXITCODE -ne 0) { throw 'Could not clone the experiment branch.' }
Set-Location ai-vs-human-code-review
git switch --detach 19141174f7a8f9d8de3992dd6b67725e65addbca
if ($LASTEXITCODE -ne 0) { throw 'Could not check out the pinned experiment commit.' }
uv sync --locked --extra dev
if ($LASTEXITCODE -ne 0) { throw 'Could not install the experiment dependencies.' }
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Trong thư mục repo, chạy khối sau để kiểm tra ZIP đi kèm và giải nén vào `data/`. Lệnh chỉ giải nén sau khi mã SHA-256 khớp với bản của đợt gốc.

```powershell
$expectedSha256 = 'fabd9aa77b41ef3214edf5718f3b02c87540ea83ae7c6976605c05039f153fe6'
$actualSha256 = uv run python -c "from hashlib import sha256; from pathlib import Path; print(sha256(Path('datasets/c3-input.zip').read_bytes()).hexdigest())"
if ($LASTEXITCODE -ne 0 -or $actualSha256 -ne $expectedSha256) { throw 'Input ZIP SHA-256 mismatch.' }
uv run python -m zipfile -e .\datasets\c3-input.zip .
if ($LASTEXITCODE -ne 0) { throw 'Input ZIP extraction failed.' }
```

Đặt các dòng sau trong `.env` và kiểm tra biến cùng tên trong PowerShell nếu CLI đọc cấu hình khác dự kiến. Biến môi trường của shell được ưu tiên hơn `.env`.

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

Kiểm tra dòng tổng kết của `judge`. `judged` phải bằng số PR của cấu hình hoặc của mẫu chấm chéo. Hai trường `skipped_run_error` và `skipped_parse_error` phải bằng 0. Nếu bị ngắt, chạy lại cùng lệnh sau khi xử lý nguyên nhân. Nếu một review đã chấm cần chạy lại, cập nhật judgment tương ứng để kết quả phân tích dùng đúng phiên bản review.

```powershell
uv run c3 analyze
```

Kiểm tra `rq1_rq2.csv` trong `results/`. Khi mọi lượt đầy đủ, `n_valid_judgment` là 75 cho mỗi cấu hình D1/diff, 25 cho mỗi D1/agent, 56 cho mỗi cấu hình D2 và 15 cho D3. Kiểm tra `rq3_variability.csv`, `rq6_context.csv` và `judge_agreement.csv` để xác nhận đủ lần chạy lặp, cặp diff/agent và mẫu chấm chéo.

**Khi bàn giao**, mỗi người gửi một ZIP riêng theo mã thành viên, ví dụ `c3-r1.zip`. Giữ các đường dẫn `data/reviews/`, `data/judgments/` và các bảng CSV trong `results/`. Giữ `_meta.json` của judgment và log lượt bị loại. Ghi kèm commit, SHA-256 của gói đầu vào, phiên bản hai CLI và lỗi còn lại nếu có. Gửi qua kênh nội bộ và loại `.env`, thông tin đăng nhập và `review-cache` khỏi ZIP.

## 5. Đối chiếu kết quả giữa các thành viên

Người điều phối giải nén mỗi ZIP vào một thư mục riêng theo mã thành viên và kiểm tra commit, SHA-256 và phiên bản CLI trước khi đối chiếu. Giữ review, judgment và CSV đi cùng nhau cho từng người. Mỗi người chạy trên cùng tập PR, nên các lần chạy này cho thấy mức độ ổn định của kết quả. Khi báo cáo cỡ mẫu PR, đếm mỗi PR một lần.

| Câu hỏi | Cách đọc bảng kết quả |
|---|---|
| **RQ1** | Dùng `recall_all` trong `rq1_rq2.csv` để đối chiếu mức độ phát hiện lại các vấn đề tham chiếu giữa các đợt. |
| **RQ2** | Dùng `mismatch_rate` trong `rq1_rq2.csv`. Chỉ số này lấy số góp ý AI chưa ghép được với tham chiếu chia cho tổng góp ý AI. Gọi kết quả là **tỷ lệ không khớp**. |
| **RQ3** | Dùng `rq3_pairwise.csv` để đối chiếu chênh lệch recall giữa Claude và GPT trên cùng PR. Dùng `rq3_variability.csv` để xem độ dao động qua ba lần chạy D1/diff. Khi viết kết luận, ghi rõ phạm vi hiệu chỉnh Holm áp dụng cho các phép so sánh. |
| **RQ4** | Dùng `rq4_by_category.csv` và trình bày recall cùng số vấn đề tham chiếu của từng loại. |
| **RQ5** | Dùng `rq5_pooled.csv` để báo cáo độ phủ của người và AI trên **158 vấn đề hợp lệ đã được chuyên gia xác nhận** ở D1. |
| **RQ6** | Dùng `rq6_context.csv` để đối chiếu chênh lệch recall và tỷ lệ không khớp giữa `agent` và `diff` trên cùng PR. |

Trong CSV, các ô có trạng thái `labels_not_supplied` được đọc là **chưa đánh giá**. Khi trình bày RQ2, giữ riêng tỷ lệ không khớp và phần chưa biết về chất lượng của các góp ý đó.
