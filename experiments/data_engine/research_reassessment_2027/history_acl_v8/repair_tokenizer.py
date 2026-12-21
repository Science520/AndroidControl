from fetch8 import *
for x in json.load(open(folder/'www.modelscope.cn.meta'))['Data']['Files']:
    name=x['Name']
    if name not in ('tokenizer.json','vocab.json'):continue
    dst=folder/'smol'/name
    if dst.exists():continue
    for url in [f'https://hf-mirror.com/{repo}/resolve/main/{name}',f'https://modelscope.cn/api/v1/models/{repo}/repo?Revision=master&FilePath={name}']:
        stage=folder/(name+'.retry')
        print(name,url.split('/')[2],flush=True)
        r=subprocess.run(['curl','--noproxy','*','--proto','=https','-fLsS','--connect-timeout','8','--max-time','90','--retry','1','-o',stage,url])
        if r.returncode==0 and hashlib.sha256(stage.read_bytes()).hexdigest()==x['Sha256']:
            stage.rename(dst);print(name,'verified');break
