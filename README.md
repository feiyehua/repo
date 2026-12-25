# Feiyehua’s Repo

Add **https://feiyehua.github.io/repo/** in Sileo or Zebra. This APT repository is unsigned.

## Adding a source

Add one trusted GitHub repository URL per line to [sources.txt](sources.txt). Only list repositories where a version tag on an approved commit triggers GitHub Actions to build, verify and publish the packages and SHA256SUMS.

On push and every 15 minutes, Actions looks for the newest stable release with Debian packages in each repository. It verifies the release asset digests and SHA256SUMS before generating the APT indexes and deploying to GitHub Pages. Repositories without a package release are skipped.

For local testing, install curl, dpkg-dev and the GitHub CLI, authenticate with `gh auth login`, then run `python3 build.py`.

The site generator is adapted from [skfallin/repo](https://github.com/skfallin/repo) under the MIT license. Packages retain their respective authorship and licensing.
