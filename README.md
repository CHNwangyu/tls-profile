# tls-profile

[English](#english) | [中文](#中文) | [All 52 profiles / 全部 52 个指纹](#all-profiles) | [Fingerprint values / 指纹值](https://github.com/CHNwangyu/tls-profile/blob/main/docs/PROFILES.md)

[PyPI](https://pypi.org/project/tls-profile/) · [GitHub](https://github.com/CHNwangyu/tls-profile)

**0.2.9 adds native macOS Intel and Apple Silicon wheels for regular CPython 3.10–3.15. Both architectures were tested on macOS 15.8.2; binaries target macOS 11.0+, whose runtime has not been tested. Windows x86_64 and Linux x86_64 have been tested on CPython 3.10–3.15. Linux aarch64 has passed the interpreter/fingerprint matrix under QEMU; physical ARM hardware acceptance remains outstanding. Linux wheels require glibc 2.28+.**

**0.2.9 新增 macOS Intel 与 Apple Silicon 原生 wheel，支持常规 CPython 3.10–3.15。两种架构均在 macOS 15.8.2 实测，二进制兼容目标为 macOS 11.0+，尚未在 11.0 系统实测。Windows x86_64、Linux x86_64 已完成 CPython 3.10–3.15 测试；Linux aarch64 的解释器及指纹矩阵已在 QEMU 下通过，仍待 ARM 真机验收。Linux wheel 要求 glibc 2.28+。**

Documentation for **0.2.9** / 本文对应 **0.2.9**。Windows, Linux and macOS share the same public API and 52 profile names / Windows、Linux 与 macOS 使用相同公开 API 和 52 个 profile 名称。

## English

`tls-profile` provides TLS ClientHello and HTTP/2 transport profiles for Python Requests. You can enable a process-wide Requests transport patch or use independent sessions with different profiles in one process. It bundles private native TLS extensions while using your installed Requests and urllib3 packages. Standard `ssl` and `_ssl` keep their normal behavior.

### Install and supported platforms

```bash
python -m pip install --upgrade tls-profile
python -m pip install --upgrade "tls-profile[socks]"
```

The second command adds optional SOCKS proxy support. HTTP/2 is a default dependency.

Install this release explicitly with `python -m pip install --upgrade "tls-profile==0.2.9"`. pip selects the wheel for your platform and architecture.

| Platform | Interpreter |
| --- | --- |
| macOS 11.0+ x86_64 (Intel) | Regular CPython 3.10–3.15 |
| macOS 11.0+ arm64 (Apple Silicon) | Regular CPython 3.10–3.15 |
| Windows x86_64 | Regular CPython 3.10–3.15 |
| Linux x86_64, glibc 2.28+ | Regular CPython 3.10–3.15 |
| Linux aarch64, glibc 2.28+ (QEMU tested; physical hardware pending) | Regular CPython 3.10–3.15 |

Dependencies: `requests>=2.31,<2.35`, `urllib3>=2.7,<2.9`, `h2>=4,<5`. Each platform wheel contains native extensions for all six supported Python versions. PyPy, free-threaded CPython, Windows ARM64, 32-bit systems, musl/Alpine have no supported native wheel in this release. macOS was tested on 15.8.2 on both architectures; 11.0 is the binary deployment target, not a tested runtime. pip selects the architecture of your Python interpreter (including x86_64 Python under Rosetta). Safari/iOS profiles describe client fingerprints; iOS hosts are not supported.

### 1. Keep existing Requests calls

Imports may occur before `enable()`; importing `ssl`, `urllib3`, or `requests` first is supported. Call `enable()` before the requests that should use the selected profile.

```python
import requests
import tls_profile

tls_profile.enable("chrome136")
try:
    with requests.Session() as session:
        response = session.get("https://tls.peet.ws/api/all", timeout=20)
        response.raise_for_status()
        data = response.json()
        print("JA4:", data["tls"]["ja4"])
        print("H2:", data.get("http2", {}).get("akamai_fingerprint"))
finally:
    tls_profile.disable()
```

`requests.get()`, `requests.post()` and ordinary `requests.Session()` calls use the patch. Existing standard Requests sessions are upgraded when their HTTPS requests are sent. Application headers, User-Agent, cookies, authentication and request construction stay under application control. HTTP requests continue through the normal Requests transport.

The global patch has one active profile. To switch it, finish requests, consume or close responses, close sessions, call `disable()`, then `enable()` again. Do not switch the global profile between concurrent tasks. Use independent sessions for multiple profiles.

### 2. Independent sessions and multiple profiles

```python
import tls_profile

with tls_profile.Session("chrome136") as chrome, tls_profile.Session("firefox135") as firefox:
    for name, session in [("chrome136", chrome), ("firefox135", firefox)]:
        response = session.get("https://tls.peet.ws/api/all", timeout=20)
        response.raise_for_status()
        print(name, response.json()["tls"]["ja4"])
```

Each session has its own adapter, connection pools and TLS context. Use this mode without the global `enable()` patch: an active global patch takes precedence over an adapter's profile. For process pools, create and close an independent session inside each job because workers can be reused for different profiles. Use the usual `if __name__ == "__main__":` guard when starting processes on Windows.

### 3. Mount an adapter on a Requests session

```python
import requests
import tls_profile

with requests.Session() as session:
    session.mount("https://", tls_profile.Adapter("chrome136"))
    response = session.get("https://tls.peet.ws/api/all", timeout=20)
    response.raise_for_status()
    print(response.json()["tls"]["ja4"])
```

### 4. Read recommended headers or explicitly opt in

Header helpers are recommendations for the caller. They do not change any session or request. `recommended_headers()` omits User-Agent by default; pass `include_user_agent=True` to include its hint when available. Every profile has explicit guidance: 24 browser navigation presets, 9 HTTP client examples and 19 minimal HTTP examples. UA hints are available for 32 profiles; the remaining 20 require an application UA because a TLS template alone does not identify an HTTP client. Use `header_hint_info(profile)` to inspect sources and limitations. See [header guidance for all 52 profiles](https://github.com/CHNwangyu/tls-profile/blob/main/docs/HEADERS.md).

```python
import tls_profile

print(tls_profile.header_hint_info("chrome136"))
print(tls_profile.user_agent_hint("chrome136"))
print(tls_profile.recommended_headers("chrome136"))
print(tls_profile.recommended_headers("chrome136", include_user_agent=True))
```

By default, `Session(profile)` retains ordinary Requests default headers and `enable()` preserves application headers. Explicitly use `browser_headers=True` to initialize a session with the profile's recommended headers and UA hint. Request-level headers override session defaults.

```python
import tls_profile

with tls_profile.Session("chrome136", browser_headers=True) as session:
    response = session.get(
        "https://tls.peet.ws/api/all",
        headers={"User-Agent": "my-service/1.0", "X-Request-ID": "demo"},
        timeout=20,
    )
    response.raise_for_status()
    print(response.status_code)
```

Use `Session("chrome136", user_agent="my-service/1.0")` to set only the UA, or `user_agent="profile"` to select the hint. Recommended `Accept-Encoding` values follow the decoders installed in your environment; optional Brotli/Zstandard decoders can change this hint. Select headers appropriate to your API or navigation request.

### 5. Proxies and ordinary Requests options

```python
import tls_profile

with tls_profile.Session("chrome136") as session:
    response = session.get(
        "https://tls.peet.ws/api/all",
        proxies={"https": "socks5h://127.0.0.1:1080"},
        timeout=(10, 30),
    )
    response.raise_for_status()
    print(response.json()["tls"]["ja4"])
```

The proxy must be running; install the `socks` extra for SOCKS. HTTP proxies use the usual Requests `proxies` argument with an `http://host:port` URL. Ordinary options such as `params`, `json`, `data`, `cookies`, `auth`, `verify`, `cert`, `allow_redirects` and `stream` remain on the Requests request. Close streamed responses after use. A profile with H2 negotiates HTTP/2 when the server supports it and otherwise uses HTTP/1.1. Handle `requests.exceptions.RequestException` as usual; an incomplete H2 response body is reported as `ChunkedEncodingError`.

### 6. Query fingerprints and patch state

```python
import tls_profile

profiles = tls_profile.available_profiles()  # dict: public name -> runtime engine
print(len(profiles))  # 52
for name, engine in sorted(profiles.items()):
    print(name, engine)

print(tls_profile.expected_ja4("chrome136"))
print(tls_profile.expected_h2("chrome136"))       # raw Akamai H2 fingerprint
print(tls_profile.expected_h2_hash("chrome136"))  # MD5 of the raw H2 string
print(tls_profile.active_profile())              # global patch profile, or None
print(tls_profile.diagnostics())                 # versions, paths, patched state
```

`expected_h2()` and `expected_h2_hash()` return `None` for profiles without H2. `diagnostics()["patched"]` describes the global Requests patch; it stays `False` when using only independent sessions. Expected values are bundled baselines; actual TLS/H2 observations depend on server negotiation and the request path.

### API and transport options

| API / option | Behavior |
| --- | --- |
| `enable(profile, ...)` / `install(profile, ...)` | Enable the global Requests patch; `install` is an alias. Returns the normalized profile name. |
| `disable()` | Remove the global patch. Finish and close active work before switching profiles. |
| `Session(profile, ...)` | Independent Requests-compatible session with the selected HTTPS transport. |
| `Adapter(profile, ...)` | Mount on `https://` for an existing session. |
| `browser_headers=False` | Session option; recommended browser headers are opt-in. |
| `user_agent=None` | Session option; a string overrides UA, `"profile"` selects the hint. |
| `pool_connections`, `pool_maxsize`, `pool_block`, `max_retries` | Session/Adapter pool and Requests retry settings. |
| `tls_error_retry=True` | Transport TLS retry option on enable/Session/Adapter. Retries keep the selected profile. |
| `legacy_server_connect=False` | Optional compatibility for legacy TLS servers; enable only when needed. |
| `allow_unsafe_legacy_renegotiation=False` | Optional legacy renegotiation compatibility; enable only when required by the target server. |
| `available_profiles()` | Return the public-name-to-engine mapping. |
| `header_hint_info(profile)` | Return source URLs, snapshot hashes, example category and limitations / 返回来源、快照哈希、示例类型与限制。 |
| `user_agent_hint(profile)` / `recommended_headers(profile, include_user_agent=False)` | Return hints without applying them. |
| `expected_ja4(profile)` / `expected_h2(profile)` / `expected_h2_hash(profile)` | Return bundled expected fingerprint values. |
| `active_profile()` / `diagnostics()` / `runtime_info()` | Inspect global patch state and runtime; `runtime_info()` exposes the same diagnostic data. |
| `fallback_used(response)` / `fallback_reason(response)` | Compatibility helpers returning `False` / `None` in 0.2.9; they do not measure fingerprint fidelity. |

### Version notes and known limits

**0.2.9** adds native macOS Intel/Apple Silicon support, six CPython ABI bridges per wheel, and Darwin native-library loading. All 52 profiles and recommended headers are shared across five wheels; Windows/Linux native binaries and functional transport/header code remain unchanged from 0.2.8. macOS checks cover all six ABI imports, 56 transport tests and all 52 live HTTPS fingerprints/headers on Python 3.15, plus Python 3.10 smoke tests.

**0.2.8** fills all-profile header guidance, adds `header_hint_info()` provenance, corrects version-dependent compression/Accept/Fetch metadata and Safari 26 iOS UA, and preserves the opt-in behavior. TLS templates, transport and native binaries are unchanged from 0.2.7.

**0.2.7** added regular CPython 3.15 native bridges on Windows and Linux, rebuilds Linux native libraries against glibc 2.28, and adds an aarch64 wheel. All three wheels contain cp310–cp315 bridges. Windows and Linux x86_64 have passed installed-wheel tests; Linux ARM64 has passed the interpreter/fingerprint matrix under QEMU user emulation and still needs an ARM cloud-instance acceptance test. The 52 profile templates and application header behavior are unchanged.

**0.2.6.post1** is a documentation-only post-release: bilingual usage, the complete profile catalogue and project links. Functional modules, profile data and native libraries are byte-identical to 0.2.6; only the version constant, package metadata and documentation change.

0.2.6 consolidates the accepted 0.2.5 candidates and corrects old Chromium recommended `priority` and `sec-ch-ua` brands/order. It includes Requests exception compatibility, CA-directory validation and H2 response, GOAWAY and push handling fixes from those candidates.

ECH GREASE extension 65037 is not emitted for the Chrome/Firefox/Tor templates where it is still missing. Safari macOS H2 SETTINGS `8:1` awaits validation against a real-device capture. `360_7_5` is a legacy template and may not negotiate with modern servers. Profiles are templates with shared engines in some cases; a public name is not a guarantee of a distinct fingerprint or complete fidelity to a current browser. A successful HTTP response alone does not validate the observed fingerprint.

This README targets the current scoped transport. Older documentation using `auto()`, `auto_headers`, `disable_h2`, a custom `alpn` argument to `enable()`, or `expected_h2_fingerprint()` describes APIs that are not exported by 0.2.9.

## 中文

`tls-profile` 为 Python Requests 提供 TLS ClientHello 和 HTTP/2 传输指纹。可以给现有 Requests 调用启用全局传输补丁，也可以在同一进程中用独立 Session 使用不同指纹。包内附带私有原生 TLS 扩展，继续使用环境中正常安装的 Requests 和 urllib3；标准 `ssl`、`_ssl` 保持原有行为。

### 安装与支持环境

```bash
python -m pip install --upgrade tls-profile
python -m pip install --upgrade "tls-profile[socks]"
```

第二条命令增加可选的 SOCKS 代理支持，HTTP/2 为默认依赖。

指定本版安装：`python -m pip install --upgrade "tls-profile==0.2.9"`。pip 会按系统和架构选择对应 wheel。

Linux glibc 2.28+ 扩大了 Rocky/Alma/RHEL 8、Ubuntu 20.04、Debian 11 等系统的兼容范围；仍需安装受支持的 CPython。CentOS 7、Amazon Linux 2 和 Alpine 不在本版支持范围。实际验收环境为 manylinux glibc 2.28 与较新 Ubuntu，并未逐个发行版验收。

| 平台 | 解释器 |
| --- | --- |
| macOS 11.0+ x86_64（Intel） | 常规 CPython 3.10–3.15 |
| macOS 11.0+ arm64（Apple Silicon） | 常规 CPython 3.10–3.15 |
| Windows x86_64 | 常规 CPython 3.10–3.15 |
| Linux x86_64，glibc 2.28+ | 常规 CPython 3.10–3.15 |
| Linux aarch64，glibc 2.28+（QEMU 已测，待真机验收） | 常规 CPython 3.10–3.15 |

依赖范围为 `requests>=2.31,<2.35`、`urllib3>=2.7,<2.9`、`h2>=4,<5`。每个平台 wheel 包含这六个 Python 版本的原生扩展。本版没有支持 PyPy、free-threaded CPython、Windows ARM64、32 位系统、musl/Alpine的原生 wheel。macOS 两种架构的实际测试系统为 15.8.2；11.0 为二进制部署目标，尚未运行验收。pip 根据 Python 解释器架构选择包，包括 Rosetta 下的 x86_64 Python。Safari/iOS profile 描述客户端指纹，不表示支持 iOS 主机。

### 1. 保留现有 Requests 调用

允许先导入 `ssl`、`urllib3` 或 `requests`，在需要使用指定指纹的请求之前调用 `enable()` 即可。

```python
import requests
import tls_profile

tls_profile.enable("chrome136")
try:
    with requests.Session() as session:
        response = session.get("https://tls.peet.ws/api/all", timeout=20)
        response.raise_for_status()
        data = response.json()
        print("JA4:", data["tls"]["ja4"])
        print("H2:", data.get("http2", {}).get("akamai_fingerprint"))
finally:
    tls_profile.disable()
```

普通 `requests.get()`、`requests.post()` 和 `requests.Session()` 请求都可以使用补丁，已有的标准 Requests Session 在发送 HTTPS 请求时升级传输层。请求头、User-Agent、Cookie、认证和业务构造请求的逻辑仍由业务控制，普通 HTTP 请求沿用 Requests 传输层。

全局补丁同一时间只有一个活动 profile。切换时先完成请求，读完或关闭响应并关闭 Session，再 `disable()`、`enable()`。不要在并发任务之间竞争切换全局 profile；需要多个指纹时使用独立 Session。

### 2. 独立 Session 与同进程多指纹

```python
import tls_profile

with tls_profile.Session("chrome136") as chrome, tls_profile.Session("firefox135") as firefox:
    for name, session in [("chrome136", chrome), ("firefox135", firefox)]:
        response = session.get("https://tls.peet.ws/api/all", timeout=20)
        response.raise_for_status()
        print(name, response.json()["tls"]["ja4"])
```

不同 Session 使用独立 Adapter、连接池和 TLS context。该模式不要叠加全局 `enable()`，已启用的全局补丁会接管 Adapter 的 profile。进程池 worker 可能复用，应在每个任务内部创建并关闭独立 Session，避免任务之间残留 profile。Windows 启动多进程时按标准用法加上 `if __name__ == "__main__":`。

### 3. 向现有 Requests Session 挂载 Adapter

```python
import requests
import tls_profile

with requests.Session() as session:
    session.mount("https://", tls_profile.Adapter("chrome136"))
    response = session.get("https://tls.peet.ws/api/all", timeout=20)
    response.raise_for_status()
    print(response.json()["tls"]["ja4"])
```

### 4. 查询推荐头，或显式选择应用

推荐头只告诉调用方该指纹建议使用哪些头；查询函数不会修改 Session 或请求。`recommended_headers()` 默认不包含 User-Agent，传入 `include_user_agent=True` 时加入可用的 UA 提示，52 个模板均有明确建议：24 个浏览器导航预设、9 个 HTTP 客户端示例、19 个最小 HTTP 示例。其中 32 个有 UA 提示；其余 20 个需要业务指定 UA，TLS 模板本身无法确定 HTTP 身份。使用 `header_hint_info(profile)` 查看来源与限制，详见[全部推荐头说明](https://github.com/CHNwangyu/tls-profile/blob/main/docs/HEADERS.md)。

```python
import tls_profile

print(tls_profile.header_hint_info("chrome136"))
print(tls_profile.user_agent_hint("chrome136"))
print(tls_profile.recommended_headers("chrome136"))
print(tls_profile.recommended_headers("chrome136", include_user_agent=True))
```

`Session(profile)` 默认保留 Requests 普通默认头，`enable()` 保留业务请求头。只有显式指定 `browser_headers=True`，才用推荐头和 UA 提示初始化 Session；单次请求传入的头优先于 Session 默认值。

```python
import tls_profile

with tls_profile.Session("chrome136", browser_headers=True) as session:
    response = session.get(
        "https://tls.peet.ws/api/all",
        headers={"User-Agent": "my-service/1.0", "X-Request-ID": "demo"},
        timeout=20,
    )
    response.raise_for_status()
    print(response.status_code)
```

只设置 UA 可以使用 `Session("chrome136", user_agent="my-service/1.0")`，`user_agent="profile"` 则选择提示值。推荐的 `Accept-Encoding` 会按当前环境安装的解码器过滤，安装可选的 Brotli/Zstandard 解码器后提示值可能变化。调用方应根据 API 请求或浏览器导航场景选择合适的头。

### 5. 代理与 Requests 常用参数

```python
import tls_profile

with tls_profile.Session("chrome136") as session:
    response = session.get(
        "https://tls.peet.ws/api/all",
        proxies={"https": "socks5h://127.0.0.1:1080"},
        timeout=(10, 30),
    )
    response.raise_for_status()
    print(response.json()["tls"]["ja4"])
```

代理需自行启动，SOCKS 需安装 `socks` extra。HTTP 代理使用 Requests 标准 `proxies` 参数，地址为 `http://host:port`。`params`、`json`、`data`、`cookies`、`auth`、`verify`、`cert`、`allow_redirects`、`stream` 等沿用 Requests 用法；流式响应使用完需关闭。声明 H2 的 profile 在服务器支持时协商 HTTP/2，否则使用 HTTP/1.1。异常按标准 `requests.exceptions.RequestException` 处理，H2 响应正文不完整时为 `ChunkedEncodingError`。

### 6. 查询指纹与补丁状态

```python
import tls_profile

profiles = tls_profile.available_profiles()  # 字典：公开名称 -> runtime engine
print(len(profiles))  # 52
for name, engine in sorted(profiles.items()):
    print(name, engine)

print(tls_profile.expected_ja4("chrome136"))
print(tls_profile.expected_h2("chrome136"))       # 原始 Akamai H2 指纹字符串
print(tls_profile.expected_h2_hash("chrome136"))  # 上述字符串的 MD5
print(tls_profile.active_profile())              # 全局补丁 profile 或 None
print(tls_profile.diagnostics())                 # 版本、路径、patched 状态
```

没有 H2 的 profile，`expected_h2()`、`expected_h2_hash()` 返回 `None`。`diagnostics()["patched"]` 只表示全局 Requests 补丁是否启用，仅用独立 Session 时仍为 `False`。预期值是包内基线，实际观测结果受服务端协商和请求路径影响。

### 主要 API 与传输选项

| API / 参数 | 含义 |
| --- | --- |
| `enable(profile, ...)` / `install(profile, ...)` | 启用全局 Requests 补丁，`install` 是别名，返回规范化的 profile 名称。 |
| `disable()` | 移除全局补丁，切换前需先完成并关闭活动请求。 |
| `Session(profile, ...)` | 使用指定 HTTPS 传输层的独立 Session，保留 Requests 用法。 |
| `Adapter(profile, ...)` | 挂载到已有 Session 的 `https://`。 |
| `browser_headers=False` | Session 参数，显式开启才应用推荐头。 |
| `user_agent=None` | Session 参数，字符串指定 UA，`"profile"` 选择提示值。 |
| `pool_connections`、`pool_maxsize`、`pool_block`、`max_retries` | Session/Adapter 的连接池和 Requests 重试配置。 |
| `tls_error_retry=True` | enable/Session/Adapter 的 TLS 重试选项，保持所选 profile。 |
| `legacy_server_connect=False` | 可选的旧式 TLS 服务端兼容开关，仅在需要时启用。 |
| `allow_unsafe_legacy_renegotiation=False` | 可选的旧式重协商兼容开关，仅在目标服务端要求时启用。 |
| `available_profiles()` | 查询完整公开名称及 engine 映射。 |
| `header_hint_info(profile)` | Return source URLs, snapshot hashes, example category and limitations / 返回来源、快照哈希、示例类型与限制。 |
| `user_agent_hint(profile)` / `recommended_headers(profile, include_user_agent=False)` | 查询 UA 与推荐头，不自动应用。 |
| `expected_ja4(profile)` / `expected_h2(profile)` / `expected_h2_hash(profile)` | 查询包内预期指纹值。 |
| `active_profile()` / `diagnostics()` / `runtime_info()` | 查询全局补丁和运行环境，`runtime_info()` 提供同一套诊断信息。 |
| `fallback_used(response)` / `fallback_reason(response)` | 0.2.9 中兼容返回 `False` / `None`，不能用来判断指纹是否完整匹配。 |

### 版本说明与边界

**0.2.9** 新增 macOS Intel/Apple Silicon 原生支持，每个 wheel 包含六个 CPython ABI 模块和 Darwin 私有库加载。五个平台共用全部 52 个指纹和推荐头；Windows/Linux 原生二进制、传输层及请求头功能代码与 0.2.8 一致。macOS 已验证六个 ABI 导入、Python 3.15 的 56 项传输测试及 52 个真实 HTTPS 指纹/请求头，并完成 Python 3.10 冒烟。

**0.2.8** 补齐全部模板的推荐头说明，新增 `header_hint_info()` 来源查询，修正按版本区分的压缩、Accept、Fetch 元数据与 Safari 26 iOS UA。仍由调用方显式启用；TLS 模板、传输与原生二进制和 0.2.7 相同。

**0.2.7**新增 Windows/Linux 常规 CPython 3.15 原生模块，Linux 原生库已按 glibc 2.28 重新构建，并新增 aarch64 wheel。三个包均包含 cp310–cp315 模块。Windows、Linux x86_64 已完成安装测试；Linux ARM64 的解释器及指纹矩阵已在 QEMU 用户态模拟下通过，仍需 ARM 云主机验收。52 个指纹模板及业务请求头处理规则保持一致。

**0.2.6.post1** 为文档修订版，补齐中英文用法、全部指纹目录和项目链接。功能模块、profile 数据和原生库与 0.2.6 逐字节一致，仅版本常量、包元数据及文档变化。

0.2.6 统一已验收的 0.2.5 候选，修复旧版 Chromium 推荐头的 `priority` 和 `sec-ch-ua` 品牌及顺序，并包含候选版本中 Requests 异常兼容、CA 目录校验、H2 正文、GOAWAY 和服务器推送处理等修复。

Chrome/Firefox/Tor 模板仍有 ECH GREASE（扩展 65037）缺失，Safari macOS 的 H2 SETTINGS `8:1` 尚待真机抓包核对。`360_7_5` 为历史模板，可能无法与现代服务器协商。部分公开名称共享底层 engine；profile 名称不保证指纹彼此不同，也不代表已完整复现对应最新版浏览器。HTTP 请求成功不能单独证明指纹匹配。

本文对应当前私有传输实现。旧文档中的 `auto()`、`auto_headers`、`disable_h2`、传给 `enable()` 的自定义 `alpn`、`expected_h2_fingerprint()` 等 API 不由 0.2.9 导出。

<a id="all-profiles"></a>

## All available profiles / 全部可用指纹（52）

These are the exact public names accepted by 0.2.9 on all supported platforms. Pass the public name to `enable()`, `Session()` or `Adapter()`. Names ending in `_auto` are fixed named templates, not automatic browser detection or updates.

以下为 0.2.9 所有支持平台均接受的全部公开名称，传给 `enable()`、`Session()` 或 `Adapter()` 即可。`_auto` 是模板名称的一部分，不会自动检测或更新浏览器。

| Family / 类别 | Profiles / 可用名称 |
| --- | --- |
| Chrome / Edge / 360 | `360_11`, `360_7_5`, `chrome110`, `chrome120`, `chrome136`, `chrome150`, `chrome158`, `edge99`, `edge101`, `edge157` |
| Firefox / Tor | `firefox120_auto`, `firefox133`, `firefox135`, `firefox144`, `firefox148`, `tor145` |
| Safari / iOS | `ios12_1`, `ios13`, `ios14`, `ios_app13`, `safari16_auto`, `safari180_ios`, `safari18_macos`, `safari26_macos`, `safari_ios26`, `safari_ios_18_0`, `safari_ios_26_0` |
| Android / OkHttp | `android11_okhttp`, `okhttp4_android_7`, `okhttp4_android_8`, `okhttp4_android_9`, `okhttp4_android_10` |
| App templates / 应用模板 | `mesh_android2`, `mesh_ios2`, `mms_ios` |
| Language clients / 语言客户端 | `dotnet8_openssl`, `go_net_http`, `java8_jsse`, `java17_jsse`, `node_h1`, `node_h2`, `python_stock` |
| TLS libraries / TLS 库 | `boringssl`, `curl_openssl`, `gnutls`, `mbedtls`, `openssl_1_0_2`, `openssl_1_1_1`, `rustls`, `wolfssl` |
| Windows Schannel | `windows_curl_schannel`, `windows_dotnet_schannel` |

The complete engine, TLS version, ALPN, expected JA4 and H2 values for every profile are in [PROFILES.md](https://github.com/CHNwangyu/tls-profile/blob/main/docs/PROFILES.md), [profiles.json](https://github.com/CHNwangyu/tls-profile/blob/main/docs/profiles.json) and [profiles.csv](https://github.com/CHNwangyu/tls-profile/blob/main/docs/profiles.csv).

每个 profile 对应的 engine、TLS 版本、ALPN、预期 JA4 和 H2 完整值见上述目录。列表从已发布 0.2.6 wheel 的 `PROFILES.txt` 与 `PROFILE_METADATA.json` 提取；`available_profiles()` 是运行时查询入口。
