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

response = requests.get("https://tls.peet.ws/api/all", timeout=20)
response.raise_for_status()

data = response.json()
print("JA4:", data["tls"]["ja4"])
print("H2:", data["http2"]["akamai_fingerprint"])
```

### 使用方式二：IDE 或调试器已提前导入 ssl

使用 `auto()`。它会启动干净的 Python 子进程，并在业务导入之前启用
指定 profile。普通脚本可以直接这样写，不需要额外套
`if __name__ == "__main__":`。

```python
import tls_profile

tls_profile.auto("chrome136")

import requests

response = requests.get("https://tls.peet.ws/api/all", timeout=20)
response.raise_for_status()

data = response.json()
print("JA4:", data["tls"]["ja4"])
print("H2:", data["http2"]["akamai_fingerprint"])
```

### 使用方式三：多 profile

同一个 `.py` 文件可以通过命令行参数使用不同指纹。每个 Python 进程仍然
只固定一个 profile。

例如保存为 `tls_peet.py`：

```python
import sys

import tls_profile

profile = sys.argv[1] if len(sys.argv) > 1 else "chrome136"
tls_profile.auto(profile)

import requests

response = requests.get("https://tls.peet.ws/api/all", timeout=20)
response.raise_for_status()

data = response.json()
print("profile:", profile)
print("JA4:", data["tls"]["ja4"])
print("H2:", data["http2"]["akamai_fingerprint"])
```

分别运行：

```powershell
python .\tls_peet.py chrome136
python .\tls_peet.py firefox148
```

也可以在同一个脚本中并发启动多个进程：

```python
from concurrent.futures import ProcessPoolExecutor


def fetch(job):
    import tls_profile

    profile = job
    tls_profile.enable(profile)

    import requests

    response = requests.get("https://tls.peet.ws/api/all", timeout=20)
    response.raise_for_status()
    data = response.json()
    return {
        "profile": profile,
        "ja4": data["tls"]["ja4"],
        "h2": data["http2"]["akamai_fingerprint"],
    }


if __name__ == "__main__":
    profiles = ["chrome136", "firefox148"]
    with ProcessPoolExecutor(max_workers=len(profiles)) as pool:
        print(list(pool.map(fetch, profiles)))
```

这里的 `if __name__ == "__main__":` 是多进程模块本身的要求，不是
`auto()` 的要求。

已经在进程中启用某个 profile 后，再切换到其他 profile 会抛出
`RuntimeError`。

### 直接运行：查看实际请求头

保存为 `show_headers.py`。示例显式开启 `auto_headers=True`，因此可以
看到 profile 对应的浏览器请求头；`User-Agent` 仍由业务请求决定。

```python
import sys

import tls_profile

profile = sys.argv[1] if len(sys.argv) > 1 else "chrome136"

tls_profile.auto(
    profile,
    auto_headers=True,
)

import requests

url = "https://tls.peet.ws/api/all"
response = requests.get(url, timeout=20)
response.raise_for_status()
data = response.json()

print("profile:", profile)
print("http_version:", data.get("http_version"))
print("JA4:", data["tls"]["ja4"])
print("User-Agent:", data.get("user_agent"))

if data.get("http2"):
    print("H2:", data["http2"]["akamai_fingerprint"])
    print("request headers:")
    for frame in data["http2"]["sent_frames"]:
        if frame.get("frame_type") == "HEADERS":
            for header in frame.get("headers", []):
                print(header)
elif data.get("http1"):
    print("request headers:")
    for header in data["http1"].get("headers", []):
        print(header)
```

运行：

```powershell
python .\show_headers.py chrome136
python .\show_headers.py firefox148
```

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

### 方法与参数含义

| 方法或参数 | 含义 |
| --- | --- |
| `enable(profile)` | 在当前干净进程中加载指定 TLS/HTTP2 profile。必须在 `ssl`、`urllib3`、`requests` 导入前调用。 |
| `auto(profile)` | 进程已经被 IDE、调试器或业务导入污染时，自动重启干净子进程并启用同一 profile。普通脚本不需要额外写 `if __name__ == "__main__":`。 |
| `enable_chrome110()` | 兼容旧代码，等价于 `enable("chrome110")`。 |
| `disable_h2=True` | 强制只使用 HTTP/1.1，适合大文件 streaming 或不需要 H2 的场景。 |
| `alpn=["h2", "http/1.1"]` | 显式指定 TLS ALPN 顺序，覆盖 profile 默认值。 |
| `legacy_server_connect=True` | 允许连接旧式 TLS 服务端；默认开启，用于兼容旧站点。 |
| `auto_headers=True` | 显式注入 profile 浏览器默认请求头。默认关闭，且不会替换业务 `User-Agent`。 |
| `available_profiles()` | 返回 52 个公开 profile 及对应 engine，不会启用 TLS。 |
| `expected_ja4(profile)` | 返回目标 profile 的预期 JA4。 |
| `expected_h2(profile)` | 返回目标 profile 的 Akamai H2 指纹哈希。 |
| `expected_h2_fingerprint(profile)` | 返回未哈希的 H2 settings、窗口和帧顺序描述。 |
| `profile_hint(profile)` | 返回目标客户端 UA 提示、header family、header 顺序、推荐 header 和 JA4H。 |
| `recommended_headers(profile)` | 返回按目标客户端顺序排列的推荐请求头，不自动应用。 |
| `ja4h_fingerprint(headers)` | 根据实际发送的 header 顺序、Cookie 和 Referer 计算 JA4H。 |
| `active_profile()` | 返回当前进程中已经固定的 profile。 |
| `active_engine()` | 返回当前 profile 对应的底层 engine。 |
| `diagnostics()` | 返回版本、OpenSSL、runtime 路径、ALPN、H2 和 header 配置等诊断信息。 |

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

response = requests.get("https://tls.peet.ws/api/all", timeout=20)
response.raise_for_status()

data = response.json()
print("JA4:", data["tls"]["ja4"])
print("H2:", data["http2"]["akamai_fingerprint"])
```

### Usage 2: IDE or Debugger Already Imported `ssl`

Use `auto()`. It restarts a clean Python child process and activates the
profile before business imports. A normal script can call it directly; an
additional `if __name__ == "__main__":` guard is not required.

```python
import tls_profile

tls_profile.auto("chrome136")

import requests

response = requests.get("https://tls.peet.ws/api/all", timeout=20)
response.raise_for_status()

data = response.json()
print("JA4:", data["tls"]["ja4"])
print("H2:", data["http2"]["akamai_fingerprint"])
```

### Usage 3: Multiple Profiles

The same `.py` file can run different profiles through a command-line
argument. Each Python process still uses exactly one profile.

Save this as `tls_peet.py`:

```python
import sys

import tls_profile

profile = sys.argv[1] if len(sys.argv) > 1 else "chrome136"
tls_profile.auto(profile)

import requests

response = requests.get("https://tls.peet.ws/api/all", timeout=20)
response.raise_for_status()

data = response.json()
print("profile:", profile)
print("JA4:", data["tls"]["ja4"])
print("H2:", data["http2"]["akamai_fingerprint"])
```

Run the same file with different profiles:

```powershell
python .\tls_peet.py chrome136
python .\tls_peet.py firefox148
```

A single script can also launch multiple worker processes:

```python
from concurrent.futures import ProcessPoolExecutor


def fetch(job):
    import tls_profile

    profile = job
    tls_profile.enable(profile)

    import requests

    response = requests.get("https://tls.peet.ws/api/all", timeout=20)
    response.raise_for_status()
    data = response.json()
    return {
        "profile": profile,
        "ja4": data["tls"]["ja4"],
        "h2": data["http2"]["akamai_fingerprint"],
    }


if __name__ == "__main__":
    profiles = ["chrome136", "firefox148"]
    with ProcessPoolExecutor(max_workers=len(profiles)) as pool:
        print(list(pool.map(fetch, profiles)))
```

Here, `if __name__ == "__main__":` is required by Python multiprocessing, not
by `auto()`.

Calling `enable()` with a different profile in an already initialized process
raises `RuntimeError`.

### Runnable Example: Show Actual Request Headers

Save this as `show_headers.py`. The example explicitly enables
`auto_headers=True`, so profile-specific browser headers become visible.
`User-Agent` remains application-owned.

```python
import sys

import tls_profile

profile = sys.argv[1] if len(sys.argv) > 1 else "chrome136"

tls_profile.auto(
    profile,
    auto_headers=True,
)

import requests

url = "https://tls.peet.ws/api/all"
response = requests.get(url, timeout=20)
response.raise_for_status()
data = response.json()

print("profile:", profile)
print("http_version:", data.get("http_version"))
print("JA4:", data["tls"]["ja4"])
print("User-Agent:", data.get("user_agent"))

if data.get("http2"):
    print("H2:", data["http2"]["akamai_fingerprint"])
    print("request headers:")
    for frame in data["http2"]["sent_frames"]:
        if frame.get("frame_type") == "HEADERS":
            for header in frame.get("headers", []):
                print(header)
elif data.get("http1"):
    print("request headers:")
    for header in data["http1"].get("headers", []):
        print(header)
```

Run:

```powershell
python .\show_headers.py chrome136
python .\show_headers.py firefox148
```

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

### Method and Option Reference

| Method or option | Meaning |
| --- | --- |
| `enable(profile)` | Load the selected TLS/HTTP2 profile in the current clean process. It must run before importing `ssl`, `urllib3`, or `requests`. |
| `auto(profile)` | If an IDE, debugger, or earlier import already initialized the process, restart a clean child process and activate the same profile. A normal script does not need an extra `if __name__ == "__main__":` guard. |
| `enable_chrome110()` | Backward-compatible alias for `enable("chrome110")`. |
| `disable_h2=True` | Force HTTP/1.1 only, useful for large streaming responses or sites where H2 is unnecessary. |
| `alpn=["h2", "http/1.1"]` | Override the profile's default ALPN preference. |
| `legacy_server_connect=True` | Permit connections to legacy TLS servers. It is enabled by default for compatibility. |
| `auto_headers=True` | Explicitly inject browser-like default headers for the profile. It is disabled by default and does not replace the application `User-Agent`. |
| `available_profiles()` | Return the 52 public profiles and their engines without activating TLS. |
| `expected_ja4(profile)` | Return the expected JA4 value. |
| `expected_h2(profile)` | Return the expected Akamai H2 fingerprint hash. |
| `expected_h2_fingerprint(profile)` | Return the unhashed H2 settings, window, and frame-order description. |
| `profile_hint(profile)` | Return the target client UA hint, header family, header order, recommended headers, and JA4H. |
| `recommended_headers(profile)` | Return ordered recommended headers without applying them automatically. |
| `ja4h_fingerprint(headers)` | Calculate JA4H from the exact header order, Cookie, and Referer values. |
| `active_profile()` | Return the profile fixed for the current process. |
| `active_engine()` | Return the engine backing the active profile. |
| `diagnostics()` | Return version, OpenSSL, runtime path, ALPN, H2, and header configuration details. |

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
