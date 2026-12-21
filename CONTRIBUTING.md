# 开发规范

从 main 建 feature/主题、research/轮次 或 fix/主题。提交按 feat、fix、docs、test、chore 分类。PR 附风险、验证、回滚和契约影响。版本以 工程名/v主.次.修订 独立管理。

Java 21 按业务域封装，DTO 与存储分离。C++17 使用 RAII，线程退出和错误路径要测试。Python 3.11 以上隔离依赖，实验固定输入。TS 开 strict。Proto 字段不改号，删除后保留字段号；不兼容变更另开版本。
