"""
UDP组播测试工具
用于测试组播发送和接收功能
"""
import socket
import struct
import json
import sys
import time
import platform
import argparse
from datetime import datetime

# 默认配置
DEFAULT_MULTICAST_GROUP = "239.255.0.1"
DEFAULT_MULTICAST_PORT = 5555

# 根据平台判断是否使用Windows专用模块
is_windows = platform.system() == "Windows"
if is_windows:
    try:
        from win_multicast import setup_windows_multicast_socket, setup_windows_multicast_receiver
        print("已导入Windows平台组播优化模块")
        windows_module_available = True
    except ImportError:
        print("Windows平台组播优化模块导入失败，将使用通用组播模式")
        windows_module_available = False
else:
    windows_module_available = False

def create_multicast_sender(multicast_group, port):
    """创建UDP组播发送器"""
    if is_windows and windows_module_available:
        # 使用Windows优化模块
        try:
            return setup_windows_multicast_socket(multicast_group, port)
        except Exception as e:
            print(f"使用Windows优化组播套接字失败: {str(e)}，将使用通用方式")
    
    # 通用方式
    # 创建UDP套接字
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    
    # 设置SO_REUSEADDR选项
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # 在Windows平台上，设置SO_BROADCAST
    if is_windows:
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception as e:
            print(f"设置SO_BROADCAST选项失败: {str(e)}")
    
    # 设置TTL
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 32)
    
    # 设置组播发送接口
    try:
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, 
                        socket.inet_aton("0.0.0.0"))
    except Exception as e:
        print(f"设置组播接口失败: {str(e)}")
    
    return sock

def create_multicast_receiver(multicast_group, port):
    """创建UDP组播接收器"""
    if is_windows and windows_module_available:
        # 使用Windows优化模块
        try:
            return setup_windows_multicast_receiver(multicast_group, port)
        except Exception as e:
            print(f"使用Windows优化组播接收套接字失败: {str(e)}，将使用通用方式")
    
    # 通用方式
    # 创建UDP套接字
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    
    # 允许端口重用
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # 在Windows平台上，设置SO_BROADCAST
    if is_windows:
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception as e:
            print(f"设置SO_BROADCAST选项失败: {str(e)}")
    
    # 绑定到指定端口
    sock.bind(('', port))
    
    # 告诉内核加入组播组
    try:
        mreq = struct.pack('4sl', socket.inet_aton(multicast_group), socket.INADDR_ANY)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
    except Exception as e:
        print(f"加入组播组失败: {str(e)}")
        raise
    
    return sock

def send_test_data(sock, multicast_group, port, count=10, interval=1.0):
    """发送测试数据"""
    print(f"开始发送测试数据到 {multicast_group}:{port}")
    print(f"平台: {platform.system()}, 使用Windows优化: {is_windows and windows_module_available}")
    
    for i in range(count):
        # 创建测试数据
        test_data = {
            "Id": 1000 + i,
            "Lon": 120.0 + i * 0.01,
            "Lat": 30.0 + i * 0.01,
            "Altitude": 0,
            "Heading": 90,
            "Speed": 10,
            "Time": datetime.now().isoformat()
        }
        
        # 转换为JSON
        json_data = json.dumps(test_data).encode('utf-8')
        
        # 发送数据
        sock.sendto(json_data, (multicast_group, port))
        
        print(f"已发送测试数据 {i+1}/{count}: ID={test_data['Id']}")
        
        # 等待间隔
        time.sleep(interval)
    
    print(f"测试数据发送完成，共 {count} 条")

def receive_test_data(sock, timeout=30):
    """接收测试数据"""
    print(f"开始接收测试数据，超时 {timeout} 秒")
    print(f"平台: {platform.system()}, 使用Windows优化: {is_windows and windows_module_available}")
    print("按Ctrl+C退出\n")
    
    # 设置超时
    sock.settimeout(1.0)
    
    # 接收计数
    count = 0
    start_time = time.time()
    
    try:
        while time.time() - start_time < timeout:
            try:
                # 接收数据
                data, addr = sock.recvfrom(1024)
                
                # 解析JSON数据
                try:
                    location_update = json.loads(data.decode('utf-8'))
                    count += 1
                    
                    # 打印数据
                    print(f"收到来自 {addr} 的位置更新:")
                    print(f"  ID: {location_update.get('Id')}")
                    print(f"  位置: ({location_update.get('Lon')}, {location_update.get('Lat')})")
                    print(f"  时间: {location_update.get('Time')}")
                    print(f"  速度: {location_update.get('Speed')} 航向: {location_update.get('Heading')}")
                    print(f"  已接收 {count} 条数据\n")
                    
                except json.JSONDecodeError:
                    print(f"收到非JSON格式数据: {data}")
            
            except socket.timeout:
                # 超时，继续循环
                sys.stdout.write(".")
                sys.stdout.flush()
            
    except KeyboardInterrupt:
        print("\n用户中断，退出接收")
    
    print(f"接收结束，共接收到 {count} 条数据")
    return count

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="UDP组播测试工具")
    parser.add_argument("--mode", choices=["send", "receive"], required=True, help="运行模式：发送或接收")
    parser.add_argument("--group", default=DEFAULT_MULTICAST_GROUP, help=f"组播地址，默认：{DEFAULT_MULTICAST_GROUP}")
    parser.add_argument("--port", type=int, default=DEFAULT_MULTICAST_PORT, help=f"组播端口，默认：{DEFAULT_MULTICAST_PORT}")
    parser.add_argument("--count", type=int, default=10, help="发送模式下的消息数量，默认：10")
    parser.add_argument("--interval", type=float, default=1.0, help="发送模式下的消息间隔（秒），默认：1.0")
    parser.add_argument("--timeout", type=int, default=30, help="接收模式下的超时时间（秒），默认：30")
    
    args = parser.parse_args()
    
    # 打印启动信息
    print(f"UDP组播测试工具 - {args.mode.upper()}模式")
    print(f"组播地址: {args.group}:{args.port}")
    
    if args.mode == "send":
        # 发送模式
        print(f"将发送 {args.count} 条测试消息，间隔 {args.interval} 秒")
        sock = create_multicast_sender(args.group, args.port)
        send_test_data(sock, args.group, args.port, args.count, args.interval)
        sock.close()
    
    elif args.mode == "receive":
        # 接收模式
        print(f"等待接收测试消息，超时 {args.timeout} 秒")
        sock = create_multicast_receiver(args.group, args.port)
        receive_test_data(sock, args.timeout)
        sock.close()

if __name__ == "__main__":
    main() 