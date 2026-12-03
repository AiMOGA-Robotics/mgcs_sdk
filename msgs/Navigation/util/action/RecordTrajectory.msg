# Goal
string scene_name
string file_name              # 保存轨迹的路径，格式为"/home/chery/moga_record_path/" + scene_name + "/" + file_name.json
---
# Result
bool success                    # 是否保存成功
string message                    # 暂不解析
float32 total_duration_sec        # 记录轨迹总用时
int64 final_file_size_bytes        # 记录的轨迹大小
---
# Feedback
nav_msgs/Path current_path    # 当前记录的轨迹，可用作可视化
	std_msgs/Header header
		builtin_interfaces/Time stamp
			int32 sec
			uint32 nanosec
		string frame_id
	geometry_msgs/PoseStamped[] poses
		std_msgs/Header header
			builtin_interfaces/Time stamp
				int32 sec
				uint32 nanosec
			string frame_id
		Pose pose
			Point position
				float64 x
				float64 y
				float64 z
			Quaternion orientation
				float64 x 0
				float64 y 0
				float64 z 0
				float64 w 1
int64 current_file_size_bytes   # 当前记录轨迹的大小
int64 error_code               # 暂不解析
