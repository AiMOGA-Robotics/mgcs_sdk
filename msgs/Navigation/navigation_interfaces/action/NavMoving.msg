# Goal
float32 distance_x        # base系下x方向移动距离
float32 distance_y        # base系下y方向移动距离
float32 angle            # 常见 90（左转90度）、-90（右转90度）、-180（左转180度）
bool use_benchmark	# 指挥交通，下发true
---
# Result
uint8 result        # 0：Success，1：Canceled，2：Shutdown，3：BadGoal，4：Fail
string message     # 描述
float32 use_time                # 导航耗时，单位秒
# 反馈：机器人当前已经移动的距离和已经旋转的角度
float32 current_distance
float32 current_angle
---
# Feedback
float32 task_percentage         #(0-100)
int8 current_stage                     # 当前执行阶段 (0:规划中, 1:行进中, 2:恢复中)
float32 angle_remaining             # 剩余角度。
float32 distance_remaining             # 剩余角度。
