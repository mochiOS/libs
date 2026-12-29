# Independent mochiOS WebKit engine

`mochiOS/libs` owns WebKit source pinning, platform integration, C ABI, dependency
selection and Actions builds. Terra owns its browser UI and engine adapter.
ViewKit owns native UI composition/input/focus/IME/accessibility. AppCore keeps
its generic application/Capability APIs. The OS build system never downloads or
builds WebKit. A dependency of Terra is not part of Terra's source build.

- [Port status and runtime ABI](docs/port.md)
- [Build, diagnostics and contract checks](docs/build.md)
- [Signed helpers and platform services](docs/helpers.md)
