"""Build a private AVD without any personal device directory or host GPU."""
from acquire import *
from zipfile import ZipFile
import os,stat,shutil
sdk=N.parent/'sdk'
avd=N.parent/'avd'
def unpack():
    for f,_,n,h in jobs('android'):
        assert f.stat().st_size==n
        with f.open('rb') as fp:assert hashlib.file_digest(fp,'sha1').hexdigest()==h
        to=sdk
        if f.name.startswith('x86_64'):to/= 'system-images/android-33/google_apis'
        if f.name.startswith('platform-33'):to/= 'platforms'
        to.mkdir(exist_ok=True,parents=True)
        with ZipFile(f) as z:
            for e in z.infolist():assert '..' not in Path(e.filename).parts and not Path(e.filename).is_absolute()
        subprocess.run(['unzip','-nq',f,'-d',to],check=True)
    u=sdk/'platforms'
    if not (u/'android-33').exists():next(u.iterdir()).rename(u/'android-33')
    avd.mkdir(exist_ok=True)
    d=avd/'AndroidWorldAvd.avd';d.mkdir(exist_ok=True)
    (avd/'AndroidWorldAvd.ini').write_text('avd.ini.encoding=UTF-8\npath='+str(d)+'\ntarget=android-33\n')
    (d/'config.ini').write_text("""AvdId=AndroidWorldAvd
avd.ini.displayname=AndroidWorldAvd
avd.ini.encoding=UTF-8
abi.type=x86_64
hw.cpu.arch=x86_64
hw.cpu.ncore=4
hw.device.name=pixel_6
hw.device.manufacturer=Google
hw.lcd.width=1080
hw.lcd.height=2400
hw.lcd.density=420
hw.ramSize=4096
hw.keyboard=yes
hw.mainKeys=no
hw.gpu.enabled=yes
hw.gpu.mode=swiftshader_indirect
hw.camera.back=none
hw.camera.front=none
hw.audioInput=no
hw.audioOutput=no
hw.gps=no
hw.battery=yes
disk.dataPartition.size=6G
vm.heapSize=512
image.sysdir.1=system-images/android-33/google_apis/x86_64/
tag.id=google_apis
tag.display=Google APIs
PlayStore.enabled=false
showDeviceFrame=no
fastboot.forceColdBoot=yes
""")
    print('SDK receipts',[(p.name,n,h) for p,_,n,h in jobs('android')])
if __name__=='__main__':unpack()
