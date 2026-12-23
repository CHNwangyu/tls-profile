# 在 GitHub 上更新文档

安装和使用 tls-profile 请看 [README](README.md)。以下命令适用于有仓库写入权限的维护者。其他贡献者可通过拉取请求提交改动。

## 1. 同步工作区

首次使用 HTTPS 时，可以运行 `git credential-manager github login` 完成浏览器授权。如果已经配置 SSH 密钥，可以用 `ssh -T git@github.com` 检查登录状态。不要把密码或令牌写入远端地址。

在仓库根目录运行以下命令。确认当前分支是 `main`，工作区没有待处理的改动，远端指向目标仓库，再同步远端提交。

```powershell
git status -sb
git remote -v
git pull --ff-only origin main
```

## 2. 修改并检查文档

Markdown 和 JSON 均使用 UTF-8。修改示例时同步中英文版本，并用当前发布的 wheel 核对参数、返回值和示例。更新支持范围时，请对照 [项目元数据](pyproject.toml) 和 [PyPI 文件列表](https://pypi.org/project/tls-profile/#files)。

以下以首页和中文使用指南为例。按本次改动调整文件清单，确认暂存区只有准备提交的文件。

```powershell
git add -- README.md docs/USAGE_MODES_CN.md
git diff --cached --check
git diff --cached
git status --short
```

## 3. 提交并核对远端

```powershell
git commit -m "docs: clarify requests usage"
git push origin main
git rev-parse HEAD
git ls-remote origin refs/heads/main
```

核对本地与远端提交号，再打开 [GitHub 首页](https://github.com/CHNwangyu/tls-profile) 检查目录跳转、代码块和表格。若远端分支已有新提交，先同步并处理冲突，避免覆盖他人的改动。

更新 GitHub README 不会改写已发布版本的 PyPI 项目描述。新版说明随下一个版本的发行包提交。

## 4. 常见问题

- `Connection was reset`：检查网络和本机代理设置。如需代理，可以用 `git -c http.proxy=$proxy push origin main` 仅为本次推送指定代理，其中 `$proxy` 是已配置的代理地址。
- `could not read Username`：检查远端地址和 GitHub 登录状态。使用 Git Credential Manager 时，可运行 `git credential-manager github list` 查看当前账号。
- `non-fast-forward`：工作区干净且本地提交尚未共享时，可用 `git pull --rebase origin main` 同步。处理冲突并复查改动后再推送。
- `src refspec main does not match any`：用 `git branch --show-current` 和 `git log -1` 确认所在分支和提交历史。
