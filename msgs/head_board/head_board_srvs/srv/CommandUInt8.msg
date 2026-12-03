uint8 cmd   # 协议命令字 CMD，例如 0x01/0x03/0x0A/0x0E 等（见协议 v1.0 与 types.hpp::cmd 常量）
uint8 value # 单字节数据位 Data；若某些命令不需要 Data，请按协议填 0x00 或 0x01 等固定值
---
uint8 status   # 0x00=成功；0x01=下位机异常；0xFF=超时/链路错误（服务端未收到有效应答）
string message # 可读信息：ok/device error/timeout or link error/unsupported cmd 等
uint8[8] version_payload # 关键：仅当请求 cmd=0x12 且应答含 8 字节版本数据时有效；否则为全 0
