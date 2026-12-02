# DeployLens Python

DeployLens 的 Python 运行时探针，用统一接口测试云主机和 PaaS 的真实运行环境。

## 接口

- `/`：可视化检测面板
- `/healthz`：健康检查
- `/api/info`：运行环境白名单信息
- `/api/storage`：临时磁盘读写测试

## 本地运行

```bash
python3 app.py
```

打开 http://127.0.0.1:8080 。

## 环境变量

- `PORT`：监听端口，默认 8080
- `TEST_MESSAGE`：用于确认环境变量是否正确注入
- `REGION`：平台区域标识（可选）

不会输出完整环境变量、Token 或密钥。

## Docker

```bash
docker build -t deploylens-python .
docker run --rm -p 8080:8080 -e TEST_MESSAGE=hello deploylens-python
```

MIT License
