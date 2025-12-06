"""
UDP组播接收测试工具
用于测试接收虚拟兵力位置更新数据
"""
import socket
import struct
import json
import sys
import time
from datetime import datetime

# 从配置文件导入（如果可用）
try:
    from config import MULTICAST_GROUP, MULTICAST_PORT
except ImportError:
    # 默认配置
    MULTICAST_GROUP = "234.100.100.21"
    MULTICAST_PORT = 15000

def create_multicast_receiver():
    """创建UDP组播接收器"""
    # 创建UDP套接字
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    
    # 允许端口重用
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # 绑定到指定端口
    sock.bind(('', MULTICAST_PORT))
    
    # 告诉内核加入组播组
    mreq = struct.pack('4sl', socket.inet_aton(MULTICAST_GROUP), socket.INADDR_ANY)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
    
    return sock

def main():
    """主函数"""
    print(f"启动UDP组播接收器，监听组播地址: {MULTICAST_GROUP}:{MULTICAST_PORT}")
    print("按Ctrl+C退出\n")
    
    # 创建接收器
    sock = create_multicast_receiver()
    sock.settimeout(1.0)  # 设置超时，以便能检查中断
    
    # 接收计数
    count = 0
    start_time = time.time()
    
    try:
        while True:
            try:
                # 接收数据
                data, addr = sock.recvfrom(1024)
                
                # 检查数据长度是否足够包含表头
                if len(data) < 4:
                    print(f"收到数据长度不足: {len(data)} 字节")
                    continue
                
                # 解析表头
                header = struct.unpack('>I', data[:4])[0]
                if header != 0x99999999:
                    print(f"收到无效表头: 0x{header:08X}")
                    continue
                
                # 解析JSON数据
                try:
                    json_data = data[4:].decode('utf-8')
                    location_update = json.loads(json_data)
                    count += 1
                    
                    # 打印数据
                    print(f"收到来自 {addr} 的位置更新:")
                    print(f"  ID: {location_update.get('Id')}")
                    print(f"  位置: ({location_update.get('Lon')}, {location_update.get('Lat')})")
                    print(f"  时间: {datetime.fromtimestamp(location_update.get('Time'))}")
                    print(f"  速度: {location_update.get('Speed')} 航向: {location_update.get('Heading')}")
                    print(f"  已接收 {count} 条数据，运行 {int(time.time() - start_time)} 秒\n")
                    
                except json.JSONDecodeError:
                    print(f"JSON解析失败: {json_data}")
                except UnicodeDecodeError:
                    print(f"数据解码失败: {data[4:]}")
            
            except socket.timeout:
                # 超时，继续循环
                pass
            
    except KeyboardInterrupt:
        print("\n用户中断，退出程序")
    finally:
        # 关闭套接字
        sock.close()
        print(f"总共接收到 {count} 条位置更新数据")

if __name__ == "__main__":
    main() 