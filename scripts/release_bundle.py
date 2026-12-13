"""Prepare release assets after testing the wheel (build environment, Python 3.12)."""

import hashlib
import os
import re
import shutil
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def build_bundle(root: Path, output: Path) -> str:
    with (root / "pyproject.toml").open("rb") as stream:
        version = tomllib.load(stream)["project"]["version"]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Release bundles require a stable X.Y.Z version")
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    section = changelog.partition("\n## ")[2].partition("\n## ")[0]
    if section.split()[:1] != [version]:
        raise ValueError("First changelog entry must match the package version")

    output.mkdir(parents=True, exist_ok=False)
    assets = output / "assets"
    assets.mkdir()
    for suffix in ("-py3-none-any.whl", ".tar.gz"):
        name = f"abasto_route_planner-{version}{suffix}"
        shutil.copyfile(root / "dist" / name, assets / name)

    shutil.copyfile(root / "docs/index.html", assets / "abasto.html")
    with ZipFile(assets / "examples.zip", "w", compression=ZIP_DEFLATED) as archive:
        for name in (
            "LICENSE",
            "examples/abasto.json",
            "examples/sensitivity.json",
            "examples/csv/settings.csv",
            "examples/csv/producers.csv",
            "examples/csv/routes.csv",
        ):
            archive.write(root / name, name)

    checksums = []
    for file in sorted(assets.iterdir()):
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        checksums.append(f"{digest}  {file.name}\n")
    (assets / "SHA256SUMS").write_text("".join(checksums), encoding="utf-8")
    intro = (
        "Download **abasto.html** and open it in your browser. Choose EN or ES. "
        "The demo runs offline and uses synthetic data.\n\n"
        "Descargá **abasto.html** y abrilo en tu navegador. Elegí ES para usarlo en español. "
        "El ejemplo funciona sin conexión y usa datos ficticios.\n\n"
        "For Python 3.10+, extract **examples.zip** beside the wheel and run\n\n"
        f"```sh\npython -m pip install ./abasto_route_planner-{version}-py3-none-any.whl\n"
        "abasto-routes examples/csv\n```\n\n"
        "The sample selects AB and CD for 79 km and 990 hypothetical cost units.\n\n"
        "## Changes\n\n"
    )
    (output / "notes.md").write_text(
        intro + section.partition("\n")[2].strip() + "\n", encoding="utf-8"
    )
    return f"v{version}"


if __name__ == "__main__":
    # Build a bundle for release PRs too. Only the exact main-branch commit
    # title in the CI workflow can authorize creating a public GitHub release.
    tag = build_bundle(Path.cwd(), Path("release-bundle"))
    if "GITHUB_OUTPUT" in os.environ:
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as stream:
            print(f"tag={tag}", file=stream)
    print(f"Prepared {tag} in release-bundle/")
