# 会话请求头示例 / Session header examples

[返回首页](../README.md#zh-headers) · [Back to README](../README.md#en-headers) · [推荐请求头 / Header reference](HEADERS.md)

`tp.recommended_headers(name)` 返回一份新字典。用 `tp.profile_info(name)["platforms"]` 查看可选平台。默认包含可用的 UA；用 `include_user_agent=False` 省略它，或用 `user_agent="my-service/1"` 指定自己的 UA。

`tp.recommended_headers(name)` returns a new dictionary. Check available platforms with `tp.profile_info(name)["platforms"]`. The dictionary includes a suggested UA when available. Omit it with `include_user_agent=False` or supply your own with `user_agent="my-service/1"`.

## 仅本次请求 / One request

```python
import tls_profile as tp

name = "chrome136"
print(tp.profile_info(name)["platforms"])
headers = tp.recommended_headers(name, platform="linux", request_kind="api")
with tp.Session(name) as session:
    response = session.get("https://example.com/", headers=headers, timeout=20)
    response.raise_for_status()
```

## 整个会话 / Session defaults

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

## 只设置 UA / Set only User-Agent

```python
import tls_profile as tp

name = "chrome136"
with tp.Session(name) as session:
    ua = tp.recommended_headers(name, platform="linux").get("User-Agent")
    if ua:
        session.headers["User-Agent"] = ua
```

也可以直接设置 `session.headers["User-Agent"]`。如果模板没有推荐 UA，上面的写法会保留 Requests 的默认值。

For a custom UA, assign it directly. If no hint exists, keep the Requests default.
