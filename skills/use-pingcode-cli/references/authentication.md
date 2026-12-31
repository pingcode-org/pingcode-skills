# 鉴权与配置

首次配置、安装或版本不兼容、多团队切换、doctor 检查失败，或处理登录和配置任务时读取。

## 安装与升级

- 找不到 `pc` 时，可通过 `npm install -g @pingcode/cli` 安装正式版（Node.js 22+）。需要预览版时才用 `@pingcode/cli@next`。若帮助中的端点仍为 `/v1/`，本指南要求使用面向 v2 的 CLI。不要复述旧版帮助中显示的凭据。
- `pc upgrade --check --json` 联网检查更新，无需登录。默认查 `latest`，预览版加 `--channel next`。`--dry-run` 仅离线预览，不检查远端版本。
- 用户要求升级时，全局 npm 或官网脚本安装可用 `pc upgrade`，非交互安装需加 `--yes`。指定 `--version <版本>` 可能降级，不能与 `--channel` 同用。完成后用 `pc --version` 和操作帮助复核。
- `pc skills install` 单独安装或更新 `use-pingcode-cli`（需要 Node.js 22.20+ 和 npx，默认用户级 Codex）。可用 `--project` 限定当前项目，`--agent` 指定助手，`--dry-run` 预览。

## 临时令牌与凭据选择

业务命令、`whoami` 和 `doctor` 优先使用显式 `--team` 指定的已保存登录，其次使用环境注入的 `PC_TOKEN`（PAT 或 OAuth 访问令牌），最后使用目标地址的已保存登录。`pc doctor` 中 `config.credential_sources.token` 为 `"env"` 表示使用临时令牌。令牌为空、无效或被拒绝时不会回退到其他账号。

CLI 不保存临时令牌，`login`、`logout` 和 `auth switch` 都不会清除环境变量。临时令牌跟随当前 API 地址，跨部署前用 `pc config get base-url` 核对地址。需要切回已保存登录时，显式指定 `--team` 或在当前终端执行 `unset PC_TOKEN`。CI 只给目标步骤注入令牌，私有部署显式指定可信的 `--base-url`。

## 登录与诊断

- 公有云地址是 `https://open.pingcode.com`。私有部署可直接运行 `pc login --base-url <URL>`，或先通过 `pc config set base-url <URL>` 保存地址再登录。
- 用户可运行 `pc login`，以不回显方式输入个人令牌；自动化场景使用 `pc login --with-token` 从 stdin 读取。企业凭据必须显式传入 `--method client-credentials --client-id <ID> --client-secret <SECRET>`。不要让用户在聊天回复中粘贴密钥。
- 支持在同一 API 地址或不同私有部署地址下同时保存多个团队/账号，无需自定义别名：登录新团队会自动新增并设为激活，同一账号重登则原地刷新，不会覆盖其他团队登录。每个登录强绑定其规范化 API 地址，CLI 绝不会把某条登录的凭据发往其他 API 地址。
- 登录先验证再保存，默认存入系统凭据库（所有已保存登录共用单一凭据库保险箱条目，减少重复系统授权弹窗）。明文保存必须显式指定 `--insecure-storage`，或在凭据库失败后的交互提示中肯定确认。文件系统错误不能作为明文回退理由，不得静默选择明文存储。
- `--config-dir <DIRECTORY>` 隔离设置和已保存登录，仍会继承 `PC_TOKEN`。CLI 不加载 `.env`，也不读取 `PC_CLIENT_ID`、`PC_CLIENT_SECRET`、`PC_OPEN_API_BASE_URL` 或 `PC_CONFIG_DIR`。
- `pc config get base-url` 显示生效地址及来源（优先级：`--team` 绑定地址 → `--base-url` → `config.json` → 当前激活登录绑定地址 → 默认地址），`pc config unset base-url` 恢复默认。`pc whoami --json` 返回身份摘要，`pc doctor` 返回完整诊断 JSON；两者退出码 0 表示检查通过，1 表示检查发现问题，2 表示命令自身异常。
- `auth`、`login`、`logout`、`whoami`、`config` 和 `upgrade` 在终端输出文本，在管道中输出 JSON。各自的 `--json` 可强制 JSON，不存在全局 `--json` 参数。
- 查看 doctor JSON 中的 `checks[].status` 和失败项的 `remediation.steps`。缺少凭据、令牌换取、API 鉴权、URL 和连通性问题需要不同处理，不要反复重试被拒绝的凭据。
- 先验证鉴权，再补充可选身份信息。缺少企业或个人身份查询 scope 的 PAT 仍可能有效，仅凭身份警告或 403 不能判断令牌无效或属于企业令牌。
- `pc logout` 默认删除当前激活的本地登录，不撤销远端令牌；也可使用 `pc logout --team <TEAM>` 删除指定团队的本地登录，或 `pc logout --all` 清除全部本地登录。删除当前激活登录后，若有其他已保存登录，CLI 不会自动静默切到其他团队，需显式切换或指定 `--team`。
- `login --dry-run` 不交互、不读 stdin、不发请求、不保存凭据；`logout --dry-run` 不删除凭据。

## 多团队与多环境切换

具体子命令和参数先以本机 `pc auth --help` / `pc --help` 确认（旧版 CLI 可能尚未包含 `pc auth` 或 `--team`）。

- **查看已保存登录**：`pc auth list`（别称 `ls`；管道或 `--json` 输出结构化 `active_account` 与 `accounts[]`，不含密钥）。离线列出 `USER`、`TEAM`（`团队名 (domain)`）和 `BASE URL`，`*` 标出当前激活登录。
- **切换默认激活登录**：`pc auth switch [TARGET]`（别称 `use`）。切换激活登录的同时自动生效其绑定的 API 地址。无参在交互终端按编号选择；非交互调用传 `<TARGET>`（支持团队 `domain`、团队名、用户名、API URL 或 JSON 中的内部 `id`），命中多条时报错提示歧义，不猜测。
- **单次跨团队执行（推荐给 Agent）**：使用全局 `--team <TEAM>`（如 `pc --team acme pjm workitem get DEMO-123`、`pc --team beta doctor`）仅针对本次命令加载对应团队的凭据与 API 地址，**不修改**用户当前激活的登录。同一团队保存了多个账号（如个人 PAT 与企业应用）导致 `domain` 歧义时，从 `pc auth list --json` 读取具体用户名或 `id` 传给 `--team` 精确消歧。
  - 需要同时或交替查询/操作多个团队（例如先从团队 A 取工作项，再到团队 B 查询或写入）时，**每条命令显式携带 `--team <TEAM>`**，不要反复 `pc auth switch`，避免污染用户的默认激活状态或与并发终端任务互相踩踏。
  - **严禁隐式跨团队轮询**：不要在未确定目标团队时对所有已保存团队逐个试探查询或写入（不同团队可能存在相同工作项编号，易产生跨租户错误）。目标团队不明确时，先用只读离线的 `pc auth list --json` 列出候选并请用户确认。
  - 仅在用户明确要求切换默认团队时才运行 `pc auth switch`。
  - `--team` 只用于选择已保存的登录：不可用于 `pc login`、`pc auth list/switch`、`pc config set/unset`；若同时传了与该登录绑定地址不同的 `--base-url`，CLI 会直接拒绝。
  - 仅用 `--base-url` 选择已保存登录时，优先用该地址下当前激活的账号，否则需唯一匹配。`doctor` 报 `account_selection` 失败或 `No active login is selected` 时，用 `pc auth list --json` 核对，再用 `--team <TEAM>` 指定。

Nexus 凭据同样通过 `pc login --token` / `--with-token` 保存。固定平台 API 与 Exposer 路由的安装上下文和授权要求不同，详见 [Nexus 平台与 Exposer](nexus.md)。按 [API 文档检索](api-docs.md)确认实际操作所需的令牌上下文和 scope，不要用一种令牌类型或一份静态错误码表解释所有 Nexus 失败。

对于业务 API 错误：403 通常需要排查权限或 scope；404 可能是 ID 错误；400/422 需要核对文档字段；429 应根据服务端等待提示有界退避。安全读优先使用 CLI 的 `--retries`，避免叠加退避，详见[限流与重试](rate-limits.md)。解释时保留服务端实际错误上下文。

## 宿主执行与凭据读取问题

遵循 `SKILL.md` 的默认宿主执行规则：首次 `pc --version` 和 `pc doctor` 就在宿主环境运行，不等待用户先在终端执行，也不以沙箱失败作为申请宿主执行的前置条件。

`credentials_present` 失败只说明当前进程未取得所选 API 地址的凭据。读取系统凭据库失败时也可能出现此提示，应同时查看 `credential_validity` 及存储读取错误，不能只按“未找到登录”的修复建议要求用户重复登录。

1. 核对本次使用的 CLI 路径与版本、系统用户、用户配置目录、显式 `--config-dir` 和生效 API 地址，是否与用户登录时一致。沙箱、容器或远程执行环境可能看不到宿主机的配置文件或系统凭据库；这与服务端拒绝令牌不同。只检查路径、身份和诊断信息，不读取或输出凭据文件内容。
2. 如果此前误在沙箱执行，直接按平台审批机制在宿主环境重跑同一只读 `pc doctor`，无需等待用户确认终端已登录；保持用户指定的目标团队、API 地址和配置目录。若已在宿主环境仍无法读取凭据库，报告实际读取问题，不反复重试或要求重新登录。不能只为让诊断通过而切换租户、运行 `pc auth switch` 或更换登录身份。
3. 宿主环境验证成功后，本任务后续 `pc` 查询、授权写入和写后验证都使用同一可访问凭据的执行环境，避免返回隔离环境再次报未登录。复用该预检结果；环境、登录或目标地址变化，或再次发生鉴权异常时才重新排查。
4. 平台不支持宿主执行或权限被拒绝时，说明“当前执行环境无法访问已保存凭据，尚不能确认未登录”，请用户在登录所用的本机终端以相同地址和配置参数运行 `pc doctor`。用户终端成功不代表 Agent 已获得执行能力；不能改用其他路径绕过权限限制。
5. 只有在正确的用户、地址和配置目录下确认没有登录，或服务端明确拒绝凭据且需要重新认证时，才引导 `pc login`。凭据库锁定、权限受限或网络失败应处理对应原因；不要自动 logout、删除登录、复制密钥到沙箱或改成 `--insecure-storage`。

## 登录有效但业务操作被拒绝

PAT 代表其所有者。鉴权成功不意味着拥有超出该用户权限和令牌 scope 的访问能力。业务请求失败时：

1. 保留 HTTP 状态和数字业务码，明确失败操作及目标 API 地址。不要只为诊断而重复写入。
2. 按 [API 文档检索](api-docs.md)核对 scope。配置字典可能需要独立的配置权限，即使相关业务对象可以读取；有合适的资源范围内查询时优先使用。
3. 检查用户在目标资源中的成员身份和角色。项目、产品、测试库、空间的写权限与企业成员身份不同；跨资源操作可能同时要求两侧权限。
4. 有证据时指出具体缺少的 scope、成员身份或角色；否则说明尚未确定的部分。不要自动要求更宽的令牌、授予管理员角色或改用企业凭据。

PAT 在 PingCode 个人设置中创建、撤销或重新生成，CLI 不负责创建。官方 PAT 使用页属于说明文档，不是 HTTP 端点：https://developer.pingcode.com/restapi/pingcode/usePersonalUserToken
