# stm agent-pack · 来源：§6.2（核心配置：会话策略和文件系统策略（摘自 [R4] broker/handler.py 与 infra/infra.yaml））
# 节选：否 · 完整版：- · parse_ok：false（展示用节选，不能直接运行）
# broker/handler.py：签发凭证时附带的会话策略
{ "Sid": "MountThisUsersAccessPointOnly",
  "Effect": "Allow",
  "Action": ["s3files:ClientMount", "s3files:ClientWrite"],
  "Resource": "*",
  "Condition": {"StringEquals": {"s3files:AccessPointArn": ap_arn}} }   # ①

# infra/infra.yaml：文件系统资源策略（兜底）
- Sid: DenyMountWithoutAccessPoint
  Effect: Deny
  Principal: "*"
  Action: [s3files:ClientMount, s3files:ClientWrite, s3files:ClientRootAccess]
  Condition:
    "Null":
      s3files:AccessPointArn: "true"                                     # ②
