# IP Location Lookup API

高精度 IP 归属地查询服务，使用 DrissionPage 绕过 Cloudflare 验证获取街道级别的位置信息。

## 功能特点

- ✅ 绕过 Cloudflare Turnstile 验证
- ✅ 获取街道级别的精确位置信息
- ✅ RESTful API 接口
- ✅ 支持多数据源 (ping0.cc, iplark.com)
- ✅ Docker 容器化部署
- ✅ 跨域支持 (CORS)

## 快速开始

### 方式一：Docker Compose (推荐)

```bash
# 构建并启动
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 方式二：Docker 命令

```bash
# 构建镜像
docker build -t ip-lookup-api .

# 运行容器
docker run -d -p 8000:8000 --shm-size=2g --name ip-lookup-api ip-lookup-api
```

### 方式三：本地开发

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python app.py
```

## API 文档

服务启动后访问 http://localhost:8000/docs 查看交互式 API 文档。

### 接口列表

#### 1. 健康检查
```
GET /
GET /health
```

#### 2. IP 查询 (路径参数)
```
GET /lookup/{ip}
```

参数：
- `ip`: 要查询的 IP 地址 (路径参数)
- `source`: 数据源，可选 `ping0` 或 `iplark`，默认 `ping0`
- `format`: 返回格式，可选 `json` 或 `text`，默认 `json`

示例：
```bash
# JSON 格式
curl http://localhost:8000/lookup/223.72.37.143

# 纯文本格式
curl http://localhost:8000/lookup/223.72.37.143?format=text

# 使用 iplark 数据源
curl http://localhost:8000/lookup/223.72.37.143?source=iplark
```

#### 3. IP 查询 (查询参数)
```
GET /lookup?ip={ip}
```

示例：
```bash
curl "http://localhost:8000/lookup?ip=223.72.37.143&format=text"
```

### 响应示例

**JSON 格式：**
```json
{
  "success": true,
  "ip": "223.72.37.143",
  "location": "中国 北京市北京市丰台区花乡街道中国移动",
  "source": "ping0"
}
```

**Text 格式：**
```
中国 北京市北京市丰台区花乡街道中国移动
```

## 注意事项

1. **首次查询较慢**：首次启动需要初始化浏览器，后续查询会复用浏览器实例
2. **内存需求**：Chrome 浏览器需要较多内存，建议容器分配至少 1GB 内存
3. **共享内存**：Docker 运行时需要设置 `--shm-size=2g` 或在 docker-compose 中配置 `shm_size`
4. **请求频率**：请合理控制请求频率，避免被目标网站封禁

## 环境变量

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| PORT | 服务端口 | 8000 |

## License

MIT
