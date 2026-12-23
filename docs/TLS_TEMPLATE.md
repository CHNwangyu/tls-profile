# 自定义配置 / Custom configuration · 0.3.0

[返回首页](../README.md#zh-config) · [English](#english) · [完整 chrome136](chrome136.json) · [全部 55 份](../src/tls_profile/TLS_TEMPLATES.json) · [JSON Schema](TLS_TEMPLATE.schema.json) · [精简自定义示例](TLS_TEMPLATE.json)

将一份配置字典传给 `tp.enable(config)`。唯一必填字段 `base` 是固定模板名。读文件用 `json.load(f)`，解析 JSON 字符串用 `json.loads(text)`。不要直接传文件名、JSON 字符串或整个模板集合。

Pass one dictionary to `tp.enable(config)`. Only `base` is required. Use `json.load(f)` for an open file or `json.loads(text)` for a string. Pass the resulting object, not the path, string or entire catalog.

<a id="examples"></a>

## 读取配置 / Load a configuration

### 从安装包读取示例 / Load the bundled example

安装包内含 JSON Schema、精简示例和完整模板。可以用 `importlib.resources` 离线读取，无需修改安装目录。

The wheel includes the schema, a minimal example and the full profiles. Read them with `importlib.resources` without editing the installed files.

```python
import json
from importlib.resources import files
import tls_profile as tp

assets = files(tp)
config = json.loads(assets.joinpath("TLS_TEMPLATE.json").read_text(encoding="utf-8"))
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

### 配置怎样生效 / Runtime behavior

`tp.enable(config)` 从库内的 `TLS_TEMPLATES.json` 查找 `base`，合并覆盖项，做类型、范围、组合及原生能力检查，生成不可变快照。配置通过校验后才替换活动补丁。它作用于当前进程的普通 `requests` HTTPS 请求；已有自定义 SSLContext 的适配器保留应用自身的上下文。

- TLS：创建连接池的 SSL 上下文时，Python 用 ctypes 把快照传给私有原生库。v1 传套件、组、签名与顺序，v2 传扩展开关等，按需调用 v3 处理压缩、动态填充等。原生库先在线程内暂存，创建 SSL_CTX 时复制并绑定，然后 Python 清理暂存。换配置不需要重新编译。
- HTTP/2：只有协商成功才由 Python 发送 SETTINGS、优先级帧和请求。设置 `{"base":"firefox144","http2":{"initial_stream_id":15}}` 时，同一条新连接上的请求流编号依次为 15、17、19，之后每次加 2，不会为前面的空流额外发送 PRIORITY 帧。
- 边界：原生库仍提供基础策略、算法实现和专用扩展内容。未改动的历史向量可以来自编译时的表。JSON 不能实现新算法，不能任意写扩展载荷，也不能保证还原另一客户端的每次随机握手。例如，当前不支持在自定义签名算法序列中插入 GREASE。JA3、JA4 相等不表示其余字段相同。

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

编号使用十进制整数。重写套件、组、签名和扩展等编号列表时不允许重复，完整继承的历史列表除外。这条规则不适用于长度数组，例如 `grease_extension_lengths` 可以包含相同长度。可重写的编号见 [Schema](TLS_TEMPLATE.schema.json) 中对应的 `items.enum` 或 `anyOf` 第一项。

| 字段 | 作用、范围 |
| --- | --- |
| `base` | 固定名称，见 `tp.available_profiles()`。`"random"` 只可直接传给 `enable`。 |
| `tls_min`、`tls_max` | 字符串 `"1.2"` 或 `"1.3"`，只允许缩小基础模板范围。 |
| `alpn` | 基础模板中 `h2` 和 `http/1.1` 的有序子集；`[]` 不发送 ALPN，走 HTTP/1.1。历史协议列表可以原样保留。将原本含其他协议的列表收窄为 `["h2"]` 时，未协商 h2 会在发送请求前报 `requests.ConnectionError`。未经收窄的历史模板（如 node_h2）仍保留未协商时的旧回退行为。 |
| `cipher_suites` | 18 个可选 TLS 1.2 套件、3 个 TLS 1.3 套件（4865–4867）、GREASE 和 SCSV（255）。重写时每个启用版本至少一个对应套件。 |
| `supported_groups` | 23/24/25、29/30、256–260、4587–4589 及 GREASE。支持 TLS 1.2 时重写需保留可用椭圆曲线组。 |
| `key_share_groups` | TLS 1.3 首发密钥共享。自定义时需同时填写 `supported_groups`，从中按原顺序选 1–4 个实际组。可在首位另加一个同样列于支持组中的 GREASE 编号；服务端请求新组重试时只发指定组。单独改支持组时由原生库决定首发组。TLS 1.2 模板为 `[]`。 |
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
| `native_extensions` | 基础模板专用扩展编号的子集。额外允许在支持 TLS 1.3 的模板中启用 49（握手后身份验证）。可以删除，内容由原生库提供；不能写入原始字节。排序请使用 `extension_order`。 |

### HTTP/2 子字段

34 个基础模板支持 HTTP/2。`http2` 是包含 9 个子字段的对象，省略的子字段沿用模板值。其他模板的 `http2` 应省略或保留为 `null`。只有协商出 `h2` 后，才会发送相应的帧。

| 字段 | 作用 |
| --- | --- |
| `settings` | 有序 `[[编号, 值], ...]`，编号为 1、2、3、4、5、6、8 或 9，不重复。`[]` 发送空 SETTINGS。编号 6 控制解压后的响应头列表上限，含每项 32 字节开销；本地最多接受 256 KiB，省略时沿用 h2 默认 64 KiB。发送值保持原样，见 [RFC 9113 §6.5.2](https://www.rfc-editor.org/rfc/rfc9113.html#section-6.5.2)。范围见 Schema。 |
| `window_increment` | 连接级 WINDOW_UPDATE 增量，0–2147418112；0 不发。 |
| `header_order` | `m` method、`a` authority、`s` scheme、`p` path，每个字母恰好一次。 |
| `priority_weight`、`priority_exclusive` | 权重 1–256 或 `null`，独占标志为布尔。关闭权重时设独占为 false。 |
| `initial_stream_id` | 每条连接首个请求的流号。省略或 `null` 默认 1，有优先级树时为最大流号加 2。指定值须为 1–2147483647 的奇数，且大于树中全部流号。用尽后自动换连接。 |
| `priority_depends_on` | 首个及后续请求 HEADERS 的父流。默认 0；非零时必须出现在优先级树中且已指定权重。 |
| `priority_tree` | 最多 32 项 `[流编号, 父流编号, 权重]`。流编号为递增正奇数，父流为 0 或先前编号。SETTINGS 9=1 时不能设置优先级树或权重。 |
| `firefox_headers` | 是否按内置的 Firefox 普通头偏好排序，伪头仍由 `header_order` 决定。不生成 UA、Cookie 或其他业务内容。 |

### 校验、切换与限制

- 局部覆盖中显式填写的字段不能和版本或 ALPN 冲突，即使它与默认值相同。例如 `{"base":"chrome136","alpn":[],"alps":17613}` 会报错，删除 `alps` 即可。复制完整模板（全部顶层字段）再收窄协议时，未改动的默认项仍按继承处理；不适用的选项自动关闭。
- `enable` 的独立关键字 `tls_error_retry`、`legacy_server_connect`、`allow_unsafe_legacy_renegotiation` 只接受 Python 布尔值。它们不属于 JSON 模板，默认均为 `False`。传入字符串 `"false"`、数字或 `None` 会报 `ValueError`。
- 旧版完整 `wolfssl` 模板：请重新复制最新模板，或删除旧 JSON 中的 `renegotiation_info: false`，让它继承新默认值。启用 TLS 1.2 时必须提供安全重协商声明或 SCSV (255)，否则报错。只传 `{"base":"wolfssl"}` 无需修改。
- 接近 HTTP/2 最大流号时，连接池会在下次请求前换连接。设置优先级树的最高流号为 2147483645 会使每条连接只能发送一次请求。通常保留基础模板的流号即可。
- `enable(config)` 原有功能至少需要 v2 原生库，新增原生选项需要 v3。错误字段、类型、范围和组合触发 `ValueError`；旧原生库缺少接口时抛出 `RuntimeError`。校验在替换活动配置前完成。
- 库会将配置复制为不可变快照，修改传入的嵌套列表不会影响已启用的连接池。先结束请求、关闭流式响应，再更换配置；不同固定名称要先 `disable()`。`tp.Session` 与 `tp.Adapter` 仍接收固定名称。
- 某些历史模板原样保留旧套件、重复签名、旧 ALPN 或专用扩展。完整保留不等于原生库可以协商其中每种旧算法。重写列表时以可协商的允许值为准。限制协议版本时，依赖其他协议的扩展会被抑制。
- `enable` 返回值、`diagnostics()["active_profile"]` 和 `profile_info` 指向基础名称与静态基线。`diagnostics()["custom_config"]` 在字典模式下返回全局配置的 base、tls_min、tls_max 和 alpn 副本，其他模式为 None。实际握手仍受主机名、服务端协商、随机数及密钥材料影响。自定义模板不会修改证书验证策略。

给 AI 的提示词示例：

> 按 TLS_TEMPLATE.schema.json 输出一个 JSON 对象，选择一个固定 base。依据给定的客户端版本、系统、TLS 后端及可靠的握手资料，只修改已确认的字段。数组必须完整且保持顺序。没有证据的字段省略；无法表达的列表不要擅自截断。仅输出 JSON，不要注释、代码或 JA3/JA4 哈希。

## English

[Back to README](../README.md#en-config) · [Python examples](#examples) · [Full chrome136](chrome136.json) · [All 55 templates](../src/tls_profile/TLS_TEMPLATES.json) · [Schema](TLS_TEMPLATE.schema.json) · [Example](TLS_TEMPLATE.json)

Load one JSON object and pass it to `tp.enable(config)`. The catalog contains 55 complete objects keyed by public name. Only `base` is required. Copy a preset before editing. Omitted values inherit the preset; the nine `http2` subfields merge individually and each supplied array replaces the corresponding list. Only `enable` takes mappings. The return value is the base name. `tp.profile_info(profile)` describes that base rather than a live connection.

For dictionary inputs, `tp.diagnostics()["custom_config"]` returns a copy of the configured base name, TLS bounds and ALPN list. Otherwise it returns `None`.

The Python layer validates an immutable snapshot before activating the `requests` patch. When a new pool creates its SSL context, ctypes stages the transport options in thread-local storage. The private native library copies them into SSL_CTX and the bridge clears the staging area. Unmodified vectors may still use compiled defaults. HTTP/2 runs in Python. New algorithms or arbitrary extension payloads cannot be defined by JSON; GREASE in a custom signature list is not supported.

Partial overrides reject explicit fields that conflict with ALPN or TLS versions, even when equal to the base. In a complete copy with every top-level key, unchanged defaults are inherited when narrowing the protocol range. Narrowing a wider ALPN list to `["h2"]` raises `requests.ConnectionError` before sending a request if h2 is not negotiated. Unchanged historical profiles retain their original fallback behavior.

### TLS fields

Use decimal IDs in the order required by the schema. Cipher suites must cover all enabled TLS versions. Supply `key_share_groups` as an ordered subset of explicit `supported_groups`. GREASE entries in the cipher and group vectors are independent of `grease_extensions`. `extension_order` prioritizes eligible extensions; it cannot create an extension.

Set `padding_bytes` to `null` to omit padding, zero for an empty extension or 1–4096 for a payload. `alps` requires h2 and TLS 1.3. `ech_grease` is a placeholder, not encrypted SNI. Use `certificate_compression` with an ordered subset of 1 (zlib), 2 (Brotli), 3 (Zstd) with a matching v3 runtime, `[]` to disable, or `[65535]` for the historical placeholder. The runtime rejects unavailable algorithms. Extension 49 can enable TLS 1.3 post-handshake authentication; other opaque extensions must come from the base.

Set `alpn` to `[]` to omit ALPN. Use `padding_bytes: "auto"` for dynamic RFC 7685 padding, and `permute_extensions: true` to reorder extensions per connection, retaining the order on a handshake retry. One leading GREASE share is allowed in addition to up to four real shares. The optional `grease_extension_lengths` array assigns 0 or 1 zero byte to each GREASE extension. `grease_version` defaults to `"auto"` (leading cipher). Use `null` to omit the marker or supply a GREASE ID. `ech_grease_size` is null for random sizing, or 186/218/250/282 bytes when enabled; the payload remains random. Keep historical vectors unchanged or replace them with supported values.

### HTTP/2 fields

For the 34 profiles that support HTTP/2, `http2.settings` is an ordered list of ID/value pairs. Setting 6 controls the decoded response header list limit, including 32 bytes per field. The local cap is 256 KiB; omitting setting 6 retains h2’s 64 KiB default. The advertised value stays unchanged.

Set `initial_stream_id` to an odd integer from 1 to 2147483647 above all priority tree IDs; null or omission chooses 1 or the last tree ID plus 2. The next request uses the next odd ID. Pass `header_order` as a permutation of `masp`. Priority tree rows contain stream ID, parent and weight. `priority_depends_on` defaults to 0, or choose a stream in this tree and supply a weight. SETTINGS 9=1 conflicts with priorities. Header sorting does not add application headers. Use the schema to guide generation, then rely on runtime checks for cross-field and native compatibility. A client name or fingerprint digest alone cannot reconstruct a handshake.

### Validation and switching

The separate `enable` keywords `tls_error_retry`, `legacy_server_connect` and `allow_unsafe_legacy_renegotiation` accept only Python booleans, defaulting to `False`. They do not belong inside a template. For a previously exported full `wolfssl` object, copy the new preset or remove the old `renegotiation_info: false` entry. TLS 1.2 requires the secure renegotiation indication or SCSV (255). A priority tree ending at stream 2147483645 leaves room for only one HTTP/2 request per connection.

Mappings require v2 native support; new native controls require v3. Unknown fields and invalid combinations raise `ValueError`; incompatible native libraries raise `RuntimeError`. The library stores an immutable copy of your configuration. Finish requests and close responses before replacing settings; call `disable()` before changing fixed base names.
