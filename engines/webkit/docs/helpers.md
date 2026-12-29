# Signed helpers and platform services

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
