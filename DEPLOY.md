# Deploy BizLens to GitHub and PyPI

Use this checklist for **v2.3.5** (and later releases).

---

## 0. Preconditions

- [ ] Clean working tree after review (`git status`)
- [ ] Tests pass (see §1)
- [ ] Version is identical in:
  - `src/bizlens/__init__.py` → `__version__`
  - `pyproject.toml` → `[project].version`
  - `setup.py` → `version=`
  - `CHANGELOG.md` top section
- [ ] PyPI API token available (`~/.pypirc` or `TWINE_USERNAME=__token__`)
- [ ] GitHub write access to `solutiongate-learn/bizlens`

---

## 1. Verify locally

```bash
cd /path/to/bizlens

# Install editable + test
python -m pip install -e .
python -m unittest tests.test_regressions -v

# Optional smoke
python - <<'PY'
import bizlens as bl
assert bl.__version__ == "2.3.5"
df = bl.load_dataset("sales_india_store_revenue")
assert (df["Revenue_Lakh"] > 0).all()
print("ok", df.shape)
PY
```

---

## 2. Build the distribution

```bash
python -m pip install -U build twine
rm -rf dist build src/*.egg-info src/bizlens.egg-info
python -m build
python -m twine check dist/*
```

Expected artifacts:

- `dist/bizlens-2.3.5-py3-none-any.whl`
- `dist/bizlens-2.3.5.tar.gz`

---

## 3. Publish to PyPI

**Test PyPI first (recommended):**

```bash
python -m twine upload --repository testpypi dist/*
# pip install -i https://test.pypi.org/simple/ bizlens==2.3.5
```

**Production PyPI:**

```bash
python -m twine upload dist/*
```

Verify: https://pypi.org/project/bizlens/2.3.5/

---

## 4. Push to GitHub and tag

```bash
git add -A
git status   # review
git commit -m "release: v2.3.5 — trust fixes, ml/viz modules, curriculum packaging"
git tag -a v2.3.5 -m "BizLens v2.3.5"
git push origin main
git push origin v2.3.5
```

Optional: create a GitHub Release from tag `v2.3.5` with CHANGELOG notes.

---

## 5. Post-release smoke (Colab / clean venv)

```bash
python -m venv /tmp/bl235 && source /tmp/bl235/bin/activate
pip install bizlens==2.3.5
python -c "import bizlens as bl; print(bl.__version__); bl.load_dataset('tips').head()"
```

Open one Colab notebook from the README and run the setup cell (`bizlens>=2.3.5`).

---

## 6. What not to upload

- Local `.venv`, `dist/` after failed builds (rebuild clean)
- Secrets, analytics keys
- Unrelated logs

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Twine 403 | Regenerate API token; use `__token__` as username |
| Wrong version on import | Uninstall previous: `pip uninstall bizlens -y` then reinstall |
| Missing CSV | Ensure `src/bizlens/data/` is in package-data (`pyproject.toml`) |
| Seaborn dataset fails offline | Use `sales_india_store_revenue` or pre-cache seaborn |
