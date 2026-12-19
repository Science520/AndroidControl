#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"
base=$(cd ../../../.. && pwd)
uv=$base/experiments/remote_a100/runtime/bootstrap/bin/uv
export UV_CACHE_DIR=$PWD/private/uv UV_HTTP_TIMEOUT=240 UV_HTTP_RETRIES=5 NO_PROXY='*' no_proxy='*' UV_LINK_MODE=copy
if [ ! -d private/aw311 ];then "$uv" venv --python /usr/bin/python3.11 private/aw311; fi
py=$PWD/private/aw311/bin/python
for index in https://pypi.tuna.tsinghua.edu.cn/simple https://mirrors.aliyun.com/pypi/simple https://pypi.org/simple; do
 "$uv" pip install --python "$py" --index-url "$index" --no-progress -r private/net/android_world-*/requirements.txt 'opencv-python==4.10.0.84' 'setuptools<81' && break
done
cd private/net/android_world-*
"$py" -m grpc_tools.protoc -I. --python_out=. android_world/task_evals/information_retrieval/proto/*.proto
"$py" -c 'from android_world import registry;from android_world.env import env_launcher; print("imports passed")'
