# Feiyehua’s Repo

Add **https://feiyehua.github.io/repo/** in Sileo or Zebra. This APT repository is unsigned.

## Adding a source

Add one trusted GitHub repository URL per line to [sources.txt](sources.txt). Only list repositories where a version tag on an approved commit triggers GitHub Actions to build, verify and publish the packages and SHA256SUMS.

By default, the builder selects `*.deb` and reads `SHA256SUMS`. To override either setting, use a section in [source-rules.toml](source-rules.toml) named exactly like the `owner/repo` in `sources.txt`. Set `package_glob` to a case-sensitive filename pattern and `checksum_name` to the checksum asset name. Rules alone never add a source.

[Fastfetch](https://github.com/fastfetch-cli/fastfetch/releases) has an approved exception for its release trigger. Upstream Actions builds on pushes to `master` and creates the version tag during release. Only rootless `fastfetch_*_iphoneos-arm64.deb` packages are eligible. Their checksums come from `SHA256SUMS.txt`.

On push and every 15 minutes, Actions looks for the newest stable release with eligible Debian packages in each repository. It verifies the GitHub asset digests and the upstream SHA-256 manifest before generating the APT indexes and deploying to GitHub Pages. Repositories without a package release are skipped.

For local testing, install Python 3.11+, curl, dpkg-dev and the GitHub CLI, authenticate with `gh auth login`, then run `python3 build.py`.

The site generator is adapted from [skfallin/repo](https://github.com/skfallin/repo) under the MIT license. Packages retain their respective authorship and licensing.
