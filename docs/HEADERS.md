# Header recommendations / 推荐请求头

Version 0.2.9. All 52 profiles have explicit header guidance and provenance. / 52 个模板均有明确建议及来源。

These are opt-in examples, not a claim of full real-browser captures. Browser examples assume a direct HTTPS top-level navigation (`Sec-Fetch-Site: none`). Change Fetch metadata for other origins/subresources. Cookie, Authorization, Origin, Referer, Host and request-body headers depend on business context and are never fabricated. / 这些是显式启用的示例，浏览器头按直接 HTTPS 顶层导航；跨站、资源、API 请求需调整。Cookie、鉴权、Origin、Referer、Host 和正文头由业务决定。

Minimal HTTP examples are explicitly marked below. Their UA remains None where the TLS template cannot identify an HTTP application. / 无法从 TLS 推断 HTTP 客户端的模板采用下表明确标注的最小 HTTP 示例，UA 保持 None，由业务提供。

```python
import tls_profile
headers = tls_profile.recommended_headers("go_net_http", include_user_agent=True)
print(headers)
print(tls_profile.header_hint_info("go_net_http"))
```

Accept-Encoding is limited to installed urllib3 decoders; identity means no content coding. Public helper calls do not modify any Session. Session browser_headers=True explicitly applies examples; request headers take precedence. / 压缩协商取决于已安装解码器；identity 表示不使用内容编码。查询不修改 Session，显式 browser_headers=True 才应用，单次请求头优先。

| Profile | Kind / 类型 | UA hint / UA 提示 | Recommendation / 建议 |
| --- | --- | --- | --- |
| `360_11` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `360_7_5` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `android11_okhttp` | http-client-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `boringssl` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `chrome110` | browser-navigation | available / 有 | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language |
| `chrome120` | browser-navigation | available / 有 | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language |
| `chrome136` | browser-navigation | available / 有 | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language, priority |
| `chrome150` | browser-navigation | available / 有 | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language, priority |
| `chrome158` | browser-navigation | available / 有 | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language, priority |
| `curl_openssl` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `dotnet8_openssl` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `edge101` | browser-navigation | available / 有 | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language |
| `edge157` | browser-navigation | available / 有 | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language, priority |
| `edge99` | browser-navigation | available / 有 | Connection, sec-ch-ua, sec-ch-ua-mobile, sec-ch-ua-platform, upgrade-insecure-requests, User-Agent, Accept, Sec-Fetch-Site, Sec-Fetch-Mode, Sec-Fetch-User, Sec-Fetch-Dest, Accept-Encoding, Accept-Language |
| `firefox120_auto` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, TE |
| `firefox133` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `firefox135` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `firefox144` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `firefox148` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `gnutls` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `go_net_http` | http-client-example | available / 有 | Connection, User-Agent, Accept-Encoding |
| `ios12_1` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Encoding, Accept-Language |
| `ios13` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Encoding, Accept-Language |
| `ios14` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Encoding, Accept-Language |
| `ios_app13` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `java17_jsse` | http-client-example | available / 有 | Connection, User-Agent, Accept, Accept-Encoding |
| `java8_jsse` | http-client-example | available / 有 | Connection, User-Agent, Accept, Accept-Encoding |
| `mbedtls` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `mesh_android2` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `mesh_ios2` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `mms_ios` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `node_h1` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `node_h2` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `okhttp4_android_10` | http-client-example | available / 有 | Connection, User-Agent, Accept, Accept-Encoding |
| `okhttp4_android_7` | http-client-example | available / 有 | Connection, User-Agent, Accept, Accept-Encoding |
| `okhttp4_android_8` | http-client-example | available / 有 | Connection, User-Agent, Accept, Accept-Encoding |
| `okhttp4_android_9` | http-client-example | available / 有 | Connection, User-Agent, Accept, Accept-Encoding |
| `openssl_1_0_2` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `openssl_1_1_1` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `python_stock` | http-client-example | available / 有 | Connection, User-Agent, Accept, Accept-Encoding |
| `rustls` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `safari16_auto` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Encoding, Accept-Language |
| `safari180_ios` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Accept-Encoding, Accept-Language |
| `safari18_macos` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Accept-Encoding, Accept-Language |
| `safari26_macos` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Accept-Encoding, Accept-Language |
| `safari_ios26` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Accept-Encoding, Accept-Language |
| `safari_ios_18_0` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Accept-Encoding, Accept-Language |
| `safari_ios_26_0` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Accept-Encoding, Accept-Language |
| `tor145` | browser-navigation | available / 有 | Connection, User-Agent, Accept, Accept-Language, Accept-Encoding, Sec-GPC, Upgrade-Insecure-Requests, Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site, Sec-Fetch-User, priority, TE |
| `windows_curl_schannel` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `windows_dotnet_schannel` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |
| `wolfssl` | minimal-http-example | caller supplied / 业务指定 | Connection, Accept, Accept-Encoding |

[Full header values and UA examples for all 52 profiles / 全部推荐头值与 UA 示例](header_examples.json). Compression and Python UA depend on installed dependencies. / 压缩算法和 Python UA 随已安装依赖变化。

## Sources and limitations / 来源与限制

Fetched public upstream sources and browser reference captures on 2026-12-02; each bundled entry stores the original URL and SHA256 of the fetched snapshot. These hashes identify research snapshots, not immutable URL content. Raw snapshots and failed lookups are preserved in local reports/headers-0.2.8/sources. / 公开源于 2026-12-02 获取；包内每条记录含原始 URL 及获取快照 SHA256，URL 未来可能变化。原始快照与失败查询保存在本地报告。

### 360_11

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
No reliable version-matched 360 header capture was found. Do not infer Chromium major from 360 product version or advertise modern UA-CH.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### 360_7_5

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
No reliable version-matched 360 header capture was found. Do not infer Chromium major from 360 product version or advertise modern UA-CH.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### android11_okhttp

OkHttp bridge adds gzip and User-Agent; Accept */* is an application-level suggestion. Android OS version does not identify the OkHttp release. okhttp4_* uses 4.12.0 as a representative v4 example; android11_okhttp needs the application UA.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### boringssl

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### chrome110

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/chrome_110.0.5481.177_win10.yaml

### chrome120

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/chrome_120.0.6099.109_macOS.yaml

### chrome136

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/chrome_136.0.7103.93.yaml

### chrome150

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/chrome_150.0.7871.127_macOS.yaml

### chrome158

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json

### curl_openssl

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
curl CLI and libcurl differ; version and --compressed are caller choices.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/curl/curl/master/lib/http.c
- https://raw.githubusercontent.com/curl/curl/master/src/tool_getparam.c

### dotnet8_openssl

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
HttpClient does not have a universal default UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/dotnet/runtime/main/src/libraries/System.Net.Http/src/System/Net/Http/SocketsHttpHandler/HttpConnection.cs

### edge101

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/edge_101.0.1210.47_win10.yaml

### edge157

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json

### edge99

Windows desktop navigation example. UA-CH is version-derived; the profile name alone does not establish OS or request context.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/chromium/chromium/main/components/embedder_support/user_agent_utils.cc
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/edge_99.0.1150.30_win10.yaml

### firefox120_auto

Windows navigation example; Tor retains the established macOS Firefox 128 UA reference.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_120_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json

### firefox133

Windows navigation example; Tor retains the established macOS Firefox 128 UA reference.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/firefox_133.0.3_linux.yaml

### firefox135

Windows navigation example; Tor retains the established macOS Firefox 128 UA reference.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/firefox_135.0.1_linux.yaml

### firefox144

Windows navigation example; Tor retains the established macOS Firefox 128 UA reference.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/firefox_144.0.0_linux.yaml

### firefox148

Windows navigation example; Tor retains the established macOS Firefox 128 UA reference.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json

### gnutls

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### go_net_http

Go net/http default UA and GET gzip behavior. Request method, ranges and compression options can change actual headers.

- https://raw.githubusercontent.com/golang/go/master/src/net/http/request.go
- https://raw.githubusercontent.com/golang/go/master/src/net/http/transport.go

### ios12_1

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### ios13

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### ios14

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### ios_app13

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
App-specific template; bundle/version/authentication/cookies and request context were not publicly verified. Do not substitute a Safari UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://developer.apple.com/documentation/foundation/urlrequest

### java17_jsse

Example chooses HttpURLConnection. Java 17 java.net.http instead sends Java-http-client/<runtime version>. JSSE alone does not specify HTTP headers. UA major-only hints are examples; substitute the real JRE version. Accept-Encoding identity is an explicit application choice, not an upstream default.

- https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.base/share/classes/sun/net/www/protocol/http/HttpURLConnection.java
- https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.net.http/share/classes/jdk/internal/net/http/HttpRequestImpl.java

### java8_jsse

Example chooses HttpURLConnection. Java 17 java.net.http instead sends Java-http-client/<runtime version>. JSSE alone does not specify HTTP headers. UA major-only hints are examples; substitute the real JRE version. Accept-Encoding identity is an explicit application choice, not an upstream default.

- https://raw.githubusercontent.com/openjdk/jdk8u/master/jdk/src/share/classes/sun/net/www/protocol/http/HttpURLConnection.java
- https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.net.http/share/classes/jdk/internal/net/http/HttpRequestImpl.java

### mbedtls

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### mesh_android2

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
App-specific template; bundle/version/authentication/cookies and request context were not publicly verified. Do not substitute a Safari UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://developer.apple.com/documentation/foundation/urlrequest

### mesh_ios2

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
App-specific template; bundle/version/authentication/cookies and request context were not publicly verified. Do not substitute a Safari UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://developer.apple.com/documentation/foundation/urlrequest

### mms_ios

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
App-specific template; bundle/version/authentication/cookies and request context were not publicly verified. Do not substitute a Safari UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://developer.apple.com/documentation/foundation/urlrequest

### node_h1

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
Node core http/http2 does not imply fetch/Undici headers; the two APIs must not be mixed.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/nodejs/node/main/lib/internal/http/client.js

### node_h2

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
Node core http/http2 does not imply fetch/Undici headers; the two APIs must not be mixed.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/nodejs/node/main/lib/internal/http2/core.js

### okhttp4_android_10

OkHttp bridge adds gzip and User-Agent; Accept */* is an application-level suggestion. Android OS version does not identify the OkHttp release. okhttp4_* uses 4.12.0 as a representative v4 example; android11_okhttp needs the application UA.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### okhttp4_android_7

OkHttp bridge adds gzip and User-Agent; Accept */* is an application-level suggestion. Android OS version does not identify the OkHttp release. okhttp4_* uses 4.12.0 as a representative v4 example; android11_okhttp needs the application UA.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### okhttp4_android_8

OkHttp bridge adds gzip and User-Agent; Accept */* is an application-level suggestion. Android OS version does not identify the OkHttp release. okhttp4_* uses 4.12.0 as a representative v4 example; android11_okhttp needs the application UA.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### okhttp4_android_9

OkHttp bridge adds gzip and User-Agent; Accept */* is an application-level suggestion. Android OS version does not identify the OkHttp release. okhttp4_* uses 4.12.0 as a representative v4 example; android11_okhttp needs the application UA.

- https://raw.githubusercontent.com/square/okhttp/parent-4.12.0/okhttp/src/main/kotlin/okhttp3/internal/http/BridgeInterceptor.kt

### openssl_1_0_2

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### openssl_1_1_1

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### python_stock

Python Requests example; UA and supported encodings follow the installed Requests/urllib3, not a fixed Python TLS identity.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py

### rustls

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md

### safari16_auto

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### safari180_ios

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### safari18_macos

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### safari26_macos

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### safari_ios26

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### safari_ios_18_0

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### safari_ios_26_0

Navigation example. Safari 26 iOS uses the frozen iPhone OS 18_6 token documented by WebKit. Safari 26.0 does not advertise zstd (MDN: 26.3+).
Public curl-impersonate Safari 26 signatures conflict with WebKit UA and MDN zstd evidence; those fields follow WebKit/MDN. Unverified Safari priority is omitted.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Sec-Fetch-Site.json
- https://webkit.org/blog/17333/webkit-features-in-safari-26-0/

### tor145

Windows navigation example; Tor retains the established macOS Firefox 128 UA reference.

- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/guides/content_negotiation/list_of_default_accept_values/index.md
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Accept-Encoding.json
- https://raw.githubusercontent.com/mozilla-firefox/firefox/FIREFOX_133_0_RELEASE/modules/libpref/init/all.js
- https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Priority.json
- https://raw.githubusercontent.com/lexiforest/curl-impersonate/main/tests/signatures/tor_14.5_macOS.yaml

### windows_curl_schannel

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
curl CLI and libcurl differ; version and --compressed are caller choices.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/curl/curl/master/lib/http.c
- https://raw.githubusercontent.com/curl/curl/master/src/tool_getparam.c

### windows_dotnet_schannel

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.
HttpClient does not have a universal default UA.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
- https://raw.githubusercontent.com/dotnet/runtime/main/src/libraries/System.Net.Http/src/System/Net/Http/SocketsHttpHandler/HttpConnection.cs

### wolfssl

Minimal HTTP application example (Accept */*, Accept-Encoding identity, HTTP/1 keep-alive). No unique browser/app headers or UA can be inferred from this TLS template. Supply the actual client UA and endpoint-specific Accept; no native-header fidelity claim.

- https://raw.githubusercontent.com/psf/requests/main/src/requests/utils.py
- https://raw.githubusercontent.com/mdn/content/main/files/en-us/web/http/reference/headers/accept/index.md
