"""
智能体包初始化文件
导入所有可用的智能体类型
"""

from agents.base_agent import BaseAgent, AgentFactory, agent_factory
# 导入所有智能体类型
from agents.patrol_agent import PatrolAgent

# 其他智能体类型可以在这里导入
# from agents.tracking_agent import TrackingAgent
# from agents.avoidance_agent import AvoidanceAgent
# from agents.formation_agent import FormationAgent 