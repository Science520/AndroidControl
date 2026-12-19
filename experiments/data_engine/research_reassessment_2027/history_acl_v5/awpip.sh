set -eu
cd "$(dirname "$0")"
umask 077
export NO_PROXY='*' no_proxy='*'
for index in https://pypi.tuna.tsinghua.edu.cn/simple https://mirrors.aliyun.com/pypi/simple https://pypi.org/simple; do
  private/awenv/bin/python -m pip install --no-input --timeout 65 --disable-pip-version-check --index-url "$index" -r private/net/android_world-*/requirements.txt >>private/awpip2.log 2>&1 && break
done
private/awenv/bin/python -c 'import numpy,android_env;print(numpy.__version__)' >>private/awpip2.log 2>&1
