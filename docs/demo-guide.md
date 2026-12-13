# 约 4 分钟的 DocQA 演示

在项目根目录使用 PowerShell，提前按 [README](../README.md) 安装依赖并启动 Docker Desktop。演示使用合成数据和本机服务。

## 0:00–0:45　说明目的并确认服务

用一句话说明问题，即 HTTP 200 只说明接口返回成功，页序和正文仍需按独立预期验证。检查本机服务，退出码按运行器规定解读。容器已有且停止时用 `docker start docqa-stirling`。

```powershell
curl.exe -s -o NUL -w "%{http_code}" http://localhost:8080/v1/api-docs
```

## 0:45–1:30　执行并打开实际报告

```powershell
.\.venv\Scripts\python.exe run_tests.py
```

打开终端打印的 `report.html`。指给面试官看正式回归、Pytest 原始统计和探索一栏。本阶段实测为 231/235。四项已知失败保留原断言，所以固定版本的完整执行退出码为 1。`summary.json` 内有此次执行文件的哈希和工作区状态。

## 1:30–2:30　追查 NEG-006 的失败

在「失败分析」查看 NEG-006，或用以下命令读取真实请求、响应和报告中独立读取的页角度。

```powershell
$run = Get-ChildItem -LiteralPath .\runs -Directory -Filter 'phase10-*' |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'report.html') } |
    Sort-Object Name | Select-Object -Last 1
$summary = Get-Content -LiteralPath (Join-Path $run.FullName 'summary.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$negative = $summary.cases | Where-Object case_id -eq 'NEG-006'
foreach ($name in @('request.json', 'response.json')) {
    Get-Content -LiteralPath (Join-Path $negative.evidence.directory $name) -Raw -Encoding UTF8
}
$negative.actual.'有效角度'
```

指出请求没有 `angle`，预期记录要求缺参时返回 400，实测返回 200 和三页各 90°。请求模型同时标记必填和初始化 90°，定位说明见 [历史研究的缺陷记录](historical-defect-study.md#阶段-09-四项现有失败记录)。

## 2:30–3:20　展示历史回归

在「测试用例」搜索 `HIST-00`，选 PASS。三项用例由上游 #4810 的修复设计。展示上传 B、C、A，预期及实际 C、A、B。说明三个场景各自检查 LF、CRLF 和显式顺序优先级。

```powershell
$summary.cases | Where-Object { $_.case_id -like 'HIST-*' } |
    Select-Object case_id, display_status
```

打开任一 HIST 记录的证据，定位 `request.json`、`prepared-request.json`、预期 Manifest、`merged.pdf` 和 `merged.oracle-result.json`。旧版信息来自 Issue、PR 和源码，实测使用原有 3.5.0 ultra-lite。[历史研究](historical-defect-study.md)

## 3:20–4:10　展示人工错序对照

用本轮单测产生的真实 JSON 展示，预期和实际 PDF 页数均为 3，身份和正文检查通过，顺序检查失败。该对照由本地生成器构造，用来验证 Oracle 的检测能力。

```powershell
$injection = Get-ChildItem -LiteralPath (Join-Path $run.FullName 'tmp-unit') -Filter 'fault-injection-result.json' -File -Recurse
Get-Content -LiteralPath $injection.FullName -Raw -Encoding UTF8
```

## 面试追问

| 问题 | 可依据源码回答 |
| --- | --- |
| 为什么 HTTP 200 后还要检查 PDF？ | `test_merge.py` 还检查媒体类型、文件头，并调用 `validate_pdf` 比较页数、身份、顺序和正文。人工对照证明只比页数会漏检乱序。 |
| 为什么 Manifest 需要独立？ | `test_historical_regression.py` 从预定的 C、A、B 在请求前创建 Manifest。如果从响应反推预期，错误页序也会被学成正确预期。 |
| 怎样区分产品失败与环境问题？ | `client.py` 分开传播 HTTP 响应与通信异常。`report_evidence.py` 用原始响应及诊断分类。HTTP 500 仍是系统实际返回，不能按连接失败归类。 |
| 两项 500 是否同一产品缺陷？ | 当前只能证明空文件和截断输入都收到 JPDFium 合并失败响应，底层根因关联为 UNKNOWN。 |
| Git HEAD 能说明运行了哪些代码吗？ | `run_source.py` 还保存 Git 的工作区与暂存状态，并对执行范围内文件计算 SHA-256。未提交的源码也能对应本轮记录。 |
| 为什么留四项失败？ | 原始业务预期仍有效。运行器保留断言、实际输出和退出码，便于未来确认修复。 |
