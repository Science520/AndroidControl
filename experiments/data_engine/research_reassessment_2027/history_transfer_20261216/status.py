from official import *
def status():
    meta=get(J/'upstream.json')
    total=saved=0
    for r in sorted(meta['siblings'],key=lambda x:x['rfilename']):
        n=r['rfilename'];size=r['size']
        if not n.endswith('.safetensors'):continue
        total+=size
        part=BASE9/(n+'.part')
        p=part.stat().st_size if part.exists() else 0
        for f in (J/'ranges'/n).iterdir():
            if f.name=='owner':continue
            i=int(f.name.split('-')[-1])*4194304
            p+=max(0,i+f.stat().st_size-max(i,part.stat().st_size if part.exists() else 0))
        if (BASE9/n).exists():p=size
        print(n,round(p/2**30,3),'of',round(size/2**30,3),'GiB',round(100*p/size,2),'%')
        saved+=p
    print(saved,total,'bytes',round(saved/2**30,3),'of',round(total/2**30,3),'GiB',round(100*saved/total,2),'%')
if __name__=='__main__':status()
