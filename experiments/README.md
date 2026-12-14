# 学习实验

按知识主题组织，已有章节不增加 LangChain 分类。

| 目录 | 主题 | 学习方向 |
| --- | --- | --- |
| [chapter01_summary](chapter01_summary/README.md) | 概述、环境检查 | 工程准备 |
| [chapter02_model](chapter02_model/README.md) | 模型接口、参数 | K01/K13 |
| [chapter03_rag](chapter03_rag/README.md) | 摄取、切片、编码、存储、检索 | K16/K20/K23 |

未来按主题增加实验，README 标注 K 编号、目标/原理、依赖、执行位置、运行步骤、样例/结果、限制和平台集成状态。章节编号与 K 编号独立。

新课程优先Jupyter逐步学习，每格注释清楚目标、关键操作、观察与练习；完整理论放Obsidian，README只保留运行和资料入口。K01从 [00_environment.ipynb](chapter02_model/k01/00_environment.ipynb) 开始，11本Notebook可独立重启内核运行。

Notebook 保留原内容/输出；工作目录使用对应章节目录，根 `.env` 由 dotenv 向上查找。形成公共能力后逐步接平台 Adapter、配置/选择、说明页和真实验证，不把实验当成已完成平台功能。
