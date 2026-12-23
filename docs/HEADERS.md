# Header recommendations / 推荐请求头

[返回首页](../README.md#zh-headers) · [Back to README](../README.md#en-headers) · [示例 / Examples](header_examples.json) · [来源 / Sources](header_hints.json)

## 推荐请求头用法 / Header examples

`tp.recommended_headers(profile)` 返回一份新字典，不会自动修改会话。用 `headers=` 传给单次请求，或用 `session.headers.update()` 设置会话默认值。[完整请求示例](../README.md#zh-quick)

`tp.recommended_headers(profile)` returns a new dictionary without changing session headers. Pass it as `headers=` for one request or use `session.headers.update()` for session defaults. [Complete request](../README.md#en-quick)

```python
import tls_profile as tp

# 获取完整推荐头，默认包含 UA（如有） / Get all recommended headers, including the UA when available
tp.recommended_headers("chrome136")

# 指定平台 / Choose a platform
tp.recommended_headers("chrome136", platform="linux")

# 单独获取 UA / Get only the UA
tp.recommended_headers("chrome136").get("User-Agent")

# 不包含推荐 UA / Omit the suggested UA
tp.recommended_headers("chrome136", include_user_agent=False)

# 查看模板支持的平台 / List supported platforms
tp.profile_info("chrome136")["platforms"]

# 请求 API，使用 Accept: */* 并省略页面导航字段 / Call an API with Accept: */* and no navigation headers
tp.recommended_headers("chrome136", request_kind="api")

# 直接打开网页（浏览器模板的默认场景） / Open a page directly (the browser default)
tp.recommended_headers("chrome136", request_kind="navigation")

# 设置首选语言 / Set the preferred language
tp.recommended_headers("chrome136", accept_language="zh-CN,zh;q=0.9")

# 使用自己的 UA / Supply your own UA
tp.recommended_headers("chrome136", user_agent="my-service/1")

# 省略 Chromium 的 sec-ch-ua 系列字段 / Omit Chromium sec-ch-ua headers
tp.recommended_headers("chrome136", include_client_hints=False)
```

## 平台与默认值 / Platforms and defaults

### 中文

- 55 个模板中，39 个提供共 85 种模板与平台的 UA 组合。其余 16 个默认不返回 `User-Agent`，用 `.get("User-Agent")` 会得到 `None`。显式传入的 `user_agent` 优先于 `include_user_agent`。省略建议 UA 不会删除 `requests` 的默认 UA。
- Chrome 和 Firefox 支持 `windows`（默认）、`linux`、`macos`、`android`（手机）与 `android_tablet`（平板），Edge 支持前三种。`platform` 只改变 HTTP 请求头。Chrome 使用精简的 Android 10/K 格式，Firefox 以 Android 14 为例。
- `request_kind=None` 沿用模板默认场景。浏览器模板按直接 HTTPS 顶层导航生成示例（`Sec-Fetch-Site: none`）。`"api"` 省略 Sec-Fetch、Upgrade-Insecure-Requests 和导航 priority。跨站、子资源请求需自行调整。Cookie、Authorization、Origin、Referer、Host 和正文头由应用或 HTTP 客户端设置。
- `header_examples.json` 是静态示例。运行时，`Accept-Encoding` 取决于当前 urllib3 支持的解码器；`python_stock` 和 `requests_313` 使用本机安装的 `requests` 版本生成 UA。HTTP/2 会移除 `Connection`，并单独处理伪头字段。
- Edge 99/101 示例保留完整版本号，Safari 18/26 参考公开样本中的字段顺序和 `priority`。Go 默认按 HTTP/2 示例生成请求头；HTTP/1.1 可指定 `user_agent="Go-http-client/1.1"`。OkHttp 示例不包含 `Accept`，Java 8 以 8u181 为例。推荐头不会随 ALPN 协商、重定向或请求方法自动变化。

### English

- Of the 55 profiles, 39 provide 85 profile/platform UA combinations. The other 16 omit `User-Agent` by default, so `.get("User-Agent")` returns `None`. An explicit `user_agent` takes precedence over `include_user_agent`. Omitting a suggestion does not remove the default `requests` UA.
- Chrome and Firefox support `windows` (default), `linux`, `macos`, `android` (phone) and `android_tablet`. Edge supports the three desktop options. The platform affects HTTP headers only. Chrome uses the reduced Android 10/K format; Firefox uses Android 14 as an example.
- `request_kind=None` keeps the profile default. Browser examples assume direct HTTPS top-level navigation (`Sec-Fetch-Site: none`). `"api"` omits Sec-Fetch, Upgrade-Insecure-Requests and navigation priority. Adjust cross-origin and subresource requests as needed. The application or HTTP client supplies Cookie, Authorization, Origin, Referer, Host and body headers.
- `header_examples.json` contains static examples. At runtime, `Accept-Encoding` reflects the decoders available to urllib3. The UA for `python_stock` and `requests_313` follows the installed `requests` version. HTTP/2 removes `Connection` and handles pseudo-headers separately.
- Edge 99/101 examples retain full build numbers. Safari 18/26 follow the reference field order and `priority`. Go defaults to the HTTP/2 example; for HTTP/1.1, specify `user_agent="Go-http-client/1.1"`. OkHttp examples omit `Accept`. The Java 8 example uses 8u181. Recommendations do not change automatically after ALPN negotiation, redirects or method changes.

## 各模板的推荐字段 / Headers by profile

[Sources / 来源](header_hints.json) · [Examples / 示例](header_examples.json) · [Session header examples / 会话请求头示例](MIGRATION_0.3.md)

| Profile | Kind / 类型 | UA hint / UA 提示 | Recommendation / 建议 |
| --- | --- | --- | --- |
| `360_11` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `360_7_5` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `android11_okhttp` | http-client-example | default | Connection, Accept-Encoding, User-Agent |
| `boringssl` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `chrome110` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language |
| `chrome120` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language |
| `chrome136` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language, priority |
| `chrome150` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language, priority |
| `chrome158` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language, priority |
| `curl_openssl` | http-client-example | default | User-Agent, Accept, Accept-Encoding |
| `dotnet8_openssl` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `edge101` | browser-navigation | windows, linux, macos | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language |
| `edge157` | browser-navigation | windows, linux, macos | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language, priority |
| `edge99` | browser-navigation | windows, linux, macos | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language |
| `firefox120_auto` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, TE |
| `firefox133` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `firefox135` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `firefox144` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `firefox148` | browser-navigation | windows, linux, macos, android, android_tablet | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `gnutls` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `go_net_http` | http-client-example | default | Accept-Encoding, User-Agent |
| `httpx_h1` | http-client-example | default | Accept, Accept-Encoding, Connection, User-Agent |
| `httpx_h2` | http-client-example | default | Accept, Accept-Encoding, Connection, User-Agent |
| `ios12_1` | browser-navigation | default | Connection, User-Agent, Accept, Accept-Encoding, Accept-Language |
| `ios13` | browser-navigation | default | Connection, User-Agent, Accept, Accept-Encoding, Accept-Language |
| `ios14` | browser-navigation | default | Connection, User-Agent, Accept, Accept-Encoding, Accept-Language |
| `ios_app13` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `java17_jsse` | http-client-example | default | User-Agent, Accept, Connection, Accept-Encoding |
| `java8_jsse` | http-client-example | default | User-Agent, Accept, Connection, Accept-Encoding |
| `mbedtls` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `mesh_android2` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `mesh_ios2` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `mms_ios` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `node_h1` | http-client-example | default | Connection, Accept, Accept-Language, Sec-Fetch-Mode, User-Agent, Accept-Encoding |
| `node_h2` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `okhttp4_android_10` | http-client-example | default | Connection, Accept-Encoding, User-Agent |
| `okhttp4_android_7` | http-client-example | default | Connection, Accept-Encoding, User-Agent |
| `okhttp4_android_8` | http-client-example | default | Connection, Accept-Encoding, User-Agent |
| `okhttp4_android_9` | http-client-example | default | Connection, Accept-Encoding, User-Agent |
| `openssl_1_0_2` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `openssl_1_1_1` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `python_stock` | http-client-example | default | User-Agent, Accept-Encoding, Accept, Connection |
| `requests_313` | http-client-example | default | User-Agent, Accept-Encoding, Accept, Connection |
| `rustls` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `safari16_auto` | browser-navigation | default | Connection, User-Agent, Accept, Accept-Encoding, Accept-Language |
| `safari180_ios` | browser-navigation | default | Connection, Sec-Fetch-Dest, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Accept-Language, priority, Accept-Encoding |
| `safari18_macos` | browser-navigation | default | Connection, Sec-Fetch-Dest, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Accept-Language, priority, Accept-Encoding |
| `safari26_macos` | browser-navigation | default | Connection, Sec-Fetch-Dest, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Accept-Language, priority, Accept-Encoding |
| `safari_ios26` | browser-navigation | default | Connection, Sec-Fetch-Dest, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Accept-Language, priority, Accept-Encoding |
| `safari_ios_18_0` | browser-navigation | default | Connection, Sec-Fetch-Dest, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Accept-Language, priority, Accept-Encoding |
| `safari_ios_26_0` | browser-navigation | default | Connection, Sec-Fetch-Dest, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Accept-Language, priority, Accept-Encoding |
| `tor145` | browser-navigation | default | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Sec-GPC, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `windows_curl_schannel` | http-client-example | default | User-Agent, Accept, Accept-Encoding |
| `windows_dotnet_schannel` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `wolfssl` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |

[All header and UA examples / 全部推荐头与 UA](header_examples.json)

## Sources and limitations / 来源与限制

### 360_11

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
No reliable version-matched 360 header capture was found. Do not infer Chromium major from 360 product version or advertise modern UA-CH.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### 360_7_5

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
No reliable version-matched 360 header capture was found. Do not infer Chromium major from 360 product version or advertise modern UA-CH.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### android11_okhttp

OkHttp 4.12.0 GET example: the bridge adds gzip before User-Agent. It does not set Accept. The Android version alone does not identify the library version.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### boringssl

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### chrome110

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.
Windows, Linux x86_64 and macOS UA variants are desktop examples, not independent TLS captures. Chromium platform hints follow the selected UA.
Android phone and tablet UA examples follow Chromium UA reduction from Chrome 110. Platform changes HTTP hints only, not the TLS engine.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/chrome_110.0.5481.177_win10.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://www.chromium.org/updates/ua-reduction/

### chrome120

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.
Windows, Linux x86_64 and macOS UA variants are desktop examples, not independent TLS captures. Chromium platform hints follow the selected UA.
Android phone and tablet UA examples follow Chromium UA reduction from Chrome 110. Platform changes HTTP hints only, not the TLS engine.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/chrome_120.0.6099.109_macOS.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://www.chromium.org/updates/ua-reduction/

### chrome136

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.
Windows, Linux x86_64 and macOS UA variants are desktop examples, not independent TLS captures. Chromium platform hints follow the selected UA.
Android phone and tablet UA examples follow Chromium UA reduction from Chrome 110. Platform changes HTTP hints only, not the TLS engine.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/chrome_136.0.7103.93.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://www.chromium.org/updates/ua-reduction/

### chrome150

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.
Windows, Linux x86_64 and macOS UA variants are desktop examples, not independent TLS captures. Chromium platform hints follow the selected UA.
Android phone and tablet UA examples follow Chromium UA reduction from Chrome 110. Platform changes HTTP hints only, not the TLS engine.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/chrome_150.0.7871.127_macOS.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://www.chromium.org/updates/ua-reduction/

### chrome158

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.
Windows, Linux x86_64 and macOS UA variants are desktop examples, not independent TLS captures. Chromium platform hints follow the selected UA.
Android phone and tablet UA examples follow Chromium UA reduction from Chrome 110. Platform changes HTTP hints only, not the TLS engine.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://www.chromium.org/updates/ua-reduction/

### curl_openssl

curl CLI 8.22.0 UA and Accept from a Windows loopback test; also offered as a CLI example with OpenSSL. Not a libcurl default. Identity explicitly requests no content coding.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/curl/curl/master/lib/http.c
- https://raw.githubusercontent.com/curl/curl/master/src/tool_getparam.c

### dotnet8_openssl

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
HttpClient does not have a universal default UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/dotnet/runtime/main/src/libraries/System.Net.Http/src/System/Net/Http/SocketsHttpHandler/HttpConnection.cs

### edge101

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.
Windows, Linux x86_64 and macOS UA variants are desktop examples, not independent TLS captures. Chromium platform hints follow the selected UA.
Full Chrome and Edge version numbers come from the same public Windows sample. Other OS variants are illustrative.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/edge_101.0.1210.47_win10.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/

### edge157

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.
Windows, Linux x86_64 and macOS UA variants are desktop examples, not independent TLS captures. Chromium platform hints follow the selected UA.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/

### edge99

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.
Windows, Linux x86_64 and macOS UA variants are desktop examples, not independent TLS captures. Chromium platform hints follow the selected UA.
Full Chrome and Edge version numbers come from the same public Windows sample. Other OS variants are illustrative.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/edge_99.0.1150.30_win10.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/

### firefox120_auto

Desktop Firefox UA examples default to Windows. Android 14 is an illustrative OS; phone and tablet follow the MDN Firefox Android format. No separate mobile TLS capture.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_120_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/User-Agent/Firefox

### firefox133

Desktop Firefox UA examples default to Windows. Android 14 is an illustrative OS; phone and tablet follow the MDN Firefox Android format. No separate mobile TLS capture.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/firefox_133.0.3_linux.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/User-Agent/Firefox

### firefox135

Desktop Firefox UA examples default to Windows. Android 14 is an illustrative OS; phone and tablet follow the MDN Firefox Android format. No separate mobile TLS capture.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/firefox_135.0.1_linux.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/User-Agent/Firefox

### firefox144

Desktop Firefox UA examples default to Windows. Android 14 is an illustrative OS; phone and tablet follow the MDN Firefox Android format. No separate mobile TLS capture.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/firefox_144.0.0_linux.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/User-Agent/Firefox

### firefox148

Desktop Firefox UA examples default to Windows. Android 14 is an illustrative OS; phone and tablet follow the MDN Firefox Android format. No separate mobile TLS capture.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/User-Agent/Firefox

### gnutls

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### go_net_http

HTTP/2 GET example (Go 1.26.5). Header suggestions are static, not selected after ALPN. For HTTP/1.1 use user_agent="Go-http-client/1.1". Ranges, method and compression settings can affect gzip.

- https://raw.githubusercontent.com/golang/go/master/src/net/http/request.go
- https://raw.githubusercontent.com/golang/go/master/src/net/http/transport.go
- https://github.com/golang/go/blob/go1.26.5/src/net/http/h2_bundle.go
- https://github.com/golang/go/blob/go1.26.5/src/net/http/internal/httpcommon/httpcommon.go

### httpx_h1

HTTPX 0.28.1, CPython 3.13 / OpenSSL 3.0. The example includes the UA by default; Accept-Encoding follows the available response decoders.

- https://github.com/encode/httpx/blob/0.28.1/httpx/_client.py

### httpx_h2

HTTPX 0.28.1, CPython 3.13 / OpenSSL 3.0. The example includes the UA by default; Accept-Encoding follows the available response decoders.

- https://github.com/encode/httpx/blob/0.28.1/httpx/_client.py

### ios12_1

Legacy navigation example. No Sec-Fetch fields before Safari 16.4.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/

### ios13

Legacy navigation example. No Sec-Fetch fields before Safari 16.4.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/

### ios14

Legacy navigation example. No Sec-Fetch fields before Safari 16.4.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/

### ios_app13

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
App-specific template; bundle/version/authentication/cookies and request context were not publicly verified. Do not substitute a Safari UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://developer.apple.com/documentation/foundation/urlrequest

### java17_jsse

HttpURLConnection example (Java 8u181 from a local reference, Java 17 major-only). JSSE alone does not identify an HTTP client. Use the actual JRE version. Accept-Encoding identity is explicit.

- https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.base/share/classes/sun/net/www/protocol/http/HttpURLConnection.java
- https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.net.http/share/classes/jdk/internal/net/http/HttpRequestImpl.java

### java8_jsse

HttpURLConnection example (Java 8u181 from a local reference, Java 17 major-only). JSSE alone does not identify an HTTP client. Use the actual JRE version. Accept-Encoding identity is explicit.

- https://raw.githubusercontent.com/openjdk/jdk8u/master/jdk/src/share/classes/sun/net/www/protocol/http/HttpURLConnection.java
- https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.net.http/share/classes/jdk/internal/net/http/HttpRequestImpl.java

### mbedtls

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### mesh_android2

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
App-specific template; bundle/version/authentication/cookies and request context were not publicly verified. Do not substitute a Safari UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://developer.apple.com/documentation/foundation/urlrequest

### mesh_ios2

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
App-specific template; bundle/version/authentication/cookies and request context were not publicly verified. Do not substitute a Safari UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://developer.apple.com/documentation/foundation/urlrequest

### mms_ios

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
App-specific template; bundle/version/authentication/cookies and request context were not publicly verified. Do not substitute a Safari UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://developer.apple.com/documentation/foundation/urlrequest

### node_h1

Node 24.18.0 fetch HTTP/1 example from a local echo test, not a default for core http or HTTP/2. Compression limited to gzip/deflate.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/nodejs/node/main/lib/internal/http/client.js

### node_h2

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
Node core http/http2 does not imply fetch/Undici headers; the two APIs must not be mixed.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/nodejs/node/main/lib/internal/http2/core.js

### okhttp4_android_10

OkHttp 4.12.0 GET example: the bridge adds gzip before User-Agent. It does not set Accept. The Android version alone does not identify the library version.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### okhttp4_android_7

OkHttp 4.12.0 GET example: the bridge adds gzip before User-Agent. It does not set Accept. The Android version alone does not identify the library version.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### okhttp4_android_8

OkHttp 4.12.0 GET example: the bridge adds gzip before User-Agent. It does not set Accept. The Android version alone does not identify the library version.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### okhttp4_android_9

OkHttp 4.12.0 GET example: the bridge adds gzip before User-Agent. It does not set Accept. The Android version alone does not identify the library version.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### openssl_1_0_2

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### openssl_1_1_1

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### python_stock

Python `requests` example; UA and supported encodings follow the installed `requests`/urllib3, not a fixed Python TLS identity.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py

### requests_313

`requests` on CPython 3.13 / OpenSSL 3.0. The optional UA reflects the installed `requests` version.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py

### rustls

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### safari16_auto

Legacy navigation example. No Sec-Fetch fields before Safari 16.4.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/

### safari180_ios

Navigation field order and Priority follow the public HTTP/2 example. This is not a device capture from this project.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/safari_18.0_iOS.yaml

### safari18_macos

Navigation field order and Priority follow the public HTTP/2 example. This is not a device capture from this project.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/safari_18.0_macOS.yaml

### safari26_macos

Navigation field order and Priority follow the public HTTP/2 example. This is not a device capture from this project.
Prefer WebKit and MDN over conflicting public examples: iOS 26 uses iPhone OS 18_6. Safari 26.0 omits zstd (26.3+).

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/safari_26.0_macOS.yaml

### safari_ios26

Navigation field order and Priority follow the public HTTP/2 example. This is not a device capture from this project.
Prefer WebKit and MDN over conflicting public examples: iOS 26 uses iPhone OS 18_6. Safari 26.0 omits zstd (26.3+).

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/safari_26.0_iOS.yaml

### safari_ios_18_0

Navigation field order and Priority follow the public HTTP/2 example. This is not a device capture from this project.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/safari_18.0_iOS.yaml

### safari_ios_26_0

Navigation field order and Priority follow the public HTTP/2 example. This is not a device capture from this project.
Prefer WebKit and MDN over conflicting public examples: iOS 26 uses iPhone OS 18_6. Safari 26.0 omits zstd (26.3+).

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/safari_26.0_iOS.yaml

### tor145

Fixed macOS Firefox 128 navigation example based on the curl_cffi tor145 reference.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/tor_14.5_macOS.yaml
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Accept-Language
- https://www.w3.org/TR/fetch-metadata/

### windows_curl_schannel

curl CLI 8.22.0 UA and Accept from a Windows loopback test; also offered as a CLI example with OpenSSL. Not a libcurl default. Identity explicitly requests no content coding.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/curl/curl/master/lib/http.c
- https://raw.githubusercontent.com/curl/curl/master/src/tool_getparam.c

### windows_dotnet_schannel

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
HttpClient does not have a universal default UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/dotnet/runtime/main/src/libraries/System.Net.Http/src/System/Net/Http/SocketsHttpHandler/HttpConnection.cs

### wolfssl

Minimal HTTP application example (`Accept: */*`, `Accept-Encoding: identity`, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
