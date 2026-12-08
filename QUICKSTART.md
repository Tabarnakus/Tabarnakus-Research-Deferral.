# Research Deferral v0.3 · reproduce the benchmark

Use Python 3.9 or newer. All test and reproduction commands use only the standard library and run offline.

## Get the files

For a Git checkout, run the following commands. The URL has two dots before `git`. The destination directory has no trailing dot.

```sh
git clone https://github.com/Tabarnakus/Tabarnakus-Research-Deferral..git research-deferral
cd research-deferral
```

Alternatively, extract the complete standalone ZIP into an empty directory. Open a terminal in the extracted directory containing `reproduce.py` and `MANIFEST.json`. Git is unnecessary for ZIP reproduction.

## Run the checks

On Windows with the Python launcher, run these commands in PowerShell:

```powershell
py -3 --version
py -3 -B -m unittest -v
py -3 -B reproduce.py
```

If the launcher is unavailable or a WindowsApps alias opens the Store, set the full path to your installed Python executable. Replace the example path with yours:

```powershell
$pythonExe = 'C:\Program Files\Python313\python.exe'
& $pythonExe --version
& $pythonExe -B -m unittest -v
& $pythonExe -B reproduce.py
```

On Linux or macOS:

```sh
python3 -B -m unittest -v
python3 -B reproduce.py
```

Expect 11 passing tests, followed by `v02 full archive matched` and `v03 full archive matched` from the reproduction command. The manifest verifies the exact package-file bytes. The runner compares every archived field, including case-level traces, errors, deferrals and citation judgments. To verify the ZIP itself, compare its SHA-256 with a separately published SHA-256 for that exact ZIP. In PowerShell use `Get-FileHash -Algorithm SHA256 -LiteralPath 'C:\path\to\download.zip'`.

Use the test and reproduction commands above for a public checkout. The frozen protocols also describe `benchmark.py --verify` and `benchmark_v03.py --verify`. Those commands derive the generator commit (`code_sha`) from local Git history. The public repository has a different history from the checkout that generated the archives, so a full comparison can fail even when every case matches. `reproduce.py` first checks the packaged bytes, then supplies the recorded generator revisions and compares the complete reruns with the archives.

## Result

On 14 author-designed synthetic families, at matched coverage of 11 answers, v0.2 selective made 8 errors, v0.3 selective made 1, and always-research made 0. At the frozen operating point, v0.3 selective used 9 lookups versus 14 for always-research and missed one correction. In the Dune case, the supplied ledger appeared applicable. Retrieval exposed a correction from 15 seats to 17. See `v03/result.json` for every case, including the unresolved ones.

These figures describe a deterministic offline worker operating on controlled English. Real-model performance, probability calibration and generalization remain untested. The included scoring keys make these cases suitable for reproducing results. Future blind evaluation needs independent cases.

## Licenses and provenance

Credit: Research Deferral contributors, 2026. The packaged Python code and tests carry MIT. Project documentation and synthetic research data carry CC BY 4.0. See NOTICE.md for attribution and scope, LICENSES/ for the terms, and MANIFEST.json for file-level provenance and checksums.
