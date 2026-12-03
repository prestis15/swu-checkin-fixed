# swu-checkin-fixed

西南大学**每日查寝自动签到**脚本：自动提交当日宿舍打卡，定时任务跑在 GitHub Actions 上。

> ⚠️ 本项目仅供**学习交流与技术研究**，请勿用于违反校规校纪、法律法规的用途。使用产生的一切后果由使用者自行承担，详见文末 [免责声明](#免责声明)。

---

## 🔴 重要变更（2026-12-02）

> **2026-12-03 更新：登录已恢复，账号密码可直接用；详见下方实测。**

**2026-12-02 学校的统一身份认证（西大 2.0 认证）登录链路故障**，账号密码方式无法稳定拿到 token：

```
of.swu.edu.cn 生成的 redirect_uri 带 :443
        ↓
uaaap.swu.edu.cn 拒绝 → 「未认证授权的服务」
```

表现为：`verify()` 能通过（idm 登录正常），但拿不到 `fighter-auth-token`，打卡流程走不完。
2026-12-03 复查入口已恢复 302，但 `exchange-token` 是否恢复仍需真实账号验证。

**本项目同时支持两种方式：账号密码（默认）/ 扫码 token（备选）。**

| 方案 | 状态 |
|---|---|
| ✅ 账号密码（原统一认证）| **2026-12-03 实测已恢复，推荐** |
| ✅ 扫码获取 token | 备选；不想把密码放 Secrets，或登录再次故障时用 |
| ✅ 扫码登录 | 钉钉扫 of.swu.edu.cn 的二维码 |

> **2026-12-03 18:21 实测：学校登录已恢复。** 用本仓库 Actions（commit `d33cad8`）+ 现有 `SWU_USERNAME` / `SWU_PASSWORD` 跑通：
> `verify` → `exchange-token` → 查今日任务 全部成功（当时未到 21:00，返回「今日暂无签到任务」）。
>
> 真正让 11-28 起连续失败的是 **`getTransitionByToday` 接口改版**（参数从 body 改到 query），不是密码本身。该问题已在本版本修复。
>
> 配置了 `SWU_TOKEN` 时优先用 token；删除 `SWU_TOKEN` 就自动回退账号密码，**代码不用改**。

### 🔑 获取 token 的完整路径（三选一）

> **只有在你想用 token（备选）时才需要看这一节。** 2026-12-03 起账号密码方式已恢复，已有的 `SWU_USERNAME` / `SWU_PASSWORD` 定时任务不用改。
>
> 旧版 README 让你双击 `get_token.bat`，但这两个 `.bat` 之前被 `.gitignore` 屏蔽、**根本没进仓库**——这就是「按 README 的快捷方式取 token 失败」的原因。现在已补进仓库。

#### 路径 A：双击 `get_token.bat`（Windows 推荐，最简单）

1. 双击仓库根目录的 **`get_token.bat`**
2. 脚本自动打开一个独立 Chrome 窗口，进入 `https://of.swu.edu.cn/`
3. 点右上角「登录」→ 用**钉钉扫码**
4. 登录成功后脚本自动读取 token → 保存到 `.token_cache` → 立即验证并尝试打卡
5. 看到 `✅ token 有效，学号: ...` 即成功；以后每天双击 `run_checkin.bat`

#### 路径 B：手动 F12 复制（所有系统通用）

1. Chrome / Edge 打开 <https://of.swu.edu.cn/>
2. 点「登录」→ 钉钉扫码，直到进入门户首页
3. 按 `F12` → 切到 `Console`（控制台），粘贴这一行后回车：

   ```js
   copy(localStorage.getItem('access_token')||sessionStorage.getItem('access_token'))
   ```

4. 此时 token 已在剪贴板。在仓库根目录新建 **`.token_cache`** 文件，把 token 粘进去（只放一行，不要引号/空格）
5. 双击 `check_token.bat`（或 `python check_token.py`）验证；看到学号/宿舍/今日任务即有效

> **第 3 步返回 `null` 怎么办？**
> - `F12` → `Application`（应用）→ `Storage` → `Local Storage` **和** `Session Storage` → `https://of.swu.edu.cn`，找 key `access_token`；
> - 仍未找到：`Network`（网络）→ 点任意 `/fighter-...` 请求 → `Request Headers` → 复制 `fighter-auth-token` 请求头的值；
> - 必须在 `of.swu.edu.cn` 页面里执行；登录页 `idm.swu.edu.cn` / `uaaap.swu.edu.cn` 的存储里没有它。

#### 路径 C：配到 GitHub Actions（云端全自动）

1. 先按 A 或 B 拿到 token
2. 仓库 → `Settings` → `Secrets and variables` → `Actions` → `New repository secret`
3. Name 填 **`SWU_TOKEN`**，Secret 填 token
4. 之后 Actions 每天用这个 token 打卡；日志出现返回码 `6` 就是 token 失效，换新即可

> token 是一串字符（**长度不固定**，常见 16 位）。不要带 `fighter-auth-token:` 前缀、引号或空格。

### ⚠️ 使用须知（重要）

1. **token 有效期未知** —— 学校服务器没有公开 token 的过期时间（响应头和前端代码里都查不到），本项目**无法预知** token 何时失效，可能几天，也可能几周。
2. **请自行检查当天是否打卡成功** —— 建议每天看一眼 GitHub Actions 运行日志（或学校 App 的打卡记录），确认当日出现「签到成功」。**本项目不对 token 有效期、也不对打卡结果负责。**
3. token 失效时日志会显示「登录凭证已失效」，重新双击 `get_token.bat` 扫码获取即可。
4. 学校系统随时可能再次改版导致本项目失效，届时请以学校官方通知为准。

---

## 目录

- [重要变更](#-重要变更2026-12-02)
  - [🔑 获取 token 的完整路径](#-获取-token-的完整路径三选一)
  - [⚠️ 使用须知](#️-使用须知重要)
- [功能特性](#功能特性)
- [最近更新](#最近更新)
- [工作原理](#工作原理)
- [快速开始](#快速开始)
  - [方式一：双击 .bat 一键打卡（Windows 推荐）](#方式一双击-bat-一键打卡windows-推荐)
  - [方式二：GitHub Actions + cron-job.org 定时签到](#方式二github-actions--cron-joborg-定时签到)
  - [方式三：账号密码方式（已恢复）](#方式三账号密码方式已恢复)
- [Fork 复用时必须修改的地方](#-fork--复用时必须修改的地方)
- [返回码](#返回码)
- [常见问题](#常见问题)
- [文件说明](#文件说明)
- [项目来源](#项目来源)
- [免责声明](#免责声明)

---

## 功能特性

| 能力 | 说明 |
|---|---|
| 自动打卡 | 查询今日任务 → 自动填宿舍定位 → 提交签到 |
| **坐标校验** | 提交前调 `cqlc/verify` 确认坐标在签到范围内，不在则回退默认坐标 |
| 打卡时段 | 21:00–23:30（代码内置 `qdsj = ["21:00", "23:30"]`）|
| **Token 打卡** | 用 `fighter-auth-token` 直接打卡，**跳过登录** |
| 幂等去重 | 今日已签到直接返回，重复触发无副作用 |
| 定时触发 | GitHub Actions + cron-job.org 外部触发（比 Actions 自带 `schedule` 准时）|
| 手动触发 | `workflow_dispatch`，Actions 页面一键运行 |
| **Token 诊断** | `check_token.bat` / `check_token.py` 只验证 token，不依赖打卡时段 |
| 接口兼容 | 按 `prop` 取值；`getTransitionByToday` 已适配 query 参数改版 |

## 最近更新

### 2026-12-03 · 修复打卡接口 + 补齐取 token 工具

1. **`getTransitionByToday` 接口改版**：现在只认 **query 参数**（`pageNum`/`pageSize`），旧代码放在 body 里会返回 `code=13 方法参数不合法`。结果就是**即使 token 有效也会被误判为失效（返回码 6）**。已改为 query 参数。
2. **补齐缺失的 `.bat`**：README 一直让双击 `get_token.bat` / `run_checkin.bat`，但这两个文件被 `.gitignore` 屏蔽、从未提交。现已补进仓库，并新增 `check_token.bat` 诊断 token。
3. `get_token_from_browser.py`：同时读 **localStorage / sessionStorage**（没勾「记住我」时 token 在 sessionStorage），Chrome 在受限环境自动用 `--no-sandbox` 兼容模式重试。
4. 提交失败不再谎报「签到成功」；接口异常新增返回码 `7`；Windows 控制台中文/emoji 乱码修正。
5. `check_in.py` 失败时返回非零退出码（3/4/6/7），Actions 会变红，方便发现 token 过期；0/1/2/5 仍为 0。
6. **2026-12-03 18:21 Actions 实测通过**：现有 `SWU_USERNAME` / `SWU_PASSWORD` 登录链路已恢复，`getTransitionByToday` 查询成功（当时未到 21:00，返回「今日暂无签到任务」）。

### 2026-12-02 · 统一认证故障，新增扫码获取 token（12-03 已恢复）

学校统一认证（西大 2.0 认证）登录链故障期间，新增 **token 打卡**能力（2026-12-03 登录已恢复）：

- 支持环境变量 `SWU_TOKEN` / Secret `SWU_TOKEN`
- 有 token 时**完全跳过登录**，直接查任务、提交打卡
- token 失效时返回码 `6`，提示重新扫码
- 新增辅助工具 `get_token_from_browser.py`（扫码后自动读取 token）
- 提交前增加**坐标校验**：调 `cqlc/verify` 确认坐标落在签到范围内，不在则自动回退到默认坐标

### 2026-11-30 · 修复 `getDormitory` 接口变更引发的崩溃

学校接口返回结构发生变化：

| | `columnList` 结构 |
|---|---|
| **旧版** | 3 项：`[坐标对象(含 latitude/longitude), qsqddd, qdbj]` |
| **新版** | 2 项：`[{prop:"qsqddd", value:"..."}, {prop:"qdbj", value:"300米"}]`，**不再返回经纬度** |

原代码硬编码下标 `dormitory[0]/[1]/[2]`，接口一变就直接 `IndexError: list index out of range`。

**修复方式**：按 `prop` 字段名取值；字段缺失用默认值；坐标缺失时用北碚校区中心点 `29.8200, 106.4280` 兜底。

## 工作原理

### 方案 A：账号密码（默认，2026-12-03 已恢复）

```
of.swu.edu.cn → 获取 state
  → uaaap.swu.edu.cn（带 federalEnable=true）→ 302 到 idm.swu.edu.cn
  → 提取动态 random 密钥 / goto / SunQueryParamsString
  → 获取验证码（ddddocr OCR）
  → strEnc() 3DES 加密账号密码 → POST 登录
  → 跟随重定向获取 uaaap 签发的 ST
  → exchange-token 换取 fighter-auth-token
  → 查今日任务 → 自动填定位 → 提交打卡
```

> 2026-12-03 18:21 Actions 实测：这条链已全部跑通。

### 方案 B：token（备选）

```
钉钉扫码登录 of.swu.edu.cn
        ↓
浏览器 localStorage / sessionStorage 得到 access_token（即 fighter-auth-token）
        ↓
配置到 GitHub Secret: SWU_TOKEN（或本地 .token_cache）
        ↓
跳过登录 → 查今日任务 → 自动填定位 → 提交打卡
```

## 快速开始

### 方式一：双击 .bat 一键打卡（Windows 推荐）

> 这是 **token 备选方案**的本地版；只想用账号密码（默认）可直接看方式二/三，不需要双击 bat。
> 需要 Python 3.8+ 和 Chrome / Edge。没有 Chrome 就按上面的「路径 B」手动取 token。

#### 首次：双击 `get_token.bat`

```
双击 get_token.bat
   ↓
自动弹出独立 Chrome，打开 of.swu.edu.cn
   ↓
点「登录」→ 钉钉扫码
   ↓
自动读取 localStorage / sessionStorage 里的 access_token
   ↓
先验证学号 → 保存到 .token_cache → 尝试打卡
```

看到 `✅ token 有效，学号: ...` 就成功了（token 保存在 `.token_cache`，已被 `.gitignore` 忽略，不会上传）。

> 如果显示「今日暂无签到任务」，说明还没到打卡时段（21:00–23:30），到点后双击 `run_checkin.bat` 即可。
> 如果常规启动连不上 Chrome 调试端口，脚本会自动改用 `--no-sandbox` 兼容模式重试——这是部分公司策略/远程桌面/沙箱环境的已知限制。

#### 每天：双击 `run_checkin.bat`

直接读上次保存的 `.token_cache`，**不用再扫码**。退出码 0/1/2 为正常；`6` = token 失效，重新双击 `get_token.bat`。

#### 只验证 token：双击 `check_token.bat`

打印学号、宿舍地址、签到范围、今日任务，但**不提交打卡**，适合 token 刚换、或打卡失败时排查。

#### 云端全自动（配一次，永久自动）

把 token 配成 GitHub Secret，交给 Actions 每天自动跑：

1. 仓库 → `Settings` → `Secrets and variables` → `Actions`
2. `New repository secret`
3. Name 填 `SWU_TOKEN`，Secret 填刚拿到的 token
4. 保存后到 `Actions` 页面点一次 `Run workflow` 验证

详见[方式二](#方式二github-actions--cron-joborg-定时签到)。

#### 非 Windows / 想手动复制 token

1. 浏览器打开 <https://of.swu.edu.cn>，点「登录」→ 钉钉扫码
2. 按 `F12` → `Console`，粘贴：
   ```js
   copy(localStorage.getItem('access_token')||sessionStorage.getItem('access_token'))
   ```
3. 把剪贴板内容写入仓库根目录的 `.token_cache`（一行，无引号/空格）
4. 运行：

```powershell
$env:SWU_TOKEN = "你复制的token"
python check_in.py
```

> 也可以直接看 `F12` → `Application` → `Local Storage` / `Session Storage` → `access_token`。
> **token 有效期**由学校服务器控制（通常几天到几周）。失效后日志显示「登录凭证已失效」（返回码 6），重新取一次即可。

### 方式二：GitHub Actions + cron-job.org 定时签到

> 为什么不用 GitHub 自带的 `schedule`？实测它的定时触发很不稳定（常延迟数十分钟甚至漏触发）。改用 cron-job.org 准时调用 GitHub API 触发 `workflow_dispatch`。

#### Step 1 · 把仓库推到你的 GitHub

Fork 本仓库，或新建自己的仓库后推送。

#### Step 2 · 配置 Secrets

仓库 → `Settings` → `Secrets and variables` → `Actions` → `New repository secret`：

| 名称 | 值 | 说明 |
|------|-----|------|
| `SWU_USERNAME` | 学号 | **推荐**（2026-12-03 实测已恢复）|
| `SWU_PASSWORD` | 密码 | **推荐** |
| `SWU_TOKEN` | 扫码得到的 token（长度不固定） | 备选；配置后优先于账号密码 |

> 只要配置了 `SWU_TOKEN`，脚本就会优先使用它并跳过登录；不配置则自动走账号密码。

#### Step 3 · 生成 Personal Access Token

用于让 cron-job.org 调用 GitHub Actions API。

推荐使用 **Fine-grained token**：

1. https://github.com/settings/tokens → `Generate new token` → **Fine-grained tokens**
2. Repository access → `Only select repositories` → 只选本仓库
3. Permissions → Repository permissions → **Actions: Read and write**
4. 有效期建议 90 天

> ⚠️ 不要把 token 发到公开场合（截图、issue、群聊）。一旦泄露立刻到 https://github.com/settings/tokens 撤销重建。

#### Step 4 · 创建 cron-job.org 任务

在 [cron-job.org](https://cron-job.org) 新建任务：

| 配置项 | 值 |
|---|---|
| **URL** | `https://api.github.com/repos/你的用户名/swu-checkin-fixed/actions/workflows/checkin.yml/dispatches` |
| **请求方法** | `POST` |
| **标头** | `Authorization: Bearer 你的PAT`<br>`Accept: application/vnd.github+json`<br>`Content-Type: application/json` |
| **请求本体** | `{"ref":"main"}` |
| **时区** | `Asia/Shanghai` |

**频率建议：每天 21:15、22:05、23:05 各触发一次（北京时间）**

- 整点（21:00）学校服务器并发高，容易打卡失败，错开几分钟成功率更高
- 多次触发不怕重复：脚本幂等（返回码 `2` = 今日已签到，自动跳过）

如果时区设成 UTC，需要换算：北京时间 21:15 / 22:05 / 23:05 = UTC 13:15 / 14:05 / 15:05。

#### Step 5 · 验证

推荐在 **GitHub Actions 页面**验证：

- 打开仓库的 `Actions` 标签 → 查看最新运行日志
- 或命令行：`gh run list -R 你的用户名/swu-checkin-fixed -L 5`

账号密码方式成功时日志显示：

```
开始执行签到...
已从环境变量读取账号密码。
签到成功。          # 或「今日暂无签到任务。」
```

token 方式成功时日志显示：

```
已读取登录凭证（SWU_TOKEN / .token_cache），跳过登录。
签到成功。
```

> **关于 cron-job.org 的「测试运行」按钮**
>
> GitHub 的 `dispatches` 接口按规范返回 **204 No Content（空响应体）**，cron-job.org 的测试运行功能读不到内容，可能提示「无法验证您的测试运行请求」。**这不影响实际定时触发**——只要 Actions 里有新运行记录，就说明触发成功。
>
> 另外，GitHub 对**未认证**请求按 IP 限流 60 次/小时（带 token 是 5000 次/小时），用浏览器直接打开 API 地址会很快耗尽额度并返回 403，属正常现象。

### 方式三：账号密码方式（已恢复）

> **2026-12-03 18:21 实测已恢复**：账号密码登录 → `exchange-token` → 查今日任务全部成功，下面的步骤可直接用。
>
> 2026-12-02 曾出现 `uaaap` 拒绝 `redirect_uri`（带 `:443`）的故障；若以后再次出现，按上面的「获取 token」切换即可。
>
> 删除 `SWU_TOKEN` Secret 就自动回退到本方式，代码无需改动。

#### 环境要求

- Python 3.8+（CI 使用 3.11）
- 依赖见 [`requirements.txt`](requirements.txt)：`requests` + `websocket-client` + `ddddocr`

#### 安装依赖

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

> macOS / Linux 用 `source .venv/bin/activate`

#### 设置环境变量

```powershell
$env:SWU_USERNAME = "你的学号"
$env:SWU_PASSWORD = "你的密码"
```

```bash
export SWU_USERNAME="你的学号"
export SWU_PASSWORD="你的密码"
```

#### 运行

```bash
python check_in.py
```

#### 只验证账号密码（不打卡）

```bash
python -c "from verify import verify; print(verify('学号', '密码'))"
```

`verify()` 只走到 idm 登录成功为止（不换 token、不打卡）：成功返回响应对象，失败返回 `None`。

> 注意：**`verify()` 通过 ≠ 能打卡**。统一认证可能正常，但换取 token 的环节故障（2026-12 就是这个情况）。

#### 检查学校登录是否恢复

```bash
python check_login_status.py
```

- 退出码 `0` = 联邦登录已恢复
- 退出码 `1` = 学校仍未修复

---

## 📌 Fork / 复用时必须修改的地方

| 位置 | 改成什么 |
|---|---|
| cron-job.org 任务里的 URL | `https://api.github.com/repos/你的用户名/swu-checkin-fixed/...` |
| GitHub Secrets | `SWU_USERNAME` / `SWU_PASSWORD`（推荐）<br>或 `SWU_TOKEN`（备选） |
| 命令行里的 `-R` 参数 | `你的用户名/swu-checkin-fixed` |
| 本地辅助脚本 `get_token.bat` / `run_checkin.bat` | 无需改：会优先用 `.venv`，其次 `py -3` / `python` |

> 本文档示例里出现的 `rebornnight` 是作者账号，**复用时请换成你自己的 GitHub 用户名**。

## 返回码

| 代码 | 含义 |
|------|------|
| `0` | 今日暂无签到任务 |
| `1` | 签到成功 |
| `2` | 今日已签到，无需重复 |
| `3` | 账号或密码验证失败 |
| `4` | 连接错误或请求超时 |
| `5` | 请假中，请检查是否有打卡任务 |
| `6` | 登录凭证（token）已失效，请重新扫码获取 |
| `7` | 学校接口返回异常（看日志里的 code/msg，常见于接口再次改版）|

> 对应 `check_in()` 的返回值；直接运行 `python check_in.py` 会打印对应文案。
>
> **退出码**：`0/1/2/5`（正常/无需操作）→ 进程退出码 `0`；`3/4/6/7`（失败）→ 进程退出码与返回码相同。这样 GitHub Actions 会变红，不会再把失败显示成绿色。

## 常见问题

**Q：日志显示「今日暂无签到任务」**
还没到打卡时段（21:00–23:30），学校尚未生成当日任务。到点后再跑即可。

**Q：返回码 6 / 「登录凭证已失效」**
token 过期了。重新运行 `get_token.bat` 扫码，然后更新 Secret（网页：仓库 → Settings → Secrets and variables → Actions → `SWU_TOKEN` → Update）。本地则直接覆盖 `.token_cache`。

**Q：README 说双击 `get_token.bat`，可我找不到这个文件 / 双击没反应**
旧版仓库把 `get_token.bat`、`run_checkin.bat` 写进了 `.gitignore`，**文件根本没提交**，所以按 README 的「快捷方式」取 token 一定失败。现在这两个文件 + `check_token.bat` 已补进仓库：
```bash
git pull   # 或重新下载仓库
```
如果双击一闪而过，右键 →「编辑」确认里面的 Python 路径，或在命令行运行 `get_token.bat` 看报错。

**Q：F12 里找不到 `access_token`**
1. 确认地址栏是 `https://of.swu.edu.cn/` 且已登录（不是 `idm` / `uaaap` 登录页）；
2. `Application` → `Local Storage` **和** `Session Storage` 都看一遍（未勾「记住我」时在 sessionStorage）；
3. 还没有就用 `Network` → 任意 `/fighter-...` 请求 → `Request Headers` → 复制 `fighter-auth-token` 的值；
4. 或者直接双击 `get_token.bat`，它会把两个 Storage 都扫一遍。

**Q：token 怎么填？填哪里？**
- 本地：仓库根目录新建 `.token_cache`，只写一行 token（无引号/空格）；或 `$env:SWU_TOKEN = "..."`；
- 云端：GitHub Secret `SWU_TOKEN`；
- 验证：双击 `check_token.bat`，能打印学号/宿舍/今日任务就是有效。

**Q：token 明明有效，却返回 6 / 日志有 `code=13 方法参数不合法`**
这是 2026-12-03 修掉的接口改版：`getTransitionByToday` 现在只认 query 参数。旧版把 `pageNum/pageSize` 放在 body 里，接口先报参数错误，脚本再把它误判成 token 失效。更新到本版本即可（`git pull`）。

**Q：只想确认 token 还能不能用，不想打卡**
双击 `check_token.bat`（或 `python check_token.py`）。它只查询学号/宿舍/今日任务，不提交打卡。

**Q：账号密码明明是对的，为什么之前打卡失败？**
2026-12-02 学校登录链故障；2026-12-03 18:21 已实测恢复。之前连续失败的直接原因是 `getTransitionByToday` 参数改版（旧代码返回 `code=13`，被误判成 token 失效），不是密码错。更新到本版本即可。

**Q：为什么不能全自动（不用扫码）？**
账号密码方式就是全自动的；只有 **token 方式**需要扫码（钉钉授权必须手机确认）。2026-12-03 起密码登录已恢复，已有 `SWU_USERNAME` / `SWU_PASSWORD` Secrets 的定时任务不用扫码。

**Q：返回码 4（连接错误 / 超时）**
本地先确认能访问 `of.swu.edu.cn` 且未开代理；GitHub Actions 场景多为美国 Runner 连不上校园网。

**Q：Actions 显示成功，但其实今天没打卡？**
只要今天状态是「已签到」，脚本会提前返回（返回码 `2`），日志显示「今日已签到，无需重复操作」。这是正常逻辑。

**Q：cron-job.org 点「测试运行」报「无法验证」**
见 [Step 5](#step-5--验证) 的说明：GitHub 返回 204 空响应导致，**不影响定时触发**，以 Actions 运行记录为准。

**Q：定时任务没触发**
检查 cron-job.org 的时区与频率；确认 PAT 未过期、具备 `Actions: Read and write` 权限。

**Q：`getDormitory` 又改结构了怎么办**
代码已改为按 `prop` 字段名取值，字段缺失有默认值。若学校新增/重命名字段，只需在 `by_prop` 里补映射即可。

**Q：想回退到旧版本**
不建议：旧版 `getTransitionByToday` 参数错误，会在 token 有效时也返回 6；且没有取 token 的辅助工具。

## 文件说明

```
├── check_in.py                 # 主入口：签到主逻辑 + 返回码映射
├── get_info.py                 # 登录链 + token 兑换 + 信息查询（含接口异常封装）
├── verify.py                   # 仅验证账号密码（登录链同上，不换 token）
├── des.py                      # 3DES 加密实现（strEnc），对应前端 JS 逻辑
├── get_token_from_browser.py   # 扫码后自动读取 token（CDP 接管浏览器）
├── check_token.py              # 只验证 token：学号/宿舍/今日任务（不打卡）
├── check_login_status.py       # 检测学校登录是否恢复
├── get_token.bat               # Windows：双击 → 扫码取 token → 自动验证/打卡
├── run_checkin.bat             # Windows：双击 → 用已有 token 打卡
├── check_token.bat             # Windows：双击 → 只验证 token
├── requirements.txt            # Python 依赖（requests + websocket-client + ddddocr）
└── .github/workflows/
    └── checkin.yml             # GitHub Actions 签到任务（workflow_dispatch）
```

> Windows 用户只需要三个 `.bat`：首次双击 `get_token.bat` 扫码，之后每天双击 `run_checkin.bat`；怀疑 token 失效时双击 `check_token.bat`。

## 项目来源

签到逻辑源自 [Sorynthia/swu-checkin](https://github.com/Sorynthia/swu-checkin)，由 [@rebornnight](https://github.com/rebornnight) 维护修复。

## 免责声明

1. 本项目仅供**学习交流与技术研究**使用，请勿用于任何违反校规校纪、法律法规的用途。
2. 使用者应自行了解并遵守西南大学及当地关于考勤、签到的相关规定；使用本项目产生的一切后果（包括但不限于学校处分、账号封禁、数据泄露等）**由使用者自行承担**。
3. 本项目涉及自动登录与打卡操作，请合理使用，不建议代替本人真实出勤行为。
4. 作者不对因使用本项目而造成的任何直接或间接损失负责，亦不对第三方修改、二次分发后的版本负责。
5. 作者**不负责本项目的后续维护与使用支持**；本项目按「现状」提供，如因学校系统升级、接口变更等导致失效，请使用者自行处理。
6. **token 有效期由学校服务器控制，本项目无法预知，也不对 token 的失效时间作任何保证。** 使用者应自行确认每日是否打卡成功（建议每天查看 Actions 运行日志或学校 App 的打卡记录）；因 token 过期、学校改版等原因导致的打卡失败，作者不承担任何责任。
7. 使用本项目即视为同意以上条款；不同意请勿使用。
