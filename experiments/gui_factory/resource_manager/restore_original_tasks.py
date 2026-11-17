"""Current lease CLI; historical controllers remain versioned."""
import os,sys
from pathlib import Path
p=Path(__file__).resolve().parent/"v3"/Path(__file__).name
os.execv(sys.executable,[sys.executable,str(p),*sys.argv[1:]])
