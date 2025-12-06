"""
数据模型定义
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class VirtualForce(BaseModel):
    """虚拟兵力模型"""
    Id: int
    Country: int
    ShipNumber: str
    ShipName: str
    Type: int
    CJM: int # 新增：军民标志位 0、不明 1、军用 2、民用
    Attr: int
    Lon: float
    Lat: float
    Speed: float
    Heading: float
    Altitude: float
    Time: str
    Virtual: bool = True
    in_situation: bool = False
    Waypoints: Optional[List[dict]] = None  # 新增：路径点
    Duration: Optional[float] = None        # 新增：推演时长（秒）
    EntityParams: Optional[dict] = None     # 新增：实体相关参数


class LocationUpdate(BaseModel):
    """位置更新模型"""
    Id: int
    Lon: float
    Lat: float
    Altitude: float
    Heading: float
    Speed: float
    Time: str


class SimulationConfig(BaseModel):
    """推演配置模型"""
    stepFrequency: float = 1.0
    enableAgents: bool = False


class AddToSituationRequest(BaseModel):
    """加入态势请求模型"""
    ids: List[int]


class SimulationStatus(BaseModel):
    """推演状态模型"""
    running: bool
    forceCount: int
    stepFrequency: float
    enableAgents: bool
    lastUpdated: str


class ApiResponse(BaseModel):
    """API响应模型"""
    success: bool = True
    message: str = "操作成功"
    data: Optional[dict] = None


def db_to_model(db_dict: dict) -> VirtualForce:
    """将数据库结果转换为VirtualForce模型"""
    return VirtualForce(
        Id=db_dict['id'],
        Country=db_dict['country'],
        ShipNumber=db_dict['ship_number'],
        ShipName=db_dict['ship_name'],
        Type=db_dict['type'],
        CJM=db_dict['cjm'],
        Attr=db_dict['attr'],
        Lon=db_dict['lon'],
        Lat=db_dict['lat'],
        Speed=db_dict['speed'],
        Heading=db_dict['heading'],
        Altitude=db_dict['altitude'],
        Time=db_dict['time'],
        Virtual=bool(db_dict['virtual']),
        in_situation=bool(db_dict['in_situation']),
        Waypoints=db_dict.get('waypoints'),  # 新增：路径点
        Duration=db_dict.get('duration'),    # 新增：推演时长（秒）
        EntityParams=db_dict.get('entity_params')  # 新增：实体相关参数
    )


def model_to_db(model: VirtualForce) -> dict:
    """将VirtualForce模型转换为数据库字典"""
    return {
        'id': model.Id,
        'country': model.Country,
        'ship_number': model.ShipNumber,
        'ship_name': model.ShipName,
        'type': model.Type,
        'cjm': model.CJM,
        'attr': model.Attr,
        'lon': model.Lon,
        'lat': model.Lat,
        'speed': model.Speed,
        'heading': model.Heading,
        'altitude': model.Altitude,
        'time': model.Time,
        'virtual': model.Virtual,
        'in_situation': model.in_situation,
        'waypoints': model.Waypoints,  # 新增：路径点
        'duration': model.Duration,    # 新增：推演时长（秒）
        'entity_params': model.EntityParams  # 新增：实体相关参数
    }