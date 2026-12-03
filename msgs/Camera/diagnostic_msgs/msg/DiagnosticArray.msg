# This message is used to send diagnostic information about the state of the robot.
std_msgs/Header header # for timestamp
        builtin_interfaces/Time stamp
                int32 sec
                uint32 nanosec
        string frame_id
DiagnosticStatus[] status # an array of components being reported on
        byte OK=0
        byte WARN=1
        byte ERROR=2
        byte STALE=3
        byte level
        string name
        string message
        string hardware_id
        KeyValue[] values
                string key
                string value