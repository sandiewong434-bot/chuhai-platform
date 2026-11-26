# NEV 产业出海数据平台 · 目录契约

> 本目录是「腾讯云 Lighthouse 数据平台」的**本地 staging 版**，结构与云端目标 `/srv/nev-platform/` 完全一致。
> 一旦 Lighthouse 连接器授权完成，整目录可直接同步上云。
> 本契约同时服务于四类未来能力：**数据自动采集 agent / 算法本体库 / 全栈部署 / 看板前端**。

---

## 一、目录结构（权威 schema）

```
nev-platform/
├── README.md                 # 本文件：目录契约（所有角色必须遵守）
├── data/
│   ├── raw/                  # 原始数据（只读、不可改写）
│   │   ├── UNComtrade源/      # UN Comtrade 全球 NEV 全产业链（2019–2025）
│   │   │   ├── UNComtrade/        # 分年报 / 分国别明细 / 报告国汇总 / 字典
│   │   │   ├── 存储/              # 存储领域 HS 码清单、reporters、采集说明
│   │   │   └── 全行业/            # HS 全量 6 位码、伙伴国字典、采集说明
│   │   └── manifest.json      # 原始文件清单（路径+体积，自动生成）
│   ├── processed/            # 清洗/聚合后的结构化数据（agent 与看板读取这里）
│   └── docs/                 # 元数据：交付说明、拆分说明、HS 字典、口径
├── agents/                  # 未来：数据自动采集 agent（抓取/增量更新）
├── algorithms/              # 未来：算法本体库（模型/特征/规则沉淀）
└── app/                     # 未来：全栈 + 看板前端
```

---

## 二、各层职责与约定（写给未来的 agent / 看板）

### 1. `data/raw/` —— 原始层（只读）
- **禁止改写、禁止删除**原始文件；任何加工产物都落到 `processed/`。
- 新增原始数据 → 放入对应子域目录，命名遵循既有惯例（如 `UNComtrade_全球NEV全产业链_整合_分国别明细_YYYY.csv`）。
- `manifest.json` 由脚本自动维护，记录每个原始文件的相对路径与体积，用于增量比对。

### 2. `data/processed/` —— 加工层（可读写）
- 采集 agent 与算法库的输出统一落这里，按主题分子目录，例如：
  - `processed/trade/`：按年/国别聚合的贸易额矩阵
  - `processed/metrics/`：派生指标（CAGR、份额、依赖度等）
- 文件格式优先 **Parquet / 列式 CSV**，附带 `_schema.json` 说明字段口径。

### 3. `data/docs/` —— 元数据层
- 集中放置口径说明、字典、HS 码表，供算法库与看板查表，避免散落。
- 当前含：UNComtrade 交付说明、拆分说明、伙伴国中文对照字典、HS 全量码表。

---

## 三、关键口径（来自交付说明，务必遵守）
1. **叶级 6 位 HS 编码**，不含父码，避免父子重复计数。
2. **已剔除 partnerCode=0 的"世界合计"行**——与分伙伴国明细等值，保留会翻倍。
3. 出口为 **FOB 离岸价**，进口为 **CIF 到岸价**，**不可直接相减求净值**。
4. **2025 年数据仅部分国家发布**；中国（报告国）2025 尚未发布，序列截至 2024。
5. 数量单位各国申报口径不一，**跨国加总仅供参考，金额优先**。
6. 印度统一标注"印度"（编码 699）；356 为 1974 前历史码，已单独标注。

---

## 四、上云同步（Lighthouse 连接器授权后执行）
目标路径 `/srv/nev-platform/`，建议命令（待连接器就绪后由运维专家执行）：
```bash
# 整目录上传到实例（示意，具体工具以 Lighthouse MCP 为准）
rsync -avz nev-platform/ <lighthouse-instance>:/srv/nev-platform/
```
首传后，采集 agent 只需增量同步 `data/raw/` 新增文件与 `data/processed/` 产物。

---

## 五、入库范围与数据重建（2026-11 补充）

本目录**只收录代码与文本资产**：分析脚本、看板、目录契约、数据清单（`data/raw/manifest.json`）、元数据与字典。
**658MB 原始 UN Comtrade 数据不入库**——公开仓库体积过大，且该数据源本身公开可重建。

复现步骤：
```bash
# 1. 从 UN Comtrade 重新拉取原始数据，放到 data/raw/UNComtrade源/ 下
#    目录结构以本 README「目录结构」一节为准
# 2. 生成清单
python3 scripts/gen_manifest.py
# 3. 生成看板与结果 JSON
python3 scripts/nev_analysis.py
```
脚本均支持环境变量覆盖路径（`NEV_DATA` / `NEV_OUT` / `NEV_PLATFORM_ROOT`），不写死本机目录。

---

*本 README 即"目录契约"：任何角色（人 / agent / 看板）写入本平台前先读它。*
