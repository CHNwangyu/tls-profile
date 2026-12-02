# All fingerprints / 全部指纹：tls-profile 0.2.9

[Usage / 用法](https://github.com/CHNwangyu/tls-profile#english) · [JSON](profiles.json) · [CSV](profiles.csv)

All **52** public names are extracted from the published Windows wheel and checked against the Linux wheel. Values below are the package's expected baselines, not a new capture of every client. Actual negotiated results can depend on the server. A shared engine does not imply an independent browser implementation.

下列 **52** 个公开名称及值来自已发布 wheel 的包内元数据，并与 Linux 包核对。它们是包内预期基线，不是重新抓取每一种真实客户端；实际协商结果受服务端影响。`—` 表示没有该值，ALPN 字段保留模板声明内容；旧版 SPDY 声明不代表本库支持发送 SPDY 请求。

## Templates, engines and TLS / 模板、引擎与 TLS

| Public profile / 公开名称 | Engine | TLS min–max | ALPN | Expected JA4 / 预期 JA4 |
| --- | --- | --- | --- | --- |
| `360_11` | `360_11` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1615h2_46e7e9700bed_eb153343c55e` |
| `360_7_5` | `360_7_5` | 1.2–1.2 | `spdy/2`, `spdy/3`, `spdy/3.1`, `http/1.1` | `t12d2010h1_0bf03fa604e3_736b2a1ed4d3` |
| `android11_okhttp` | `android11_okhttp` | 1.2–1.2 | — | `t12d127_d34a8e72043a_036209cd1ead` |
| `boringssl` | `boringssl` | 1.2–1.3 | — | `t13d1710_5b57614c22b0_78e6aca7449b` |
| `chrome110` | `chrome110` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1516h2_8daaf6152771_e5627efa2ab1` |
| `chrome120` | `chrome120` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1515h2_8daaf6152771_f37e75b10bcc` |
| `chrome136` | `chrome136` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1515h2_8daaf6152771_22334254f9f7` |
| `chrome150` | `chrome150` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1515h2_8daaf6152771_eac8ad812b09` |
| `chrome158` | `chrome158` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1516h2_8daaf6152771_447d952d5833` |
| `curl_openssl` | `curl_openssl` | 1.2–1.3 | `http/1.1` | `t13d3113h1_e8f1e7e78f70_ce5650b735ce` |
| `dotnet8_openssl` | `dotnet8_openssl` | 1.2–1.3 | — | `t13d3111_e8f1e7e78f70_f6eeaf393d2e` |
| `edge101` | `chrome110` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1516h2_8daaf6152771_e5627efa2ab1` |
| `edge157` | `chrome150` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1515h2_8daaf6152771_eac8ad812b09` |
| `edge99` | `chrome110` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1516h2_8daaf6152771_e5627efa2ab1` |
| `firefox120_auto` | `firefox120_auto` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1714h2_5b57614c22b0_37205ffde759` |
| `firefox133` | `firefox133` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1715h2_5b57614c22b0_8fb63dbc839a` |
| `firefox135` | `firefox135` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1714h2_5b57614c22b0_37205ffde759` |
| `firefox144` | `firefox144` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1716h2_5b57614c22b0_ddc8930e364f` |
| `firefox148` | `firefox148` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1916h2_4d8ed5baf28e_ddc8930e364f` |
| `gnutls` | `gnutls` | 1.2–1.3 | — | `t13d7511_479067518aa3_fb8d5ffd48c1` |
| `go_net_http` | `go_net_http` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1312h2_f57a46bbacb6_ab7e3b40a677` |
| `ios12_1` | `ios12_1` | 1.2–1.2 | `h2`, `h2-16`, `h2-15`, `h2-14`, `spdy/3.1`, `spdy/3`, `` | `t12d2310h2_f91c41aead95_12b7a1cb7c36` |
| `ios13` | `ios13` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2613h2_2802a3db6c62_845d286b0d67` |
| `ios14` | `ios14` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2613h2_2802a3db6c62_845d286b0d67` |
| `ios_app13` | `ios_app13` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1312h2_f57a46bbacb6_38ba08824cc9` |
| `java17_jsse` | `java17_jsse` | 1.2–1.3 | — | `t13d3112_1d947a95fc68_7e1102d2036b` |
| `java8_jsse` | `java8_jsse` | 1.2–1.2 | — | `t12d435_1ce71f0edbb1_0dfbe928fe2b` |
| `mbedtls` | `mbedtls` | 1.2–1.2 | — | `t12d807_ee0b5a6c69b8_cdbdbcd6f742` |
| `mesh_android2` | `mesh_android2` | 1.2–1.2 | `http/1.1` | `t12d149h1_c866b44c5a26_b39be8c56a14` |
| `mesh_ios2` | `mesh_ios2` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1712h2_0633f72d41ca_38ba08824cc9` |
| `mms_ios` | `mms_ios` | 1.2–1.3 | — | `t13d1810_e8a523a41297_78e6aca7449b` |
| `node_h1` | `node_h1` | 1.2–1.3 | — | `t13d5211_b262b3658495_8e6e362c5eac` |
| `node_h2` | `node_h2` | 1.2–1.3 | `h2` | `t13d5212h2_b262b3658495_8e6e362c5eac` |
| `okhttp4_android_10` | `okhttp_android10` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1513h2_8daaf6152771_eca864cca44a` |
| `okhttp4_android_7` | `okhttp_android7` | 1.2–1.2 | `h2`, `http/1.1` | `t12d128h2_d34a8e72043a_31a7e1922da8` |
| `okhttp4_android_8` | `okhttp_android8` | 1.2–1.2 | `h2`, `http/1.1` | `t12d129h2_d34a8e72043a_e08eabe7240f` |
| `okhttp4_android_9` | `okhttp_android9` | 1.2–1.2 | `h2`, `http/1.1` | `t12d129h2_d34a8e72043a_b39be8c56a14` |
| `openssl_1_0_2` | `openssl_1_0_2` | 1.2–1.2 | — | `t12d866_e18388e7f3a3_a1e935682795` |
| `openssl_1_1_1` | `openssl_1_1_1` | 1.2–1.3 | — | `t13d3110_e8f1e7e78f70_5ac7197df9d2` |
| `python_stock` | `python_stock` | 1.2–1.3 | `http/1.1` | `t13d1812h1_85036bcba153_b26ce05bbdd6` |
| `rustls` | `rustls` | 1.2–1.3 | — | `t13d1010_61a7ad8aa9b6_3fcd1a44f3e3` |
| `safari16_auto` | `safari16_auto` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2012h2_a09f3c656075_38ba08824cc9` |
| `safari180_ios` | `safari180_ios` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2012h2_a09f3c656075_1ee066b2a118` |
| `safari18_macos` | `safari18_macos` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2014h2_a09f3c656075_e42f34c56612` |
| `safari26_macos` | `safari26_macos` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2014h2_a09f3c656075_d0a99439f9b1` |
| `safari_ios26` | `safari_ios26` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2012h2_a09f3c656075_1ee066b2a118` |
| `safari_ios_18_0` | `safari_ios_18_0` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2014h2_a09f3c656075_14788d8d241b` |
| `safari_ios_26_0` | `safari_ios_26_0` | 1.2–1.3 | `h2`, `http/1.1` | `t13d2014h2_a09f3c656075_e42f34c56612` |
| `tor145` | `tor145` | 1.2–1.3 | `h2`, `http/1.1` | `t13d1512h2_8daaf6152771_40c704383e9d` |
| `windows_curl_schannel` | `windows_curl_schannel` | 1.2–1.3 | `http/1.1` | `t13d2013h1_2b729b4bf6f3_e24568c0d440` |
| `windows_dotnet_schannel` | `windows_dotnet_schannel` | 1.2–1.3 | — | `t13d2011_2b729b4bf6f3_36bf25f296df` |
| `wolfssl` | `wolfssl` | 1.2–1.3 | — | `t13d578_600ce034dffb_51056af69cb2` |

## HTTP/2 baselines / HTTP/2 基线

`expected_h2()` returns the raw Akamai string, while `expected_h2_hash()` returns its MD5. Both return `None` without H2. / 前者为原始字符串，后者为 MD5；无 H2 时均为 `None`。

| Profile | Expected H2 / 预期 H2 | H2 MD5 |
| --- | --- | --- |
| `360_11` | `1:65536;2:0;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `52d84b11737d980aef856699f885ca86` |
| `360_7_5` | — | — |
| `android11_okhttp` | — | — |
| `boringssl` | — | — |
| `chrome110` | `1:65536;2:0;3:1000;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `a345a694846ad9f6c97bcc3c75adbe26` |
| `chrome120` | `1:65536;2:0;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `52d84b11737d980aef856699f885ca86` |
| `chrome136` | `1:65536;2:0;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `52d84b11737d980aef856699f885ca86` |
| `chrome150` | `1:65536;2:0;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `52d84b11737d980aef856699f885ca86` |
| `chrome158` | `1:65536;2:0;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `52d84b11737d980aef856699f885ca86` |
| `curl_openssl` | — | — |
| `dotnet8_openssl` | — | — |
| `edge101` | `1:65536;3:1000;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `4f04edce68a7ecbe689edce7bf5f23f3` |
| `edge157` | `1:65536;2:0;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `52d84b11737d980aef856699f885ca86` |
| `edge99` | `1:65536;3:1000;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | `4f04edce68a7ecbe689edce7bf5f23f3` |
| `firefox120_auto` | `1:65536;2:0;4:131072;5:16384\|12517377\|0\|m,p,a,s` | `6ea73faa8fc5aac76bded7bd238f6433` |
| `firefox133` | `1:65536;2:0;4:131072;5:16384\|12517377\|0\|m,p,a,s` | `6ea73faa8fc5aac76bded7bd238f6433` |
| `firefox135` | `1:65536;2:0;4:131072;5:16384\|12517377\|0\|m,p,a,s` | `6ea73faa8fc5aac76bded7bd238f6433` |
| `firefox144` | `1:65536;2:0;4:131072;5:16384\|12517377\|0\|m,p,a,s` | `6ea73faa8fc5aac76bded7bd238f6433` |
| `firefox148` | `1:65536;2:0;4:131072;5:16384\|12517377\|0\|m,p,a,s` | `6ea73faa8fc5aac76bded7bd238f6433` |
| `gnutls` | — | — |
| `go_net_http` | `2:0;4:4194304;5:16384;6:10485760\|1073741824\|0\|a,m,p,s` | `cbcbfae223bb97a0cc79109588321a5c` |
| `ios12_1` | `2:0;3:100;4:2097152;8:1;9:1\|10420225\|0\|m,s,a,p` | `d4a2dcbfde511b5040ed5a5190a8d78b` |
| `ios13` | `2:0;3:100;4:2097152;8:1;9:1\|10420225\|0\|m,s,a,p` | `d4a2dcbfde511b5040ed5a5190a8d78b` |
| `ios14` | `2:0;3:100;4:2097152;8:1;9:1\|10420225\|0\|m,s,a,p` | `d4a2dcbfde511b5040ed5a5190a8d78b` |
| `ios_app13` | `1:4096;2:1;3:100;4:2097152;5:16384;6:4294967295\|15663105\|0\|m,s,p,a` | `c346d5593e0f9ba544d637d1c8cf73bc` |
| `java17_jsse` | — | — |
| `java8_jsse` | — | — |
| `mbedtls` | — | — |
| `mesh_android2` | — | — |
| `mesh_ios2` | `1:4096;3:100;4:2097152\|15663105\|0\|m,a,s,p` | `eb60d52085c9e8d49ec7558c37895a4e` |
| `mms_ios` | — | — |
| `node_h1` | — | — |
| `node_h2` | `\|00\|0\|p,m,a,s` | `38e36840395e07ae27bae1632ddc8b92` |
| `okhttp4_android_10` | `4:16777216\|16711681\|0\|m,p,a,s` | `605a1154008045d7e3cb3c6fb062c0ce` |
| `okhttp4_android_7` | `4:16777216\|16711681\|0\|m,p,a,s` | `605a1154008045d7e3cb3c6fb062c0ce` |
| `okhttp4_android_8` | `4:16777216\|16711681\|0\|m,p,a,s` | `605a1154008045d7e3cb3c6fb062c0ce` |
| `okhttp4_android_9` | `4:16777216\|16711681\|0\|m,p,a,s` | `605a1154008045d7e3cb3c6fb062c0ce` |
| `openssl_1_0_2` | — | — |
| `openssl_1_1_1` | — | — |
| `python_stock` | — | — |
| `rustls` | — | — |
| `safari16_auto` | `2:0;3:100;4:2097152;8:1;9:1\|10420225\|0\|m,s,a,p` | `d4a2dcbfde511b5040ed5a5190a8d78b` |
| `safari180_ios` | `2:0;3:100;4:2097152;8:1;9:1\|10420225\|0\|m,s,a,p` | `d4a2dcbfde511b5040ed5a5190a8d78b` |
| `safari18_macos` | `2:0;3:100;4:2097152;8:1;9:1\|10420225\|0\|m,s,a,p` | `d4a2dcbfde511b5040ed5a5190a8d78b` |
| `safari26_macos` | `2:0;3:100;4:2097152;8:1;9:1\|10420225\|0\|m,s,a,p` | `d4a2dcbfde511b5040ed5a5190a8d78b` |
| `safari_ios26` | `2:0;3:100;4:2097152;9:1\|10420225\|0\|m,s,a,p` | `c52879e43202aeb92740be6e8c86ea96` |
| `safari_ios_18_0` | `2:0;3:100;4:2097152;8:1;9:1\|10420225\|0\|m,s,a,p` | `d4a2dcbfde511b5040ed5a5190a8d78b` |
| `safari_ios_26_0` | `2:0;3:100;4:2097152;9:1\|10420225\|0\|m,s,a,p` | `c52879e43202aeb92740be6e8c86ea96` |
| `tor145` | `1:65536;2:0;4:131072;5:16384\|12517377\|0\|m,p,a,s` | `6ea73faa8fc5aac76bded7bd238f6433` |
| `windows_curl_schannel` | — | — |
| `windows_dotnet_schannel` | — | — |
| `wolfssl` | — | — |

ECH GREASE extension 65037 remains incomplete in Chrome/Firefox/Tor templates; Safari macOS H2 SETTINGS `8:1` is pending real-device capture validation. `360_7_5` may not connect to modern servers. These are template and validation limits. / Chrome/Firefox/Tor 尚有 ECH GREASE 缺失，Safari macOS 的 `8:1` 尚待真机核对，`360_7_5` 可能无法连接现代服务端。

## Header guidance / 推荐请求头

[All 52 header examples and provenance / 52 个推荐头示例及来源](HEADERS.md). TLS/H2 baselines are unchanged from 0.2.7; HTTP guidance now covers every template, including explicitly marked minimal application examples. / TLS 与 H2 基线与 0.2.7 相同；现有全部模板均附有请求头建议，最小应用示例已明确标注。

## Native platforms / 原生平台

Version 0.2.9 adds macOS x86_64 and arm64; all five wheels share these same 52 profile templates and header guidance. Both Mac architectures were tested on macOS 15.8.2, with a binary deployment target of 11.0+. / 0.2.9 新增 macOS x86_64 与 arm64；五个平台共用这里的 52 个模板与推荐头。两种 Mac 架构均在 15.8.2 实测，二进制部署目标为 11.0+。
