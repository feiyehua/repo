# Package publishing policy

- Use the automated release pipeline for every public package. A version tag on an approved source commit must trigger GitHub Actions to build, verify, and publish the packages and their SHA-256 checksums to GitHub Releases.
- The APT repository must automatically ingest the approved release, verify its checksums, regenerate its indexes, and deploy through GitHub Pages.
- Local builds are for testing only. Never publish locally built binaries, manually create a release, upload assets by hand, manually add packages or checksum entries to the APT repository, or commit package binaries to Git.
- If authentication, permissions, signing, CI, or automation fails or is missing, stop publication and report the blocker. Never substitute a manual release or listing. Obtain explicit user approval before any exception.
- Keep private source code and credentials out of public repositories, build logs, artifacts, and release assets.
