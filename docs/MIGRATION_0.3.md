# 0.2.9 → 0.3.0 · 迁移指南 / Migration

[返回首页 / README](../README.md#migration) · [推荐请求头 / Headers](HEADERS.md)

仅使用 `enable(profile)`、`disable()` 或 `Session(profile)` 的代码无需修改。旧入口已移除，没有兼容别名。

The basic enable/disable flow and plain `Session(profile)` still work. Removed names have no aliases.

| 已删除 / Removed | 现在使用 / Replacement |
| --- | --- |
| `install(p)` | `enable(p)` |
| `runtime_info()` | `diagnostics()` |
| `active_profile()` | `diagnostics()["active_profile"]`；仅表示全局补丁 / global patch only |
| `fallback_used(response)`, `fallback_reason(response)` | 原来固定返回 `False`、`None`，删掉对应判断 / remove these constant checks |
| `expected_ja4(p)` | `info = profile_info(p)` → `info["ja4"]` |
| `expected_h2(p)`, `expected_h2_hash(p)` | `info["h2"]`, `info["h2_hash"]` |
| `user_agent_hint(p)` | `recommended_headers(p).get("User-Agent")` |
| `header_hint_info(p)` | [来源与限制 / Sources and limitations](header_hints.json)；仅保留在文档 / docs only |

三个入口的独立开关 `tls_error_retry`、`legacy_server_connect`、`allow_unsafe_legacy_renegotiation` 统一要求布尔值。请将环境变量显式解析成布尔值。旧状态缺少字段时沿用原默认值。

All three entry points require real booleans for those options. Convert environment strings explicitly. Older serialized states with omitted flags keep their original defaults.

## 请求头 / Headers

用 `profile_info(p)["platforms"]` 查看可选平台，传给 `recommended_headers(p, platform=...)` 获取对应的请求头。有推荐 UA 时默认包含；要保留原来的省略行为，请传 `include_user_agent=False`。显式传入的 `user_agent` 优先。

The separate UA lookup was removed. List valid platforms with `profile_info(p)["platforms"]` and pass one to `recommended_headers(p, platform=...)`. Suggested UAs are included by default when available. Pass `include_user_agent=False` for the old default. An explicit `user_agent` takes precedence.

`Session` 不再接受 `browser_headers` 和 `user_agent`。传入这两个参数会报 `TypeError`。原来的 `browser_headers=True` 改为显式生成推荐头并传给 Requests。使用 `recommended_headers` 设置 UA、平台和语言。

Passing `browser_headers` or `user_agent` to `Session` now raises `TypeError`. Use `recommended_headers` and pass the result to Requests. Omit the old `user_agent="profile"` sentinel: the helper treats a string as a literal UA.

### 仅本次请求 / One request

```python
import tls_profile as tp

name = "chrome136"
print(tp.profile_info(name)["platforms"])
headers = tp.recommended_headers(name, platform="linux", request_kind="api")
with tp.Session(name) as session:
    response = session.get("https://example.com/", headers=headers, timeout=20)
    response.raise_for_status()
```

### 整个会话 / Session defaults

普通场景用 `session.headers.update(headers)`。如需按建议顺序初始化，只在**尚未写入业务头的新会话**中先清空默认头。单次传入的同名字段仍优先。

Merging into Requests defaults may retain their original positions. To initialize in the suggested order, clear defaults only in a **new session without application headers**. Per-request values override session values.

```python
import tls_profile as tp

name = "chrome136"
headers = tp.recommended_headers(name, accept_language="zh-CN,zh;q=0.9")
with tp.Session(name) as session:
    session.headers.clear()
    session.headers.update(headers)
    print(list(session.headers))
```

### 只设置 UA / Set only User-Agent

```python
import tls_profile as tp

name = "chrome136"
with tp.Session(name) as session:
    ua = tp.recommended_headers(name, platform="linux").get("User-Agent")
    if ua:
        session.headers["User-Agent"] = ua
```

自定义 UA 直接赋给 `session.headers["User-Agent"]`。原来用 `user_agent="profile"` 选择默认建议时，改用上表的默认 UA 写法，避免把 `"profile"` 作为字面值发送。没有建议时继续沿用 Requests 默认值。

For a custom UA, assign it directly. If no hint exists, keep the Requests default.
