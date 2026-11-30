# Hướng dẫn chạy thực nghiệm C3 theo nhóm

C3 đo mức độ Claude và GPT phát hiện lại các vấn đề đã được ghi nhận khi review pull request. **Mỗi thành viên tự chạy trọn đợt thực nghiệm trên cả D1, D2 và D3**, từ review đến chấm bằng mô hình và phân tích. Cả nhóm dùng chung bản mã và dữ liệu đầu vào. Mỗi người lưu kết quả riêng để đối chiếu giữa các đợt chạy. Hướng dẫn dùng PowerShell trên Windows, từ thư mục gốc của repo.

**Phạm vi đợt này.** RQ2 đo tỷ lệ góp ý AI không khớp với tập vấn đề tham chiếu. Quy trình kết thúc sau khi mỗi người chạy `analyze` và nộp kết quả. Nhiễu thật, vấn đề hợp lệ bị người review bỏ sót và precision hiệu chỉnh được ghi là **chưa đánh giá** vì đợt này không có bước chấm tay.

## 1. Nhận mã và dữ liệu chung

Người điều phối gửi URL repo và mã thành viên (`r1` đến `r5`). Mỗi thành viên chuẩn bị hai đầu vào dùng chung:

| Đầu vào | Lấy ở đâu | Thành viên sử dụng |
|---|---|---|
| **Mã thực nghiệm** | Nhánh `docs/c3-experiment-guide` trên GitHub. Commit `1914117` là mốc cho bản mã chạy và kiểm thử lấy từ commit `33471bd` của đợt gốc. | Clone nhánh để nhận tài liệu mới nhất. Kiểm tra các file chạy khớp với mốc theo mục 2. |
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

Cần Git, Python 3.11 trở lên, `uv`, Claude Code CLI và Codex CLI. Mở PowerShell ở thư mục bạn muốn đặt repo rồi chạy khối dưới đây. Các bước tiếp theo chạy trong thư mục `ai-vs-human-code-review` vừa clone. Lệnh kiểm tra phiên bản đối chiếu các file chạy với mốc `1914117` để bạn có thể đọc hướng dẫn mới nhất ngay trong bản clone.

```powershell
git clone --branch docs/c3-experiment-guide --single-branch https://github.com/QuangHa0110/ai-vs-human-code-review.git
if ($LASTEXITCODE -ne 0) { throw 'Could not clone the experiment branch.' }
Set-Location ai-vs-human-code-review
git diff --quiet 19141174f7a8f9d8de3992dd6b67725e65addbca -- src tests pyproject.toml uv.lock .env.example .gitignore
if ($LASTEXITCODE -ne 0) { throw 'The checkout differs from the pinned experiment code.' }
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

Thay giá trị của các dòng tương ứng trong `.env`. Biến môi trường cùng tên trong PowerShell được ưu tiên hơn `.env`.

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

Đăng nhập cả hai CLI bằng tài khoản gói đăng ký của mình. Đợt chính dùng Claude Code **2.1.195** và Codex CLI **0.172.0**. Nếu dùng phiên bản khác, báo người điều phối trước khi chạy và ghi lại phiên bản thực tế cùng kết quả. Giữ cùng phiên bản và cấu hình khi chạy tiếp một đợt. Gói đầu vào đã chuẩn bị sẵn nên các bước `review`, `judge` và `analyze` không cần GitHub token, API key hay salt.

```powershell
uv run c3 --help
```

Nếu CLI chỉ được tìm thấy qua `.cmd` hoặc `c3` báo lỗi preflight trên Windows, trỏ biến môi trường PowerShell tới executable thật của CLI rồi kiểm tra lại. Ví dụ:

```powershell
$env:C3_CLAUDE_BIN = 'C:\duong-dan-thuc\claude.exe'
& $env:C3_CLAUDE_BIN --version
```

Dùng `C3_CODEX_BIN` tương ứng cho Codex. Chế độ `agent` cần tải mã nguồn các repo GitHub về thư mục tạm để đọc tại commit review.

### Chạy thử trước khi chạy cả ma trận

Khối này kiểm tra cấu hình thực tế và thử **4 lượt review trên cùng một PR nhỏ của D1**. Claude và GPT đều chạy một lượt `diff` và một lượt `agent`. Các lệnh dùng model thật và lưu kết quả trong thư mục tạm riêng. Qua được bước này rồi mới chạy mục 3. Nếu bước thử báo lỗi, xem executable, model và lỗi trong thông báo để xử lý trước.

```powershell
@'
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from c3.cli import _load_review_prs, _probe_review_version
from c3.config import load_settings
from c3.models import save_json
from c3.runners import make_runner

settings = load_settings()
if (settings.data_dir, settings.results_dir, settings.seed) != (Path("data"), Path("results"), 20261121):
    raise SystemExit("Check C3_DATA_DIR, C3_RESULTS_DIR and C3_SEED in .env and PowerShell.")
if (settings.judge_primary, settings.judge_secondary) != ("claude", "gpt"):
    raise SystemExit("Check C3_JUDGE_PRIMARY and C3_JUDGE_SECONDARY.")
models = {"claude": ("claude_cli", "claude-sonnet-5-5"), "gpt": ("codex_cli", "gpt-6.2-sol")}
for reviewer, expected in models.items():
    spec = settings.reviewers[reviewer]
    if (spec.backend, spec.model) != expected:
        raise SystemExit(f"{reviewer}: unexpected backend or model; check .env and PowerShell.")
    runner = make_runner(reviewer, settings)
    version = _probe_review_version(runner)
    if not version:
        raise SystemExit(f"{reviewer}: C3 could not run the configured executable.")
    print(f"{reviewer}: {runner.executable} / {version} / {spec.model}", flush=True)

_, prs = _load_review_prs(settings, "D1")
pr = min(prs, key=lambda item: (len(item.diff), item.pr_id))
filename = pr.pr_id.replace("/", "__") + ".json"
with TemporaryDirectory(prefix="c3-smoke-", ignore_cleanup_errors=True) as folder:
    smoke_data = Path(folder) / "data"
    save_json(pr, smoke_data / "prs" / "D1" / filename)
    save_json({"dataset": "D1", "selected_pr_ids": [pr.pr_id]}, smoke_data / "prs" / "D1" / "_meta.json")
    env = {**os.environ, "C3_DATA_DIR": str(smoke_data), "C3_RESULTS_DIR": str(Path(folder) / "results")}
    for reviewer in models:
        for mode in ("diff", "agent"):
            subprocess.run([sys.executable, "-m", "c3", "review", "--dataset", "D1", "--reviewer", reviewer,
                            "--mode", mode, "--runs", "1"], env=env, check=True)
            record_path = smoke_data / "reviews" / "D1" / reviewer / mode / "run1" / filename
            record = json.loads(record_path.read_text(encoding="utf-8"))
            if record.get("error") is not None or record.get("parse_error") is not False:
                raise SystemExit(f"{reviewer}/{mode}: error={record.get('error')}, parse_error={record.get('parse_error')}")
            print(f"{reviewer}/{mode}: OK ({len(record['comments'])} comments)")
'@ | uv run python -
if ($LASTEXITCODE -ne 0) { throw 'The smoke check failed; resolve the error before starting the full matrix.' }
```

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

Khi mất kết nối, hết lượt hoặc tiến trình bị ngắt, xử lý nguyên nhân rồi chạy lại đúng lệnh. `review` giữ các kết quả hợp lệ và thử lại các lượt lỗi. Nếu gặp `fingerprint mismatch`, đối chiếu commit, phiên bản CLI, cấu hình, input và đường dẫn rồi báo điều phối. Giữ log `rejected_attempts.jsonl` nếu có.

Nếu muốn tạo review mới cho một PR đã chấm, hãy bắt đầu **một đợt riêng trong bản clone mới**. Giữ các file review và judgment của từng đợt đi cùng nhau. Judgment lưu chỉ số của góp ý trong file review, nên việc đặt file review mới cạnh judgment cũ có thể làm `analyze` tính nhầm dù số góp ý vẫn giống nhau.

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
        $expectedCount = if ($dataset -eq 'D1') { 5 } else { 11 }
        $folder = "data/judgments/$dataset/gpt/$reviewer/diff/run1"
        $manifest = Get-Content -LiteralPath (Join-Path $folder '_meta.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
        $expectedFiles = @($manifest.selected_pr_ids | ForEach-Object { $_.Replace('/', '__') + '.json' })
        $actualFiles = @(Get-ChildItem -LiteralPath $folder -File -Filter '*.json' -ErrorAction Stop | Where-Object Name -ne '_meta.json' | Select-Object -ExpandProperty Name)
        if ($manifest.selected_count -ne $expectedCount -or $expectedFiles.Count -ne $expectedCount -or
            $actualFiles.Count -ne $expectedCount -or $manifest.skipped_run_error -ne 0 -or $manifest.skipped_parse_error -ne 0 -or
            (Compare-Object $expectedFiles $actualFiles)) {
            throw "Incomplete secondary judgments for $dataset/$reviewer/diff/run1"
        }
    }
}
```

Nếu `judge` bị ngắt, xử lý nguyên nhân rồi chạy lại cùng lệnh với các review hiện có. Khi khối chấm chéo trên hoàn tất, đã có đủ **32 file judgment**, và các tên file khớp với manifest của từng nhóm.

```powershell
uv run c3 analyze
if ($LASTEXITCODE -ne 0) { throw 'Analysis failed; check the error before sharing results.' }
$rows = @(Import-Csv -LiteralPath 'results/rq1_rq2.csv' -ErrorAction Stop)
$expectedPerRun = @{D1=25; D2=56; D3=15}
foreach ($job in $matrix) {
    $valid = @($rows | Where-Object { $_.dataset -eq $job.Dataset -and $_.reviewer -eq $job.Reviewer -and
        $_.mode -eq $job.Mode -and $_.metric -eq 'n_valid_judgment' })
    if ($valid.Count -ne 1 -or [int]$valid[0].value -ne ($expectedPerRun[$job.Dataset] * $job.Runs)) {
        throw "Incomplete primary judgments for $($job.Dataset)/$($job.Reviewer)/$($job.Mode)"
    }
}
'All 439 primary judgments were accepted by analyze.'
```

Trong `rq1_rq2.csv`, **75** là số judgment hợp lệ qua cả ba lần chạy của mỗi reviewer ở D1/`diff`. Các chỉ số chính dùng lần 1. `judge_agreement.csv` đo mức đồng thuận theo *vấn đề tham chiếu*, còn số PR là số đếm từ manifest ở bước chấm chéo. Với D3, `missing_agent_pair` trong `rq6_context.csv` là trạng thái dự kiến vì D3 chỉ chạy `diff`.

**Khi bàn giao**, mỗi người gửi một ZIP riêng theo mã thành viên, ví dụ `c3-r1.zip`. Giữ các đường dẫn `data/reviews/`, `data/judgments/` và các bảng CSV trong `results/`. Giữ `_meta.json` của judgment và log lượt bị loại. Ghi kèm commit, SHA-256 của gói đầu vào, phiên bản hai CLI và lỗi còn lại nếu có. Gửi qua kênh nội bộ và loại `.env`, thông tin đăng nhập và `review-cache` khỏi ZIP.

## 5. Đối chiếu kết quả giữa các thành viên

Người điều phối giải nén mỗi ZIP vào một thư mục riêng theo mã thành viên và kiểm tra commit, SHA-256 và phiên bản CLI trước khi đối chiếu. Giữ review, judgment và CSV đi cùng nhau cho từng người. Mỗi người chạy trên cùng tập PR, nên các lần chạy này cho thấy mức độ ổn định của kết quả. Khi báo cáo cỡ mẫu PR, đếm mỗi PR một lần.

| Câu hỏi | Cách đọc bảng kết quả |
|---|---|
| **RQ1** | Dùng `recall_all` trong `rq1_rq2.csv` để đối chiếu mức độ phát hiện lại các vấn đề tham chiếu giữa các đợt. |
| **RQ2** | Dùng `mismatch_rate` trong `rq1_rq2.csv`. Chỉ số này lấy số góp ý AI chưa ghép được với tham chiếu chia cho tổng góp ý AI. Gọi kết quả là **tỷ lệ không khớp**. |
| **RQ3** | Trong `rq3_pairwise.csv`, lấy các dòng `primary=pr_cluster_permutation` của lần 1. `recall_difference` là trung bình theo PR của chênh lệch `reviewer_a − reviewer_b`. Dùng `rq3_variability.csv` để xem độ dao động qua ba lần chạy D1/`diff`. |
| **RQ4** | Dùng `rq4_by_category.csv` và trình bày recall cùng số vấn đề tham chiếu của từng loại. |
| **RQ5** | Dùng `rq5_pooled.csv` để báo cáo độ phủ của người và AI trên **158 vấn đề hợp lệ đã được chuyên gia xác nhận** ở D1. |
| **RQ6** | Dùng `rq6_context.csv` để đối chiếu chênh lệch recall và tỷ lệ không khớp giữa `agent` và `diff` trên cùng PR. |

Trong CSV, các ô có trạng thái `labels_not_supplied` được đọc là **chưa đánh giá**. Khi trình bày RQ2, giữ riêng tỷ lệ không khớp và phần chưa biết về chất lượng của các góp ý đó.

### Hiệu chỉnh Holm cho kiểm định chính của RQ3

Cột `p_holm` do pipeline xuất áp dụng cho các dòng McNemar thăm dò trong từng bộ và chế độ. Để báo cáo Holm cho kiểm định chính, hiệu chỉnh cùng lúc **bốn** `p_value` của các dòng `pr_cluster_permutation` thuộc D1/D2 × `diff`/`agent`:

```powershell
@'
from csv import DictReader
from pathlib import Path
from statsmodels.stats.multitest import multipletests

with Path("results/rq3_pairwise.csv").open(encoding="utf-8", newline="") as handle:
    rows = [row for row in DictReader(handle) if row["primary"] == "pr_cluster_permutation"]
expected = {(dataset, mode) for dataset in ("D1", "D2") for mode in ("diff", "agent")}
if len(rows) != 4 or {(row["dataset"], row["mode"]) for row in rows} != expected:
    raise SystemExit("Expected one primary comparison per D1/D2 and diff/agent combination.")
if any(row["status"] != "ok" for row in rows):
    raise SystemExit("A primary comparison is incomplete.")
p_values = [float(row["p_value"]) for row in rows]
adjusted = multipletests(p_values, method="holm")[1]
for row, raw, holm in zip(rows, p_values, adjusted):
    print(f"{row['dataset']}/{row['mode']}: p={raw:.6f}, p_holm_4={holm:.6f}")
'@ | uv run python -
if ($LASTEXITCODE -ne 0) { throw 'The RQ3 Holm check failed.' }
```
