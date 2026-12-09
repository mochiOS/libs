# Independent mochiOS WebKit engine

`mochiOS/libs` owns WebKit source pinning, platform integration, C ABI, dependency
selection and Actions builds. Terra owns its browser UI and engine adapter.
ViewKit owns native UI composition/input/focus/IME/accessibility. AppCore keeps
its generic application/Capability APIs. The OS build system never downloads or
builds WebKit. A dependency of Terra is not part of Terra's source build.

## Current implemented boundary

- The reviewed WPE source, bootstrap profile, archive checks and build driver
  have moved from Terra to `engines/webkit` and `tools/webkit.py`.
- `include/mochios/webkit.h` defines the **proposed**, not yet released, major-1
  C ABI. `src/abi.c` implements version/size negotiation and rejects unavailable
  or malformed backends. No WPE/C++ object layout crosses the ABI.
- C and C++ contract tests exercise negotiation, missing operations, buffer
  overflow checks, invalid display scale and RGBA frame lifetime contracts.
  Test backends are linked only into test executables, never a distributed
  `libwebkit.so`.
- A production configure requires an actual mochiOS SDK, real WPE and reviewed
  backend sources. None are replaced with dummy successful implementations.
  In particular, an empty backend list cannot produce a shared engine library.
- The ordinary library workflow builds WPE and the mochiOS adapter together.
  Both use the reviewed development prerelease path on the published x86_64 SDK.

The initial native backend is implemented in `src/wpe_backend.cpp`. It creates
real headless WPE views, drives their owning GLib context without waiting, and
copies completed WebKitImage snapshots from premultiplied BGRA to immutable RGBA
frame leases. Context shutdown refuses live views, leases and pending snapshots.
WebKit owns one UI RunLoop per process, so a second session is explicitly refused.
Navigation, Back/Forward, Reload/Stop, zoom, pointer/scroll, basic keys and committed
UTF-8 text are connected. Full IME composition and page accessibility are not yet
implemented or advertised. The initial frame bridge uses logical pixel sizes
(scale 1); high-DPI native scale forwarding remains a follow-up.

`MWK_COMMAND_LOAD_HTML` accepts trusted host HTML under an opaque about:blank
origin. It grants no filesystem access. Terra supplies its local engine-check
page; the engine contains no Terra-specific UI or document.

The registered `webkit` recipe builds this adapter against the independently
built `wpewebkit` prefix. The x86_64 mochiOS probe using
[staging build 48040015015](https://github.com/mochiOS/libs/actions/runs/48040015015)
and the shared.11 verification SDK started both signed helpers and rendered
the title and body of `terra:///engine-check` in an 800 × 600 frame. The probe
then deliberately terminated the Web process to check exit notification.
The shared.12 SDK has the same compiler and runtime payload as this x86_64
verification SDK. Each release still needs its own native check.

On mochiOS, Epoxy declares Mesa EGL as an ordinary startup-linked dependency.
Mesa's initial-exec TLS is therefore installed with the authenticated initial
ELF graph. EGL and GLES entry points are resolved through that real provider;
no late TLS support or authentication bypass is implied by this port.

JavaScriptCore's stack-bound prerequisite is available in the reviewed,
unpublished shared.5 SDK candidate. `pthread_getattr_np` uses the kernel's
self-only initial-stack query and the runtime's actual worker-stack/guard
metadata. `tooling/pthread-stack-verification.json` records a native initial and
guarded-worker test using the matching SDK and kernel. This verifies that API,
not JavaScriptCore or WebKit execution.

## Initial upstream port profile

The first upstream WPE verification targets HTML/CSS and interpreted JavaScript
with headless WPEPlatform and the real Mesa software EGL provider. JIT,
WebAssembly, media pipelines and WebGL are disabled in this development profile.
This is not the final Terra feature policy. In particular, upstream ANGLE's WPE
build assumes Linux process/library discovery and driver integration; those
native integrations must be ported and tested before enabling WebGL. It must not
be advertised as working merely because the software EGL prerequisite passed.

The native process memory sampler uses the caller-only
`mochios_process_memory_read` C SDK contract. It reads current resident bytes from
the kernel, not the historical `getrusage().ru_maxrss` peak. No Linux procfs or
RealtimeKit service is assumed. An unavailable kernel/SDK contract fails the
port rather than reporting a fabricated zero memory footprint. The matching
shared.6 SDK is an unpublished development candidate, not an automatic release.

The initial port does not provide a per-page `mincore` residency query. JSC uses
its existing unsupported-platform fallback for the optional paged-out-heap GC
bailout heuristic; it does not fabricate page residency from process totals.
Normal heap marking, sweeping and the real process memory sampler remain in use.

Native bytecode caching is disabled until a stable loaded-image build identity is
available. JSC compiles the existing non-ELF build-version fallback instead of
including GNU `link.h` or calling unavailable `dladdr` / `dl_iterate_phdr`.
This does not substitute the timestamp fallback for an authenticated build ID;
the initial port neither persists nor reuses bytecode under that fallback key.

The shared.6 SDK does not export descriptor-owned `flock` locking. Native WPE
rejects a requested file lock with `ENOTSUP` before opening the path, including
before any create/truncate side effect. Adopting a descriptor with a required
lock also closes and invalidates it on refusal, preserving the lock error.
Ordinary opens without lock requests are unchanged. Required locking is never
silently disabled or mapped to process-owned `fcntl` locks with different close
semantics. Lock-dependent persistence is unsupported until a real native locking
contract is implemented and tested; this remains a development port.

## Runtime package and ABI ownership

The runtime package must update together: `libwebkit.so.1`, its upstream WPE and
JavaScriptCore DSOs, WebContent/network helpers, resources and license notices.
Keep upstream SONAMEs intact. `libwebkit.so` is only the development linker name;
ABI-incompatible changes require a new major and SONAME. Each executable and DSO
needs its normal package binary declaration and authenticated dependency graph.
Helper capabilities are explicit and must be reviewed; there are no default broad
grants or new privileged WebKit service. The engine uses existing native Process,
IPC, delegated filesystem/network scopes and package verification mechanisms.

The small C entry point returns an append-only function table. Contexts and views
belong to their UI thread and application session. Commands copy their arguments
and queue work. Navigation IDs survive redirects, cancellation and late events.
Wakeups schedule bounded nonblocking dispatch on the owning thread. Command
acceptance is not load completion. A missing engine/frame remains unavailable.
Unsupported features return explicit errors.

Frame acquisition leases immutable completed premultiplied RGBA pixels. Release
is explicit. Resize, engine dispatch and I/O do not happen during ViewKit paint.
The eventual ViewKit WebView adapter must translate normal ViewKit pointer/key,
focus and IME events to the C ABI and preserve standard accessibility/clipboard
contracts. This adapter cannot be responsibly connected until native runtime tests establish that the WPE platform
backend renders and processes those events; no placeholder component
is advertised as a working WebView. Browser-specific tabs/history/download UI
remain outside ViewKit and AppCore.

## Build and diagnostics

From the libs repository:

```sh
python3 tools/webkit.py fetch --network
python3 tools/webkit.py prepare
python3 tools/webkit.py doctor --target mochios \
  --deps-prefix /path/to/target-prefix --toolchain /path/to/sdk/share/cmake/mochios.cmake
# Once preflight and the native port succeed, use configure, build and install
# with identical target, SDK, prefix and working-directory options.
python3 tools/webkit_ci.py plan
# Readiness only; the retired parallel build entry point refuses execution.
```

WebKit uses the existing `libraries.toml` / `sources.lock.json` / `recipes/`
pipeline and `.github/workflows/libraries.yml`. Both recipes build with the
pinned SDK. An explicitly requested development SDK build uses its own cache.

The direct `webkit.py` commands are source/configuration diagnostics, not proof
of a completed port. The native backend and helper declarations still gate a
real engine build. `webkit_ci.py plan` reports readiness; `webkit_ci.py build`
rejects the retired parallel path.

The ordinary builder isolates source, SDK and verified dependencies from the OS
checkout, Git directory and credentials. Target code is not executed on Linux.
A WebKit runtime package must retain upstream DSOs, helpers, resources and
notices, and must pass native process/rendering tests before it can be described
as a working engine. The `library-release` reviewer approves publication separately.

## Local contract checks

```sh
cmake -S engines/webkit -B out/webkit-abi -DBUILD_TESTING=ON
cmake --build out/webkit-abi
ctest --test-dir out/webkit-abi --output-on-failure
python3 -m unittest discover -s tests -p 'test_webkit*.py' -v
```

A contract build is not a WebKit build. Public `mwk_get_api` works only when a real
backend supplies its hidden `mwk_backend_query` factory. Without that factory a
production link cannot succeed. The C ABI intentionally remains provisional
until the native rendering/input/process implementation is tested.

## Host-owned signed helper connection

`MWK_FEATURE_HOST_PROCESSES` (bit 8) extends context options after their original
32-byte prefix with process userdata and launch/terminate callbacks. The API
table and ABI major remain unchanged. Terra rejects engines without this feature.
The worker maps Web and Network requests to two publisher-pinned AppCore
executable dependencies. WebKit receives no filesystem executable paths. The
borrowed IPC socket is duplicated and delegated as child FD 3; argv carries the
logical WebKit identifier followed by that FD. The host retains owned Child
handles, reaps exits and prevents stale PIDs from targeting reused processes.
Launch may wait for exec on the engine worker; it never blocks ViewKit paint.
Shutdown refuses new launches before stopping and reaping existing children.

The native WPE ProcessLauncher requires the existing WPEProcessManager hook.
Missing managers and rejected launches do not fall back to pathname spawn or
`kill(pid)`. The Android path retains its upstream behavior. The mochiOS path
reports launch failure without aborting the browser process.

After a successful ordinary libs Actions build, assemble its verified target
prefix using the normal file-inventory/digest checks, then stage a System image
component. This does not sign an image, install into a running OS, or publish:

```sh
python3 tools/package_webkit.py --prefix /path/to/verified-prefix \
  --output /path/to/mochiOS/out/system-libraries/webkit --version 2.54.2
```

The public entry library installs as `/system/libraries/libwebkit.so.1`.
Private DSOs preserve upstream SONAMEs under `/system/libraries/webkit/`;
exported helpers live in its `helpers/` directory and notices in
`/system/share/licenses/org.mochios.webkit/`. The component declares built-in
provenance for the normal System build pipeline. That declaration alone is not
a signature: the OS builder pins the complete source manifest hash, verifies
every payload, creates existing built-in records, then seals/signs the System
image. Its read-only filesystem remains unchanged. Ordinary package.service
installation is deliberately not extended to permit writes into `/system`.

The OS build consumes the generic `build/system-libraries.toml` component
catalog. It neither compiles WebKit nor knows Terra's implementation. Missing,
changed, or conflicting inputs fail the image build. WebKit updates with the OS;
AppStore installs Terra against the existing built-in System identity.
The initial application loader derives library search directories from the
verified manifest; Terra supplies the same System directories to its helpers.

The package generator checks the complete DT_NEEDED closure and retains license
notices. The development check covers local HTML and measured fonts. Production
packaging still requires a broader audit of locale resources and trust data.
It does not establish external navigation, HTTPS or input coverage.

Before approving a WebKit prerelease, verify the run's frozen plan and the
inventories in `verified-libraries`. Assemble its dependency prefix and stage
the System component with the reviewed fonts and notices. Check that only the
Web helper receives the measured font export. Link Terra's engine probe against
that prefix and boot the signed image on mochiOS. Record the run ID and image
digest, confirm that both helpers start, and inspect the captured frame for
readable page text after navigation finishes. A blank frame fails this check.

### Native cryptographic randomness

The mochiOS RandomDevice port uses the existing `getentropy` API, backed by the
native CSPRNG and the caller's `system.random.read` capability. It does not open
a filesystem random device. Requests are split into at most 256-byte chunks;
only EINTR is retried. Permission errors and other failures remain fatal, with
no weaker fallback. Constructor/destructor symbols and the class layout remain
unchanged.

The port regression test applies the actual upstream patch and exercises empty
and large spans, chunk bounds, interruptions, permission errors and failure after
a partial fill. These are control-flow checks, not a test of cryptographic
quality. Full engine/native helper/frame verification still gates availability.


Native font resources are a separate, measured data export (`runtime-fonts-v1`).
The small `webkit` adapter build installs a native `WPEWebProcess` entry which
creates its own read-only Bundle directory before calling WPE's exported
`WebKit::WebProcessMain`. The upstream WPE engine remains an unchanged dependency.
The network helper receives no font resource selection. Directory owners remain
alive throughout WebProcessMain and close on normal return; failure to acquire
or configure the view fails startup with status 125.

When assembling the System component, provide reviewed copies of the six current
OS fonts with `--fonts`, and original `Inter.txt`, `IBMPlexSansJP.txt` and
`UDEVGothic.txt` notices with `--font-licenses` to `tools/package_webkit.py`.
These are explicit packaging inputs, not an OS workspace mounted in Actions.
The assembler validates regular SFNT/OpenType inputs, binds every file digest,
retains the notices and selects the export only for the Web helper. Fontconfig
uses a relative `fonts` directory within the captured view; physical System
font paths and another process's view path are not runtime authority.
The local rendering check exercises this path with the packaged fonts.
