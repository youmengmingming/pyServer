"""
路径点推演工具
"""
from typing import List, Tuple, Optional
from geo_utils import calculate_distance, calculate_bearing, calculate_next_position


def step_along_waypoints(
    lon: float,
    lat: float,
    altitude: float,
    speed: float,
    waypoints: List[dict],
    time_delta: float,
    current_wp_idx: int = 0
) -> Tuple[float, float, float, int, bool]:
    """
    沿路径点步进推演，返回新位置、下一个路径点索引、是否到达终点
    """
    if not waypoints or current_wp_idx >= len(waypoints):
        return lon, lat, altitude, current_wp_idx, True

    wp = waypoints[current_wp_idx]
    wp_lon = wp['Lon']
    wp_lat = wp['Lat']
    dist_to_wp = calculate_distance(lon, lat, wp_lon, wp_lat)
    if dist_to_wp < 1.0:
        # 已到达当前路径点，切换到下一个
        current_wp_idx += 1
        if current_wp_idx >= len(waypoints):
            return wp_lon, wp_lat, altitude, current_wp_idx, True
        wp = waypoints[current_wp_idx]
        wp_lon = wp['Lon']
        wp_lat = wp['Lat']
        dist_to_wp = calculate_distance(lon, lat, wp_lon, wp_lat)

    # 计算朝向路径点的航向
    heading = calculate_bearing(lon, lat, wp_lon, wp_lat)
    # 计算本步可移动距离
    move_dist = (speed * 1852) / 3600 * time_delta
    if move_dist >= dist_to_wp:
        # 本步可到达路径点
        lon, lat = wp_lon, wp_lat
        current_wp_idx += 1
        done = current_wp_idx >= len(waypoints)
        return lon, lat, altitude, current_wp_idx, done
    else:
        # 沿航向推进
        new_lon, new_lat, new_alt = calculate_next_position(lon, lat, altitude, heading, speed, time_delta)
        return new_lon, new_lat, new_alt, current_wp_idx, False
