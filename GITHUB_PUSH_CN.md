# GitHub 快速推送指南

本文只说明如何更新 `CHNwangyu/tls-profile` 仓库文档，不包含账号、密码或
Token。不要把密码直接写进命令、脚本或 Git remote URL。

## 1. 首次认证

### 浏览器授权

```powershell
git credential-manager github login
```

在弹出的页面中选择 GitHub 登录并授权。GitHub 可能要求 2FA、Passkey
或设备码。

检查当前已登录账号：

```powershell
git credential-manager github list
```

### 代理环境

如果 GitHub 出现 `Connection was reset`，使用本机代理执行 Git：

```powershell
$proxy = "http://127.0.0.1:10808"
git -c http.proxy=$proxy -c https.proxy=$proxy clone `
  https://github.com/CHNwangyu/tls-profile.git
```

## 2. 日常最快推送

```powershell
Set-Location D:\tls-lab\tls-profile

git status
git add .
git commit -m "Update documentation"

$proxy = "http://127.0.0.1:10808"
git -c http.proxy=$proxy -c https.proxy=$proxy push origin main
```

不使用代理时：

```powershell
git push origin main
```

推送后检查：

```powershell
git log -1 --oneline
git status
git -c http.proxy=http://127.0.0.1:10808 `
  -c https.proxy=http://127.0.0.1:10808 `
  ls-remote origin main
```

## 3. 第一次推送新仓库

如果仓库已经存在但本地尚未关联：

```powershell
Set-Location D:\tls-lab\tls-profile

git init
git branch -M main
git remote add origin https://github.com/CHNwangyu/tls-profile.git

git add README.md GITHUB_PUSH_CN.md
git commit -m "Add bilingual project documentation"

git -c http.proxy=http://127.0.0.1:10808 `
  -c https.proxy=http://127.0.0.1:10808 `
  push -u origin main
```

## 4. 远端已有新提交

先同步远端，再提交本地改动：

```powershell
git -c http.proxy=http://127.0.0.1:10808 `
  -c https.proxy=http://127.0.0.1:10808 `
  pull --rebase origin main

git push origin main
```

不要对共享分支直接使用 `git push --force`。确需覆盖时使用：

```powershell
git push --force-with-lease origin main
```

## 5. SSH 方式

如果本机已经配置 GitHub SSH key：

```powershell
git remote set-url origin git@github.com:CHNwangyu/tls-profile.git
ssh -T git@github.com
git push -u origin main
```

SSH 通常不需要 HTTP 代理，但需要网络能直接连接 GitHub 的 22 端口。

## 6. 网页上传兜底

Git CLI 无法认证时，可以直接使用 GitHub 网页上传文件：

```text
https://github.com/CHNwangyu/tls-profile/upload
```

上传后填写 commit summary，并点击 `Commit changes`。

## 7. 常见错误

### `Connection was reset`

为 Git 增加本机代理：

```powershell
git config --global http.proxy http://127.0.0.1:10808
git config --global https.proxy http://127.0.0.1:10808
```

取消代理：

```powershell
git config --global --unset http.proxy
git config --global --unset https.proxy
```

### `could not read Username for github.com`

重新认证：

```powershell
git credential-manager github login
```

### `non-fast-forward`

```powershell
git pull --rebase origin main
git push origin main
```

### `src refspec main does not match any`

至少要先完成一次提交：

```powershell
git add .
git commit -m "Initial documentation"
git branch -M main
git push -u origin main
```

## 8. 提交前检查

```powershell
git diff --check
git status --short
git diff --stat
```

确认没有密码、Token、私钥、个人账号配置或无关源码后再推送。
