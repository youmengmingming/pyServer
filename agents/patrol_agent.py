"""
巡逻智能体模块
实现简单的区域巡逻行为
"""
import math
import random
from typing import Dict, Any, List, Tuple
from datetime import datetime

from agents.base_agent import BaseAgent, agent_factory
from geo_utils import calculate_distance, calculate_bearing


class PatrolAgent(BaseAgent):
    """
    巡逻智能体
    在指定的区域内按照设定的路径点进行巡逻
    """
    
    def __init__(self, force_id: int, params: Dict[str, Any] = None):
        """
        初始化巡逻智能体
        
        Args:
            force_id: 虚拟兵力ID
            params: 参数字典，可包含以下键：
                waypoints: 巡逻路径点列表，每个点是(lon, lat)元组
                radius: 到达半径(米)，默认100米
                default_speed: 默认巡逻速度(米/秒)，默认5米/秒
                patrol_mode: 巡逻模式，"cycle"(循环)或"random"(随机)，默认"cycle"
        """
        super().__init__(force_id, params)
        
        # 设置默认参数
        if 'waypoints' not in self.params:
            self.params['waypoints'] = []
        
        if 'radius' not in self.params:
            self.params['radius'] = 100.0  # 米
            
        if 'default_speed' not in self.params:
            self.params['default_speed'] = 5.0  # 米/秒
            
        if 'patrol_mode' not in self.params:
            self.params['patrol_mode'] = "cycle"  # 循环模式
        
        # 初始化状态
        self.state = {
            "current_waypoint_index": 0,
            "reached_waypoints": 0,
            "total_distance": 0.0,
            "patrol_started": datetime.now().isoformat()
        }
    
    def update(self, force_data: Dict[str, Any], environment: Dict[str, Any]) -> Dict[str, Any]:
        """
        更新巡逻智能体，计算新的航向和速度
        
        Args:
            force_data: 虚拟兵力当前数据
            environment: 环境信息
            
        Returns:
            包含新航向和速度的字典
        """
        waypoints = self.params['waypoints']
        
        # 如果没有路径点，保持当前状态
        if not waypoints:
            return {"heading": force_data['heading'], "speed": 0}
        
        # 获取当前位置
        current_lon = force_data['lon']
        current_lat = force_data['lat']
        
        # 获取当前目标路径点
        waypoint_index = self.state['current_waypoint_index'] % len(waypoints)
        target_lon, target_lat = waypoints[waypoint_index]
        
        # 计算与目标的距离
        distance = calculate_distance(current_lon, current_lat, target_lon, target_lat)
        
        # 如果已到达目标点范围内
        if distance <= self.params['radius']:
            # 更新状态
            self.state['reached_waypoints'] += 1
            self.state['total_distance'] += distance
            
            # 根据巡逻模式选择下一个路径点
            if self.params['patrol_mode'] == "random":
                # 随机选择下一个路径点
                next_index = random.randint(0, len(waypoints) - 1)
                while next_index == waypoint_index and len(waypoints) > 1:
                    next_index = random.randint(0, len(waypoints) - 1)
                self.state['current_waypoint_index'] = next_index
            else:
                # 循环模式，前进到下一个路径点
                self.state['current_waypoint_index'] = (waypoint_index + 1) % len(waypoints)
            
            # 获取新的目标路径点
            waypoint_index = self.state['current_waypoint_index']
            target_lon, target_lat = waypoints[waypoint_index]
        
        # 计算前往目标点的方位角
        bearing = calculate_bearing(current_lon, current_lat, target_lon, target_lat)
        
        # 决定速度 - 可以根据距离调整，近距离减速
        speed = self.params['default_speed']
        if distance < self.params['radius'] * 3:  # 接近目标点时减速
            speed = max(1.0, speed * (distance / (self.params['radius'] * 3)))
        
        # 更新上次更新时间
        self.last_update_time = datetime.now()
        
        return {
            "heading": bearing,
            "speed": speed
        }
    
    def add_waypoint(self, lon: float, lat: float):
        """添加巡逻路径点"""
        self.params['waypoints'].append((lon, lat))
    
    def clear_waypoints(self):
        """清空所有路径点"""
        self.params['waypoints'] = []
        self.state['current_waypoint_index'] = 0
        self.state['reached_waypoints'] = 0


# 注册智能体类型
agent_factory.register("patrol", PatrolAgent) 