// LazyElephant desktop shell.
//
// Tauri owns the native window and the lifecycle of the Python FastAPI
// sidecar: it is started on launch and killed when the app quits, so the
// user never manages a server process by hand.

use std::sync::Mutex;

use tauri::{Manager, RunEvent};
use tauri_plugin_shell::process::{CommandChild, CommandEvent};
use tauri_plugin_shell::ShellExt;

// Holds the running backend so we can terminate it on exit.
struct Backend(Mutex<Option<CommandChild>>);

const BACKEND_PORT: &str = "8765";
const BACKEND_HOST: &str = "127.0.0.1";

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .setup(|app| {
            let sidecar = app
                .shell()
                .sidecar("lazyelephant-backend")
                .expect("lazyelephant-backend sidecar binary not found — run scripts/build.sh")
                .args(["--host", BACKEND_HOST, "--port", BACKEND_PORT]);

            let (mut rx, child) = sidecar.spawn().expect("failed to start backend sidecar");

            // Surface backend logs in the Tauri console for debugging.
            tauri::async_runtime::spawn(async move {
                while let Some(event) = rx.recv().await {
                    match event {
                        CommandEvent::Stdout(line) | CommandEvent::Stderr(line) => {
                            eprintln!("[backend] {}", String::from_utf8_lossy(&line));
                        }
                        CommandEvent::Error(err) => eprintln!("[backend:error] {err}"),
                        CommandEvent::Terminated(payload) => {
                            eprintln!("[backend] exited: {:?}", payload.code)
                        }
                        _ => {}
                    }
                }
            });

            app.manage(Backend(Mutex::new(Some(child))));
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building LazyElephant")
        .run(|app_handle, event| {
            if let RunEvent::ExitRequested { .. } = event {
                if let Some(state) = app_handle.try_state::<Backend>() {
                    if let Some(child) = state.0.lock().unwrap().take() {
                        let _ = child.kill();
                    }
                }
            }
        });
}
