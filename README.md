# Feiyehua’s Repo

iOS jailbreak packages for rootful and rootless devices

Add **https://feiyehua.github.io/repo/** in Sileo or Zebra. This repository is unsigned.

## BoringSSLCertFix 1.2

[Source](https://github.com/feiyehua/BoringSSLCertFix/tree/v1.2) · Author and maintainer — iCraze

- Rootful (iphoneos-arm) supports arm64 from iOS 12 and arm64e from iOS 14.
- Rootless (iphoneos-arm64) requires iOS 14 or later.

These builds have not been tested on physical devices. The arm64e slices use the modern ABI.

## iGhostVT 1.7.0-462

[Source at 7e8ba39](https://github.com/feiyehua/iGhostVT/tree/7e8ba39c43450fcc94072fb344c08be1b50b9270) · OwnGoal Studio

This build includes the changes from `feiyehua/tmux-control-mode`. Choose Rootless (`iphoneos-arm64`) or RootHide (`iphoneos-arm64e`) on iOS 15 or later. Both use the original package ID and version. Check the selected repository if you also use the upstream source. Newer upstream builds may replace this build.

## Sidecar Touch Backport

[Source](https://github.com/feiyehua/sidecar-touch-backport) · joshrad.dev

Enables touch input in Sidecar with macOS 27 on older iPads. This repository distributes the Rootless build (`iphoneos-arm64`). Upstream reports testing on an M1 iPad Air running iPadOS 16.1.1 and a seventh-generation iPad running iPadOS 18.

## Publishing

Push a matching version tag on the approved source commit to build, verify and publish the package and SHA256SUMS through GitHub Actions. Before or after tagging, record its repository, tag, approved commit and expected package identity in `approved-releases.txt`. A push to main checks for the approved releases. If any are pending, the existing site stays live. Actions checks every 15 minutes until the approved revision is deployed. The build verifies the tag, release digests, checksums and Debian metadata before regenerating the indexes.

Existing pins in `releases.sha256` are retained for older packages. Never add binaries or checksums by hand. For local testing, install curl, dpkg-dev and the GitHub CLI, authenticate with `gh auth login`, then run `python3 build.py`.

The site generator is adapted from [skfallin/repo](https://github.com/skfallin/repo) under the MIT license. Packages retain their respective authorship and licensing.
