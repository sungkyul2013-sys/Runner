import sys
from PIL import Image
# c6.py PAGE cols w h label...
p,c,w,h=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); L=sys.argv[5:]
o=Image.new('RGB',(c*w,-(-len(L)//c)*h))
for i,l in enumerate(L):
    f=l if '/' in l else f'r_{p}_{l}.jpg'
    o.paste(Image.open(f).convert('RGB').resize((w,h),Image.LANCZOS),(w*(i%c),h*(i//c)))
o.save('c.jpg',quality=93)
