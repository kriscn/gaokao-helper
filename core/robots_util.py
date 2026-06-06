"""robots.txt 合规工具 — 所有爬虫统一使用。

用法:
  from core.robots_util import check_robots, polite_get

  if not check_robots(url):
      return  # 跳过

  r = polite_get(url)  # 自动 User-Agent + 限速
"""
import requests
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse
import random
import time
from functools import lru_cache

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
REQUEST_TIMEOUT = 30

# 每个域名上一次请求时间，用于速率限制
_last_request_time: dict[str, float] = {}


@lru_cache(maxsize=128)
def _load_robots(base_url: str):
    """缓存加载 robots.txt，失败返回 None = 默认允许。"""
    try:
        r = requests.get(
            f"{base_url}/robots.txt",
            headers={"User-Agent": USER_AGENT},
            timeout=10,
            allow_redirects=False,
        )
        if r.status_code != 200:
            return None
        rp = RobotFileParser()
        rp.parse(r.text.splitlines())
        return rp
    except Exception:
        return None


def check_robots(url: str, ua: str = USER_AGENT) -> bool:
    """检查 robots.txt 是否允许抓取。返回 True=允许。"""
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    rp = _load_robots(base)
    if rp is None:
        return True
    return rp.can_fetch(ua, url)


def polite_get(
    url: str,
    delay: tuple[float, float] = (2.0, 5.0),
    **kwargs,
) -> requests.Response | None:
    """带 robots.txt 检查 + 速率限制的 GET 请求。

    Args:
        url: 请求 URL
        delay: 随机延迟范围 (min, max) 秒
        kwargs: 传给 requests.get 的其他参数

    Returns:
        Response 或 None（被禁止或出错）
    """
    if not check_robots(url):
        return None

    # 按域名限速
    parsed = urlparse(url)
    domain = parsed.netloc
    last = _last_request_time.get(domain, 0)
    elapsed = time.time() - last
    min_delay = delay[0] if delay else 2.0
    if elapsed < min_delay:
        time.sleep(min_delay - elapsed)

    headers = kwargs.pop("headers", {})
    headers.setdefault("User-Agent", USER_AGENT)

    try:
        r = requests.get(
            url,
            headers=headers,
            timeout=kwargs.pop("timeout", REQUEST_TIMEOUT),
            **kwargs,
        )
        _last_request_time[domain] = time.time()
        r.raise_for_status()
        return r
    except requests.RequestException:
        _last_request_time[domain] = time.time()
        return None
