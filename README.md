# 虚拟兵力推演服务器

这是一个基于 Python 实现的虚拟兵力推演服务器，用于接收前端创建的虚拟兵力数据，并根据其航速、航向等参数进行位置推演。

## 功能特点

- 接收前端推送的虚拟兵力数据，存储到 SQLite 数据库
- 支持虚拟兵力加入态势后，根据经纬度、航速、航向自动推演下一步位置
- 支持可配置的推演步进频率
- 系统设计支持后期集成智能体代理功能
- 支持 UDP 组播发送位置更新数据
- 支持选择特定兵力进行推演
- 支持兵力退出推演和手动停止仿真引擎
- 新增：支持传入路径点（waypoints）、推演时长（duration）、实体参数（entityParams），根据路径点进行步进推演

## 技术栈

- Python 3.8+
- Flask (Web API)
- SQLite (数据存储)
- 地理计算库 (geopy)
- UDP 组播 (实时数据推送)

## 安装与运行

1. 安装依赖：

```bash
pip install -r requirements.txt
```

2. 初始化数据库：

```bash
python init_db.py
```

3. 启动服务器：

```bash
python app.py
```

默认情况下，服务器将在 http://localhost:5000 启动

## API 接口

### 1. 创建虚拟兵力

- **URL**: `/api/virtualForce/create`
- **Method**: `POST`
- **请求体**:

```json
{
  "Id": 200,
  "Country": 0,
  "ShipNumber": "SH001",
  "ShipName": "驱逐舰",
  "Type": 1,
  "Attr": 0,
  "Lon": 120.123456,
  "Lat": 30.123456,
  "Speed": 10.0,
  "Heading": 45.0,
  "Altitude": 0.0,
  "Time": "2023-04-25T12:00:00.000Z",
  "Virtual": true,
  "Waypoints": [
    { "Lon": 120.2, "Lat": 30.2 },
    { "Lon": 120.3, "Lat": 30.3 }
  ],
  "Duration": 60,
  "EntityParams": { "type": "ship", "maxSpeed": 20 }
}
```

> 若 waypoints 和 duration 均未设置，则按原有经纬度/航向/航速推演。

### 2. 获取虚拟兵力列表

- **URL**: `/api/virtualForce/list`
- **Method**: `GET`

### 3. 加入态势

- **URL**: `/api/situation/addVirtualForce`
- **Method**: `POST`
- **请求体**:

```json
{
  "ids": [200, 201]
}
```

### 4. 退出态势

- **URL**: `/api/situation/exit`
- **Method**: `POST`
- **请求体**:

```json
{
  "ids": [200, 201]
}
```

### 5. 推演配置

- **URL**: `/api/simulation/config`
- **Method**: `POST`
- **请求体**:

```json
{
  "stepFrequency": 1.0, // 每秒推演步数
  "enableAgents": false // 是否启用智能体
}
```

### 6. 停止仿真引擎

- **URL**: `/api/simulation/stop`
- **Method**: `POST`
- **说明**: 不需要请求体，直接发送 POST 请求即可停止仿真引擎

## UDP 组播功能

推演引擎会通过 UDP 组播将位置更新数据发送出去，客户端可以通过监听组播地址接收数据。

### 组播配置

- **组播地址**: 配置文件中的 `MULTICAST_GROUP`，默认为 `239.255.0.1`
- **组播端口**: 配置文件中的 `MULTICAST_PORT`，默认为 `5555`

### 数据格式

UDP 组播发送的数据为 JSON 格式字符串，与之前 WebSocket 相同：

```json
{
  "Id": 200,
  "Lon": 120.123456,
  "Lat": 30.123456,
  "Altitude": 0.0,
  "Heading": 45.0,
  "Speed": 10.0,
  "Time": "2023-04-25T12:00:00.000Z"
}
```

## 新增功能说明

### 1. 选择兵力推演

- 通过 `/api/situation/addVirtualForce` 接口可以选择特定兵力加入推演
- 只有被选择的兵力才会参与推演计算
- 其他在态势中的兵力不会参与推演
- 可以随时添加新的兵力到推演中

### 2. 兵力退出推演

- 通过 `/api/situation/exit` 接口可以让兵力退出推演
- 退出推演的兵力将不再参与位置计算
- 当所有兵力都退出推演时，仿真引擎会自动停止
- 退出推演的兵力仍然保持在态势中，可以再次选择加入推演

### 3. 手动停止仿真引擎

- 通过 `/api/simulation/stop` 接口可以手动停止仿真引擎
- 停止后，所有兵力的位置将不再更新
- 可以通过重新选择兵力加入推演来重新启动仿真引擎

## WebSocket 接口（已弃用）

~~推演引擎的位置更新现已转为使用 UDP 组播发送，WebSocket 接口已弃用。~~

## 扩展智能体功能

系统设计支持后期集成智能体功能，可以在`agents`目录下开发不同类型的智能体行为模型，如：

- 巡逻行为
- 追踪行为
- 规避行为
- 编队行为

## 配置文件

配置参数位于`config.py`文件中，可以根据需要调整：

- 数据库路径
- 服务器端口
- 推演步进频率
- 日志级别
- UDP 组播参数（组播地址、端口等）

## 许可证

MIT
