# ==== RTK 差 分 系 统 状 态  ====

std_msgs/Header header
        builtin_interfaces/Time stamp
                int32 sec
                uint32 nanosec
        string frame_id
# 差 分 数 据 龄 期 （ 秒 ， 对 应  GGA age_of_corrections_s 字 段 ）
float32 age_of_corrections

# 最 近 一 次  GGA 解 算 对 应 的 纬 度 （ 单 位 ： 度 ， 北 纬 为 正 ， 南 纬 为 负 ）
float64 latitude_deg

# 最 近 一 次  GGA 解 算 对 应 的 经 度 （ 单 位 ： 度 ， 东 经 为 正 ， 西 经 为 负 ）
float64 longitude_deg

# 串 口 连 接 状 态 （ 来 自  AGVERSION 心 跳 检 测 ）
bool serial_connected

# 千 寻  SDK 状 态 ： 0=未 启 用 , 1=已 认 证 (2001), 2=能 力 已 启 动 (2000), 3=运 行 中
uint8 qx_sdk_state

# 千 寻  SDK 最 近 一 次 状 态 码
int32 qx_sdk_last_code

# INS 状 态 （ 来 自 导 远 设 备 协 议 字 段  ins_status）
uint32 ins_status

# 定 位 类 型 （ 来 自 导 远 设 备 协 议 字 段  position_type）
uint32 position_type

# 方 位 角 （ （ 来 自 导 远 设 备 协 议 字 段  azimuth ）  如 果 该 值 为  0， 说 明 机 器 人 正 对 北 方 ； 如 果 为  90， 说 明 机 器 人 面 朝 东 方 ； 如 果 为  -90（ 或 270） ， 说 明 面 朝 西 方
float64 azimuth