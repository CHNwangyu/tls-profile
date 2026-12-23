# tls-profile

为 Python `requests` 的 HTTPS 请求选择 TLS 和 HTTP/2 配置。

Use TLS and HTTP/2 profiles with your existing `requests` code.

## 快速开始 / Quick start

```bash
python -m pip install -U tls-profile
```

```python
import requests
import tls_profile as tp

tp.enable("chrome136")
headers = tp.recommended_headers("chrome136")
response = requests.get("https://example.com/", headers=headers, timeout=10)
print(response.status_code)
tp.disable()
```

`enable()` 不自动添加请求头。上例显式传入推荐头和 User-Agent。

Suggested headers are optional. The example passes them explicitly, including the User-Agent.

## 公开接口 / Public API

| 调用 / Call | 用途 / Purpose |
| --- | --- |
| `tp.enable(profile)` | 全局启用模板或配置字典 / Enable a profile or configuration dictionary globally |
| `tp.disable()` | 移除全局补丁 / Restore the original transport |
| `tp.Session(profile)` | 创建独立会话 / Create a separate session |
| `tp.Adapter(profile)` | 为已有会话创建适配器 / Create an adapter for an existing session |
| `tp.recommended_headers(profile)` | 获取推荐请求头（含可用的 UA） / Get suggested headers, including a UA when available |
| `tp.available_profiles()` | 列出内置模板 / List built-in profiles |
| `tp.profile_info(profile)` | 查看模板详情 / Inspect a profile |
| `tp.diagnostics()` | 查看补丁状态和环境 / Check patch status and runtime versions |

自定义配置可省略 `base` / Custom configuration without `base`: `tp.enable({"tls_min": "1.3"})`.

## 支持范围 / Compatibility

- 常规 64 位 / Regular 64-bit CPython: 3.10–3.14, 3.15.0–3.15.3
- Windows x64 · Linux x86_64 / aarch64 (glibc ≥ 2.17) · macOS 11+ Intel / Apple Silicon
- `requests>=2.30,<2.35` · `urllib3>=2.0.2,<2.9` · `h2>=4,<5`

[中文文档](https://github.com/CHNwangyu/tls-profile#中文) · [English](https://github.com/CHNwangyu/tls-profile#english) · [全部模板 / Profiles](https://github.com/CHNwangyu/tls-profile/blob/main/docs/PROFILES.md) · [自定义配置 / Configuration](https://github.com/CHNwangyu/tls-profile/blob/main/docs/TLS_TEMPLATE.md)
