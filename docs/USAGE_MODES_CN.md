# tls-profile 0.3.0 实际使用方法

以下代码使用 8 个公开入口。仅给 Requests 更换传输时，用 `enable()` 和 `disable()` 即可。需要并行使用多个模板时用独立 `Session`，已有会话可挂载 `Adapter`。

## 方法 1：保留原有 requests 调用

可以先导入 requests、ssl、urllib3，再启用 profile：

```python
import requests
import tls_profile

tls_profile.enable("chrome136")
try:
    with requests.Session() as session:
        response = session.get("https://tls.peet.ws/api/all", timeout=20)
        response.raise_for_status()
        data = response.json()
        print(data["tls"]["ja4"])
finally:
    tls_profile.disable()
```

`enable()` 修改当前进程中的 requests HTTPAdapter 传输入口，因此会影响
该进程中其他普通 requests HTTPS 请求。默认保留业务 headers、Cookie、
User-Agent 等，但不能将其描述成完全不修改 requests 行为。

全局补丁启用期间只能选择一个 profile。直接指定另一个固定 profile 会抛
RuntimeError。可以在请求任务结束后先调用 `disable()`，再启用另一个
profile；`disable()` 等待的是请求 send 阶段，不能当成所有流式响应已读完的证明。
不要在多个并发任务之间竞争切换全局 profile。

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
try:
    print(tp.diagnostics()["active_profile"])
    # 原有 requests 调用放在这里
finally:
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
try:
    print(tp.diagnostics()["active_profile"])
finally:
    tp.disable()
```

### 每次启用时随机选一个模板

`enable("random")` 从 Chrome、Edge、Firefox、Safari 的 20 个模板中选一个，返回实际名称。`diagnostics()["active_profile"]` 也显示这个名称。同一次启用期间所有普通 Requests 请求沿用该选择，业务请求头保持原样。

```python
import tls_profile as tp

try:
    first = tp.enable("random")
    print(first, tp.profile_info(first)["ja4"])
    second = tp.enable("random")
    print(second, tp.diagnostics()["active_profile"])
finally:
    tp.disable()
```

20 个名称对应 14 种 JA4 参考值。每次随机选择都会排除上次启用的 JA4 参考值，包括同值的其他名称。同一进程中即使先 `disable()` 再随机启用也会排除上一次；隔次可能重复。这里比较的是模板基线，不是网络实测值。

再次随机启用前，先完成请求并读完或关闭流式响应。发送过程中尝试切换会抛出 `RuntimeError`。`"random"` 仅供 `enable` 使用，不是第 56 个模板。查询模板信息、获取推荐头或创建独立会话时，传入实际名称。并发任务请使用各自的独立会话。

## 方法 2：同一进程同时使用多个 profile

不启用全局补丁，分别创建独立 Session：

```python
import tls_profile

with tls_profile.Session("chrome136") as chrome:
    with tls_profile.Session("firefox135") as firefox:
        for session in (chrome, firefox):
            response = session.get("https://tls.peet.ws/api/all", timeout=20)
            response.raise_for_status()
            print(response.json()["tls"]["ja4"])
```

每个 Session 使用独立 Adapter、连接池和 TLS context。如果同时启用全局
`enable()`，显式挂载的 tls_profile.Adapter 仍保留原 profile；需要多个 profile 时使用
本节的独立 Session 方式，不要叠加全局补丁。

已有 Session 也可以通过 `session.mount("https://", tls_profile.Adapter(profile))`
显式配置。

## 方法 3：进程池允许 worker 复用

ProcessPoolExecutor 的 max_workers 是最大 worker 数，不提供一个任务
独占一个进程的保证。`max_workers=len(profiles)` 不能作为 profile 隔离方案，
也不需要要求 worker 数大于等于 profile 数。

推荐在每个任务中创建并关闭独立 Session，worker 数按实际负载设置：

```python
from concurrent.futures import ProcessPoolExecutor


def fetch(profile):
    import tls_profile

    with tls_profile.Session(profile) as session:
        response = session.get("https://tls.peet.ws/api/all", timeout=20)
        response.raise_for_status()
        data = response.json()
        return {
            "profile": profile,
            "ja4": data["tls"]["ja4"],
            "h2": (data.get("http2") or {}).get("akamai_fingerprint"),
        }


if __name__ == "__main__":
    profiles = ["chrome136", "firefox135", "chrome136"]
    with ProcessPoolExecutor(max_workers=1) as pool:
        print(list(pool.map(fetch, profiles)))
```

单个 worker 会依次执行多个不同 profile 的任务。Windows 下保留
`if __name__ == "__main__":` 入口保护。

如果业务必须保留普通 requests 调用，可以在每个串行任务中配对使用
`enable(profile)` / `try ... finally: disable()`，并在任务结束前关闭 Session
和流式响应。并发任务使用独立 Session。

## 请求头与指纹查询

`enable()` 和 `Session()` 沿用 Requests 的请求头。`recommended_headers()` 返回新字典，默认包含模板可提供的 UA。传 `include_user_agent=False` 可省略推荐 UA，用 `headers.get("User-Agent")` 可单独读取 UA。需要时传给单次请求的 `headers=`，或更新 `session.headers`。单次请求传入的同名字段优先。

```python
import tls_profile as tp

name = "chrome136"
print(tp.profile_info(name)["platforms"])
headers = tp.recommended_headers(name, platform="linux", request_kind="api")
with tp.Session(name) as session:
    response = session.get("https://example.com/", headers=headers, timeout=20)
    response.raise_for_status()
```

55 个模板都有推荐头。39 个模板共提供 85 种模板与平台的 UA 组合；另外 16 个模板需要调用方自行指定 UA。

`Session` 只配置传输。原先传入构造函数的请求头选项需迁移到 `recommended_headers()`。只想改 UA 时可直接设置 `session.headers["User-Agent"]`。在新会话初始化时，先 `session.headers.clear()` 再 `session.headers.update(headers)` 可保留建议的普通头顺序，已有业务头的会话请勿清空。

`request_kind="api"` 适合普通接口请求，省略导航专用字段。还可用 `platform` 选择平台、`accept_language` 指定偏好语言、`user_agent` 传入自定义 UA、`include_client_hints=False` 省略 Chromium UA-CH。这些选项只影响请求头示例。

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

响应体读取中连接中断时，传输层将底层错误转换成 urllib3 ProtocolError，
Requests 的读取接口继而抛出 ChunkedEncodingError。可用
`except requests.RequestException` 捕获。连接建立阶段与读响应体阶段的异常
类型不要求相同。正确包装异常并不能单独证明故障来自服务端。

```python
import tls_profile

state = tls_profile.diagnostics()
patched = state["patched"]
print("global patch active:", patched)
print(state["native_openssl"])
print(state["native_profile_control"])
```

未启用全局补丁时，独立 `Session(profile)` 仍可使用私有 TLS 引擎；
`state["active_profile"] is None` 不表示当前进程所有请求都使用系统 TLS。
patched 和 active_profile 来自同一次状态读取；native loaded 表示模块已加载，不表示全局补丁已启用。

旧服务端兼容选项 `legacy_server_connect` 和
`allow_unsafe_legacy_renegotiation` 默认均为 False，按目标服务端需要显式开启。


## 证书与响应处理

`verify` 支持 CA 文件及 OpenSSL 哈希 CA 目录（证书命名为 `<subject_hash>.0`）；
显式目录不会回退到默认 CA bundle。缺失的 CA、客户端证书、密钥路径遵循
Requests 的 `OSError` 文案。Requests 2.30、2.31 的旧连接接口也按每次请求的
CA/客户端证书配置区分连接池，避免复用另一套信任配置。

HTTP/2 推送在本地拒绝，主响应仅接收所属 stream 的头部和数据，保留 profile
原有 SETTINGS。响应体中断或长度不符会转换为 Requests 可捕获的异常；读取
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
