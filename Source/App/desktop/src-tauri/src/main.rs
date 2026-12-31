#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::{
    fs::{self, OpenOptions},
    io::{Read, Write},
    net::{TcpListener, TcpStream},
    path::PathBuf,
    sync::{
        atomic::{AtomicBool, Ordering},
        Arc, Mutex,
    },
    thread,
    time::{Duration, Instant},
};

#[cfg(windows)]
use std::process::Command as ProcessCommand;

use tauri::{Emitter, Manager, WebviewUrl, WebviewWindowBuilder, WindowEvent};
use tauri_plugin_shell::{
    process::{CommandChild, CommandEvent},
    ShellExt,
};
use uuid::Uuid;

fn write_log(data_dir: &PathBuf, message: &str) {
    let directory = data_dir.join("logs");
    let _ = fs::create_dir_all(&directory);
    if let Ok(mut file) = OpenOptions::new()
        .create(true)
        .append(true)
        .open(directory.join("desktop.log"))
    {
        let _ = writeln!(file, "{}", message);
    }
}

fn append_server_log(path: &PathBuf, bytes: &[u8]) {
    if let Ok(mut file) = OpenOptions::new().create(true).append(true).open(path) {
        let _ = file.write_all(bytes);
        let _ = file.flush();
    }
}

fn port_is_available(port: u16) -> bool {
    TcpListener::bind(("127.0.0.1", port)).is_ok()
}

fn available_loopback_port() -> std::io::Result<u16> {
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    let port = listener.local_addr()?.port();
    drop(listener);
    Ok(port)
}

fn choose_loopback_port(data_dir: &PathBuf) -> std::io::Result<(u16, bool)> {
    let saved = fs::read_to_string(data_dir.join("port.txt"))
        .ok()
        .and_then(|value| value.trim().parse::<u16>().ok())
        .filter(|port| (1024..=65535).contains(port));
    if let Some(port) = saved {
        if health_check(port) {
            return Ok((port, true));
        }
        if port_is_available(port) {
            return Ok((port, false));
        }
        return Err(std::io::Error::new(
            std::io::ErrorKind::AddrInUse,
            format!(
                "The saved Context port {} is occupied by another service. Context will not switch ports automatically because that could hide this WebView2 profile's existing local data. Close the conflicting service and restart Context.",
                port
            ),
        ));
    }
    let candidates: Vec<u16> = (8787..=8799).collect();
    for port in candidates {
        if health_check(port) {
            let _ = fs::write(data_dir.join("port.txt"), port.to_string());
            return Ok((port, true));
        }
        if port_is_available(port) {
            let _ = fs::write(data_dir.join("port.txt"), port.to_string());
            return Ok((port, false));
        }
    }
    let port = available_loopback_port()?;
    let _ = fs::write(data_dir.join("port.txt"), port.to_string());
    Ok((port, false))
}

fn health_check(port: u16) -> bool {
    let address = format!("127.0.0.1:{}", port);
    let Ok(mut stream) = TcpStream::connect_timeout(
        &address.parse().unwrap(),
        Duration::from_millis(400),
    ) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(Duration::from_secs(2)));
    let request = format!(
        "GET /api/health HTTP/1.1\r\nHost: 127.0.0.1:{}\r\nConnection: close\r\n\r\n",
        port
    );
    if stream.write_all(request.as_bytes()).is_err() {
        return false;
    }
    let mut response = String::new();
    if stream.read_to_string(&mut response).is_err() {
        return false;
    }
    response.contains("\"app\": \"Context\"")
        && response.contains("\"version\": \"1.2.3.1\"")
        || response.contains("\"app\":\"Context\"")
            && response.contains("\"version\":\"1.2.3.1\"")
}

fn wait_for_health(port: u16, timeout: Duration) -> bool {
    let deadline = Instant::now() + timeout;
    while Instant::now() < deadline {
        if health_check(port) {
            return true;
        }
        thread::sleep(Duration::from_millis(250));
    }
    false
}

fn request_graceful_shutdown(port: u16, token: &str) -> bool {
    let address = format!("127.0.0.1:{}", port);
    let Ok(mut stream) = TcpStream::connect_timeout(
        &address.parse().unwrap(),
        Duration::from_secs(2),
    ) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(Duration::from_secs(2)));
    let request = format!(
        "POST /api/shutdown HTTP/1.1\r\nHost: 127.0.0.1:{}\r\nX-Context-Shutdown-Token: {}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n",
        port, token
    );
    if stream.write_all(request.as_bytes()).is_err() {
        return false;
    }
    let mut response = String::new();
    let _ = stream.read_to_string(&mut response);
    response.contains("200") && response.contains("\"shutdown\"")
}

fn wait_for_port_close(port: u16, timeout: Duration) -> bool {
    let deadline = Instant::now() + timeout;
    while Instant::now() < deadline {
        if TcpStream::connect(("127.0.0.1", port)).is_err() {
            return true;
        }
        thread::sleep(Duration::from_millis(150));
    }
    false
}

fn terminate_owned_sidecar(child: CommandChild, port: u16, data_dir: &PathBuf) {
    let pid = child.pid();
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        let result = ProcessCommand::new("taskkill")
            .args(["/PID", &pid.to_string(), "/T", "/F"])
            .creation_flags(0x08000000)
            .output();
        match result {
            Ok(output) => write_log(
                data_dir,
                &format!(
                    "Windows taskkill process-tree cleanup for owned sidecar PID {}: exit={:?}; stdout={}; stderr={}",
                    pid,
                    output.status.code(),
                    String::from_utf8_lossy(&output.stdout).trim(),
                    String::from_utf8_lossy(&output.stderr).trim()
                ),
            ),
            Err(error) => write_log(
                data_dir,
                &format!("Windows taskkill process-tree cleanup failed for owned sidecar PID {}: {}", pid, error),
            ),
        }
        // The Tauri child handle remains the authoritative fallback if taskkill
        // could not reach the process or it exited during the tree cleanup.
        let _ = child.kill();
    }
    #[cfg(not(windows))]
    {
        let _ = child.kill();
    }
    let released = wait_for_port_close(port, Duration::from_secs(10));
    write_log(
        data_dir,
        &format!(
            "Owned sidecar process-tree cleanup finished for PID {}; local port {} released: {}.",
            pid, port, released
        ),
    );
}

fn show_startup_error(message: &str) {
    if matches!(std::env::var("CONTEXT_NO_DIALOG").as_deref(), Ok("1")) {
        return;
    }
    let _ = rfd::MessageDialog::new()
        .set_title("Context could not start")
        .set_description(message)
        .set_level(rfd::MessageLevel::Error)
        .set_buttons(rfd::MessageButtons::Ok)
        .show();
}

fn main() {
    let builder = tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            if let Some(window) = app.get_webview_window("main") {
                let _ = window.set_focus();
            }
        }))
        .setup(|app| {
            let resource_dir = app.path().resource_dir()?;
            let nested_app_dir = resource_dir.join("app");
            let app_dir = if nested_app_dir.join("index.html").is_file() {
                nested_app_dir
            } else {
                resource_dir.clone()
            };
            let data_dir = app.path().app_data_dir()?;
            let webview_dir = app.path().app_local_data_dir()?.join("webview");
            fs::create_dir_all(&data_dir)?;
            fs::create_dir_all(&webview_dir)?;

            for required in ["index.html", "app.js", "server.py", "VERSION.txt"] {
                if !app_dir.join(required).is_file() {
                    let message = format!(
                        "The packaged application resource is missing '{}'.\n\nResource directory: {}\n\nReinstall Context 1.2.3.1. Diagnostic log directory: {}",
                        required,
                        app_dir.display(),
                        data_dir.join("logs").display()
                    );
                    write_log(&data_dir, &message);
                    show_startup_error(&message);
                    return Err(message.into());
                }
            }

            let version = fs::read_to_string(app_dir.join("VERSION.txt"))?;
            if version.trim() != "1.2.3.1" {
                let message = format!(
                    "The packaged application version is not Context 1.2.3.1 (found '{}').",
                    version.trim()
                );
                write_log(&data_dir, &message);
                show_startup_error(&message);
                return Err(message.into());
            }

            let (port, attach_existing) = match choose_loopback_port(&data_dir) {
                Ok(selection) => selection,
                Err(error) => {
                    let message = format!("Context could not use its saved local server port.\\n\\n{}", error);
                    write_log(&data_dir, &message);
                    show_startup_error(&message);
                    return Err(message.into());
                }
            };
            let token = Uuid::new_v4().to_string();
            let child_slot: Arc<Mutex<Option<CommandChild>>> = Arc::new(Mutex::new(None));
            let shutting_down = Arc::new(AtomicBool::new(false));
            let server_log = data_dir.join("logs").join("context-server.log");
            let _ = fs::create_dir_all(server_log.parent().unwrap());

            if attach_existing {
                write_log(
                    &data_dir,
                    &format!(
                        "Using an existing Context 1.2.3.1 server on 127.0.0.1:{}; this desktop process does not own or stop it.",
                        port
                    ),
                );
            } else {
                let sidecar = app
                    .shell()
                    .sidecar("context-server")?
                    .env("CONTEXT_APP_DIR", app_dir.to_string_lossy().to_string())
                    .env("CONTEXT_DATA_DIR", data_dir.to_string_lossy().to_string())
                    .env("CONTEXT_HOST", "127.0.0.1")
                    .env("CONTEXT_PORT", port.to_string())
                    .env("CONTEXT_SHUTDOWN_TOKEN", token.clone())
                    .set_process_group(true)
                    .kill_on_drop(true);

                let (mut receiver, child) = sidecar.spawn()?;
                *child_slot.lock().unwrap() = Some(child);

                let event_app = app.handle().clone();
                let event_log = server_log.clone();
                let event_shutdown = shutting_down.clone();
                tauri::async_runtime::spawn(async move {
                    while let Some(event) = receiver.recv().await {
                        match event {
                            CommandEvent::Stdout(bytes) | CommandEvent::Stderr(bytes) => {
                                append_server_log(&event_log, &bytes);
                            }
                            CommandEvent::Error(error) => {
                                append_server_log(&event_log, error.as_bytes());
                                append_server_log(&event_log, b"\n");
                            }
                            CommandEvent::Terminated(payload) => {
                                append_server_log(
                                    &event_log,
                                    format!("Sidecar terminated: {:?}\n", payload).as_bytes(),
                                );
                                if !event_shutdown.load(Ordering::SeqCst) {
                                    if let Some(window) = event_app.get_webview_window("main") {
                                        let _ = window.emit(
                                            "context-server-terminated",
                                            "The Context background server stopped unexpectedly. Close and restart Context. Diagnostic logs are in the Context application-data folder.",
                                        );
                                    }
                                }
                                break;
                            }
                            _ => {}
                        }
                    }
                });

                write_log(
                    &data_dir,
                    &format!(
                        "Starting Context 1.2.3.1 server on 127.0.0.1:{} using resources {}",
                        port,
                        app_dir.display()
                    ),
                );

                if !wait_for_health(port, Duration::from_secs(30)) {
                    let message = format!(
                        "The Context 1.2.3.1 background server did not become ready within 30 seconds.\n\nThe application did not terminate any pre-existing process. Diagnostic logs: {}",
                        data_dir.join("logs").display()
                    );
                    write_log(&data_dir, &message);
                    if let Some(child) = child_slot.lock().unwrap().take() {
                        let _ = child.kill();
                    }
                    show_startup_error(&message);
                    return Err(message.into());
                }
            }

            if attach_existing {
                let monitor_app = app.handle().clone();
                let monitor_shutdown = shutting_down.clone();
                thread::spawn(move || loop {
                    thread::sleep(Duration::from_secs(5));
                    if monitor_shutdown.load(Ordering::SeqCst) {
                        break;
                    }
                    if !health_check(port) {
                        if !monitor_shutdown.load(Ordering::SeqCst) {
                            if let Some(window) = monitor_app.get_webview_window("main") {
                                let _ = window.emit(
                                    "context-server-terminated",
                                    "The existing Context server this desktop window was using has stopped. Close and restart Context. This desktop app did not own or terminate that server.",
                                );
                            }
                        }
                        break;
                    }
                });
            }

            let local_url = url::Url::parse(&format!("http://127.0.0.1:{}/", port))?;
            let window = WebviewWindowBuilder::new(
                app.handle(),
                "main",
                WebviewUrl::External(local_url),
            )
            .title("Context")
            .inner_size(1440.0, 900.0)
            .min_inner_size(1024.0, 700.0)
            .resizable(true)
            .decorations(true)
            .center()
            .data_directory(webview_dir)
            .build()?;

            let close_child = child_slot.clone();
            let close_shutdown = shutting_down.clone();
            let close_token = token.clone();
            let close_app = app.handle().clone();
            let close_data_dir = data_dir.clone();
            window.on_window_event(move |event| {
                if let WindowEvent::CloseRequested { api, .. } = event {
                    // Do not block the WebView/UI event thread while waiting for the
                    // owned server to acknowledge shutdown. Keep the window open until
                    // cleanup finishes, then exit the Tauri event loop.
                    api.prevent_close();
                    if close_shutdown.swap(true, Ordering::SeqCst) {
                        return;
                    }
                    let child_slot = close_child.clone();
                    let shutdown_token = close_token.clone();
                    let app_handle = close_app.clone();
                    let log_dir = close_data_dir.clone();
                    thread::spawn(move || {
                        write_log(&log_dir, "Desktop close requested; stopping only the server process owned by this window.");
                        if let Some(child) = child_slot.lock().unwrap().take() {
                            let acknowledged = request_graceful_shutdown(port, &shutdown_token);
                            write_log(&log_dir, &format!("Owned server graceful-shutdown acknowledgement: {}.", acknowledged));
                            let stopped = wait_for_port_close(port, Duration::from_secs(3));
                            if !stopped {
                                write_log(&log_dir, "Owned server did not stop after graceful request; terminating its complete sidecar process tree.");
                                terminate_owned_sidecar(child, port, &log_dir);
                            } else {
                                drop(child);
                            }
                        } else {
                            write_log(&log_dir, "No owned server process to stop; existing server remains untouched.");
                        }
                        write_log(&log_dir, "Desktop shutdown cleanup complete; requesting Tauri event-loop exit.");
                        // AppHandle::exit is thread-safe and avoids dispatching a
                        // synchronous WebView destroy call back onto the UI thread
                        // while that thread is processing CloseRequested.
                        app_handle.exit(0);
                        // The owned server has already stopped (or its process
                        // group has been terminated). If the native event loop does
                        // not finish promptly, force process exit after cleanup.
                        thread::sleep(Duration::from_millis(500));
                        write_log(&log_dir, "Desktop event loop did not exit promptly; forcing process exit after owned-server cleanup.");
                        std::process::exit(0);
                    });
                }
            });

            write_log(&data_dir, "Context 1.2.3.1 desktop window opened successfully.");
            Ok(())
        });

    builder
        .run(tauri::generate_context!())
        .expect("Context desktop runtime failed");
}
