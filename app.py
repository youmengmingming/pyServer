"""
虚拟兵力推演服务器主程序
提供Web API接口和UDP组播实时通信
"""
import os
import sys
from datetime import datetime
from typing import Dict, List, Any
from pathlib import Path

from flask import Flask, request, jsonify, render_template
from loguru import logger

import config
from models import VirtualForce, LocationUpdate, SimulationConfig, AddToSituationRequest, db_to_model
from db_manager import db_manager
from simulation_engine import simulation_engine
from geo_utils import calculate_next_position
from agents.base_agent import agent_factory
from udp_multicaster import UDPMulticaster, udp_multicaster

# 配置日志
logger.remove()  # 移除默认的处理器
logger.add(sys.stderr, level=config.LOG_LEVEL)  # 添加标准错误输出处理器
logger.add(config.LOG_FILE, rotation="10 MB", level=config.LOG_LEVEL)  # 添加文件处理器

# 创建Flask应用
app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(24).hex()

# 移除SocketIO实例，改为使用Flask应用

# 初始化UDP组播发送器
def init_multicaster():
    """初始化UDP组播发送器"""
    global udp_multicaster
    if config.MULTICAST_ENABLED:
        try:
            if udp_multicaster is not None:
                try:
                    udp_multicaster.close()
                except Exception as e:
                    logger.warning(f"关闭现有组播发送器异常: {str(e)}")
            
            udp_multicaster = UDPMulticaster(config.MULTICAST_GROUP, config.MULTICAST_PORT)
            logger.info(f"UDP组播已启用，组播地址: {config.MULTICAST_GROUP}:{config.MULTICAST_PORT}")
            return True
        except Exception as e:
            logger.error(f"初始化UDP组播发送器异常: {str(e)}")
            udp_multicaster = None
            return False
    else:
        udp_multicaster = None
        logger.info("UDP组播已禁用")
        return False


# 添加位置更新回调
def on_position_update(update: LocationUpdate):
    """位置更新回调，通过UDP组播和WebSocket发送位置更新信息"""
    global udp_multicaster
    
    # 创建发送用的字典，将时间转换为时间戳
    send_data = update.dict()
    send_data['Time'] = int(datetime.now().timestamp())  # 转换为秒级时间戳
    
    # 通过UDP组播发送
    if udp_multicaster is None and config.MULTICAST_ENABLED:
        # 如果组播发送器不存在但配置为启用，尝试初始化
        init_multicaster()
    
    if udp_multicaster:
        try:
            # 使用转换后的数据发送
            udp_multicaster.send_location_update(LocationUpdate(**send_data))
        except Exception as e:
            logger.error(f"通过UDP组播发送位置更新异常: {str(e)}")
            # 尝试重新初始化组播发送器
            init_multicaster()
    
    # 移除WebSocket发送代码，仅保留UDP组播功能
        
    logger.debug(f"发送位置更新, ID: {update.Id}, 位置: ({update.Lon}, {update.Lat})")


# 注册位置更新回调
simulation_engine.add_position_update_callback(on_position_update)


@app.route('/')
def welcome():
    # 渲染模板并返回 HTML
    return render_template(
        'index.html'
    )

@app.route('/vfapi')
def index():
    """首页"""
    return jsonify({
        "name": "simulation server",
        "version": "1.0.0",
        "status": "running" if simulation_engine.running else "ready",
        "api_base": "/vfapi",
        "multicast_enabled": config.MULTICAST_ENABLED,
        "multicast_group": config.MULTICAST_GROUP if config.MULTICAST_ENABLED else None,
        "multicast_port": config.MULTICAST_PORT if config.MULTICAST_ENABLED else None
    })

# 新增接口：返回服务器当前时间戳（秒级）
@app.route('/get-server-time')
def get_server_time():
    return str(datetime.now()) 

@app.route('/vfapi/virtualForce/create', methods=['POST'])
def create_virtual_force():
    """创建虚拟兵力，支持waypoints、duration、entityParams"""
    try:
        data = request.json
        # 兼容waypoints/duration/entityParams
        force = VirtualForce(**data)
        success = db_manager.create_virtual_force(force)
        if success:
            return jsonify({
                "success": True,
                "message": "虚拟兵力创建成功",
                "data": force.dict()
            })
        else:
            return jsonify({
                "success": False,
                "message": f"虚拟兵力创建失败，ID {force.Id} 可能已存在"
            }), 400
    except Exception as e:
        logger.exception(f"创建虚拟兵力异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/virtualForce/list', methods=['GET'])
def list_virtual_forces():
    """获取所有虚拟兵力"""
    try:
        forces = db_manager.get_all_virtual_forces()
        return jsonify(forces)
    except Exception as e:
        logger.exception(f"获取虚拟兵力列表异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/virtualForce/get/<int:force_id>', methods=['GET'])
def get_virtual_force(force_id):
    """获取单个虚拟兵力"""
    try:
        force = db_manager.get_virtual_force(force_id)
        if force:
            return jsonify(force)
        else:
            return jsonify({
                "success": False,
                "message": f"找不到 ID 为 {force_id} 的虚拟兵力"
            }), 404
    except Exception as e:
        logger.exception(f"获取虚拟兵力异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/virtualForce/delete/<int:force_id>', methods=['DELETE'])
def delete_virtual_force(force_id):
    """删除虚拟兵力"""
    try:
        success = db_manager.delete_virtual_force(force_id)
        if success:
            return jsonify({
                "success": True,
                "message": f"虚拟兵力 {force_id} 已删除"
            })
        else:
            return jsonify({
                "success": False,
                "message": f"删除虚拟兵力 {force_id} 失败"
            }), 404
    except Exception as e:
        logger.exception(f"删除虚拟兵力异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/virtualForce/batchDelete', methods=['POST'])
def batch_delete_virtual_forces():
    """批量删除虚拟兵力"""
    try:
        data = request.json
        if not data or 'ids' not in data or not isinstance(data['ids'], list):
            return jsonify({
                "success": False,
                "message": "请求格式错误，缺少ids字段或格式不正确"
            }), 400
        
        deleted_count = db_manager.batch_delete_virtual_forces(data['ids'])
        
        return jsonify({
            "success": True,
            "message": f"已删除 {deleted_count} 个虚拟兵力",
            "data": {"deleted_count": deleted_count}
        })
    except Exception as e:
        logger.exception(f"批量删除虚拟兵力异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/situation/addVirtualForce', methods=['POST'])
def add_to_situation():
    """将虚拟兵力加入态势"""
    try:
        data = request.json
        request_model = AddToSituationRequest(**data)
        
        # 加入态势
        added_count = db_manager.add_to_situation(request_model.ids)
        
        # 确保推演引擎在运行
        if not simulation_engine.running and added_count > 0:
            simulation_engine.start()
            
            # 确保组播已初始化
            if config.MULTICAST_ENABLED and udp_multicaster is None:
                success = init_multicaster()
                if not success:
                    logger.warning("加入态势后初始化组播发送器失败")
        
        # 添加选择的兵力到推演
        simulation_engine.add_selected_forces(request_model.ids)
        
        return jsonify({
            "success": True,
            "message": f"已将 {added_count} 个虚拟兵力加入态势并开始推演",
            "data": {"added_count": added_count}
        })
    except Exception as e:
        logger.exception(f"加入态势异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/situation/removeVirtualForce', methods=['POST'])
def remove_from_situation():
    """将虚拟兵力从态势中移除"""
    try:
        data = request.json
        request_model = AddToSituationRequest(**data)
        
        # 从态势中移除
        removed_count = db_manager.remove_from_situation(request_model.ids)
        
        # 检查是否还有兵力在态势中，如果没有则停止推演引擎
        if simulation_engine.running:
            forces = db_manager.get_forces_in_situation()
            if not forces:
                simulation_engine.stop()
        
        return jsonify({
            "success": True,
            "message": f"已将 {removed_count} 个虚拟兵力从态势中移除",
            "data": {"removed_count": removed_count}
        })
    except Exception as e:
        logger.exception(f"从态势中移除异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/situation/exit', methods=['POST'])
def exit_situation():
    """虚拟兵力态势退出接口"""
    try:
        data = request.json
        request_model = AddToSituationRequest(**data)
        
        # 从态势中移除兵力
        removed_count = db_manager.remove_from_situation(request_model.ids)
        
        # 从推演中移除兵力
        simulation_engine.remove_selected_forces(request_model.ids)
        
        return jsonify({
            "success": True,
            "message": f"已将 {removed_count} 个虚拟兵力从态势中退出并停止推演",
            "data": {"removed_count": removed_count}
        })
    except Exception as e:
        logger.exception(f"态势退出异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/simulation/config', methods=['GET', 'POST'])
def simulation_config():
    """获取或更新推演配置"""
    try:
        if request.method == 'GET':
            # 获取当前配置
            config_data = db_manager.get_simulation_config()
            return jsonify({
                "success": True,
                "data": {
                    "stepFrequency": config_data.get('step_frequency', 1.0),
                    "enableAgents": bool(config_data.get('enable_agents', False)),
                    "lastUpdated": config_data.get('last_updated', datetime.now().isoformat())
                }
            })
        else:  # POST
            # 更新配置
            data = request.json
            config_model = SimulationConfig(**data)
            
            # 更新数据库配置
            success = db_manager.update_simulation_config(config_model)
            
            # 更新引擎配置
            if success:
                simulation_engine.set_step_frequency(config_model.stepFrequency)
                simulation_engine.set_enable_agents(config_model.enableAgents)
            
            return jsonify({
                "success": success,
                "message": "推演配置已更新" if success else "更新推演配置失败",
                "data": config_model.dict() if success else None
            })
    except Exception as e:
        logger.exception(f"获取或更新推演配置异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/simulation/status', methods=['GET'])
def simulation_status():
    """获取推演引擎状态"""
    try:
        status = simulation_engine.get_status()
        return jsonify({
            "success": True,
            "data": status
        })
    except Exception as e:
        logger.exception(f"获取推演状态异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/simulation/start', methods=['POST'])
def start_simulation():
    """启动推演引擎"""
    try:
        success = simulation_engine.start()
        return jsonify({
            "success": success,
            "message": "推演引擎已启动" if success else "启动推演引擎失败，可能已在运行"
        })
    except Exception as e:
        logger.exception(f"启动推演引擎异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


@app.route('/vfapi/simulation/stop', methods=['POST'])
def stop_simulation():
    """停止仿真引擎接口"""
    try:
        if not simulation_engine.running:
            return jsonify({
                "success": False,
                "message": "仿真引擎未运行"
            })
        
        # 停止仿真引擎
        success = simulation_engine.stop()
        
        return jsonify({
            "success": success,
            "message": "仿真引擎已停止" if success else "停止仿真引擎失败"
        })
    except Exception as e:
        logger.exception(f"停止仿真引擎异常: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"请求处理异常: {str(e)}"
        }), 500


# 移除WebSocket连接事件处理函数


if __name__ == '__main__':
    # 初始化数据库（如果需要）
    from init_db import init_db
    init_db()
    
    # 初始化UDP组播
    init_multicaster()
    
    # 启动服务器
    logger.info(f"启动虚拟兵力推演服务器，监听 {config.HOST}:{config.PORT}")
    if(config.HTTPS):
        app.run(ssl_context = ('server.crt','server.key'),host=config.HOST, port=config.PORT, debug=config.DEBUG)
    else:
        app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)

    