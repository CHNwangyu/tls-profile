"""Build synchronized platform-specific tls-profile wheels."""

from __future__ import annotations

import argparse
import base64
import hashlib
import re
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from verify_native_assets import BRIDGE_ABIS, CP315_PATCHES, LINUX_POLICY, verify_native


PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / "src" / "tls_profile"
DEFAULT_OUTPUT = PROJECT / "dist"
REQUIRES_PYTHON = f">=3.10,<3.15.{max(CP315_PATCHES) + 1}"

PLATFORMS = {
    "macos-x86_64": {
        "tag": "py3-none-macosx_11_0_x86_64",
        "shared_native_directory": Path("_native/macos_x86_64/lib"),
        "extension_prefix": "_tls_profile_ssl",
        "native_directories": tuple(
            Path("_native/macos_x86_64") / abi for abi in BRIDGE_ABIS
        ),
    },
    "macos-arm64": {
        "tag": "py3-none-macosx_11_0_arm64",
        "shared_native_directory": Path("_native/macos_arm64/lib"),
        "extension_prefix": "_tls_profile_ssl",
        "native_directories": tuple(
            Path("_native/macos_arm64") / abi for abi in BRIDGE_ABIS
        ),
    },
    "windows": {
        "tag": "py3-none-win_amd64",
        "shared_native_directory": Path("_native/windows/lib"),
        "extension_prefix": "_tls_profile_ssl",
        "native_directories": tuple(
            Path("_native/windows") / abi for abi in BRIDGE_ABIS
        ),
    },
    "linux": {
        "tag": f"py3-none-{LINUX_POLICY}_x86_64",
        "shared_native_directory": Path("_native/linux/lib"),
        "extension_prefix": "_tls_profile_ssl",
        "native_directories": tuple(
            Path("_native/linux") / abi for abi in BRIDGE_ABIS
        ),
    },
    "linux-aarch64": {
        "tag": f"py3-none-{LINUX_POLICY}_aarch64",
        "shared_native_directory": Path("_native/linux_aarch64/lib"),
        "extension_prefix": "_tls_profile_ssl",
        "native_directories": tuple(
            Path("_native/linux_aarch64") / abi for abi in BRIDGE_ABIS
        ),
    },
}


def _record_hash(data: bytes) -> str:
    digest = hashlib.sha256(data).digest()
    encoded = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return f"sha256={encoded},{len(data)}"


def _version() -> str:
    text = (SOURCE / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'__version__ = "([^"]+)"', text)
    if match is None:
        raise RuntimeError("Package version is missing")
    return match.group(1)


def _write_entry(archive: ZipFile, name: str, data: bytes) -> None:
    info = ZipInfo(name)
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    archive.writestr(info, data)


def pypi_description(readme: str) -> str:
    """PyPI strips HTML anchors and has no relative paths into the source tree."""
    repo = "https://github.com/CHNwangyu/tls-profile"
    def link(match: re.Match[str]) -> str:
        target = match[1]
        if target.startswith(("https://", "http://")):
            return match[0]
        if target.startswith("#"):
            return f"]({repo}{target})"
        return f"]({repo}/blob/main/{target})"
    return re.sub(r"\]\(([^)]+)\)", link, re.sub(r'<a id="[^"]+"></a>\n\n?', "", readme))


def build(platform: str, output: Path, *, from_installed: bool = False) -> Path:
    info = PLATFORMS[platform]
    version = _version()
    native_root = SOURCE
    if from_installed:
        from importlib.metadata import distribution
        installed = distribution("tls-profile")
        if installed.version != version:
            raise RuntimeError(f"Install tls-profile=={version} in the build environment first")
        native_root = Path(installed.locate_file("tls_profile"))
    tag = info["tag"]
    dist_info = f"tls_profile-{version}.dist-info"
    wheel_name = f"tls_profile-{version}-{tag}.whl"
    output.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="tls-profile-v2-wheel-") as temp:
        stage = Path(temp)
        package = stage / "tls_profile"

        for path in SOURCE.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(SOURCE)
            if "__pycache__" in relative.parts or path.suffix == ".pyc":
                continue
            if relative.parts[:-1] not in ((), ("transport",)):
                continue
            if path.suffix != ".py" and relative.as_posix() not in {
                "PROFILE_METADATA.json", "TLS_TEMPLATES.json", "COMPRESSION_LICENSES.txt", "PROFILES.txt"
            }:
                continue
            destination = package / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(path.read_bytes())

        # Keep offline schema validation and the quick-start examples available
        # without a source checkout, using the same files as the documentation.
        for asset in ("TLS_TEMPLATE.schema.json", "TLS_TEMPLATE.json", "chrome136.json"):
            (package / asset).write_bytes((PROJECT / "docs" / asset).read_bytes())
        (package / "USAGE_MODES_CN.md").write_bytes(
            (PROJECT / "docs" / "USAGE_MODES_CN.md").read_bytes()
        )

        shared_relative = info["shared_native_directory"]
        shared_source = native_root / shared_relative
        shared_files = sorted(path for path in shared_source.iterdir() if path.is_file())
        required_libraries = (
            {"tls_profile_ssl.dll", "tls_profile_crypto.dll"}
            if platform == "windows"
            else {"libtls_profile_ssl.3.dylib", "libtls_profile_crypto.3.dylib"}
            if platform.startswith("macos-")
            else {"libtls_profile_ssl.so.3", "libtls_profile_crypto.so.3"}
        )
        if {path.name for path in shared_files} != required_libraries:
            raise RuntimeError(f"Unexpected native libraries in {shared_source}")
        # A stale native table silently selects its fallback engine for new names.
        ssl_image = next(path for path in shared_files if "profile_ssl" in path.name).read_bytes()
        if b"tls_profile_set_thread_template_v1\0" not in ssl_image:
            raise RuntimeError(f"Rebuild {platform} TLS library: missing template v1 support")
        if b"tls_profile_set_thread_options_v2\0" not in ssl_image:
            raise RuntimeError(f"Rebuild {platform} TLS library: missing template v2 support")
        if b"tls_profile_set_thread_options_v3\0" not in ssl_image:
            raise RuntimeError(f"Rebuild {platform} TLS library: missing template v3 support")
        engines = {line.split(":", 1)[1].strip()
                   for line in (SOURCE / "PROFILES.txt").read_text(encoding="utf-8").splitlines()
                   if line.strip()}
        missing = sorted(name for name in engines if name.encode("ascii") + b"\0" not in ssl_image)
        if missing:
            raise RuntimeError(f"Rebuild {platform} TLS library: missing engines {missing}")
        for path in shared_files:
            verify_native(path, platform)
            if path.is_file():
                destination = package / shared_relative / path.name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(path.read_bytes())

        for native_relative in info["native_directories"]:
            native_source = native_root / native_relative
            extensions = [
                path for path in native_source.iterdir()
                if path.is_file() and path.name.startswith(info["extension_prefix"])
            ]
            if len(extensions) != 1:
                raise RuntimeError(f"Expected one SSL bridge in {native_source}")
            for path in extensions:
                verify_native(path, platform)
                if path.is_file() and path.name.startswith(
                    info["extension_prefix"]
                ):
                    destination = package / native_relative / path.name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(path.read_bytes())

        metadata_dir = stage / dist_info
        metadata_dir.mkdir()
        readme = pypi_description((PROJECT / "README.md").read_text(encoding="utf-8"))
        licenses = ("LICENSE", "NOTICE", "licenses/CPython.txt", "licenses/urllib3.txt", "licenses/compression.txt")
        for name in licenses:
            dest = metadata_dir / "licenses" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((PROJECT / name).read_bytes())
        metadata = "\n".join(
            [
                "Metadata-Version: 2.4",
                "Name: tls-profile",
                f"Version: {version}",
                "Summary: Scoped TLS ClientHello profiles for requests",
                "Project-URL: Homepage, https://github.com/CHNwangyu/tls-profile",
                "Project-URL: Documentation, https://github.com/CHNwangyu/tls-profile#english",
                "Project-URL: Fingerprint catalogue, https://github.com/CHNwangyu/tls-profile/blob/main/docs/PROFILES.md",
                "Project-URL: Issues, https://github.com/CHNwangyu/tls-profile/issues",
                f"Requires-Python: {REQUIRES_PYTHON}",
                "License-Expression: Apache-2.0 AND MIT AND PSF-2.0 AND Zlib AND BSD-3-Clause AND LicenseRef-tls-profile-native",
                *(f"License-File: {name}" for name in licenses),
                "Project-URL: Source, https://github.com/CHNwangyu/tls-profile/tree/main/src/tls_profile",
                "Requires-Dist: requests<2.35,>=2.30",
                "Requires-Dist: urllib3<2.9,>=2.0.2",
                "Requires-Dist: h2<5,>=4",
                "Provides-Extra: http2",
                "Provides-Extra: socks",
                'Requires-Dist: PySocks<2,>=1.7; extra == "socks"',
                "Description-Content-Type: text/markdown",
                "",
                readme,
            ]
        )
        (metadata_dir / "METADATA").write_text(metadata, encoding="utf-8")
        (metadata_dir / "WHEEL").write_text(
            "\n".join(
                [
                    "Wheel-Version: 1.0",
                    "Generator: tls-profile-v2-build",
                    "Root-Is-Purelib: false",
                    f"Tag: {tag}",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        (metadata_dir / "top_level.txt").write_text(
            "tls_profile\n",
            encoding="utf-8",
        )

        record_rows = []
        for path in sorted(item for item in stage.rglob("*") if item.is_file()):
            name = path.relative_to(stage).as_posix()
            record_rows.append(f"{name},{_record_hash(path.read_bytes())}")
        record_name = f"{dist_info}/RECORD"
        record_rows.append(f"{record_name},,")
        (metadata_dir / "RECORD").write_text(
            "\n".join(record_rows) + "\n",
            encoding="utf-8",
        )

        wheel_path = output / wheel_name
        with ZipFile(wheel_path, "w", compression=ZIP_DEFLATED) as wheel:
            for path in sorted(item for item in stage.rglob("*") if item.is_file()):
                _write_entry(
                    wheel,
                    path.relative_to(stage).as_posix(),
                    path.read_bytes(),
                )
        return wheel_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("platform", choices=sorted(PLATFORMS))
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--from-installed", action="store_true",
                        help="Use native files from the same version installed in this environment")
    args = parser.parse_args()
    wheel = build(args.platform, args.output.resolve(), from_installed=args.from_installed)
    print(f"wheel={wheel}")
    print(f"size={wheel.stat().st_size}")
    print(
        "sha256="
        + hashlib.sha256(wheel.read_bytes()).hexdigest()
    )


if __name__ == "__main__":
    main()
