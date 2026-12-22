# tls-profile 0.3.0

[中文](#中文) · [English](#english) · [55 个模板 / All profiles](#all-profiles) · [API](#api) · [Python 源码 / Source](https://github.com/CHNwangyu/tls-profile/tree/main/src/tls_profile) · [PyPI](https://pypi.org/project/tls-profile/)

为 Python Requests 的 HTTPS 请求选择 TLS 和 HTTP/2 模板，保留现有的 `requests.get()`、`post()` 和 `Session` 调用。

Choose TLS and HTTP/2 profiles for HTTPS requests without rewriting your Python Requests calls.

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
| Requests | `>=2.30,<2.35` |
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

在第一次 HTTPS 请求前调用 `enable()`。可以先导入 Requests，原有请求写法不变。

```python
import requests
import tls_profile as tp

tp.enable("chrome136")
try:
    response = requests.get("https://example.com/", timeout=10)
    print(response.status_code)
finally:
    tp.disable()
```

应用启动时启用一次即可，退出时用 `disable()` 恢复。普通 HTTP 仍走 Requests 原来的传输方式，标准库 `ssl` 不受影响。全局补丁同一时间只使用一个模板；并发使用多个模板请选[独立会话](#zh-more)。

<a id="zh-headers"></a>

### 4. 推荐请求头与 User-Agent

`enable()` 不会替你设置请求头。`recommended_headers()` 返回一份新字典；只想查看 UA 就读 `headers.get("User-Agent")`，需要应用时再传 `headers=`。有推荐 UA 时，返回值默认包含它。

```python
import requests
import tls_profile as tp

name = "chrome136"
headers = tp.recommended_headers(name)
print(headers.get("User-Agent"))

tp.enable(name)
try:
    response = requests.get("https://example.com/", headers=headers, timeout=10)
    print(response.status_code)
finally:
    tp.disable()
```

**按平台、语言和场景选择请求头。** 先查询模板支持的平台，再用 `session.headers.update(headers)` 设置会话默认头。单次请求的同名字段优先。

```python
import tls_profile as tp

name = "chrome136"
print(tp.profile_info(name)["platforms"])
headers = tp.recommended_headers(
    name,
    platform="linux",
    request_kind="api",
    accept_language="zh-CN,zh;q=0.9",
)
with tp.Session(name) as session:
    session.headers.update(headers)
    print(session.get("https://example.com/", timeout=10).status_code)
```

| 需要什么 | `recommended_headers()` 参数 |
| --- | --- |
| 选择 UA 平台 | `platform="linux"` 等，以 `profile_info(name)["platforms"]` 为准。只改变 HTTP 请求头，不改变 TLS 模板。 |
| 接口请求或页面导航 | `request_kind="api"` 使用 `Accept: */*`，省略导航字段；浏览器页面用 `"navigation"`。 |
| 设置语言 | `accept_language="zh-CN,zh;q=0.9"` |
| 保留业务 UA | `include_user_agent=False` 省略建议 UA；也可用 `user_agent="my-service/1"` 显式指定。 |
| 省略 Chromium 客户端提示 | `include_client_hints=False` |

55 个模板都有[推荐头示例](docs/header_examples.json)。其中 39 个提供共 85 种模板与平台的 UA 组合，其余 16 个没有固定 UA。Cookie、鉴权、Origin 等由应用决定。详见[请求头来源与适用范围](docs/HEADERS.md)。

<a id="zh-config"></a>

### 5. 自定义配置

只用一个入口 `tp.enable(config)`。`base` 是唯一必填项，填[固定模板名](#all-profiles)。例如，想保留 Chrome 136 的 TLS 设置、只使用 HTTP/1.1，可以缩小 ALPN 范围：

```python
import requests
import tls_profile as tp

config = {
    "base": "chrome136",
    "tls_min": "1.2",
    "tls_max": "1.3",
    "alpn": ["http/1.1"],
}
tp.enable(config)
try:
    print(tp.diagnostics()["custom_config"])
    print(requests.get("https://example.com/", timeout=10).status_code)
finally:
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
try:
    print(tp.diagnostics()["active_profile"])
finally:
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

**复用 Requests 会话。** 已有 `requests.Session` 时，把适配器挂到 HTTPS 前缀：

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
try:
    print(name, tp.profile_info(name)["ja4"])
finally:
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

`params`、`json`、`data`、`cookies`、`auth`、`verify`、`cert`、`timeout`、`stream` 和 `proxies` 仍传给 Requests。使用 SOCKS 时可传 `proxies={"https": "socks5h://127.0.0.1:1080"}`，需先启动代理并安装 SOCKS 依赖。切换全局模板前先完成请求、关闭流式响应和会话，再调用 `disable()`。

[8 个公开入口与传输选项](#api) · [全部指纹](#all-profiles)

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
| Requests | `>=2.30,<2.35` |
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

Call `enable()` before the first HTTPS request. You can import Requests first and keep your existing calls.

```python
import requests
import tls_profile as tp

tp.enable("chrome136")
try:
    response = requests.get("https://example.com/", timeout=10)
    print(response.status_code)
finally:
    tp.disable()
```

In an application, enable the patch once at startup and call `disable()` at shutdown. Plain HTTP uses the usual Requests transport. Python's standard `ssl` module is unaffected. The global patch uses one profile at a time. For concurrent profiles, use [independent sessions](#en-more).

<a id="en-headers"></a>

### 4. Recommended headers and User-Agent

`enable()` leaves headers to your application. `recommended_headers()` returns a new dictionary. Read `headers.get("User-Agent")` for the UA alone, or pass `headers=` to apply the suggestions. The dictionary includes a suggested UA when available.

```python
import requests
import tls_profile as tp

name = "chrome136"
headers = tp.recommended_headers(name)
print(headers.get("User-Agent"))

tp.enable(name)
try:
    response = requests.get("https://example.com/", headers=headers, timeout=10)
    print(response.status_code)
finally:
    tp.disable()
```

**Choose the platform, language and request type.** Look up the supported platforms, then set session defaults with `session.headers.update(headers)`. Request headers override session headers with the same name.

```python
import tls_profile as tp

name = "chrome136"
print(tp.profile_info(name)["platforms"])
headers = tp.recommended_headers(
    name,
    platform="linux",
    request_kind="api",
    accept_language="zh-CN,zh;q=0.9",
)
with tp.Session(name) as session:
    session.headers.update(headers)
    print(session.get("https://example.com/", timeout=10).status_code)
```

| Goal | `recommended_headers()` options |
| --- | --- |
| Choose a UA platform | Use `platform="linux"` or another entry from `profile_info(name)["platforms"]`. This changes HTTP headers only. |
| Call an API or load a page | `request_kind="api"` sets `Accept: */*` and omits navigation fields. Use `"navigation"` for a browser page. |
| Choose a language | `accept_language="zh-CN,zh;q=0.9"` |
| Keep your UA | Omit the suggestion with `include_user_agent=False`, or set `user_agent="my-service/1"` explicitly. |
| Omit Chromium client hints | `include_client_hints=False` |

All 55 profiles have [header examples](docs/header_examples.json). Of these, 39 provide 85 profile/platform UA combinations. The other 16 have no suggested UA. Your application supplies cookies, authorization and origin information. See [header options and sources](docs/HEADERS.md).

<a id="en-config"></a>

### 5. Custom configuration

Pass a dictionary to `tp.enable(config)`. Only `base` is required. Choose a [fixed profile name](#all-profiles). To keep the Chrome 136 TLS settings but use only HTTP/1.1, narrow the ALPN list:

```python
import requests
import tls_profile as tp

config = {
    "base": "chrome136",
    "tls_min": "1.2",
    "tls_max": "1.3",
    "alpn": ["http/1.1"],
}
tp.enable(config)
try:
    print(tp.diagnostics()["custom_config"])
    print(requests.get("https://example.com/", timeout=10).status_code)
finally:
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
try:
    print(tp.diagnostics()["active_profile"])
finally:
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

**Existing Requests session.** Mount the adapter on the HTTPS prefix:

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
try:
    print(name, tp.profile_info(name)["ja4"])
finally:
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

Pass `params`, `json`, `data`, `cookies`, `auth`, `verify`, `cert`, `timeout`, `stream` and `proxies` to Requests as usual. For example, `proxies={"https": "socks5h://127.0.0.1:1080"}` requires the SOCKS extra and a running proxy. Before switching global profiles, finish requests, close streamed responses and sessions, then call `disable()`.

[8 public entry points and transport options](#api) · [All profiles](#all-profiles)

<a id="migration"></a>
<a id="api"></a>

## API · 0.3.0

| 入口 / Entry point | 中文 | English |
| --- | --- | --- |
| `tp.enable(profile)` | 全局启用，返回实际基础模板名 | Enable globally and return the selected base name. |
| `tp.disable()` | 移除全局补丁 | Remove the global patch. |
| `tp.recommended_headers(profile)` | 生成推荐请求头和可用的 UA | Build a header dictionary with a UA when available. |
| `tp.Session(profile)` | 创建独立会话 | Create an independent Requests session. |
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
