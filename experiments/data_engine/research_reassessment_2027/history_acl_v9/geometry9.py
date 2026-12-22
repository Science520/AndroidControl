"""SmolVLM pilot input geometry. No data access or model calls."""
from dataclasses import dataclass
from math import isfinite
from PIL import Image

@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    left: int
    top: int
    content_width: int
    content_height: int

    @classmethod
    def fit(cls, size):
        w,h=size
        if min(w,h)<1:
            raise ValueError("empty image")
        width,height=(384,768) if h>=w else (768,384)
        scale=min(width/w,height/h)
        cw,ch=max(1,round(w*scale)),max(1,round(h*scale))
        return cls(width,height,(width-cw)//2,(height-ch)//2,cw,ch)

    def render(self, image):
        if self.fit(image.size)!=self:
            raise ValueError('unexpected image size')
        canvas=Image.new('RGB',(self.width,self.height),(127,127,127))
        content=image.convert('RGB').resize((self.content_width,self.content_height),Image.Resampling.LANCZOS)
        canvas.paste(content,(self.left,self.top))
        return canvas

    def point(self,x,y,inverse=False):
        if any(type(v) not in (float,int) or not isfinite(v) or not 0<=v<=1 for v in (x,y)):
            raise ValueError('invalid point')
        if not inverse:
            return ((x*self.content_width+self.left)/self.width,
                    (y*self.content_height+self.top)/self.height)
        a,b=(x*self.width-self.left)/self.content_width,(y*self.height-self.top)/self.content_height
        if min(a,b)<0 or max(a,b)>1:
            return None
        return a,b

    def encode(self,action):
        """Encode labels using the frame of their own source screen."""
        if action['action'] not in ('click','long_press'):
            return dict(action)
        x,y=self.point(action['x'],action['y'])
        return dict(action,x=x,y=y)
