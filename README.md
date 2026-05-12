# wechat-auto-upload

将电脑微信收到的 `.fit/.gpx/.tcx` 文件自动上传到 Strava。

## v1.2.0 已实现
- 图形化界面（GUI）
  - 目录选择器（FileChooser）配置监听目录
  - 一键打开 Strava 授权页
  - 输入授权 code 一键换取并保存 token
  - 启动/停止监听 + 实时日志面板
- `refresh_token` 自动刷新 `access_token`
- 上传状态轮询（创建上传任务后查询最终结果）
- `doctor` 诊断命令

## 快速开始

1. 创建虚拟环境并安装依赖
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. 初始化配置
```bash
copy .env.example .env
```

3. 启动 GUI（推荐）
```bash
python -m src.app.main gui
```

4. 命令行模式
```bash
python -m src.app.main doctor
python -m src.app.main run
python -m src.app.main scan
```

## 注意事项
- `.env`、`processed_files.json` 已加入 `.gitignore`。
- GUI 中“换取Token并保存”依赖 `.env` 中已有 `STRAVA_CLIENT_ID` 和 `STRAVA_CLIENT_SECRET`。

## 测试
```bash
pytest -q
```
