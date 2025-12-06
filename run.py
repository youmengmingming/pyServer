#!/usr/bin/env python
"""
虚拟兵力推演服务器启动脚本
"""
import os
import sys
import argparse
from pathlib import Path
from loguru import logger
from config import HOST,PORT

# 检查环境
try:
    from flask import Flask
except ImportError:
    print("错误: 缺少必要的依赖库。请先安装依赖:")
    print("pip install -r requirements.txt")
    sys.exit(1)

# 解析命令行参数
parser = argparse.ArgumentParser(description="虚拟兵力推演服务器")
parser.add_argument("--host", type=str, help="监听地址 (默认: 0.0.0.0)", default=HOST)
parser.add_argument("--port", type=int, help="监听端口 (默认: 5000)", default=PORT)
parser.add_argument("--debug", action="store_true", help="启用调试模式")
parser.add_argument("--https", action="store_true", help="启用https模式", default=False)
parser.add_argument("--init-db", action="store_true", help="初始化数据库")
parser.add_argument("--log-level", type=str, choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
                    default="INFO", help="日志级别 (默认: INFO)")

args = parser.parse_args()

# 设置环境变量
os.environ["HOST"] = args.host
os.environ["PORT"] = str(args.port)
os.environ["DEBUG"] = "1" if args.debug else "0"
os.environ["HTTPS"] = "1" if args.https else "0"
os.environ["LOG_LEVEL"] = args.log_level

# 配置日志
logger.remove()  # 移除默认处理器
logger.add(sys.stderr, level=args.log_level)

# 初始化数据库(如果需要)
if args.init_db:
    from init_db import init_db
    logger.info("正在初始化数据库...")
    init_db()
    logger.success("数据库初始化完成")

# 启动服务器
if __name__ == "__main__":
    logger.info(f"正在启动虚拟兵力推演服务器，监听 {args.host}:{args.port}...")
    # 如果目录不存在，创建必要的目录
    BASE_DIR = Path(__file__).resolve().parent
    Path(BASE_DIR / "logs").mkdir(parents=True, exist_ok=True)
    Path(BASE_DIR / "data").mkdir(parents=True, exist_ok=True)
    
    # 导入应用并启动
    from app import app
    if(args.https):
        app.run(ssl_context = ('server.crt','server.key'),host=args.host, port=args.port, debug=args.debug)
    else:
        app.run(host=args.host, port=args.port, debug=args.debug)
    