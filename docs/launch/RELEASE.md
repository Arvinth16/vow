# Releasing to PyPI

The `Release` workflow (`.github/workflows/release.yml`) publishes when a `v*` tag is pushed, using PyPI
trusted publishing, so no token is stored anywhere.

One-time setup (on pypi.org, signed in as you):

1. Account → Publishing → "Add a new pending publisher".
2. PyPI project name `vow-lang`, owner `Arvinth16`, repository `vow`, workflow `release.yml`,
   environment `pypi`.
3. On GitHub: Settings → Environments → New environment `pypi`.

Each release:

    git tag v0.2.0
    git push origin v0.2.0

The workflow builds, uploads to PyPI, and creates a GitHub release with the sdist and wheel.
