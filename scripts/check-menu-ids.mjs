#!/usr/bin/env node
/**
 * 菜单加购 id 唯一性检查。
 *
 * 背景：加购用 id 去重（CartContext.addItem 命中同 id 就 qty+1），一旦两条菜拿到
 * 同一个 id，顾客分两次加会合并成一条、单价取先加那档，总价直接算错。
 * 2026-12 曾出现过 Party Tray 24pcs / 48pcs 同名撞 id 的问题，这个脚本防回归。
 *
 * 做法：从 menu.tsx 里切出 FEATURED / SECTIONS 两块数据，正则捞出所有 id 声明，
 * 断言数量、唯一性、格式，以及每条 row 都写了 id。
 * 属于启发式检查（不是 AST 解析），故意保持零依赖，够用就行。
 */
import fs from "node:fs";
import path from "node:path";

const FILE = path.join(
  path.dirname(new URL(import.meta.url).pathname),
  "..",
  "artifacts/hungry-ninja/src/components/menu.tsx",
);

const EXPECTED_FEATURED = 3;
const EXPECTED_ROWS = 77;
const EXPECTED_TOTAL = EXPECTED_FEATURED + EXPECTED_ROWS;

const src = fs.readFileSync(FILE, "utf8");
const dataStart = src.indexOf("const FEATURED");
const dataEnd = src.indexOf("function AddButton");
if (dataStart < 0 || dataEnd < 0) {
  console.error("✗ 找不到 FEATURED / SECTIONS 数据块，menu.tsx 结构是否变了？");
  process.exit(1);
}
const data = src.slice(dataStart, dataEnd);

const ids = [...data.matchAll(/\bid:\s*"([^"]*)"/g)].map((m) => m[1]);
const featuredCount = (src.slice(dataStart, src.indexOf("const SECTIONS")).match(/^\s+id:/gm) || []).length;
const rowCount = (src.slice(src.indexOf("const SECTIONS"), dataEnd).match(/^\s+\{ id:/gm) || []).length;

const errors = [];
if (rowCount !== EXPECTED_ROWS) {
  errors.push(`菜单条目数量变了：期望 ${EXPECTED_ROWS} 条，实际 ${rowCount} 条（新增/删除菜品请同步更新本脚本的期望值）`);
}
if (featuredCount !== EXPECTED_FEATURED) {
  errors.push(`招牌条目数量变了：期望 ${EXPECTED_FEATURED} 条，实际 ${featuredCount} 条`);
}
if (ids.length !== EXPECTED_TOTAL) {
  errors.push(`id 声明数量：期望 ${EXPECTED_TOTAL} 个，实际 ${ids.length} 个（有条目漏写 id）`);
}
const emptyIds = ids.filter((id) => id.trim() === "");
if (emptyIds.length) errors.push(`存在空 id：${emptyIds.length} 个`);

const badFormat = ids.filter((id) => !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id));
if (badFormat.length) errors.push(`id 格式不合规（要求 kebab-case）：${badFormat.map((i) => `"${i}"`).join(", ")}`);

const seen = new Map();
for (const id of ids) seen.set(id, (seen.get(id) ?? 0) + 1);
const duplicates = [...seen].filter(([, n]) => n > 1);
if (duplicates.length) {
  errors.push(
    `id 重复：${duplicates.map(([id, n]) => `"${id}" ×${n}`).join(", ")} —— 同名不同规格的菜必须各自给一个 id`,
  );
}

if (errors.length) {
  console.error(`✗ 菜单 id 检查未通过（${ids.length} 个 id）：`);
  for (const e of errors) console.error(`  - ${e}`);
  process.exit(1);
}

console.log(`✓ 菜单 id 检查通过：${EXPECTED_FEATURED} 条招牌 + ${EXPECTED_ROWS} 条菜单 = ${ids.length} 个 id，全部唯一且为 kebab-case`);
