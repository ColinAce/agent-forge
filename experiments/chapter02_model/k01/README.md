# K01：模型交互与结构化输出实验

学习资料统一保存在 Obsidian：[K01 完整知识与练习](<C:/Users/A05/Nutstore/1/我的坚果云/Obsidian Vault/AI应用学习/AI全流程学习/K01-模型交互与结构化输出.md>)。项目只保留Notebook、共享代码、测试和运行说明，不另存完整理论正文。

执行位置：本地。默认离线使用 HTTP Mock，不读取 `.env`、不访问模型网络、不产生 API 费用；`--live` 才明确启用真实服务。离线模拟只能证明客户端链路，不能证明真实模型能力或质量。已有两个模型 Notebook 不修改。

## 1. 运行环境

在 **agent-forge 仓库根目录**打开终端，选择已有 `langchain1.2` 解释器：

```powershell
conda activate langchain1.2
python -m experiments.chapter02_model.k01 --help
python -m jupyter lab
```

如果 PowerShell 未激活正确环境，当前电脑可直接执行：

```powershell
& "$env:USERPROFILE\.conda\envs\langchain1.2\python.exe" -m experiments.chapter02_model.k01 basic
```

Python 3.10+；依赖使用已有 `openai`、`pydantic` v2、`python-dotenv`、`httpx`，LangChain 对照额外用 `langchain-openai`。本次实际离线验证环境：openai 2.26.0、pydantic 2.14.4、python-dotenv 1.2.1、httpx 0.28.1、langchain-openai 1.1.11、langchain-core 1.8.4；它与根 requirements 的部分版本不同。本次不安装/升级依赖，其他环境需自行核实，不能将根文件当已验证锁文件。

不要直接双击 `basic.py` 等相对导入模块；使用 `python -m ...`。PyCharm Run Configuration 可选择模块 `experiments.chapter02_model.k01`，工作目录为仓库根，参数为下面的课程命令。

## 2. 以 Jupyter 为主，按课次逐格学习

打开本目录的 `00_environment.ipynb` 开始；每本可独立启动新内核，先初始化再从上往下运行。单元格按“目标/解释 → 详细注释代码 → 观察/断言 → 自己动手”组织，直接展示关键流程，而不是只调用一个大封装函数。

| Notebook | 本课操作 |
| --- | --- |
| [00_environment](00_environment.ipynb) | 选择内核、检查依赖、区分离线/真实与执行位置 |
| [01_request_response](01_request_response.ipynb) | 构造请求、读取真实SDK对象、检查状态/用量 |
| [02_messages_context](02_messages_context.ipynb) | 亲手组历史，比较每次发送的消息 |
| [03_streaming](03_streaming.ipynb) | 逐事件读取delta/finish/usage，测客户端TTFT |
| [04_schema_validation](04_schema_validation.ipynb) | JSON、Schema、业务规则三层校验与失败样例 |
| [05_structured_methods](05_structured_methods.ipynb) | 五种路径的实际请求差异与框架封装 |
| [06_tool_roundtrip](06_tool_roundtrip.ipynb) | 工具定义、提议、程序执行、ID回传、最终回答 |
| [07_errors_retry](07_errors_retry.ipynb) | 分类失败、拒绝/截断、有界退避与重试 |
| [08_async_concurrency](08_async_concurrency.ipynb) | Jupyter顶层await、显式信号量、按输入关联结果 |
| [09_comparison_evaluation](09_comparison_evaluation.ipynb) | 同题比较结构成功与语义质量 |
| [10_live_configuration_responses](10_live_configuration_responses.ipynb) | 显式真实调用开关（默认关闭）、Responses边界、平台提醒 |

修改练习后可保存在自己的Notebook中；`build_notebooks.py`是课程维护源，默认拒绝覆盖已有Notebook，只有确认保留练习后才显式 `--overwrite`。共享 `.py` 文件保留作源码对照与测试支撑，既有CLI只是可选复习入口。

### 可选：终端命令复习同一能力

```powershell
python -m experiments.chapter02_model.k01 basic
python -m experiments.chapter02_model.k01 messages
python -m experiments.chapter02_model.k01 stream
python -m experiments.chapter02_model.k01 structured --mode prompt
python -m experiments.chapter02_model.k01 structured --mode json
python -m experiments.chapter02_model.k01 structured --mode schema
python -m experiments.chapter02_model.k01 structured --mode tool
python -m experiments.chapter02_model.k01 structured --mode langchain
python -m experiments.chapter02_model.k01 tools
python -m experiments.chapter02_model.k01 errors
python -m experiments.chapter02_model.k01 async
python -m experiments.chapter02_model.k01 compare --all-modes
python -m experiments.chapter02_model.k01 responses
```

| 命令 | 观察点 |
| --- | --- |
| basic | 请求字段、角色、完整文本、finish_reason、usage 与耗时 |
| messages | 三次请求分别携带多少消息；模拟不根据内容推理，不证明记忆质量 |
| stream | 角色/空片段、文本、结束与 usage-only 事件；客户端 TTFT |
| structured | 五种方式的结构化结果，共用 Schema 和业务校验 |
| tools | 模型提出调用，程序校验/执行只读词条，将真实结果按 call ID 回传，再生成答案 |
| errors | 认证、参数、限流、5xx、超时、拒绝、截断；JSON/Schema/业务错误和有界重试 |
| async | 三条输入、并发上限2、每条关联结果；不用于真实吞吐结论 |
| compare | 固定3条样本：默认模拟输出不变，会显示“结构合法但语义错” |
| responses | 不同端点与输入/输出形状；真实 Provider 未必支持 |

每次先预测程序会打印什么，再看源代码中实际请求与判定分支。想观察完整模拟请求可在 `OfflineAPI.requests` 下断点；它不保存认证头。真实调用不要无差别导出原始请求/响应和凭证。

## 3. 自己选择真实端点后再运行

真实调用读取项目根 `.env`，不覆盖已有配置。现有变量继续复用：

- DeepSeek 路径：`DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`；使用 OpenAI SDK 的兼容 Chat 接口，不代表所有结构化能力都受支持。
- OpenAI/明确兼容端点路径：`OPENAI_API_KEY`、`OPENAI_BASE_URL` 或原有 `OPENAI_API_BASE`。
- 模型 ID 必须通过 `--model` 指定，或在本地设置 `K01_DEEPSEEK_MODEL` / `K01_OPENAI_MODEL`。不要根据旧 Notebook 的名称猜当前可用模型。

PowerShell 示范（先把占位字符串换成服务实际支持的模型 ID）：

```powershell
$k01Model = "替换为你所用端点支持的模型ID"
python -m experiments.chapter02_model.k01 basic --live --provider deepseek --model $k01Model
python -m experiments.chapter02_model.k01 messages --live --provider deepseek --model $k01Model
python -m experiments.chapter02_model.k01 stream --live --provider deepseek --model $k01Model
python -m experiments.chapter02_model.k01 structured --mode json --live --provider deepseek --model $k01Model
```

确认端点支持后，再分别运行 schema/tool/langchain。需要 `max_completion_tokens` 的 Chat 模型，显式加 `--token-field max_completion_tokens`；不支持 `include_usage` 时给 stream 加 `--no-stream-usage`；需要采样参数时 basic 使用 `--temperature`。示例不会自动切模型、删参数或回退，错误类型会打印并退出非零。

`responses --live` 仅用于明确支持该端点的服务，不能因为 Chat 兼容就启用。`errors` 禁止 `--live`。`messages`/`tools`/`async` 会分别产生3/2/3次模型请求；`compare --all-modes --live` 会按5模式×3样本尝试最多15次业务调用（本示例 SDK 自动重试关闭），先控制预算。

此轮没有发送真实模型请求，模型质量、原生 strict Schema/工具/Responses 的真实能力与云端部署都待用户验证。

## 4. 代码导航

| 文件 | 职责 |
| --- | --- |
| `__main__.py` | 课程 CLI、显式 live 开关、参数、分类错误与退出码 |
| `config.py` | 用文件位置定位仓库根、仅 live 装载配置、模型/超时/预算 |
| `client.py` | 同步/异步客户端、关闭内部自动重试、安全元数据 |
| `offline.py` | HTTP Mock、模拟文本/结构/流/错误；非真实模型 |
| `basic.py` | 原生消息、多轮、Responses |
| `streaming.py` | delta、usage、TTFT 和完整结束判断 |
| `schemas.py` | Pydantic Schema、JSON/结构/业务分层、拒绝与未完成 |
| `structured.py` | 五种结构化路径，区分请求方式，不静默降级 |
| `tools.py` | 一个只读白名单工具的完整两次交互 |
| `errors.py` | 分类失败、只对适用请求做有界重试 |
| `async_calls.py` | Semaphore 有界异步请求和局部错误 |
| `compare.py` / `samples.json` | 固定教学样本与结构/语义分开比较 |
| `test_k01.py` | 不联网的边界与协议测试 |

## 5. 离线验证与自己的练习

```powershell
python -m unittest experiments.chapter02_model.k01.test_k01 -v
```

也可以 `python -m pytest experiments/chapter02_model/k01/test_k01.py -q`。测试包括拒绝/截断、无完整流结束、未知工具/非法参数、调用 ID 关联、schema/业务矛盾、暂时错误重试、不可重试错误与尝试上限；不会读取真实密钥。

2026-12-10 已在上列环境通过18项离线测试及13组 CLI 场景（包含五种结构化路径）；另验证了 `errors --live` 会在调用前拒绝。已有 Notebook、根 `.env` 和 `requirements.txt` 本轮不改动；真实模型质量、Provider 能力、云端调试台均未据此宣称通过。

新增11本Notebook已分别以独立内核、课程目录作为工作目录，完整执行默认离线单元格，无未捕获异常；第10课真实开关保持False。执行输出未写回，打开时仍为干净练习。Notebook内注释与共享模块注释已补充，原有两个模型Notebook保持原字节。

练习：修改用户输入、添加一种合法 intent/约束，并相应调整业务规则和样本；增加失败样例；用断点观察五种方式发送的字段；自己解释 offline 模式为什么有2条语义错误。最后在选定真实端点记录经过脱敏的结果、能力限制、耗时与用量，不将本次代码生成标为“已学完”。

**平台建设提醒：**理解原理且首次真实基线通过后，即可安排云端最小模型调试台。功能说明草稿已归入[Obsidian学习资料第15节](<C:/Users/A05/Nutstore/1/我的坚果云/Obsidian Vault/AI应用学习/AI全流程学习/K01-模型交互与结构化输出.md>)，后续平台原理页面发布时再集成内容。本次不搭建/部署服务。
