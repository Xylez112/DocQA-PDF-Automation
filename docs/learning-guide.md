# DocQA 学习指南

建议边读边打开自己运行的报告。先理解一个合并用例，再看完整运行流程。

## 推荐阅读顺序

| 顺序 | 文件 | 阅读目标 |
| ---: | --- | --- |
| 1 | [项目需求](requirements.md)、[合并测试](../tests/integration/test_merge.py) | 认识输入、操作、独立预期、实际结果与断言 |
| 2 | [生成器](../docqa/generator.py)、[Oracle](../docqa/oracle.py)、[Oracle 单测](../tests/unit/test_oracle.py) | 读懂页面标识、Manifest 和五项检查 |
| 3 | [Client](../docqa/client.py)、[fixture](../tests/integration/conftest.py)、[阶段 09 证据](../tests/integration/phase09_evidence.py) | 看 HTTP、Session、异常分类和证据保存 |
| 4 | [ZIP 检查](../docqa/split_zip.py)、[拆分测试](../tests/integration/test_split.py)、[角度检查](../docqa/rotation.py) | 理解单页输出、ZIP 分组、每页有效角度 |
| 5 | [蜕变测试](../tests/integration/test_metamorphic.py)、[历史回归](../tests/integration/test_historical_regression.py) | 看如何从关系和修复记录设计测试 |
| 6 | [运行器](../run_tests.py)、[证据映射](../docqa/report_evidence.py)、[报告器](../docqa/reporter.py)、[源码溯源](../docqa/run_source.py) | 追踪 JUnit、运行元数据和 HTML |

## 一次回归怎样完成

1. **生成文件**。生成器拿到固定编号和预设正文，用 ReportLab 把两行标记写到合成页面，独占保存 PDF 与同名 Manifest。这样被测服务处理后的每一页都可以用 ID 对应回预期。
2. **写独立预期**。Manifest 是预期页数和有序页列表，内容来自用例，例如合并指定 C、A、B，就在发请求前写入对应 ID 与正文。请求的输出晚于预期产生，测试因此可以发现输出的错误。
3. **发送请求**。Requests 的 `files` 保存同名 `fileInput` 部件，表单参数用 `data`，URL 查询参数用 `params`。Client 复用 Session，`ExitStack` 会关闭每次已打开的输入文件。HTTP 4xx/5xx 来自服务响应，连接失败和超时属于通信异常。统一入口对证据确认的通信异常报告 2。
4. **比较业务结果**。pypdf 严格读取页树和页精确文本。Oracle 检查可读性、页数、身份、顺序、正文。身份统计能发现数量不变的重复与缺失组合，正文按唯一 ID 做整行比较。旋转检查另外读取页树中有效的 `/Rotate`。
5. **处理拆分和组合**。ZIP 检查器先检查成员、名称、压缩方式及大小，再有界读成员，不直接解压到文件路径。拆分测试用实际成员与预期分组做一对一匹配。蜕变测试先在独立条件下定义拆分重建等关系，再检查每个中间件和最终文件。
6. **挑选历史回归**。先从上游 Issue、PR 与当前实现确认触发条件，再用最小合成样本做独立预期。HIST-002 用 CRLF 序列控制页序，测试当前服务。人工错序对照验证检测器本身。
7. **收集并展示**。Pytest fixture 在同一轮内提供共用 Client 和隔离的证据目录。参数化为不同输入建立独立用例 ID。运行器分别执行单元与集成，报告器从 JUnit 逐条读取结果并校验统计完整性，关联本轮证据，再写出 JSON、HTML 和概要。四个退出码及判定条件见 [报告设计](report-design.md)。

## 怎样读证据

| 要核对的事实 | 先看哪些文件 |
| --- | --- |
| 本次实际执行范围与使用源码 | `run-metadata.json` 的 `commands`、`git_sha` 和 `source` |
| Pytest 执行及最终口径 | `pytest-unit.xml`、`pytest-integration.xml` 与 `summary.json` |
| 请求前定了什么预期 | `expected-*.manifest.json` 或 `expected-error.json` |
| 服务收到了什么、返回了什么 | `request.json`、HIST 的 `prepared-request.json` 与原始请求体，以及 `response.json` 和输出文件 |
| 判定为什么通过或失败 | `*.oracle-result.json`、角度、全局分组或 `negative-result.json` |
| 证据在什么位置 | `evidence-index.json` 与 HTML 用例行的相对链接，警告需要单独核对 |

## 练习

1. **初级**。在项目根目录跑一次 [单测命令](../README.md#3-执行回归)。在输出中找出一个测试名称带参数的场景，写出它验证的数据与断言。
2. **进阶**。在现有运行的本地 `runs/` 目录中选 `HIST-002`，按 Manifest、请求、实际 PDF、Oracle 的顺序解释 CRLF 回归。比较预期和实际的页面 ID，再看每页的正文检查。
3. **动手对照**。下面的命令只在系统临时目录写文件。交换实际 PDF 的两个页，观察哪项失败。把第二次生成的内容改成和预期相同时，用不同的临时输出名再验证。

```powershell
@'
from pathlib import Path
from tempfile import TemporaryDirectory
from docqa.generator import generate_pdf
from docqa.oracle import validate_pdf

with TemporaryDirectory(prefix="docqa-study-") as folder:
    root = Path(folder)
    _, manifest = generate_pdf(root / "expected.pdf", "EXPECTED", [("A", "one"), ("B", "two")])
    actual, _ = generate_pdf(root / "actual.pdf", "ACTUAL", [("B", "two"), ("A", "one")])
    print(validate_pdf(actual, manifest)["checks"])
'@ | .\.venv\Scripts\python.exe -X utf8 -
```

## 自测

- 三页 PDF 的实际页数等于预期，但 B 缺失并出现两次 A，哪项检查会区分？答：页数可通过，页面身份会报告缺失和重复。
- 合并已知返回 200，但页序为 A、B、C，独立预期为 C、A、B，怎样定位？答：保留输入与预期，读取实际页 ID、请求顺序及 Oracle 的 `page_order`。
- 为什么退出码为 1 的报告仍有用？答：用例完整执行并保留了失败事实，可以从报告追到请求和响应。
- 工作区显示 DIRTY 时，如何验证两次运行的代码相同？答：比较执行文件 SHA-256 清单。Git HEAD 用来说明基线。
