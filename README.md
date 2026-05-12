# Wechat Strava Uploader

将电脑微信收到的 `.fit/.gpx/.tcx` 文件自动上传到 Strava。

## 目录
- [功能特性](#功能特性)
- [注册 Strava API 应用](#注册-strava-api-应用)
- [快速开始](#快速开始)
- [截图](#截图)
- [注意事项](#注意事项)
- [FAQ](#faq)
- [测试](#测试)

## 功能特性
- 图形化界面（GUI）
- 目录选择器（FileChooser）配置监听目录
- 一键打开 Strava 授权页
- 输入授权 code 一键换取并保存 token
- 启动/停止监听 + 实时日志面板
- `refresh_token` 自动刷新 `access_token`
- 上传状态轮询（创建上传任务后查询最终结果）
- `doctor` 诊断命令

## 注册 Strava API 应用
1. 打开 [Strava API Settings](https://www.strava.com/settings/api) 并登录你的 Strava 账号。
2. 在 `My API Application` 页面创建应用（名称可自定义）。
3. `Authorization Callback Domain` 填写 `localhost`（本地使用推荐）。
4. 创建成功后，记录 `Client ID` 和 `Client Secret`。
5. 将其写入 `.env`：

```env
STRAVA_CLIENT_ID=你的ClientID
STRAVA_CLIENT_SECRET=你的ClientSecret
```

6. 在 GUI 中点击“打开授权页”，授权后粘贴回调中的 `code` 完成换取 token。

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

## 截图
- GUI 首页截图：`doc/screenshots/gui-home.png`
- 配置与授权截图：`doc/screenshots/gui-auth.png`
- 上传日志截图：`doc/screenshots/gui-logs.png`

## FAQ
Q: 为什么点“换取 Token 并保存”失败？
A: 先检查 `.env` 中的 `STRAVA_CLIENT_ID` 和 `STRAVA_CLIENT_SECRET` 是否正确，再确认授权回调 URL 与 Strava 应用设置一致。

Q: 为什么文件没有被上传？
A: 先执行 `python -m src.app.main doctor` 进行诊断，再检查监听目录、文件后缀和网络连接状态。

## 测试
```bash
pytest -q
```
