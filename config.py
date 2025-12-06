"""
虚拟兵力推演服务器配置文件
"""
import os
import platform
from pathlib import Path
from dotenv import load_dotenv

# 加载.env文件中的环境变量（如果存在）
load_dotenv()

# 基础配置
DEBUG = os.getenv("DEBUG", "True").lower() in ["true", "1", "t"]
HOST = os.getenv("HOST", "0.0.0.0")
HTTPS = os.getenv("HTTPS", "False").lower() in ["true", "1", "t"]
PORT = int(os.getenv("PORT", "5000"))

# 使用pathlib处理路径，确保跨平台兼容
BASE_DIR = Path(__file__).resolve().parent

# 数据库配置
DB_PATH = os.getenv("DB_PATH", str(BASE_DIR / "data" / "virtual_forces.db"))
DB_DIR = str(Path(DB_PATH).parent)
Path(DB_DIR).mkdir(parents=True, exist_ok=True)

# 推演配置
DEFAULT_STEP_FREQUENCY = float(os.getenv("DEFAULT_STEP_FREQUENCY", "1.0"))  # 默认每秒1次
MAX_STEP_FREQUENCY = float(os.getenv("MAX_STEP_FREQUENCY", "10.0"))  # 最大每秒10次
SIMULATION_INTERVAL = float(os.getenv("SIMULATION_INTERVAL", "0.1"))  # 推演内部计算间隔（秒）

# 日志配置
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR = os.getenv("LOG_DIR", str(BASE_DIR / "logs"))
Path(LOG_DIR).mkdir(parents=True, exist_ok=True)
LOG_FILE = str(Path(LOG_DIR) / "server.log")

# 移除WebSocket配置


# UDP组播配置
MULTICAST_ENABLED = os.getenv("MULTICAST_ENABLED", "True").lower() in ["true", "1", "t"]
MULTICAST_GROUP = os.getenv("MULTICAST_GROUP", "239.255.0.1")
MULTICAST_PORT = int(os.getenv("MULTICAST_PORT", "5555"))

# 地球半径(单位：米)，用于距离计算
EARTH_RADIUS = 6371000  # 平均半径