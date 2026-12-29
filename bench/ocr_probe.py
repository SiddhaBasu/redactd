# How many identifiers does each OCR engine read correctly from clean and degraded page images? (docs/IMAGE_REDACTION.md)
#   pip install rapidocr_onnxruntime==1.2.3 pillow    plus the tesseract command;   python bench/ocr_probe.py
import os, random, io, re, tempfile, time, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from rapidocr_onnxruntime import RapidOCR
random.seed(7)
os.chdir(tempfile.mkdtemp())
FONTS=[f for f in subprocess.run(["fc-list","-f","%{file}\n"],capture_output=True,text=True).stdout.split("\n") if re.search(r"(DejaVuS(ans|erif)|Liberation(Sans|Serif|Mono))(-Regular)?\.ttf$",f)]
FIRST=["Priya","Daniel","Wei","Amara","Jonas","Lucia","Omar","Hana"]; LAST=["Raman","Okafor","Zhang","Lindqvist","Moreno","Haddad","Sato","Novak"]
d=lambda n:"".join(random.choice("0123456789") for _ in range(n))
def page():
    vals=[]; lines=["Employee record - confidential",""]
    for _ in range(5):
        f,l=random.choice(FIRST),random.choice(LAST)
        v=[f"{f} {l}",f"{f.lower()}.{l.lower()}{d(2)}@example.org",f"{d(3)}-{d(2)}-{d(4)}",f"+1 ({d(3)}) 555-{d(4)}",f"GB{d(2)} WEST {d(4)} {d(4)} {d(4)} {d(2)}"]
        vals+=v
        lines+=[f"Name: {v[0]}",f"Email: {v[1]}   SSN: {v[2]}",f"Phone: {v[3]}",f"IBAN: {v[4]}",""]
    return lines,vals
def draw(lines,font):
    im=Image.new("L",(1240,1754),255); g=ImageDraw.Draw(im); ft=ImageFont.truetype(font,22)   # A4 at 150 dpi, ~11 pt
    for i,t in enumerate(lines): g.text((100,100+i*34),t,font=ft,fill=20)
    return im
def scan(im):   # an ordinary office scan: slight skew, soft, grey, noisy
    im=im.rotate(random.uniform(-1.2,1.2),resample=Image.BICUBIC,fillcolor=255).filter(ImageFilter.GaussianBlur(0.6))
    n=Image.effect_noise(im.size,22); im=Image.blend(im,n,0.18); b=io.BytesIO(); im.save(b,"JPEG",quality=55); return Image.open(b).copy()
def photo(im):  # a poor phone photo: tilted, smaller, blurred, uneven light
    im=im.rotate(random.uniform(-4,4),resample=Image.BICUBIC,fillcolor=235).resize((868,1228),Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.8))
    grad=Image.linear_gradient("L").resize(im.size).point(lambda p:int(150+p*0.4)); from PIL import ImageChops
    im=ImageChops.multiply(im,grad); n=Image.effect_noise(im.size,30); im=Image.blend(im,n,0.2); b=io.BytesIO(); im.save(b,"JPEG",quality=40); return Image.open(b).copy()
norm=lambda s:re.sub(r"[^a-z0-9@]","",s.lower())
rapid=RapidOCR()
def tess(p): return subprocess.run(["tesseract",p,"-"],capture_output=True,text=True).stdout
def rap(p):
    r,_=rapid(p); return "\n".join(x[1] for x in (r or []))
res={}; pages=[(page(),FONTS[i%len(FONTS)]) for i in range(10)]
for (lines,vals),font in pages:
    clean=draw(lines,font)
    for name,im in (("clean",clean),("scan",scan(clean)),("photo",photo(clean))):
        im.save("p.png")
        for eng,fn in (("tesseract",tess),("rapidocr",rap)):
            t=time.time(); out=norm(fn("p.png")); dt=time.time()-t
            r=res.setdefault((name,eng),[0,0,0.0]); r[0]+=sum(norm(v) in out for v in vals); r[1]+=len(vals); r[2]+=dt
for (n,e),(ok,tot,t) in res.items(): print(f"{n:6} {e:10} read exactly {ok}/{tot} = {100*ok/tot:.1f}%   {t/len(pages):.2f} s/page")
print(len(FONTS),"fonts")
