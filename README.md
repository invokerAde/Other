使用说明
========

快速启动（推荐在虚拟环境 myvenv 中运行）：

安装依赖：

```bash
myvenv\Scripts\python.exe -m pip install -r requirements.txt
```

构建/更新知识库并启动机器人：

```bash
myvenv\Scripts\python.exe main.py
```

运行测试：

```bash
myvenv\Scripts\python.exe -m pytest -q
```

导出指标（可选）：

```bash
myvenv\Scripts\python.exe metrics_server.py
# 然后访问 http://127.0.0.1:5001/metrics 获取 JSON 格式的指标
```

改进点记录：
- 增强了 NLU 预处理：文本规范化、分词、同义词表、模糊匹配。
- 知识库：向量检索缓存、结果重排序、日志与指标。
- 对话管理：阈值澄清、上下文窗口、注入式设计便于 mock。
- 添加了日志（logs/after_sales.log）与简单指标（metrics.py）。

