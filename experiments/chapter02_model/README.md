# 第二章：模型调用

- `01-model-init.ipynb`：模型初始化和接口适配。
- `02-model-init-params.ipynb`：模型调用参数。

对应 K01，后续延伸 K13。本章按模型主题分类，具体使用的框架不作为上层目录。

## K01 完整学习与代码（2026-12-10 新增）

- [学习资料：模型交互与结构化输出](<C:/Users/A05/Nutstore/1/我的坚果云/Obsidian Vault/AI应用学习/AI全流程学习/K01-模型交互与结构化输出.md>)：原理、代码对应、练习与验收。
- [k01 代码与运行入口](k01/README.md)：默认离线，覆盖原生/多轮/流式/五种结构化/工具闭环/异常/异步/对比/Responses。
- [平台模型调试台说明草稿](<C:/Users/A05/Nutstore/1/我的坚果云/Obsidian Vault/AI应用学习/AI全流程学习/K01-模型交互与结构化输出.md>)：后续建设范围；尚未实现或部署。

主要学习入口是 [k01/00_environment.ipynb](k01/00_environment.ipynb)，按00—10共11本Notebook逐格运行。完整理论在上面的Obsidian链接维护；每本Notebook配就地引导、详细注释、观察与练习。原有两个Notebook不改，CLI保留为可选复习工具；真实调用开关默认关闭。

本地使用已有解释器/Jupyter 内核，工作目录为本目录，根 `.env` 保留现有 API 配置。运行前核对 Provider、依赖、网络与费用条件。此次不调用模型，原 Notebook/输出保留。

形成可复用模型调用后接入平台 Adapter、调试入口与概述/原理页面，当前尚未认定完成平台集成。
