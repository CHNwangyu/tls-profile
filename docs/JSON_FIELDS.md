# JSON 字段速查 / JSON field reference · 0.3.1

[完整示例 / Walkthrough](TLS_TEMPLATE.md#standalone) · [standalone.json](standalone.json) · [Schema](TLS_TEMPLATE.schema.json) · [通用默认值 / Defaults](../src/tls_profile/TLS_DEFAULTS.json)

[模式 / Mode](#mode) · [TLS](#tls) · [扩展 / Extensions](#extensions) · [HTTP/2](#http2) · [SETTINGS](#settings) · [名称与编号 / IDs](#ids) · [常见错误 / Mistakes](#mistakes)

只传一个非空 JSON 对象，先用 `json.load(f)` 转成字典，再调用 `tp.enable(config)`。下表列出独立配置的默认值。使用 `base` 时，缺省值来自指定模板。`http2` 逐字段合并，所有数组**整组替换**。`null`、`[]` 和省略字段的含义可能不同。

Use `json.load(f)` to parse one non-empty object, then call `tp.enable(config)`. Defaults below apply without `base`. With `base`, missing fields come from that preset. HTTP/2 fields merge individually; **arrays replace entire lists**. Omission, `null` and `[]` can differ.

布尔值只用 `true`、`false`。编号用十进制整数，不能写成字符串。支持名称的字段区分大小写，按编号去重，例如 `[29,"X25519"]` 重复。 / Use JSON booleans and decimal integers, not quoted numbers. Names are case-sensitive. An ID and its alias count as duplicates.

<a id="mode"></a>

## 独立与继承 / Standalone or inherited

| 字段 / Field | 默认 / Default | 含义与取值 | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | `"custom"` | 独立配置的标签，1–64 个 ASCII 字母、数字或 `._-`，以字母或数字开头。保留内置名和 `random`，不区分大小写。 | Standalone label only. Start with a letter or digit; use 1–64 ASCII letters, digits or `._-`. Preset names and `random` are reserved, ignoring case. |
| `base` | 省略 / omit | 继承一个[固定名称](PROFILES.md)，如 `"chrome136"`。与 `name` 互斥。省略表示独立配置，不能填 `null`、`""` 或 `"random"`。 | Inherit one [fixed profile](PROFILES.md). Omit for standalone use. Never combine with `name` or set to null, empty or random. |

`{"tls_min":"1.3"}` → `"custom"` · `{"name":"demo-client"}` → `"demo-client"` · `{"base":"chrome136"}` → `"chrome136"`

以上是 `enable` 的返回值。标签不会注册成内置模板。 / These are the return values of `enable`. A label does not register a new preset.

<a id="tls"></a>

## TLS 版本、算法与协商 / TLS versions and negotiation

| 字段 / Field | 默认 / Default | 含义与取值 | Meaning and allowed values |
| --- | --- | --- | --- |
| `tls_min` | `"1.2"` | 最低版本。字符串 `"1.2"` 或 `"1.3"`，不能大于上限。 | Minimum, string `"1.2"` or `"1.3"`. Must not exceed the maximum. |
| `tls_max` | `"1.3"` | 最高版本。字符串 `"1.2"` 或 `"1.3"`。继承时上下限只能收窄。 | Maximum, string `"1.2"` or `"1.3"`. Inherited bounds can only narrow. |
| `alpn` | `["h2","http/1.1"]` | 应用协议有序列表，可选 `"h2"`、`"http/1.1"`，不重复。`[]` 不发 ALPN，使用 HTTP/1.1。独立配置只写 `["h2"]` 时协商失败即报错。 | Ordered subset of `"h2"` and `"http/1.1"`. `[]` omits ALPN and uses HTTP/1.1. Standalone `["h2"]` requires h2. Inherit only protocols the base offers. |
| `cipher_suites` | [列表 / list](../src/tls_profile/TLS_DEFAULTS.json) | 有序非空[套件列表](#suites)。每个启用版本至少一个匹配套件，不列禁用版本。另可含 GREASE、TLS 1.2 的 SCSV（255）。省略时随版本调整。 | Non-empty [suite list](#suites), at least one per enabled version and none for disabled versions. GREASE and TLS 1.2 SCSV (255) are markers. Omit to adapt to the TLS range. |
| `supported_groups` | `[4588,29,23,24,25]` | 非空[密钥交换组](#groups)，可含 GREASE。至少一个实际组，支持 1.2 时须含 23、24、25、29、30 之一。4587–4589 仅用于 1.3。 | Non-empty [groups](#groups), optionally with GREASE. Include a real group and, for TLS 1.2, one of 23–25, 29 or 30. Groups 4587–4589 require TLS 1.3. |
| `key_share_groups` | `[4588,29]` | 1.3 首次握手提供的密钥共享组。按支持组原顺序选 1–4 个实际组，开头可额外放一个同样列入支持组的 GREASE。仅 1.2 时省略或填 `[]`。 | First TLS 1.3 key shares: 1–4 real [groups](#groups) in supported order, optionally preceded by one GREASE ID also in that list. For TLS 1.2 only, omit or use `[]`. |
| `signature_algorithms` | [列表 / list](../src/tls_profile/TLS_DEFAULTS.json) | 有序非空[签名方案](#signatures)。1.2 须与套件认证类型相容。1.3 不能只列 1025、1281、1537；不接受 GREASE。 | Ordered, non-empty [signature schemes](#signatures). Match TLS 1.2 authentication. For 1.3 include a scheme beyond 1025, 1281 and 1537. No GREASE. |
| `point_formats` | `[0]` | 椭圆曲线点格式，`0` 不压缩（必含），`1` 压缩素数域，`2` 压缩二元域。 | EC point formats: `0` uncompressed (required), `1` compressed prime, `2` compressed binary. |

只改 `supported_groups` 而不写 `key_share_groups` 时，首次共享由原生库决定。 / When you override supported groups alone, the native library selects the initial shares.

<a id="extensions"></a>

## TLS 扩展 / TLS extensions

| 字段 / Field | 默认 / Default | 含义与取值 | Meaning and allowed values |
| --- | --- | --- | --- |
| `extension_order` | `[0,65281,10,11,16,22,23,13,43,45,51]` | 非空[扩展编号](#extension-ids)列表。只排序，不开启扩展；未列出的可追加。 | Non-empty [extension ID](#extension-ids) list. Orders eligible extensions without enabling them. Others can follow. |
| `permute_extensions` | `false` | 布尔。每条新连接重排扩展，保留 GREASE 和填充槽位；重试沿用原顺序。 | Boolean. Shuffle per connection, retaining GREASE and padding slots. Reuse the order on handshake retry. |
| `grease_extensions` | `[]` | 0–2 个不同的 [GREASE 编号](#grease)，部分原生扩展共用这两个位置。套件和组的占位需分别填写。 | Zero to two distinct [GREASE IDs](#grease), sharing slots with some native extensions. Cipher and group markers are independent. |
| `grease_extension_lengths` | `[]` | `[]` 表示均为空，或每个占位依次填 `0` 或 `1` 个零字节；长度可重复。 | `[]` for empty payloads or one count of zero bytes (`0` or `1`) per GREASE extension. Counts may repeat. |
| `grease_version` | `"auto"` | `"auto"` 跟随首个套件的 GREASE 值，`null` 不发，或指定一个 [GREASE 编号](#grease)（需 1.3）。 | `"auto"` follows a leading GREASE suite. `null` omits the marker. An explicit [ID](#grease) requires 1.3. |
| `ech_grease` | `false` | 布尔。TLS 1.3 的 ECH 占位，不会加密主机名。 | Boolean. TLS 1.3 ECH placeholder; does not encrypt the hostname. |
| `ech_grease_size` | `null` | `null` 随机长度；开启上项后可选 186、218、250、282 字节，不含扩展头，内容仍随机。 | `null` for random length or 186, 218, 250 or 282 payload bytes with ECH GREASE enabled. Content remains random. |
| `alps` | `null` | 应用层协议设置。`null` 关闭，17513 或 17613 启用。需要 TLS 1.3 和 h2，不能与原生扩展 28 共用。 | Application settings. `null` disables; 17513 or 17613 requires TLS 1.3 and h2. Conflicts with native ID 28. |
| `certificate_compression` | `[]` | TLS 1.3 证书压缩，有序选择 `1`/`"zlib"`、`2`/`"brotli"`、`3`/`"zstd"`。`[]` 关闭，历史占位 `[65535]` 只能单独用。 | TLS 1.3 certificate compression, ordered subset of `1`/`"zlib"`, `2`/`"brotli"`, `3`/`"zstd"`. `[]` disables. Legacy placeholder `[65535]` stands alone. |
| `padding_bytes` | `null` | `null` 关闭；`0` 空扩展；1–4096 固定字节数；`"auto"` 按 ClientHello 长度动态填充。 | `null` off; `0` empty extension; 1–4096 fixed bytes; `"auto"` for length-dependent ClientHello padding. |

| 字段 / Field | 默认 / Default | 含义与取值 | Meaning and allowed values |
| --- | --- | --- | --- |
| `session_ticket` | `false` | 布尔。是否提供会话票据扩展（35）。 | Boolean. Offer the session ticket extension (35). |
| `status_request` | `false` | 布尔。请求服务端随证书返回 OCSP 状态（5）。 | Boolean. Request stapled OCSP status (5). |
| `signed_certificate_timestamp` | `false` | 布尔。请求签名证书时间戳 SCT（18）。 | Boolean. Request signed certificate timestamps (18). |
| `psk_key_exchange_modes` | `true` | 布尔。TLS 1.3 PSK 交换模式扩展（45），不导入密钥。 | Boolean. Offer TLS 1.3 PSK exchange modes (45). No key input. |
| `extended_master_secret` | `true` | 布尔。TLS 1.2 扩展主密钥（23），将主密钥与握手绑定。 | Boolean. Offer extended master secret (23) to bind the TLS 1.2 master secret to the handshake. |
| `encrypt_then_mac` | `true` | 布尔。为适用的 TLS 1.2 CBC 套件提供先加密后认证扩展（22）。 | Boolean. Offer encrypt-then-MAC (22) for applicable TLS 1.2 CBC suites. |
| `renegotiation_info` | `true` | 布尔。TLS 1.2 安全重协商声明（65281），须保留它或 SCSV 255。仅 1.3 时省略或填 `false`。 | Boolean. TLS 1.2 secure renegotiation signal (65281); requires this or SCSV 255. For 1.3 only, omit or set `false`. |
| `native_extensions` | `[]` | 新独立配置填 `[]` 或 `[49]`（TLS 1.3 握手后身份验证）。其他编号仅适用于[匹配策略](#extension-ids)。不接收扩展原始字节。 | For a new standalone object use `[]` or `[49]` (TLS 1.3 post-handshake authentication). Other IDs require a [matching policy](#extension-ids). No raw bytes. |

<a id="http2"></a>

## HTTP/2

| 字段 / Field | 默认 / Default | 含义与取值 | Meaning and allowed values |
| --- | --- | --- | --- |
| `http2` | `{}` | `alpn` 有 `"h2"` 时传对象或省略，`{}` 使用下表默认值。没有 h2 时省略或传 `null`。只在协商 h2 后生效。 | With h2 in ALPN, omit or pass an object; `{}` uses the defaults below. Otherwise omit or use `null`. Only applied after h2 negotiation. |

以下九项放在 `http2` 对象内。 / Nest the following nine fields inside `http2`.

| 字段 / Field | 默认 / Default | 含义与取值 | Meaning and allowed values |
| --- | --- | --- | --- |
| `settings` | `[[2,0],[4,65535],[5,16384],[6,65536]]` | 有序 `[[编号,值],…]`，最多 8 组，编号不重复。`[]` 发空 SETTINGS。[范围见下表](#settings)。 | Ordered `[[id,value],…]` pairs, up to eight distinct IDs. `[]` sends empty SETTINGS. See [ranges](#settings). |
| `window_increment` | `0` | 连接窗口增加的字节数，整数 0–2147418112。0 不发额外 WINDOW_UPDATE。 | Connection window increment in bytes, integer 0–2147418112. Zero skips the extra WINDOW_UPDATE. |
| `header_order` | `"masp"` | 伪头顺序。`m` method、`a` authority、`s` scheme、`p` path，各出现一次，例如 `"msap"`。 | Any permutation of `masp` (method, authority, scheme, path), each letter once. |
| `priority_weight` | `null` | 请求流的优先级权重，整数 1–256 或 `null`（不声明）。 | Request stream weight, integer 1–256 or `null` to omit. |
| `priority_exclusive` | `false` | 布尔。是否成为父流的唯一直接子流。`true` 需要指定权重。 | Boolean. Exclusive dependency. `true` requires a weight. |
| `priority_depends_on` | `0` | 请求流的父流号。0 表示根；非零必须出现在树中并设置请求权重。 | Request parent stream. Zero for root; otherwise provide a weight and an ID from the tree. |
| `initial_stream_id` | `null` | 首个请求流号。1–2147483647 的奇数，大于树中所有流号。`null` 取 1，有树时取最大流号加 2。 | First request stream: odd, 1–2147483647 and above all tree IDs. `null` chooses 1 or the largest tree ID plus 2. |
| `priority_tree` | `[]` | 最多 32 行 `[流号,父流号,权重]`。流号为 1–2147483645 的递增奇数，父流号为 0 或前面出现的流号，权重 1–256。 | Up to 32 `[stream,parent,weight]` rows. Increasing odd streams from 1 to 2147483645. Parent is 0 or an earlier ID. Weight 1–256. |
| `firefox_headers` | `false` | 布尔。是否按库内 Firefox 顺序排列已有普通头。不会生成 UA 或 Cookie，也不控制伪头。 | Boolean. Sort existing regular headers in Firefox order. Does not add a UA or cookies or reorder pseudo-headers. |

<a id="settings"></a>

## http2.settings：编号与范围 / IDs and integer ranges

| ID | SETTINGS | 允许值 / Range | 作用 / Meaning |
| --- | --- | --- | --- |
| 1 | `HEADER_TABLE_SIZE` | 0–65536 | HPACK 解码动态表大小（字节） / HPACK decoder table size in bytes |
| 2 | `ENABLE_PUSH` | 0–1 | 是否允许推送。库不会向业务返回推送资源 / Push permission; pushed resources are not delivered to the application |
| 3 | `MAX_CONCURRENT_STREAMS` | 0–4294967295 | 对端可并发创建的流数 / Concurrent streams the peer may initiate |
| 4 | `INITIAL_WINDOW_SIZE` | 1–2147483647 | 每条流的初始接收窗口（字节） / Initial receive window per stream, in bytes |
| 5 | `MAX_FRAME_SIZE` | 16384–16777215 | 单帧允许的最大载荷（字节） / Maximum frame payload in bytes |
| 6 | `MAX_HEADER_LIST_SIZE` | 1–4294967295 | 解压后头列表大小（字节），每项另计 32 字节 / Decoded header list size, including 32 bytes of overhead per field |
| 8 | `ENABLE_CONNECT_PROTOCOL` | 0–1 | 扩展 CONNECT 的能力声明 / Extended CONNECT capability |
| 9 | `NO_RFC7540_PRIORITIES` | 0–1 | 1 禁用旧式优先级，不能同时指定权重或非空树 / 1 disables legacy priorities and conflicts with a weight or non-empty tree |

这里是 0.3.1 接受的整数范围。开关项的 `0` 表示否，`1` 表示是。编号 6 的发送值不变，本地解码上限为 256 KiB；省略编号 6 时为 64 KiB。 / These are 0.3.1 integer input limits. For switches, use `0` for no or `1` for yes. Setting 6 is sent as configured, but local decoding is capped at 256 KiB and defaults to 64 KiB when omitted.

例如，先定义流 1，再让请求流 3 依赖它。 / Example: define stream 1, then depend on it from request stream 3.

```json
{
  "http2": {
    "priority_tree": [[1, 0, 16]],
    "initial_stream_id": 3,
    "priority_depends_on": 1,
    "priority_weight": 32
  }
}
```

<a id="ids"></a>

## 名称与编号 / Names and IDs

[套件 / Suites](#suites) · [组 / Groups](#groups) · [签名 / Signatures](#signatures) · [扩展 / Extensions](#extension-ids) · [GREASE](#grease)

下表列出可以在新独立配置中填写的算法。每行选一种写法。例如 `49199` 和 `"ECDHE-RSA-AES128-GCM-SHA256"` 是同一个值。能填写不等于服务端一定会选择该算法。 / Choose one spelling per row. These are accepted inputs for a new standalone configuration, not guarantees of server negotiation.

<a id="suites"></a>

### cipher_suites

| ID | 可用名称（区分大小写） / Accepted names (case sensitive) |
| --- | --- |
| 47 (TLS 1.2) | `AES128-SHA` · `TLS_RSA_WITH_AES_128_CBC_SHA` |
| 53 (TLS 1.2) | `AES256-SHA` · `TLS_RSA_WITH_AES_256_CBC_SHA` |
| 156 (TLS 1.2) | `AES128-GCM-SHA256` · `TLS_RSA_WITH_AES_128_GCM_SHA256` |
| 157 (TLS 1.2) | `AES256-GCM-SHA384` · `TLS_RSA_WITH_AES_256_GCM_SHA384` |
| 4865 (TLS 1.3) | `TLS_AES_128_GCM_SHA256` |
| 4866 (TLS 1.3) | `TLS_AES_256_GCM_SHA384` |
| 4867 (TLS 1.3) | `TLS_CHACHA20_POLY1305_SHA256` |
| 49161 (TLS 1.2) | `ECDHE-ECDSA-AES128-SHA` · `TLS_ECDHE_ECDSA_WITH_AES_128_CBC_SHA` |
| 49162 (TLS 1.2) | `ECDHE-ECDSA-AES256-SHA` · `TLS_ECDHE_ECDSA_WITH_AES_256_CBC_SHA` |
| 49171 (TLS 1.2) | `ECDHE-RSA-AES128-SHA` · `TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA` |
| 49172 (TLS 1.2) | `ECDHE-RSA-AES256-SHA` · `TLS_ECDHE_RSA_WITH_AES_256_CBC_SHA` |
| 49187 (TLS 1.2) | `ECDHE-ECDSA-AES128-SHA256` · `TLS_ECDHE_ECDSA_WITH_AES_128_CBC_SHA256` |
| 49188 (TLS 1.2) | `ECDHE-ECDSA-AES256-SHA384` · `TLS_ECDHE_ECDSA_WITH_AES_256_CBC_SHA384` |
| 49191 (TLS 1.2) | `ECDHE-RSA-AES128-SHA256` · `TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA256` |
| 49192 (TLS 1.2) | `ECDHE-RSA-AES256-SHA384` · `TLS_ECDHE_RSA_WITH_AES_256_CBC_SHA384` |
| 49195 (TLS 1.2) | `ECDHE-ECDSA-AES128-GCM-SHA256` · `TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256` |
| 49196 (TLS 1.2) | `ECDHE-ECDSA-AES256-GCM-SHA384` · `TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384` |
| 49199 (TLS 1.2) | `ECDHE-RSA-AES128-GCM-SHA256` · `TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256` |
| 49200 (TLS 1.2) | `ECDHE-RSA-AES256-GCM-SHA384` · `TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384` |
| 52392 (TLS 1.2) | `ECDHE-RSA-CHACHA20-POLY1305` · `TLS_ECDHE_RSA_WITH_CHACHA20_POLY1305_SHA256` |
| 52393 (TLS 1.2) | `ECDHE-ECDSA-CHACHA20-POLY1305` · `TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256` |

<a id="groups"></a>

### supported_groups · key_share_groups

| ID | 可用名称（区分大小写） / Accepted names (case sensitive) |
| --- | --- |
| 23 | `P-256` · `secp256r1` · `prime256v1` |
| 24 | `P-384` · `secp384r1` |
| 25 | `P-521` · `secp521r1` |
| 29 | `X25519` · `x25519` |
| 30 | `X448` · `x448` |
| 256 | `ffdhe2048` |
| 257 | `ffdhe3072` |
| 258 | `ffdhe4096` |
| 259 | `ffdhe6144` |
| 260 | `ffdhe8192` |
| 4587 | `SecP256r1MLKEM768` |
| 4588 | `X25519MLKEM768` |
| 4589 | `SecP384r1MLKEM1024` |

<a id="signatures"></a>

### signature_algorithms

| ID | 可用名称（区分大小写） / Accepted names (case sensitive) |
| --- | --- |
| 1025 | `rsa_pkcs1_sha256` |
| 1027 | `ecdsa_secp256r1_sha256` |
| 1281 | `rsa_pkcs1_sha384` |
| 1283 | `ecdsa_secp384r1_sha384` |
| 1537 | `rsa_pkcs1_sha512` |
| 1539 | `ecdsa_secp521r1_sha512` |
| 2052 | `rsa_pss_rsae_sha256` |
| 2053 | `rsa_pss_rsae_sha384` |
| 2054 | `rsa_pss_rsae_sha512` |
| 2055 | `ed25519` |
| 2056 | `ed448` |
| 2057 | `rsa_pss_pss_sha256` |
| 2058 | `rsa_pss_pss_sha384` |
| 2059 | `rsa_pss_pss_sha512` |

<a id="extension-ids"></a>

### extension_order · native_extensions

`extension_order` 只接收整数。下表的名称用于说明，不是可传入的字符串。 / Use integer IDs only; the labels below are for reference.

| ID | 扩展 / Extension | ID | 扩展 / Extension |
| --- | --- | --- | --- |
| 0 | server_name (SNI) | 5 | status_request |
| 10 | supported_groups | 11 | ec_point_formats |
| 13 | signature_algorithms | 16 | ALPN |
| 18 | signed_certificate_timestamp | 21 | padding |
| 22 | encrypt_then_mac | 23 | extended_master_secret |
| 27 | compress_certificate | 35 | session_ticket |
| 43 | supported_versions | 45 | psk_key_exchange_modes |
| 49 | post_handshake_auth | 51 | key_share |
| 17513 / 17613 | ALPS | 65037 | ECH GREASE |
| 65281 | renegotiation_info | [GREASE](#grease) | 占位 / Placeholder |

另外，`15, 17, 28, 34, 50, 13172, 30031, 30032, 51764` 只能用于提供它们的原生策略。继承时 `native_extensions` 可选该模板已有的子集；49 可额外启用。当前实现中 28、34、49 需要 TLS 1.3。历史配置的复用规则见[配置指南](TLS_TEMPLATE.md)。

Additional IDs `15, 17, 28, 34, 50, 13172, 30031, 30032, 51764` require a native policy providing them. Select a subset of the preset’s native extensions; 49 can also be enabled separately. IDs 28, 34 and 49 require TLS 1.3 in this runtime. See [reusing exports](TLS_TEMPLATE.md#english).

<a id="grease"></a>

### GREASE

以下 16 个整数可用在 `cipher_suites`、`supported_groups`、`key_share_groups`、`extension_order`、`grease_extensions` 和 `grease_version`，各字段仍需满足上面的组合限制。 / These 16 integers are accepted in the listed fields subject to their individual rules.

`2570, 6682, 10794, 14906, 19018, 23130, 27242, 31354, 35466, 39578, 43690, 47802, 51914, 56026, 60138, 64250`

<a id="mistakes"></a>

## 常见错误与修改 / Common mistakes and fixes

左列会触发 `ValueError`。右列是可直接解析的完整对象。 / Each input on the left raises `ValueError`. Each fix is a valid standalone input.

| 错误 / Invalid | 原因 / Why | 可用写法 / Valid |
| --- | --- | --- |
| `{"base":null}` | 独立模式省略 base / Omit base | `{"name":"demo"}` |
| `{"tls_min":1.3}` | 版本必须是字符串 / Use a string | `{"tls_min":"1.3"}` |
| `{"tls_min":"1.3","cipher_suites":[49199]}` | 49199 只适用于 1.2 / TLS 1.2 only | `{"tls_min":"1.3","cipher_suites":[4865]}` |
| `{"supported_groups":[29,"X25519"]}` | 同一编号 / Duplicate alias | `{"supported_groups":[29,"P-256"]}` |
| `{"supported_groups":[29,23],"key_share_groups":[23,29]}` | 顺序不符 / Preserve order | `{"supported_groups":[29,23],"key_share_groups":[23]}` |
| `{"alpn":["http/1.1"],"http2":{}}` | 没有 h2 / No h2 | `{"alpn":["http/1.1"],"http2":null}` |
| `{"http2":{"settings":[[9,1]],"priority_weight":32}}` | 禁用了优先级 / Priorities disabled | `{"http2":{"settings":[[9,1]]}}` |

`tp.enable` 仍会校验跨字段关系和原生能力。`headers`、`User-Agent` 和 `enable` 的独立关键字参数都不属于 JSON。 / `tp.enable` checks cross-field rules and native support. Request headers and separate `enable` keyword arguments do not belong in the JSON object.

[返回示例 / Back to example](TLS_TEMPLATE.md#standalone) · [README](../README.md)
