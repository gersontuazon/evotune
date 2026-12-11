# Publishing EvoTune to GitHub

> **IMPORTANT — CURRENT REPOSITORY STATUS:**
> - This repository is **local only**. No GitHub remote (`origin`) exists.
> - `manaed-ai/evotune` is a **PROPOSED** repository name. The `manaed-ai` GitHub organisation **does not exist yet**.
> - **Publishing requires explicit owner approval.** Do not create a remote, push branches, or publish packages without explicit authorisation from the repository owner.

---

## Pre-Publish Checklist

Complete **every** item below on `main` before creating or pushing to any remote repository:

1. **Confirm all merges and automated tests pass on `main`:**
   ```bash
   .venv/bin/pytest tests/unit tests/integration --cov=evotune --cov-report=term-missing
   .venv/bin/pytest tests/e2e
   npm --prefix dashboard run lint
   npm --prefix dashboard run build
   ```

2. **Confirm security checks pass (`T09`):**
   ```bash
   .venv/bin/bandit -r evotune
   .venv/bin/pip-audit
   npm --prefix dashboard audit --audit-level=high
   ```

3. **Scan git history and working tree for secrets:**
   ```bash
   # Pattern scan across full commit history (review any matches carefully)
   git log -p | grep -iE "(sk-[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z_-]{35}|ghp_[0-9A-Za-z]{36}|AKIA[0-9A-Z]{16}|BEGIN (RSA|OPENSSH|EC) PRIVATE KEY)" || echo "No obvious key patterns matched"

   # Broader audit for accidental secret assignments in tracked files
   git grep -n -iE "(api_key|secret|password|bearer)\s*[:=]\s*['\"][^'\"]{8,}['\"]" -- ':!tests/*' ':!docs/*' ':!.env.example' || echo "No literal secrets matched"

   # If gitleaks is installed, run a full repository scan:
   command -v gitleaks >/dev/null && gitleaks detect --source . --verbose || echo "gitleaks not installed"
   ```

4. **Verify licences and notices are complete and clean:**
   - [LICENSE](../LICENSE) contains the full Apache License 2.0 text.
   - [NOTICE](../NOTICE) and [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) are present and accurate.
   - Confirm no Academic Public License (`ES-at-Scale`) or proprietary (`litellm/enterprise`) code is vendored.

5. **Remove local runtime data and temporary artifacts:**
   ```bash
   rm -rf data/ evotune_runs/ optimized.yaml .env
   git status
   ```
   Confirm `data/`, `.env`, `*.db`, and `.venv/` are not tracked in git (`git ls-files data .env`).

6. **Verify synthetic-only data and honest status labels:**
   - Confirm all datasets in `examples/` and `benchmarks/` are synthetic.
   - Confirm `TEST_RESULTS.md` and `README.md` reflect the final post-merge test and security scan status.

---

## Owner Publication Commands

Run these steps **only after** explicit owner approval and completing the pre-publish checklist above.

### Step (a): Create the GitHub Organisation (or Choose Personal Account)

- **Option 1 — Create the proposed `manaed-ai` organisation (Web UI):**
  1. Sign in to GitHub (`https://github.com`).
  2. Open `https://github.com/organizations/plan` and create the `manaed-ai` organisation.
- **Option 2 — Use personal account `gersontuazon`:**
  No new organisation is needed; substitute `gersontuazon/evotune` in Step (c) below.

### Step (b): Authenticate GitHub CLI

```bash
gh auth login
```

Verify authentication and account/org access:

```bash
gh auth status
```

### Step (c): Create the Private Repository and Push `main`

Using the proposed `manaed-ai` organisation:

```bash
gh repo create manaed-ai/evotune --private --source=. --remote=origin --push
```

Or using the personal account `gersontuazon`:

```bash
gh repo create gersontuazon/evotune --private --source=. --remote=origin --push
```

### Step (d): Tag Release Candidate and Push `main` + Tags

Once `main` is verified and ready to tag (for example `v0.1.0-rc1` or `v0.1.0`):

```bash
git tag -a v0.1.0-rc1 -m "EvoTune v0.1.0 release candidate"
git push -u origin main --tags
```

### Step (e): Post-Publish Follow-Up

1. Verify GitHub Actions `.github/workflows/ci.yml` runs green on the remote `main` branch.
2. Only after the repository exists at its final URL, update the publication-status note in `README.md` and `docs/installation.md` (and make the repository public only if/when explicitly approved by the owner).
