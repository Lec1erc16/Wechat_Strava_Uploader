# wechat-auto-upload

将电脑微信收到的 `.fit/.gpx/.tcx` 文件自动上传到 Strava。

## v1.1.0 已实现
- 配置外置化（`.env`）
- 目录监听 + 去重 + 自动上传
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
编辑 `.env`，至少填写：
- `WECHAT_FOLDER`
- `STRAVA_ACCESS_TOKEN`

推荐同时填写（用于自动刷新）：
- `STRAVA_CLIENT_ID`
- `STRAVA_CLIENT_SECRET`
- `STRAVA_REFRESH_TOKEN`
- `STRAVA_EXPIRES_AT`（可先填 0）

3. 运行诊断
```bash
python -m src.app.main doctor
```

4. 运行监听
```bash
python -m src.app.main run
```

5. 一次性扫描历史文件
```bash
python -m src.app.main scan
```

## 注意事项
- `.env`、`processed_files.json` 已加入 `.gitignore`。
- GUI 计划在 v1.2.0。

## 测试
```bash
pytest -q
```
