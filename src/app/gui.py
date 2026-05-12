from __future__ import annotations

import logging
import queue
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, scrolledtext, ttk

from .auth import build_authorize_url, exchange_code_for_tokens, extract_code_from_input
from .config import ConfigError, load_config
from .envfile import read_env, update_env
from .service import UploadService


class QueueLogHandler(logging.Handler):
    def __init__(self, log_queue: queue.Queue[str]) -> None:
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.log_queue.put_nowait(self.format(record))
        except Exception:
            pass


class WeChatUploaderGUI:
    def __init__(self, env_file: str = ".env") -> None:
        self.env_file = env_file
        self.env = read_env(env_file)
        self.cfg = None
        self.service: UploadService | None = None
        self.worker: threading.Thread | None = None
        self.log_queue: queue.Queue[str] = queue.Queue()

        self.root = tk.Tk()
        self.root.title("WeChat -> Strava Uploader v1.2")
        self.root.geometry("1080x760")

        self._build_style()
        self._build_ui()
        self._setup_logging()
        self._load_form_from_env()
        self._load_config()
        self._schedule_log_flush()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        bg = "#F4F7FB"
        card = "#FFFFFF"
        accent = "#0B5FFF"
        text = "#1C2A3A"

        self.root.configure(bg=bg)
        style.configure("Root.TFrame", background=bg)
        style.configure("Card.TLabelframe", background=card, foreground=text, borderwidth=1)
        style.configure("Card.TLabelframe.Label", background=card, foreground=text, font=("Segoe UI", 10, "bold"))
        style.configure("Card.TFrame", background=card)
        style.configure("TLabel", background=bg, foreground=text, font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=card, foreground=text, font=("Segoe UI", 10))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), foreground="white", background=accent)
        style.map("Accent.TButton", background=[("active", "#0848C5")])

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, style="Root.TFrame", padding=14)
        main.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(main, style="Root.TFrame")
        header.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(header, text="WeChat -> Strava 自动上传", font=("Segoe UI", 15, "bold")).pack(side=tk.LEFT)
        self.status_var = tk.StringVar(value="状态: 未启动")
        ttk.Label(header, textvariable=self.status_var, font=("Segoe UI", 10, "bold")).pack(side=tk.RIGHT)

        body = ttk.Frame(main, style="Root.TFrame")
        body.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(body, style="Root.TFrame")
        left.pack(side=tk.LEFT, fill=tk.Y)

        right = ttk.Frame(body, style="Root.TFrame")
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0))

        self._build_path_card(left)
        self._build_auth_card(left)
        self._build_advanced_card(left)
        self._build_action_card(left)

        log_card = ttk.LabelFrame(right, text="运行日志", style="Card.TLabelframe", padding=10)
        log_card.pack(fill=tk.BOTH, expand=True)
        self.log_text = scrolledtext.ScrolledText(log_card, state="disabled", wrap=tk.WORD, font=("Consolas", 10))
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _build_path_card(self, parent: ttk.Frame) -> None:
        card = ttk.LabelFrame(parent, text="监听目录", style="Card.TLabelframe", padding=10)
        card.pack(fill=tk.X, pady=(0, 10))

        self.folder_var = tk.StringVar()
        ttk.Entry(card, textvariable=self.folder_var, width=62).grid(row=0, column=0, padx=(0, 8), sticky="we")
        ttk.Button(card, text="选择目录", command=self.choose_folder).grid(row=0, column=1, sticky="e")
        card.columnconfigure(0, weight=1)

    def _build_auth_card(self, parent: ttk.Frame) -> None:
        card = ttk.LabelFrame(parent, text="Strava 授权配置", style="Card.TLabelframe", padding=10)
        card.pack(fill=tk.X, pady=(0, 10))

        self.client_id_var = tk.StringVar()
        self.client_secret_var = tk.StringVar()
        self.access_token_var = tk.StringVar()
        self.refresh_token_var = tk.StringVar()
        self.expires_at_var = tk.StringVar()

        fields = [
            ("Client ID", self.client_id_var),
            ("Client Secret", self.client_secret_var),
            ("Access Token", self.access_token_var),
            ("Refresh Token", self.refresh_token_var),
            ("Expires At", self.expires_at_var),
        ]
        for i, (label, var) in enumerate(fields):
            ttk.Label(card, text=label, style="Card.TLabel").grid(row=i, column=0, sticky="w", pady=2)
            show = "*" if "Token" in label or "Secret" in label else ""
            ttk.Entry(card, textvariable=var, width=58, show=show).grid(row=i, column=1, sticky="we", pady=2)

        code_row = len(fields)
        self.code_var = tk.StringVar()
        ttk.Label(card, text="授权 Code/URL", style="Card.TLabel").grid(row=code_row, column=0, sticky="w", pady=4)
        ttk.Entry(card, textvariable=self.code_var, width=58).grid(row=code_row, column=1, sticky="we", pady=4)
        ttk.Label(
            card,
            text="说明：先点击“打开授权页”，授权后复制浏览器地址栏完整 URL（或仅 code）粘贴到这里。",
            style="Card.TLabel",
        ).grid(row=code_row + 1, column=0, columnspan=2, sticky="w", pady=(0, 4))

        btn_row = code_row + 2
        btns = ttk.Frame(card, style="Card.TFrame")
        btns.grid(row=btn_row, column=0, columnspan=2, sticky="we", pady=(6, 0))
        ttk.Button(btns, text="打开授权页", command=self.open_auth_page).pack(side=tk.LEFT)
        ttk.Button(btns, text="Code换Token", command=self.exchange_code).pack(side=tk.LEFT, padx=8)
        ttk.Button(btns, text="保存配置", command=self.save_config).pack(side=tk.RIGHT)

        card.columnconfigure(1, weight=1)

    def _build_advanced_card(self, parent: ttk.Frame) -> None:
        card = ttk.LabelFrame(parent, text="运行配置", style="Card.TLabelframe", padding=10)
        card.pack(fill=tk.X, pady=(0, 10))

        self.scan_existing_var = tk.BooleanVar(value=False)
        self.log_level_var = tk.StringVar(value="INFO")

        ttk.Checkbutton(card, text="启动时扫描历史文件", variable=self.scan_existing_var).grid(row=0, column=0, sticky="w")
        ttk.Label(card, text="日志级别", style="Card.TLabel").grid(row=0, column=1, sticky="e", padx=(10, 4))
        level_combo = ttk.Combobox(card, textvariable=self.log_level_var, values=["DEBUG", "INFO", "WARNING", "ERROR"], width=10, state="readonly")
        level_combo.grid(row=0, column=2, sticky="e")

    def _build_action_card(self, parent: ttk.Frame) -> None:
        card = ttk.LabelFrame(parent, text="操作", style="Card.TLabelframe", padding=10)
        card.pack(fill=tk.X)

        ttk.Button(card, text="启动监听", style="Accent.TButton", command=self.start_service).pack(side=tk.LEFT)
        ttk.Button(card, text="停止监听", command=self.stop_service).pack(side=tk.LEFT, padx=8)
        ttk.Button(card, text="运行诊断", command=self.run_doctor_inline).pack(side=tk.RIGHT)

    def _setup_logging(self) -> None:
        root = logging.getLogger()
        root.setLevel(logging.INFO)
        handler = QueueLogHandler(self.log_queue)
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%H:%M:%S"))
        root.addHandler(handler)

    def _schedule_log_flush(self) -> None:
        self._flush_logs()
        self.root.after(120, self._schedule_log_flush)

    def _flush_logs(self) -> None:
        batched: list[str] = []
        while True:
            try:
                batched.append(self.log_queue.get_nowait())
            except queue.Empty:
                break
        if not batched:
            return
        self.log_text.configure(state="normal")
        for msg in batched:
            self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state="disabled")

    def _set_status(self, text: str) -> None:
        self.root.after(0, lambda: self.status_var.set(text))

    def _load_form_from_env(self) -> None:
        self.env = read_env(self.env_file)
        self.folder_var.set(self.env.get("WECHAT_FOLDER", ""))
        self.client_id_var.set(self.env.get("STRAVA_CLIENT_ID", ""))
        self.client_secret_var.set(self.env.get("STRAVA_CLIENT_SECRET", ""))
        self.access_token_var.set(self.env.get("STRAVA_ACCESS_TOKEN", ""))
        self.refresh_token_var.set(self.env.get("STRAVA_REFRESH_TOKEN", ""))
        self.expires_at_var.set(self.env.get("STRAVA_EXPIRES_AT", "0"))
        self.scan_existing_var.set((self.env.get("SCAN_EXISTING", "false") or "").lower() in {"1", "true", "yes", "y", "on"})
        self.log_level_var.set(self.env.get("LOG_LEVEL", "INFO") or "INFO")

    def save_config(self) -> None:
        updates = {
            "WECHAT_FOLDER": self.folder_var.get().strip(),
            "STRAVA_CLIENT_ID": self.client_id_var.get().strip(),
            "STRAVA_CLIENT_SECRET": self.client_secret_var.get().strip(),
            "STRAVA_ACCESS_TOKEN": self.access_token_var.get().strip(),
            "STRAVA_REFRESH_TOKEN": self.refresh_token_var.get().strip(),
            "STRAVA_EXPIRES_AT": self.expires_at_var.get().strip() or "0",
            "SCAN_EXISTING": "true" if self.scan_existing_var.get() else "false",
            "LOG_LEVEL": self.log_level_var.get().strip() or "INFO",
        }
        update_env(self.env_file, updates)
        self._load_form_from_env()
        self._load_config()
        logging.getLogger("GUI").info("配置已保存到 %s", self.env_file)
        messagebox.showinfo("成功", "配置已保存")

    def _load_config(self) -> None:
        try:
            self.cfg = load_config(self.env_file)
            self._set_status("状态: 配置已加载")
            logging.getLogger("GUI").info("配置加载成功")
        except ConfigError as exc:
            self.cfg = None
            self._set_status("状态: 配置未就绪")
            logging.getLogger("GUI").warning("配置错误: %s", exc)

    def choose_folder(self) -> None:
        selected = filedialog.askdirectory(title="选择要监听的微信文件目录")
        if not selected:
            return
        self.folder_var.set(selected)
        self.save_config()

    def open_auth_page(self) -> None:
        client_id = self.client_id_var.get().strip()
        if not client_id:
            messagebox.showerror("缺少配置", "请先填写 STRAVA_CLIENT_ID")
            return
        url = build_authorize_url(client_id)
        webbrowser.open(url)
        logging.getLogger("GUI").info("已打开授权页面")

    def exchange_code(self) -> None:
        raw_input = self.code_var.get().strip()
        code = extract_code_from_input(raw_input)
        client_id = self.client_id_var.get().strip()
        client_secret = self.client_secret_var.get().strip()
        if not code:
            messagebox.showerror("参数缺失", "请输入授权 code，或粘贴包含 code 参数的完整 URL")
            return
        if not client_id or not client_secret:
            messagebox.showerror("缺少配置", "请先填写 STRAVA_CLIENT_ID 和 STRAVA_CLIENT_SECRET")
            return

        try:
            payload = exchange_code_for_tokens(client_id, client_secret, code)
            self.access_token_var.set(str(payload.get("access_token", "")))
            self.refresh_token_var.set(str(payload.get("refresh_token", "")))
            self.expires_at_var.set(str(payload.get("expires_at", 0)))
            self.save_config()
            logging.getLogger("GUI").info("Token 已更新并写入 .env")
            messagebox.showinfo("成功", "Token 更新成功")
        except Exception as exc:
            logging.getLogger("GUI").error("换取 token 失败: %s", exc)
            messagebox.showerror("失败", f"换取 token 失败: {exc}")

    def start_service(self) -> None:
        if self.worker and self.worker.is_alive():
            logging.getLogger("GUI").warning("监听已在运行")
            return

        self.save_config()
        self._load_config()
        if not self.cfg:
            messagebox.showerror("配置错误", "当前配置不可用，请检查配置")
            return

        self.service = UploadService(self.cfg)

        def _run() -> None:
            try:
                self.service.run()
            except Exception as exc:
                logging.getLogger("GUI").error("服务异常: %s", exc)
            finally:
                self._set_status("状态: 已停止")

        self.worker = threading.Thread(target=_run, daemon=True)
        self.worker.start()
        self._set_status("状态: 监听中")
        logging.getLogger("GUI").info("监听已启动")

    def stop_service(self) -> None:
        if self.service:
            self.service.stop()
            self._set_status("状态: 已停止")
            logging.getLogger("GUI").info("监听已停止")

    def run_doctor_inline(self) -> None:
        self.save_config()
        self._load_config()
        if not self.cfg:
            messagebox.showerror("配置错误", "当前配置不可用")
            return
        from .doctor import run_doctor

        rc = run_doctor(self.cfg)
        if rc == 0:
            messagebox.showinfo("诊断", "诊断通过")
        else:
            messagebox.showwarning("诊断", "存在失败项，请查看日志")

    def on_close(self) -> None:
        self.stop_service()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def run_gui(env_file: str = ".env") -> int:
    app = WeChatUploaderGUI(env_file=env_file)
    app.run()
    return 0
