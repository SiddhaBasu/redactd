# Image and scanned-document redaction: design

**Status (step 1 built, beta).** Screenshots, pictures and scanned PDFs are read in the browser with tesseract.js
(`apps/web/lib/ocr.ts`), reviewed on a page view with hand-drawn boxes, painted into the pixels, and read again before
download. Tesseract was chosen over the PaddleOCR in this design because step 1 only covers screenshots and clean scans,
where it did at least as well (table below) and is far smaller to ship. Phone photos still need the second engine.
Measured with `python bench/ocr_cover.py` (250 synthetic identifiers, share of each at least 95% covered): ordinary scans
99.6%, clean renders 96.0%. The 99% bar below has **not** been shown on a real test set, which does not exist yet.

Status: design only, nothing built. 29 December 2026.

## Goal and rules
Take a photo, screenshot or scanned PDF and return a copy with personal data painted out.

1. **On the person's device by default.** It costs us nothing per page and keeps the privacy promise.
2. **No third-party OCR or AI service.** Documents never go to Google, Amazon or a hosted model.
3. **Fail loudly.** A page that was read badly must never look finished.
4. **A person reviews the picture** and can draw, resize and delete boxes. No "one click and send".

## What was measured
`bench/ocr_probe.py`: 10 synthetic A4 pages, 250 identifiers (names, emails, SSNs, phones, IBANs), 5 fonts.
"Read exactly" means the OCR text contains the whole value, spaces and punctuation ignored.

| Page quality | Tesseract 5.3 | RapidOCR 1.2.3 (PaddleOCR mobile models) |
|---|---|---|
| Clean render, 150 dpi | 95.6%, 0.47 s | 89.6%, 1.10 s |
| Ordinary scan (slight skew, noise, JPEG) | 96.4%, 0.47 s | 96.4%, 0.96 s |
| Poor phone photo (tilt, blur, uneven light, small) | **0.0%** | **81.6%**, 0.60 s |

Times are per page on a 4-CPU container, native code. The browser (WebAssembly) will be slower: measure it.
The RapidOCR model files are about 14 MB in total.

Limits: synthetic, printed English, one page layout, small sample. No handwriting, stamps, tables or real photos.
Tesseract ran with default settings; page straightening and thresholding would likely rescue much of the 0%.

**What follows from it**
* OCR alone misses or misreads 4 to 18 values in 100. The text detectors cannot find what was read wrongly.
* Use the PaddleOCR family (Apache 2.0) as the main engine: it degrades far more gently.
* Straighten and clean the image before reading it.

## Pipeline
```
image / PDF page
  -> 1 triage       has a text layer? use it (lib/pdf.ts). OCR only scans and the pictures inside pages
  -> 2 prepare      EXIF rotation, deskew, perspective, contrast; refuse or warn if too small or blurred
  -> 3 read         text-line detection + recognition -> words, boxes, confidence
  -> 4 find         a) existing rules + model on the text   b) OCR-tolerant rules   c) visual finders
  -> 5 review       boxes on the page image; low-confidence areas highlighted; draw / delete
  -> 6 export       paint into the pixels; new PNG or image-only PDF (imagePdf exists); no metadata
  -> 7 verify       OCR the output again; any redacted value still readable blocks the download
```

**Step 3 output reuses what PDF redaction built.** Each word becomes a `Run` with a position, so findings map to
boxes with the same code. OCR gives true word boxes, so no glyph-width estimate is needed.

**4b, tolerating OCR errors** (the part that decides quality):
* Try common confusions (O/0, l/1/I, S/5, B/8) before checksum rules; in OCR mode a failed checksum lowers
  confidence instead of discarding the match.
* Anchor on labels: whatever follows "SSN", "Account", "DOB" or "Name" is covered, readable or not.
* A found value is also matched approximately (one or two characters off) elsewhere in the batch.
* Text that was detected but read with low confidence is shown as "couldn't read this". In strict mode it is
  blacked out until the person unticks it.

**4c, things that are not text**

| What | Approach | Notes |
|---|---|---|
| Faces | YuNet (MIT, about 230 KB) | On by default |
| QR codes and barcodes | ZXing (Apache 2.0) | Cover always: they often encode names or account numbers |
| Signatures | First: boxes near "Signature" / "Signed" labels, plus hand drawing. Later: our own small detector | No licence-clean ready model confirmed. Avoid Ultralytics YOLO (AGPL, check before any use) |
| Logos, stamps, handwriting | Manual boxes | Say so in the interface |

## Cost
| Option | Cost per 1,000 pages | Privacy |
|---|---|---|
| On device (default) | $0 to us | Nothing leaves |
| Our Fly machine (opt-in, later) | about $0.05 of compute at 2 s a page and ~$66 a month per machine, plus idle time | Image reaches our server, memory only |
| Cloud OCR (Google, AWS, Azure) | about $1.50 (third-party figures; check vendor pages) | Breaks our promise: rejected |

The server estimate assumes 2 s a page on the 2-CPU machine, which is not measured. No GPU is needed.

Efficiency: skip OCR for pages with real text; download OCR models only when the first image is added and cache
them with the same SHA-256 check as today; one page at a time in a worker; cap at 100 pages and about 3,000 px
on the long side.

## Build order and the bar for each step
| Step | Contents | Ship only when |
|---|---|---|
| 0 | Real test set: 100+ scans and photos of made-up documents, printed and re-captured | Exists, with boxes labelled |
| 1 | Screenshots and clean scans: OCR in the browser, review canvas, manual boxes, export, verify | 99% of identifier boxes covered on that set |
| 2 | Scanned PDFs (mixed pages), deskew and clean-up, faces, codes | 97% on ordinary scans |
| 3 | Phone photos: perspective correction, quality gate | 95%, otherwise "retake the photo" |
| 4 | Signatures model, bulk, optional server OCR | Demand shows it |

The measure is **area covered**, not text read: a misread value inside a painted box is still safe.

Label step 1 "beta: check every page". Never claim it finds everything.

## Pricing suggestion
Single images free (they cost us nothing). Bulk scans and, later, server OCR in Pro.

## To decide before building
1. Printed English only at first? (recommended)
2. Is the extra download of roughly 14 MB of models plus the runtime acceptable on the free tier?
3. Should strict mode (black out unreadable text) be on by default? (recommended)

## To check before building
* Licences of the exact model files (upstream PaddleOCR cards), and of any face or barcode package.
* Browser speed and memory on a mid-range phone and laptop.
* A newer PP-OCR mobile release against the one measured.
