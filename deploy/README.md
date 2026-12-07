# 云端部署

连接用本机 SSH 别名 `infra-cloud`，私钥和真实凭证保留私有配置。现有 Debian 12 云机为 4 核、约 8GB 内存与 50GB 磁盘，重型后端按 Profile 轮换，GPU/集群另核实资源。

随学习增加 Compose profiles、健康/资源限制、数据卷、备份恢复、迁移、版本与回滚说明。本次只建立部署边界，不生成无效 Compose、不连接或变更云端。
