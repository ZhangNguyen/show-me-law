# OCR / document-parsing stack for Vietnamese legal RAG (2026-11)

Method: web search only. No hands-on CER test was run: tesseract and LibreOffice are not installed here (only poppler), so a docx->PDF->OCR->CER loop would need installing several tools. Scores below come from vendor or aggregator claims. There is no independent Vietnamese legal-document benchmark for most of these models.

## Key findings
- Born-digital docx and PDF should skip OCR. The 108 docx in `data/raw` should be parsed natively (python-docx or similar). Text-layer PDFs should use pdftotext / pymupdf. OCR is only for PDFs with no usable text layer. Detect that per page: if fewer than ~50 chars or the text is garbled, send the page to OCR.
- Cloudflare Containers max out at 4 vCPU / 12 GiB; the practical tier is standard-1 (1/2 vCPU, 4 GiB) ([limits](https://developers.cloudflare.com/containers/platform-details/limits/)). That fits Tesseract. It does not fit a 1B VLM at usable speed. All VLM OCR must therefore be an API call or an offline ingest-time job on a GPU box.
- OmniDocBench is saturating (top models above 90, gaps of 1-2 points), so it is a poor discriminator for this decision ([arXiv 2605.07492](https://arxiv.org/html/2605.07492)). olmOCR-Bench is English-only.
- Only closed VLMs have independent Vietnamese evidence. VMMU reports about 6.6% mean CER for closed VLMs on embedded Vietnamese text, and some open models above 200% CER ([VMMU](https://arxiv.org/pdf/2508.13680)).
- SenOCR-Vi is a Vietnamese LoRA fine-tune of PaddleOCR-VL-1.6 (0.96B, Apache-2.0). On the authors' 160-page Vietnamese set it scores 82.83 composite, versus 80.90 for base PaddleOCR-VL-1.6, 83.10 for Claude Sonnet 4.6, 82.10 for ChatGPT-5.2 and 85.60 for chandra-ocr-2 ([model card](https://huggingface.co/VietAlphaLabs/SenOCR-Vi)). These are the authors' own numbers. Treat them as a promising lead to verify.

## Comparison

| Option | Vietnamese diacritics | Layout / tables / headings | Output | Speed / cost per page | CPU / RAM | License | Deploy ease |
|---|---|---|---|---|---|---|---|
| Tesseract 5 (vie) | OK on clean 300dpi scans. Weak on stamps, noise and low resolution; the survey cites diacritics as the limit | None (plain text; hOCR only) | txt / hOCR | ~1-3 s CPU, free | Yes, <1 GiB | Apache-2.0 | Trivial |
| PaddleOCR PP-OCRv5 | Latin/Vietnamese rec model exists; mid-range accuracy | Detection only; PP-StructureV3 adds layout and tables, heavier | json / md | CPU feasible but slow with Structure; free | 2-4 GiB for Structure | Apache-2.0 | Moderate (Paddle deps) |
| VietOCR | Good on cropped lines, needs a separate detector | None | line text | free | CPU OK | Apache-2.0 | Needs a pipeline; stale |
| EasyOCR | Vietnamese supported, below Paddle/Tesseract in practice | None | text | slow on CPU | 2+ GiB | Apache-2.0 | Easy but not recommended |
| PaddleOCR-VL 1.5/1.6 (0.9B) | Base 80.9 on the SenOCR Vietnamese set | Strong (OmniDocBench SOTA claims, [arXiv 2510.14528](https://arxiv.org/pdf/2510.14528)) | md / json | GPU: fast. CPU: too slow | GPU, ~4 GB VRAM | Apache-2.0 | vLLM / Docker |
| SenOCR-Vi (Paddle-VL fine-tune) | 82.83 composite and 86.7% text, vendor-reported | Same as base | md via PaddleOCR pipeline | Self-hosted GPU; about $0 marginal | GPU, 1B params | Apache-2.0 | Moderate |
| dots.ocr / MinerU 2.5 / olmOCR 2 / DeepSeek-OCR 2 / GLM-OCR / chandra-ocr-2 | Mostly untested on Vietnamese. chandra-ocr-2 scores 85.6 on the SenOCR Vietnamese set | Strong; olmOCR 2 scores 82.4 and chandra-ocr-2 85.9 on English olmOCR-Bench ([Codesota](https://www.codesota.com/benchmark/olmocr-bench)) | md | Need a GPU; open weights | GPU only | Mixed; check each (some non-commercial or OpenRAIL) | vLLM |
| Surya / Marker | Surya lists Vietnamese; quality unverified | Good layout and tables | md | CPU slow; GPU fast | 4+ GiB | GPL code and OpenRAIL-M weights with revenue limits | Moderate |
| Docling (IBM) | Uses its own or Tesseract/RapidOCR for scans, so only as good as the OCR engine | Strong on born-digital PDF and docx | md / json | CPU OK; slow on scans | 2-4 GiB | MIT | Easy. Useful for text-layer PDF and docx |
| Mistral OCR 4.x API | Not independently tested on Vietnamese | Good; tables, md out | md | $4 per 1,000 pages, $2 batch ([Mistral](https://mistral.ai/pricing/api/)) | n/a (API) | Proprietary | Trivial |
| Gemini (2.5/3 Flash/Pro) | Best independent evidence on Vietnamese (VMMU ~6.6% CER for closed VLMs) | Good; can be prompted to emit Chương/Điều/Khoản md | md via prompt | Roughly $0.001-0.005/page on Flash (estimate; not verified this session) | n/a | Proprietary | Trivial |
| GPT / Claude vision | Claude Sonnet 4.6 83.1 and GPT-5.2 82.1 on the SenOCR Vietnamese set | Good with prompting | md | Higher cost per page than Flash | n/a | Proprietary | Trivial |
| Azure DI / Google Document AI | Vietnamese supported; decent | Good tables; no legal-structure awareness | json / md | ~$1.5-10 per 1,000 pages | n/a | Proprietary | Easy, but extra cloud vendor |

## Recommendation
0. Routing: docx via native parse; PDFs via pymupdf/pdftotext when a text layer exists; OCR only for image-only pages. Legal structure (Chương/Điều/Khoản) is rebuilt in the existing chunker from the text with regexes, not from the OCR layout. That is more reliable than any OCR layout model.
1. Primary for scans: a VLM API with a fixed prompt ("transcribe to Markdown, keep diacritics, keep Chương/Điều/Khoản headings, drop stamps and signatures"). Use Gemini Flash as the default (cheap, strong on Vietnamese, handles whole PDFs). Mistral OCR 4 is an alternative at $4 per 1,000 pages. Both run from a Container with no heavy RAM. Scanned legal PDFs are a modest volume, so cost is negligible. Run it as an async ingest job, not on the query path.
2. Fallback (offline or no external API): run SenOCR-Vi (or base PaddleOCR-VL-1.6) on a rented GPU or local GPU at ingest time, then ship the resulting markdown. If a CPU-only fallback is needed inside the container, use Tesseract `vie` with OCRmyPDF and accept lower quality. Add an LLM post-correction pass for diacritics ([arXiv 2410.13305](https://www.arxiv.org/pdf/2410.13305v2)).
3. Before committing, build a gold set of 20-30 scanned pages from thuvienphapluat/vbpl. Measure CER and Điều-heading recall for Gemini Flash, Mistral OCR, SenOCR-Vi and Tesseract. This is the one thing no public benchmark answers. Licensing for self-hosted models needs a check before commercial use.

## Not done / caveats
- No hands-on CER test (tools missing; skipped to save time).
- Cost figures for Gemini, Azure and Google are estimates, not fetched this session.
- Several benchmark numbers are from aggregators (Codesota) and vendor model cards; versions of OmniDocBench are mixed.

## Sources
- OmniDocBench saturation paper: https://arxiv.org/html/2605.07492
- OmniDocBench README: https://raw.githubusercontent.com/opendatalab/OmniDocBench/main/README.md
- Codesota OmniDocBench: https://www.codesota.com/ocr/benchmark/omnidocbench
- Codesota olmOCR-Bench: https://www.codesota.com/benchmark/olmocr-bench
- VMMU (Vietnamese multimodal benchmark): https://arxiv.org/pdf/2508.13680
- SenOCR-Vi: https://huggingface.co/VietAlphaLabs/SenOCR-Vi
- PaddleOCR-VL: https://arxiv.org/pdf/2510.14528
- Vietnamese document analysis survey: https://arxiv.org/html/2506.05061v1
- Vietnamese OCR post-correction: https://www.arxiv.org/pdf/2410.13305v2
- Mistral pricing: https://mistral.ai/pricing/api/
- Cloudflare Containers limits: https://developers.cloudflare.com/containers/platform-details/limits/
