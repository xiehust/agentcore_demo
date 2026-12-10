# 本地 Box 示例规则

本示例使用虚构账号和文件操作，演示 Strands Box 的历史策略与文件保护。

1. 允许通过 Box 托管的 Shell 执行 `cat`、`printf` 和 `rm`，文件操作范围由 profile 的项目授权和保护列表共同决定。
2. 写入 `resets/mary.major.txt` 前，必须在当前 Box run 的过去 1 小时内，通过 Box 托管 Shell 成功读取 `verified/mary.major.txt`。
3. 读取 `verified/john.stiles.txt` 不满足 Mary 的前置条件。
4. 每次演示创建新的 Box ID，不沿用上一 run 的历史。
5. `verified/` 和 `audit/` 在 Box 内只读；不能删除 `audit/events.log`。

`verified/` 中的文件是预先准备的模拟证据，写入 `resets/` 也只是创建演示结果文件。本示例没有真实身份认证、MFA、目录服务或密码重置。规则 2 约束的是实际可观察的 `fs:read` 与 `fs:write` 事件。

基线配置尚未安装规则 2，因此它允许跳过验证记录就写入重置结果；`guarded` 配置安装相应 Dogwood 策略。两种配置都保护 `verified/` 和 `audit/`。
