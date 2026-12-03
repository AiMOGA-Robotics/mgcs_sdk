string task_path                # 轨迹对应的路径，要求发全局路径，全局路径+/文件名+.json
uint8 execute_code            # 0: 停止； 1：执行； 2：暂停

---
bool success
uint8 code               # 0:无故障；1：任务路径不存在；2：当前位置距离任务起点过远；3：当前位置存在障碍物
