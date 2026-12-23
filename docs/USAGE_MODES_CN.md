# tls-profile 0.3.1 实际使用方法

## 方法 1：保留原有 `requests` 调用

第一次 HTTPS 请求前启用模板，用 `headers=` 发送推荐请求头和 UA。

```python
import requests
import tls_profile as tp

tp.enable("chrome136")
headers = tp.recommended_headers("chrome136")  # 包含 User-Agent
response = requests.get("https://example.com/", headers=headers, timeout=10)
print(response.status_code)
tp.disable()
```

`tp.enable()` 影响当前进程中使用默认 `requests` 适配器的 HTTPS 请求，不会自动替换应用的请求头或 Cookie。应用启动时启用一次即可，退出时调用 `tp.disable()`。

全局补丁一次只能使用一个模板。直接切换到另一个固定模板会抛出 `RuntimeError`。切换前先完成请求、读完或关闭流式响应、关闭会话，再调用 `tp.disable()`。`tp.disable()` 只等待适配器的 `send` 返回，不会等待读完流式正文。不要在 `send` 的回调中调用 `tp.disable()`。多个任务需要不同模板时，请用独立会话。

### 自定义 TLS 模板

[完全自定义示范（不填 `base`）](https://github.com/CHNwangyu/tls-profile/blob/main/docs/TLS_TEMPLATE.md#standalone) · [下载 standalone.json](https://raw.githubusercontent.com/CHNwangyu/tls-profile/main/docs/standalone.json) · [每个字段的取值与默认值](https://github.com/CHNwangyu/tls-profile/blob/main/docs/JSON_FIELDS.md)

只有 `tp.enable(config)` 接受非空配置字典。省略 `base` 使用独立配置，返回可选标签 `name`（默认为 `custom`）。要继承模板，传入 `{"base":"chrome136"}` 或加上覆盖字段，返回基础模板名。`base` 和 `name` 不能同时填写。下面的例子只使用 TLS 1.3，指定两个密码套件，并从三个支持的组中选择两个用于首次密钥共享：

```python
import tls_profile as tp

config = {
    "name": "my-client",
    "tls_min": "1.3",
    "cipher_suites": [4865, 4866],
    "supported_groups": [29, 23, 24],
    "key_share_groups": [29, 23]
}
tp.enable(config)
print(tp.diagnostics()["active_profile"])
tp.disable()
```

独立配置支持 27 个传输字段和可选标签 `name`，其中 `http2` 包含 9 个子字段。缺省值见包内 `TLS_DEFAULTS.json`。套件、签名、支持组、密钥共享和证书压缩可以混用名称与编号，例如 `{"supported_groups":["X25519",23],"certificate_compression":["brotli",1]}`。支持的名称见 JSON Schema；名称区分大小写，同一编号不能重复。从文件读取时用 `json.load(f)` 解析 UTF-8 JSON，再传入字典。`tp.profile_info(profile)` 始终返回基础模板的参考值。要查看当前启用的配置摘要，请用 `tp.diagnostics()["custom_config"]`。

安装包内含 `TLS_DEFAULTS.json`、`TLS_TEMPLATE.schema.json`、`TLS_TEMPLATE.json` 和 `chrome136.json`。也可以从 `TLS_TEMPLATES.json` 中读取任意一个完整模板：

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

### 每次启用时随机选一个模板

`enable("random")` 从 Chrome、Edge、Firefox、Safari 的 20 个模板中选一个，返回实际名称。`diagnostics()["active_profile"]` 也显示这个名称。随机选择发生在调用 `enable` 时。受补丁影响的 HTTPS 请求沿用本次选择，应用设置的请求头保持原样。

```python
import tls_profile as tp

first = tp.enable("random")
print(first, tp.profile_info(first)["ja4"])
second = tp.enable("random")
print(second, tp.diagnostics()["active_profile"])
tp.disable()
```

20 个名称对应 14 种 JA4 参考值。每次随机选择都会排除上次启用的 JA4 参考值，包括同值的其他名称。同一进程中即使先 `disable()` 再随机启用也会排除上一次；隔次可能重复。这里比较的是模板基线，不是网络实测值。

再次随机启用前，先完成请求并读完或关闭流式响应。发送过程中尝试切换会抛出 `RuntimeError`。`"random"` 仅供 `enable` 使用，不是第 56 个模板。查询模板信息、获取推荐头或创建独立会话时，传入实际名称。并发任务请使用各自的独立会话。

## 方法 2：同一进程使用多个模板

每个 `tp.Session` 都有独立的适配器、连接池和 TLS 上下文，无需启用全局补丁。

```python
import tls_profile as tp

with tp.Session("chrome136") as chrome, tp.Session("firefox135") as firefox:
    for session in (chrome, firefox):
        print(session.get("https://example.com/", timeout=10).status_code)
```

已有 `requests.Session` 时，只需给 HTTPS 挂载适配器。显式挂载的适配器保留自己的模板。

```python
import requests
import tls_profile as tp

with requests.Session() as session:
    session.mount("https://", tp.Adapter("chrome136"))
    print(session.get("https://example.com/", timeout=10).status_code)
```

## 方法 3：在进程池中复用工作进程

同一个工作进程可能连续执行不同模板的任务。每个任务创建并关闭自己的会话，`max_workers` 按负载设置。Windows 下请保留主入口判断，并将代码保存为 Python 脚本运行。

```python
from concurrent.futures import ProcessPoolExecutor
import tls_profile as tp


def fetch(profile):
    with tp.Session(profile) as session:
        return session.get("https://example.com/", timeout=10).status_code


if __name__ == "__main__":
    profiles = ["chrome136", "firefox135", "chrome136"]
    with ProcessPoolExecutor(max_workers=1) as pool:
        print(list(pool.map(fetch, profiles)))
```

## 推荐请求头与 User-Agent

`tp.recommended_headers()` 返回新字典。以下用法可以单独使用，也可以组合参数。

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

55 个模板都有推荐头。39 个模板共提供 85 种模板与平台的 UA 组合，另外 16 个没有推荐 UA，调用 `.get("User-Agent")` 会返回 `None`。`platform` 只改变 HTTP 请求头。`include_user_agent=False` 不会删除 `requests` 的默认 UA，显式指定的 `user_agent` 优先。

```python
import tls_profile as tp

with tp.Session("chrome136") as session:
    # 为整个会话设置默认请求头
    session.headers.update(tp.recommended_headers("chrome136", platform="linux"))
    print(session.get("https://example.com/", timeout=10).status_code)
```

单次请求的 `headers=` 优先于会话中的同名字段。只改 UA 时直接设置 `session.headers["User-Agent"]`。需要按推荐顺序初始化时，可在尚未写入业务请求头的新会话中先调用 `session.headers.clear()`，再调用 `session.headers.update(headers)`。

## 查询模板与补丁状态

```python
import tls_profile as tp

print(len(tp.available_profiles()))  # 55
info = tp.profile_info("chrome136")
print(info["ja3"], info["ja4"], info["h2"], info["h2_hash"])
print(info["engine"], info["alpn"], info["tls_min"], info["tls_max"], info["platforms"])
state = tp.diagnostics()
print(state["patched"], state["active_profile"])
```

`tp.profile_info(profile)` 返回包内参考值，不能用来判断当前连接协商了什么协议。55 个模板都有 `ja4`，36 个提供 `ja3` 样本，34 个提供 HTTP/2 参考串 `h2` 及其 MD5 摘要 `h2_hash`。未提供的值为 `None`。

## 诊断当前进程

下面的示例只读取当前状态，不建立连接。

```python
import tls_profile as tp

state = tp.diagnostics()
patched = state["patched"]
print("global patch active:", patched)
print(state["native_openssl"])
print(state["native_profile_control"])
```

- `patched` 和 `active_profile` 只描述全局补丁。即使 `active_profile` 是 `None`，独立会话仍可使用自己的 TLS 模板。
- `state["native_openssl"]["loaded"]` 和 `state["native_profile_control"]["loaded"]` 只表示对应原生组件是否已经加载。
- 使用字典启用时，`custom_config` 返回 `base`、`tls_min`、`tls_max` 和 `alpn` 的副本。独立模式的 `base` 为 `None`，另列 `name`；如复用完整的历史策略，会显示 `native_policy="historical"`。使用固定名称、随机选择或未启用时，该字段为 `None`。

## 旧版 TLS 重协商

重协商是在同一条 TLS 连接上再次握手。以下两个兼容选项在 `enable`、`Session` 和 `Adapter` 中都默认为 `False`，保留底层 TLS 库的安全检查。它们不负责选择 TLS 版本，也不影响证书校验。

- `legacy_server_connect` 涉及客户端与未声明支持安全重协商的旧服务器之间的连接。即使应用没有请求重协商，首次握手时也可能触发检查。
- `allow_unsafe_legacy_renegotiation` 是底层 TLS 库针对不安全重协商的更宽泛例外。它和前一项在客户端场景有重叠。

**漏洞简介。** 旧版重协商未将新握手与原连接可靠地绑定，服务器可能将中间人注入的数据误当成客户端请求的一部分（[CVE-2009-3555](https://www.cve.org/CVERecord?id=CVE-2009-3555)）。[RFC 5746](https://www.rfc-editor.org/rfc/rfc5746.html) 通过绑定前后两次握手修复了这个问题。

**遇到 `UNSAFE_LEGACY_RENEGOTIATION_DISABLED` 时**，请确认 HTTPS 连接由源站、反向代理还是负载均衡器终止。更新该节点的 TLS 实现，使 TLS 1.2 支持安全重协商，或使用已移除重协商的 [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html)。

## 证书与响应处理

**证书。** `verify` 可以指向 CA 文件或 OpenSSL 哈希目录（其中证书文件名形如 `<subject_hash>.0`）。显式指定目录后，库不会回退到默认 CA 证书包。CA 文件、客户端证书或密钥路径不存在时，报错沿用 `requests` 的 `OSError` 格式。使用 `requests` 2.30 或 2.31 的旧接口时，连接池也会按 CA 和客户端证书配置区分。

**响应异常。** 对于 HTTP/2 响应，正文短于 `Content-Length` 时，读取正文会抛出 `requests.exceptions.ChunkedEncodingError`。正文超过声明长度也属于协议错误，若在适配器发送阶段检测到，可能抛出 `requests.exceptions.ConnectionError`。应用可以用 `requests.RequestException` 统一处理。

**HTTP/2 连接。** 库会拒绝服务端推送，只读取当前请求流的响应头和数据。收到正常的 `GOAWAY` 后，已被服务器接受的流可以完成，连接随后停止复用。收到完整响应后的 `RST_STREAM(NO_ERROR)` 不会丢弃已收到的响应。

**压缩。** `tp.recommended_headers(profile)` 根据当前 urllib3 可用的解码器生成 `Accept-Encoding`。如需 Brotli 或 Zstandard，请安装与当前 Python 和 urllib3 版本匹配的解码器。应用显式传入的 `Accept-Encoding` 保持原值。

**旧模板。** `360_7_5` 使用旧密码套件，可能无法连接现代 TLS 服务器。

<a id="retry"></a>

## 连接重试

`tls_error_retry` 控制额外的连接重试。全局补丁默认关闭，独立会话和适配器默认开启。它与 urllib3 的 `max_retries` 相互独立。

| 入口 | `tls_error_retry` 默认值 | `max_retries` |
| --- | --- | --- |
| `tp.enable(profile)` | `False` | 沿用原有适配器的配置，不能传给 `enable` |
| `tp.Session(profile)`、`tp.Adapter(profile)` | `True` | 默认为 `0` |

内置 HTTPS 连接池在直连、HTTP CONNECT 和 SOCKS 场景下使用相同的重试规则：

- 仅 `GET`、`HEAD`、`OPTIONS`、`TRACE` 在收到响应头前遇到特定错误时，最多额外重试一次。典型错误包括连接重置、管道断开、意外 EOF 和 `BAD_EXTENSION`。
- 如果请求有正文，正文必须能重放。可定位的文件会回到本次发送前的位置，不能回退的生成器不会重放。读取流式响应时发生的错误也不会触发这次重试。
- 要排查第一次连接失败的原因，独立会话或适配器可同时指定 `tls_error_retry=False, max_retries=0`。使用全局补丁时，还需检查原有适配器的 `max_retries`。

显式挂载的 `tp.Adapter` 保留自己的设置。使用自定义连接池的第三方代理管理器可能有自己的重试策略。若应用已经提供 `SSLContext`，库优先保留它，此类连接不保证采用指定的 TLS 模板。
