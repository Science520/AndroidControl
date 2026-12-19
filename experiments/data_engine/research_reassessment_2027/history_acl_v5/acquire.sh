set -u
umask 077
for f in android gemma tars; do (python -Bu acquire.py "$f" > private/"$f".log 2>&1; echo $? >private/"$f".exit) & done
wait
