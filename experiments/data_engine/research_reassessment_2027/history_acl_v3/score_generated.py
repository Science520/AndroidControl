from rescore import *
if __name__=='__main__':
    c=sys.argv[1];assert c in ('E','O','G')
    for ph in read(F/read(P/'locked.json')['manifest'])['phases']:proof(ph)
    replay(c,proof(c))
