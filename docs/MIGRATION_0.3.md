# 会话请求头示例 / Session header examples

[返回首页](../README.md#zh-headers) · [Back to README](../README.md#en-headers) · [推荐请求头 / Header reference](HEADERS.md)

下列示例使用独立会话，无需调用 `tp.enable()`。更多选项见[推荐请求头](HEADERS.md)。

These examples use independent sessions. No global `tp.enable()` call is needed. See [header options](HEADERS.md).

## 仅本次请求 / One request

```python
import tls_profile as tp

# 只为本次 API 请求使用 Linux 推荐头 / Apply Linux headers to this API call only
headers = tp.recommended_headers("chrome136", platform="linux", request_kind="api")
with tp.Session("chrome136") as session:
    print(session.get("https://example.com/", headers=headers, timeout=10).status_code)
```

## 整个会话 / Session defaults

普通场景用 `session.headers.update(headers)`。如需按建议顺序初始化，只在**尚未写入业务头的新会话**中先清空默认头。单次传入的同名字段仍优先。

Merging into `requests` defaults may retain their original positions. To initialize in the suggested order, clear defaults only in a **new session without application headers**. Per-request values override session values.

```python
import tls_profile as tp

name = "chrome136"
headers = tp.recommended_headers(name, accept_language="zh-CN,zh;q=0.9")
with tp.Session(name) as session:
    # 仅在新会话中按建议顺序初始化 / Set the suggested order in a new session only
    session.headers.clear()
    session.headers.update(headers)
    print(session.get("https://example.com/", timeout=10).status_code)
```

## 只设置 UA / Set only User-Agent

```python
import tls_profile as tp

name = "chrome136"
with tp.Session(name) as session:
    ua = tp.recommended_headers(name, platform="linux").get("User-Agent")
    # 没有推荐 UA 时保留默认值 / Keep the default when no UA is available
    if ua:
        session.headers["User-Agent"] = ua
    print(session.get("https://example.com/", timeout=10).status_code)
```

也可以直接设置 `session.headers["User-Agent"]`。如果模板没有推荐 UA，上面的写法会保留 `requests` 的默认值。

For a custom UA, assign it directly. If no hint exists, keep the `requests` default.
