"""
智能体基类模块
定义所有智能体的共同接口和基础功能
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime


class BaseAgent(ABC):
    """
    智能体基类
    所有具体智能体都应继承此类并实现其抽象方法
    """
    
    def __init__(self, force_id: int, params: Dict[str, Any] = None):
        """
        初始化智能体
        
        Args:
            force_id: 控制的虚拟兵力ID
            params: 智能体参数，可以包含特定智能体需要的配置
        """
        self.force_id = force_id
        self.params = params or {}
        self.active = False
        self.last_update_time = datetime.now()
        self.state = {}  # 智能体内部状态
    
    @abstractmethod
    def update(self, force_data: Dict[str, Any], environment: Dict[str, Any]) -> Dict[str, Any]:
        """
        更新智能体逻辑，计算新的控制参数
        
        Args:
            force_data: 虚拟兵力当前数据
            environment: 环境信息，包括其他兵力、地形等
            
        Returns:
            包含更新后参数的字典，如航向、航速等
        """
        pass
    
    def activate(self):
        """激活智能体"""
        self.active = True
    
    def deactivate(self):
        """停用智能体"""
        self.active = False
    
    def is_active(self) -> bool:
        """获取智能体当前是否活跃"""
        return self.active
    
    def set_param(self, key: str, value: Any):
        """设置智能体参数"""
        self.params[key] = value
    
    def get_param(self, key: str, default: Any = None) -> Any:
        """获取智能体参数"""
        return self.params.get(key, default)
    
    def get_force_id(self) -> int:
        """获取智能体控制的虚拟兵力ID"""
        return self.force_id
    
    def to_dict(self) -> Dict[str, Any]:
        """将智能体转换为字典表示"""
        return {
            "force_id": self.force_id,
            "type": self.__class__.__name__,
            "active": self.active,
            "params": self.params,
            "state": self.state,
            "last_update": self.last_update_time.isoformat()
        }


class AgentFactory:
    """
    智能体工厂类
    用于创建和管理不同类型的智能体
    """
    
    def __init__(self):
        """初始化智能体工厂"""
        self.agent_classes = {}  # 存储智能体类型名称与类的映射
        self.agents = {}  # 存储已创建的智能体，键为force_id
    
    def register(self, agent_type: str, agent_class):
        """注册智能体类型"""
        self.agent_classes[agent_type] = agent_class
    
    def create_agent(self, agent_type: str, force_id: int, params: Dict[str, Any] = None) -> Optional[BaseAgent]:
        """
        创建智能体实例
        
        Args:
            agent_type: 智能体类型
            force_id: 控制的虚拟兵力ID
            params: 智能体参数
            
        Returns:
            创建的智能体实例，如果类型不存在则返回None
        """
        if agent_type not in self.agent_classes:
            return None
        
        agent = self.agent_classes[agent_type](force_id, params)
        self.agents[force_id] = agent
        return agent
    
    def get_agent(self, force_id: int) -> Optional[BaseAgent]:
        """获取指定兵力ID的智能体"""
        return self.agents.get(force_id)
    
    def remove_agent(self, force_id: int) -> bool:
        """移除智能体"""
        if force_id in self.agents:
            del self.agents[force_id]
            return True
        return False
    
    def get_all_agents(self) -> List[BaseAgent]:
        """获取所有智能体"""
        return list(self.agents.values())


# 创建全局智能体工厂实例
agent_factory = AgentFactory() 