# Flask IP Limiter

基于 IP 地址的 Flask 请求限流器，使用滑动窗口算法。

## 特点

- 线程安全
- 支持自定义限流参数
- 自动清理过期记录
- 轻量级，无额外依赖

## 安装

```bash
pip install flask-ip-limiter
```

## 快速开始

```python
from flask import Flask, request
from flask_ip_limiter import get_rate_limiter

app = Flask(__name__)

# 获取限流器实例（60次/分钟）
limiter = get_rate_limiter(max_requests=60, window_seconds=60)

@app.before_request
def rate_limit():
    """请求前限流检查"""
    client_ip = request.remote_addr
    if not limiter.is_allowed(client_ip):
        return {'error': '请求过于频繁，请稍后再试'}, 429

@app.route('/api/data')
def get_data():
    return {'message': 'Hello, World!'}

if __name__ == '__main__':
    app.run()
```

## API 参考

### IPRateLimiter

```python
limiter = IPRateLimiter(max_requests=60, window_seconds=60)
```

**参数：**
- `max_requests`：窗口内最大请求数（默认60）
- `window_seconds`：窗口时间秒数（默认60）

**方法：**

| 方法 | 说明 | 返回值 |
|------|------|--------|
| `is_allowed(client_id)` | 检查是否允许请求 | `bool` |
| `get_retry_after(client_id)` | 获取重试等待秒数 | `int` |
| `get_remaining(client_id)` | 获取剩余请求次数 | `int` |
| `cleanup_expired(max_age)` | 清理过期记录 | `None` |
| `reset(client_id)` | 重置限流器 | `None` |

### get_rate_limiter

获取限流器单例实例：

```python
limiter = get_rate_limiter(max_requests=100, window_seconds=60)
```

## 高级用法

### 自定义客户端标识

```python
@app.before_request
def rate_limit():
    # 使用 API Key 作为客户端标识
    client_id = request.headers.get('X-API-Key', request.remote_addr)
    if not limiter.is_allowed(client_id):
        return {'error': 'Rate limit exceeded'}, 429
```

### 返回限流信息

```python
@app.after_request
def add_rate_limit_headers(response):
    client_ip = request.remote_addr
    response.headers['X-RateLimit-Remaining'] = limiter.get_remaining(client_ip)
    response.headers['X-RateLimit-Limit'] = limiter.max_requests
    return response
```

### 定期清理

```python
import threading

def cleanup_task():
    """定期清理过期记录"""
    while True:
        time.sleep(3600)  # 每小时清理一次
        limiter.cleanup_expired()

threading.Thread(target=cleanup_task, daemon=True).start()
```

## 运行测试

```bash
pytest tests/
```

## 许可证

MIT License
