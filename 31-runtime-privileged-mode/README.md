# 31 · Runtime instances 的 privileged mode：会话里跑 Postgres 和 Redis 容器

本 demo 按 AWS 文档 [Configure the privilege mode for Runtime Instances](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-privilege-mode.html)（2026-11-18 发布）搭建：一个跑在 AgentCore Runtime **runtime instances**（Instances compute type）上的 agent，开启 **privileged mode** 后，在自己的会话里启动 dockerd，用 Docker 拉起 Postgres 和 Redis 两个容器，再用 pytest 对它们跑集成测试。同一个镜像再部署一份 **standard mode** 的 runtime 作对照，同样的操作会失败。

## 结论

2026-12-08 在 us-west-2 实测（账号默认 AWS profile，AWS CLI 2.43.2，实例类型 m7g.large / `LINUX_ARM64`）：

| 操作 | `PRIVILEGED` | `STANDARD` |
| --- | --- | --- |
| 进程身份 | `uid=0`，`uid_map` 为 `0 0 4294967295`（就是实例上的 root） | 容器内显示 `uid=0`，但 `uid_map` 为 `0 100000 65536`（user namespace，映射到实例上的非特权用户） |
| Linux capabilities | `CapEff=000001ffffffffff`（全部 41 个） | `CapEff=0000000000000000`（无） |
| seccomp / NoNewPrivs | `Seccomp: 0` / `0` | `Seccomp: 2`（filter）/ `1` |
| `/dev` 下设备数 | 155 | 14 |
| `apt-get install sqlite3` | 成功，2.6 s，`sqlite3 3.40.1` | 失败，`setgroups ... Operation not permitted`，rc=100 |
| 启动 dockerd | 成功，overlay2，data-root 在 `/mnt/containers/docker`，cgroup v2 | 失败，`chown /var/run/docker.sock: operation not permitted` |
| Postgres 16 + Redis 7 容器 | 都起来了，拉镜像 3.9 s + 1.2 s | 没有执行（dockerd 未起来） |
| 5 个集成测试 | `5 passed in 0.18s` | 没有执行 |

另外验证了文档里的"一个会话只能有一种模式"：拿 privileged 会话的 ID 调 standard runtime、或拿 standard 会话的 ID 调 privileged runtime，都返回 `ValidationException`，错误文案和文档一致（见下文）。

测试结束后本次创建的全部资源已删除，详见"清理"一节。

## privileged mode 是什么

runtime instances 是 AgentCore Runtime 的 **Instances** compute type：agent 跑在 AgentCore 在你账号里代管的 EC2 managed instances 上，一个会话（session）对应一台实例。privileged mode 决定这台实例上的 agent 有没有提升的权限，在 agent runtime 的 `capacityProviderConfiguration.operatingSystemConfiguration.linux.privilegeMode` 里设置：

| 值 | Linux 上的行为（文档原文要点） |
| --- | --- |
| `STANDARD`（默认） | agent 不以 root 运行、没有 Linux capabilities。代码型 agent 以专用的非特权用户运行；容器型 agent 跑在 user namespace 里，容器内的 root 映射到实例上的非特权用户，并且有 seccomp filter、屏蔽的 `/proc` 和 `/sys` 路径、受限的设备访问 |
| `PRIVILEGED` | agent 在实例上以 root 运行。代码型 agent 的 UID 为 0；容器型 agent 的权限等同 `docker run --privileged`：所有 capabilities、没有 seccomp filter、能访问所有设备，容器内 root 就是实例上的 root |

两种模式下每个 agent 都有自己的 network namespace。用 `InvokeAgentRuntimeCommand` / `InvokeAgentRuntimeCommandShell` 在会话里执行的命令，权限和 agent 相同。

典型用途：coding agent 用容器启动 Postgres、Redis 等依赖再跑集成测试（本 demo）；代码现代化 agent 安装编译器和系统库；构建容器镜像；修改内核参数。

### 和 standard mode 的区别与安全边界

- **隔离单元不变**：privileged mode 不改变安全边界。EC2 实例仍是隔离单元，一台实例只服务一个会话。privileged agent 只在自己的实例上有提升的权限，对 AgentCore、其他会话、其他账号没有额外访问。
- **一个会话只跑这一个 agent**：会话的模式由第一个进入的 agent 决定，并且终身不变。privileged 会话里不能再放其他 agent（即使 privileged agent 已停止），所以不能做多 agent 同实例协作；需要协作就全部用 `STANDARD`。
- **你要为实例上发生的事负责**（共享责任模型）。privileged agent 可以：读取实例上所有文件和凭证；停止或修改实例上任何进程，包括 AgentCore 管理会话、采集日志和指标的组件（之后日志、指标、状态可能不完整）；改变或突破自己的资源限制（如内存上限）；修改实例的网络配置。AgentCore 仍可随时停止会话并终止实例。
- **谁能开启**：设置 privileged mode 用的就是 `bedrock-agentcore:CreateAgentRuntime` 和 `bedrock-agentcore:UpdateAgentRuntime`，没有单独的 IAM action。只把这两个权限给可信的主体，并用 CloudTrail 监控 `privilegeMode` 为 `PRIVILEGED` 的创建和更新事件。
- **执行角色要最小权限**：privileged agent 能读到实例上的所有凭证，执行角色权限越大，被滥用的代价越大。本 demo 的执行角色只有 ECR 拉镜像和写 Runtime 日志的权限。
- **加密不变**：privilege mode 不影响静态和传输加密。
- 文档建议：除非 agent 确实需要完整的操作系统访问，否则保持 `STANDARD`。

### 和 nested virtualization 的关系

同一组文档里的 [Run virtual machines in agents on Runtime Instances](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-nested-virtualization.html) 是另一个独立开关：在 capacity provider 的 `launchParameters.cpuOptions.nestedVirtualization` 设为 `ENABLED`，实例就会把 `/dev/kvm` 交给 agent，用来跑 QEMU/KVM 虚拟机或 Android 模拟器。它只支持 `LINUX_X86_64` 和 `m7i/m8i/m8id/c7i/c8i/c8id/r7i/r7iz/r8i/r8id` 系列，且创建后不能改。跑容器不需要 KVM，所以本 demo 用的是 ARM 的 m7g.large，没有开 nested virtualization（实测 `/dev/kvm` 不存在，`kvm: false`）。两者可以组合：`STANDARD` 模式下容器也能用 `/dev/kvm`，`PRIVILEGED` 模式本来就能访问所有设备。

## 项目结构

| 路径 | 说明 |
| --- | --- |
| `agent/app.py` | agent。基于 `bedrock-agentcore` SDK 的 `BedrockAgentCoreApp`，按 payload 的 `action` 执行：`probe`（身份、capabilities、seccomp、设备）、`apt_install`（apt 装 sqlite3）、`docker_test`（起 dockerd、拉起 Postgres/Redis、跑 pytest）、`all`、`cleanup`（删两个测试容器）。每一步都返回真实的输出和退出码 |
| `agent/tests/test_integration.py` | 集成测试：一个 cache-aside 的 `UserRepo`（读先查 Redis、未命中查 Postgres 并回填；写 Postgres 后删缓存），5 个用例 |
| `agent/Dockerfile` | `python:3.12-slim-bookworm` + Debian 的 `docker.io`（dockerd、containerd、runc）+ `libcap2-bin`。arm64 |
| `agent/requirements.txt` | `bedrock-agentcore`、`psycopg[binary]`、`redis`、`pytest` |
| `deploy.sh` | 建 ECR 仓库并推镜像、执行角色、capacity provider（带一块 `containers` EBS 卷）、两个 agent runtime（`PRIVILEGED` 和 `STANDARD`），ID 写入 `.state.env` |
| `invoke.sh` | `./invoke.sh <privileged\|standard> <action> [session-id]`，结果存到 `results/`，用过的会话 ID 追加到 `.sessions` |
| `cleanup.sh` | 按依赖顺序删除：会话 → runtime → capacity provider → 日志组 → 角色 → ECR 仓库 |
| `results/` | 本次实测的原始返回（3 个 JSON） |

`.state.env` 和 `.sessions` 含账号内资源 ID，已在 `.gitignore` 中。

### 几个设计选择

- **容器引擎数据放在卷上**。文档要求容器引擎不能把镜像层放在 agent 容器的根文件系统上（overlay 套 overlay 不行），要挂一块 capacity provider volume。本 demo 在 capacity provider 上定义 30 GiB gp3 卷 `containers`，runtime 通过 `filesystemConfigurations` 挂到 `/mnt/containers`，dockerd 用 `--data-root /mnt/containers/docker`。
- **测试容器用 `--network host`**。dockerd 以 `--iptables=false --bridge=none` 启动，Postgres 和 Redis 直接共享 agent 自己的 network namespace，测试代码连 `127.0.0.1`。这样不依赖 agent 容器里的 iptables/nftables 环境，少一个出错点。需要容器之间网络隔离时改回默认 bridge 即可（未实测）。
- **镜像从 ECR Public 拉**（`public.ecr.aws/docker/library/postgres:16-alpine`、`redis:7-alpine`），避开 Docker Hub 匿名限流。会话所在子网要能出网（本 demo 用默认 VPC：有 IGW 路由，子网 `MapPublicIpOnLaunch=True`）；纯私网子网需要 NAT，或者把这两个镜像推到私有 ECR 并在 agent 里用执行角色登录。
- **容器的内存算在 agent 头上**。文档说明 agent 启动的容器在 agent 的资源限制内运行，内存计入 agent。跑更重的依赖时选更大的实例类型。

## 前置条件

| 条件 | 说明 |
| --- | --- |
| AWS CLI | 需要支持 `operatingSystemConfiguration` 的版本，本次用 2.43.2。`aws bedrock-agentcore-control create-agent-runtime help \| grep privilegeMode` 能搜到即可 |
| Docker | 本机构建 arm64 镜像。本机是 aarch64，直接构建；x86 机器需要 buildx/QEMU，或者把 capacity provider 改成 `LINUX_X86_64` + x86 实例类型 |
| Region | 支持 runtime instances 的 region，本 demo 用 us-west-2 |
| capacity provider 的角色和网络 | infrastructure role（`capacityProviderOperatorRoleArn`）、instance profile、子网和安全组。本次复用账号里控制台之前生成的默认角色 `AmazonBedrockAgentCoreCapacityProviderDefaultRole_*` / `...DefaultInstanceRole_*` 和默认 VPC。没有的话先按 [Get started with Instances](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-getting-started.html) 在控制台建一次 capacity provider，让控制台生成默认角色 |
| 权限 | ECR、IAM（建执行角色）、`bedrock-agentcore:CreateCapacityProvider` / `CreateAgentRuntime` / `InvokeAgentRuntime` / `DeleteCapacityProviderSession` 等 |

## 部署

```bash
cd 31-runtime-privileged-mode
export SUBNETS=subnet-xxxxxxxx,subnet-yyyyyyyy
export SECURITY_GROUP=sg-zzzzzzzz
export OPERATOR_ROLE_ARN=arn:aws:iam::<ACCOUNT_ID>:role/service-role/AmazonBedrockAgentCoreCapacityProviderDefaultRole_xxxx
export INSTANCE_PROFILE_ARN=arn:aws:iam::<ACCOUNT_ID>:instance-profile/AmazonBedrockAgentCoreCapacityProviderDefaultInstanceRole_xxxx
./deploy.sh
```

`deploy.sh` 做的事：

1. 构建 `agent/` 镜像并推到 ECR 仓库 `agentcore-privmode-demo:v1`。
2. 创建执行角色 `AgentCorePrivModeDemoRole`：信任 `bedrock-agentcore.amazonaws.com`（带 `aws:SourceAccount` 条件），只授予拉本仓库镜像和写 `/aws/bedrock-agentcore/runtimes/*` 日志的权限。
3. 创建 capacity provider `privmode_demo_cp`：`LINUX_ARM64`、`m7g.large`、`idleInstanceTimeout=900`、`maxLifetime=7200`，带卷 `containers`（30 GiB gp3），轮询到 `READY`。
4. 在这个 capacity provider 上创建两个 agent runtime，镜像相同，只有 privilege mode 不同。关键参数：

```bash
aws bedrock-agentcore-control create-agent-runtime \
  --agent-runtime-name privmode_demo_privileged \
  --role-arn "$ROLE_ARN" \
  --agent-runtime-artifact '{"containerConfiguration":{"containerUri":"<IMAGE>"}}' \
  --capacity-provider-configuration '{
    "capacityProviderArn": "<CP_ARN>",
    "operatingSystemConfiguration": {"linux": {"privilegeMode": "PRIVILEGED"}}}' \
  --lifecycle-configuration '{"idleRuntimeSessionTimeout": 900, "maxLifetime": 3600}' \
  --filesystem-configurations '[{"capacityProviderVolume":{"volumeName":"containers","mountPath":"/mnt/containers"}}]'
```

runtime 的 `maxLifetime`（3600）必须不大于 capacity provider 的 `maxLifetime`（7200），否则 `CreateAgentRuntime` 报 `ValidationException`。Instances runtime 不能再传 `networkConfiguration`，网络继承自 capacity provider。

本次部署输出（节选）：

```text
== 3. Capacity provider
capacity provider privmode_demo_cp-WntXtcFfMR READY
== 4. Agent runtimes
privmode_demo_privileged-vHxHL14mcm READY
privmode_demo_standard-8sUkUJ7wA1 READY
```

### 查看 privilege mode

```bash
aws bedrock-agentcore-control get-agent-runtime \
  --agent-runtime-id privmode_demo_privileged-vHxHL14mcm \
  --query 'capacityProviderConfiguration' --region us-west-2
```

```json
{
    "capacityProviderArn": "arn:aws:bedrock-agentcore:us-west-2:<ACCOUNT_ID>:capacity-provider/privmode_demo_cp-WntXtcFfMR",
    "operatingSystemConfiguration": {
        "linux": {
            "privilegeMode": "PRIVILEGED"
        }
    }
}
```

**文档未写明的现象**：文档示例用的是 `--query 'capacityProviderConfiguration.operatingSystemConfiguration'`，在 AWS CLI 2.43.2 上这条命令对两个 runtime 都只打印 `{}`（值本身已经设置成功，查父结构能看到）。所以上面改为查询 `capacityProviderConfiguration`。

## 调用示例与实测结果

所有原始返回在 `results/` 下。payload 是 `{"action": "..."}`，通过 `fileb://` 传入；`invoke.sh` 对 CLI 设了 `--cli-read-timeout 0`，因为新会话的第一次调用要开一台 EC2 实例。

### 1. privileged runtime：一次跑完全部动作

```bash
./invoke.sh privileged all
```

```text
runtime : privmode_demo_privileged-vHxHL14mcm
session : privileged-demo-c1194e1d-9eae-485f-9adb-ec5061dce7e4
elapsed : 85s
```

85 s 里包括新会话开实例、拉 agent 镜像、apt、起 dockerd、拉两个镜像、跑测试。`results/privileged_all_20261208T104742Z.json` 关键字段：

```text
probe.id            uid=0(root) gid=0(root) groups=0(root),1000(agentcore-runtime-user)
probe.uid_map       0          0 4294967295
probe.CapEff        000001ffffffffff   (cap_chown ... cap_sys_admin ... cap_bpf,cap_checkpoint_restore)
probe.Seccomp       0      NoNewPrivs 0
probe.dev_count     155    kvm false
/mnt/containers     /dev/nvme1n1  30G  24K  28G  1%

apt_install         rc=0  2.6s  Setting up sqlite3 (3.40.1-2+deb12u2) ...
sqlite3 --version   3.40.1 2022-12-28 ...

dockerd             20.10.24+dfsg1 | overlay2 /mnt/containers/docker cgroup=2
docker pull postgres:16-alpine   rc=0 3.9s
docker pull redis:7-alpine       rc=0 1.2s
pg_isready          127.0.0.1:5432 - accepting connections   (1.2s)
redis-cli ping      PONG
docker ps           it-redis     public.ecr.aws/docker/library/redis:7-alpine     Up 1 second
                    it-postgres  public.ecr.aws/docker/library/postgres:16-alpine  Up 1 second
```

pytest 输出：

```text
collecting ... collected 5 items

tests/test_integration.py::test_postgres_version PASSED                  [ 20%]
tests/test_integration.py::test_redis_ping PASSED                        [ 40%]
tests/test_integration.py::test_cache_aside_read PASSED                  [ 60%]
tests/test_integration.py::test_write_invalidates_cache PASSED           [ 80%]
tests/test_integration.py::test_missing_user PASSED                      [100%]

============================== 5 passed in 0.18s ===============================
```

### 2. 同一个 privileged 会话再调一次

```bash
./invoke.sh privileged docker_test privileged-demo-c1194e1d-9eae-485f-9adb-ec5061dce7e4
```

```text
elapsed : 4s
dockerd   already running
docker ps it-redis ... Up 1 second / it-postgres ... Up 1 second
pytest    5 passed in 0.16s
```

会话复用同一台实例，dockerd 和 `/mnt/containers` 上的镜像缓存都还在，4 s 返回。

### 3. standard runtime 对照

```bash
./invoke.sh standard all
```

```text
runtime : privmode_demo_standard-8sUkUJ7wA1
session : standard-demo-61406b61-de30-49a5-ae46-faa2ddbf5f11
elapsed : 125s
```

125 s 里包括开实例，以及 `app.py` 等 dockerd 就绪的 60 s 超时（dockerd 启动即退出）。`results/standard_all_20261208T104912Z.json` 关键字段：

```text
probe.id            uid=0(root) gid=0(root) groups=0(root),65536(agentcore-runtime-user)
probe.uid_map       0     100000      65536
probe.CapEff        0000000000000000
probe.Seccomp       2      NoNewPrivs 1
probe.dev_count     14

apt_install         rc=100
  E: setgroups 65534 failed - setgroups (1: Operation not permitted)
  E: setegid 65534 failed - setegid (1: Operation not permitted)
  E: seteuid 42 failed - seteuid (1: Operation not permitted)
  ...
  E: Method http has died unexpectedly!
sqlite3 --version   rc=127  /bin/sh: 1: sqlite3: not found

dockerd             rc=1
  level=warning msg="Error while setting daemon root propagation ..." error="could not setup
    daemon root propagation to shared: mount /mnt/containers/docker:/mnt/containers/docker,
    flags: 0x1000: operation not permitted"
  failed to load listeners: can't create unix socket /var/run/docker.sock:
    chown /var/run/docker.sock: operation not permitted
```

standard 模式下容器里看起来也是 root，但这是 user namespace 里的 root：没有任何 capability，`setgroups`、`chown`、`mount` 都被拒绝，所以 apt 和 dockerd 都起不来。两个 runtime 用的是同一个镜像，差别只在 `privilegeMode`。

### 4. 会话不能跨模式复用

```bash
# 用 privileged 会话的 ID 调 standard runtime
./invoke.sh standard probe privileged-demo-c1194e1d-9eae-485f-9adb-ec5061dce7e4
# 用 standard 会话的 ID 调 privileged runtime
./invoke.sh privileged probe standard-demo-61406b61-de30-49a5-ae46-faa2ddbf5f11
```

```text
An error occurred (ValidationException) when calling the InvokeAgentRuntime operation: This session is a privileged session. Standard agents cannot run in it.
An error occurred (ValidationException) when calling the InvokeAgentRuntime operation: This session was started in standard mode. A privileged agent must start in a new session.
```

与文档 "One agent per session" 一节的错误文案一致。

### 5. 托管实例

两个会话各对应一台实例，`Operator` 是 AgentCore：

```bash
aws ec2 describe-instances --include-managed-resources \
  --filters Name=tag:bedrock-agentcore:capacity-provider-id,Values=privmode_demo_cp-WntXtcFfMR \
  --query 'Reservations[].Instances[].[InstanceId,InstanceType,State.Name,Operator.Principal]' --output text
```

```text
i-09897afe2d0db9427  m7g.large  running  bedrock-agentcore.amazonaws.com
i-00a243a42e9cf4126  m7g.large  running  bedrock-agentcore.amazonaws.com
```

## 清理

```bash
./cleanup.sh
```

顺序是：`delete-capacity-provider-session`（删 `.sessions` 里记下的每个会话，连同实例和 EBS 卷）→ `delete-agent-runtime`（两个）→ `delete-capacity-provider` → 删两个 `/aws/bedrock-agentcore/runtimes/<id>-DEFAULT` 日志组 → 删执行角色 → `ecr delete-repository --force`。会话 ID 没有 list API，所以 `invoke.sh` 把每个用过的 ID 记在 `.sessions` 里；丢了也没关系，删 capacity provider 会连带删除它的所有会话。

本次实测的清理输出：

```text
delete session privileged-demo-c1194e1d-9eae-485f-9adb-ec5061dce7e4   Deprovisioning
delete session standard-demo-61406b61-de30-49a5-ae46-faa2ddbf5f11     Deprovisioning
delete runtime privmode_demo_privileged-vHxHL14mcm
delete runtime privmode_demo_standard-8sUkUJ7wA1
delete capacity provider privmode_demo_cp-WntXtcFfMR
delete log group /aws/bedrock-agentcore/runtimes/privmode_demo_privileged-vHxHL14mcm-DEFAULT
delete log group /aws/bedrock-agentcore/runtimes/privmode_demo_standard-8sUkUJ7wA1-DEFAULT
delete role AgentCorePrivModeDemoRole
delete ECR repo agentcore-privmode-demo
```

事后复核：两台实例 `i-09897afe2d0db9427`、`i-00a243a42e9cf4126` 状态为 `terminated`；`list-capacity-providers` 里只剩账号原有的两个；没有 `privmode*` 的 runtime 和日志组；没有带该 capacity provider 标签的 EBS 卷。复用的默认 infrastructure role、instance profile 和默认 VPC 是账号原有资源，没有删除。

## 注意事项

- **只在需要时开 privileged mode**。它等于把实例的 root 交给 agent（以及 agent 执行的任意代码、LLM 生成的命令）。执行角色保持最小权限，并且用 CloudTrail 盯住 `CreateAgentRuntime` / `UpdateAgentRuntime` 里的 `PRIVILEGED`。
- **`UpdateAgentRuntime` 会整体替换 `capacityProviderConfiguration`**。更新时漏了 `operatingSystemConfiguration`，runtime 会回到 `STANDARD`。每次更新都要带上 privilege mode。改模式后要用新的会话 ID，旧会话保持创建时的模式。
- **privileged 会话不能和其他 agent 共处**。文档里"两个 runtime 共享 capacity provider、用同一个会话 ID 落到同一实例协作"的玩法，在 privileged 下不可用。
- **privileged agent 可以干扰 AgentCore 自己的组件**（日志采集、指标、会话管理），出问题时 Runtime 日志可能不完整。
- **容器引擎数据目录必须在卷上**，不能放在 agent 容器的根文件系统上。卷要在 capacity provider 上定义，在 runtime 的 `filesystemConfigurations` 里挂到 `/mnt/<name>`。会话停止后卷保留，同一会话 ID 再次调用时会重新挂上，镜像缓存还在；删除会话才会删卷。
- **容器的 CPU 和内存都从 agent 的配额里出**，Postgres、Redis 之外再加依赖时注意实例规格。
- **会话所在子网要能出网**才能 `apt-get` 和拉公共镜像。
- **计费**：每个会话是一台在你账号里计费的 EC2 实例加 EBS 卷，用完要 `delete-capacity-provider-session` 或删 capacity provider。托管实例默认在 EC2 控制台和 `describe-instances` 里不可见，查询要加 `--include-managed-resources`。
- **未验证的部分**：默认 bridge 网络下的容器（本 demo 用 host 网络）、x86_64 实例、nested virtualization 与 privileged mode 组合、`InvokeAgentRuntimeCommand` 在 privileged 会话里的权限，本次都没有实测。

## 参考

- [Configure the privilege mode for Runtime Instances](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-privilege-mode.html)
- [Security model and permissions for Runtime Instances](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-security.html)
- [Instances（how it works）](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-how-it-works.html)
- [Get started with Instances using the AWS CLI or SDK](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-get-started-cli.html)
- [Run virtual machines in agents on Runtime Instances](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-instances-nested-virtualization.html)
