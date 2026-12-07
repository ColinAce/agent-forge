# 第三章：RAG

| 文件 | 主题 |
| --- | --- |
| `01_loader.ipynb` | 资料加载 |
| `02_chunk.ipynb` | 切片 |
| `03_embedding.ipynb` | Embedding、缓存与向量实验 |
| `04_chromaDB.ipynb` | Chroma |
| `05_rag.ipynb` | RAG 链路 |
| `06_hybrid_search.ipynb` | BM25/混合检索 |
| `RAG学习.md` | 原有学习资料 |
| `mixed_partially_shuffled.json` | 原有实验样本，约 5MB |

工作目录设为本目录，保证学习资料与 JSON 的相对引用继续有效；dotenv 向上查找根 `.env`。`.chroma_rag/` 数据随本章迁移、本地保留并忽略；`langchain_cache/` 等缓存也忽略。

**路径保留要求：**`03_embedding.ipynb` 内原有 `F:/workspace/PycharmProjects/langchain_learning/chapter03_rag/RAG学习.md` 不修改，整个 Notebook 原样保留；对应单元格仍依赖该绝对路径。

依赖按当前内核核对，部分实验涉及 chromadb、langchain-huggingface、jieba、rank-bm25、nltk、本地模型或外部 Embedding API。此次不安装/升级、不清空输出、不重建索引、不运行外部模型。

对应 K16，关联 K20/K23。每形成一个解析、切片、编码、索引或融合能力，就安排平台 Adapter/配置/预览、概述原理和证据。Chroma 是已有实验，后续仍要逐步接入 pgvector/Qdrant/Milvus/ES，不表示这些已实现。
