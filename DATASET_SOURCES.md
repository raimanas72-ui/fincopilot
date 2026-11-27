# External dataset source and licensing review

Checked 26 November 2026. No external dataset files were downloaded or incorporated.

| Source | Suitable use | Source and licence status |
| --- | --- | --- |
| FinQA | Supplemental numerical reasoning over corporate filings; not Indian retail advice. | [Project](https://github.com/czyssrs/FinQA), [MIT repository licence](https://github.com/czyssrs/FinQA/blob/main/LICENSE), [paper](https://aclanthology.org/2021.emnlp-main.300/). The paper identifies FinTabNet financial reports and CDLA-Permissive terms. Check the exact source documents, annotations and redistribution conditions before use; the repository licence alone is not a blanket licence for every report. |
| ConvFinQA | Supplemental conversational financial reasoning; not retail-advice training data. | [Project](https://github.com/czyssrs/ConvFinQA), [MIT repository licence](https://github.com/czyssrs/ConvFinQA/blob/main/LICENSE), [paper](https://arxiv.org/abs/2210.03849). Review the source-document and annotation terms separately; do not assume the code licence grants every underlying document. |
| IndicQA | Supplementary reading-comprehension language evaluation, not finance advice. | [AI4Bharat dataset card](https://huggingface.co/datasets/ai4bharat/IndicQA) lists CC BY 4.0. The viewer reports that its loader requires arbitrary code execution. Inspect provenance, attribution, content and loader independently before use. |

The project's own seed files are synthetic, draft-only and need review. These sources are references for planning, not downloaded training inputs.
