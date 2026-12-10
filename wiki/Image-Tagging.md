# Image Tagging and Deployment

How the quickstart workflows tag the LCFS container images in GitHub Container Registry (GHCR), and how `merge.yml` (TEST) and `release.yml` (PROD) work out which image to deploy.

**In short:** images are built **once**, when a pull request is opened or updated. They are tagged with the **PR number**. TEST and PROD never rebuild. They look up which PR produced the commit being deployed, and deploy that PR's images.

```
 PR #5654 opened/updated            merged to main                 release published
 ───────────────────────           ────────────────              ──────────────────
 pr-open.yml                        merge.yml                      release.yml
   build backend + frontend           commit a8d931e5 on main        tag v1.x on a8d931e5
   tag :5654  and :50ffb28c…          → which PR? #5654              → which PR? #5654
   deploy to the PR preview           deploy :5654 to TEST           deploy :5654 to PROD
                                                                     add tag :prod
```

## Where the images live

| Image | Location |
|---|---|
| Backend | `ghcr.io/bcgov/lcfs/backend` |
| Frontend | `ghcr.io/bcgov/lcfs/frontend` |

Both are built from `<package>/Dockerfile.quickstart`. The dynamic scheduler CronJob reuses the backend image, so it has no image of its own. The packages are public, so OpenShift pulls them without a pull secret.

## 1. Build and tag: `pr-open.yml`

This workflow runs on every push to a pull request that targets `main`. The `builds` job builds both images with `bcgov/actions/builder` and gives each image **two tags**:

| Tag | Example | Behaviour |
|---|---|---|
| PR number | `5654` | **Moves.** Every push to the PR rebuilds, and this tag moves to the newest build. |
| PR head commit SHA | `50ffb28cda557cfccc1fbed8d5828da5f4de1b42` | **Fixed.** It names one exact build. Each new push adds a new SHA tag. |

- **PR preview:** deploys the **SHA** tag, so each preview shows exactly the commit that was just pushed.
- **TEST and PROD:** deploy the **PR number** tag. When a PR merges, that tag points to the build of its last commit.
- **Every push rebuilds:** no build `triggers` are configured, so the `tag_fallback: latest` setting never applies.
- **No other builds:** nothing is built on `main`, on a release, or for a commit SHA on `main`.

## 2. Why there is no image for the commit on `main`

When a PR is squash-merged, GitHub creates a **new** commit on `main` with a new SHA, so GHCR has **no image tagged with a `main` commit SHA**. For example:

| Commit | SHA | Image tag in GHCR |
|---|---|---|
| Last commit on the PR branch | `50ffb28c…` | ✅ `:50ffb28c…` |
| Squash commit on `main` | `a8d931e5…` | ❌ none |
| The PR | #5654 | ✅ `:5654` |

Both commits contain the same code. The workflows link the `main` commit back to the PR, and so to its `:5654` image. Section 3 shows how.

## 3. How the deploy workflows find the tag

`merge.yml` and `release.yml` both start with an `init` job that turns a commit into a PR number. It uses `bcgov/action-get-pr`.

### Which commit is looked up

| Workflow | Trigger | Commit looked up |
|---|---|---|
| `merge.yml` | Push to `main` (a PR was merged) | The pushed commit, i.e. the squash commit |
| `release.yml` | A GitHub release is **published** | The commit the release tag points to |
| Either | Run by hand with the `pr` input | No lookup. The `pr` value is used as the tag. |

### How the PR is found

1. **GitHub API.** `GET /repos/bcgov/lcfs/commits/<sha>/pulls` asks GitHub which PR brought the commit into `main`. GitHub records this link at merge time: the PR's `merge_commit_sha` is the squash commit. The first PR in the reply is used. If GitHub hasn't indexed the link yet, it retries after 2 s and 4 s.
2. **Commit message.** If the API finds nothing, it reads the PR number from the squash commit title, the `(#5654)` at the end.
3. **Neither works:** `init` fails and nothing is deployed.

Then `init`:
- checks (in `release.yml`) that `backend:<PR>` and `frontend:<PR>` both exist in GHCR, and writes their digests to the run summary,
- passes the PR number to the deploy job as `IMAGE_TAG`.

### What each workflow deploys

| Workflow | Environment | Tag deployed | Extra tag added |
|---|---|---|---|
| `pr-open.yml` | PR preview, `lcfs-pr-<N>-*` | PR head SHA | none |
| `merge.yml` | TEST | PR number | none |
| `release.yml` | PROD | PR number | `prod`, added after a successful deploy (`promote` job) |

TEST and PROD run **byte-for-byte the same image** for a given PR, the image that was built and checked on the PR preview.

## Common questions

**Which PR does a release deploy?**
The PR that produced the tagged commit. Normally you tag the tip of `main`, so that's the last PR merged. Each squash commit contains everything merged before it, so that image includes all the code on `main` at that point.

**What does the `prod` tag tell me?**
It points to whatever is running in PROD now. It moves on each successful release. To see which PR that is, compare digests in the package's GHCR page, or look at the latest `release.yml` run summary.

**How do I redeploy or roll back?**
Run the workflow by hand with the PR number you want:

```bash
gh workflow run release.yml --ref main -f pr=5654   # PROD
gh workflow run merge.yml   --ref main -f pr=5654   # TEST
```

This uses the **current** deploy settings from `main` with the older images. Publishing a release on an old commit would also roll back, but it would run that old commit's copy of `release.yml`. For a `release` event, GitHub runs the workflow file from the tagged commit.

**A deploy failed with "No valid PR number could be resolved".**
The commit didn't come from a PR, for example a direct push or a manual merge commit. Run the workflow by hand with the `pr` input.

**A deploy failed with "Image … not found".**
That PR's `pr-open.yml` build didn't finish or failed. For example, it was merged while its last build was still running, so `:<PR>` still points to an older build or doesn't exist yet. Re-run the PR's `pr-open.yml` build, then re-run the deploy.

**Do I need to do anything when I open a PR?**
No. Only PRs that target `main` are built. Each push rebuilds, and the PR-number tag always follows your latest push.

## Related

- [Release Model](Release-Model.md): trunk-based development and how releases are cut
- Workflows: `.github/workflows/pr-open.yml`, `merge.yml`, `release.yml`
