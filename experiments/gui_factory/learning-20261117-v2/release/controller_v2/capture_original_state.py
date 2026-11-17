import sys
from lease import main
if __name__ == "__main__":
    sys.argv.insert(1, 'capture')
    main()
