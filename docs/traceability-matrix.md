# 需求追溯矩阵

依据 [项目原始需求](requirements.md) 编号。状态描述已有测试对指定范围的覆盖。已覆盖表示可追到具体执行和断言。部分覆盖表示只验证了明确的子集。未覆盖表示本轮没有相应执行证据。用例自身是否通过见实测列。代码覆盖率未测量，也未估算产品全接口覆盖率。

| 编号 | 需求 | 实现与测试 | 覆盖及阶段 12 实测 | 证据与限制 |
| --- | --- | --- | --- | --- |
| R01 | 自动生成输入 PDF | `docqa/generator.py`，`tests/unit/test_generator.py` | 已覆盖，24 项通过 | 文件独占创建及输入校验只覆盖当前合成 A4 文档 |
| R02 | 请求前定义独立 Manifest | `generator.py`、各集成用例，`test_oracle.py` 的 Manifest 校验 | 已覆盖，合并、拆分、旋转、重排及组合的正向判定均使用请求前预期 | `expected-*.manifest.json`、拆分分组记录及 HIST 的 `request.json` |
| R03 | PDF 可解析性 | `docqa/oracle.py`，`test_oracle.py`、`test_oracle_smoke.py` | 已覆盖，Oracle 与对照共 26 项通过 | 正向结果使用 `file_validity`。严格解析与文本提取限于所用 pypdf 和合成文档 |
| R04 | 精确页数 | `docqa/oracle.py`，`test_oracle.py`、`test_split.py` | 已覆盖，单文件检查与 SPLIT 全局页数检查有实测 | `page_count`、`global-check.json` |
| R05 | 页面身份、漏页与重复 | `docqa/oracle.py`，`test_oracle.py`、`test_split.py` | 已覆盖，检查唯一 ID、缺页、多页、重复及未知 ID | `page_identity`、缺失和重复 ID 清单 |
| R06 | 页面顺序 | `docqa/oracle.py`，`test_oracle.py`、`test_historical_oracle.py`、HIST | 已覆盖，人工错序只触发 `page_order=FAIL`，三个真实 HIST 通过 | 独立预期 C、A、B 与实际页序分别记录 |
| R07 | 预设正文 | `docqa/oracle.py`，`test_oracle.py`、所有正常接口用例 | 已覆盖，按唯一页面 ID 核对整行预设文本 | `content` 检查 ASCII 预设正文；图片、字体等视觉属性未检查 |
| R08 | 每页有效旋转角度 | `docqa/rotation.py`，`test_rotation.py`、ROT-001 至 ROT-005 | 已覆盖，检查器 11 项、旋转 5 项均通过 | 检查相对角度、继承与叠加后的有效值。NEG-006 记录了 3 页各 90° |
| R09 | PDF 合并 | `docqa/client.py`、`test_merge.py`，MERGE-001 至 MERGE-006 | 已覆盖，6 项通过 | 串联 HTTP、媒体类型、PDF 文件头和 Oracle 五项 |
| R10 | PDF 拆分及片段完整性 | `docqa/split_zip.py`、`test_split.py`，SPLIT-001 至 SPLIT-006 | 已覆盖，ZIP 离线 18 项、拆分 6 项通过 | ZIP 安全读取、分组一对一匹配、各片段 Oracle 及全局完整性 |
| R11 | 页面重排 | `test_reorder.py`，REORDER-001 至 REORDER-005 | 已覆盖，5 项通过 | 检查保留／移除页及顺序。越界行为 NEG-008 另作观察 |
| R12 | 蜕变关系 | `test_metamorphic.py`，MR-001 至 MR-004 | 已覆盖，4 项通过 | 拆分后重建、合并结合关系、分组调换；检查中间结果和最终 PDF |
| R13 | 异常输入及可诊断拒绝 | `docqa/client.py`、`test_negative.py`，NEG-001 至 NEG-007 | 部分覆盖，指定 7 项中 3 项通过、4 项失败 | 检查 HTTP 400、JSON 媒体类型与诊断组。其他异常及服务内部根因超出本轮 |
| R14 | 保存可复查证据 | 集成测试、`run_tests.py`、`docqa/report_evidence.py` | 已覆盖，每轮索引 519 份用例证据 | 请求、响应、预期、实际和判定；缺件或损坏警告需复核 |
| R15 | 统一运行及追溯版本 | `run_tests.py`、`run_source.py`，`test_runner.py`、`test_run_source.py` | 已覆盖，整库两轮均按基线退出 1 | `run-metadata.json` 保留 Git HEAD、工作区状态与执行文件哈希 |
| R16 | 离线可视化报告 | `reporter.py`、`report_template.html`、`test_reporter.py` | 已覆盖，离线核对每轮 525 个文件链接、状态筛选及移动后链接 | HTML 的 PASS 表示执行结果。证据完整性独立核对 |
| R17 | 历史缺陷回归 | `test_historical_regression.py`，HIST-001 至 HIST-003 | 已覆盖 3.5.0 上选定的 3 种请求，三项通过 | 关联 Issue #4810、PR #4813、本机预期和实际文件。旧版结论来自源码及上游记录 |
| R18 | 全 PDF 类型、全 API、视觉质量、生产压力 | 原需求范围与非目标 | 未覆盖 | 本轮聚焦小型合成文档及四项核心操作。未测行覆盖率和分支覆盖率 |

指定模块在 `tests/unit/` 或 `tests/integration/` 下。运行路径与结果见 [最终测试报告](final-test-report.md)。首次克隆可用 [README](../README.md) 的命令生成完整本地证据。
