# End to end on synthetic pages: how much of each identifier's AREA ends up under a box?  (tesseract + redactd Standard)
#   python bench/ocr_cover.py        needs the tesseract command, pillow and the shipped model
import io, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, ROOT)
os.environ.setdefault("DISTILLED_DIR", f"{ROOT}/browser/models/redactd-small"); os.environ.setdefault("GLINER_DIR", f"{ROOT}/browser/models/gliner")
os.environ.setdefault("OPENMED_DIR", ""); os.environ.setdefault("REDACTD_STANDARD", "distilled")
from redactd.pipeline import Pipeline
random.seed(11)
FONTS = [f for f in subprocess.run(["fc-list", "-f", "%{file}\n"], capture_output=True, text=True).stdout.split("\n")
         if any(f.endswith("/" + n) for n in ("DejaVuSans.ttf", "DejaVuSerif.ttf", "LiberationSans-Regular.ttf", "LiberationSerif-Regular.ttf"))]
FIRST = ["Priya", "Daniel", "Wei", "Amara", "Jonas", "Lucia", "Omar", "Hana"]; LAST = ["Raman", "Okafor", "Zhang", "Lindqvist", "Moreno", "Haddad", "Sato", "Novak"]
d = lambda n: "".join(random.choice("0123456789") for _ in range(n))
def page(font):
    im = Image.new("L", (1240, 1754), 255); g = ImageDraw.Draw(im); ft = ImageFont.truetype(font, 22); gold = []; y = 100
    def line(parts):
        nonlocal y
        x = 100
        for text, secret in parts:
            if secret: gold.append(g.textbbox((x, y), text, font=ft))
            g.text((x, y), text, font=ft, fill=20); x += g.textlength(text, font=ft)
        y += 34
    line([("Employee record", False)]); y += 20
    for _ in range(5):
        f, l = random.choice(FIRST), random.choice(LAST)
        line([("Name: ", False), (f"{f} {l}", True)]); line([("Email: ", False), (f"{f.lower()}.{l.lower()}{d(2)}@example.org", True), ("   SSN: ", False), (f"{d(3)}-{d(2)}-{d(4)}", True)])
        line([("Phone: ", False), (f"+1 ({d(3)}) 555-{d(4)}", True)]); line([("IBAN: ", False), (f"GB{d(2)} WEST {d(4)} {d(4)} {d(4)} {d(2)}", True)]); y += 20
    return im, gold
def scan(im):
    im = im.filter(ImageFilter.GaussianBlur(0.6)); im = Image.blend(im, Image.effect_noise(im.size, 22), 0.18); b = io.BytesIO(); im.save(b, "JPEG", quality=55); return Image.open(b).copy()
def words(path):
    rows = [r.split("\t") for r in subprocess.run(["tesseract", path, "-", "tsv"], capture_output=True, text=True).stdout.split("\n")[1:]]
    return [((r[2], r[3], r[4]), r[11], (int(r[6]) // 2, int(r[7]) // 2, (int(r[6]) + int(r[8])) // 2, (int(r[7]) + int(r[9])) // 2)) for r in rows if len(r) == 12 and r[0] == "5" and r[11].strip()]

p = Pipeline.from_env(); os.chdir(tempfile.mkdtemp())
for name, degrade in (("clean", lambda x: x), ("scan", scan)):
    covered = total = 0
    for i in range(10):
        im, gold = page(FONTS[i % len(FONTS)]); degrade(im).resize((im.width * 2, im.height * 2), Image.LANCZOS).save("p.png")      # read enlarged, as lib/ocr.ts does
        text, boxes, prev = "", [], None
        for line, w, box in words("p.png"):
            if prev is not None: text += " " if line == prev else "\n"
            boxes.append((len(text), len(text) + len(w), box)); text += w; prev = line
        spans = p.detect(text, "standard")[0]
        mask = Image.new("1", im.size, 0); m = ImageDraw.Draw(mask)
        for s in spans:
            for a, b, (x0, y0, x1, y1) in boxes:
                if a < s.end and b > s.start:
                    k = (y1 - y0) * 0.2; m.rectangle((x0 - k, y0 - k, x1 + k, y1 + k), fill=1)
        for g in gold:
            crop = mask.crop(tuple(int(v) for v in g)); total += 1
            covered += sum(crop.histogram()[1:]) / (crop.width * crop.height) >= 0.95
    print(f"{name:6} identifiers at least 95% covered: {covered}/{total} = {100 * covered / total:.1f}%")
