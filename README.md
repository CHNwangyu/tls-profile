# tls-profile

## 中文

### 项目介绍

`tls-profile` 是一个用于兼容性测试和协议研究的 Python 包。它让
`requests` 使用接近浏览器或原生客户端的 TLS ClientHello 与 HTTP/2
连接行为，同时不改写业务代码构造请求的逻辑。

本项目不是爬虫框架，不执行 JavaScript，不处理验证码，不规避 IP 风控，
也不会替业务代码管理请求头、Cookie、认证、重定向或业务工作流。

### 项目目的

目标非常明确：

- 复现指定的 TLS/HTTP2 客户端身份；
- 保持安装后的 `requests` 源码与官方版本一致；
- 保持普通 `requests` 行为不变；
- 运行时已经初始化时明确失败，不做危险的半套替换。

### 简单原理

1. 每个 profile 描述目标客户端的 ClientHello 字段、扩展顺序、ALPN 和
   关键 HTTP/2 行为。
2. wheel 内包含私有 OpenSSL runtime 和各 Python ABI 对应的 `_ssl` 扩展。
3. `enable(profile)` 在导入 `requests` 之前加载私有 runtime。
4. 一个轻量 `urllib3` 传输层 overlay 负责 HTTP/2 SETTINGS、帧顺序、
   代理回退、连接回收和重试安全。
5. wheel 内的 `requests` 2.33.1 与官方发行版文件完全一致，不会向
   `Session` 或 `HTTPAdapter` 插入 profile 切换逻辑。

一个 Python 进程固定使用一个 TLS profile。需要多个 profile 时使用多个
进程，避免同一解释器内出现混合 TLS 状态。

### 支持环境

- CPython 3.10 至 3.14
- Windows x86_64
- Linux x86_64，glibc 2.34 以上
- 启用后使用包内提供的 `requests` runtime

不支持 Python 3.9。

### 安装

```bash
pip install tls-profile==0.0.7
```

只发布平台 wheel。包内包含原生 runtime 和 ABI 相关的 `_ssl` 扩展，因此
不支持通过 sdist 安装。

### 使用方式一：普通进程

`enable()` 必须在导入 `ssl`、`urllib3` 或 `requests` 之前执行。

```python
import tls_profile

tls_profile.enable("chrome136")

import requests

response = requests.get("https://example.com", timeout=20)
print(response.status_code)
```

### 使用方式二：IDE 或调试器已提前导入 ssl

使用 `auto()`。它会启动干净的 Python 子进程，并在业务导入之前启用
指定 profile。

```python
import tls_profile

tls_profile.auto("chrome136")

import requests
```

业务入口需要放在：

```python
if __name__ == "__main__":
    ...
```

### 使用方式三：多 profile

每个进程固定一个 profile。

```python
from concurrent.futures import ProcessPoolExecutor


def fetch(job):
    import tls_profile

    profile, url = job
    tls_profile.enable(profile)

    import requests

    response = requests.get(url, timeout=20)
    response.raise_for_status()
    return profile, response.status_code


if __name__ == "__main__":
    jobs = [
        ("chrome136", "https://example.com"),
        ("firefox148", "https://example.com"),
    ]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        print(list(pool.map(fetch, jobs)))
```

已经在进程中启用某个 profile 后，再切换到其他 profile 会抛出
`RuntimeError`。

### 传输选项

```python
# 强制 HTTP/1.1，适合超大文件 streaming。
tls_profile.enable("chrome136", disable_h2=True)

# 显式指定 ALPN。
tls_profile.enable("chrome136", alpn=["h2", "http/1.1"])

# 显式注入浏览器默认请求头。
# 默认关闭，且不会替换业务 User-Agent。
tls_profile.enable("chrome136", auto_headers=True)
```

### 查询与提示

以下函数只读，不会启用 TLS，也不会修改请求：

```python
profiles = tls_profile.available_profiles()
profile = tls_profile.profile_hint("chrome136")
headers = tls_profile.recommended_headers("chrome136")
ja4 = tls_profile.expected_ja4("chrome136")
h2 = tls_profile.expected_h2("chrome136")
state = tls_profile.diagnostics()
```

### 安全边界

- 默认不修改请求头和 `User-Agent`。
- 证书校验、重定向、Cookie、认证、超时、gzip 和常规异常行为仍由
  `requests` 处理。
- HTTP 代理连接自动回退到 HTTP/1.1。
- HTTP/2 旧连接错误不会自动重放 POST/PUT/PATCH/DELETE 等非幂等请求。
- HTTP/2 `stream=True` 当前会在返回响应对象前读取完整 body。需要 H1
  streaming 行为时使用 `disable_h2=True`。
- 只改变 TLS 指纹不能保证访问有风控保护的服务。

---

## English

### Overview

`tls-profile` is a Python package for compatibility testing and protocol
research. It lets `requests` use browser-like or native-client-like TLS
ClientHello and HTTP/2 wire behavior without modifying the application's
request-building logic.

The project is not a web scraper and does not execute JavaScript, solve
challenges, bypass IP reputation, or replace application headers, cookies,
authentication, redirects, or business workflows.

### Goal

The goal is narrow and explicit:

- reproduce a selected TLS/HTTP2 client identity;
- keep the installed `requests` source code unchanged;
- preserve normal `requests` behavior;
- fail clearly instead of partially replacing an already initialized runtime.

### How It Works

1. Each profile describes the ClientHello fields, extension order, ALPN, and
   key HTTP/2 behavior of a target client.
2. The wheel bundles a private OpenSSL runtime and per-ABI `_ssl` extensions.
3. `enable(profile)` loads the private runtime before `requests` is imported.
4. A lightweight `urllib3` transport overlay handles HTTP/2 SETTINGS, frame
   ordering, proxy fallback, connection cleanup, and retry safety.
5. The bundled `requests` 2.33.1 files are identical to the official release.
   No profile switching logic is inserted into `Session` or `HTTPAdapter`.

One Python process is intentionally fixed to one TLS profile. Different
profiles run in separate processes, which avoids mixed runtime state and
keeps the patch surface small.

### Requirements

- CPython 3.10 through 3.14
- Windows x86_64
- Linux x86_64, glibc 2.34+
- `requests` is provided by the package runtime after activation

Python 3.9 is not supported.

### Installation

```bash
pip install tls-profile==0.0.7
```

Only platform wheels are published. An sdist is not supported because the
package contains native runtimes and ABI-specific `_ssl` extensions.

### Usage 1: Normal Process

`enable()` must run before importing `ssl`, `urllib3`, or `requests`.

```python
import tls_profile

tls_profile.enable("chrome136")

import requests

response = requests.get("https://example.com", timeout=20)
print(response.status_code)
```

### Usage 2: IDE or Debugger Already Imported `ssl`

Use `auto()`. It restarts a clean Python child process and activates the
profile before business imports.

```python
import tls_profile

tls_profile.auto("chrome136")

import requests
```

Keep executable code under:

```python
if __name__ == "__main__":
    ...
```

### Usage 3: Multiple Profiles

Use one profile per process.

```python
from concurrent.futures import ProcessPoolExecutor


def fetch(job):
    import tls_profile

    profile, url = job
    tls_profile.enable(profile)

    import requests

    response = requests.get(url, timeout=20)
    response.raise_for_status()
    return profile, response.status_code


if __name__ == "__main__":
    jobs = [
        ("chrome136", "https://example.com"),
        ("firefox148", "https://example.com"),
    ]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        print(list(pool.map(fetch, jobs)))
```

Calling `enable()` with a different profile in an already initialized process
raises `RuntimeError`.

### Transport Options

```python
# Force HTTP/1.1, useful for large streaming downloads.
tls_profile.enable("chrome136", disable_h2=True)

# Explicit ALPN list.
tls_profile.enable("chrome136", alpn=["h2", "http/1.1"])

# Explicitly inject browser-like default headers.
# Disabled by default. User-Agent remains application-owned.
tls_profile.enable("chrome136", auto_headers=True)
```

### Inspection and Hints

These calls do not activate TLS or modify a request:

```python
profiles = tls_profile.available_profiles()
profile = tls_profile.profile_hint("chrome136")
headers = tls_profile.recommended_headers("chrome136")
ja4 = tls_profile.expected_ja4("chrome136")
h2 = tls_profile.expected_h2("chrome136")
state = tls_profile.diagnostics()
```

### Safety Boundaries

- Default request headers and `User-Agent` are not changed.
- Certificate verification, redirects, cookies, authentication, timeouts,
  gzip, and normal exception behavior remain `requests` behavior.
- HTTP proxy connections fall back to HTTP/1.1.
- Non-idempotent requests are not automatically replayed after stale HTTP/2
  connection errors.
- HTTP/2 `stream=True` currently buffers the complete response body before
  returning. Use `disable_h2=True` when H1 streaming behavior is required.
- A TLS fingerprint alone does not guarantee access to protected services.

## 维护文档

- [GitHub 快速推送指南](GITHUB_PUSH_CN.md)

---

## Maintenance

- [Quick GitHub push guide](GITHUB_PUSH_CN.md)
