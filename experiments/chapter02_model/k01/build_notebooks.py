"""维护课程源：生成逐步讲解的 Notebook；不执行模型请求。

在仓库根运行 python -m experiments.chapter02_model.k01.build_notebooks。
已存在的 Notebook 默认不覆盖，避免清除学习者自己的练习；确认重建才加 --overwrite。
"""

from pathlib import Path
import argparse
import textwrap

import nbformat


HERE = Path(__file__).resolve().parent


def md(text):
    # 标题常直接跟在三引号后，首行无缩进而后续行有源码缩进。
    # 分开dedent，避免Markdown把后续教学文字误渲染成四空格代码块。
    lines = text.splitlines()
    if lines and lines[0].strip() and lines[0] == lines[0].lstrip():
        cleaned = lines[0] + "\n" + textwrap.dedent("\n".join(lines[1:]))
    else:
        cleaned = textwrap.dedent(text)
    return nbformat.v4.new_markdown_cell(cleaned.strip())


def code(text):
    return nbformat.v4.new_code_cell(textwrap.dedent(text).strip())


def setup():
    return [md('''## 0. 初始化本课环境

    **这一格做什么**　找到本地课程代码，建立本课各示例共用的离线配置。重启内核后先运行这一格。

    **代码怎么走**　`Path.cwd()` 读取内核的工作目录，`candidates` 从当前目录向上查找标志文件。找到仓库根目录后加入 `sys.path`，让 Python 能导入 `experiments`。最后用 `Settings()` 保存模拟模型名、占位配置和输出预算，调用模型的代码在后面的单元格。

    **对应知识**　Obsidian 第 1.1、2 节。Jupyter 内核、工作目录、模块搜索路径和 SDK 配置。

    **观察与掌握**　核对打印的解释器与所选内核一致，并看到离线模式。能说明为什么解释器选对了，工作目录不对时仍可能导入失败。
    '''), code('''
        # Notebook 的启动目录可能是仓库根，也可能是本课程目录。
        # 沿父目录寻找仓库标识，不写死 C:/F: 路径，不依赖全局 chdir。
        from pathlib import Path
        import sys
        import json

        candidates = [Path.cwd().resolve(), *Path.cwd().resolve().parents]
        ROOT = next((p for p in candidates
                     if (p / "experiments/chapter02_model/k01/config.py").is_file()), None)
        if ROOT is None:
            raise RuntimeError("请从 agent-forge 仓库内打开 Notebook")
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))

        # 只导入定义，不发送网络请求。Settings() 默认是完全离线配置。
        from experiments.chapter02_model.k01.config import Settings, budget
        from experiments.chapter02_model.k01.client import client
        cfg = Settings()
        print("解释器：", sys.executable)
        print("本课模式：离线 HTTP 模拟；不读取真实 .env，不验证模型智能")
    ''')]


def title(number, name, goal, prerequisite):
    return md(f'''# K01 · {number} {name}

    **目标：**{goal}

    **前置：**{prerequisite}。每本先执行初始化单元格，再依次往下运行；可独立重启内核运行。

    **学习方法：**先预测 → 运行 → 观察 → 改一个变量 → 解释差异。默认全部离线；模拟数据不能作为真实质量或性能结论。

    完整理论放在 Obsidian 的 `AI全流程学习/K01-模型交互与结构化输出.md`；本 Notebook 的 Markdown 只承担就地引导。
    ''')


def exercise(text, knowledge, expected):
    return [md(f'''## 自己动手与自测

    **这一格做什么**　{text}

    **代码怎么走**　下方是练习区。先写下预测，再复制要验证的几行代码，只改题目指定的变量，最后记录实际输出和原因。

    **对应知识**　{knowledge}

    **观察与掌握**　{expected}
    '''), code('''
        # 1. 写下你预期发生的变化。
        # 2. 添加或复制要运行的代码，只改一个条件。
        # 3. 记录实际结果，并解释它和预期是否一致。
    ''')]


def lessons():
    result = {}
    cells = [title('00', '环境与学习方式', '选对内核，理解离线/真实调用边界和课程顺序', '无'), *setup(),
        md('''## 1. 检查当前内核的依赖
        **这一格做什么**　确认后续课程所需的包安装在哪个 Python 环境。

        **代码怎么走**　`version(name)` 读取当前环境里的包版本。循环逐一检查，单个包缺失时捕获 `PackageNotFoundError`，继续检查其他包。最后打印 `cfg` 的模式和模型名。

        **对应知识**　Obsidian 第 1.1、2 节。内核、包的安装位置、SDK 和 HTTP 客户端。

        **观察与掌握**　看到 `False` 和 `offline-model`。能根据解释器路径与版本判断导入失败时该检查哪个环境。
        '''), code('''
        # 查的是正在运行这个 Notebook 的 Python 环境中的包版本。
        from importlib.metadata import version, PackageNotFoundError
        for name in ["openai", "pydantic", "httpx", "python-dotenv", "langchain-openai"]:
            try:
                print(name, version(name))
            except PackageNotFoundError:
                print(name, "未安装：先检查当前内核")
        # 模拟地址不可用于真实请求；不会输出任何真实凭证。
        print("是否真实模式：", cfg.live)
        print("模拟模型：", cfg.model)
        '''), md('''## 2. 为什么使用 HTTP Mock

        `client(cfg)` 内部仍使用 OpenAI SDK，HTTP 层由 `OfflineAPI` 返回固定 JSON/SSE。
        因此能观察 SDK 的请求字段、响应对象、工具协议和错误，但不能证明模型会正确回答。
        先研究这一层；真实调用只在第10课显式配置，默认开关关闭。

        课程顺序：00环境 → 01调用 → 02多轮 → 03流 → 04校验 → 05结构化对照 → 06工具闭环 → 07失败 → 08异步 → 09评测 → 10真实配置/接口边界。
        '''), *exercise('解释：Python 内核、代码所在目录、HTTP 服务和模型分别在哪里？为什么离线输出准确不能说明真实模型准确？',
                   'Obsidian 第 1.1、2 节。内核、客户端和模拟服务。', '能分别指认解释器、代码路径、SDK 与 Mock，并说明哪个环节负责给出本课的固定结果。')]
    result['00_environment.ipynb'] = cells

    result['01_request_response.ipynb'] = [
        title('01', '一次原生调用', '从请求字段走到响应对象，不依赖 LangChain', '00'), *setup(),
        md('''## 1. 把问题转成请求参数
        **这一格做什么**　将用户问题、系统要求和输出预算写成请求参数。

        **代码怎么走**　`messages` 顺序保存角色和内容。`request` 加入模型名，再用 `**budget(cfg)` 把预算字典展开到同一级。`json.dumps` 将请求参数打印成易读的 JSON。

        **对应知识**　Obsidian 第 2、3.1、4 节。消息角色、字典展开、输出 token 预算。

        **观察与掌握**　能找出两条消息和 `max_tokens: 512`，解释 512 的单位、作用和请求实际发送的位置。
        '''), code('''
        # 按对话顺序把角色和文本组装成 SDK 接受的消息列表。
        messages = [
            {"role": "system", "content": "用中文简洁解释技术概念。"},
            {"role": "user", "content": "解释线程和进程的一个区别。"},
        ]
        # budget 返回一个字段。本课将 max_tokens 放在请求对象顶层。
        request = {"model": cfg.model, "messages": messages, **budget(cfg)}
        # 这里只打印自己写的教学数据。不要照搬成打印真实简历/认证头的生产日志。
        print(json.dumps(request, ensure_ascii=False, indent=2))
        '''), md('''## 2. 发送请求并读取响应对象
        **这一格做什么**　把上格的参数交给 SDK，对照 HTTP 请求体和解析后的响应。

        **代码怎么走**　`with client(cfg)` 管理 SDK 客户端。`create(**request)` 展开命名参数并调用接口，Mock 记录实际收到的 body。`perf_counter()` 两次相减得到客户端耗时，随后从固定样例的 `choices[0]` 和 `usage` 查看响应字段。

        **对应知识**　Obsidian 第 2、3.3 节。SDK 序列化、HTTP 请求体、响应类型、状态和用量。

        **观察与掌握**　能分别指出 `request`、`sent_body` 和 `result` 在哪一层，找到本次的 `stop` 和用量。计时来自本地模拟。
        '''), code('''
        import time
        with client(cfg) as (sdk, offline):
            started = time.perf_counter()
            result = sdk.chat.completions.create(**request)
            elapsed_ms = (time.perf_counter() - started) * 1000
            # 只检查 body；OfflineAPI 不记录 Authorization 等请求头。
            sent_body = offline.requests[0]

        print("真实序列化的字段：", list(sent_body))
        print("返回类型：", type(result).__name__)
        print("回答：", result.choices[0].message.content)
        print("结束原因：", result.choices[0].finish_reason)
        print("用量：", result.usage.model_dump())
        print("本地模拟耗时：", round(elapsed_ms, 2), "ms（不代表推理延迟）")
        '''), md('''## 3. 检查完成状态后交付文本
        **这一格做什么**　判断刚才读到的响应是否能作为完整文本使用。

        **代码怎么走**　`checked_message` 检查候选列表、拒绝与结束原因。它也允许进入工具分支的 `tool_calls`，本格再用断言收紧为文本路径，要求 `stop` 且 `content` 有值。

        **对应知识**　Obsidian 第 3.3、10 节。响应完整性、拒绝与截断、文本与工具分支。

        **观察与掌握**　能解释为什么有 `content` 时仍要检查状态，并指出 `tool_calls` 应交给第 06 课的流程。
        '''), code('''
        from experiments.chapter02_model.k01.schemas import checked_message
        message = checked_message(result)  # 校验拒绝和完成状态，不保证语义正确。
        assert result.choices[0].finish_reason == "stop"
        assert message.content is not None
        print("响应完整，但仍需检验内容是否回答了用户问题。")
        '''), *exercise('修改 user 输入，再运行。为什么离线答案没随问题改变？把 max_tokens 改成64，观察 HTTP body。解释为什么不能据此宣称模型变快。',
                   'Obsidian 第 2、3.3、4 节。请求参数、用量和模拟边界。', '能在 HTTP 请求体里验证预算改变，再说明固定响应和模拟耗时的来源。')]

    result['02_messages_context.ipynb'] = [
        title('02', '消息与多轮上下文', '亲手组装历史，观察模型每轮到底收到什么', '01'), *setup(),
        md('''## 1. 把首轮回复加入本地历史
        **这一格做什么**　为追问保留用户刚才提供的 Java 线程池信息及助手回复。

        **代码怎么走**　SDK 先收到 `system` 和第一条 `user`。调用结束后，用 `append` 加入实际的 `assistant` 回复和新的追问，此时更新的是本地列表。

        **对应知识**　Obsidian 第 3.1、3.2 节。角色顺序、显式历史、上下文边界。

        **观察与掌握**　预判历史顺序 `system → user → assistant → user`，能说出首轮请求实际只包含哪两条。
        '''), code('''
        # 第一轮只发送系统要求和用户提供的主题。
        history = [
            {"role": "system", "content": "你是学习助手，信息不足时先澄清。"},
            {"role": "user", "content": "我正在学习 Java 线程池。"},
        ]
        with client(cfg) as (sdk, offline):
            first = sdk.chat.completions.create(model=cfg.model, messages=history, **budget(cfg))
        # assistant 历史应记录实际结果，不伪造“工具已执行成功”等事实。
        history.append({"role": "assistant", "content": first.choices[0].message.content})
        history.append({"role": "user", "content": "刚才我在学什么？"})
        print("本地保存的角色：", [m["role"] for m in history])
        '''), md('''## 2. 对照追问时实际发送的消息
        **这一格做什么**　用相同的追问，检查两种上下文组装方式是否带上 Java 线程池信息。

        **代码怎么走**　`variants` 准备只带系统消息与追问的列表，以及 `list(history)` 复制的完整列表。依次调用 SDK，从 `offline.requests[-1]` 读刚发出的消息，最后核对两个请求的长度。

        **对应知识**　Obsidian 第 3.2 节。历史拼装、上下文裁剪与指代所需的线索。

        **观察与掌握**　两次请求分别有 2 条与 4 条消息。能定位原主题出现在哪次请求，并说明为什么两个 Mock 答案相同。
        '''), code('''
        # 同一个追问构造两份上下文，用实际请求体核对差异。
        variants = {
            "仅最新问题": [history[0], history[-1]],
            "包含历史": list(history),
        }
        with client(cfg) as (sdk, offline):
            for label, messages in variants.items():
                reply = sdk.chat.completions.create(model=cfg.model, messages=messages, **budget(cfg))
                sent = offline.requests[-1]["messages"]
                print(label, "消息数", len(sent), "角色", [m["role"] for m in sent])
                print("模拟回答：", reply.choices[0].message.content)
            assert len(offline.requests[0]["messages"]) == 2
            assert len(offline.requests[1]["messages"]) == 4
        '''), *exercise('添加“不是 Java，是 Python”的修正，画出下一次要发送的消息。若丢掉原文、只保留摘要，可能丢失什么？完整 DST/压缩留到K07/K08。',
                   'Obsidian 第 3.2 节。历史、上下文裁剪和指代。', '能写出下一轮消息序列，并指出回答需要保留哪条修正信息。')]

    result['03_streaming.ipynb'] = [
        title('03', '流式响应', '逐事件观察 delta、finish_reason、usage 与客户端TTFT', '01'), *setup(),
        md('''## 1. 准备流式请求和记录状态

        **这一格做什么**　先把调用参数与收集结果的变量分开，观察每个变量应该在何时改变。

        **代码怎么走**　在 `request` 中开启 `stream=True`，向 SDK 请求可迭代的流。`include_usage=True` 请求在流尾附带用量。下面四个变量从空状态开始，下一格才请求接口。

        **对应知识**　Obsidian 第 3.3、6 节。流式请求、用量选项、增量状态。

        **观察与掌握**　运行后只会打印请求选项。能指出 `pieces` 存片段、`finish` 存生成结束原因、`usage` 存用量、`ttft_ms` 存首段延迟。
        '''), code('''
        import time
        from experiments.chapter02_model.k01.schemas import CompletionRejected

        request = {
            "model": cfg.model,
            "messages": [{"role": "user", "content": "解释流式输出。"}],
            "stream": True,
            "stream_options": {"include_usage": True},
            **budget(cfg),
        }
        pieces = []      # 按顺序存放正文增量，最终拼回一句话。
        finish = None    # 只有收到带 finish_reason 的候选项才更新。
        usage = None     # 服务报告的总用量，本实验在单独的尾事件中收到。
        ttft_ms = None   # 到首个非空文本片段的时间，单位是毫秒。
        print("准备好的选项：", request["stream"], request["stream_options"])
        '''),
        md('''## 2. 逐条读取流事件并更新状态

        **这一格做什么**　观察 SSE 事件到达时正文、完成状态和用量是怎样分开更新的。

        **代码怎么走**　外层 `with` 管理客户端，内层 `with` 管理流资源。第一层循环遍历 SDK 解码后的 `chunk`，先读取事件级 `usage`。第二层循环遍历候选项，处理拒绝、文本增量和结束原因。`started` 在调用前记录，遇到首段非空文本时计算 TTFT。

        | 模拟事件 | 本格会做什么 |
        | --- | --- |
        | 角色为 `assistant`，文本为空 | 不追加文字，首段计时仍为空 |
        | 文本为 `流式` | 记录 TTFT 并追加第一段 |
        | 文本为 `输出。` | 追加第二段，保留 TTFT |
        | `finish_reason="stop"` | 记下完成原因，继续读取余下的事件 |
        | `choices=[]`，附带用量 | 只更新 `usage`，候选项循环不会执行 |

        **对应知识**　Obsidian 第 6 节。SSE、SDK 事件、`delta`、`finish_reason` 与客户端 TTFT。

        **观察与掌握**　运行后应看到五条事件日志。能按表预测每次循环后的状态，说出为何在 `stop` 后还要继续读。这里的 chunk 是传输增量，一个片段可以包含多个 token。
        '''), code('''
        # 每次读流都从空状态开始，便于单独重跑这一格。
        pieces.clear()
        finish = usage = ttft_ms = None

        with client(cfg) as (sdk, offline):
            started = time.perf_counter()  # 从发请求前开始计时。
            with sdk.chat.completions.create(**request) as stream:
                for chunk in stream:
                    print("事件：choices=", len(chunk.choices), "带usage=", chunk.usage is not None)
                    # 用量属于整个事件，必须放在 choices 循环外读取。
                    if chunk.usage is not None:
                        usage = chunk.usage.model_dump()
                    for choice in chunk.choices:
                        if getattr(choice.delta, "refusal", None):
                            raise CompletionRejected("流式响应拒绝")
                        text = choice.delta.content
                        if text:
                            if ttft_ms is None:
                                ttft_ms = (time.perf_counter() - started) * 1000
                            pieces.append(text)
                        if choice.finish_reason is not None:
                            finish = choice.finish_reason
            elapsed_ms = (time.perf_counter() - started) * 1000
        '''),
        md('''## 3. 拼接文本并核对完整性和耗时

        **这一格做什么**　在交付完整答案前验证状态，再对照首段延迟与总耗时。

        **代码怎么走**　先断言 `finish == "stop"`，再用 `"".join(pieces)` 按到达顺序拼接文本。只有看到非空文本才有 TTFT。总耗时从调用前到流读取及关闭结束，还包括尾部事件与客户端处理开销。

        **对应知识**　Obsidian 第 3.3、6 节。文本聚合、完整交付、TTFT 与端到端耗时。

        **观察与掌握**　预期得到 `流式输出。`、`stop` 和 `total_tokens=85`。能分别指出 TTFT 与总耗时在哪两处停止计时。数值来自本地 Mock。
        '''), code('''
        assert finish == "stop", "没有正常完成，不能当作完整答案"
        print("组合文本：", "".join(pieces))
        print("结束/usage：", finish, usage)
        ttft_display = round(ttft_ms, 2) if ttft_ms is not None else None
        print("TTFT/总耗时(ms)：", ttft_display, round(elapsed_ms, 2))
        '''),
        md('''## 4. 演练收到部分文本但没有正常完成

        **这一格做什么**　验证 HTTP 请求成功、客户端已经看到文本时，仍然可能无法交付完整答案。

        **代码怎么走**　Mock 返回角色和第一段文本，随后发出 SSE 的 `[DONE]`，省略 `stop`。SDK 迭代结束后，`collect(stream)` 发现 `finish_reason` 缺失并抛出 `CompletionRejected`。下方捕获该异常，观察系统如何标记未完成。

        **对应知识**　Obsidian 第 3.3、6、10 节。传输结束、生成完成状态、流式异常及重放。

        **观察与掌握**　预期打印 `流式未正常完成：None`。能解释为什么流结束和已有文字这两项证据仍不足以交付，并说出前端已展示文字时重试可能产生什么效果。
        '''), code('''
        from experiments.chapter02_model.k01.offline import OfflineAPI
        from experiments.chapter02_model.k01.streaming import collect
        # 此场景先送出部分正文，再结束流，省略正常完成原因。
        with client(cfg, api=OfflineAPI("stream_interrupted")) as (sdk, _):
            with sdk.chat.completions.create(model=cfg.model, messages=[], stream=True) as stream:
                try:
                    collect(stream)
                except CompletionRejected as exc:
                    print("预期失败：", exc)
                else:
                    raise AssertionError("缺少正常完成状态的流应被拒绝")
        '''), *exercise('在事件循环中找到首个文本和用量尾事件。解释已显示部分文字后，直接重放整次流为什么可能重复显示。',
                   'Obsidian 第 3.3、6 节。事件边界、首段计时和完整交付。', '能逐个预判四个变量的变化，并解释重放流会在哪些条件下重复显示。')]

    result['04_schema_validation.ipynb'] = [
        title('04', 'JSON、Schema与业务规则', '分辨三类校验错误以及校验外的语义错误', '01'), *setup(),
        md('''## 1. 读懂意图对象的数据契约
        **这一格做什么**　先看意图结果有哪些字段和允许值，为下一格校验做准备。

        **代码怎么走**　`inspect.getsource` 展开 `TaskIntent` 的 Python 定义，`model_json_schema()` 得到 JSON Schema。对照枚举、嵌套实体模型、`required` 和 `additionalProperties`。

        **对应知识**　Obsidian 第 7 节。Pydantic、JSON Schema、必填、可空、禁止扩展字段。

        **观察与掌握**　能定位 `clarification_question` 的必填和可空定义，并指出额外字段会在哪一层被拒绝。
        '''), code('''
        from experiments.chapter02_model.k01.schemas import TaskIntent, parse_task, BusinessRuleError
        from experiments.chapter02_model.k01.offline import TASK
        from pydantic import ValidationError
        import inspect
        # 对照 Python 类型定义和转换后的接口契约。
        print(inspect.getsource(TaskIntent))
        print(json.dumps(TaskIntent.model_json_schema(), ensure_ascii=False, indent=2))
        '''), md('''## 2. 依次运行三层校验
        **这一格做什么**　把一份合法的原始 JSON 文本转成经过验证的意图对象。

        **代码怎么走**　先将固定样例转成 `raw`。`json.loads` 得到字典，`model_validate(..., strict=True)` 检查结构和类型，`validate_business` 核对跨字段规则，最后打印经验证的对象。

        **对应知识**　Obsidian 第 7 节。JSON 语法、Schema 校验、业务一致性。

        **观察与掌握**　能说出 `raw`、`obj` 和 `task` 的类型，并举出一个 Schema 通过但业务失败的字段组合。
        '''), code('''
        from experiments.chapter02_model.k01.schemas import validate_business
        raw = json.dumps(TASK, ensure_ascii=False)
        obj = json.loads(raw)                         # 第一层：JSON 语法
        task = TaskIntent.model_validate(obj, strict=True)  # 第二层：Schema/类型
        task = validate_business(task)                # 第三层：业务契约
        print(task.model_dump_json(indent=2))
        '''), md('''## 3. 给失败样例分类
        **这一格做什么**　定位六种错误最先在哪一层被发现。

        **代码怎么走**　`{**TASK, ...}` 复制样例并覆盖指定字段。依次把每条原始文本交给 `parse_task`，由不同 `except` 分支打印失败层。

        **对应知识**　Obsidian 第 7、10 节。语法异常、结构异常、业务异常。

        **观察与掌握**　应看到 1 个语法错误、4 个结构错误和 1 个业务错误。能解释 `unknown` 本身合法，为何与无需澄清搭配时会失败。
        '''), code('''
        # 每个输入单独展示一个主要失败原因，便于定位在哪层抛错。
        cases = {
            "语法不合法": '{"intent":',
            "缺字段": json.dumps({"intent": "knowledge_qa"}),
            "类型不对": json.dumps({**TASK, "needs_clarification": "false"}),
            "枚举越界": json.dumps({**TASK, "intent": "delete_server"}),
            "增加权限字段": json.dumps({**TASK, "permission": "admin"}),
            "业务矛盾": json.dumps({**TASK, "intent": "unknown"}),
        }
        for label, raw in cases.items():
            try:
                parse_task(raw)
            except json.JSONDecodeError:
                print(label, "→ JSON语法错误")
            except ValidationError:
                print(label, "→ Schema/类型错误")
            except BusinessRuleError:
                print(label, "→ 业务错误")
        '''), *exercise('输入“优化简历”，却得到TASK中的knowledge_qa：结构能否通过？为什么仍然错误？再为“需澄清但问题为空”添加一个失败样例。',
                   'Obsidian 第 7、12 节。业务一致性与语义评测。', '加出的澄清反例应得到 `BusinessRuleError`，并能指出格式通过的简历意图样例为什么仍需要语义验收。')]

    result['05_structured_methods.ipynb'] = [
        title('05', '五种结构化路径', '用同一任务查看不同请求方式，避免把框架解析当成生成保证', '04'), *setup(),
        md('''## 1. 比较四种原生请求的选项
        **这一格做什么**　先认出不同输出约束在请求中长什么样。

        **代码怎么走**　`request_options` 按模式返回参数。`prompt` 的约束写在提示词，额外选项为空。`json` 请求 JSON 对象，`schema` 附加严格 Schema，`tool` 声明并指定 `submit_intent`。最后展开打印 schema 模式。

        **对应知识**　Obsidian 第 8、9.1 节。Prompt、JSON mode、JSON Schema、工具参数抽取。

        **观察与掌握**　能从 `response_format`、`tools` 和 `tool_choice` 识别各模式，并指出哪种要去 `arguments` 取结果。
        '''), code('''
        from experiments.chapter02_model.k01.structured import request_options, extract
        for mode in ["prompt", "json", "schema", "tool"]:
            options = request_options(mode)
            # 先比较顶层字段，再展开查看 schema 模式的具体契约。
            print("模式：", mode, "请求选项：", list(options))
        print("原生Schema约束：")
        print(json.dumps(request_options("schema"), ensure_ascii=False, indent=2))
        '''), md('''## 2. 发送四种请求并检查 HTTP 请求体
        **这一格做什么**　核实模式选项真的发到了接口，并确认从哪里读出结果。

        **代码怎么走**　每轮建新的 `OfflineAPI` 保存本轮请求。`extract` 用同一任务与 Schema，合并预算和模式选项。前三种从消息文本解析，工具模式先验工具调用再从 `arguments` 解析。打印请求字段和抽取结果。

        **对应知识**　Obsidian 第 7、8、9.1 节。协议约束、结果字段和本地三层校验。

        **观察与掌握**　四种都能解析固定任务。前三种结束原因为 `stop`，工具路径为 `tool_calls`。能用请求体验证选了哪种方式。
        '''), code('''
        from experiments.chapter02_model.k01.offline import OfflineAPI
        for mode in ["prompt", "json", "schema", "tool"]:
            api = OfflineAPI()
            task, stats = extract(cfg, mode=mode, api=api)
            sent = api.requests[0]  # 这次调用实际发送的请求体。
            print(mode, "→", task.intent, "完成原因", stats["finish_reason"])
            print("response_format:", sent.get("response_format", {}).get("type"),
                  "tools数量:", len(sent.get("tools", [])))
        '''), md('''## 3. 展开 LangChain 的结构化输出封装
        **这一格做什么**　沿着框架封装找到实际选择的 API 模式和校验位置。

        **代码怎么走**　用 `inspect` 展开源码，定位 `with_structured_output` 的 `method="json_schema"` 和 `include_raw=True`。框架给出 `raw`、`parsed` 和 `parsing_error`，课程包装再检查完成状态和业务规则。最后读取实际的 HTTP 请求。

        **对应知识**　Obsidian 第 7、8 节。框架封装、解析结果、原始响应与业务校验。

        **观察与掌握**　应看到 `TaskIntent` 和 `json_schema`。能指出解析失败时应查看的字段，并区分框架解析与端点能力。
        '''), code('''
        import inspect
        from experiments.chapter02_model.k01.structured import langchain_extract
        # 先定位框架内部的 method，再用 Mock 留下实际 API 请求。
        print(inspect.getsource(langchain_extract))
        api = OfflineAPI()
        task, stats = extract(cfg, mode="langchain", api=api)
        print("框架结果类型：", type(task).__name__)
        print("实际输出模式：", api.requests[0]["response_format"]["type"])
        print("三层校验后：", task.model_dump())
        '''), *exercise('用表列出五种路径分别保证什么、依赖什么。为什么JSON mode不等于Schema？为什么with_structured_output不能让不支持该模式的服务变得支持？',
                   'Obsidian 第 7、8、9.1 节。协议约束、框架封装、程序校验。', '能为每种方式标出请求字段、读取结果的位置和依赖的端点能力。')]

    result['06_tool_roundtrip.ipynb'] = [
        title('06', '工具调用完整闭环', '看清模型提议、程序执行、结果回传、最终回答的分工', '04/05'), *setup(),
        md('''## 1. 准备工具说明和参数契约
        **这一格做什么**　定义给模型看的工具说明，并找到程序真正执行的函数。

        **代码怎么走**　`inspect` 展开 `lookup_concept`。`ConceptArgs.model_json_schema()` 把参数形状放进 `tool_defs`，`messages` 存放用户任务。后续才实际发送请求或查词条。

        **对应知识**　Obsidian 第 7、9.2 节。工具元数据、参数 Schema、白名单和执行函数。

        **观察与掌握**　能定位工具名、允许的参数值和查词条的代码，说明发送工具说明时发生了什么。
        '''), code('''
        from experiments.chapter02_model.k01.tools import ConceptArgs, lookup_concept
        from experiments.chapter02_model.k01.schemas import checked_message
        import inspect
        print(inspect.getsource(lookup_concept))
        # SDK 把下面的函数描述与参数 Schema 序列化给模型。
        tool_defs = [{"type": "function", "function": {
            "name": "lookup_concept", "description": "查询固定教学词条，只支持线程或进程",
            "strict": True, "parameters": ConceptArgs.model_json_schema(),
        }}]
        messages = [{"role": "system", "content": "依据工具提供的教学资料回答。"},
                    {"role": "user", "content": "查询词条解释线程。"}]
        '''), md('''## 2. 读取并检查模型提出的调用
        **这一格做什么**　取得模型提出的工具名、参数和关联 ID。

        **代码怎么走**　`tools` 提供契约，`tool_choice` 指定本轮走词条工具。`checked_message` 先检查响应，断言再检查结束原因、调用数、类型和名称。最后打印 `call.id` 和参数字符串。

        **对应知识**　Obsidian 第 3.3、9.2 节。`tool_calls`、工具选择、调用 ID 和序列化参数。

        **观察与掌握**　应看到 `call-concept` 和线程词条 JSON。能指出哪里发出模型请求，以及哪一格才会执行查询。
        '''), code('''
        with client(cfg) as (sdk, _):
            first = sdk.chat.completions.create(
                model=cfg.model, messages=messages, tools=tool_defs,
                tool_choice={"type": "function", "function": {"name": "lookup_concept"}},
                **budget(cfg),
            )
        # 从响应读取工具建议，并检查它符合本格预期的单次调用路径。
        proposal = checked_message(first)
        assert first.choices[0].finish_reason == "tool_calls"
        assert len(proposal.tool_calls or []) == 1
        call = proposal.tool_calls[0]
        assert call.type == "function" and call.function.name == "lookup_concept"
        print("调用ID：", call.id, "模型参数：", call.function.arguments)
        '''), md('''## 3. 执行词条函数并回传结果
        **这一格做什么**　把工具调用建议转成一次受控查询，再用结果生成最终回答。

        **代码怎么走**　`lookup_concept` 校验参数后查固定字典。先将 `assistant` 的调用建议加入历史，再追加 `role="tool"` 的查询结果，`tool_call_id` 填同一个 `call.id`。第二次请求设置 `tool_choice="none"` 并检查最终完成状态。

        **对应知识**　Obsidian 第 9.2 节。执行校验、工具结果消息、调用 ID 关联。

        **观察与掌握**　能在请求历史里找到两个相互关联的 ID，依序复述两次模型请求和中间的一次本地查询。断言用于检查固定课堂样例。
        '''), code('''
        # 到这里才由 Python 校验参数并查询词条。
        actual_result = lookup_concept(call.function.arguments)
        # 回传顺序：assistant的调用提议 → tool的真实结果。
        messages.append(proposal.model_dump(exclude_none=True))
        messages.append({"role": "tool", "tool_call_id": call.id, "content": actual_result})
        with client(cfg) as (sdk, _):
            second = sdk.chat.completions.create(
                model=cfg.model, messages=messages, tools=tool_defs,
                tool_choice="none", **budget(cfg),
            )
        final = checked_message(second)
        assert second.choices[0].finish_reason == "stop" and not final.tool_calls
        print("真实词条结果：", actual_result)
        print("模型最终解释：", final.content)
        '''), *exercise('指出tool_call_id关联的两个位置。对比submit_intent抽取工具为什么不需要实际业务执行；动态工具循环留到K02/K03。',
                   'Obsidian 第 9.1、9.2 节。参数抽取与工具闭环。', '能在 `assistant` 和 `tool` 消息中定位同一 ID，并说明词条查询由哪一行 Python 执行。')]

    result['07_errors_retry.ipynb'] = [
        title('07', '异常、截断与有界重试', '分开处理认证/参数/限流/超时/拒绝，明确不能盲重试的场景', '01/04'), *setup(),
        md('''## 1. 逐类注入模型调用失败
        **这一格做什么**　区分请求阶段的失败与收到响应后的交付失败。

        **代码怎么走**　每轮用新的 `OfflineAPI(scenario)` 注入一种故障。请求错误和超时在 `create` 时抛出，拒绝或截断在 `task_from_completion` 校验时抛出。`error_kind` 输出归类，`api.calls` 记录请求次数。

        **对应知识**　Obsidian 第 3.3、10 节。HTTP 状态、超时、拒绝及截断。

        **观察与掌握**　能指出两个 `completion_rejected` 分别来自哪种场景，其余错误该检查认证、参数、配额还是服务。
        '''), code('''
        from experiments.chapter02_model.k01.offline import OfflineAPI
        from experiments.chapter02_model.k01.errors import error_kind
        from experiments.chapter02_model.k01.schemas import task_from_completion

        for scenario in ["auth", "unsupported", "rate_limit", "server", "timeout", "refusal", "truncated"]:
            # 每个场景独立统计尝试次数。
            api = OfflineAPI(scenario)
            try:
                with client(cfg, api=api) as (sdk, _):
                    response = sdk.chat.completions.create(
                        model=cfg.model, messages=[{"role": "user", "content": "输出JSON"}], **budget(cfg))
                    task_from_completion(response)
            except Exception as exc:
                # 分类展示，不在此处偷偷重试并返回一个空成功结果。
                print(scenario, "→", error_kind(exc), "HTTP尝试", api.calls)
        '''), md('''## 2. 观察有界重试怎样停止
        **这一格做什么**　用一次 429 后恢复的例子验证重试次数和退避。

        **代码怎么走**　从展开的 `call_with_retry` 中找出捕获范围、重试条件和停止分支。模拟第一次返回 429、第二次成功。将 `pauses.append` 传给 `sleep`，记录计划等待的秒数。

        **对应知识**　Obsidian 第 10 节。重试资格、总尝试次数、指数退避和 SDK 重试叠加。

        **观察与掌握**　应看到 2 次 HTTP 请求及 0.25 秒的退避记录。能解释 `attempts=3` 的含义及认证错误为何直接退出。
        '''), code('''
        import inspect
        from experiments.chapter02_model.k01.errors import call_with_retry
        print(inspect.getsource(call_with_retry))
        api = OfflineAPI("transient")
        pauses = []
        with client(cfg, api=api) as (sdk, _):
            # append记录退避时间；离线不真正sleep，仍可验证重试策略。
            response = call_with_retry(sdk, cfg, attempts=3, sleep=pauses.append)
        print("HTTP次数：", api.calls, "退避秒数：", pauses)
        assert api.calls == 2 and len(pauses) == 1
        '''), md('''## 3. 错误修复的界限

        JSON修复若调用模型，必须有次数/预算，再完整校验，不把修改后的格式当作事实正确。
        本套代码默认不发送修复调用，以免掩盖失败。不要无限重复拒绝，也不要自动重放已显示的流或有副作用工具。
        '''), *exercise('将transient改为auth/rate_limit，验证1次/达到上限的行为。列出超时后重复请求可能产生的费用与副作用。',
                   'Obsidian 第 10 节。重试资格、退避和尝试上限。', '捕获最终异常后核对真实尝试次数。`auth` 预期 1 次，持续 `rate_limit` 预期 3 次且只安排 2 次退避。')]

    result['08_async_concurrency.ipynb'] = [
        title('08', '异步与有界并发', '直接在Jupyter用await调度，区分I/O等待和模型吞吐', '01/07'), *setup(),
        md('''## 1. 在 Jupyter 等待一条异步请求
        **这一格做什么**　用 Notebook 的事件循环跑通一次异步 I/O。

        **代码怎么走**　`async with` 管理异步客户端。`await ...create()` 等待请求结果，在 I/O 等待期间事件循环可以调度其他协程。拿到完整响应后打印文本。

        **对应知识**　Obsidian 第 5 节。事件循环、Jupyter 顶层 `await` 与异步资源释放。

        **观察与掌握**　能说出这一格何时发请求、何时打印，并解释异步等待为何不会缩短单次模型推理。
        '''), code('''
        from experiments.chapter02_model.k01.client import async_client
        async with async_client(cfg) as sdk:
            # 等待 I/O 期间，事件循环可调度其他已就绪的协程。
            result = await sdk.chat.completions.create(
                model=cfg.model, messages=[{"role": "user", "content": "解释异步。"}], **budget(cfg))
        print(result.choices[0].message.content)
        '''), md('''## 2. 用信号量限制同时在途的请求
        **这一格做什么**　调度三条输入，并把结果或错误对应到原输入。

        **代码怎么走**　`enumerate` 给每条输入编号，`gather` 调度 `one` 协程。每条先取得 `Semaphore(2)` 的许可，才发请求并处理结果。退出时归还许可。普通异常被记录为单条失败，`gather` 最后按传入顺序返回。

        **对应知识**　Obsidian 第 5、10 节。有界并发、结果顺序、局部失败与取消。

        **观察与掌握**　能解释第三条何时获得许可、为什么结果索引为 `[0, 1, 2]`，以及本地取消后为什么仍需核实服务端状态。
        '''), code('''
        import asyncio
        from experiments.chapter02_model.k01.schemas import checked_message
        from experiments.chapter02_model.k01.errors import error_kind
        semaphore = asyncio.Semaphore(2)
        prompts = ["解释线程。", "解释进程。", "解释协程。"]

        async with async_client(cfg) as sdk:
            async def one(index, prompt):
                async with semaphore:
                    # 从发请求到处理结果都占用许可，退出时自动归还。
                    try:
                        result = await sdk.chat.completions.create(
                            model=cfg.model, messages=[{"role": "user", "content": prompt}], **budget(cfg))
                        return {"index": index, "ok": True, "text": checked_message(result).content}
                    except Exception as exc:
                        return {"index": index, "ok": False, "error": error_kind(exc)}
            # gather 让结果按输入顺序排列，即使协程完成顺序不同。
            answers = await asyncio.gather(*(one(i, p) for i, p in enumerate(prompts)))
        print(answers)
        assert [row["index"] for row in answers] == [0, 1, 2]
        '''), *exercise('把并发设为1或3，解释为什么模拟耗时没有业务意义。若取消Notebook单元格，能否断言服务器不再计算/不收费？',
                   'Obsidian 第 5 节。并发上限、完成顺序及取消。', '能解释改动后最多有几条请求在途，以及为什么返回顺序始终跟输入一致。')]

    result['09_comparison_evaluation.ipynb'] = [
        title('09', '结构成功与语义质量', '在同一小样本上比较，识别结构正确但答非所问', '04/05'), *setup(),
        md('''## 1. 读取对照用的标注数据
        **这一格做什么**　确认评测输入和预期结果的来源。

        **代码怎么走**　从 `ROOT` 找到 `samples.json`，以 UTF-8 读取并用 `json.loads` 转成样本列表。逐条打印 ID、问题和标注意图。文件中还有下一格要检查的实体、约束和澄清状态。

        **对应知识**　Obsidian 第 12 节。样本 ID、任务输入和参考标注。

        **观察与掌握**　看到三条样本。能在文件中把同一条问题与其预期字段对应起来。
        '''), code('''
        # ROOT 来自初始化格，打开 Notebook 的位置改变也能找到样本。
        samples_path = ROOT / "experiments/chapter02_model/k01/samples.json"
        samples = json.loads(samples_path.read_text(encoding="utf-8"))
        for sample in samples:
            print(sample["id"], sample["prompt"], "标注意图", sample["intent"])
        '''), md('''## 2. 分开统计结构通过率和语义匹配率
        **这一格做什么**　在同一输入上对照五种路径，找出格式正确却答非所问的例子。

        **代码怎么走**　外层遍历模式，内层逐条调用 `extract`，正常返回就增加 `structure_pass`。`semantic_match` 比较意图、实体、约束和澄清布尔值，匹配才增加 `semantic_pass`。两项计数都用全量样本作分母。

        **对应知识**　Obsidian 第 7、8、12 节。结构和业务校验、字段精确匹配与统一评测条件。

        **观察与掌握**　五种模式均为 `3/3` 结构通过、`1/3` 字段匹配。能解释差异，并指出这条匹配规则没有比较澄清问题的文本。
        '''), code('''
        from experiments.chapter02_model.k01.structured import extract
        from experiments.chapter02_model.k01.compare import semantic_match
        summary = []
        for mode in ["prompt", "json", "schema", "tool", "langchain"]:
            structure_pass = 0
            semantic_pass = 0
            # 每种模式都对照相同的全量样本。
            for sample in samples:
                task, stats = extract(cfg, mode=mode, prompt=sample["prompt"])
                # extract返回即表示完成状态与三层校验通过，不保证语义。
                structure_pass += 1
                semantic_pass += int(semantic_match(task, sample))
            summary.append({"mode": mode, "structure": f"{structure_pass}/{len(samples)}",
                            "semantic": f"{semantic_pass}/{len(samples)}", "offline": True})
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        assert all(row["structure"] == "3/3" and row["semantic"] == "1/3" for row in summary)
        '''), *exercise('增加一条问题并人工标注，检查exact match是否合理。真实对比需固定哪些条件？为什么还要多次重复和更大样本？',
                   'Obsidian 第 12 节。人工标注、分母和评测口径。', '给新样本写预期字段，判断它对两个计数的影响，并列出真实对比要固定的条件。')]

    result['10_live_configuration_responses.ipynb'] = [
        title('10', '真实调用准备与接口边界', '明确开关、模型/服务能力和真实验收，区分Chat与Responses', '01—09'), *setup(),
        md('''## 1. 显式选择是否做一次真实请求
        **这一格做什么**　将离线实验推进到所选服务的一次真实配置验证。

        **代码怎么走**　`ENABLE_LIVE` 默认关闭。主动开启后先检查 `MODEL_ID`，再用 `parser` 组装参数，`settings(args)` 读取本地配置，`run` 使用真实客户端发出请求。

        **对应知识**　Obsidian 第 2、4、13 节。服务地址、模型标识、环境变量与真实验收。

        **观察与掌握**　默认看到真实调用未启用。能指出什么时候读 `.env`，哪行会发送可能计费的请求，以及运行后应记录哪些状态。
        '''), code('''
        ENABLE_LIVE = False
        PROVIDER = "deepseek"  # 或openai/明确兼容端点；不是自动能力检测。
        MODEL_ID = ""          # 从当前厂商文档/账户确认，不根据旧文件猜测。

        if not ENABLE_LIVE:
            print("真实调用未启用；这不是端点验证成功。")
        else:
            if not MODEL_ID.strip():
                raise ValueError("先填写端点实际支持的MODEL_ID")
            from experiments.chapter02_model.k01.__main__ import parser
            from experiments.chapter02_model.k01.config import settings
            from experiments.chapter02_model.k01.basic import run
            args = parser().parse_args(["basic", "--live", "--provider", PROVIDER, "--model", MODEL_ID])
            live_cfg = settings(args)  # 只在此分支读根.env；不要print它，里面有key。
            run(live_cfg, args)        # 真正发起模型请求，可能计费。
        '''), md('''## 2. 在离线模式中观察 Responses 的接口形状
        **这一格做什么**　比较 Responses 与前面 Chat 示例的输入和输出结构。

        **代码怎么走**　`sdk.responses.create` 发送 `instructions`、`input` 和 `max_output_tokens`。先读 `response.status`，再用 `output_text` 查看聚合文本，用 `output` 列出条目类型。

        **对应知识**　Obsidian 第 3.3、11 节。Responses 状态、输出条目与端点能力。

        **观察与掌握**　应看到 `completed`、示例文本和 `message` 类型。能在请求里找到输入字段，并和前面 Chat 请求的 `messages`、`choices` 做对照。
        '''), code('''
        with client(cfg) as (sdk, _):
            # Responses 有独立入口，字段与前面使用的 Chat 接口分别定义。
            response = sdk.responses.create(
                model=cfg.model, instructions="简洁回答。", input="解释上下文窗口。",
                max_output_tokens=128,
            )
        print("接口状态：", response.status)
        print("文本：", response.output_text)
        print("输出条目类型：", [item.type for item in response.output])
        '''), md('''## 3. 学完后的平台建设提醒

        本地理解并跑通一个真实原生请求、结构/业务校验和失败记录后，即可安排云端最小“模型调试台”。
        功能包括模型配置、输入/参数、流/非流、状态/校验/usage与证据，并在平台内放技术概述和原理。
        这套Notebook没有自动部署或安装服务。后续在4核约8GB云机优先API模式，GPU实验另安排。
        '''), *exercise('写下自己Provider支持哪些模式、哪些失败、模型ID/配置版本、用量和脱敏证据。由此判断是否达到云端最小集成触发点，不以Run All通过当已学完。',
                   'Obsidian 第 11、12、13 节。能力矩阵、真实基线与平台验收。', '能为各能力记录是否已验证、配置版本及对应证据，并判断是否满足模型调试台的集成条件。')]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    content = lessons()
    targets = [HERE / name for name in content]
    if not args.overwrite and any(p.exists() for p in targets):
        raise SystemExit("已存在课程Notebook，默认不覆盖；确认保留练习后再使用 --overwrite")
    for name, cells in content.items():
        book = nbformat.v4.new_notebook(cells=cells, metadata={
            "kernelspec": {"display_name": "Python 3 (select langchain1.2)", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        })
        nbformat.validate(book)
        nbformat.write(book, HERE / name)
        print(name)


if __name__ == "__main__":
    main()
