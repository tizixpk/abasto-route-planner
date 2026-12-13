# Contributing to Abasto

The primary maintainer is [@tizixpk](https://github.com/tizixpk). Contributions and independent checks are welcome in English or Spanish. For a change to the model or input format, please open an issue first describing the use case and tradeoffs.

## Reproduce a result

You can help without writing code. Open [the demo](docs/index.html) locally, follow [the worked example](README.md#check-the-result-by-hand) or [la guía en español](docs/guia-es.md), then [report what you observed](https://github.com/tizixpk/abasto-route-planner/issues/new?template=scenario.yml). Include your version, the smallest reproducible inputs, the result you expected and the method you used to check it. Reports that confirm a result are useful when the comparison is independent.

Use synthetic or authorized anonymized data. Omit private locations, personal details, credentials and commercial records. Label modeled results separately from measured outcomes. See [SECURITY.md](SECURITY.md) for private reports.

## Submit a change

1. Create a branch on your fork. Keep the change focused and the runtime dependency-free.
2. Add a test for the behavior. For a bug, check that it fails on the original revision. Preserve the cost, distance and route ID tie-breaks.
3. Update the relevant example, guide or changelog and run the checks below.
4. Open a pull request explaining the problem, the solution, evidence and remaining limitations. Link the related issue.

Contributions use the [MIT license](LICENSE). Keep discussions respectful.

## Run the checks

From the project root, the Python suite needs only Python 3.10 or newer.

```sh
python -m unittest discover -s tests -v
python -m abasto_routes examples/csv
python -m abasto_routes examples/abasto.json --sensitivity examples/sensitivity.json
```

For the complete checks, use a fresh virtual environment with Python 3.12. Install the development tools there.

```sh
python -m pip install 'ruff==0.17.7' 'coverage>=7.10.6,<8' playwright build twine
ruff check .
ruff format --check .
python -m coverage erase
python -m coverage run -m unittest discover -s tests
python -m coverage combine
python -m coverage report --fail-under=95
python -m playwright install chromium
python -m unittest discover -s browser_tests -v
python -m build
python -m twine check --strict dist/*
```

Coverage includes CLI subprocesses. The [CI workflow](.github/workflows/ci.yml) also installs the wheel into a separate environment and compares JSON and CSV output from outside the checkout. When changing the browser example, keep the downloaded JSON reproducible in Python and check both languages at a narrow viewport.

## Release process

1. Create a `release/X.Y.Z` branch. Set the same stable version in `pyproject.toml` and `abasto_routes/__init__.py` and put the matching entry first in the changelog.
2. Open a pull request. The packaging job checks the example ZIP against the installed wheel and uploads a preview bundle. Download it and run `sha256sum -c SHA256SUMS` in its `assets` folder to check the files.
3. To publish on GitHub, merge with the exact commit title `Release vX.Y.Z`. Use an ordinary commit title to merge without publishing. The GitHub release job waits for all tests on main, checks the title, refuses existing tags and verifies that main still points to the tested commit.
4. PyPI publication is separate. Configure a trusted publisher for the package `abasto-route-planner`, owner `tizixpk`, repository `abasto-route-planner`, workflow `publish.yml` and environment `pypi`. Run **Publish package to PyPI** on main with the existing release tag. The workflow rebuilds and checks the tagged source before publishing.
