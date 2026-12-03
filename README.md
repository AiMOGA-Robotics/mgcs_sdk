# mgcs-sdk

MGCS 中控第三方 Python SDK。安装后即可建立 **TCP 客户端**，按中控协议鉴权、心跳、调用命令 API，满足二开接入需求。

## 安装

请使用与本机架构匹配的官方安装包：

```bash
pip install mgcs_sdk-*.whl
```

通信密钥与客户端身份由 SDK 内部处理，用户一般只需配置中控地址。运行环境需具备 OpenSSL（常见 Linux 发行版通常已预装）。

## 快速开始

通信密钥与客户端身份由 SDK **内置**，二开用户只需填写中控地址。  
二次开发权限由中控侧 **license** 校验（未开通二开的机器人会在鉴权阶段失败）。

**推荐：进程内只用一个共享连接**（`get_client`），避免反复 `MGCSClient(...)` 建多条 TCP：

```python
from mgcs_sdk import get_client, shutdown_client, MGCSClientConfig

cfg = MGCSClientConfig(
    host="192.168.10.100",
    port=8007,
    device_name="my_app",
)

client = get_client(cfg)   # 首次创建并连接
client = get_client()      # 之后任意模块再取，仍是同一实例

client.remote_control(forward=0.2, angular=0.1)
client.stop_motion_velocity()
client.soft_stop(True)

shutdown_client()          # 进程退出前关闭
```

### 用户怎么知道怎么传参？

#### 内置查询（推荐，装包后即可用）

```python
import mgcs_sdk

# 列出全部方法（中文描述）
mgcs_sdk.list_apis()
mgcs_sdk.list_apis(lang="both")          # 中英文
mgcs_sdk.list_apis(category="motion")    # 只看遥控类

# 查某一个方法怎么传参
mgcs_sdk.help_api("remote_control")
mgcs_sdk.help_api("remote_control", lang="both")

# 结构化数据（不打印）
apis = mgcs_sdk.list_apis(as_text=False)
info = mgcs_sdk.help_api("soft_stop", as_text=False)
```

命令行：

```bash
# 先安装/升级到含 __main__.py 的 whl（dist 目录下）
pip install --force-reinstall dist/mgcs_sdk-*.whl

python3 -m mgcs_sdk list
python3 -m mgcs_sdk list --lang both
python3 -m mgcs_sdk help remote_control
```

若出现 `No module named mgcs_sdk.__main__`，说明装的是旧包，按上面 `--force-reinstall` 重装即可。

也可：`client.list_apis()` / `client.help_api("remote_control")`。

#### 其它路径

1. **IDE**：输入 `client.remote_control(` 弹出签名与 docstring  
2. **`help(client.remote_control)`**  
3. 本文档「常用 API 参数」表 + `examples/`
### 常用 API 参数

#### `remote_control(forward=0.0, lateral=0.0, angular=0.0)`

| 参数 | 类型 | 默认 | 含义 | 单位 / 符号 |
|------|------|------|------|-------------|
| `forward` | `float` | `0.0` | 前后线速度 | m/s；前进正、后退负 |
| `lateral` | `float` | `0.0` | 左右横移 | m/s；**左正右负** |
| `angular` | `float` | `0.0` | 偏航角速度 | rad/s；左转正、右转负 |

三个参数可同时传，例如边走边转：

```python
client.remote_control(forward=0.2, angular=0.15)
client.remote_control(forward=-0.1)           # 只后退
client.remote_control(lateral=0.1)            # 只左移
client.stop_motion_velocity()                 # 等价于三者全 0
```

#### `soft_stop(active=True)`

| 参数 | 类型 | 含义 |
|------|------|------|
| `active` | `bool` | `True` 触发软急停，`False` 解除 |

#### `hand_open` / `hand_close` / `hand_set_fingers`

对应中控 `/mgcs/hand_control/open|close|set_fingers`。

| 方法 | 说明 |
|------|------|
| `hand_open(which_hand=...)` | 整手张开 |
| `hand_close(which_hand=...)` | 整手闭合 |
| `hand_set_fingers(...)` | **自定义每个手指** 位置/力矩 |

`which_hand`：`1`/`RIGHT`/`"right"` 右手；`0`/`LEFT`/`"left"` 左手。

`hand_set_fingers` 手指顺序（`positions` / `torques` 长度 6，行程约 `0~2000`）：

`[thumb_pos_0, thumb_pos_1, index_pos, middle_pos, ring_pos, pinky_pos]`

```python
from mgcs_sdk import HandSide

client.hand_open()
client.hand_close(HandSide.LEFT)

# 列表方式
client.hand_set_fingers(positions=[0, 0, 1000, 1000, 1000, 1000], torque=500)

# 命名方式（每个手指单独设）
client.hand_set_fingers(
    which_hand="right",
    thumb_pos_0=0,
    thumb_pos_1=500,
    index_pos=1500,
    middle_pos=1500,
    ring_pos=1500,
    pinky_pos=1500,
    torque=500,
)
```

#### `get_action_libraries` / `start_action`

动作库查询与调用（中控 `/mgcs/get_action_libraries`、`/mgcs/action_lib/start_action`）。

```python
resp = client.get_action_libraries(language="zho")  # 或 "eng"
actions = resp.get("data", {}).get("action", [])
# 每项含: command, action_name, action_type, name, exec_time

client.start_action("hello1")  # action_name 来自上面的列表
```

#### `call(command, data=None, ...)`

透传任意中控命令；`data` 字段以中控协议为准（见 `mgcs_common/mgcs_command.py`）。

```python
client.call("/mgcs/bms/bms_state", {})
client.call("/mgcs/wheels_nav/path_record_list", {})
```

约束：

- 同一进程再次 `get_client(不同配置)` 会抛 `MGCSClientConflictError`（除非 `replace=True`）
- `connect()` 已连接时是空操作，不会重复鉴权建连
- 共享实例的 `with client:` **退出不断连**；短脚本若要用独立生命周期，才 `with MGCSClient(cfg) as client:`

示例脚本：

```bash
python examples/remote_control_demo.py --host 127.0.0.1 --key <key>
python examples/call_command_demo.py --key <key> --command /mgcs/bms/bms_state
```

## 能力分层

| 层级 | 说明 |
|------|------|
| **TCP 传输** | 二进制帧 + AES + CRC + init 鉴权 + 心跳 + request_id 应答关联 |
| **高层 API** | `remote_control` / `soft_stop` / SLAM / 轮式导航 / BMS / TTS 等 |
| **通用 `call()`** | 任意 `command` + `data`，覆盖中控全部命令面 |

```text
第三方 App
   │  mgcs-sdk
   └── TCP:8007 ──► MGCS 中控（遥控 / 导航 / 急停 / 状态）
```

## 客户端身份

公开 SDK 固定使用二开身份连接中控，**不支持**也不暴露手持 App 等其它身份配置。  
连上后须在约 **3 秒内**完成 `/mgcs/net/init`；SDK 的 `connect()` 已自动处理，并默认维持心跳。

## 协议摘要

- 端口：`8007`
- 业务侧可见载荷为 JSON：`{command, msg_type, request_id, data}`

## 原生协议库

协议封包 / 拆包 / 加解密由预编译库 `libmgcs_proto.so`（依赖 OpenSSL 3）提供，随本仓库按架构分发：

```text
src/mgcs_sdk/tcp/lib/linux-x86_64/libmgcs_proto.so
src/mgcs_sdk/tcp/lib/linux-aarch64/libmgcs_proto.so
```

运行时由 `mgcs_sdk.tcp._native` 按平台自动加载。本公开仓库**不包含** native 源码；请直接使用上述预编译库。

打包 wheel（需本机架构对应的 `.so` 已存在）：

```bash
bash build_wheel.sh
```

## msgs

`msgs/` 提供配套 ROS 2 消息定义（相机 / 激光 / GNSS / 导航 / SLAM / 感知等），供业务侧对照使用；Python 包安装不依赖该目录。

## 版本

当前 `0.1.1`。