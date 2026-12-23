# 本地开发 / Local development

[中文](#中文) · [English](#english) · [README](../README.md)

## 中文

本仓库提供 [Python 源码](../src/tls_profile)、模板和打包工具。只想使用库时，请按[安装说明](../README.md#zh-install)安装官方 wheel。原生组件随 wheel 分发，`pip install .` 无法从本仓库编译这些组件。

修改 Python 层时，请在仓库根目录激活独立虚拟环境。先安装同版本的官方 wheel，再编辑 `src/tls_profile` 下的文件。构建命令中的 `--from-installed` 只从已安装的包读取当前平台的原生组件。以下以 Windows x64 为例：

```bash
python -m pip install "tls-profile==0.3.1"
# 编辑 src/tls_profile 下的 Python 文件 / Edit the Python files in src/tls_profile
python tools/build_v2_wheels.py windows --from-installed --output dist
python -m pip install --force-reinstall --no-deps dist/tls_profile-0.3.1-py3-none-win_amd64.whl
```

其他平台请根据下表替换构建命令中的 `windows` 和安装命令中的 wheel 文件名后缀。安装后在新的 Python 进程中使用。原生组件及其第三方依赖的条款见 [NOTICE](../NOTICE)。

| 运行环境 / Host | 参数 / Argument | wheel 文件名结尾 / Filename suffix |
| --- | --- | --- |
| Windows x64 | `windows` | `win_amd64.whl` |
| Linux x64 | `linux` | `manylinux_2_17_x86_64.whl` |
| Linux ARM64 | `linux-aarch64` | `manylinux_2_17_aarch64.whl` |
| macOS Intel | `macos-x86_64` | `macosx_11_0_x86_64.whl` |
| macOS Apple Silicon | `macos-arm64` | `macosx_11_0_arm64.whl` |

## English

This repository contains the [Python source](../src/tls_profile), templates and packaging tools. To use the library, [install the official wheel](../README.md#en-install). The native components are distributed in platform wheels and cannot be built from this checkout with `pip install .`.

To work on the Python layer, start in the repository root with an isolated virtual environment. Install the exact release, edit the Python files under `src/tls_profile`, then rebuild and install your local wheel. The `--from-installed` flag reads just the native components from the installed release of the same version. The commands above target Windows x64. For another platform, substitute the argument and filename suffix from the table. Use a fresh Python process after installing. See [NOTICE](../NOTICE) for the component terms.
