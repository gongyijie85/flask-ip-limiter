"""
IP Rate Limiter
===============

基于 IP 地址的请求限流器，使用滑动窗口算法。

特点:
- 线程安全
- 支持自定义限流参数
- 自动清理过期记录
"""

import time
import logging
from typing import List
from threading import Lock
from collections import defaultdict

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    滑动窗口限流器

    Args:
        max_calls: 窗口内最大调用次数
        window_seconds: 窗口时间（秒）
    """

    def __init__(self, max_calls: int, window_seconds: int):
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self.call_times: List[float] = []
        self._lock = Lock()

    def is_allowed(self) -> bool:
        """
        检查是否允许请求

        Returns:
            是否允许
        """
        with self._lock:
            now = time.time()
            self.call_times = [
                t for t in self.call_times
                if now - t < self.window_seconds
            ]

            if len(self.call_times) >= self.max_calls:
                logger.warning(
                    f"Rate limit exceeded: {len(self.call_times)} calls in {self.window_seconds}s"
                )
                return False

            self.call_times.append(now)
            return True

    def get_retry_after(self) -> int:
        """
        获取需要等待的秒数

        Returns:
            等待秒数
        """
        with self._lock:
            if len(self.call_times) < self.max_calls:
                return 0

            now = time.time()
            oldest_call = min(self.call_times)
            wait_time = int(self.window_seconds - (now - oldest_call)) + 1
            return max(0, wait_time)

    def reset(self):
        """重置限流器"""
        with self._lock:
            self.call_times.clear()


class IPRateLimiter:
    """
    基于 IP 的限流器

    为每个 IP 地址维护独立的限流窗口。

    Args:
        max_requests: 窗口内最大请求数
        window_seconds: 窗口时间（秒）
    """

    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, List[float]] = defaultdict(list)
        self._lock = Lock()

    def is_allowed(self, client_id: str) -> bool:
        """
        检查指定客户端是否允许请求

        Args:
            client_id: 客户端标识（通常是 IP 地址）

        Returns:
            是否允许请求
        """
        with self._lock:
            now = time.time()

            # 清理过期记录
            self._requests[client_id] = [
                t for t in self._requests[client_id]
                if now - t < self.window_seconds
            ]

            # 检查是否超过限制
            if len(self._requests[client_id]) >= self.max_requests:
                logger.warning(f"Rate limit exceeded for {client_id}")
                return False

            # 记录请求时间
            self._requests[client_id].append(now)
            return True

    def get_retry_after(self, client_id: str) -> int:
        """
        获取指定客户端需要等待的秒数

        Args:
            client_id: 客户端标识

        Returns:
            等待秒数
        """
        with self._lock:
            if client_id not in self._requests:
                return 0

            requests = self._requests[client_id]
            if len(requests) < self.max_requests:
                return 0

            now = time.time()
            oldest = min(requests)
            wait_time = int(self.window_seconds - (now - oldest)) + 1
            return max(0, wait_time)

    def get_remaining(self, client_id: str) -> int:
        """
        获取指定客户端剩余请求次数

        Args:
            client_id: 客户端标识

        Returns:
            剩余请求次数
        """
        with self._lock:
            if client_id not in self._requests:
                return self.max_requests

            now = time.time()
            valid_requests = [
                t for t in self._requests[client_id]
                if now - t < self.window_seconds
            ]
            return max(0, self.max_requests - len(valid_requests))

    def cleanup_expired(self, max_age: int = 3600):
        """
        清理过期的客户端记录

        Args:
            max_age: 最大保留时间（秒）
        """
        with self._lock:
            now = time.time()
            expired_clients = [
                client_id for client_id, times in self._requests.items()
                if not times or (now - max(times)) > max_age
            ]
            for client_id in expired_clients:
                del self._requests[client_id]

    def reset(self, client_id: str | None = None):
        """
        重置限流器

        Args:
            client_id: 客户端标识，为 None 时重置所有
        """
        with self._lock:
            if client_id:
                self._requests.pop(client_id, None)
            else:
                self._requests.clear()


# 全局限流器实例缓存
_global_rate_limiters: dict[str, IPRateLimiter] = {}


def get_rate_limiter(max_requests: int = 60, window_seconds: int = 60) -> IPRateLimiter:
    """
    获取限流器实例（按参数组合缓存）

    Args:
        max_requests: 窗口内最大请求数
        window_seconds: 窗口时间（秒）

    Returns:
        IPRateLimiter 实例
    """
    cache_key = f"{max_requests}_{window_seconds}"
    if cache_key not in _global_rate_limiters:
        _global_rate_limiters[cache_key] = IPRateLimiter(max_requests, window_seconds)
    return _global_rate_limiters[cache_key]
