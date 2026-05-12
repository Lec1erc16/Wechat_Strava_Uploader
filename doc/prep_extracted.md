## 第 1 步：安装 Python
### Windows 用户
1. 打开 https://www.python.org/downloads/
2. 点击下载最新版 Python（比如 Python 3.12 或 3.13）
3. 运行安装包，**
⚠️
 注意：一定要勾选「Add Python to PATH」**（这是新手最容易漏的！）
4. 一路点「Install」
5. 验证：按 `Win + R`，输入 `
cmd
` 回车，在黑色窗口里输入：
```
python --version
```
如果显示 `Python 3.x.x` 就成功了
### Mac 用户
Mac 一般自带 Python，但建议装新版：
```
/bin/bash -c "$(curl -
fsSL
 https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install python
```
---
## 第 2 步：安装需要用到的库
打开命令行（Windows 叫 
cmd
 / PowerShell，Mac 叫终端），输入：
```bash
pip install requests
```
> `requests` 是一个让 Python 能发网络请求的库，我们用它调 Strava 的 API
---
## 第 3 步：去 Strava 开发者平台注册应用（获取 API 密钥）
这一步是**最麻烦但最关键**的。打开浏览器：
### 3.1 创建应用
1. 访问：https://www.strava.com/settings/api
2. 登录你的 Strava 账号
3. 点击 **「Create & Configure Your Application」**
4. 填写以下信息（随便填，能过就行）：
| 字段 | 填写内容 |
|------|---------|
| Application Name | 随便写，比如 `
MyUploadTool
` |
| Website | 随便写个有效网址，比如 `https://example.com` |
| Description | 随便写，比如 `auto upload` |
| **Callback Domain** | **
⚠️
 必须写成 `localhost`** |
5. 上传一个图标图片（随便一张小图片就行）
6. 点击保存
### 3.2 记下重要信息
保存后，你会看到两个关键值：
- **Client ID**（一串数字）
- **Client Secret**（一串字母数字组合）
**把这两个值复制到记事本里保存好。**
---
## 第 4 步：获取 Access Token（授权令牌）
这是新手最卡的一步，我一步步说清楚：
### 4.1 生成授权码
把下面链接中的 `CLIENT_ID` 替换成你的 Client ID，然后**在浏览器里打开**：
```
https://www.strava.com/oauth/authorize?client_id=CLIENT_ID&response_type=code&redirect_uri=http://localhost&scope=activity:write,activity:read_all&approval_prompt=force
```
> 比如你的 Client ID 是 `12345`，那链接就是：
> `https://www.strava.com/oauth/authorize?client_id=12345&response_type=code&redirect_uri=http://localhost&scope=activity:write,activity:read_all&approval_prompt=force`
### 4.2 授权
浏览器会跳转到 Strava 页面，点击 **「Authorize」** 按钮。
### 4.3 拿到 code
授权后，浏览器会跳转到一个空白页或错误页，**注意看地址栏**，URL 里会有个 `?code=...` 参数。
比如地址栏显示：
```
http://localhost/?state=mystate&code=1a2b3c4d5e6f7g8h9i0j&scope=...
```
那个 `code=` 后面的一长串（`1a2b3c4d5e6f7g8h9i0j`）就是你要的**授权码**。复制它。
### 4.4 用 code 换取 
access_token
现在用这个命令（在命令行里执行），把 `CLIENT_ID`、`CLIENT_SECRET`、`CODE` 换成你自己的：
**Windows 用户**可以用这个 Python 脚本替代（不用 curl）：
创建一个文件 `get_token.py`，内容如下：
```python
import requests
CLIENT_ID = "你的"
Client_ID = "你的"
CLIENT_SECRET = "你的"
Client_Secret = "你的"
CODE = "你的授权码"
response = requests.post
(
    "https://www.strava.com/oauth/token",
    data={
        "
client
_id
": CLIENT_ID,
        "
client
_secret
": CLIENT_SECRET,
        "code": CODE,
        "
grant
_type
": "
authorization_code
"
    }
)
print(
response.json
())
```
运行：
```bash
python get_token.py
```
会返回一大段 JSON，里面有一个 `"
access_token
": "
xxxxxxxx
"` 字段。**复制这个 
access_token
**，这是你的"通行证"。