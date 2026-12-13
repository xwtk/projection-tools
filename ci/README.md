# Package CI and releases

The package repositories (`enhanced.projection`, `wireless.projection`, `projection.*`) each have a short
`.github/workflows/package.yml` that calls the reusable workflows here, so a change to CI is made once.

| Workflow | Runs | Does |
|----------|------|------|
| `package-ci.yml` | Pull requests and pushes | Builds `<id>-<version>.zip` with `ci/build.sh` (test-signed), checks it, checks that the add-on packs stack on projection.carplay-aa without clashes (`addoncheck.py`), and on a pull request into `main` the version rules. Uploads the zip as a `…-TEST-SIGNED` artifact. |
| `package-auto-tag.yml` | Pushes to `main`, when the repository variable `NEMESIS_AUTO_TAG` is `true` | Tags the commit `v<package-version>` if that tag does not exist yet; the release follows. |
| `package-release.yml` | A `v<package-version>` tag (pushed by hand or by auto-tag), or Actions › Package › Run workflow with a tag | Checks the tag matches `package-version`, is on `main` and has no release yet; builds signed; publishes `<id>-<version>.zip`, a stick `NEMESIS.data` (`type=install`) and `sha256sums.txt`, with notes from `NEMESIS.data` (changelog, description, depends). |

`ci/build.sh` runs the repository's own hooks first:

- `.github/package-build.sh`: files the descriptor names that are built rather than kept in git
  (projection.carplay-aa: `files/libCarPlayConverter.so`; enhanced.projection: `app/EPP.apk`, signed with the NEMESIS key).
- `.github/package-test.sh`: the package's host tests (wireless.projection: `native/tests/ewf_fw_test.sh` under mksh).

Then `ci/pkgcheck.py check`: the descriptor as NEMESIS validates it, every file it names is there, and head-unit
scripts (`scripts/`, `svc/`, `bin/`, hooks) parse under mksh and call only commands the unit has.

## Version rules (pull requests into main)

- Any change to what the package is made of needs a new `package-version`: NEMESIS installs by version, so a unit
  that has the version keeps its old files and its old LivePatch port. Only `README*`, `LICENSE*`, `NOTICE*`,
  `ADDONS.md`, `.gitignore`, `.github/workflows/`, `.github/package-test.sh`, `.github/CODEOWNERS` and `native/tests/` may change
  without one (`.github/package-build.sh` builds shipped files, so it counts as content), and in `NEMESIS.data`
  only `name`, `short-desc`, `detailed-desc` and `changelog` (`pkgcheck.py descriptor-diff`).
- A new version must be newer than `main`'s, and its tag must not exist yet. Merging it releases it (with auto-tag on;
  otherwise tag the merge commit `v<version>`).

## Setup per package repository (admin)

- Settings › Actions › General: allow actions and reusable workflows from `xwtk/projection-tools` (allowed when the
  repository allows all actions).
- Environment `release` (Settings › Environments): required reviewers there hold each release until approved. If it
  limits deployment branches, allow tags `v*` too (a tag release runs on the tag).
- Secrets, only in `enhanced.projection` (it builds the EPP app), as **environment secrets of `release`** so only an
  approved release can read them: `NEMESIS_KEYSTORE_B64` (`base64 < manager/nemesis.keystore`, the key the EPP app and
  the Manager are signed with), and `NEMESIS_KEY_ALIAS` / `NEMESIS_KEY_PASS` if they are not `nemesis`. Without the
  key the release stops; it never ships a test-signed app.
- Variables: `NEMESIS_AUTO_TAG=true` to tag and release on merge; `NEMESIS_RELEASE_DRAFT=true` for draft releases.
- `.github/CODEOWNERS` (`* @xwtk`) and a protected `main` (Settings › Branches): a pull request with one approving
  code-owner review, stale approvals dismissed, last push approved; required check `ci / Build and check`;
  no force pushes or deletions.

If a release was refused at the `release` environment or failed after the tag was made, auto-tag does not try again:
fix it, then Actions › Package › Run workflow from `main` with the tag (or from the tag itself).

## Rolling this out

1. Merge projection-tools' `release/ci-cd` into `main`.
2. In each package's `release/ci-cd`, switch `package.yml` to `ci/package.yml` from here (`@main`, no `tools_ref`)
   before merging it into `main`: a tag release runs the `package.yml` of the tagged commit, so no commit on `main`
   may point at `release/ci-cd`.
3. Then set `NEMESIS_AUTO_TAG` where wanted.
4. New packages: copy `ci/package.yml` to `.github/workflows/package.yml`.

Not covered (needs the stock apps, which are not published): rebuilding the LivePatch packs (`build.py`, the porter),
`srccheck.py`, and porting on a real build.
