# ============================================================
# wechat-auto-upload.py
# 功能：监控微信文件保存目录，检测到 .fit/.gpx/.tcx 文件时
#       自动上传到 Strava
# 适用：Garmin / iGPSPORT / 百锐腾 / 迈金 / 行者 等码表数据
# 作者：基于之前对话整理
# ============================================================

import os
import time
import logging
import requests
import json
import sys
from datetime import datetime

# ===== watchdog 库用于监控文件变化 =====
try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("❌ 缺少 watchdog 库，请运行：pip install watchdog")
    sys.exit(1)

# ============================================================
# ===== 🔧 配置区域：请修改成你自己的信息 =====
# ============================================================

# --- Strava 配置 ---
# 你的 Strava Access Token（从之前的步骤获取）
ACCESS_TOKEN = ""

# --- 微信文件路径 ---
# ⚠️ 重要：找到你电脑微信的文件接收路径
# 方法：在电脑微信里，右键任意接收到的文件 → 「在文件夹中显示」
# 然后把路径复制到下面
#
# 常见路径示例：
# Windows: C:\Users\你的用户名\Documents\WeChat Files\wxid_xxxxx\FileStorage\File
# Mac: /Users/你的用户名/Library/Containers/com.tencent.xinWeChat/.../File
#
# 如果路径不确定，可以先不填，运行脚本后会进入「路径查找模式」
WECHAT_FOLDER = r"E:\xwechat_files\wxid_tv6rhk9zbj9x22_6bc9\msg\file"

# --- 扫描设置 ---
# true  = 只处理新文件（推荐）
# false = 处理文件夹内所有文件（首次运行用）
ONLY_NEW_FILES = True

# --- 其他 ---
# 记录已处理文件的数据库（防止重复上传）
PROCESSED_LOG = "processed_files.json"

# ============================================================
# ============================================================

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)
log = logging.getLogger("WeChatStrava")

# 支持的骑行文件格式
SUPPORTED_EXTENSIONS = ('.fit', '.gpx', '.tcx')

# 文件类型映射
DATA_TYPE_MAP = {
    '.fit': 'fit',
    '.gpx': 'gpx',
    '.tcx': 'tcx'
}


def load_processed_files():
    """加载已处理文件记录，防止重复上传"""
    if os.path.exists(PROCESSED_LOG):
        try:
            with open(PROCESSED_LOG, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_processed_file(file_path):
    """记录已处理的文件"""
    processed = load_processed_files()
    # 用文件路径+修改时间作为唯一标识
    try:
        mtime = os.path.getmtime(file_path)
        key = f"{file_path}_{mtime}"
    except:
        key = file_path
    processed[key] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 只保留最近1000条记录，防止文件过大
    if len(processed) > 1000:
        # 保留最新的500条
        sorted_keys = sorted(processed.keys(), key=lambda k: processed[k], reverse=True)
        processed = {k: processed[k] for k in sorted_keys[:500]}
    
    with open(PROCESSED_LOG, 'w', encoding='utf-8') as f:
        json.dump(processed, f, ensure_ascii=False, indent=2)


def is_already_processed(file_path):
    """检查文件是否已处理过"""
    processed = load_processed_files()
    try:
        mtime = os.path.getmtime(file_path)
        key = f"{file_path}_{mtime}"
    except:
        key = file_path
    return key in processed


def upload_to_strava(file_path):
    """上传单个文件到 Strava"""
    filename = os.path.basename(file_path)
    ext = os.path.splitext(filename)[1].lower()
    
    # 检查文件类型
    if ext not in SUPPORTED_EXTENSIONS:
        return False, f"不支持的文件格式: {ext}"
    
    data_type = DATA_TYPE_MAP.get(ext, 'fit')
    
    log.info(f"  📤 正在上传: {filename}")
    
    try:
        # 检查文件是否存在且可读
        if not os.path.exists(file_path):
            return False, "文件不存在"
        
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            return False, "文件为空"
        
        log.info(f"  📏 文件大小: {file_size / 1024:.1f} KB")
        
        with open(file_path, 'rb') as f:
            file_data = f.read()
        
        response = requests.post(
            "https://www.strava.com/api/v3/uploads",
            headers={"Authorization": f"Bearer {ACCESS_TOKEN}"},
            files={"file": (filename, file_data, "application/octet-stream")},
            data={"data_type": data_type},
            timeout=60  # 60秒超时
        )
        
        result = response.json()
        
        if response.status_code == 201:
            activity_id = result.get('id', '未知')
            log.info(f"  ✅ 上传成功！活动ID: {activity_id}")
            return True, f"上传成功 (ID: {activity_id})"
        else:
            error_msg = str(result)
            # 如果是重复活动，不算失败
            if 'duplicate' in error_msg.lower():
                log.info(f"  ⏭️ 活动已存在（跳过重复）")
                return True, "活动已存在（跳过重复）"
            else:
                log.error(f"  ❌ Strava 返回错误: {error_msg}")
                return False, f"Strava 错误: {error_msg}"
    
    except requests.exceptions.Timeout:
        log.error(f"  ❌ 上传超时（文件可能太大）")
        return False, "上传超时"
    except requests.exceptions.ConnectionError:
        log.error(f"  ❌ 网络连接失败，请检查网络")
        return False, "网络连接失败"
    except Exception as e:
        log.error(f"  ❌ 上传出错: {e}")
        return False, str(e)


class WeChatFileHandler(FileSystemEventHandler):
    """监控微信文件夹的文件变化"""
    
    def __init__(self):
        super().__init__()
        # 首次运行时，可以扫描已有文件
        if not ONLY_NEW_FILES:
            log.info("  🔍 首次运行，正在扫描已有文件...")
    
    def on_created(self, event):
        """有新文件创建时触发"""
        self._process_event(event, "创建")
    
    def on_modified(self, event):
        """文件被修改时触发（微信下载文件时会触发多次）"""
        # 对于修改事件，我们只处理 .fit 文件
        # 因为微信下载文件时，先创建临时文件，再重命名
        self._process_event(event, "修改")
    
    def on_moved(self, event):
        """文件被移动/重命名时触发（微信下载完成后会重命名文件）"""
        if event.is_directory:
            return
        
        dest_path = event.dest_path
        if not dest_path.lower().endswith(SUPPORTED_EXTENSIONS):
            return
        
        log.info(f"  🔄 检测到新文件（移动）: {os.path.basename(dest_path)}")
        
        # 等待一下，确保文件写入完成
        time.sleep(2)
        
        self._upload_with_check(dest_path)
    
    def _process_event(self, event, event_type):
        """处理文件事件"""
        if event.is_directory:
            return
        
        file_path = event.src_path
        
        # 忽略临时文件（微信下载时会产生 .tmp 文件）
        if file_path.lower().endswith('.tmp'):
            return
        if 'tmp' in os.path.basename(file_path).lower():
            return
        
        # 只处理骑行文件
        if not file_path.lower().endswith(SUPPORTED_EXTENSIONS):
            return
        
        # 微信下载文件时，会先生成一个带随机后缀的临时文件，然后重命名
        # 所以对于 .fit 文件的创建/修改，我们等一会儿再处理
        log.info(f"  📂 检测到{event_type}: {os.path.basename(file_path)}")
        
        # 等待3秒，让文件完全写入
        time.sleep(3)
        
        self._upload_with_check(file_path)
    
    def _upload_with_check(self, file_path):
        """检查文件并上传"""
        # 检查文件是否存在
        if not os.path.exists(file_path):
            log.warning(f"  ⚠️ 文件已不存在（可能被移动）")
            return
        
        # 检查是否已经处理过
        if is_already_processed(file_path):
            log.info(f"  ⏭️ 文件已处理过，跳过: {os.path.basename(file_path)}")
            return
        
        # 上传到 Strava
        success, message = upload_to_strava(file_path)
        
        # 记录处理结果
        if success:
            save_processed_file(file_path)
            log.info(f"  📝 已记录到处理列表")
        else:
            log.warning(f"  ⚠️ 上传未成功，下次可能会重试")


def find_wechat_folders():
    """自动查找可能的微信文件目录（辅助功能）"""
    possible_paths = []
    
    # Windows 常见路径
    if sys.platform == 'win32':
        users_dir = os.path.expanduser("~")
        wechat_dirs = [
            os.path.join(users_dir, "Documents", "WeChat Files"),
            os.path.join(users_dir, "Documents", "WeChat Files", "WeChat File"),
        ]
        
        # 查找所有 wxid_ 开头的文件夹
        for base_dir in wechat_dirs:
            if os.path.exists(base_dir):
                for item in os.listdir(base_dir):
                    item_path = os.path.join(base_dir, item)
                    if os.path.isdir(item_path) and ('wxid_' in item or item == 'WeChat File'):
                        file_storage = os.path.join(item_path, "FileStorage", "File")
                        if os.path.exists(file_storage):
                            possible_paths.append(file_storage)
                        # 也可能直接在 File 目录
                        possible_paths.append(item_path)
    
    # Mac 常见路径
    elif sys.platform == 'darwin':
        users_dir = os.path.expanduser("~")
        mac_paths = [
            os.path.join(users_dir, "Library", "Containers", "com.tencent.xinWeChat", "Data", "Library", "Application Support", "com.tencent.xinWeChat"),
        ]
        for base_dir in mac_paths:
            if os.path.exists(base_dir):
                # Mac 的路径比较复杂，这里只提示用户手动查找
                pass
    
    return possible_paths


def auto_detect_wechat_folder():
    """自动检测微信文件夹"""
    log.info("🔍 正在自动检测微信文件目录...")
    
    found_folders = find_wechat_folders()
    
    if found_folders:
        log.info(f"  找到以下可能的微信目录：")
        for i, folder in enumerate(found_folders, 1):
            log.info(f"    {i}. {folder}")
        log.info(f"\n  请选择其中正确的路径，填入脚本的 WECHAT_FOLDER 变量中")
        log.info(f"  或者手动查找：在微信中右键文件 → 「在文件夹中显示」")
    else:
        log.info(f"  ❌ 未自动找到微信目录")
        log.info(f"  📌 请手动查找：")
        log.info(f"    1. 在电脑微信聊天中，右键任意接收到的文件")
        log.info(f"    2. 选择「在文件夹中显示」")
        log.info(f"    3. 复制地址栏路径，填入脚本的 WECHAT_FOLDER")
    
    return found_folders


def scan_existing_files():
    """扫描文件夹内已有的骑行文件（首次运行用）"""
    if not WECHAT_FOLDER or not os.path.exists(WECHAT_FOLDER):
        return
    
    log.info(f"🔍 正在扫描已有文件...")
    
    found_files = []
    for root, dirs, files in os.walk(WECHAT_FOLDER):
        for f in files:
            if f.lower().endswith(SUPPORTED_EXTENSIONS):
                file_path = os.path.join(root, f)
                if not is_already_processed(file_path):
                    found_files.append(file_path)
    
    if found_files:
        log.info(f"  发现 {len(found_files)} 个未上传的文件")
        for file_path in found_files:
            log.info(f"    📄 {os.path.basename(file_path)}")
        
        log.info(f"\n  是否立即上传这些文件？(y/n): ", end="")
        try:
            choice = input().strip().lower()
            if choice in ('y', 'yes', '是', ''):
                for file_path in found_files:
                    log.info(f"\n  --- {os.path.basename(file_path)} ---")
                    success, msg = upload_to_strava(file_path)
                    if success:
                        save_processed_file(file_path)
                    time.sleep(2)  # 避免触发API限制
        except:
            log.info(f"  跳过，可以在配置中设置 ONLY_NEW_FILES = True 来忽略已有文件")
    else:
        log.info(f"  没有找到未上传的骑行文件")


def main():
    """主函数"""
    
    print("""
╔═══════════════════════════════════════════╗
║        🚴 WeChat → Strava 自动上传       ║
║    监控微信文件目录，自动上传骑行数据     ║
╚═══════════════════════════════════════════╝
    """)
    
    # ===== 第一步：检查配置 =====
    
    # 检查 Access Token
    if ACCESS_TOKEN == "你的access_token":
        log.error("❌ 请先配置 ACCESS_TOKEN！")
        log.info("   获取方法参考之前的 Strava API 教程")
        return
    
    # 检查微信路径
    global WECHAT_FOLDER
    if not WECHAT_FOLDER:
        log.warning("⚠️ 未配置微信文件路径")
        found = auto_detect_wechat_folder()
        if found:
            log.info(f"\n📌 建议配置：")
            for f in found:
                log.info(f"   WECHAT_FOLDER = r\"{f}\"")
        log.info(f"\n请修改脚本中的 WECHAT_FOLDER 变量后重新运行")
        return
    
    if not os.path.exists(WECHAT_FOLDER):
        log.error(f"❌ 文件夹不存在: {WECHAT_FOLDER}")
        log.info(f"   请检查路径是否正确")
        return
    
    # ===== 第二步：显示配置信息 =====
    
    log.info(f"📂 监控目录: {WECHAT_FOLDER}")
    log.info(f"📁 支持的格式: {', '.join(SUPPORTED_EXTENSIONS)}")
    log.info(f"🆕 仅新文件: {'是' if ONLY_NEW_FILES else '否（会扫描已有文件）'}")
    log.info(f"📝 已处理记录: {PROCESSED_LOG}")
    
    # 如果是首次运行，扫描已有文件
    if not ONLY_NEW_FILES:
        scan_existing_files()
    
    # ===== 第三步：开始监控 =====
    
    log.info(f"\n🔍 开始监控微信目录...")
    log.info(f"📱 现在用手机发 .fit 文件到电脑微信")
    log.info(f"   脚本会自动检测并上传到 Strava")
    log.info(f"   按 Ctrl+C 停止监控\n")
    
    event_handler = WeChatFileHandler()
    observer = Observer()
    
    # recursive=True 很重要！微信按日期分子文件夹（2025-05、2025-06...）
    observer.schedule(event_handler, WECHAT_FOLDER, recursive=True)
    
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        log.info("\n👋 正在停止监控...")
        observer.stop()
    except Exception as e:
        log.error(f"❌ 监控出错: {e}")
        observer.stop()
    
    observer.join()
    log.info("✅ 服务已停止")


# ===== 入口 =====
if __name__ == "__main__":
    main()
