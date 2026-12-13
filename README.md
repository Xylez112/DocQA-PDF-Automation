# DocQA · PDF 接口质量回归

DocQA 是面向 Stirling PDF 的独立黑盒自动化测试工程。它生成合成 PDF，经 HTTP 调用被测服务，再用请求前定义的独立预期检查实际输出。即使接口返回 HTTP 200，输出也可能丢页、重复、乱序或缺少正文。DocQA 会把这些问题和相应证据记录到报告中。PDF 编辑由 Stirling PDF 提供。

## 主要能力

- 用 ReportLab 生成带唯一页面 ID 和预设正文的合成 A4 PDF，生成或手写独立的 Manifest。
- 用 API Client 发送 multipart 请求，用 Quality Oracle 校验可解析性、页数、页身份、顺序和正文。
- 有界读取拆分 ZIP，并核对各输出片段及全局完整性。旋转另用 pypdf 验证每页有效角度。
- 覆盖合并、拆分、旋转、重排、异常输入、蜕变关系和已核实的历史缺陷回归。
- 统一执行 Pytest。保留 JUnit XML、请求、响应、预期及校验结果，生成可离线打开的 HTML。用执行范围状态和文件 SHA-256 追溯测试对象。

## 调用链

```mermaid
flowchart LR
    Cases["Pytest 用例规格"] --> Generate["ReportLab 生成输入 PDF"]
    Cases --> Expected["请求前定义独立 Manifest"]
    Generate --> Client["Requests Client 发送 multipart"]
    Client --> Service["本机 Stirling PDF"]
    Service --> Actual["实际 PDF、ZIP 或错误响应"]
    Actual --> Read["pypdf 解析 PDF 或读取 ZIP 片段"]
    Expected --> Oracle["Quality Oracle 与角度检查"]
    Read --> Oracle
    Actual --> Errors["异常响应或探索观察判定"]
    Oracle --> Records["JUnit XML 与本轮证据"]
    Errors --> Records
    Records --> Report["运行器汇总 JSON 与离线 HTML"]
```

## 环境与快速开始

实测使用 Windows 11、PowerShell、Python 3.14.4 和 Docker Desktop。依赖 Pytest、Requests、ReportLab、pypdf 和 urllib3，固定版本见 [requirements.txt](requirements.txt)。运行记录采用 JUnit XML，报告使用静态 HTML、CSS 和 JavaScript。

### 1. 下载项目并安装 Python 依赖

先安装 Git、Python 3.14.4（含 Windows 启动器 `py`）和 Docker Desktop，再在 PowerShell 中进入准备存放项目的目录执行。

```powershell
git clone -b master https://github.com/Xylez112/pdf-.git
cd pdf-
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

### 2. 启动或检查 Stirling PDF

启动 Docker Desktop 并等待 Linux Engine 就绪。项目的 [compose.yaml](compose.yaml) 固定使用 `ghcr.io/stirling-tools/stirling-pdf:3.5.0-ultra-lite`，容器名为 `docqa-stirling`，仅绑定本机 `127.0.0.1:8080`。

**新环境**在容器名可用、8080 未被占用时，从项目根目录运行以下命令。第一条检查 Compose 配置，第二条会按配置创建并启动容器，缺少镜像时 Docker 会拉取固定镜像。本项目的交付验证对创建流程执行了 Compose dry-run，实际回归复用原有容器。[Docker Compose dry-run](https://docs.docker.com/reference/cli/docker/compose/#use-dry-run-mode-to-test-your-command)

```powershell
docker compose config --quiet
docker compose up -d
```

**已有本项目容器**且处于停止状态时，启动原容器。

```powershell
docker start docqa-stirling
```

检查本机 OpenAPI。返回 `200` 后执行集成回归。

```powershell
curl.exe -s -o NUL -w "%{http_code}" http://localhost:8080/v1/api-docs
```

### 3. 执行回归

```powershell
.\.venv\Scripts\python.exe run_tests.py
```

运行器会打印 HTML 报告路径。双击该 `report.html` 即可查看。每轮的 `summary.json`、`run-metadata.json`、JUnit 和证据索引位于 `runs/phase10-…/`。报告引用同时间戳的阶段 06、07、08、09、11 证据目录。归档时保留这些目录的相对位置。

也可以只执行离线单测，或按功能独立执行。后六条需要本机服务。

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit -v
.\.venv\Scripts\python.exe -m pytest tests/integration/test_merge.py -v
.\.venv\Scripts\python.exe -m pytest tests/integration/test_split.py -v
.\.venv\Scripts\python.exe -m pytest tests/integration/test_metamorphic.py -v
.\.venv\Scripts\python.exe -m pytest tests/integration/test_rotate.py -v
.\.venv\Scripts\python.exe -m pytest tests/integration/test_reorder.py -v
.\.venv\Scripts\python.exe -m pytest tests/integration/test_historical_regression.py -v
```

## 实测结果

| 统计范围 | 结果 |
| --- | --- |
| 单元测试 | 199/199 通过 |
| 正式集成回归 | 32/36 通过，4 项已知失败 |
| 正式回归 | **231/235 通过，98.30%** |
| 探索观察 | `NEG-008` 单列为 `OBSERVED`，Pytest 原始集成为 33 通过、4 失败 |

综合通过率包含 DocQA 自身单测。执行结果和证据审计分别核对。四项已知失败是缺文件字段时诊断偏离（`NEG-002`）、空和截断 PDF 返回 500（`NEG-003`、`NEG-004`）、省略必填角度却旋转 90°（`NEG-006`）。固定版本完整执行后返回 `1`，报告仍会生成。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 全部回归通过 |
| 1 | 存在真实测试失败 |
| 2 | 环境或执行异常 |
| 3 | 报告或运行元数据生成失败 |

![阶段 12 真实报告的正式回归、失败及探索统计](docs/assets/report-overview.png)

## 历史研究示例

上游 1.5.0 的合并顺序报告与只按 LF 拆分文件名的旧实现相符，CRLF 会影响原始文件名匹配。修复进入 v1.6.0。本机 3.5.0 ultra-lite 的 `HIST-001` 至 `HIST-003` 分别验证 LF、CRLF 及显式顺序优先级，三项均通过。旧版行为来自上游资料与源码推导。另用本地生成的错序 PDF 验证了 Oracle 对同页数、同内容输出的顺序检测能力。[历史研究](docs/historical-defect-study.md) · [上游 Issue #4810](https://github.com/Stirling-Tools/Stirling-PDF/issues/4810) · [修复 PR #4813](https://github.com/Stirling-Tools/Stirling-PDF/pull/4813)

![NEG-006 的独立预期与实际旋转角度](docs/assets/report-failure-detail.png)

![本机 3.5.0 的三个历史回归用例](docs/assets/report-historical-regression.png)

## 项目结构

```text
docqa/                生成器、Oracle、Client、ZIP 与角度检查、报告与执行文件溯源
tests/unit/           离线模块单测和人工故障注入
tests/integration/    真实接口回归、公共 fixture 和证据保存
docs/                 需求、契约、设计、用例、历史研究与交付资料
docs/assets/          三张经过检查的报告截图
run_tests.py          统一入口
compose.yaml          本机固定版本服务
requirements.txt      Python 依赖
```

## 文档索引

| 阅读目的 | 文档 |
| --- | --- |
| 确定范围及需求追溯 | [项目需求](docs/requirements.md) · [追溯矩阵](docs/traceability-matrix.md) |
| 核对接口和模块设计 | [API 契约快照与后续索引](docs/api-contract.md) · [Client](docs/api-client-design.md) · [Oracle](docs/oracle-design.md) · [报告与溯源](docs/report-design.md) |
| 查看用例 | [合并](docs/merge-test-cases.md) · [拆分](docs/split-test-cases.md) · [旋转](docs/rotate-test-cases.md) · [重排](docs/reorder-test-cases.md) · [蜕变](docs/metamorphic-test-cases.md) · [异常输入](docs/negative-test-cases.md) · [历史缺陷](docs/historical-defect-study.md) |
| 查看交付结果或开始学习 | [最终测试报告](docs/final-test-report.md) · [项目进度](docs/progress.md) · [演示指南](docs/demo-guide.md) · [学习指南](docs/learning-guide.md) |

各阶段文档中的 `runs/` 链接指向开发工作区的本地证据。克隆后可重新运行生成自己的报告和证据，公开展示材料为本页三张截图。

## 已知限制

当前输入集中于小型合成 PDF 及预设 ASCII 标识和正文。测试范围为四项核心操作及其组合，角度检查读取 PDF 页树旋转元数据。像素级视觉质量、复杂或任意 PDF 类型、Stirling PDF 全部接口和生产压测均超出本轮覆盖范围。历史 1.5.0 未实测，四项已知断言仍为失败。代码覆盖率未测量。
