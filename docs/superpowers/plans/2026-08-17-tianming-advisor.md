# 天命顾问 Skill 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建「天命顾问」Claude Code Skill——个人决策咨询工具。用户问「该不该做 / 现在适不适合 / 这个方向对不对」，它综合八字+十神+大运流年+西洋星盘（太阳/月亮/上升）+健壮性认知系统+国学框架，输出结构化参考建议。

**Architecture:** 确定性计算（八字排盘 + 西洋占星）由 Node 脚本完成，SKILL.md 编排 LLM 解读。排盘/占星**绝不靠 LLM 猜**——这是所有命理 skill 的共同铁律。知识层（十神/大运/健壮性/国学/星盘解读规则）放 `references/`，由 LLM 结合脚本数据和这些规则综合输出。

**Tech Stack:** Node.js ≥18，`lunar-typescript`（经 bazi-ziwei 引擎），`astronomia@4.2.0`（西洋占星，MIT），`js-yaml`（读配置），PowerShell 安装脚本。

**参考设计:** `docs/superpowers/specs/2026-08-17-tianming-advisor-design.md`

---

## 最终目录结构

在 `E:\Hello World` 下开发，完成后安装到 `~/.claude/skills/tianming-advisor/`：

```
tianming-advisor/
├── SKILL.md                 # 决策咨询编排（LLM 入口）
├── config.yaml              # 出生信息 + 人格档案
├── package.json             # 根包：js-yaml + astronomia
├── install.ps1              # 安装到 ~/.claude/skills/
├── scripts/
│   ├── chart.js             # 调 engine 排盘 → 输出 bazi JSON
│   └── astro.js             # 西洋占星 → 太阳/月亮/上升星座
├── engine/
│   └── calculator/          # 克隆 dzcmemory-web/bazi-ziwei-skill 的 calculator/
│       ├── package.json     # (自带，deps: lunar-typescript)
│       └── dist/run-chart.js  # (仓库已含预编译产物)
└── references/
    ├── shishen.md           # 十神解读规则
    ├── dayun-liunian.md     # 大运流年解读
    ├── jianzhuang.md        # 健壮性认知系统（用户方法论）
    ├── guoxue.md            # 国学决策框架（易经/道德经/孙子）
    └── xingzuo.md           # 西洋星盘解读（太阳/月亮/上升）
```

**关键决策记录：**
- **真太阳时**：引擎 `bazi-ziwei` 明确用**钟表时间**不做真太阳时校正（其 README 声明）。深圳（东经 114.06°）比标准经线 120°E 西约 5.94°，真太阳时约比钟表时慢 24 分钟：11:00 时钟 → 约 10:36 真太阳时，正落在巳时(9-11)与午时(11-13)边界。**默认跟随引擎（钟表时间 11:00 = 午时）**；此点写入 SKILL.md 作「时辰边界说明」，是否启用真太阳时留给用户日后决定。出生地经度用于西洋占星上升星座计算（必需）。
- **性别**：引擎 `--gender` 决定大运顺逆排法，**必须**用户确认（config.yaml 中 `gender` 字段，暂默认 `male` 待确认）。
- **排盘引擎许可证**：`bazi-ziwei-skill` 为 MIT，可安全复用；克隆时保留其 LICENSE/NOTICE。

---

## Task 1: 搭建目录骨架 + 接入排盘引擎

**Files:**
- Create: `tianming-advisor/package.json`
- Create: `tianming-advisor/config.yaml`
- Create: `tianming-advisor/scripts/chart.js`
- Bash: 克隆引擎到 `tianming-advisor/engine/`

- [ ] **Step 1: 创建根目录与 package.json**

```bash
mkdir -p "E:\Hello World\tianming-advisor\scripts"
mkdir -p "E:\Hello World\tianming-advisor\references"
```

`tianming-advisor/package.json`:
```json
{
  "name": "tianming-advisor",
  "version": "0.1.0",
  "private": true,
  "description": "天命顾问 — 个人决策咨询 Skill（八字+星盘+健壮性系统+国学）",
  "scripts": {
    "chart": "node scripts/chart.js",
    "astro": "node scripts/astro.js"
  },
  "dependencies": {
    "astronomia": "^4.2.0",
    "js-yaml": "^4.1.0"
  }
}
```

- [ ] **Step 2: 克隆排盘引擎**

```bash
cd "E:\Hello World\tianming-advisor"
git clone --depth 1 https://github.com/dzcmemory-web/bazi-ziwei-skill.git engine
```

验证目录存在：`ls engine/calculator/dist/run-chart.js` 应存在（仓库含预编译 dist）。

- [ ] **Step 3: 安装引擎依赖**

```bash
cd "E:\Hello World\tianming-advisor\engine\calculator"
npm install
```

预期：安装 `lunar-typescript` 成功，无错误。

- [ ] **Step 4: 安装根包依赖**

```bash
cd "E:\Hello World\tianming-advisor"
npm install
```

预期：安装 `astronomia`、`js-yaml` 成功。

- [ ] **Step 5: 写 config.yaml（出生信息 + 人格档案）**

`tianming-advisor/config.yaml`:
```yaml
birth:
  year: 2004
  month: 5
  day: 4
  hour: 11        # 24 小时制，本地钟表时间
  minute: 0
  gender: male    # 待用户确认（决定大运顺逆）
  timezone_offset: 8   # 中国标准时间 UTC+8
  note: 阳历生日，深圳福田，11:00 整（用户 2026-08-17 确认）
location:
  name: 深圳市福田区
  latitude: 22.54     # 北纬，用于上升星座
  longitude: 114.06   # 东经，用于上升星座与地方恒星时
personality:
  mbti: ENFJ-T
  holland: RAS
  drivers: [成长学习, 自由灵活, 意义感]
  traits:
    - ENFJ-T 动荡型：易自我怀疑，需客观反馈对冲
    - 重意义感，抗拒无聊重复
    - 需要框架与结构，非散漫型
  jianzhuang_source: 个人认知体系/健壮性认知系统.md
```

- [ ] **Step 6: 写 scripts/chart.js（排盘包装器）**

`tianming-advisor/scripts/chart.js`:
```js
// 读取 config.yaml → 调 engine 排盘 → 输出 bazi JSON（只取需要的字段，省 token）
const { execFileSync } = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const yaml = require('js-yaml');

const ROOT = path.resolve(__dirname, '..');
const config = yaml.load(fs.readFileSync(path.join(ROOT, 'config.yaml'), 'utf8'));
const b = config.birth;

const calculatorDir = path.join(ROOT, 'engine', 'calculator');
const engineScript = path.join(calculatorDir, 'dist', 'run-chart.js');
const args = [
  engineScript,
  `--year=${b.year}`, `--month=${b.month}`, `--day=${b.day}`,
  `--hour=${b.hour}`, `--minute=${b.minute}`, `--gender=${b.gender}`,
];
const stdout = execFileSync('node', args, { cwd: calculatorDir, encoding: 'utf8' });
const chart = JSON.parse(stdout);
if (!chart || !chart.bazi) {
  console.error('引擎未返回有效 bazi 数据。stdout=' + stdout.slice(0, 500));
  process.exit(1);
}
console.log(JSON.stringify({
  bazi: chart.bazi,
  enrichment: chart.bazi.enrichment || null,
  ziwei: chart.ziwei || null,
}, null, 2));
```

- [ ] **Step 7: 验证排盘脚本**

```bash
cd "E:\Hello World\tianming-advisor"
npm run chart
```

预期：输出 JSON，含 `bazi.siZhu`（四柱，注意实际字段名是 siZhu/shiShen 驼峰式，非 pillars/shishen）、`bazi.shiShen`（十神）、`bazi.dayun`（大运，含 startAge/startYear/endYear）、`bazi.enrichment`（格局/旺衰）。若 JSON 字段名与预期不同，用 `node engine/calculator/dist/run-chart.js --help` 或读 `engine/calculator/dist/run-chart.js` 源码确认实际字段名后修正 `chart.js` 输出。后续 Task 3/4 引用命盘字段时一律用实测名：`bazi.siZhu`、`bazi.shiShen`、`bazi.dayun[].startAge/startYear/endYear`、`bazi.enrichment.格局/旺衰`。

- [ ] **Step 8: 提交**

```bash
cd "E:\Hello World"
git add tianming-advisor/package.json tianming-advisor/config.yaml tianming-advisor/scripts/chart.js
git commit -m "feat: 天命顾问骨架 + 排盘引擎接入 + 排盘脚本"
```

> 注意：`engine/` 克隆目录体积大，提交前确认 `.gitignore` 是否排除，或直接不提交 `engine/` 内容（安装时靠 install.ps1 拉取）。建议 `tianming-advisor/.gitignore` 加 `engine/` 和 `node_modules/`。

---

## Task 2: 西洋占星脚本（scripts/astro.js）

**Files:**
- Create: `tianming-advisor/scripts/astro.js`

核心算法用 `astronomia@4.2.0`：太阳/月亮黄经 → 星座；地方恒星时 → 上升点。

- [ ] **Step 1: 写 astro.js**

`tianming-advisor/scripts/astro.js`:
```js
// 由 config.yaml 出生信息计算：太阳星座 / 月亮星座 / 上升星座
const path = require('node:path');
const fs = require('node:fs');
const yaml = require('js-yaml');
const A = require('astronomia');

const ROOT = path.resolve(__dirname, '..');
const config = yaml.load(fs.readFileSync(path.join(ROOT, 'config.yaml'), 'utf8'));
const b = config.birth;
const loc = config.location;

const ZODIAC = ['白羊','金牛','双子','巨蟹','狮子','处女','天秤','天蝎','射手','摩羯','水瓶','双鱼'];
function zodiac(deg) {
  const idx = Math.floor(((deg % 360) + 360) % 360 / 30);
  return ZODIAC[idx];
}
const D2R = Math.PI / 180, R2D = 180 / Math.PI;
function norm360(d) { return ((d % 360) + 360) % 360; }

// 本地时间 → UTC 的 JS Date（UTC 纪元毫秒）
const localMs = Date.UTC(b.year, b.month - 1, b.day, b.hour, b.minute, 0);
const utcMs = localMs - b.timezone_offset * 3600 * 1000;
const jd = A.julian.DateToJDE(new Date(utcMs));

// 太阳/月亮黄经
const sunLon = norm360(A.solar.apparentLongitude(A.julian.JDE(jd)));
const moonLon = norm360(A.moon.trueLongitude(A.julian.JDE(jd)));

// 地方恒星时（LST = GMST + 东经）
const gmstDeg = norm360(A.sidereal.greenwichMeanSiderealTime(jd));
const lstDeg = norm360(gmstDeg + loc.longitude);
const ramc = lstDeg; // 天顶的赤经 ≈ LST

// 黄赤交角（近似常数，精度足够）
const eps = 23.4393;
// 上升点黄经公式
const ascRad = Math.atan2(
  Math.cos(ramc * D2R),
  -(Math.sin(ramc * D2R) * Math.cos(eps * D2R) + Math.tan(loc.latitude * D2R) * Math.sin(eps * D2R))
);
const ascLon = norm360(ascRad * R2D);

console.log(JSON.stringify({
  birth: { year: b.year, month: b.month, day: b.day, hour: b.hour, minute: b.minute, jd },
  sun: { longitude: +sunLon.toFixed(2), sign: zodiac(sunLon) },
  moon: { longitude: +moonLon.toFixed(2), sign: zodiac(moonLon) },
  rising: { longitude: +ascLon.toFixed(2), sign: zodiac(ascLon) },
  note: '太阳/月亮黄经来自 astronomia；上升用标准公式，结果需与权威在线星盘交叉核对',
}, null, 2));
```

- [ ] **Step 2: 运行并记录输出**

```bash
cd "E:\Hello World\tianming-advisor"
npm run astro
```

预期输出（示例结构，数值需实测）：
```json
{
  "birth": { "year": 2004, "month": 5, "day": 4, "hour": 11, "minute": 0, "jd": 2453129.6 },
  "sun": { "longitude": 43.94, "sign": "金牛" },
  "moon": { "longitude": ..., "sign": "..." },
  "rising": { "longitude": ..., "sign": "..." }
}
```

- [ ] **Step 3: 交叉核对上升/月亮星座**

用在线权威星盘（如 astro-seek.com 或 astro.com，输入 2004-05-04 11:00 深圳）核对太阳/月亮/上升星座。**若上升星座偏差 >1 个星座，检查公式符号**——这是最容易出错的点（不同资料 atan2 参数符号可能相反）。核对结果写入 `config.yaml` 的 `birth.note` 或本文件注释。

- [ ] **Step 4: 提交**

```bash
cd "E:\Hello World"
git add tianming-advisor/scripts/astro.js tianming-advisor/config.yaml
git commit -m "feat: 西洋占星脚本 — 太阳/月亮/上升星座"
```

---

## Task 3: 知识层 references/（5 个解读规则文件）

**Files:**
- Create: `tianming-advisor/references/shishen.md`
- Create: `tianming-advisor/references/dayun-liunian.md`
- Create: `tianming-advisor/references/jianzhuang.md`
- Create: `tianming-advisor/references/guoxue.md`
- Create: `tianming-advisor/references/xingzuo.md`

这些文件是 LLM 解读的「规则库」。内容用标准命理/国学知识，健壮性系统用用户原始方法论。

- [ ] **Step 1: shishen.md（十神解读）**

内容要求（结构化）：
- 十神列表与定义：比肩/劫财/食神/伤官/正财/偏财/正官/七杀/偏印/正印
- 每个十神的：正面含义 / 负面含义 / 出现时的性格倾向 / 在事业·财运·人际中的表现
- 十神与 MBTI/性格的类比映射（例：食神/伤官 ≈ 艺术创造表达（霍兰德 A）；正官/七杀 ≈ 框架与规则（ENFJ J）；偏财 ≈ 市场机会）
- 格式：Markdown 表格 + 每项一段解读

- [ ] **Step 2: dayun-liunian.md（大运流年解读）**

内容要求：
- 大运：十年一变，看人生阶段主题；顺排/逆排由性别+年干阴阳决定
- 流年：每年一柱，看当年引动的十神与五行
- 流月/流日：可选深度
- 「引动」概念：流年大运的天干地支与命局发生合/冲/刑/害时，对应十神「被引动」
- 决策用法：问时机时，看当前大运主题 + 流年引动哪个十神（如偏财当令 → 求财/合作时机）
- 附：命盘 JSON 中 `bazi.dayun` 的字段说明（startAge/endAge/startYear/endYear），教 LLM 怎么读脚本输出的数据

- [ ] **Step 3: jianzhuang.md（健壮性认知系统 — 用户原始方法论）**

内容要求：**浓缩转录用户的 `健壮性认知系统.md`**（完整内容见 Obsidian `C:\Users\Administrator\Documents\本地知识库\个人认知体系\个人认知体系\健壮性认知系统.md`），保留：
- 本体论：基本盘（根）/ 市场环境（风）/ 信号（叶）—— 心法：永远区分根与叶
- 认知论：过拟合（人心）vs 健壮性（道心）—— 心法：追求健壮警惕过拟合
- 实践论五步：解码→建模→执行→复盘→升维
- 动力论：外部驱动 vs 兴趣导航 —— 心法：追随兴趣导航
- 终极心法对照表（人心/道心 五场景）
- 三检验标准：通 / 简 / 活
- 顶部标注：**本文件内容来自用户个人方法论，决策输出必须引用**，标注来源

- [ ] **Step 4: guoxue.md（国学决策框架）**

内容要求（结构化，每条带一句原文+白话+决策用法）：
- 易经/周易：时·位·中·正（看时机与位置）；「潜龙勿用」「飞龙在天」等爻辞的时机隐喻
- 道德经：「人法地，地法天，天法道，道法自然」（顺势）；「知足不辱，知止不殆」（知止）；「飘风不终朝，骤雨不终日」（波动终会平复）
- 孙子兵法：「先胜而后求战」「知彼知己，百战不殆」「昔之善战者，先为不可胜」（先胜后战）
- 每条末尾给「决策用法」一行，教 LLM 何时调用哪条

- [ ] **Step 5: xingzuo.md（西洋星盘解读）**

内容要求：
- 太阳星座：核心自我/人生方向（金牛：稳、实、重享受与积累）
- 月亮星座：内在情绪/本能反应
- 上升星座：外在面具/给人第一印象/人生起步方向
- 三者的「决策运用」：太阳=我想做什么，月亮=我情绪上安不安全，上升=别人看我怎么动
- 与 ENFJ-T/霍兰德 的映射提示（例：上升金牛的外在稳健 vs ENFJ 内在的热情，构成张力点）
- 注：数据由 `scripts/astro.js` 计算，本文件只写解读规则，不写具体星座值

- [ ] **Step 6: 提交**

```bash
cd "E:\Hello World"
git add tianming-advisor/references/
git commit -m "feat: 知识层 references — 十神/大运流年/健壮性系统/国学/星盘"
```

---

## Task 4: SKILL.md（决策咨询编排）

**Files:**
- Create: `tianming-advisor/SKILL.md`

- [ ] **Step 1: 写 SKILL.md**

`tianming-advisor/SKILL.md` 要点：
- frontmatter：
  - `name: tianming-advisor`
  - `description`：触发场景（个人决策咨询：该不该做X / 现在适不适合 / 这个方向对不对 / 时机判断 / 想结合八字、星盘、国学智慧看一个决定）；注明「非娱乐算命，是结合命理时机+个人方法论+人格档案的决策参考」
- 正文结构：
  1. **何时触发**：决策类问题 + 可结合命理时机；不触发：单纯查星座娱乐/严肃医疗法律建议
  2. **必需输入**：用户的决策问题（出生信息已在 config.yaml，一般无需再问；首次可让用户复核）
  3. **执行流程**：
     - Step 0 读取 `config.yaml` 了解用户基线（出生/人格/方法论）
     - Step 1 运行 `node scripts/chart.js` 取排盘 JSON（四柱/十神/大运/格局）
     - Step 2 运行 `node scripts/astro.js` 取太阳/月亮/上升
     - Step 3 读取 `references/` 五份规则，加载解读框架
     - Step 4 综合输出（模板见下）
  4. **输出模板（五段 + 免责）**：
     - ① 时机结论（命理轨）：当前大运主题 + 流年引动十神 → 时机倾向
     - ② 自身匹配度（十神 + 人格 ENFJ-T/RAS + 星盘）：这事跟你本性合不合，指出 -T 自我怀疑等判断偏差
     - ③ 风险点：动根还是动叶？条件齐不齐？（借健壮性系统）
     - ④ 决策建议：结合国学框架，带一句原文出处；给「可做的第一步」（小步验证）
     - ⑤ 三检验自检：通/简/活 各一句
     - 免责声明：命理为传统文化参考，非科学依据；重大决定请结合理性判断与专业意见
  5. **时辰边界说明**：本 skill 八字排盘用钟表时间（引擎默认），深圳真太阳时约慢 24 分钟，11:00 在巳午边界；如需真太阳时可日后调整
  6. **风格**：像一位懂命理又懂你方法的顾问，口语、直接、不说教、不贩卖焦虑

- [ ] **Step 2: 自检 SKILL.md 是否包含输出模板全部五段**

- [ ] **Step 3: 提交**

```bash
cd "E:\Hello World"
git add tianming-advisor/SKILL.md
git commit -m "feat: SKILL.md 决策咨询编排 — 五段输出模板+免责声明"
```

---

## Task 5: 安装脚本 install.ps1

**Files:**
- Create: `tianming-advisor/install.ps1`

- [ ] **Step 1: 写 install.ps1**

```powershell
# 安装 天命顾问 到 ~/.claude/skills/tianming-advisor/
$src = Join-Path $PSScriptRoot (Split-Path $PSScriptRoot -Leaf)
$dst = Join-Path "$HOME\.claude\skills" "tianming-advisor"
if (Test-Path $dst) { Remove-Item -Recurse -Force $dst -Confirm:$false }
Copy-Item -Recurse -Force $src $dst
# 若目标缺 node_modules，则在目标位置装依赖
if (-not (Test-Path (Join-Path $dst "node_modules"))) {
  Push-Location $dst
  npm install
  Pop-Location
}
if (-not (Test-Path (Join-Path $dst "engine\calculator\node_modules"))) {
  Push-Location (Join-Path $dst "engine\calculator")
  npm install
  Pop-Location
}
Write-Host "已安装到 $dst"
```

- [ ] **Step 2: 运行安装**

```bash
cd "E:\Hello World\tianming-advisor"
powershell -ExecutionPolicy Bypass -File install.ps1
```

预期：`已安装到 C:\Users\Administrator\.claude\skills\tianming-advisor`

- [ ] **Step 3: 验证安装目录**

```bash
ls "$HOME\.claude\skills\tianming-advisor\SKILL.md"
ls "$HOME\.claude\skills\tianming-advisor\scripts"
ls "$HOME\.claude\skills\tianming-advisor\references"
```

- [ ] **Step 4: 提交**

```bash
cd "E:\Hello World"
git add tianming-advisor/install.ps1
git commit -m "feat: 安装脚本 — 部署到 ~/.claude/skills/tianming-advisor"
```

---

## Task 6: 端到端冒烟测试

**Files:**
- Bash: 直接执行脚本验证数据
- Manual: 在 Claude Code 里以 skill 方式实测一次咨询

- [ ] **Step 1: 脚本冒烟（确认数据管线全通）**

```bash
cd "$HOME\.claude\skills\tianming-advisor"
npm run chart    # 预期输出 bazi JSON（四柱/十神/大运）
npm run astro    # 预期输出 太阳/月亮/上升
```

- [ ] **Step 2: 真实决策问题实测**

以用户最近的真实决策为例（如「8 月底辞职去全职做羽毛球 AI 项目，这个时机怎么看？」）走一遍 SKILL.md 流程，人工核对输出是否包含五段模板 + 免责声明。

- [ ] **Step 3: 修正任何问题后提交**

```bash
cd "E:\Hello World"
git add tianming-advisor/
git commit -m "fix: 冒烟测试修正"
```

---

## Task 7: 记录会话与收尾

- [ ] **Step 1: 更新项目记忆**（本次 skill 设计与实现已落盘，会话记录写入 memory）
- [ ] **Step 2: 告知用户使用方式**：下次新会话直接说「用天命顾问看看该不该接这个单」即可触发

---

## 自审记录

- **Spec 覆盖**：设计文档四层架构（排盘引擎/个人数据/双轨知识层/编排层）→ Task 1（引擎）/ Task 2（星盘）+config（个人数据）/ Task 3（知识层）/ Task 4（SKILL.md 编排）✓；交互流程五段输出 → SKILL.md 模板 ✓；安装 → Task 5 ✓；成功标准 → Task 6 ✓；免责/伦理 → SKILL.md ✓
- **占位符扫描**：无 TBD/TODO；references 内容以「内容要求」清单给出（属知识产物，执行时按标准命理/国学知识写入，健壮性系统转录自用户原始文件）
- **类型一致性**：脚本路径 `scripts/chart.js`、`scripts/astro.js` 在 config/SKILL.md/package.json 中一致；config 字段 `birth.gender` 在 chart.js 中被读取 ✓
