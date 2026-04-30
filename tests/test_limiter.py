"""
Flask IP Limiter 测试
"""

import pytest
import time
from flask_ip_limiter import IPRateLimiter, get_rate_limiter


class TestIPRateLimiter:
    """IPRateLimiter 测试类"""

    def test_basic_rate_limiting(self):
        """测试基本限流功能"""
        limiter = IPRateLimiter(max_requests=3, window_seconds=1)

        # 前3个请求应该成功
        assert limiter.is_allowed("192.168.1.1") is True
        assert limiter.is_allowed("192.168.1.1") is True
        assert limiter.is_allowed("192.168.1.1") is True

        # 第4个请求应该被限制
        assert limiter.is_allowed("192.168.1.1") is False

    def test_different_ips(self):
        """测试不同IP独立限流"""
        limiter = IPRateLimiter(max_requests=2, window_seconds=1)

        # IP1 达到限制
        assert limiter.is_allowed("192.168.1.1") is True
        assert limiter.is_allowed("192.168.1.1") is True
        assert limiter.is_allowed("192.168.1.1") is False

        # IP2 不受影响
        assert limiter.is_allowed("192.168.1.2") is True
        assert limiter.is_allowed("192.168.1.2") is True

    def test_window_expiry(self):
        """测试窗口过期"""
        limiter = IPRateLimiter(max_requests=2, window_seconds=0.1)

        # 达到限制
        assert limiter.is_allowed("192.168.1.1") is True
        assert limiter.is_allowed("192.168.1.1") is True
        assert limiter.is_allowed("192.168.1.1") is False

        # 等待窗口过期
        time.sleep(0.15)

        # 应该可以再次请求
        assert limiter.is_allowed("192.168.1.1") is True

    def test_get_retry_after(self):
        """测试获取重试时间"""
        limiter = IPRateLimiter(max_requests=1, window_seconds=1)

        # 未达到限制时返回0
        assert limiter.get_retry_after("192.168.1.1") == 0

        # 达到限制后返回等待时间
        limiter.is_allowed("192.168.1.1")
        retry_after = limiter.get_retry_after("192.168.1.1")
        assert retry_after > 0

    def test_get_remaining(self):
        """测试获取剩余次数"""
        limiter = IPRateLimiter(max_requests=3, window_seconds=1)

        # 初始剩余次数等于最大请求数
        assert limiter.get_remaining("192.168.1.1") == 3

        # 请求后剩余次数减少
        limiter.is_allowed("192.168.1.1")
        assert limiter.get_remaining("192.168.1.1") == 2

        limiter.is_allowed("192.168.1.1")
        assert limiter.get_remaining("192.168.1.1") == 1

    def test_reset_single_ip(self):
        """测试重置单个IP"""
        limiter = IPRateLimiter(max_requests=2, window_seconds=1)

        # 达到限制
        limiter.is_allowed("192.168.1.1")
        limiter.is_allowed("192.168.1.1")
        assert limiter.is_allowed("192.168.1.1") is False

        # 重置后可以再次请求
        limiter.reset("192.168.1.1")
        assert limiter.is_allowed("192.168.1.1") is True

    def test_reset_all(self):
        """测试重置所有"""
        limiter = IPRateLimiter(max_requests=1, window_seconds=1)

        # 多个IP达到限制
        limiter.is_allowed("192.168.1.1")
        limiter.is_allowed("192.168.1.2")
        assert limiter.is_allowed("192.168.1.1") is False
        assert limiter.is_allowed("192.168.1.2") is False

        # 重置所有后可以再次请求
        limiter.reset()
        assert limiter.is_allowed("192.168.1.1") is True
        assert limiter.is_allowed("192.168.1.2") is True

    def test_cleanup_expired(self):
        """测试清理过期记录"""
        limiter = IPRateLimiter(max_requests=1, window_seconds=0.1)

        # 添加记录
        limiter.is_allowed("192.168.1.1")
        limiter.is_allowed("192.168.1.2")

        # 等待过期
        time.sleep(0.15)

        # 清理过期记录
        limiter.cleanup_expired(max_age=0)

        # 验证记录已被清理
        assert limiter.get_remaining("192.168.1.1") == 1


class TestGetRateLimiter:
    """get_rate_limiter 函数测试"""

    def test_singleton_behavior(self):
        """测试单例行为"""
        limiter1 = get_rate_limiter(60, 60)
        limiter2 = get_rate_limiter(60, 60)
        assert limiter1 is limiter2

    def test_different_params_different_instances(self):
        """测试不同参数返回不同实例"""
        limiter1 = get_rate_limiter(60, 60)
        limiter2 = get_rate_limiter(100, 60)
        assert limiter1 is not limiter2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
