# 服务器接口测试自动化项目

这是一个公开的作品集项目，用来展示服务器测试场景下的自动化能力：
Python + Pytest 做接口测试，Shell 做 Linux 健康检查，YAML 管理数据驱动用例，
并通过 GitHub Actions 自动运行、生成 JUnit/HTML 报告。

项目内置了一个零依赖的演示 API 服务，不配置外部环境也能直接运行：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

覆盖内容包括：健康检查、用户接口增删改查、鉴权、参数校验、重复数据、
异常响应、响应时间断言，以及磁盘、内存、负载等服务器检查。

测试真实环境时，只需设置环境变量：

```bash
BASE_URL=https://test.example.com API_TOKEN=your-token pytest -q
```

本仓库不包含任何公司代码、真实账号、密钥或生产数据。
