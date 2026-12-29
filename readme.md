# mochiOS Libraries Build Environment
This repository maintains the build infrastructure and library definitions
for third-party libraries targeting mochiOS.

It provides a centralized environment for tracking upstream releases,
resolving dependencies, cross-compiling libraries, verifying build results,
and distributing packages for mochiOS.



Repository structure
-----------------------------------------
  libraries.toml     Library definitions and dependencies
  recipes/           Library-specific build configurations
  tools/             Build and release management scripts
  tooling/           Shared build and verification utilities
  tests/             Infrastructure tests
  sdk.lock.toml      mochiOS SDK configuration
  sources.lock.json  Upstream source revision lockfile



Library revisions and SDK updates
-----------------------------------------
Each release tag fixes the upstream source, recipe, patches, probe and dependency
revisions for one target and ABI. The manifest records the SDK and builder that
produced the archived bytes. Changing sdk.lock.toml schedules a consumer link
check for each reused release built with another SDK. CI restores the verified
published archives and links each recipe's probe against its dependency prefix.
A failed probe identifies the library to investigate. Bump its revision to ship
a rebuilt binary, including when a compiler fix should reach an existing release.
The revision-specific package manifests published at ad9dd9e3 and 539d994b predate this
policy. tooling/legacy-releases.json preserves their original input IDs for
matching recipes and dependencies.

The standard plan includes wpewebkit (WPE engine) and webkit (mochiOS adapter
and helpers). Both are eligible for development prereleases through the
library-release approval gate. Before approving a new WebKit build, verify
the signed helpers, font delegation and local page rendering on mochiOS as
described in the [WebKit guide](engines/webkit/readme.md). System image staging consumes the
verified dependency prefix through tools/package_webkit.py.


Contributing
-----------------------------------------
Contributions are welcome!

You can contribute by proposing new libraries, adding library ports,
improving existing build recipes, or fixing issues in the build infrastructure.

To request support for a new library, open an issue at:
  https://github.com/mochiOS/libs/issues

For contribution guidelines, see 'contributing' file.



Licenses
-----------------------------------------
Libraries distributed through this repository retain their respective upstream
licenses. License notices are included in the corresponding library packages.
