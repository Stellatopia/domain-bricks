# Python

- 使用仓库固定的 Python 版本与锁文件。优先 `uv sync --frozen`，用 `uv run` 运行验证。
- 公开函数声明参数及返回类型。用 dataclass 或既有结构表示稳定数据。外部 JSON、文件和命令行先解析并校验。
- 捕获能处理的异常。保留异常原因，用明确结果或非零退出表示失败。清理资源用上下文管理器或 `finally`。
- 文件路径用 `pathlib.Path`，编码明确。子进程传参数列表、限制时间并处理退出。秘密使用已授权的输入通道。
- 用 Ruff 和仓库配置做 lint 与格式检查，用 pytest 或现有测试框架保存可复跑的断言。

历史出处见[Python 标准](../archive/languages/python-standard.md)。
