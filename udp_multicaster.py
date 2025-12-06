"""
UDP组播发送器
用于将位置更新数据通过UDP组播发送
"""
import socket
import json
import struct
import platform
import time
from typing import Dict, Any
from loguru import logger

from models import LocationUpdate, VirtualForce
from db_manager import db_manager

# 根据平台判断是否需要导入Windows专用模块
is_windows = platform.system() == "Windows"
if is_windows:
    try:
        from win_multicast import setup_windows_multicast_socket
        logger.info("已导入Windows平台组播优化模块")
    except ImportError:
        logger.warning("Windows平台组播优化模块导入失败，将使用通用组播模式")
        is_windows = False


class UDPMulticaster:
    """UDP组播发送器类"""
    
    def __init__(self, multicast_group: str, port: int):
        """初始化UDP组播发送器
        
        Args:
            multicast_group: 组播地址
            port: 组播端口
        """
        self.multicast_group = multicast_group
        self.port = port
        
        # 根据平台选择合适的套接字初始化方式
        if is_windows:
            try:
                # 使用Windows专用组播模块
                self.socket = setup_windows_multicast_socket(multicast_group, port)
                logger.info(f"使用Windows优化的组播套接字，组播地址: {multicast_group}:{port}")
            except Exception as e:
                logger.error(f"Windows组播套接字初始化失败: {str(e)}，将使用通用组播方式")
                self._init_generic_socket()
        else:
            # 使用通用组播初始化方式
            self._init_generic_socket()
                
        logger.info(f"UDP组播发送器已初始化，组播地址: {multicast_group}:{port}, 平台: {platform.system()}")
    
    def _init_generic_socket(self):
        """初始化通用组播套接字"""
        # 创建UDP套接字
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        
        # 设置SO_REUSEADDR选项，允许端口重用
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        # 在Windows平台上，需要设置SO_BROADCAST
        if platform.system() == "Windows":
            try:
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            except Exception as e:
                logger.warning(f"设置SO_BROADCAST选项失败: {str(e)}")
        
        # 设置组播TTL
        try:
            self.socket.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        except Exception as e:
            logger.warning(f"设置IP_MULTICAST_TTL失败: {str(e)}")
        
        # 设置组播接口
        try:
            self.socket.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, 
                                  socket.inet_aton("0.0.0.0"))
        except Exception as e:
            logger.warning(f"设置组播接口失败: {str(e)}")
    
    def send_location_update(self, update: LocationUpdate):
        """发送位置更新数据
        
        Args:
            update: 位置更新数据
        """
        try:
            # 获取完整的虚拟兵力信息
            force_data = db_manager.get_virtual_force(update.Id)
            if not force_data:
                logger.error(f"找不到ID为 {update.Id} 的虚拟兵力")
                return
            
            # 转换为VirtualForce模型
            force = VirtualForce(
                Id=force_data['id'],
                Country=force_data['country'],
                ShipNumber=force_data['ship_number'],
                ShipName=force_data['ship_name'],
                Type=force_data['type'],
                Attr=force_data['attr'],
                Lon=update.Lon,
                Lat=update.Lat,
                Speed=update.Speed,
                Heading=update.Heading,
                Altitude=update.Altitude,
                Time=update.Time,
                Virtual=bool(force_data['virtual']),
                in_situation=bool(force_data['in_situation'])
            )
            
            # 转换为JSON格式
            data = force.dict()
            # 将时间转换为时间戳
            data['Time'] = int(time.time())
            json_data = json.dumps(data).encode('utf-8')
            
            # 添加表头0x999999
            header = struct.pack('>I', 0x99999999)
            packet = header + json_data
            
            # 发送数据
            self.socket.sendto(packet, (self.multicast_group, self.port))
            logger.debug(f"已发送位置更新, ID: {update.Id}, 位置: ({update.Lon}, {update.Lat})")
        except Exception as e:
            logger.error(f"发送位置更新异常: {str(e)}")
            # 尝试重新初始化套接字
            try:
                self.close()
                if is_windows:
                    self.socket = setup_windows_multicast_socket(self.multicast_group, self.port)
                else:
                    self._init_generic_socket()
                logger.info("UDP组播套接字已重新初始化")
            except Exception as ex:
                logger.error(f"重新初始化UDP组播套接字失败: {str(ex)}")

    def close(self):
        """关闭套接字"""
        if hasattr(self, 'socket'):
            try:
                self.socket.close()
                logger.debug("UDP组播发送器已关闭")
            except Exception as e:
                logger.warning(f"关闭UDP组播套接字异常: {str(e)}")


# 创建UDP组播发送器实例
udp_multicaster = None 