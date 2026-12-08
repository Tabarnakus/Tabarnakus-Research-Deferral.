# Research Deferral

When should an AI system answer from what it already has, look for more evidence, or hold off? Research Deferral is an offline benchmark for a small part of that question: how selective lookup changes the trade-off between factual errors and lookup cost.

## Reproduce the benchmark

Start with the [Quickstart](QUICKSTART.md) for Windows, macOS, and Linux. You’ll need Python 3.9 or newer. The tests and replay run offline with no external Python packages. Expect 11 passing tests and exact matches for both archived benchmark runs, including the results for each case.

## What the benchmark found

On 14 author-designed synthetic cases in the v0.3 evaluation:

| Strategy | Errors at equal coverage (11 answers each) |
| --- | ---: |
| v0.2 selective research | 8 |
| v0.3 selective research | 1 |
| Always research | 0 |

At the frozen operating point, v0.3 selective research made **9 lookups out of 14 requests**, versus **14** for always researching, but missed a factual correction. See the [v0.3 results](v03/result.json) and [protocol](v03/protocol.md) for the details.

These runs used deterministic workers, not live language models. They do not establish real-model performance, probability calibration, or generalization. The scoring keys are public so the benchmark can be reproduced; a blind evaluation needs new, independently designed cases.

## License and attribution

The benchmark package uses [MIT](LICENSES/MIT.txt) for its Python code and tests and [CC BY 4.0](LICENSES/CC-BY-4.0.txt) for its documentation and synthetic research data. See the [attribution notice](NOTICE.md) and [manifest](MANIFEST.json) for the package scope. This repository overview sits outside the frozen benchmark payload.
