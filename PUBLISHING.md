# Publishing quickploteasy to PyPI

This project is packaging-complete: it publishes as **`quickploteasy`** (the
name `quickplot` was taken on PyPI), the wheel is reproducible, bundles the
Inter font and its license, ships a `py.typed` marker, and passes
`twine check`. What remains is the release itself.

## 0. Prerequisites (one-time)

- A [PyPI account](https://pypi.org/account/register/) (and optionally a
  [TestPyPI account](https://test.pypi.org/account/register/) for a dry run).
- The distribution name (`quickploteasy`) is available on PyPI — confirm any
  time with:
  ```bash
  curl -s -o /dev/null -w "%{http_code}\n" https://pypi.org/pypi/quickploteasy/json
  # 404 = available, 200 = taken
  ```

## 1. Bump the version

Set `[project].version` in `pyproject.toml` (e.g. `0.1.0`) and add a matching
section to `CHANGELOG.md`. Versions are immutable on PyPI — you cannot re-upload
the same version, so bump for every release.

## 2. Build and verify locally

```bash
rm -rf dist
uv build                       # builds sdist + wheel into dist/
uv run --with twine twine check dist/*   # must print PASSED for both

# Smoke-test the wheel in a throwaway environment:
uv venv /tmp/qp-check
uv pip install --python /tmp/qp-check dist/*.whl
/tmp/qp-check/bin/python -c "import quickploteasy as qp; qp.plot().bar(['a','b'],[1,2]).save('/tmp/ok.png')"
```

## 3a. Publish — automated (recommended: Trusted Publishing)

No API tokens to store. GitHub Actions authenticates to PyPI via OIDC.

1. On PyPI: **Your projects → Publishing → Add a pending publisher** with:
   - PyPI Project Name: `quickploteasy`
   - Owner: `naryan`  ·  Repository: `quickplot`
   - Workflow name: `publish.yml`  ·  Environment: `pypi`
2. In the GitHub repo settings, create an **Environment** named `pypi`.
3. Confirm the `url:` in `.github/workflows/publish.yml` reads
   `https://pypi.org/p/quickploteasy`.
4. Cut a release:
   ```bash
   git tag v0.1.0 && git push origin v0.1.0
   ```
   Then publish a GitHub Release for that tag. The `publish.yml` workflow builds,
   checks, and uploads automatically.

## 3b. Publish — manual (API token)

For a one-off upload from your machine:

```bash
# Create a token at https://pypi.org/manage/account/token/ (scope: entire account
# for the first upload, then narrow it to the project).
uv build
uv run --with twine twine upload dist/*
# username: __token__
# password: pypi-...   (your token)
```

TestPyPI dry run first (safe, throwaway index):

```bash
uv run --with twine twine upload --repository testpypi dist/*
pip install --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ quickploteasy
```

## Note on this sandbox

The Claude Code environment's egress proxy blocks direct writes to PyPI, so the
actual `twine upload` must run from your machine or from the GitHub Action.
Everything up to that point (build, metadata check, install test) is verified
here.
