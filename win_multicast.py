"""
Windows平台组播处理模块
用于处理Windows平台下UDP组播的特殊情况
"""
import socket
import struct
from loguru import logger

def setup_windows_multicast_socket(multicast_group, port):
    """
    创建Windows平台优化的组播套接字
    
    Args:
        multicast_group: 组播地址
        port: 组播端口
        
    Returns:
        socket: 配置好的套接字对象
    """
    try:
        # 创建UDP套接字
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        
        # 设置套接字选项
        # 允许端口重用
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        # 设置广播权限
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        # 设置TTL
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 32)
        
        # 设置组播发送接口
        # 使用通配地址0.0.0.0，让系统自动选择合适的接口
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, 
                        socket.inet_aton('0.0.0.0'))
        
        # 禁用组播环回
        # 这样本机发送的组播包不会被本机的接收者接收到
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 0)
        
        logger.info(f"Windows组播套接字配置成功，组播地址: {multicast_group}:{port}")
        return sock
        
    except Exception as e:
        logger.error(f"Windows组播套接字配置失败: {str(e)}")
        raise

def get_local_interfaces():
    """
    获取本机所有可用网络接口的IP地址
    
    Returns:
        list: IP地址列表
    """
    try:
        hostname = socket.gethostname()
        ip_list = socket.gethostbyname_ex(hostname)[2]
        logger.debug(f"本机网络接口: {ip_list}")
        return ip_list
    except Exception as e:
        logger.error(f"获取本机网络接口失败: {str(e)}")
        return ['127.0.0.1']  # 返回本地回环地址作为后备

def setup_windows_multicast_receiver(multicast_group, port):
    """
    创建Windows平台优化的组播接收器
    
    Args:
        multicast_group: 组播地址
        port: 组播端口
        
    Returns:
        socket: 配置好的接收套接字
    """
    try:
        # 创建UDP套接字
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        
        # 设置套接字选项
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        # 绑定到指定端口
        sock.bind(('', port))
        
        # 加入组播组
        # 尝试在所有网络接口上加入组播组
        interfaces = get_local_interfaces()
        joined = False
        
        for ip in interfaces:
            try:
                mreq = struct.pack('4s4s', socket.inet_aton(multicast_group), socket.inet_aton(ip))
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
                logger.debug(f"在接口 {ip} 上加入组播组 {multicast_group} 成功")
                joined = True
            except Exception as e:
                logger.debug(f"在接口 {ip} 上加入组播组失败: {str(e)}")
        
        # 如果所有接口都失败，尝试使用INADDR_ANY
        if not joined:
            try:
                mreq = struct.pack('4sl', socket.inet_aton(multicast_group), socket.INADDR_ANY)
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
                logger.debug(f"使用INADDR_ANY加入组播组 {multicast_group} 成功")
                joined = True
            except Exception as e:
                logger.error(f"使用INADDR_ANY加入组播组失败: {str(e)}")
        
        if not joined:
            raise RuntimeError("无法在任何接口上加入组播组")
        
        logger.info(f"Windows组播接收器配置成功，组播地址: {multicast_group}:{port}")
        return sock
        
    except Exception as e:
        logger.error(f"Windows组播接收器配置失败: {str(e)}")
        raise 