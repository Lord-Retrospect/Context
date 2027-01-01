# Context 1.2.3.4 Windows desktop package

This folder contains the Tauri 2 desktop shell. The existing Python application server remains the application backend; the WebView2 window loads the existing local web UI from the packaged resources.

## Build outline

1. Run `python scripts/prepare_desktop.py` from this folder to stage the existing application files and convert the approved Context logo to Windows icon formats without changing the artwork.
2. Build `context-server.exe` from `../server.py` with PyInstaller and place it at `src-tauri/binaries/context-server-x86_64-pc-windows-msvc.exe`.
3. Install the stable Rust toolchain and Tauri CLI 2.
4. Run `cargo tauri build --bundles nsis` from this folder.

The Windows GitHub Actions workflow performs these steps and retains the executable, NSIS installer, SHA-256 checksum and validation evidence.

## Runtime lifecycle

- A single-instance guard prevents duplicate desktop windows.
- The desktop process prefers a stable per-user loopback port (saved in application data) so its WebView2 origin and local storage remain stable across restarts. If that port is already serving Context 1.2.3.4, the desktop app attaches without claiming ownership. On first launch, it selects and persists an available port. If a different process later occupies the saved port, startup fails with a diagnostic instead of silently changing the WebView2 origin and hiding existing profile data. It starts a Python sidecar only when needed.
- The sidecar receives an explicit read-only application resource path and a writable per-user application-data path.
- A random shutdown token authorises the desktop shell to request graceful shutdown from its own server process.
- The sidecar process handle is retained; if graceful shutdown does not complete, only that owned child process is terminated.
- Startup failures and server output are written beneath the user's Context application-data directory. Unexpected server termination is surfaced in the app window.
- WebView2 data is stored in the Context per-user local application-data directory and persists across desktop app updates. The browser-launched version and the desktop app use separate browser profiles; use Data → Export / import settings and cache to transfer JSON-compatible settings and cache records. Binary cache payloads are not exported.

The Windows workflow also builds a portable browser ZIP containing `START.bat`, a bundled console-enabled server executable, and the application resources. It does not require a separately installed Python runtime. The console remains visible for diagnostics; the browser opens after the local health endpoint responds, and closing the console stops the portable server. This desktop shell does not change the application UI or replace its data sources.


**Version identity note:** The application release identity is exactly `1.2.3.4` in `VERSION.txt`, the browser UI, local health endpoint, launcher and distributable archive. Tauri/Cargo package metadata retains the valid SemVer base `1.2.3`; Cargo rejects a four-component numeric version such as `1.2.3.4`. Do not use the Cargo package version as the application’s visible version label.
