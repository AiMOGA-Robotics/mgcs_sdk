#!/usr/bin/env bash
# 使用仓库内预编译的 libmgcs_proto.so 构建 wheel（保留 lib/<platform>/ 布局）
set -euo pipefail
cd "$(dirname "$0")"

LIB_ROOT="src/mgcs_sdk/tcp/lib"
HOST_ARCH="$(uname -m)"

need_so() {
  local plat="$1"
  [[ -f "${LIB_ROOT}/${plat}/libmgcs_proto.so" ]]
}

case "${HOST_ARCH}" in
  x86_64|amd64) HOST_PLAT="linux-x86_64" ;;
  aarch64|arm64) HOST_PLAT="linux-aarch64" ;;
  *) HOST_PLAT="" ;;
esac

MISSING=()
for plat in linux-x86_64 linux-aarch64; do
  if ! need_so "${plat}"; then
    MISSING+=("${plat}")
  fi
done

if [[ ${#MISSING[@]} -gt 0 ]]; then
  echo "warning: missing native libs for: ${MISSING[*]}" >&2
  echo "  本公开仓库仅分发预编译 so，请从维护渠道补齐对应平台文件。" >&2
  if [[ -n "${HOST_PLAT}" ]] && ! need_so "${HOST_PLAT}"; then
    echo "error: host platform ${HOST_PLAT} so missing; cannot package" >&2
    exit 1
  fi
  echo "continuing with available platforms only..." >&2
fi

echo "==> packaged native libs:"
find "${LIB_ROOT}" -name 'libmgcs_proto.so' -type f -exec ls -lh {} \; -exec file {} \; 2>/dev/null || true

rm -rf build dist *.egg-info src/*.egg-info

python3 -m pip install -U 'build>=1.0' wheel setuptools -q

if python3 -m build --wheel --sdist; then
  :
else
  echo "isolated build failed, retry with --no-isolation"
  python3 -m build --wheel --sdist --no-isolation
fi

echo
echo "产物："
ls -lh dist/
echo
echo "说明：wheel 应含 tcp/lib/<platform>/libmgcs_proto.so（多架构布局勿扁平化）。"
