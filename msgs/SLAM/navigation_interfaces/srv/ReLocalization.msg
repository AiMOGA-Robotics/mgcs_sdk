geometry_msgs/Pose pose
	Point position
		float64 x
		float64 y
		float64 z
	Quaternion orientation
		float64 x 0
		float64 y 0
		float64 z 0
		float64 w 1
bool auto_relocalization  # if true, relocalization globalmap without init pose. false use pose
---
bool success
uint8 result

# Result code defintions
# uint8 RESULT_SUCCESS=1
# uint8 RESULT_NOT_IN_LOCALIZATION=2
# uint8 RESULT_INVALID_POSE_DATA=3
# uint8 RESULT_UNDEFINED_FAILURE=255
