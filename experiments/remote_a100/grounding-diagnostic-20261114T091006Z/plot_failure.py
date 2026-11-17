from pathlib import Path
import json,hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image
HERE=Path(__file__).resolve().parent
record=json.loads((HERE/'preserved/failed_smoke/predictions.jsonl').read_text().splitlines()[0]);targets=json.loads((HERE/'preserved/development/grounding.evaluator_only.json').read_text());box=targets[record['example_id']]
image=Image.open(next((HERE/'preserved/development').glob('*.png'))).convert('RGB');w,h=image.size;x=record['action']['x']*w;y=record['action']['y']*h
fig,axes=plt.subplots(1,2,figsize=(9,7.6),layout='constrained')
for ax in axes:
    ax.imshow(image,extent=(0,w,h,0));ax.set_xlim(0,w);ax.set_ylim(h,0);ax.set_aspect('equal');ax.set_xlabel('Original image x (pixels)');ax.set_ylabel('Original image y (pixels)')
axes[0].set_title('A. Original development image')
axes[1].set_title('B. Unchanged target and failed prediction')
axes[1].add_patch(Rectangle((box[0],box[1]),box[2]-box[0],box[3]-box[1],fill=False,edgecolor='#e69f00',linewidth=2,label='OPEN target'))
axes[1].plot(x,y,'x',color='#d55e00',markersize=9,markeredgewidth=2,label='Predicted click')
axes[1].annotate(f'({x:.1f}, {y:.1f})\nblank white space',xy=(x,y),xytext=(260,80),fontsize=9,arrowprops={'arrowstyle':'->','color':'#d55e00'})
axes[1].legend(loc='lower left',fontsize=9)
fig.savefig(HERE/'original_failure_overlay.png',dpi=180);fig.savefig(HERE/'original_failure_overlay.svg');plt.close(fig)
print(json.dumps({'image_wh':[w,h],'prediction_pixels':[x,y],'pixel_rgb_at_floor':image.getpixel((int(x),int(y))),'box':box,'distance_to_box_pixels':max(x-box[2],0),'transform':'560x840 original; saved grid [1,60,40] times patch14 = 840x560; no resize/crop','drawing_boundary_note':'Pillow rectangle includes final x/y pixel; evaluator uses half-open box. One pixel edge convention cannot explain 29.3px miss.'}),flush=True)
