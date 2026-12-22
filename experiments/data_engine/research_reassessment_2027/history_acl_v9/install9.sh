#!/bin/bash
set -eu
cd "$(dirname "$0")"
umask 077
export no_proxy='*' NO_PROXY='*' PIP_CONFIG_FILE=/dev/null
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
mkdir -p private/wheels
for index in https://pypi.org/simple https://pypi.tuna.tsinghua.edu.cn/simple https://mirrors.aliyun.com/pypi/simple;do
 python -m pip --isolated download -i "$index" --disable-pip-version-check --timeout 20 --retries 1 --no-cache-dir --only-binary=:all: --no-deps -d private/wheels 'transformers==5.6.2' && break
done
python -m pip --isolated install --disable-pip-version-check --no-index --no-deps --target private/gemma_deps private/wheels/transformers-5.6.2-*.whl
sha256sum private/wheels/*.whl
