# changeSlamModel request
uint8 slam_model        #1为建图，2为定位
string map_path         # 模式1为新建地图名称，模式2为加载地图名称
geometry_msgs/Pose pose     # 模式1下传入单位位姿，slam不做判断；模式2下传入初始化定位位姿，可存在数据库中下发
	Point position
		float64 x
		float64 y
		float64 z
	Quaternion orientation
		float64 x 0
		float64 y 0
		float64 z 0
		float64 w 1
---
# changeSlamModel response
uint8 result
string message     # 描述

# Result code defintions
# uint8 RESULT_SUCCESS=0
# uint8 RESULT_MAP_DOES_NOT_EXIST=2
# uint8 RESULT_INVALID_MAP_DATA=3
# uint8 RESULT_INVALID_MAP_METADATA=4
# uint8 RESULT_UNDEFINED_FAILURE=255
