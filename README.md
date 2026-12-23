# tls-profile 0.3.0

[中文](#中文) · [English](#english) · [55 个模板 / All profiles](#all-profiles) · [API](#api) · [Python 源码 / Source](https://github.com/CHNwangyu/tls-profile/tree/main/src/tls_profile) · [PyPI](https://pypi.org/project/tls-profile/)

**tls-profile 是为 Python 的 `requests` 库设计的 TLS 指纹补丁。** 无需修改 `requests` 源码或重写业务逻辑，就能为现有的 `requests.get()`、`requests.post()` 和 `requests.Session` 调用切换 TLS 指纹。

TLS 握手发生在发送 HTTP 请求头之前。即使更换了 `User-Agent`，服务端仍可能根据默认的握手特征识别客户端。启用补丁后，你可以通过内置或自定义模板调整 TLS 握手和 HTTP/2 设置。

**tls-profile is a patch for Python’s `requests` library that lets you select a TLS fingerprint.** Keep your existing `requests.get()`, `requests.post()` and `requests.Session` calls without editing the `requests` source code or rewriting your application logic.

The TLS handshake happens before the client sends HTTP headers. Even if you change the `User-Agent`, a server may still recognize the client by its default handshake. With the patch enabled, you can choose a built-in profile or define your own to configure the TLS handshake and HTTP/2 settings.

## 中文

[支持版本](#zh-support) · [安装](#zh-install) · [首次调用](#zh-quick) · [推荐请求头](#zh-headers) · [自定义配置](#zh-config) · [更多用法](#zh-more)

<a id="zh-support"></a>

### 1. 支持版本

| 环境 | 支持范围 |
| --- | --- |
| 常规 64 位 CPython | 3.10–3.14、3.15.0–3.15.3 |
| Windows | x86_64 |
| Linux | x86_64、aarch64，glibc ≥ 2.17 |
| macOS | Intel、Apple Silicon，部署目标 11.0 |
| `requests` | `>=2.30,<2.35` |
| urllib3 | `>=2.0.2,<2.9` |
| h2 | `>=4,<5` |
| 内置模板 | [55 个](#all-profiles) |

**Python 3.15** 需要匹配补丁版本的原生模块。五个平台的安装包均包含 3.15.0 至 3.15.3 对应的模块。

在 CentOS 7 或 Ubuntu 18.04 上，请使用支持 SSL 的 Python 和 pip 20.3+。不支持 PyPy、自由线程 CPython、32 位、Windows ARM64 或 Alpine/musl。iOS 是模板名称，不是可安装平台。

<a id="zh-install"></a>

### 2. 安装

```bash
python -m pip install --upgrade "tls-profile==0.3.0"
```

HTTP/2 已包含。需要 SOCKS 时使用 `python -m pip install -U "tls-profile[socks]==0.3.0"`。

[Python 源码](https://github.com/CHNwangyu/tls-profile/tree/main/src/tls_profile)采用 [Apache-2.0](LICENSE) 许可。官方 wheel 包含运行所需的原生二进制组件，项目自有的原生修改保留专有许可。详见[组件和许可声明](NOTICE)与[本地开发说明](docs/DEVELOPMENT.md)。

<a id="zh-quick"></a>

### 3. 最简单的一次调用

在第一次 HTTPS 请求前启用模板，再用 `headers=` 把推荐请求头和 UA 一起发出去。

```python
import requests
import tls_profile as tp

tp.enable("chrome136")
headers = tp.recommended_headers("chrome136")  # 包含 User-Agent
response = requests.get("https://example.com/", headers=headers, timeout=10)
print(response.status_code)
tp.disable()
```

应用启动时调用一次 `tp.enable()`，退出时用 `tp.disable()` 恢复。普通 HTTP 仍由 `requests` 处理，标准库 `ssl` 不受影响。全局补丁同一时间只使用一个模板；并发使用多个模板请选[独立会话](#zh-more)。

<a id="zh-headers"></a>

### 4. 推荐请求头与 User-Agent

`tp.enable()` 不会自动设置请求头。`tp.recommended_headers()` 每次返回一个新字典，下面的用法可以单独使用，也可以组合参数。

```python
import tls_profile as tp

# 获取完整推荐头，默认包含 UA（如有）
tp.recommended_headers("chrome136")

# 指定平台
tp.recommended_headers("chrome136", platform="linux")

# 单独获取 UA
tp.recommended_headers("chrome136").get("User-Agent")

# 不包含推荐 UA
tp.recommended_headers("chrome136", include_user_agent=False)

# 查看模板支持的平台
tp.profile_info("chrome136")["platforms"]

# 请求 API，使用 Accept: */* 并省略页面导航字段
tp.recommended_headers("chrome136", request_kind="api")

# 直接打开网页（浏览器模板的默认场景）
tp.recommended_headers("chrome136", request_kind="navigation")

# 设置首选语言
tp.recommended_headers("chrome136", accept_language="zh-CN,zh;q=0.9")

# 使用自己的 UA
tp.recommended_headers("chrome136", user_agent="my-service/1")

# 省略 Chromium 的 sec-ch-ua 系列字段
tp.recommended_headers("chrome136", include_client_hints=False)
```

`platform` 只改变 HTTP 请求头，不改变 TLS 模板。`include_user_agent=False` 只从返回的字典中省略推荐 UA，`requests` 仍会沿用会话或应用设置的 UA。显式传入的 `user_agent` 优先。

```python
import tls_profile as tp

with tp.Session("chrome136") as session:
    # 为整个会话设置默认请求头
    session.headers.update(tp.recommended_headers("chrome136", platform="linux"))
    print(session.get("https://example.com/", timeout=10).status_code)
```

单次请求的 `headers=` 优先于会话中的同名字段。参见[会话请求头示例](docs/MIGRATION_0.3.md)。

55 个模板都有[推荐头示例](docs/header_examples.json)。其中 39 个提供共 85 种模板与平台的 UA 组合，另外 16 个没有固定 UA。Cookie、鉴权和 Origin 由应用设置。详见[请求头来源与适用范围](docs/HEADERS.md)。

<a id="zh-config"></a>

### 5. 自定义配置

只用一个入口 `tp.enable(config)`。`base` 是唯一必填项，填[固定模板名](#all-profiles)。例如，想保留 Chrome 136 的 TLS 设置、只使用 HTTP/1.1，可以缩小 ALPN 范围：

```python
import requests
import tls_profile as tp

config = {"base": "chrome136", "alpn": ["http/1.1"]}
tp.enable(config)
print(tp.diagnostics()["custom_config"])
print(requests.get("https://example.com/", timeout=10).status_code)
tp.disable()
```

从文件加载时，用 `json.load(f)` 读取 UTF-8 JSON，传入解析后的字典。也可以直接从安装包取一份完整模板：

```python
import json
from importlib.resources import files
import tls_profile as tp

catalog = json.loads(files(tp).joinpath("TLS_TEMPLATES.json").read_text(encoding="utf-8"))
config = catalog["chrome136"]
tp.enable(config)
print(tp.diagnostics()["active_profile"])
tp.disable()
```

| 可配置项 | 常用字段 |
| --- | --- |
| TLS 版本与协议 | `tls_min`、`tls_max`、`alpn` 只能在基础模板范围内收窄。 |
| 算法与顺序 | `cipher_suites`、`supported_groups`、`key_share_groups`、`signature_algorithms` |
| 扩展 | `extension_order`、`permute_extensions`、`padding_bytes`、`certificate_compression` |
| HTTP/2 | 支持 h2 的模板可设置 `http2.settings`、`window_increment`、`header_order`、`initial_stream_id` 等子字段。 |

省略的字段继承基础模板，`http2` 逐项合并，数组整体替换。未知字段或不兼容的组合会抛出 `ValueError`。`custom_config` 只显示配置的基础名称、TLS 范围及 ALPN；实际协商结果取决于连接。

[字段说明](docs/TLS_TEMPLATE.md) · [完整 chrome136](docs/chrome136.json) · [自定义 JSON 示例](docs/TLS_TEMPLATE.json) · [JSON Schema](docs/TLS_TEMPLATE.schema.json) · [全部模板 JSON](docs/TLS_TEMPLATES.json)

<a id="zh-more"></a>

### 6. 更多用法

**独立会话。** 不调用全局 `enable()`，每个会话使用独立的连接池和模板。

```python
import tls_profile as tp

with tp.Session("chrome136") as chrome, tp.Session("firefox135") as firefox:
    for session in (chrome, firefox):
        print(session.get("https://example.com/", timeout=10).status_code)
```

**复用 `requests` 会话。** 已有 `requests.Session` 时，把适配器挂到 HTTPS 前缀：

```python
import requests
import tls_profile as tp

with requests.Session() as session:
    session.mount("https://", tp.Adapter("chrome136"))
    print(session.get("https://example.com/", timeout=10).status_code)
```

**每次启用时随机选择。** `enable("random")` 返回实际选中的名称。一次启用期间，所有请求沿用该模板。随机池包含 20 个浏览器模板，选择时会跳过上次启用的 JA4 参考值。

```python
import tls_profile as tp

name = tp.enable("random")
print(name, tp.profile_info(name)["ja4"])
tp.disable()
```

**查看本地模板与全局状态。** 独立会话不会让 `patched` 变为 `True`。模板参考值与真实连接的测量值可能不同。

```python
import tls_profile as tp

print(len(tp.available_profiles()))
info = tp.profile_info("chrome136")
print(info["ja3"], info["ja4"], info["h2"], info["h2_hash"])
state = tp.diagnostics()
print(state["patched"], state["active_profile"])
```

`params`、`json`、`data`、`cookies`、`auth`、`verify`、`cert`、`timeout`、`stream` 和 `proxies` 仍传给 `requests`。使用 SOCKS 时可传 `proxies={"https": "socks5h://127.0.0.1:1080"}`，需先启动代理并安装 SOCKS 依赖。切换全局模板前先完成请求、关闭流式响应和会话，再调用 `disable()`。

[8 个公开入口与传输选项](#api) · [旧版 TLS 重协商](#legacy-tls) · [全部指纹](#all-profiles)

## English

[Supported versions](#en-support) · [Install](#en-install) · [First request](#en-quick) · [Recommended headers](#en-headers) · [Custom profiles](#en-config) · [More examples](#en-more)

<a id="en-support"></a>

### 1. Supported versions

| Environment | Supported versions and platforms |
| --- | --- |
| Regular 64-bit CPython | 3.10–3.14 and 3.15.0–3.15.3 |
| Windows | x86_64 |
| Linux | x86_64 and aarch64, glibc ≥ 2.17 |
| macOS | Intel and Apple Silicon, target 11.0 |
| `requests` | `>=2.30,<2.35` |
| urllib3 | `>=2.0.2,<2.9` |
| h2 | `>=4,<5` |
| Built-in profiles | [55](#all-profiles) |

**Python 3.15** requires a native extension matching the exact patch version. All five wheels include separate extensions for 3.15.0 through 3.15.3.

On CentOS 7 and Ubuntu 18.04, use a supported Python with working SSL and pip 20.3+. PyPy, free-threaded CPython, 32-bit systems, Windows ARM64 and Alpine/musl are unsupported. iOS profiles describe clients; the package does not run on iOS.

<a id="en-install"></a>

### 2. Install

```bash
python -m pip install --upgrade "tls-profile==0.3.0"
```

HTTP/2 is included. For SOCKS support, use `python -m pip install -U "tls-profile[socks]==0.3.0"`.

The project’s [Python source](https://github.com/CHNwangyu/tls-profile/tree/main/src/tls_profile) is licensed under [Apache-2.0](LICENSE). Official wheels include the required native binaries. Project-specific native modifications remain proprietary. See [component notices](NOTICE) and [local development](docs/DEVELOPMENT.md#english).

<a id="en-quick"></a>

### 3. Make one request

Enable the profile before your first HTTPS request. Pass `headers=` to send the recommended headers, including the User-Agent.

```python
import requests
import tls_profile as tp

tp.enable("chrome136")
headers = tp.recommended_headers("chrome136")  # Includes User-Agent
response = requests.get("https://example.com/", headers=headers, timeout=10)
print(response.status_code)
tp.disable()
```

Call `tp.enable()` once at startup and `tp.disable()` at shutdown. Plain HTTP still uses the usual `requests` transport. Python's standard `ssl` module is unaffected. The global patch uses one profile at a time. For concurrent profiles, use [independent sessions](#en-more).

<a id="en-headers"></a>

### 4. Recommended headers and User-Agent

`tp.enable()` leaves headers unchanged. Each call to `tp.recommended_headers()` returns a new dictionary. Use the examples individually or combine the options.

```python
import tls_profile as tp

# Get all recommended headers, including the UA when available
tp.recommended_headers("chrome136")

# Choose a platform
tp.recommended_headers("chrome136", platform="linux")

# Get only the UA
tp.recommended_headers("chrome136").get("User-Agent")

# Omit the suggested UA
tp.recommended_headers("chrome136", include_user_agent=False)

# List supported platforms
tp.profile_info("chrome136")["platforms"]

# Call an API with Accept: */* and no navigation headers
tp.recommended_headers("chrome136", request_kind="api")

# Open a page directly (the browser default)
tp.recommended_headers("chrome136", request_kind="navigation")

# Set the preferred language
tp.recommended_headers("chrome136", accept_language="zh-CN,zh;q=0.9")

# Supply your own UA
tp.recommended_headers("chrome136", user_agent="my-service/1")

# Omit Chromium sec-ch-ua headers
tp.recommended_headers("chrome136", include_client_hints=False)
```

`platform` changes only HTTP headers, not the TLS profile. `include_user_agent=False` omits the suggested UA from the dictionary. The session or application UA still applies. An explicit `user_agent` takes precedence.

```python
import tls_profile as tp

with tp.Session("chrome136") as session:
    # Set default headers for the session
    session.headers.update(tp.recommended_headers("chrome136", platform="linux"))
    print(session.get("https://example.com/", timeout=10).status_code)
```

Per-request `headers=` override session defaults with the same name. See [session header examples](docs/MIGRATION_0.3.md).

All 55 profiles have [header examples](docs/header_examples.json). Of these, 39 provide 85 profile/platform UA combinations. The other 16 have no suggested UA. Your application supplies cookies, authorization and origin information. See [header options and sources](docs/HEADERS.md).

<a id="en-config"></a>

### 5. Custom configuration

Pass a dictionary to `tp.enable(config)`. Only `base` is required. Choose a [fixed profile name](#all-profiles). To keep the Chrome 136 TLS settings but use only HTTP/1.1, narrow the ALPN list:

```python
import requests
import tls_profile as tp

config = {"base": "chrome136", "alpn": ["http/1.1"]}
tp.enable(config)
print(tp.diagnostics()["custom_config"])
print(requests.get("https://example.com/", timeout=10).status_code)
tp.disable()
```

For a local UTF-8 JSON file, pass the dictionary returned by `json.load(f)`. You can also load a complete profile from the installed package:

```python
import json
from importlib.resources import files
import tls_profile as tp

catalog = json.loads(files(tp).joinpath("TLS_TEMPLATES.json").read_text(encoding="utf-8"))
config = catalog["chrome136"]
tp.enable(config)
print(tp.diagnostics()["active_profile"])
tp.disable()
```

| Setting | Common fields |
| --- | --- |
| TLS versions and protocols | `tls_min`, `tls_max` and `alpn` can narrow the range of the base profile. |
| Algorithms and order | `cipher_suites`, `supported_groups`, `key_share_groups`, `signature_algorithms` |
| Extensions | `extension_order`, `permute_extensions`, `padding_bytes`, `certificate_compression` |
| HTTP/2 | On h2 profiles, set `settings`, `window_increment`, `header_order` or `initial_stream_id` inside `http2`. |

Omitted fields inherit from the base. Fields inside `http2` merge individually. Arrays replace the entire list. Unknown fields and incompatible combinations raise `ValueError`. `custom_config` reports the configured base, TLS bounds and ALPN list. Negotiated values depend on the connection.

[Field guide](docs/TLS_TEMPLATE.md#english) · [Full chrome136](docs/chrome136.json) · [Custom JSON example](docs/TLS_TEMPLATE.json) · [JSON Schema](docs/TLS_TEMPLATE.schema.json) · [All templates](docs/TLS_TEMPLATES.json)

<a id="en-more"></a>

### 6. More examples

**Independent sessions.** Each session has its own connection pools and profile. No global `enable()` call is needed.

```python
import tls_profile as tp

with tp.Session("chrome136") as chrome, tp.Session("firefox135") as firefox:
    for session in (chrome, firefox):
        print(session.get("https://example.com/", timeout=10).status_code)
```

**Existing `requests` session.** Mount the adapter on the HTTPS prefix:

```python
import requests
import tls_profile as tp

with requests.Session() as session:
    session.mount("https://", tp.Adapter("chrome136"))
    print(session.get("https://example.com/", timeout=10).status_code)
```

**Random selection per activation.** `enable("random")` returns the selected name. All requests use that profile until the next activation or `disable()`. The pool contains 20 browser profiles and skips the previous activation's JA4 baseline.

```python
import tls_profile as tp

name = tp.enable("random")
print(name, tp.profile_info(name)["ja4"])
tp.disable()
```

**Inspect profiles and patch state.** Independent sessions do not set `patched` to `True`. Profile values are references and can differ from live measurements.

```python
import tls_profile as tp

print(len(tp.available_profiles()))
info = tp.profile_info("chrome136")
print(info["ja3"], info["ja4"], info["h2"], info["h2_hash"])
state = tp.diagnostics()
print(state["patched"], state["active_profile"])
```

Pass `params`, `json`, `data`, `cookies`, `auth`, `verify`, `cert`, `timeout`, `stream` and `proxies` to `requests` as usual. For example, `proxies={"https": "socks5h://127.0.0.1:1080"}` requires the SOCKS extra and a running proxy. Before switching global profiles, finish requests, close streamed responses and sessions, then call `disable()`.

[8 public entry points and transport options](#api) · [Legacy TLS renegotiation](#legacy-tls) · [All profiles](#all-profiles)

<a id="migration"></a>
<a id="api"></a>

## API · 0.3.0

| 入口 / Entry point | 中文 | English |
| --- | --- | --- |
| `tp.enable(profile)` | 全局启用，返回实际基础模板名 | Enable globally and return the selected base name. |
| `tp.disable()` | 移除全局补丁 | Remove the global patch. |
| `tp.recommended_headers(profile)` | 生成推荐请求头和可用的 UA | Build a header dictionary with a UA when available. |
| `tp.Session(profile)` | 创建独立会话 | Create an independent `requests` session. |
| `tp.Adapter(profile)` | 挂载到已有会话 | Mount a transport adapter on an existing session. |
| `tp.available_profiles()` | 列出模板名与引擎的对应关系 | Map public names to engines. |
| `tp.profile_info(profile)` | 查询模板参考值与 UA 平台 | Read profile baselines and available UA platforms. |
| `tp.diagnostics()` | 查询全局补丁状态和依赖版本 | Inspect the global patch and runtime versions. |

只有 `enable` 接受 `"random"` 或配置字典，其他需要模板的入口均传固定名称。`Session` 与 `Adapter` 的连接池选项为 `pool_connections`、`pool_maxsize`、`pool_block` 和 `max_retries`。

Only `enable` accepts `"random"` or a dictionary. Other calls that take a profile require a fixed name. `Session` and `Adapter` accept the pool and retry options listed above.

| 布尔参数 / Boolean keyword | `enable` | `Session` / `Adapter` |
| --- | --- | --- |
| `tls_error_retry` | `False` | `True` |
| `legacy_server_connect` | `False` | `False` |
| `allow_unsafe_legacy_renegotiation` | `False` | `False` |

这三个参数单独传给方法，不能放入 JSON。请传布尔值；字符串 `"false"` 会触发 `ValueError`。额外重试会回退可定位的正文，跳过一次性流。

Pass these flags as separate Python keywords, outside the JSON template. Use real booleans; `"false"` raises `ValueError`. Extra retries rewind seekable bodies and skip one-shot streams.

<a id="legacy-tls"></a>

### 旧版 TLS 重协商 / Legacy TLS renegotiation

重协商是指在同一条 TLS 连接上再次握手。下面两项是**兼容例外**，默认均为 `False`，即 tls-profile 不主动放宽底层 TLS 库的检查。它们不控制 TLS 版本范围，也不控制证书校验。

| 选项 / Option | 适用范围 | Scope |
| --- | --- | --- |
| `legacy_server_connect` | 客户端与未声明支持安全重协商的旧服务器通信，检查可能在首次握手时就发生。 | Client connections to legacy servers that do not signal secure renegotiation. The check can occur during the initial handshake. |
| `allow_unsafe_legacy_renegotiation` | 底层 TLS 库对不安全重协商的更宽泛例外，与上一项在客户端场景有重叠。 | A broader exception for unsafe legacy renegotiation in the TLS library. Its client-side scope overlaps with the first option. |

**为什么默认关闭？** 旧版重协商没有把新握手与原连接可靠地绑定。中间人可能让服务器把先前注入的数据误当成客户端请求的一部分（[CVE-2009-3555](https://www.cve.org/CVERecord?id=CVE-2009-3555)）。[RFC 5746](https://www.rfc-editor.org/rfc/rfc5746.html) 通过绑定前后两次握手修复了这个问题。

遇到 `UNSAFE_LEGACY_RENEGOTIATION_DISABLED` 时，请检查实际终止 HTTPS 连接的服务器、反向代理或负载均衡器。更新其 TLS 实现，使 TLS 1.2 支持安全重协商，或使用已移除重协商的 [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html)。

**Why are both options off by default?** Renegotiation performs another handshake on an existing connection. Older implementations did not securely bind the two handshakes. As a result, a server could mistake data injected by an intermediary for part of the client's request (CVE-2009-3555). RFC 5746 fixes this by binding the handshakes together.

With both options set to `False`, tls-profile leaves the TLS library’s safeguards in place. Neither option selects a TLS version or controls certificate verification. If you see `UNSAFE_LEGACY_RENEGOTIATION_DISABLED`, check the HTTPS endpoint, including any reverse proxy or load balancer that terminates TLS. Update it to support RFC 5746 for TLS 1.2 or use TLS 1.3, which removed renegotiation.

<a id="all-profiles"></a>

## 全部 55 个指纹 / All 55 profiles · 0.3.0

将下列名称传给 `enable()`、`Session()` 或 `Adapter()`。`_auto` 是固定名称的一部分，不会自动检测浏览器。使用 `httpx_h1` 和 `httpx_h2` 无需安装 HTTPX。

Pass any name below to `enable()`, `Session()` or `Adapter()`. The `_auto` suffix is part of a fixed name and does not detect your browser. The `httpx_h1` and `httpx_h2` profiles do not require HTTPX.

| Family / 类别 | Profiles / 可用名称 |
| --- | --- |
| Chrome / Edge / 360 | `360_11`, `360_7_5`, `chrome110`, `chrome120`, `chrome136`, `chrome150`, `chrome158`, `edge99`, `edge101`, `edge157` |
| Firefox / Tor | `firefox120_auto`, `firefox133`, `firefox135`, `firefox144`, `firefox148`, `tor145` |
| Safari / iOS | `ios12_1`, `ios13`, `ios14`, `ios_app13`, `safari16_auto`, `safari180_ios`, `safari18_macos`, `safari26_macos`, `safari_ios26`, `safari_ios_18_0`, `safari_ios_26_0` |
| Android / OkHttp | `android11_okhttp`, `okhttp4_android_7`, `okhttp4_android_8`, `okhttp4_android_9`, `okhttp4_android_10` |
| App templates / 应用模板 | `mesh_android2`, `mesh_ios2`, `mms_ios` |
| Language clients / 语言客户端 | `dotnet8_openssl`, `go_net_http`, `java8_jsse`, `java17_jsse`, `node_h1`, `node_h2`, `python_stock`, `requests_313`, `httpx_h1`, `httpx_h2` |
| TLS libraries / TLS 库 | `boringssl`, `curl_openssl`, `gnutls`, `mbedtls`, `openssl_1_0_2`, `openssl_1_1_1`, `rustls`, `wolfssl` |
| Windows Schannel | `windows_curl_schannel`, `windows_dotnet_schannel` |

[指纹参考值 / Fingerprint values](docs/PROFILES.md) · [JSON](docs/profiles.json) · [CSV](docs/profiles.csv) · [完整配置 / Full configurations](docs/TLS_TEMPLATES.json)

不同名称可能共享引擎或参考值。JA3 为带域名 SNI 的首次完整握手样本；扩展顺序可变时只代表一次采样。ECH GREASE 不加密 SNI。Safari macOS 的 H2 设置 `8:1` 仍待真机核对，`360_7_5` 可能无法连接现代服务器。

Profiles may share engines or baselines. JA3 represents one initial full handshake with DNS SNI; extension order can vary. ECH GREASE does not encrypt SNI. Safari macOS H2 setting `8:1` still needs device verification. The legacy `360_7_5` profile may fail against modern servers.

[中文](#中文) · [English](#english) · [PyPI](https://pypi.org/project/tls-profile/)
