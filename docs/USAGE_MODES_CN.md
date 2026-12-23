# tls-profile 0.3.0 实际使用方法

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

全局补丁一次只能使用一个模板。直接切换到另一个固定模板会抛出 `RuntimeError`。切换前先完成请求、读完或关闭流式响应、关闭会话，再调用 `tp.disable()`。它只等待请求发送阶段结束。多个任务需要不同模板时，请用独立会话。

### 自定义 TLS 模板

仅 `tp.enable(config)` 接收字典，返回基础名称。只填 `base` 即可继承全部设置。下面的例子限制 TLS 1.3 的套件，并在支持的三个组中选择两个首发：

```python
import tls_profile as tp

config = {
    "base": "chrome136",
    "tls_min": "1.3",
    "cipher_suites": [4865, 4866],
    "supported_groups": [29, 23, 24],
    "key_share_groups": [29, 23]
}
tp.enable(config)
print(tp.diagnostics()["active_profile"])
tp.disable()
```

字典支持 28 个顶层字段，其中 `http2` 含 9 个子字段（包括 initial_stream_id）。扩展排序、扩展开关和 HTTP/2 帧参数可单独修改；`profile_info` 仍显示基础值。旧配置至少需要 v2 原生库。配套 v3 原生库支持自动填充（`"padding_bytes": "auto"`）、证书压缩、扩展乱序和 HTTP/2 父流。安装包内含 `TLS_TEMPLATE.schema.json`、`TLS_TEMPLATE.json` 和 `chrome136.json`。也可直接读取库内 55 份完整配置：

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

`enable("random")` 从 Chrome、Edge、Firefox、Safari 的 20 个模板中选一个，返回实际名称。`diagnostics()["active_profile"]` 也显示这个名称。同一次启用期间所有普通 `requests` 请求沿用该选择，业务请求头保持原样。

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

`profile_info()` 返回包内基线，不代表真实协商结果。`ja3` 为首次完整握手的参考串，扩展顺序可变时只代表一份样本。`h2` 是 Akamai 原始设置串，`h2_hash` 是它的 MD5；没有 H2 时均为 `None`。

## 异常与诊断

响应体读取中连接中断时，传输层将底层错误转换成 `urllib3.exceptions.ProtocolError`，`requests` 再抛出 `requests.exceptions.ChunkedEncodingError`。可通过 `requests.RequestException` 统一捕获请求异常。连接建立和读取正文时的异常类型可能不同。

```python
import tls_profile as tp

state = tp.diagnostics()
patched = state["patched"]
print("global patch active:", patched)
print(state["native_openssl"])
print(state["native_profile_control"])
```

未启用全局补丁时，独立 `Session(profile)` 仍可使用私有 TLS 引擎；
`state["active_profile"] is None` 不表示当前进程所有请求都使用系统 TLS。
patched 和 active_profile 来自同一次状态读取；native loaded 表示模块已加载，不表示全局补丁已启用。

## 旧版 TLS 重协商

重协商是在同一条 TLS 连接上再次握手。以下两个兼容选项在 `enable`、`Session` 和 `Adapter` 中都默认为 `False`，保留底层 TLS 库的安全检查。它们不负责选择 TLS 版本，也不影响证书校验。

- `legacy_server_connect` 涉及客户端与未声明支持安全重协商的旧服务器之间的连接。即使应用没有请求重协商，首次握手时也可能触发检查。
- `allow_unsafe_legacy_renegotiation` 是底层 TLS 库针对不安全重协商的更宽泛例外。它和前一项在客户端场景有重叠。

**漏洞简介。** 旧版重协商未将新握手与原连接可靠地绑定，服务器可能将中间人注入的数据误当成客户端请求的一部分（[CVE-2009-3555](https://www.cve.org/CVERecord?id=CVE-2009-3555)）。[RFC 5746](https://www.rfc-editor.org/rfc/rfc5746.html) 通过绑定前后两次握手修复了这个问题。

**遇到 `UNSAFE_LEGACY_RENEGOTIATION_DISABLED` 时**，请确认 HTTPS 连接由源站、反向代理还是负载均衡器终止。更新该节点的 TLS 实现，使 TLS 1.2 支持安全重协商，或使用已移除重协商的 [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html)。

## 证书与响应处理

`verify` 支持 CA 文件及 OpenSSL 哈希 CA 目录（证书命名为 `<subject_hash>.0`）；
显式目录不会回退到默认 CA bundle。缺失的 CA、客户端证书、密钥路径遵循
`requests` 的 `OSError` 文案。`requests` 2.30、2.31 的旧连接接口也按每次请求的
CA/客户端证书配置区分连接池，避免复用另一套信任配置。

HTTP/2 推送在本地拒绝，主响应仅接收所属 stream 的头部和数据，保留 profile
原有 SETTINGS。响应体中断或长度不符会转换为 `requests` 可捕获的异常；读取
阶段可捕获 `requests.exceptions.ChunkedEncodingError`，统一处理也可以捕获
`requests.RequestException`。
正常 GOAWAY 允许已被服务器接受的流完成，连接随后退出复用；完整响应后的
`RST_STREAM(NO_ERROR)` 不会丢弃响应。

`recommended_headers()` 仅推荐当前 urllib3 能解码的压缩算法。需要 Brotli 或
Zstandard 时，安装 `brotli` / `backports.zstd`（Python 3.14 可使用标准库 zstd）。
业务自己传入的 `Accept-Encoding` 保持原值。

`360_7_5` 保留用于历史兼容，其旧密码套件可能无法连接现代 TLS 服务端。


字典启用时 `tp.diagnostics()["custom_config"]` 返回独立摘要，含 base、tls_min、tls_max 和 alpn。固定名称、随机选择及未启用状态返回 None。摘要表示全局配置，并非单次请求的协商结果。

## 连接重试

三个入口的 tls_error_retry、legacy_server_connect 和 allow_unsafe_legacy_renegotiation 只接受 True 或 False，传入字符串、数字或 None 会抛 ValueError。

业务已有的 SSLContext 优先保留，此类连接不保证应用指定指纹。不要在 send 回调内调用 disable()。

全局 enable() 默认 tls_error_retry=False，遵循业务原有 max_retries；独立 Session/Adapter 默认 True。
额外重试会将可定位文件回退到起始位置，不重放不可定位的生成器。
在直连、HTTP CONNECT、SOCKS 的内置 HTTPS pool 中，GET/HEAD/OPTIONS/TRACE
遇到可识别的 EOF、连接重置、BrokenPipe 或 BAD_EXTENSION 异常时，
最多额外尝试一次；失败继续抛出，POST/PUT/PATCH/DELETE 不做这次补偿重试。
此行为只覆盖发送到收到响应头之前的异常，不会重放已返回响应后的流式正文读取。
SOCKS 与直连共用该机制。`max_retries` 是 urllib3 的独立重试策略；
要观察未经重试的连接错误，需同时设置 `tls_error_retry=False, max_retries=0`。
全局入口使用 `tls_profile.enable("chrome136", tls_error_retry=False)`。
显式 Session/Adapter 保持自己的选项；并发调用通过 ContextVar 隔离。
自定义第三方 proxy manager 若保留自有 pool，则仍由它控制重试。

HTTP/2 正文少于 Content-Length 时抛 `requests.exceptions.ChunkedEncodingError`；
正文超出声明长度属于协议错误，目前抛 `requests.exceptions.ConnectionError`。
后者不会使用负数 IncompleteRead，也不会伪装成成功截断的正文。
