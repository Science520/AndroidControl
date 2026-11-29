"""exec wrapper for v5 jobs: die with the lease owner. usage: job_exec.py OWNER_PID ARGV..."""
import ctypes, os, signal, sys
ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG survives execve
if os.getppid() != int(sys.argv[1]):  # the owner died before the flag was set
    sys.exit(125)
os.execvp(sys.argv[2], sys.argv[2:])
