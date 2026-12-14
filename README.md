# Agent Forge

边学习 Agent 开发与 AI Infra 技术，边建设可配置、可观察、可评测的 Infra 平台；完成既定学习与平台阶段后，基于平台开发多领域面试管理系统。

当前已有概述、模型与 RAG 实验。下面的目录骨架不表示服务已经实现或部署。

## 目录与边界

| 目录 | 职责 |
| --- | --- |
| [experiments](experiments/README.md) | 按知识主题整理的 Notebook、代码、章节资料和运行说明 |
| [apps](apps/README.md) | Infra 控制台和后续面试系统前端 |
| [services](services/README.md) | 平台公共服务、异步 Worker 和面试业务 |
| [packages](packages/README.md) | 公共契约与客户端 SDK |
| [docs](docs/README.md) | 学习总结、平台技术概述与原理、技术决策 |
| [tests](tests/README.md) | 契约、集成与端到端测试 |
| [deploy](deploy/README.md) | 云端部署和按需组件 Profile |

学习路径：本地调研/实验 → 基线验证 → 平台接口/配置/观测与说明页 → 云端验收 → 多实现对照。

## 已有学习内容

| 章节 | 内容 | 方向关联 |
| --- | --- | --- |
| [chapter01_summary](experiments/chapter01_summary/README.md) | 概述与环境检查 | 工程准备 |
| [chapter02_model](experiments/chapter02_model/README.md) | 模型初始化、接口与参数 | K01，后续 K13 |
| [chapter03_rag](experiments/chapter03_rag/README.md) | 加载、切片、Embedding、Chroma、RAG、BM25/混合检索 | K16，关联 K20/K23 |

章节按知识主题组织，不归入 LangChain 上层分类，章节编号与 K 编号独立。已有 Notebook 内容和输出保留；成熟能力逐步接入平台，不直接将实验视为平台已支持。

## 本地运行

1. 用 PyCharm 打开仓库，核对解释器/Jupyter 内核。现有 IDE 配置引用 `langchain1.2` 与 F 盘 Conda 路径，迁移保留该设置；若当前机器无此环境，请选择实际可用解释器。
2. 根目录 `.env` 本地保留；其他机器参考 [.env.example](.env.example) 新建配置，不覆盖已有密钥。
3. 依赖见 [requirements.txt](requirements.txt)。本次不升级或安装依赖；文件中部分 RAG 包仍注释，Notebook 还使用 chromadb、langchain-huggingface、jieba、rank-bm25 等，运行前核对所需组件，不能把它当完整已验证锁文件。
4. 在根目录执行 `python -m jupyter lab` 后打开 Notebook；**内核工作目录使用 Notebook 所在章节目录**。PyCharm 如使用其他工作目录，请先设置。
5. dotenv 从章节向父目录查找根 `.env`；具体 Provider、Embedding API、本地模型和缓存依赖按各实验配置。此次不执行外部/付费模型调用。

`experiments/chapter03_rag/03_embedding.ipynb` 中原有 `F:/workspace/...` 绝对路径按用户要求不修改；相应单元格仍依赖原资源条件，不能宣称迁移后全量可运行。

根目录 `main.py` 保留原 PyCharm 示例，不作为平台入口。目前没有平台服务启动或部署命令。

## 本地与云端

本地负责阅读、Obsidian 计划笔记、小实验、测试、代码与说明稿；云端负责平台 API/Runtime、数据库、检索、Worker、控制台与后续面试应用的集成运行。

云机为 Debian 12、4 核、约 8GB 内存与 50GB 磁盘，重型后端按 Profile 轮换。SSH 使用本机 `infra-cloud` 别名，仓库不存凭据。代码在同一远程仓库、本地/云端各有工作副本；代码编辑与进程执行位置分别记录。

## 说明、进度与数据

知识地图、进度与完整课程资料统一在Obsidian的AI全流程学习目录维护，链接见 [docs/learning](docs/learning/README.md)，不在仓库重复保存理论正文。代码以Jupyter逐格引导和详细注释组织，具体运行说明就近保存。平台功能实际建设时，将概述、原理、参数和真实样例接入平台内容发布流程；未建功能的原理草稿仍放Obsidian。

形成可复用能力时提醒最小平台建设、执行位置和验收。最终面试应用复用平台，领域覆盖 Java、Python、并发、数据库、网络、系统设计、Agent/RAG 等。

密钥、数据库/索引、缓存、模型权重、日志、环境和私人简历不提交。原有小型样本与资料可版本化；已有 Notebook 输出此次不清空，后续提交前检查内容。
