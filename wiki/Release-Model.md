# Trunk-based development

## 1. The core idea

```
                           Developer 2
                         o---------------o
                        /                 \
TRUNK   o----o----o----o----o----o----o----o----o----> Production release
              \            /
               o----------o
               Developer 1

  o = commit    branches above/below the trunk = short-lived feature branches
```

- Everyone works on **one main branch** (the trunk, often `main`), which is the single source of truth.
- Changes are **small and merged often**, at least once a day per developer.
- The trunk must **always be releasable**.

There are two common styles:
- **Commit straight to the trunk.** Common for small, experienced teams, often combined with pair programming.
- **Short-lived feature branches plus pull requests.** More common for larger teams, and it's what the diagram shows.

## 2. Day-to-day workflow
1. Pull the latest trunk.
2. Create a short-lived branch, like `feature/login-button`.
3. Make a small change, with tests.
4. Open a pull request. CI runs the build and tests, and a teammate reviews it.
5. Merge to the trunk, then delete the branch.
6. The trunk build deploys automatically through QA, pre-prod and production.

## 3. Rules of thumb
- **Branch lifetime:** hours, at most 1–2 days. The longer a branch lives, the worse the merge.
- **Merge daily:** if a task takes a week, split it into smaller pieces that can be merged safely.
- **Keep CI fast:** aim for feedback in roughly 10 minutes, so people don't skip it or stack up changes.
- **A broken trunk is the top priority:** fix it within minutes or **revert** the commit. Never pile new work on a red build.
- **Pull often:** rebase or pull from the trunk regularly to stay close to everyone else's work.

## 4. Handling unfinished or large work
- **Feature flags:** merge unfinished code but keep it turned off for users. This separates *deploy* (the code is in production) from *release* (users can see it). Flags also allow gradual rollouts, A/B tests and an instant "off switch."
- **Branch by abstraction:** for big rewrites (like replacing a database layer), add an abstraction layer, build the new version behind it step by step, switch over, then delete the old code. All of it happens on the trunk, without a long-lived branch.
- **Clean up flags:** once a feature is fully released, remove the flag and the old code path. Old flags pile up as technical debt.

## 5. Releasing

```
Release straight from the trunk. 
TRUNK   o----o----o----o----o----o----o---->
                  |              |
                v1.3           v1.4      (tags = what was deployed on Prod)

```
- There is no general Dev build. Dev is pure PR build environment  
- Every PR is built and deployed on Dev environment. 
- Every commit on trunk is deployed on Test.
- Production releases are from the tags created on trunk.


## 6. Production hotfixes
1. **Stop the damage first:** turn off the feature flag, or roll back to the last good build or tag.
2. **Fix on the trunk first:** create a short branch, add a test that reproduces the bug, fix it, review it, merge it.
3. **Ship it:**
   - Releasing from the trunk: deploy the new trunk build ("fix forward").
   - Using a release branch, or the trunk has moved on: `git cherry-pick -x <commit>` onto the release branch (or a branch made from the production tag), test it, deploy it, and tag it (like `v1.4.1`).
4. **Follow up:** delete temporary branches, and review why tests missed the bug.

**Hotfix tips:** keep the fix as small as possible. Don't skip CI or review. The only time you fix on the release branch alone is when the bug no longer exists on the trunk, and you should say so in the pull request.

See [Hotfix process](#hotfix-process) below for the detailed steps, and [Releases and Hotfixes](Releases-and-Hotfixes.md) for how to do it with the LCFS quickstart workflows.

## 7. Trunk-based development vs Gitflow

| | Trunk-based | Gitflow |
|---|---|---|
| Main branches | One (the trunk) | `main` + `develop` |
| Feature branches | Hours to 1–2 days | Often weeks |
| Release branches | Optional, short-lived | Standard |
| Merge conflicts | Small and frequent | Large and painful |
| Unfinished work | Hidden by feature flags | Kept on separate branches |
| Best for | CI/CD, frequent releases | Scheduled releases, several supported versions |

## 8. What makes it work
- **Test automation** at several levels (unit, integration, end-to-end) and a reliable CI pipeline.
- **Code reviews** that happen fast, plus **pair programming** for real-time review.
- **A "test early" mindset:** write tests with the code, not afterwards.
- **Monitoring and quick rollback** in production, so problems are caught and undone quickly.

## 9. Benefits
- Fewer and smaller merge conflicts, and less "code drift" between branches.
- Faster feedback and quicker, safer releases.
- A simpler branching model that's easier for new team members to learn.
- Everyone always works on the latest code.

## 10. Challenges
- It requires discipline: small commits, always keeping the trunk green.
- It depends heavily on good automated tests. Weak tests mean bugs reach the trunk fast.
- Feature flags add complexity and need regular cleanup.
- It needs a culture change for teams used to long-lived branches.

# Production Defects

## Hotfix process

The main rule is **fix on the trunk first, then bring the fix to production.** Don't fix it only on a branch and hope someone remembers to merge it back. That's how a bug comes back in the next release.

**1. Stop the damage first.** Before writing a fix, see if you can quickly limit the impact:
- If the bug is in a feature behind a flag, **turn the flag off.** This is often the fastest fix in trunk-based development.
- Or **roll back** to the previous good build or tag.

That buys you time to fix it properly instead of rushing.

**2. Write the fix on the trunk.**
- Create a short-lived branch from the trunk (like `fix/payment-null-check`).
- Add a **test that reproduces the bug** first, then the fix.
- Open a pull request, get a quick review, let CI run, and merge to the trunk.

**3. Get the fix to production.** How depends on how you release:

*If you release straight from the trunk:* deploy the new trunk build through your normal pipeline (QA → pre-prod → prod). This is called "fixing forward." One catch: the trunk may now include other changes that weren't in production yet. That's usually fine if they're behind feature flags. If it isn't fine, use the next approach instead.

*If you use release branches, or the trunk has moved on too much:*
- Cherry-pick the fix commit from the trunk onto the release branch (`release/1.4`). If production was deployed from a tag and there's no branch, create one from that tag.
- Build, test, and deploy from that branch.
- Tag the new version (like `v1.4.1`).

**4. Clean up.** Delete the fix branch and any temporary release branch once the patch is live. Then do a short review of why the bug got past your tests, and improve them.

**Things to avoid:**
- Fixing directly on the release branch and merging it back into the trunk later. This gets the order backwards, and the trunk can miss the fix.
- Skipping CI or code review because it's urgent. Keep them, just make them fast.
- Making the fix bigger than it needs to be. A hotfix should change as little as possible. Do any refactoring in a separate change afterwards.

The exception: sometimes the code on the trunk has changed so much that the fix doesn't apply there, or the bug no longer exists on the trunk. Then it's fine to fix only on the release branch. Just say in the pull request why the trunk doesn't need it.

## How to do the Cherry-picking

Cherry-picking **copies one commit's changes onto another branch.** It takes only that commit, not the rest of the history around it.

**How it works**

Every commit is a change: these lines were removed, these were added. When you cherry-pick a commit, Git:
1. Works out what that commit changed compared to the commit before it.
2. Applies those same changes to the branch you're on.
3. Makes a **new commit** with the same message and changes, but a **different commit ID** (hash), because it sits on different history.

The original commit stays on the trunk, so you end up with two commits that make the same change on two branches.

```
Before:
trunk:     A---B---C---F(fix)---D
                \
release/1.4:     R1

After cherry-picking F onto release/1.4:
trunk:     A---B---C---F---D
                \
release/1.4:     R1---F'   (same change as F, new hash)
```

C and D are new work on the trunk that's not ready for production. Cherry-picking carries over F only, and C and D stay off the release branch. That's why it suits hotfixes.

**The commands**

```bash
# 1. Find the fix commit's hash on the trunk
git checkout main
git log --oneline          # e.g. a1b2c3d Fix null check in payment

# 2. Switch to the release branch
git checkout release/1.4
git pull

# 3. Copy the fix over
git cherry-pick -x a1b2c3d

# 4. Push, then let CI build and deploy
git push
```

The `-x` flag adds a line like `(cherry picked from commit a1b2c3d)` to the commit message. It's good practice because it shows where the fix came from.

**If there's a conflict**

If the release branch's code differs too much where the fix applies, Git stops and marks the conflicting files, just like a merge conflict:

```bash
# fix the conflicts in your editor, then:
git add <files>
git cherry-pick --continue

# or give up and go back to how it was:
git cherry-pick --abort
```

**Tips**
- **Keep hotfix commits small and self-contained.** A single, focused commit cherry-picks cleanly. A commit that also refactors code or depends on earlier trunk commits will likely conflict, or fail to work without those commits.
- **If the fix took several commits,** cherry-pick them all in order: `git cherry-pick a1b2c3d e4f5g6h`. Or squash them into one commit when merging to the trunk.
- **Run the tests on the release branch** after cherry-picking. A clean apply doesn't guarantee the code works there.
- **On GitHub or GitLab**, cherry-picking is often done through a pull request into the release branch, so it still gets reviewed and goes through CI.