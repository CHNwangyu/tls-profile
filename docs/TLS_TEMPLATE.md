# 自定义配置 / Custom configuration · 0.3.1

[返回首页](../README.md#zh-config) · [完整独立示例](#standalone) · [字段与取值](JSON_FIELDS.md) · [English](#english) · [完整 chrome136](chrome136.json) · [全部 55 份](../src/tls_profile/TLS_TEMPLATES.json) · [JSON Schema](TLS_TEMPLATE.schema.json) · [继承示例](TLS_TEMPLATE.json)

只需 `tp.enable(config)` 一个入口，传入非空字典。用 `json.load(f)` 读取 UTF-8 文件，或用 `json.loads(text)` 解析字符串。不要直接传文件名、JSON 字符串或整个模板集合。

| 模式 | 示例 | 缺省字段 | 返回值 |
| --- | --- | --- | --- |
| 独立配置 | `{"tls_min":"1.3"}` | [通用默认值](../src/tls_profile/TLS_DEFAULTS.json) | `"custom"` |
| 独立配置并命名 | `{"name":"my-client","alpn":["http/1.1"]}` | 同上 | `"my-client"` |
| 继承配置 | `{"base":"chrome136","alpn":["http/1.1"]}` | 指定的内置模板 | `"chrome136"` |

独立模式下可以只写需要改动的字段，也可以填写全部 27 个传输字段和 `http2` 的 9 个子字段。`name` 只用于标识，不会注册新模板。不要同时填写 `name` 和 `base`。省略 `base` 才表示独立模式，`null`、空字符串和不存在的名称都会报错。

Pass one non-empty dictionary to `tp.enable(config)`. Omit `base` for standalone settings, or include it to inherit a preset. Parse the JSON first with `json.load(f)` or `json.loads(text)`.

<a id="examples"></a>

## 读取配置 / Load a configuration

<a id="standalone"></a>

### 完全自定义：从 JSON 发出请求 / Standalone JSON to HTTPS

[下载 standalone.json](https://raw.githubusercontent.com/CHNwangyu/tls-profile/main/docs/standalone.json) · [在 GitHub 查看 / View JSON](standalone.json) · [逐字段查值 / Field reference](JSON_FIELDS.md) · [算法名称与编号 / Names and IDs](JSON_FIELDS.md#ids)

把 [standalone.json](standalone.json) 存到运行 Python 的**当前工作目录**。这是仓库中的示例文件，需单独下载。它写全了 27 个传输字段（含 `http2`）和 9 个 HTTP/2 子字段，另加一个 `name`，没有 `base`。日常使用只写需要改的字段就行。

Save [standalone.json](standalone.json) in your **working directory**. This repository example explicitly sets all 27 transport fields (including `http2`), the nine HTTP/2 subfields and an optional label. It needs no preset. You can omit fields to use their defaults.

```python
import json
import requests
import tls_profile as tp

with open("standalone.json", encoding="utf-8") as f:
    config = json.load(f)

print(tp.enable(config))                         # demo-client
print(tp.diagnostics()["custom_config"]["base"])  # None
response = requests.get("https://example.com/", timeout=10)
print(response.status_code)
tp.disable()
```

本例提供 TLS 1.2 和 1.3，优先使用 HTTP/2，也接受 HTTP/1.1。`"msap"` 指定 HTTP/2 伪头顺序：`:method`、`:scheme`、`:authority`、`:path`。`[4, 1048576]` 是每条流的初始窗口；`983041` 是连接窗口的**增量**，加上初始的 65535 后也是 1 MiB。应用请求头照常通过 `requests.get(..., headers=...)` 传入。

This client offers TLS 1.2 and 1.3, preferring HTTP/2 with HTTP/1.1 fallback. On h2, `"msap"` orders the pseudo-headers as method, scheme, authority, path. Setting 4 sets a 1 MiB stream window; the connection starts at 65,535 bytes and grows by 983,041 to reach 1 MiB. Pass application headers to `requests` as usual.

<details>
<summary>展开完整 JSON / Show the full JSON</summary>

```json
{
  "name": "demo-client",
  "tls_min": "1.2",
  "tls_max": "1.3",
  "alpn": ["h2", "http/1.1"],
  "cipher_suites": [
    "TLS_AES_128_GCM_SHA256", 4866, 4867,
    "ECDHE-RSA-AES128-GCM-SHA256", "ECDHE-ECDSA-AES128-GCM-SHA256",
    49200, 49196
  ],
  "supported_groups": ["X25519", "P-256", "P-384"],
  "key_share_groups": ["X25519", "P-256"],
  "signature_algorithms": [
    "ecdsa_secp256r1_sha256", "rsa_pss_rsae_sha256",
    "ecdsa_secp384r1_sha384", "rsa_pss_rsae_sha384",
    "rsa_pss_rsae_sha512", "ed25519", "rsa_pkcs1_sha256"
  ],
  "extension_order": [0, 10, 11, 13, 16, 5, 23, 43, 45, 51, 27, 65281],
  "point_formats": [0],
  "grease_extensions": [],
  "grease_extension_lengths": [],
  "grease_version": "auto",
  "permute_extensions": false,
  "ech_grease": false,
  "ech_grease_size": null,
  "alps": null,
  "certificate_compression": ["zlib", "brotli"],
  "padding_bytes": "auto",
  "session_ticket": false,
  "status_request": true,
  "signed_certificate_timestamp": false,
  "psk_key_exchange_modes": true,
  "extended_master_secret": true,
  "encrypt_then_mac": true,
  "renegotiation_info": true,
  "native_extensions": [],
  "http2": {
    "settings": [[1, 4096], [2, 0], [4, 1048576], [5, 16384], [6, 65536]],
    "window_increment": 983041,
    "header_order": "msap",
    "priority_weight": null,
    "priority_exclusive": false,
    "priority_depends_on": 0,
    "initial_stream_id": 1,
    "priority_tree": [],
    "firefox_headers": false
  }
}
```

</details>

**实测 / Verified with 0.3.1** — Windows x64 · CPython 3.15.2 · requests 2.34.2 · urllib3 2.8.1

- 运行上面的代码，依次输出 `demo-client`、`None`、`200`。`None` 表示没有继承模板。`diagnostics()` 显示的是配置摘要，协商结果要看服务端记录。
- 同一文件在开启证书校验的本机 HTTPS 测试中，TLS 1.2、1.3 分别配合 h2 和 HTTP/1.1，四种组合都返回 200。两次 h2 请求均在服务端核对了 SETTINGS、窗口增量、流号 1 和伪头顺序 `msap`。
- The example printed `demo-client`, `None` and `200`. Diagnostics describe the configuration, not the negotiated protocol. A local HTTPS server with certificate verification on the client confirmed all four TLS/HTTP combinations and checked the h2 settings, window increment, first stream ID and pseudo-header order.

### 只填写部分字段 / Set a few fields

将下列内容存为 `client.json`。此示例只用 TLS 1.3，支持 HTTP/2 和 HTTP/1.1。 / Save as `client.json`. This example requires TLS 1.3 and offers HTTP/2 and HTTP/1.1.

```json
{
  "name": "my-client",
  "tls_min": "1.3",
  "alpn": ["h2", "http/1.1"],
  "cipher_suites": ["TLS_AES_128_GCM_SHA256", 4866, 4867],
  "supported_groups": ["X25519", "P-256", 24],
  "key_share_groups": ["X25519"],
  "certificate_compression": ["brotli", "zlib", "zstd"],
  "http2": {"settings": [[2, 0], [6, 65536]]}
}
```

```python
import json
import tls_profile as tp

with open("client.json", encoding="utf-8") as f:
    config = json.load(f)

print(tp.enable(config))  # my-client
print(tp.diagnostics()["custom_config"])
tp.disable()
```

### 从安装包读取独立配置 / Load the bundled standalone configuration

安装包内含 JSON Schema、精简示例和完整模板。可以用 `importlib.resources` 离线读取，无需修改安装目录。

The wheel includes the schema, a minimal example and the full profiles. Read them with `importlib.resources` without editing the installed files.

```python
import json
from importlib.resources import files
import tls_profile as tp

assets = files(tp)
config = json.loads(assets.joinpath("TLS_DEFAULTS.json").read_text(encoding="utf-8"))
tp.enable(config)
print(tp.diagnostics()["custom_config"])
tp.disable()
```

### 从本地文件启用 / Use a file

从仓库根目录运行下面的示例，或将[配置文件](chrome136.json)保存为当前工作目录下的 `docs/chrome136.json`。

Run from the repository root or save the [example](chrome136.json) as `docs/chrome136.json` relative to your working directory.

```python
import json
from pathlib import Path
import tls_profile as tp

with Path("docs/chrome136.json").open(encoding="utf-8") as f:
    config = json.load(f)

tp.enable(config)
print(tp.diagnostics()["active_profile"])
tp.disable()
```

### 从库内任选一份 / Copy a built-in template

```python
import json
from importlib.resources import files
import tls_profile as tp

catalog = json.loads(files(tp).joinpath("TLS_TEMPLATES.json").read_text(encoding="utf-8"))
config = catalog["chrome136"]
config["padding_bytes"] = 32
config["http2"]["header_order"] = "msap"
tp.enable(config)
print(tp.diagnostics()["active_profile"])
tp.disable()
```

也可以只写差异：`{"base":"chrome136","padding_bytes":32,"http2":{"header_order":"msap"}}`。省略字段从基础模板继承。`http2` 的子字段也可单独覆盖；所有数组按整组替换。`docs/chrome136.json` 是完整内置配置，`docs/TLS_TEMPLATE.json` 是改变握手的示例。从 `TLS_TEMPLATES.json` 读取时，请按模板名选取单个对象。

## 配置参考 / Configuration reference

[所有字段、默认值及限制 / All fields and defaults](JSON_FIELDS.md) · [HTTP/2 SETTINGS](JSON_FIELDS.md#settings) · [常见错误 / Common mistakes](JSON_FIELDS.md#mistakes)

### 配置怎样生效 / Runtime behavior

省略 `base` 时，库读取 `TLS_DEFAULTS.json`，默认 TLS 1.2–1.3，优先协商 h2，其次 HTTP/1.1。省略的套件和密钥组会适配 TLS 范围；省略 `http2` 且未声明 h2 时，不加载 HTTP/2 参数。显式传入的冲突字段会报错。例如只用 TLS 1.3 时可直接写 `{"tls_min":"1.3"}`；如果还提供套件列表，该列表只能包含 TLS 1.3 适用的值。

填写 `base` 时，库从 `TLS_TEMPLATES.json` 读取基础模板。两种模式都会合并设置，检查类型、范围、字段组合和原生能力，生成不可变快照。配置通过校验后才替换活动补丁。它作用于当前进程的普通 `requests` HTTPS 请求；已有自定义 SSLContext 的适配器保留应用自身的上下文。

- TLS：创建连接池的 SSL 上下文时，Python 用 ctypes 把快照传给私有原生库。v1 传套件、组、签名与顺序，v2 传扩展开关等，按需调用 v3 处理压缩、动态填充等。原生库先在线程内暂存，创建 SSL_CTX 时复制并绑定，然后 Python 清理暂存。换配置不需要重新编译。
- HTTP/2：只有协商成功才由 Python 发送 SETTINGS、优先级帧和请求。设置 `{"base":"firefox144","http2":{"initial_stream_id":15}}` 时，同一条新连接上的请求流编号依次为 15、17、19，之后每次加 2，不会为前面的空流额外发送 PRIORITY 帧。
- 边界：原生库仍提供基础策略、算法实现和专用扩展内容。未改动的历史向量可以来自编译时的表。JSON 不能实现新算法，不能任意写扩展载荷，也不能保证还原另一客户端的每次随机握手。例如，当前不支持在自定义签名算法序列中插入 GREASE。JA3、JA4 相等不表示其余字段相同。

### 复用已有 JSON / Reuse an exported configuration

55 份完整模板均可删除 `base` 后启用。通用参数直接传给原生库。现有原生接口仍需要一个已注册的槽位，独立模式使用没有固定扩展顺序和专用载荷的 OpenSSL 槽位，显式传入套件、签名、组、扩展和协商范围，不继承浏览器模板。

导出对象中若保留了历史编号、重复签名或专用扩展，请提供 `tls_min`、`tls_max`、`cipher_suites`、`signature_algorithms`、`supported_groups`、`native_extensions` 六个字段。只有版本范围和仍含特殊值的列表必须与同一个已验证的原生策略一致。其余列表可以换成受支持的值；不能把两份不同策略的历史列表拼在一起。`key_share_groups` 可单独改成可协商组的有序子集。历史协议列表只能随对应策略原样保留。新配置可直接从 [TLS_DEFAULTS.json](../src/tls_profile/TLS_DEFAULTS.json) 开始。

```python
import json
from importlib.resources import files
import tls_profile as tp

catalog = json.loads(files(tp).joinpath("TLS_TEMPLATES.json").read_text(encoding="utf-8"))
config = catalog["firefox144"].copy()
del config["base"]
config["name"] = "my-client"
config["http2"] = {"initial_stream_id": 9}
tp.enable(config)
print(tp.diagnostics()["custom_config"])
tp.disable()
```

### 可选字段示例 / Optional fields

```json
{
  "base": "chrome136",
  "padding_bytes": "auto",
  "certificate_compression": [2, 1, 3],
  "permute_extensions": false
}
```

将上面的内容保存为 UTF-8 JSON 文件，读取为字典后传给 `tp.enable(config)`。省略的字段沿用基础模板的配置。启用扩展乱序时，不同连接的 JA3 可能不同。使用动态填充时，主机名长度可能影响是否出现扩展 21。

### TLS 与扩展字段

[逐项默认值和可选值](JSON_FIELDS.md#tls) · [所有套件、组与签名名称](JSON_FIELDS.md#ids) · [扩展编号表](JSON_FIELDS.md#extension-ids)

`cipher_suites`、`signature_algorithms`、`supported_groups`、`key_share_groups` 和 `certificate_compression` 支持十进制编号，也可以混用 [Schema](TLS_TEMPLATE.schema.json) 中列出的名称。名称区分大小写。TLS 1.2 套件可用 IANA 标准名称或 OpenSSL 短名，例如 `"TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256"`、`"ECDHE-RSA-AES128-GCM-SHA256"` 和 `49199` 等价。TLS 1.3 套件使用标准名称。组名也接受 `x25519`、`x448`、`secp256r1`、`prime256v1`、`secp384r1` 和 `secp521r1`，其中 `secp256r1` 和 `prime256v1` 都是 `P-256`。`[29, "X25519"]` 表示同一个组两次，会报错。不要直接填写站点的显示标签（如 `"brotli (2)"`）；请写 `"brotli"` 或 `2`。其他编号列表仍用整数。除原样保留的历史列表外，编号不能重复；长度可以重复。

| 字段 | 作用、范围 |
| --- | --- |
| `name` | 独立配置标签，默认 `custom`。1–64 个 ASCII 字母、数字、点、下划线或短横线，首字符为字母或数字。不能使用内置名称或 `random`（不区分大小写）。 |
| `base` | 可选固定名称，见 `tp.available_profiles()`。`"random"` 只可直接传给 `enable`。 |
| `tls_min`、`tls_max` | 字符串 `"1.2"` 或 `"1.3"`，最小版本不高于最大版本；使用 `base` 时只允许缩小范围。 |
| `alpn` | `h2` 和 `http/1.1` 的有序子集，继承时限于基础模板的协议；`[]` 不发送 ALPN，走 HTTP/1.1。历史协议列表可以原样保留。独立配置仅声明 `["h2"]`，或将原本含其他协议的列表收窄为 `["h2"]` 时，未协商 h2 会在发送请求前报 `requests.ConnectionError`。未经收窄的历史模板（如 node_h2）仍保留未协商时的旧回退行为。 |
| `cipher_suites` | 18 个可选 TLS 1.2 套件、3 个 TLS 1.3 套件（4865–4867）、GREASE 和 SCSV（255）。重写时每个启用版本至少一个对应套件。 |
| `supported_groups` | 23/24/25、29/30、256–260、4587–4589 及 GREASE。支持 TLS 1.2 时重写需保留可用椭圆曲线组。 |
| `key_share_groups` | TLS 1.3 首发密钥共享。从 `supported_groups` 中按原顺序选 1–4 个实际组。可在首位另加一个同样列于支持组中的 GREASE 编号；服务端请求新组重试时只发指定组。可使用基础模板或独立模式的默认支持组；只填写支持组时由原生库决定首发组。TLS 1.2 模板为 `[]`。 |
| `signature_algorithms` | 签名方案顺序；与套件认证类型、TLS 版本相容。 |
| `extension_order` | 已有扩展的优先顺序。未列出的仍可追加，已关闭或不适用的不会因为排序而启用。SNI 会随目标域名或 IP 变化。 |
| `permute_extensions` | 默认为 false。true 时每条新连接重新排列模板中的扩展，保留 GREASE 和填充槽位，握手重试复用排列。自动填充依然在最后计算。 |
| `point_formats` | EC 点格式，0、1、2，必须包含 0。 |
| `grease_extensions` | 0–2 个 GREASE 扩展编号，和部分原生扩展共用两个位置；套件和支持组中的 GREASE 分别写在对应列表里。 |
| `grease_extension_lengths` | `[]` 表示全部为空，或按 `grease_extensions` 顺序逐项填写 0 或 1，表示填入的零字节数。 |
| `grease_version` | `"auto"` 跟随首个套件的 GREASE 值，`null` 不发占位，或填写 TLS 1.3 版本列表中的 GREASE 编号。 |
| `ech_grease_size` | ECH 占位扩展数据长度，不含 4 字节扩展头。默认 `null` 随机，可指定 186、218、250 或 282。固定长度仍保留随机内容，需启用 ECH GREASE。 |
| `ech_grease` | 布尔，TLS 1.3 ECH 占位扩展，不代表实际 ECH 加密。 |
| `alps` | 17513 或 17613，需要 TLS 1.3 和 h2；`null` 关闭。不能与 `native_extensions` 中的扩展 28 同时使用。 |
| `certificate_compression` | `[]` 关闭，`[65535]` 为内置占位值。配套 v3 原生库可按顺序传入 1（zlib）、2（Brotli）、3（Zstd）的非重复子集，不能与占位值混用。仅限 TLS 1.3，协商由服务端决定。 |
| `padding_bytes` | `null` 关闭；0 发送空扩展；1–4096 为固定字节数。`"auto"` 按 RFC 7685 在其他常规扩展之后计算：未填充长度 256–511 时补到约 512 字节，载荷至少 1 字节，其他长度不发。 |
| `session_ticket`、`status_request`、`signed_certificate_timestamp` | 分别控制会话票据、OCSP 状态请求、SCT 扩展。 |
| `psk_key_exchange_modes` | TLS 1.3 PSK 模式扩展开关，不导入任何会话或密钥。 |
| `extended_master_secret`、`encrypt_then_mac`、`renegotiation_info` | 控制对应扩展。TLS 1.2 重写安全重协商声明时必须保留 RI 或 SCSV。 |
| `native_extensions` | 独立配置支持 `[]`、`[49]`，或整组匹配的历史策略。继承时可选基础模板专用扩展编号的子集。支持 TLS 1.3 时可启用 49（握手后身份验证）。仅用 TLS 1.2 时，继承的 28、34、49 会自动移除，局部覆盖中显式指定则报错。28 是当前原生库的限制，它与 ALPS 共用仅在提供 TLS 1.3 时发送的位置。可以删除，内容由原生库提供；不能写入原始字节。排序请使用 `extension_order`。 |

### HTTP/2 子字段

独立配置在 `alpn` 包含 `h2` 时可用。另有 34 个基础模板支持 HTTP/2。`http2` 是包含 9 个子字段的对象，省略的子字段沿用模板值。如果 ALPN 中没有 `h2`，两种模式都可以省略 `http2` 或明确写 `null`，例如 `{"base":"httpx_h2","alpn":["http/1.1"],"http2":null}`。只有协商出 `h2` 后，才会发送相应的帧。

| 字段 | 作用 |
| --- | --- |
| `settings` | 有序 `[[编号, 值], ...]`，编号为 1、2、3、4、5、6、8 或 9，不重复。`[]` 发送空 SETTINGS。编号 6 控制解压后的响应头列表上限，含每项 32 字节开销；本地最多接受 256 KiB，省略时沿用 h2 默认 64 KiB。发送值保持原样，见 [RFC 9113 §6.5.2](https://www.rfc-editor.org/rfc/rfc9113.html#section-6.5.2)。各编号的含义和取值见 [SETTINGS 表](JSON_FIELDS.md#settings)。 |
| `window_increment` | 连接级 WINDOW_UPDATE 增量，0–2147418112；0 不发。 |
| `header_order` | `m` method、`a` authority、`s` scheme、`p` path，每个字母恰好一次。 |
| `priority_weight`、`priority_exclusive` | 权重 1–256 或 `null`，独占标志为布尔。关闭权重时设独占为 false。 |
| `initial_stream_id` | 每条连接首个请求的流号。省略或 `null` 默认 1，有优先级树时为最大流号加 2。指定值须为 1–2147483647 的奇数，且大于树中全部流号。用尽后自动换连接。 |
| `priority_depends_on` | 首个及后续请求 HEADERS 的父流。默认 0；非零时必须出现在优先级树中且已指定权重。 |
| `priority_tree` | 最多 32 项 `[流编号, 父流编号, 权重]`。流编号为递增正奇数，父流为 0 或先前编号。SETTINGS 9=1 时不能设置优先级树或权重。 |
| `firefox_headers` | 是否按内置的 Firefox 普通头偏好排序，伪头仍由 `header_order` 决定。不生成 UA、Cookie 或其他业务内容。 |

### 校验、切换与限制

- 独立配置和局部覆盖中显式填写的字段不能和版本或 ALPN 冲突，即使它与默认值相同。例如 `{"base":"chrome136","alpn":[],"alps":17613}` 会报错，删除 `alps` 即可。在继承模式下复制完整模板（包含 `base` 的全部顶层字段）再收窄协议时，未改动的默认项仍按继承处理；不适用的选项自动关闭。
- `enable` 的独立关键字 `tls_error_retry`、`legacy_server_connect`、`allow_unsafe_legacy_renegotiation` 只接受 Python 布尔值。它们不属于 JSON 模板，默认均为 `False`。传入字符串 `"false"`、数字或 `None` 会报 `ValueError`。
- 旧版完整 `wolfssl` 模板：请重新复制最新模板，或删除旧 JSON 中的 `renegotiation_info: false`，让它继承新默认值。启用 TLS 1.2 时必须提供安全重协商声明或 SCSV (255)，否则报错。只传 `{"base":"wolfssl"}` 无需修改。
- 接近 HTTP/2 最大流号时，连接池会在下次请求前换连接。设置优先级树的最高流号为 2147483645 会使每条连接只能发送一次请求。通常保留基础模板的流号即可。
- `enable(config)` 原有功能至少需要 v2 原生库，新增原生选项需要 v3。错误字段、类型、范围和组合触发 `ValueError`；旧原生库缺少接口时抛出 `RuntimeError`。校验在替换活动配置前完成。
- 库会将配置复制为不可变快照，修改传入的嵌套列表不会影响已启用的连接池。先结束请求、关闭流式响应，再更换配置；不同固定名称要先 `disable()`。`tp.Session` 与 `tp.Adapter` 仍接收固定名称。
- 某些历史模板原样保留旧套件、重复签名、旧 ALPN 或专用扩展。完整保留不等于原生库可以协商其中每种旧算法。重写列表时以可协商的允许值为准。限制协议版本时，依赖其他协议的扩展会被抑制。
- `enable` 和 `diagnostics()["active_profile"]` 返回独立标签或基础模板名。字典模式下 `diagnostics()["custom_config"]` 提供 `base`、`tls_min`、`tls_max` 和 `alpn` 的副本。独立模式另含 `name`，`base` 为 `None`，复用历史策略时另列 `native_policy="historical"`。`profile_info` 只查询内置模板。实际握手仍受主机名、服务端协商、随机数及密钥材料影响。自定义模板不会修改证书验证策略。

给 AI 的提示词示例：

> 按 TLS_TEMPLATE.schema.json 输出一个 JSON 对象，默认省略 base，只有在明确要求继承时才填写固定名称。依据给定的客户端版本、系统、TLS 后端及可靠的握手资料，只修改已确认的字段。数组必须完整且保持顺序。没有证据的字段省略；无法表达的列表不要擅自截断。仅输出 JSON，不要注释、代码或 JA3/JA4 哈希。

## English

[Back to README](../README.md#en-config) · [Standalone example](#standalone) · [Fields and values](JSON_FIELDS.md) · [Python examples](#examples) · [Full chrome136](chrome136.json) · [All 55 templates](../src/tls_profile/TLS_TEMPLATES.json) · [Schema](TLS_TEMPLATE.schema.json) · [Inherited example](TLS_TEMPLATE.json)

Pass one non-empty JSON object to `tp.enable(config)`. A filename, JSON string or the entire catalog is not an input object. Use the [examples](#examples) above to load a file or the bundled settings.

- **Standalone:** omit `base`. Missing values use [TLS_DEFAULTS.json](../src/tls_profile/TLS_DEFAULTS.json): TLS 1.2–1.3 and ALPN `["h2","http/1.1"]`. Omitted cipher suites and groups adapt to the TLS range. Supply any of the 27 transport fields and nine HTTP/2 subfields. Explicit conflicts raise `ValueError`. The optional `name` defaults to `"custom"`. Use 1–64 ASCII letters, digits, dots, underscores or hyphens, beginning with a letter or digit. Built-in names and `random` are reserved, ignoring case.
- **Inheritance:** supply a fixed `base` and omit `name`. Missing fields inherit the preset. An empty, null or unknown `base` is invalid. In both modes, `http2` merges by field; arrays replace entire lists. Only `enable` accepts dictionaries.
- **Native runtime:** the current ABI needs a registered slot. Standalone configurations supply explicit algorithms, groups, ordering and flags to an OpenSSL slot with no fixed extension order or opaque payloads.
- **Exported configurations:** all 55 complete objects in `TLS_TEMPLATES.json` can be loaded after removing `base`. If retaining historical IDs, repeated signatures or opaque native extensions, include `tls_min`, `tls_max`, `cipher_suites`, `signature_algorithms`, `supported_groups` and `native_extensions`. Only the TLS bounds and still non-portable lists must match the same verified policy. Other lists may use supported replacements. For new configurations start with the standalone defaults.

`enable` returns the standalone label or inherited profile name. It does not register a new preset. `tp.diagnostics()["custom_config"]` reports the configured TLS bounds, ALPN and `base`. Standalone mode reports `base=None` and `name`, plus `native_policy="historical"` when reusing a historical policy. The summary is `None` for non-dictionary inputs. `tp.profile_info` only describes built-in profiles.

The Python layer validates an immutable snapshot before activating the `requests` patch. When a new pool creates its SSL context, ctypes stages the transport options in thread-local storage. The private native library copies them into SSL_CTX and the bridge clears the staging area. Unmodified vectors may still use compiled defaults. HTTP/2 runs in Python. New algorithms or arbitrary extension payloads cannot be defined by JSON; GREASE in a custom signature list is not supported.

Without `h2` in ALPN, omit `http2` or set it to `null` in either mode. Partial overrides reject explicit fields that conflict with ALPN or TLS versions, even when equal to the base. In a complete copy with every top-level key, unchanged defaults are inherited when narrowing the protocol range. Using only `["h2"]` in standalone mode or narrowing a wider ALPN list to `["h2"]` raises `requests.ConnectionError` before sending a request if h2 is not negotiated. Unchanged historical profiles retain their original fallback behavior.

### TLS fields

[Defaults and accepted values](JSON_FIELDS.md#tls) · [Names and IDs](JSON_FIELDS.md#ids) · [Extension IDs](JSON_FIELDS.md#extension-ids)

For cipher suites, signature schemes, supported groups, key shares and certificate compression, mix decimal IDs with the exact case-sensitive names in the schema. For TLS 1.2, IANA names and OpenSSL short names are equivalent: `TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256`, `ECDHE-RSA-AES128-GCM-SHA256` and `49199` select the same suite. Use standard suite names for TLS 1.3. Groups also accept `x25519`, `x448`, `secp256r1`, `prime256v1`, `secp384r1` and `secp521r1`. Both `secp256r1` and `prime256v1` mean `P-256`. Aliases of the same ID count as duplicates. Use `"brotli"` or `2`, not the display label `"brotli (2)"`. Other IDs are integers. Cipher suites must cover all enabled TLS versions. Supply `key_share_groups` as an ordered subset of `supported_groups`. You may select shares from inherited or default groups without restating the groups. GREASE entries in the cipher and group vectors are independent of `grease_extensions`. `extension_order` prioritizes eligible extensions; it cannot create an extension.

Set `padding_bytes` to `null` to omit padding, zero for an empty extension or 1–4096 for a payload. `alps` requires h2 and TLS 1.3. `ech_grease` is a placeholder, not encrypted SNI. Use `certificate_compression` with an ordered subset of 1 (zlib), 2 (Brotli), 3 (Zstd) with a matching v3 runtime, `[]` to disable, or `[65535]` for the historical placeholder. The runtime rejects unavailable algorithms. Extension 49 can enable TLS 1.3 post-handshake authentication; other opaque extensions require a matching historical policy or a preset that provides them. With TLS 1.2 only, inherited extensions 28, 34 and 49 are removed. Explicitly requesting them in a partial override raises `ValueError`. Extension 28 shares an ALPS slot that requires offering TLS 1.3 in this runtime.

Set `alpn` to `[]` to omit ALPN. Use `padding_bytes: "auto"` for dynamic RFC 7685 padding, and `permute_extensions: true` to reorder extensions per connection, retaining the order on a handshake retry. One leading GREASE share is allowed in addition to up to four real shares. The optional `grease_extension_lengths` array assigns 0 or 1 zero byte to each GREASE extension. `grease_version` defaults to `"auto"` (leading cipher). Use `null` to omit the marker or supply a GREASE ID. `ech_grease_size` is null for random sizing, or 186/218/250/282 bytes when enabled; the payload remains random. Keep historical vectors unchanged or replace them with supported values.

### HTTP/2 fields

[HTTP/2 field reference](JSON_FIELDS.md#http2) · [SETTINGS limits](JSON_FIELDS.md#settings)

For standalone configurations offering h2 and the 34 HTTP/2 presets, `http2.settings` is an ordered list of ID/value pairs. Setting 6 controls the decoded response header list limit, including 32 bytes per field. The local cap is 256 KiB; omitting setting 6 retains h2’s 64 KiB default. The advertised value stays unchanged.

Set `initial_stream_id` to an odd integer from 1 to 2147483647 above all priority tree IDs; null or omission chooses 1 or the last tree ID plus 2. The next request uses the next odd ID. Pass `header_order` as a permutation of `masp`. Priority tree rows contain stream ID, parent and weight. `priority_depends_on` defaults to 0, or choose a stream in this tree and supply a weight. SETTINGS 9=1 conflicts with priorities. Header sorting does not add application headers. Use the schema to guide generation, then rely on runtime checks for cross-field and native compatibility. A client name or fingerprint digest alone cannot reconstruct a handshake.

### Validation and switching

The separate `enable` keywords `tls_error_retry`, `legacy_server_connect` and `allow_unsafe_legacy_renegotiation` accept only Python booleans, defaulting to `False`. They do not belong inside a template. For a previously exported full `wolfssl` object, copy the new preset or remove the old `renegotiation_info: false` entry. TLS 1.2 requires the secure renegotiation indication or SCSV (255). A priority tree ending at stream 2147483645 leaves room for only one HTTP/2 request per connection.

Mappings require v2 native support; new native controls require v3. Unknown fields and invalid combinations raise `ValueError`; incompatible native libraries raise `RuntimeError`. The library stores an immutable copy of your configuration. Finish requests and close responses before replacing settings; call `disable()` before changing profile names or labels.
