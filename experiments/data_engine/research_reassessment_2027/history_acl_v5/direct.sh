set -u
cd "$(dirname "$0")/private"
mkdir -p net
cd net
fetch(){
 curl -q --noproxy '*' -sSfL --connect-timeout 8 --max-time 30 -o "$1" -w "$1 %{http_code} %{size_download}\n" "$2" || echo "$1 failed"
}
fetch aw.json https://api.github.com/repos/google-research/android_world/commits/main &
fetch android.xml https://dl.google.com/android/repository/repository2-3.xml &
fetch images.xml https://dl.google.com/android/repository/sys-img/google_apis/sys-img2-3.xml &
for id in ByteDance-Seed/UI-TARS-1.5-7B google/gemma-3-4b-it OS-Copilot/OS-Atlas-Base-7B;do
 fetch "$(basename "$id").hf" "https://huggingface.co/api/models/$id?blobs=true" &
 fetch "$(basename "$id").ms" "https://modelscope.cn/api/v1/models/$id/repo/files?Recursive=true" &
done
wait
