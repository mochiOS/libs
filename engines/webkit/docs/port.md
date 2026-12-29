# Port status and runtime ABI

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
