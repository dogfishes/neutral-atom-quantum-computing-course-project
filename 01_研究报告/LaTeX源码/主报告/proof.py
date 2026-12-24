import pymupdf as fitz,sys
from PIL import Image
d=fitz.open(sys.argv[1])
print(len(d),len(d.get_toc()))
out=Image.new('RGB',(1050,300*((len(d)+4)//5)),'#ccc')
for i,p in enumerate(d):
 a=p.get_text();print(i+1,len(a),a.splitlines()[2:4] if len(a)<250 else '',round(max([x[3] for x in p.get_text('blocks') if x[1]<770] or [0])))
 pix=p.get_pixmap(matrix=fitz.Matrix(.34,.34))
 out.paste(Image.frombytes('RGB',(pix.width,pix.height),pix.samples),(210*(i%5),300*(i//5)))
out.save('proof.jpg',quality=85)
