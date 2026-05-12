from __future__ import annotations

import logging
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext

from .auth import build_authorize_url, exchange_code_for_tokens
from .config import ConfigError, load_config
from .envfile import read_env, update_env
from .service import UploadService


class TextWidgetHandler(logging.Handler):
    def __init__(self, text_widget: scrolledtext.ScrolledText) -> None:
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record: logging.LogRecord) -> None:
        msg = self.format(record)
        self.text_widget.after(0, self._append, msg)

    def _append(self, msg: str) -> None:
        self.text_widget.configure(state="normal")
        self.text_widget.insert(tk.END, msg + "\n")
        self.text_widget.see(tk.END)
        self.text_widget.configure(state="disabled")


class WeChatUploaderGUI:
    def __init__(self, env_file: str = ".env") -> None:
        self.env_file = env_file
        self.env = read_env(env_file)
        self.cfg = None
        self.service: UploadService | None = None
        self.worker: threading.Thread | None = None

        self.root = tk.Tk()
        self.root.title("WeChat -> Strava Uploader v1.2")
        self.root.geometry("960x680")

        self._build_ui()
        self._setup_logging()
        self._load_config()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self) -> None:
        top = tk.Frame(self.root, padx=12, pady=12)
        top.pack(fill=tk.X)

        tk.Label(top, text="监听目录:").grid(row=0, column=0, sticky="w")
        self.folder_var = tk.StringVar(value=self.env.get("WECHAT_FOLDER", ""))
        folder_entry = tk.Entry(top, textvariable=self.folder_var, width=86)
        folder_entry.grid(row=0, column=1, padx=8, sticky="we")

        tk.Button(top, text="选择目录", command=self.choose_folder).grid(row=0, column=2)

        auth_row = tk.Frame(self.root, padx=12)
        auth_row.pack(fill=tk.X)
        tk.Button(auth_row, text="打开Strava授权页", command=self.open_auth_page).pack(side=tk.LEFT)

        tk.Label(auth_row, text="授权Code:").pack(side=tk.LEFT, padx=(12, 4))
        self.code_var = tk.StringVar()
        tk.Entry(auth_row, textvariable=self.code_var, width=70).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(auth_row, text="换取Token并保存", command=self.exchange_code).pack(side=tk.LEFT, padx=8)

        control = tk.Frame(self.root, padx=12, pady=10)
        control.pack(fill=tk.X)
        self.status_var = tk.StringVar(value="状态: 未启动")
        tk.Label(control, textvariable=self.status_var).pack(side=tk.LEFT)
        tk.Button(control, text="启动监听", command=self.start_service).pack(side=tk.RIGHT)
        tk.Button(control, text="停止监听", command=self.stop_service).pack(side=tk.RIGHT, padx=8)

        log_frame = tk.Frame(self.root, padx=12, pady=8)
        log_frame.pack(fill=tk.BOTH, expand=True)
        tk.Label(log_frame, text="运行日志").pack(anchor="w")
        self.log_text = scrolledtext.ScrolledText(log_frame, state="disabled", wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _setup_logging(self) -> None:
        root = logging.getLogger()
        root.setLevel(logging.INFO)
        handler = TextWidgetHandler(self.log_text)
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%H:%M:%S"))
        root.addHandler(handler)

    def _load_config(self) -> None:
        try:
            self.cfg = load_config(self.env_file)
            self.status_var.set("状态: 配置已加载")
            logging.getLogger("GUI").info("配置加载成功")
        except ConfigError as exc:
            self.cfg = None
            self.status_var.set("状态: 配置未就绪")
            logging.getLogger("GUI").warning("配置错误: %s", exc)

    def choose_folder(self) -> None:
        selected = filedialog.askdirectory(title="选择要监听的微信文件目录")
        if not selected:
            return
        self.folder_var.set(selected)
        update_env(self.env_file, {"WECHAT_FOLDER": selected})
        logging.getLogger("GUI").info("已保存监听目录: %s", selected)
        self._load_config()

    def open_auth_page(self) -> None:
        client_id = (self.env.get("STRAVA_CLIENT_ID") or "").strip()
        if not client_id:
            messagebox.showerror("缺少配置", "请先在 .env 中填写 STRAVA_CLIENT_ID")
            return
        url = build_authorize_url(client_id)
        webbrowser.open(url)
        logging.getLogger("GUI").info("已打开授权页面")

    def exchange_code(self) -> None:
        code = self.code_var.get().strip()
        client_id = (self.env.get("STRAVA_CLIENT_ID") or "").strip()
        client_secret = (self.env.get("STRAVA_CLIENT_SECRET") or "").strip()
        if not code:
            messagebox.showerror("参数缺失", "请输入授权 code")
            return
        if not client_id or not client_secret:
            messagebox.showerror("缺少配置", "请先在 .env 中填写 STRAVA_CLIENT_ID 和 STRAVA_CLIENT_SECRET")
            return

        try:
            payload = exchange_code_for_tokens(client_id, client_secret, code)
            update_env(
                self.env_file,
                {
                    "STRAVA_ACCESS_TOKEN": str(payload.get("access_token", "")),
                    "STRAVA_REFRESH_TOKEN": str(payload.get("refresh_token", "")),
                    "STRAVA_EXPIRES_AT": str(payload.get("expires_at", 0)),
                },
            )
            self.env = read_env(self.env_file)
            self._load_config()
            logging.getLogger("GUI").info("Token 已更新并写入 .env")
            messagebox.showinfo("成功", "Token 更新成功")
        except Exception as exc:
            logging.getLogger("GUI").error("换取 token 失败: %s", exc)
            messagebox.showerror("失败", f"换取 token 失败: {exc}")

    def start_service(self) -> None:
        if self.worker and self.worker.is_alive():
            logging.getLogger("GUI").warning("监听已在运行")
            return

        self._load_config()
        if not self.cfg:
            messagebox.showerror("配置错误", "当前配置不可用，请检查 .env")
            return

        self.service = UploadService(self.cfg)

        def _run() -> None:
            try:
                self.service.run()
            except Exception as exc:
                logging.getLogger("GUI").error("服务异常: %s", exc)
            finally:
                self.status_var.set("状态: 已停止")

        self.worker = threading.Thread(target=_run, daemon=True)
        self.worker.start()
        self.status_var.set("状态: 监听中")
        logging.getLogger("GUI").info("监听已启动")

    def stop_service(self) -> None:
        if self.service:
            self.service.stop()
            self.status_var.set("状态: 已停止")
            logging.getLogger("GUI").info("监听已停止")

    def on_close(self) -> None:
        self.stop_service()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def run_gui(env_file: str = ".env") -> int:
    app = WeChatUploaderGUI(env_file=env_file)
    app.run()
    return 0
