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

## Publishing

For GitHub Releases, add the SHA256 and direct asset URL to `releases.sha256`, one package per line. Push to main to publish the pinned assets. Keep .deb binaries in the source projects’ Releases. GitHub Actions builds the indexes and publishes the site. To build locally, install curl and dpkg-dev and run `python3 build.py`.

The site generator is adapted from [skfallin/repo](https://github.com/skfallin/repo) under the MIT license. Packages retain their respective authorship and licensing.
