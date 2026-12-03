std_msgs/Header header
	builtin_interfaces/Time stamp
		int32 sec
		uint32 nanosec
	string frame_id
uint32 img_width
uint32 img_height

PersonViolation[] persons
	float32 x0
	float32 y0
	float32 w
	float32 h
	bool helmet_status
	bool cross_line
RiderViolation[] riders
	float32 x0
	float32 y0
	float32 w
	float32 h
	bool cross_line
	uint8 helmet_person_num
	uint8 no_helmet_person_num

