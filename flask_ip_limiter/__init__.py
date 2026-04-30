"""
Flask IP Rate Limiter
=====================

基于 IP 地址的 Flask 请求限流器，支持滑动窗口算法。

使用方法:
    from flask_ip_limiter import IPRateLimiter, get_rate_limiter

    # 获取限流器实例
    limiter = get_rate_limiter(max_requests=60, window_seconds=60)

    # 在 Flask 中使用
    @app.before_request
    def rate_limit():
        client_ip = request.remote_addr
        if not limiter.is_allowed(client_ip):
            return {'error': 'Rate limit exceeded'}, 429
"""

from .limiter import IPRateLimiter, get_rate_limiter

__version__ = '1.0.0'
__all__ = ['IPRateLimiter', 'get_rate_limiter']
