# Research Deferral v0.3 · private release candidate 2

Extract the ZIP into an empty directory. In that directory run these commands with Python 3.9 or newer. They use only the standard library and finish offline.

```sh
python3 -B -m unittest -v
python3 -B reproduce.py
```

The 11 included tests cover the two benchmark implementations. The six earlier Qattara prototype tests and external project material are outside this package. The reproduction command verifies the manifest digests, reruns all three arms of both benchmarks, and checks every archived field, including the case-level traces, factual errors, deferrals and citation judgments. A mismatch exits with an error. The archive's recorded generator revisions supply provenance for the standalone run. Git is unnecessary. The Git commands in the original frozen protocols apply to the research checkout.

## Result

On 14 author-designed synthetic families, at matched coverage of 11 answers, v0.2 selective made 8 errors, v0.3 selective made 1, and always-research made 0. At the frozen operating point, v0.3 selective used 9 lookups versus 14 for always-research and missed one correction. In the Dune case, the supplied ledger appeared applicable. Retrieval exposed a correction from 15 seats to 17. See `v03/result.json` for every case, including the unresolved ones.

These figures describe a deterministic offline worker operating on controlled English. Real-model performance, probability calibration and generalization remain untested. The included scoring keys make these cases suitable for reproducing results. Future blind evaluation needs independent cases.

## Licenses and provenance

See NOTICE.md for attribution and scope, LICENSES/ for the terms, and MANIFEST.json for the license, source and checksum of each payload file. The ZIP checksum also covers the manifest. Packaged Python code and tests carry MIT. Project documentation and synthetic research data carry CC BY 4.0. RC2 is staged privately pending publication approval.
