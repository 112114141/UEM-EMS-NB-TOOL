# 🎓 应急管理大学教务管理系统抢课工具 | University of Emergency Management Educational Administration System Course Grabbing Tool

> 选课如打仗，手速定生死。本工具是你选课战场上的自动化武器。
>
> Course selection is war, and speed decides survival. This tool is your automated weapon on the battlefield of course registration.

---

## 🤔 这是什么 | What is this

一个帮你抢课的小工具。选课开放瞬间，它比你手快 100 倍，正如其名：NB TOOL。

A small tool to help you grab courses. At the moment registration opens, it fires 100× faster than your fingers — hence the name: NB TOOL.

**原理很简单**：填个 Cookie，点一下「拉取课程」，勾选想抢的课，设好开放时间，它就会在开放前开始疯狂提交选课请求，抢到为止。只管抢，不蹲守，干净利落。

**How it works**: Enter your Cookie, click "Fetch Courses", tick the courses you want, set the open time, and it starts blasting registration requests before the open time and doesn't stop until you get the course. Rush only, no sentry mode — clean and simple.

## ✨ 功能 | Features

- 📋 **一键勾选 / One-click selection**: 课程列表单列「选」勾选，勾哪个抢哪个，可任意多选，绿色标记已选 / Single "Select" column, tick whatever you want to grab, multi-select supported, green highlight for selected rows
- 📦 **自动拉取课程 / Auto-fetch courses**: 一键从教务系统实时拉取当前选课任务的全部课程，不用手动填班级，不依赖内置数据 / One-click fetch of all courses for the current selection task from the academic system — no class name, no built-in data
- 🔍 **课程搜索 / Course search**: 课程太多？输入关键词快速过滤 / Too many courses? Filter quickly by keyword
- 📊 **实时余量 / Live capacity**: 课程列表**先显示**，余量后台 5 线程并发查询并**流式填充**（拉一个更新一个，不阻塞使用）；**开抢时自动停止刷新**，抢到后再更新已选课程 / Course list shows instantly, remaining counts stream in from a 5-thread background query (updated one by one, non-blocking); **refresh stops when the rush starts**, and selected courses are refreshed again after winning
- 🔊 **抢到提醒 / Success alert**: 抢到课后播放提示音 / Plays a sound when a course is secured
- ⏱️ **状态栏倒计时 / Countdown**: 状态栏实时显示距离开抢的秒数 / Status bar shows live countdown to the rush
- ⚡ **秒抢 / Rush grab**: 轮询提交所有勾选课程，每 3 秒输出实际速率（次/秒），30 秒未中自动结束 / Round-robin submission for all selected courses, actual rate (req/s) logged every 3s, auto-stops after 30s
- 🔧 **-555自动减速 / -555 auto-throttle**: 触发操作过快时延迟自动翻倍，连续10轮无-555自动恢复 / Auto-doubles delay on rate limit, recovers after 10 clean rounds
- 🔑 **Cookie验证 / Cookie validation**: 一键验证Cookie是否有效，验证成功后右上角显示「你好，XXX同学」；抢课中途过期弹窗提醒 / One-click Cookie validity check, shows "Hello, XXX" in the top-right corner after success; popup alert if it expires mid-rush
- 🕐 **时间校准 / Time calibration**: 自动从服务器校准时间，电脑时间不准也不怕 / Auto-calibrates from server time, no worries if your clock is off
- ⏰ **智能时间 / Smart time**: 日期默认今天；时/分/秒用**循环滚轮**（上下箭头或鼠标滚轮，59→0→1 循环）；拉取课程时自动解析公告时间填入；保留「1分钟后」「5分钟后」「清空」/ Date defaults to today; hour/minute/second use **circular pickers** (arrows or mouse wheel, 59→0→1 wraps); auto-fills open time from the announcement on fetch; keeps "1 min" / "5 min" / "Clear" buttons
- 📝 **日志颜色区分 / Color-coded logs**: 成功绿色、失败红色、警告橙色、信息蓝色 / Green=success, red=failure, orange=warning, blue=info
- 🖥️ **默认全屏 / Fullscreen by default**: 启动即铺满屏幕并最大化（双保险）；支持 F11 切换真全屏 / Fills the screen and maximizes on startup (double safeguard); F11 toggles true fullscreen
- 🖱️ **傻瓜式 UI / Idiot-proof UI**: 双击 exe 就能用，不装 Python，不装任何依赖 / Double-click the exe, no Python or dependencies needed

## 📖 使用说明 | Usage

此软件仅为开发测试和技术交流，所以没有标准使用教程，使用方式不公开，大家自行研究。

This software is for development testing and technical exchange only. There is no standard usage tutorial. The usage method is not publicly disclosed — figure it out yourself.

如有技术交流需求请加作者联系方式：**18845329616**

For technical exchange, contact the author: **18845329616**

### 💾 下载 | Download

去 [Releases](https://github.com/112114141/UEM-EMS-NB-TOOL/releases) 页面下载对应平台版本：

Go to the [Releases](https://github.com/112114141/UEM-EMS-NB-TOOL/releases) page and download the version for your platform:

| 平台 / Platform | 文件 / File | 说明 / Note |
|---|---|---|
| Windows | `NB-TOOL.exe` | 双击运行 / Double-click to run |


## ⚙️ 抢课策略 | Strategy

```
开放时间前 N 秒 / N seconds before open time
    ↓
秒抢模式（轮询提交所有勾选课程）/ Rush mode (round-robin all selected courses)
    ├─ 抢到 → ✅ 结束 / Got it → ✅ Done
    ├─ 所有课程都没名额 → 结束 / All exhausted → Done
    └─ 持续 30 秒未抢到 → 结束 / Still unsuccessful after 30s → Done
```

## ⚠️ 注意事项 | Caveats

- Cookie 有效期一般 1~2 小时，过期了重新登录复制一个 / Cookie lasts ~1–2 hours, re-login and copy a fresh one when it expires
- 本工具仅供学习交流，抢课有风险，使用需谨慎 / For learning & exchange only. Grabbing courses is risky, use with caution
- 如果抢不到，应该是你人品问题，不是工具问题 😏 / If you still can't get it, it's your karma, not the tool 😏

## 📝 更新记录 | Changelog

### v3.2（当前 / Current）

- **水印修复**：底部水印（made by 112114141[左晟宇] with ❤️，可点击跳转 GitHub）改为固定窗口底部，不再被日志区挤出可视区域 / **Watermark fix**: the bottom watermark (made by 112114141 with ❤️, clickable to GitHub) is now pinned to the window bottom and no longer pushed out of view by the log area

### v3.1

- **取消勾选课程每秒自动刷新**：只在拉取课程时流式查询一次余量；开抢时立即停止刷新，抢到后再更新已选课程 / **Removed per-second auto-refresh**: capacity is queried once during fetch; refresh stops immediately when the rush starts and selected courses are refreshed again after winning
- **抢到提醒**：抢到课后播放提示音（Windows 蜂鸣）/ **Success alert**: plays a sound when a course is secured
- **状态栏倒计时**：抢课前状态栏实时显示距离开抢的秒数 / **Status-bar countdown**: live countdown to the rush shown in the status bar

### v3.0

- **秒抢性能修复**：抢课中的余量刷新限制最多 20 门，防止全抢模式下每轮刷新全部课程阻塞秒抢 / **Rush performance fix**: mid-rush capacity refresh capped at 20 courses to prevent blocking the rush loop when all courses are targeted
- **搜索防抖**：搜索框输入改为 300ms 防抖，连续输入不再卡顿 / **Search debounce**: search box uses a 300ms debounce, no more stutter while typing
- **余量刷新失败提示**：自动刷新连续 3 次失败时状态栏提示「Cookie 可能已过期」/ **Refresh failure alert**: status bar warns "Cookie may have expired" after 3 consecutive auto-refresh failures
- **健壮性**：课程表行解析兼容单引号和双引号 class / **Robustness**: course row parsing supports both single- and double-quoted class attributes
- 清理未使用的旧方法，更新 workflow Release 模板 / Cleaned up unused legacy methods, updated the workflow Release template

### v2.9

- **全屏修复**：启动时立即铺满屏幕 + 窗口映射后延迟最大化（双保险，解决部分环境下 `state('zoomed')` 失效问题）；新增 **F11 切换真全屏** / **Fullscreen fix**: fills the screen immediately plus deferred maximize after window mapping (double safeguard for environments where `state('zoomed')` fails); **F11 toggles true fullscreen**

### v2.7

- **默认全屏**：启动即最大化显示（失败时按屏幕比例居中兜底）/ **Fullscreen by default**: starts maximized (falls back to screen-ratio centering if unavailable)
- **修正滚轮方向**：时/分/秒滚轮改为向上滚动数值 +1、向下滚动数值 -1（符合时间前进直觉）/ **Fixed wheel direction**: scrolling up now increments hour/minute/second, scrolling down decrements (matches time-forward intuition)

### v2.6

- 时间设置再升级：**年月日默认今天**；**时/分/秒改为循环滑动组件**（上下箭头或鼠标滚轮，59→0→1 循环）；拉取课程时仍自动解析公告时间填入；保留「1分钟后」「5分钟后」「清空」/ Time setting upgraded: **date defaults to today**; **hour/minute/second are now circular pickers** (arrows or mouse wheel, wraps 59→0→1); announcement time still auto-fills on fetch; "1 min" / "5 min" / "Clear" buttons kept
- 拉取课程时**不再等待余量查询**：课程列表立即显示（余量显示「-」），不影响正常使用 / Course list no longer waits for capacity queries: it shows immediately with "-" for remaining counts
- 余量改为**后台流式填充**：5 线程并发查询，**拉一个更新一个**（每查到一个课程号立即刷新对应行），数据更快呈现 / Capacity streams in from a 5-thread background query, **updating one course at a time** as results arrive
- 只实时刷新**已勾选**课程的余量（每秒一次）/ Only **selected** courses auto-refresh their capacity (every second)

### v2.5

- 余量并发全量查询：拉取课程时 5 线程并发查询全部课程实时余量（约 5-15 秒，带进度显示）/ Concurrent full capacity query: 5 threads fetch live remaining counts for all courses on fetch (~5-15s with progress)
- 勾选课程每秒自动刷新余量（只查勾选课程，请求量可控；抢课进行时暂停）/ Selected courses auto-refresh every second (only selected courses, paused during rush)
- 时间设置升级为「方案A+C」：拉取课程时自动解析选课公告时间填入 + 智能输入框支持粘贴 `2026-12-05 07:00:00` / `2026-12-05 07:00` / `07:00`（今天）/ Smart time setting: auto-fills open time from the announcement + paste-friendly input supporting common formats
- 保留「1分钟后」「5分钟后」快捷按钮和「清空」按钮 / Kept "1 min" / "5 min" quick buttons and added "Clear"
- 自动刷新日志静默（不刷屏）/ Auto-refresh logging is silent (no spam)

### v2.4

- 修复余量显示错误：选课页面 HTML 的「已选人数」是静态快照（全为 0），工具误算余量=容量；改用 SearchCourse 接口查询实时已选人数（其 `remaining` 字段实际是已选人数）/ Fixed wrong capacity display: the "taken" column in page HTML is a static snapshot (all zeros), making remaining equal capacity; now uses SearchCourse API for real taken counts (its `remaining` field is actually the taken count)
- 新增「刷新余量」按钮：勾选课程后一键查询真实剩余名额 / Added "Refresh Capacity" button: one-click real remaining seats for selected courses
- 解析页面 HTML 时余量标记为未知（-1），UI 显示「-」提示需刷新 / Page-parsed capacity marked unknown (-1), UI shows "-" until refreshed
- 实测：容量 90 / 已选 88 / 余量 2，容量 45 / 已选 44 / 余量 1 / Verified: 90 cap / 88 taken / 2 left, 45 cap / 44 taken / 1 left

### v2.3

- 简化勾选：删除主选/备选两列，改为单列「选」，勾哪个抢哪个 / Simplified selection: single "Select" column instead of primary/backup columns
- 时间设置优化：日期+时间输入框（支持粘贴）+「1分钟后」「5分钟后」快捷按钮 / Time setting: date + time inputs (paste-friendly) plus "1 min" / "5 min" quick buttons
- 窗口自适应屏幕比例，支持自由缩放 / Adaptive window sized by screen ratio, freely resizable
- 秒抢日志每 3 秒输出实际提交速率（次/秒）/ Rush logs actual submission rate (req/s) every 3 seconds
- 拉取课程时 Cookie 过期也会弹窗提醒 / Cookie expiry popup also works when fetching courses
- 移除未使用的 find_course 方法，清理冗余代码 / Removed unused find_course method

### v2.2

- 修复余量解析：兼容页面 `&nbsp;` 等 HTML 实体，满员正确显示 0/40 / Fixed capacity parsing: handles `&nbsp;` entities, full courses correctly show 0/40
- 删除捡漏模式，只保留秒抢，30 秒未中自动结束 / Removed scavenge mode, rush only, auto-stops after 30s
- 秒抢判断改用课程名+班号，防止 dcid 变化导致重复尝试 / Rush matching by course name + section to survive dcid changes
- 多课程提交加入间隔，防止单轮请求过密触发 -555 / Throttled multi-course submission to avoid -555
- 日志降噪：仅未知返回打印原始值 / Log noise reduction: raw response only for unknown returns
- Cookie 过期弹窗提醒 / Cookie expiry popup alert
- 余量刷新间隔优化为 10 轮，未勾选时复用已加载页面 / Capacity refresh every 10 rounds; reuse loaded page when nothing selected

### v2.1

- 通用版重构：删除内置课程数据、班级查找、选课个数限制 / General refactor: removed built-in data, class lookup, course count limits
- 新增「拉取课程」「课程搜索」「全选」「清空」 / Added fetch, search, select-all and clear buttons
- 开始时间默认留空 / Open time left empty by default
- 适配教务系统最新返回码（-51 成功、-204/-203/-199 等） / Adapted to latest return codes (-51 success, -204/-203/-199 etc.)

### v2.0

- 主选/备选双列、秒抢、-555 自动减速、Cookie 智能处理、时间校准 / Primary & backup columns, rush grab, -555 auto-throttle, smart Cookie handling, time calibration

## 🛠️ 技术栈 | Tech Stack

- Python + requests（纯接口调用，不装浏览器）/ Pure API calls, no browser
- tkinter（UI，Python 自带）/ UI, bundled with Python
- PyInstaller（打包成单 exe）/ Packaged into a single exe

## 🔧 从源码运行 | Run from source

不想下载打包版？可以直接跑源码（适合想改代码的同学）：

Don't want the packaged version? Run directly from source (suitable for those who want to tweak the code):

```bash
# 1. 装 Python 3.10+ / Install Python 3.10+
# 2. 装依赖 / Install dependencies
pip install requests
# 3. 运行 / Run
python main.py
```

## 📄 License

MIT — 随便用，抢不到不背锅，作者也不一定抢得到。
MIT — Do whatever, we don't take the blame if you miss a course. The author might not get one either.

---

made by [112114141](https://github.com/112114141)[左晟宇] with ❤️