"""
推演引擎模块
负责虚拟兵力位置的推演计算
"""
import threading
import time
from datetime import datetime
import json
from typing import Dict, List, Callable, Any, Optional
from loguru import logger

from db_manager import db_manager
from geo_utils import calculate_next_position
from models import LocationUpdate
from config import SIMULATION_INTERVAL, DEFAULT_STEP_FREQUENCY, MAX_STEP_FREQUENCY
from waypoint_utils import step_along_waypoints


class SimulationEngine:
    """推演引擎类，负责管理虚拟兵力的位置推演"""
    
    def __init__(self):
        self.running = False
        self.thread = None
        self.step_frequency = DEFAULT_STEP_FREQUENCY
        self.enable_agents = False
        self.position_update_callbacks = []
        self.last_update_time = {}  # force_id -> last_update_time
        self.processed_forces = set()  # 已处理的兵力ID集合
        self.selected_forces = set()  # 选择的兵力ID集合
    
    def start(self):
        """启动推演引擎"""
        if self.running:
            logger.warning("推演引擎已经在运行中")
            return False
        
        # 获取推演配置
        config = db_manager.get_simulation_config()
        self.step_frequency = min(config.get('step_frequency', DEFAULT_STEP_FREQUENCY), MAX_STEP_FREQUENCY)
        self.enable_agents = bool(config.get('enable_agents', False))
        
        self.running = True
        self.thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self.thread.start()
        logger.info(f"推演引擎已启动，步进频率: {self.step_frequency}Hz, 启用智能体: {self.enable_agents}")
        return True
    
    def stop(self):
        """停止推演引擎"""
        if not self.running:
            logger.warning("推演引擎未运行")
            return False
        
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        
        logger.info("推演引擎已停止")
        return True
    
    def set_step_frequency(self, frequency: float):
        """设置推演步进频率"""
        self.step_frequency = min(max(0.1, frequency), MAX_STEP_FREQUENCY)
        logger.info(f"更新推演步进频率: {self.step_frequency}Hz")
    
    def set_enable_agents(self, enable: bool):
        """设置是否启用智能体"""
        self.enable_agents = enable
        logger.info(f"{'启用' if enable else '禁用'}智能体")
    
    def add_position_update_callback(self, callback: Callable[[LocationUpdate], None]):
        """添加位置更新回调函数"""
        self.position_update_callbacks.append(callback)
    
    def add_selected_forces(self, force_ids: List[int]):
        """添加选择的兵力到推演"""
        for force_id in force_ids:
            self.selected_forces.add(force_id)
            # 如果兵力已经在态势中，添加到已处理集合
            if force_id in self.processed_forces:
                self.last_update_time[force_id] = time.time()
        logger.info(f"添加 {len(force_ids)} 个兵力到推演")
    
    def remove_selected_forces(self, force_ids: List[int]):
        """从推演中移除选择的兵力"""
        for force_id in force_ids:
            self.selected_forces.discard(force_id)
            self.processed_forces.discard(force_id)
            self.last_update_time.pop(force_id, None)
        logger.info(f"从推演中移除 {len(force_ids)} 个兵力")
        
        # 如果没有兵力在推演中，停止引擎
        if not self.selected_forces and self.running:
            self.stop()
    
    def _check_new_forces(self, forces: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """检查是否有新的兵力加入态势"""
        new_forces = []
        for force in forces:
            force_id = force['id']
            if force_id not in self.processed_forces:
                new_forces.append(force)
                self.processed_forces.add(force_id)
                # 为新兵力设置初始更新时间
                self.last_update_time[force_id] = time.time()
        return new_forces
    
    def _simulation_loop(self):
        """推演主循环"""
        # 新增：记录每个兵力的路径点索引和推演起始时间
        force_wp_idx = {}  # force_id -> 当前路径点索引
        force_start_time = {}  # force_id -> 推演起始时间
        while self.running:
            start_time = time.time()
            try:
                # 获取所有加入态势的虚拟兵力
                forces = db_manager.get_forces_in_situation()
                if not forces:
                    # 如果没有兵力，清空所有状态
                    self.processed_forces.clear()
                    self.last_update_time.clear()
                    self.selected_forces.clear()
                    # 休眠一段时间后继续
                    time.sleep(1.0)
                    continue
                
                # 只处理选择的兵力
                forces = [force for force in forces if force['id'] in self.selected_forces]
                if not forces:
                    time.sleep(1.0)
                    continue
                
                # 检查是否有新的兵力加入
                new_forces = self._check_new_forces(forces)
                if new_forces:
                    logger.info(f"检测到 {len(new_forces)} 个新兵力加入推演")
                
                # 当前时间
                current_time = datetime.now().isoformat()
                for force in forces:
                    force_id = force['id']
                    last_time = self.last_update_time.get(force_id, None)
                    
                    # 跳过静止不动的兵力, 但是发送一次
                    if force['speed'] < 0.01 and last_time is None:
                        continue

                    # 如果是第一次更新，设置当前时间为上次更新时间
                    if last_time is None:
                        self.last_update_time[force_id] = time.time()
                        continue
                    
                    # 计算时间差
                    time_delta = time.time() - last_time
                    
                    # 根据步进频率判断是否需要更新
                    if time_delta < (1.0 / self.step_frequency):
                        continue
                    
                    # 更新时间戳
                    self.last_update_time[force_id] = time.time()
                    
                    # 新增：路径点推演逻辑
                    waypoints = force.get('waypoints') or force.get('Waypoints')
                    duration = force.get('duration') or force.get('Duration')
                    if waypoints:
                        # 初始化路径点索引和起始时间
                        if force_id not in force_wp_idx:
                            force_wp_idx[force_id] = 0
                        if force_id not in force_start_time:
                            force_start_time[force_id] = time.time()
                        # 判断推演时长
                        elapsed = time.time() - force_start_time[force_id]
                        if duration and elapsed > duration:
                            # 推演时长已到，跳过
                            continue
                        # 步进推演
                        new_lon, new_lat, new_alt, wp_idx, done = step_along_waypoints(
                            force['lon'], force['lat'], force['altitude'], force['speed'], waypoints, time_delta, force_wp_idx[force_id]
                        )
                        force_wp_idx[force_id] = wp_idx
                        if done:
                            continue  # 已到终点
                        heading = force['heading']
                        # 若需要，自动更新heading为朝向下一个路径点
                        if wp_idx < len(waypoints):
                            from geo_utils import calculate_bearing
                            heading = calculate_bearing(new_lon, new_lat, waypoints[wp_idx]['Lon'], waypoints[wp_idx]['Lat'])
                        update = LocationUpdate(
                            Id=force_id,
                            Lon=new_lon,
                            Lat=new_lat,
                            Altitude=new_alt,
                            Heading=heading,
                            Speed=force['speed'],
                            Time=current_time
                        )
                    else:
                        # 计算新位置
                        new_lon, new_lat, new_altitude = calculate_next_position(
                            force['lon'],
                            force['lat'],
                            force['altitude'],
                            force['heading'],
                            force['speed'],
                            time_delta
                        )
                        update = LocationUpdate(
                            Id=force_id,
                            Lon=new_lon,
                            Lat=new_lat,
                            Altitude=new_altitude,
                            Heading=force['heading'],
                            Speed=force['speed'],
                            Time=current_time
                        )
                    # 更新数据库
                    db_manager.update_force_position(update)
                    
                    # 触发回调
                    for callback in self.position_update_callbacks:
                        try:
                            callback(update)
                        except Exception as e:
                            logger.error(f"位置更新回调异常: {str(e)}")
                
                # 计算循环耗时，调整休眠时间
                elapsed = time.time() - start_time
                sleep_time = max(0.01, SIMULATION_INTERVAL - elapsed)
                time.sleep(sleep_time)
                
            except Exception as e:
                logger.error(f"推演循环异常: {str(e)}")
                time.sleep(1.0)  # 发生异常时休眠1秒
    
    def get_status(self) -> Dict[str, Any]:
        """获取推演引擎状态"""
        forces_count = len(db_manager.get_forces_in_situation())
        return {
            "running": self.running,
            "forceCount": forces_count,
            "stepFrequency": self.step_frequency,
            "enableAgents": self.enable_agents,
            "lastUpdated": datetime.now().isoformat()
        }


# 创建推演引擎实例
simulation_engine = SimulationEngine()