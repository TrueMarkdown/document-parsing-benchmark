# Sources and permissions

The [MIT license](LICENSE) covers original benchmark software and documentation only. No source PDFs, original annotation files, rendered documents, or parser outputs are distributed. The selection identifies upstream records and describes scripted edits. Respect upstream rights when downloading, processing or sharing derivatives.

* [CUAD v1](https://www.atticusprojectai.org/cuad/) — The Atticus Project, Dan Hendrycks et al., *CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review* (2021). [Publisher mirror and dataset terms](https://huggingface.co/datasets/theatticusproject/cuad/tree/a3c393f5d103fd0c516374e4fdff676c8176dcb1/CUAD_v1). Annotations sampled; contract text reformatted and edited for Redline 30.
* [TAT-QA](https://github.com/NExTplusplus/tat-qa) — Fengbin Zhu et al., *TAT-QA: A Question Answering Benchmark on a Hybrid of Tabular and Textual Content in Finance* (2021). [Development split](https://raw.githubusercontent.com/NExTplusplus/tat-qa/master/dataset_raw/tatqa_dataset_dev.json). Selected paragraphs and tables reformatted into Word and PDF.

Both datasets are attributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Dataset licensing does not automatically clear every underlying contract, exhibit, signature or report for republication or third-party processing. No endorsement is implied.

`benchmark.py` lists source URLs and annotation SHA-256 values. Append each URL-encoded `path` from `selection.json` to the CUAD mirror's `resolve` base in the script for the individual PDF. Downloads are checksum-verified and resumable by file. For offline preparation, supply `python benchmark.py prepare --source-dir PATH` with `CUAD_v1.json`, `full_contract_pdf/` preserving subpaths and case, and `tatqa_dataset_dev.json` directly under `PATH`.
