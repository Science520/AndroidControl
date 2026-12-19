#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"
P=$PWD/private
export HOME=$P/awhome ANDROID_USER_HOME=$P/awhome/.android ANDROID_AVD_HOME=$P/avd ANDROID_SDK_ROOT=$P/sdk ANDROID_SERIAL=emulator-5580
export LD_LIBRARY_PATH=$P/oslibs/usr/lib/x86_64-linux-gnu CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1
exec "$P/aw311/bin/python" -Bu "$@"
