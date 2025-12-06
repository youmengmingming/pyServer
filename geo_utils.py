"""
地理位置计算工具
用于虚拟兵力位置的推演计算
"""
import math
from typing import Tuple
from config import EARTH_RADIUS
from loguru import logger


def calculate_next_position(
    lon: float, 
    lat: float, 
    altitude: float,
    heading: float, 
    speed: float, 
    time_delta: float
) -> Tuple[float, float, float]:
    """
    根据当前位置、航向、航速和时间间隔计算下一个位置
    
    参数:
        lon: 当前经度(度)
        lat: 当前纬度(度)
        altitude: 当前高度/深度(米)
        heading: 航向(度)，0表示正北，顺时针增加
        speed: 速度(kn) [1海里 = 1852m]  [m/s = x节 * 1852 /3600]
        time_delta: 时间间隔(秒)
        
    返回:
        (新经度, 新纬度, 新高度)
    """
    # 计算移动距离(米)
    distance = (speed * 1852) / 3600 * time_delta
    
    # 如果没有移动，直接返回原位置
    if distance < 0.1:  # 小于0.1米视为静止
        return lon, lat, altitude
    
    # 将经纬度转换为弧度
    lon_rad = math.radians(lon)
    lat_rad = math.radians(lat)
    heading_rad = math.radians(heading)
    
    # 计算纬度变化
    delta_lat = distance * math.cos(heading_rad) / EARTH_RADIUS
    
    # 计算新纬度（弧度）
    new_lat_rad = lat_rad + delta_lat
    
    # 计算经度变化（需要考虑纬度的余弦校正）
    delta_lon = distance * math.sin(heading_rad) / (EARTH_RADIUS * math.cos(lat_rad))
    
    # 计算新经度（弧度）
    new_lon_rad = lon_rad + delta_lon
    
    # 将弧度转换回度
    new_lon = math.degrees(new_lon_rad)
    new_lat = math.degrees(new_lat_rad)
    
    # 纠正超出范围的经纬度
    new_lon = (new_lon + 180) % 360 - 180  # 确保在 -180 到 180 之间
    new_lat = max(-90, min(90, new_lat))   # 确保在 -90 到 90 之间
    
    return new_lon, new_lat, altitude


def calculate_distance(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """
    计算两点之间的球面距离(米)
    使用haversine公式计算
    """
    # 转换为弧度
    lon1_rad = math.radians(lon1)
    lat1_rad = math.radians(lat1)
    lon2_rad = math.radians(lon2)
    lat2_rad = math.radians(lat2)
    
    # haversine公式
    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    distance = EARTH_RADIUS * c
    
    return distance


def calculate_bearing(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """
    计算从点1到点2的方位角(度)
    方位角为0表示正北，顺时针增加
    """
    # 转换为弧度
    lon1_rad = math.radians(lon1)
    lat1_rad = math.radians(lat1)
    lon2_rad = math.radians(lon2)
    lat2_rad = math.radians(lat2)
    
    # 计算方位角
    y = math.sin(lon2_rad - lon1_rad) * math.cos(lat2_rad)
    x = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(lon2_rad - lon1_rad)
    bearing_rad = math.atan2(y, x)
    
    # 转换为度并调整为0-360范围
    bearing = math.degrees(bearing_rad)
    bearing = (bearing + 360) % 360
    
    return bearing 