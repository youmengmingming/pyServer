"""
数据库管理模块
提供与SQLite数据库交互的功能
"""
import sqlite3
from datetime import datetime
import json
from typing import List, Dict, Optional, Any
from loguru import logger
from config import DB_PATH
from models import VirtualForce, LocationUpdate, SimulationConfig


class DatabaseManager:
    """数据库管理类"""
    
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 使查询结果可以通过列名访问
        return conn
    
    def create_virtual_force(self, force: VirtualForce) -> bool:
        """创建新的虚拟兵力"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 检查ID是否已存在
            cursor.execute("SELECT id FROM virtual_forces WHERE id = ?", (force.Id,))
            if cursor.fetchone():
                logger.warning(f"虚拟兵力ID {force.Id} 已存在")
                return False
            
            # 插入新的虚拟兵力
            cursor.execute('''
            INSERT INTO virtual_forces (
                id, country, ship_number, ship_name, type, cjm, attr, 
                lon, lat, speed, heading, altitude, time, virtual, in_situation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                force.Id, force.Country, force.ShipNumber, force.ShipName, force.Type, force.CJM, force.Attr,
                force.Lon, force.Lat, force.Speed, force.Heading, force.Altitude, force.Time,
                force.Virtual, force.in_situation
            ))
            
            conn.commit()
            logger.info(f"创建虚拟兵力 ID: {force.Id}, 平台编号: {force.ShipNumber}")
            return True
        except Exception as e:
            logger.error(f"创建虚拟兵力失败: {str(e)}")
            return False
        finally:
            if 'conn' in locals():
                conn.close()
    
    def get_virtual_force(self, force_id: int) -> Optional[Dict[str, Any]]:
        """获取单个虚拟兵力信息"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
            SELECT * FROM virtual_forces WHERE id = ?
            ''', (force_id,))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except Exception as e:
            logger.error(f"获取虚拟兵力信息失败: {str(e)}")
            return None
        finally:
            if 'conn' in locals():
                conn.close()
    
    def get_all_virtual_forces(self) -> List[Dict[str, Any]]:
        """获取所有虚拟兵力"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM virtual_forces ORDER BY id")
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"获取所有虚拟兵力失败: {str(e)}")
            return []
        finally:
            if 'conn' in locals():
                conn.close()
    
    def get_forces_in_situation(self) -> List[Dict[str, Any]]:
        """获取所有加入态势的虚拟兵力"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM virtual_forces WHERE in_situation = 1 ORDER BY id")
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"获取态势中的虚拟兵力失败: {str(e)}")
            return []
        finally:
            if 'conn' in locals():
                conn.close()
    
    def update_force_position(self, update: LocationUpdate) -> bool:
        """更新虚拟兵力位置"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 更新虚拟兵力表中的位置信息
            cursor.execute('''
            UPDATE virtual_forces 
            SET lon = ?, lat = ?, altitude = ?, heading = ?, speed = ?, time = ?
            WHERE id = ?
            ''', (
                update.Lon, update.Lat, update.Altitude, 
                update.Heading, update.Speed, update.Time, update.Id
            ))
            
            # 添加历史记录
            cursor.execute('''
            INSERT INTO location_history (
                force_id, lon, lat, altitude, heading, speed, time
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                update.Id, update.Lon, update.Lat, update.Altitude,
                update.Heading, update.Speed, update.Time
            ))
            
            conn.commit()
            logger.debug(f"更新虚拟兵力位置 ID: {update.Id}, 位置: ({update.Lon}, {update.Lat})")
            return True
        except Exception as e:
            logger.error(f"更新虚拟兵力位置失败: {str(e)}")
            return False
        finally:
            if 'conn' in locals():
                conn.close()
    
    def add_to_situation(self, force_ids: List[int]) -> int:
        """将虚拟兵力加入态势"""
        if not force_ids:
            return 0
            
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 将指定ID的虚拟兵力加入态势
            params = ','.join('?' for _ in force_ids)
            cursor.execute(f'''
            UPDATE virtual_forces 
            SET in_situation = 1
            WHERE id IN ({params})
            ''', force_ids)
            
            conn.commit()
            affected = cursor.rowcount
            logger.info(f"加入态势: {affected} 个虚拟兵力")
            return affected
        except Exception as e:
            logger.error(f"加入态势失败: {str(e)}")
            return 0
        finally:
            if 'conn' in locals():
                conn.close()
    
    def remove_from_situation(self, force_ids: List[int]) -> int:
        """将虚拟兵力从态势中移除"""
        if not force_ids:
            return 0
            
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 将指定ID的虚拟兵力从态势中移除
            params = ','.join('?' for _ in force_ids)
            cursor.execute(f'''
            UPDATE virtual_forces 
            SET in_situation = 0
            WHERE id IN ({params})
            ''', force_ids)
            
            conn.commit()
            affected = cursor.rowcount
            logger.info(f"从态势中移除: {affected} 个虚拟兵力")
            return affected
        except Exception as e:
            logger.error(f"从态势中移除失败: {str(e)}")
            return 0
        finally:
            if 'conn' in locals():
                conn.close()
    
    def delete_virtual_force(self, force_id: int) -> bool:
        """删除虚拟兵力"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 删除虚拟兵力
            cursor.execute("DELETE FROM virtual_forces WHERE id = ?", (force_id,))
            
            # 删除相关的位置历史记录
            cursor.execute("DELETE FROM location_history WHERE force_id = ?", (force_id,))
            
            conn.commit()
            logger.info(f"删除虚拟兵力 ID: {force_id}")
            return True
        except Exception as e:
            logger.error(f"删除虚拟兵力失败: {str(e)}")
            return False
        finally:
            if 'conn' in locals():
                conn.close()
    
    def batch_delete_virtual_forces(self, force_ids: List[int]) -> int:
        """批量删除虚拟兵力"""
        if not force_ids:
            return 0
            
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # 删除虚拟兵力
            params = ','.join('?' for _ in force_ids)
            cursor.execute(f"DELETE FROM virtual_forces WHERE id IN ({params})", force_ids)
            deleted_count = cursor.rowcount
            
            # 删除相关的位置历史记录
            cursor.execute(f"DELETE FROM location_history WHERE force_id IN ({params})", force_ids)
            
            conn.commit()
            logger.info(f"批量删除虚拟兵力: {deleted_count} 个")
            return deleted_count
        except Exception as e:
            logger.error(f"批量删除虚拟兵力失败: {str(e)}")
            return 0
        finally:
            if 'conn' in locals():
                conn.close()
    
    def get_simulation_config(self) -> Dict[str, Any]:
        """获取推演配置"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM simulation_config WHERE id = 1")
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            
            # 如果没有配置，创建默认配置
            cursor.execute('''
            INSERT INTO simulation_config (id, step_frequency, enable_agents)
            VALUES (1, 1.0, 0)
            ''')
            conn.commit()
            
            return {
                'id': 1,
                'step_frequency': 1.0,
                'enable_agents': 0,
                'last_updated': datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"获取推演配置失败: {str(e)}")
            return {
                'step_frequency': 1.0,
                'enable_agents': False,
                'last_updated': datetime.now().isoformat()
            }
        finally:
            if 'conn' in locals():
                conn.close()
    
    def update_simulation_config(self, config: SimulationConfig) -> bool:
        """更新推演配置"""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
            UPDATE simulation_config
            SET step_frequency = ?, enable_agents = ?, last_updated = ?
            WHERE id = 1
            ''', (
                config.stepFrequency,
                config.enableAgents,
                datetime.now().isoformat()
            ))
            
            if cursor.rowcount == 0:
                # 如果没有更新任何行，尝试插入
                cursor.execute('''
                INSERT INTO simulation_config (id, step_frequency, enable_agents, last_updated)
                VALUES (1, ?, ?, ?)
                ''', (
                    config.stepFrequency,
                    config.enableAgents,
                    datetime.now().isoformat()
                ))
            
            conn.commit()
            logger.info(f"更新推演配置: 步进频率={config.stepFrequency}, 启用智能体={config.enableAgents}")
            return True
        except Exception as e:
            logger.error(f"更新推演配置失败: {str(e)}")
            return False
        finally:
            if 'conn' in locals():
                conn.close()


# 创建数据库管理器实例
db_manager = DatabaseManager() 