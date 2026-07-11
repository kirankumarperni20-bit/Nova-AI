import threading
import json
import time
import sys
from typing import Any, Optional
import customtkinter as ctk
from loguru import logger

# Configure modern appearance parameters
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class DashboardApp(ctk.CTk):
    """
    Main GUI Window for the NOVA Desktop shell.
    Uses CustomTkinter grids to render logs, sidebar indicators, and settings.
    """

    def __init__(self, core_app: Optional[Any] = None, api_port: int = 8000) -> None:
        super().__init__()
        self.core_app = core_app
        self.api_port = api_port
        
        # Configure window frame properties
        self.title("NOVA — The AI Operating Layer")
        self.geometry("900x600")
        self.minsize(800, 500)

        # Main layout Grid division
        self.grid_columnconfigure(0, weight=1)  # Sidebar Panel
        self.grid_columnconfigure(1, weight=5)  # Main Console Panel
        self.grid_rowconfigure(0, weight=1)

        # -----------------------------------------------------
        # GUI Panels Instantiation
        # -----------------------------------------------------
        self._build_sidebar()
        self._build_main_console()

        # Connect WebSocket client in a separate daemon thread
        if self.core_app:
            self._update_status(True)
        else:
            self._socket_thread = threading.Thread(target=self._run_websocket_client, daemon=True)
            self._socket_thread.start()

    def _build_sidebar(self) -> None:
        """Create left side control frame panel."""
        self.sidebar_frame = ctk.CTkFrame(self, width=180, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        
        # App Title Banner
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="NOVA OS", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.pack(padx=20, pady=20)

        # System Status Indicator
        self.status_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.status_frame.pack(fill="x", padx=15, pady=10)
        
        self.status_dot = ctk.CTkLabel(self.status_frame, text="●", text_color="#FF4B4B", font=ctk.CTkFont(size=14))
        self.status_dot.pack(side="left", padx=5)
        
        self.status_label = ctk.CTkLabel(self.status_frame, text="Offline", font=ctk.CTkFont(size=12))
        self.status_label.pack(side="left", padx=5)

        # Action Router confirmation status
        self.confirm_label = ctk.CTkLabel(self.sidebar_frame, text="Confirmations: Gate ON", text_color="#00C853", font=ctk.CTkFont(size=11))
        self.confirm_label.pack(pady=10)

        # Standard Actions / Buttons
        self.btn_clear = ctk.CTkButton(self.sidebar_frame, text="Clear Console", command=self._clear_console)
        self.btn_clear.pack(fill="x", padx=15, pady=15, side="bottom")

    def _build_main_console(self) -> None:
        """Create main interactive console panel."""
        self.main_frame = ctk.CTkFrame(self, corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=8)  # Text Area
        self.main_frame.grid_rowconfigure(1, weight=1)  # Input Form Area

        # Console Text Display Box
        self.console_textbox = ctk.CTkTextbox(self.main_frame, font=ctk.CTkFont(family="Consolas", size=13))
        self.console_textbox.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        self.console_textbox.insert("end", "--- NOVA Desktop Console Active ---\n")
        self.console_textbox.configure(state="disabled")

        # Input Frame (Text Entry + Send Button)
        self.input_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.input_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20))
        self.input_frame.grid_columnconfigure(0, weight=1)

        self.input_entry = ctk.CTkEntry(self.input_frame, placeholder_text="Type command here (e.g. 'hello', 'time')...")
        self.input_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.input_entry.bind("<Return>", lambda e: self._submit_prompt())

        self.btn_send = ctk.CTkButton(self.input_frame, text="Send", width=100, command=self._submit_prompt)
        self.btn_send.grid(row=0, column=1)

    def _submit_prompt(self) -> None:
        """Post the command input to the local HTTP REST API."""
        prompt = self.input_entry.get().strip()
        if not prompt:
            return

        self.input_entry.delete(0, "end")
        self._append_to_console(f"\nUser> {prompt}")

        # Post command to local FastAPI server on a separate thread to keep UI active
        threading.Thread(target=self._post_prompt_api, args=(prompt,), daemon=True).start()

    def _post_prompt_api(self, prompt: str) -> None:
        if self.core_app:
            try:
                # Direct in-process call on background thread - never blocks GUI thread!
                response = self.core_app.execute_command(prompt)
                self._append_to_console(f"NOVA: {response}")
            except Exception as e:
                logger.error(f"In-process command routing failed: {e}")
                self._append_to_console(f"\nError: Command execution failed ({e}).")
            return

        import requests
        url = f"http://127.0.0.1:{self.api_port}/api/prompt"
        try:
            response = requests.post(url, json={"text": prompt}, timeout=10)
            data = response.json()
            if data.get("success", False):
                # Update console is handled automatically via WebSocket stream callback
                pass
            else:
                self._append_to_console(f"\nError: {data.get('response', 'API call failed.')}")
        except Exception as e:
            logger.error(f"Failed to post prompt via HTTP: {e}")
            self._append_to_console(f"\nError: Loopback REST service unavailable ({e}).")

    def _append_to_console(self, text: str) -> None:
        """Thread-safe text appender utilizing Tkinter's .after loop."""
        self.after(0, self._append_callback, text)

    def _append_callback(self, text: str) -> None:
        self.console_textbox.configure(state="normal")
        self.console_textbox.insert("end", text + "\n")
        self.console_textbox.see("end")  # Auto scroll
        self.console_textbox.configure(state="disabled")

    def _clear_console(self) -> None:
        self.console_textbox.configure(state="normal")
        self.console_textbox.delete("1.0", "end")
        self.console_textbox.insert("end", "--- NOVA Desktop Console Cleared ---\n")
        self.console_textbox.configure(state="disabled")

    def _update_status(self, connected: bool) -> None:
        """Thread-safe status updates."""
        self.after(0, self._status_callback, connected)

    def _status_callback(self, connected: bool) -> None:
        if connected:
            self.status_dot.configure(text_color="#00C853")  # Green
            self.status_label.configure(text="Connected")
        else:
            self.status_dot.configure(text_color="#FF4B4B")  # Red
            self.status_label.configure(text="Offline")

    def _run_websocket_client(self) -> None:
        """
        Background listener connecting to the API WebSocket.
        Reconnects dynamically if server goes offline.
        """
        from websockets.sync.client import connect
        import websockets.exceptions

        url = f"ws://127.0.0.1:{self.api_port}/ws"
        logger.info(f"Connecting to loopback WebSockets: {url}")

        while True:
            try:
                with connect(url) as websocket:
                    self._update_status(True)
                    while True:
                        message = websocket.recv()
                        payload = json.loads(message)
                        
                        # Process console update events
                        if payload.get("topic") == "ui.console_log":
                            data = payload.get("data", {})
                            assistant_res = data.get("assistant", "")
                            self._append_to_console(f"NOVA: {assistant_res}")

            except (ConnectionRefusedError, websockets.exceptions.ConnectionClosed):
                self._update_status(False)
                # Wait 3 seconds before trying to reconnect
                time.sleep(3)
            except Exception as e:
                logger.error(f"WebSocket client thread warning: {e}")
                self._update_status(False)
                time.sleep(3)
