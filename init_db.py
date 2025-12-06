"""
数据库初始化脚本
"""

import sqlite3
import os
from pathlib import Path
from loguru import logger
from config import DB_PATH, DB_DIR


def init_db():
    """初始化数据库，创建表结构"""
    # 确保数据目录存在
    db_dir_path = Path(DB_DIR)
    db_dir_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"确保数据目录存在: {DB_DIR}")

    # 连接到数据库
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    logger.info(f"连接到数据库: {DB_PATH}")

    # 创建虚拟兵力表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS virtual_forces (
        id INTEGER PRIMARY KEY,
        country INTEGER NOT NULL,
        ship_number TEXT NOT NULL,
        ship_name TEXT NOT NULL,
        type INTEGER NOT NULL,
        attr INTEGER NOT NULL,
        lon REAL NOT NULL,
        lat REAL NOT NULL,
        speed REAL NOT NULL,
        heading REAL NOT NULL,
        altitude REAL NOT NULL,
        time TEXT NOT NULL,
        virtual BOOLEAN NOT NULL DEFAULT 1,
        in_situation BOOLEAN NOT NULL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    logger.info("创建virtual_forces表")

    # 创建位置历史记录表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS location_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        force_id INTEGER NOT NULL,
        lon REAL NOT NULL,
        lat REAL NOT NULL,
        altitude REAL NOT NULL,
        heading REAL NOT NULL,
        speed REAL NOT NULL,
        time TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (force_id) REFERENCES virtual_forces (id)
    )
    ''')
    logger.info("创建location_history表")

    # 创建推演配置表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS simulation_config (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        step_frequency REAL NOT NULL DEFAULT 1.0,
        enable_agents BOOLEAN NOT NULL DEFAULT 0,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    logger.info("创建simulation_config表")

    # 插入默认推演配置
    cursor.execute('''
    INSERT OR IGNORE INTO simulation_config (id, step_frequency, enable_agents) 
    VALUES (1, 1.0, 0)
    ''')

    # 提交更改并关闭连接
    conn.commit()
    conn.close()
    logger.success("数据库初始化完成")


if __name__ == "__main__":
    # 配置日志
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    logger.add(str(log_dir / "init_db.log"), rotation="10 MB", level="INFO")
    
    # 初始化数据库
    init_db() 