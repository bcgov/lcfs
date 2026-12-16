# Releases and Hotfixes

How to release LCFS to PROD with the quickstart workflows, and how to ship a hotfix when `main` has work that isn't ready for PROD.

For the general principles (trunk-based development, "fix on the trunk first"), see [Release Model](Release-Model.md). For how images are tagged and picked, see [Image Tagging and Deployment](Image-Tagging.md).

**In short:**
- There is only one long-lived branch, `main`. Every merge deploys to TEST.
- A release is a GitHub release (tag `vX.Y.Z`) published on a commit. `release.yml` deploys the images of the PR that produced that commit. Nothing is rebuilt.
- A hotfix is a release published on a **hotfix branch made from the PROD tag**, instead of on `main`.

## How a release picks its images

Images are built only by `pr-open.yml`, from the **head commit of a pull request**, and tagged with the PR number (e.g. `:5700`). When a release is published, `release.yml`:

1. Asks GitHub which PR contains the tagged commit (`bcgov/action-get-pr`).
2. Checks that `backend:<PR>` and `frontend:<PR>` exist, and prints their digests.
3. Deploys them to PROD, after the `prod` environment's required reviewers approve.
4. Adds the `:prod` tag to them.

The `prod` environment accepts deploys from `main` and from tags matching `v*.*.*`, so a release published on a hotfix branch can deploy too.

## Normal release

Use this whenever everything on `main` is ready for PROD. Keeping `main` releasable (unfinished work behind feature flags) means this is almost always the path.

```
 1. Run "Release Notes" workflow (tag v1.3.16)   → opens a draft PR with the notes
 2. Review the notes, click "Ready for review"    → CI builds images :<notes PR>
 3. Merge the notes PR                            → TEST deploys :<notes PR>
 4. Publish release v1.3.16 on that merge commit  → PROD deploys :<notes PR>
```

Details:
- **Step 1:** Actions → **Release Notes** → Run workflow, with the new tag and, optionally, the planned release date (`YYYY-MM-DD`; defaults to today in Pacific time). It generates the entry in `frontend/public/release-notes.json` from the PRs merged since the previous tag, and opens a **draft** PR titled `chore(release): release notes for v1.3.16`. PRs titled `chore:`, `ci:`, `test:`, `docs:`, `build:` or `style:` are left out, except dependency updates.
- **Step 2:** you can edit the wording in the PR. The PR was opened by GitHub Actions, so **no checks run until a person clicks "Ready for review"**.
- **Step 3:** merging deploys the notes PR's images to TEST. These are the same images PROD will get, so check TEST before you publish.
- **Step 4:** publish the release on the **notes PR's merge commit**. The Release Notes page is baked into the frontend image, so PROD has to get that PR's image. If more PRs merge after the notes PR and you tag a later commit, those PRs ship but are missing from the notes. `release.yml` warns if the released commit has no release-notes entry for the tag.

## Hotfix

Use this when PROD needs a fix now, but `main` has work that must not go to PROD yet.

### The situation

Say PROD runs `v1.3.16`, released from PR #5700 (images `:5700`). Since then, #5710 (an unfinished feature with a new migration) and #5712 (a UI change) have merged to `main` and are on TEST. Then a bug is found in PROD.

```
                v1.3.16 (tag)
                    │
main   ─────────────●──────────●──────────●───────────▶   TEST runs this
                  #5700      #5710      #5712
                    │      (feature +  (UI change)
                    │       migration)
                    │
                 PROD runs this
```

A release from `main` would ship #5710 and #5712. Instead, we build an image that contains **v1.3.16 plus the fix and nothing else**.

### Step 1: Fix it on `main` first

Fix the bug in a normal PR to `main` (e.g. #5718), with a test that reproduces it. Merge it. TEST gets the fix, and the next normal release will include it, so the bug can't come back.

If the bug can't wait for review on `main`, you can do step 2 first and bring the fix to `main` straight after the release. Don't skip it.

### Step 2: Create a hotfix branch from the PROD tag

```bash
git fetch --tags
git switch -c hotfix/v1.3.17 v1.3.16     # start from exactly what PROD runs
git cherry-pick -x <fix commit on main>  # the squash commit of #5718
git push -u origin hotfix/v1.3.17
```

```
main   ─────────────●──────────●──────────●──────────●──────▶
                  v1.3.16    #5710      #5712      #5718 (fix)
                    │                                 ┆
                    │                                 ┆ cherry-pick -x
                    └──●  hotfix/v1.3.17  ◄┄┄┄┄┄┄┄┄┄┄┄┘
                      fix   (v1.3.16 + fix only)
```

### Step 3: Open a PR that will never be merged

Open a PR from `hotfix/v1.3.17` to `main` (say #5725), titled e.g. `fix: hotfix v1.3.17 (do not merge)`.

Its only purpose is to make CI build images and a preview environment, because `pr-open.yml` only runs for PRs that target `main`. GitHub's diff for it will look odd: it shows the fix but also seems to undo #5710 and #5712, because it compares the branch with `main`. That's expected, and it's another reason never to merge it.

The images are built from the PR's **head commit**, not from a merge with `main`, so they contain no unreleased work:

```
PR #5725 head commit (v1.3.16 + fix)
        │
        ▼  pr-open.yml → bcgov/actions/builder (checks out the head SHA)
        │
        ├──► ghcr.io/bcgov/lcfs/backend:5725    (+ :<head-sha>)
        └──► ghcr.io/bcgov/lcfs/frontend:5725   (+ :<head-sha>)
        │
        ▼
   preview environment lcfs-pr-5725 (own database and Redis)
```

### Step 4: Test in the PR preview, not on TEST

| Environment | Database schema | Hotfix image OK? |
|---|---|---|
| `pr-5725` preview | Created by the hotfix image's own migrations, so it matches PROD | ✅ Test here |
| TEST | Already has #5710's migration | ❌ Don't deploy it here |
| PROD | At the v1.3.16 level | ✅ Target |

The backend runs `alembic upgrade head` on startup (`backend/lcfs/prestart.sh`) and exits if it fails. On TEST, the older hotfix backend would find a database revision it doesn't know, and the pod would crash-loop. So **don't** run `merge.yml` with `pr=5725`; TEST keeps running `main`.

### Step 5: Publish the release from the hotfix branch

On GitHub, **Releases → Draft a new release**:
- **Tag:** `v1.3.17` (new).
- **Target:** branch `hotfix/v1.3.17`. Not the default `main`; this is the key setting.
- **Publish**, while PR #5725 is still **open**.

```
release published (tag v1.3.17 → hotfix commit)
        │
        ▼
 init: action-get-pr asks GitHub "which PR contains this commit?"
       the commit is not on main → GitHub returns OPEN PRs → #5725
        │
        ▼
 init: check images: backend:5725 ✔ frontend:5725 ✔ (digests printed)
        │
        ▼
 deploys (environment "prod": tag v*.*.* allowed → required reviewers approve)
        │
        ▼
 PROD now runs :5725 = v1.3.16 + fix
        │
        ▼
 promote: :5725 also tagged :prod
```

The PR must still be open when you publish. For a commit that isn't on `main`, GitHub only returns open PRs, so after closing the PR the lookup finds nothing. If that happens, re-run **Release** from Actions (on `main`) with input `pr=5725`.

### Step 6: Close the hotfix PR right away, without merging

PROD's deployment points at the **tag** `:5725` and pulls the image every time a pod starts. While the PR is open, any push to it rebuilds and moves `:5725`:

```
DANGER if left open:
  someone clicks "Update branch" on #5725
     → main (#5710, #5712) is merged into the hotfix branch
     → pr-open rebuilds :5725 with the unreleased work
     → the next PROD pod restart pulls the new :5725
     → unreleased feature + migration in PROD
```

Closing the PR stops any further builds, so `:5725` stays the same. Then delete the `hotfix/v1.3.17` branch; the `v1.3.17` tag keeps the code.

### The result

```
main   ─────●──────────●──────────●──────────●─────────▶  next release (v1.3.18)
          v1.3.16    #5710      #5712      #5718          includes the fix too
            │                               (fix)
            └──●  v1.3.17 (tag)  ← PROD
              fix   PR #5725 closed, branch deleted
```

### Hotfix checklist

```
 1. fix on main                 normal PR (#5718) → main → TEST
 2. branch from the PROD tag    hotfix/v1.3.17 ← v1.3.16, cherry-pick -x the fix
 3. PR → main, never merged     #5725 builds :5725 = v1.3.16 + fix
 4. test                        in the pr-5725 preview (NOT TEST)
 5. release                     tag v1.3.17 on the hotfix branch, PR still open → PROD = :5725
 6. close PR #5725              freezes :5725; delete the branch
```

### Things that make a hotfix harder

- **Migrations:** avoid them in hotfixes. If one is needed, its revision branches from PROD's head, while `main` has moved on. `main` then ends up with **two Alembic heads**, so the PR that brings the fix to `main` needs a merge revision. `pr-test`'s `alembic-heads` check will flag it.
- **Release notes:** the Release Notes workflow only works against `main`. For a hotfix, either run the script on the hotfix branch before opening the PR in step 3, or skip it; `release.yml` will just warn.
  ```bash
  # on hotfix/v1.3.17; save GitHub's generated notes for the release to notes.md first
  node scripts/build-release-notes.mjs --tag v1.3.17 --display-version 1.3.17 --native-notes notes.md --date 2026-12-15
  ```
- **Next normal release notes:** v1.3.18's notes compare against the v1.3.17 tag, which isn't in `main`'s history, so the fix may be listed again. You can edit that out in the notes PR.

## Rollback

To put an earlier release back, run **Release** from Actions (on `main`) with input `pr=<PR number of that release>`. The images are still in GHCR and nothing is rebuilt. The PR number is in the earlier release's run summary (the "Check images" step), and [Image Tagging and Deployment](Image-Tagging.md) explains the options under "How do I redeploy or roll back?".

A rollback doesn't undo database migrations. If the release you're leaving added a migration, the older backend won't recognise the database revision and will fail to start (see step 4 of the hotfix). Roll back across a migration only after downgrading the database, or fix forward instead.
