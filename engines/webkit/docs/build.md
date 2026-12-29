# Build, diagnostics and contract checks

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
