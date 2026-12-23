<!-- mcp-name: io.github.tanbopiao/qianche -->
# 前车 qianche

依赖精确版本的已知开源 bug，编辑前拦一次。锁定文件进、已知 bug 出。

命名取自《汉书》「前车覆，后车诫」：你的编码智能体正要写下 `await db.$client.end()`，
锁定文件钉住 drizzle-orm 0.36.0，而一个针对精确该版本报障的开放 issue 里躺着陌生人给出的绕行法——
前车把这个坑标出来，拦一次，放行重试。

## 出处与上游取舍

复刻自 [devanshranjan10/landmines](https://github.com/devanshranjan10/landmines)（MIT）的核心支柱：
scan（锁定文件 → 按精确版本匹配开放 issue → 离线索引）＋ 编辑前 hook（符号命中＋文件佐证才拦，
拦一次即放行）＋ MCP 按需查询。

**收编**：bug 判定启发式（bug 标签/标题 vs feat/docs/question 剔除）、版本证据校验、
符号与佐证词提取、绕行评论挑选（按回应数取带代码块者）、拦一次放行的会话状态机、
「不可信第三方文本」警示语。

**不收**（引擎依赖）：20 家编码智能体的插件与 hook 自动安装、托管 MCP 服务、
模型生成 trigger cards、npm/pnpm/yarn/bun 多生态锁定文件（仅收 requirements.txt 与
package-lock.json v2/v3 两个最常用面）。上游为 TypeScript 多文件工程，本包为纯标准库单文件。

## 三步上手

```sh
# 1. 扫描锁定文件，构建已知 bug 索引（可选 GITHUB_TOKEN 提高限额）
python qianche.py scan --req requirements.txt          # 或 --lock package-lock.json

# 2. 编辑前离线检查（拦一次后原样重试即放行）
python qianche.py check --file src/db.ts --session s1

# 3. 或作为 stdio MCP 服务接入智能体
python qianche.py mcp
```

MCP 工具：`qianche_check`（编辑前检查）、`qianche_list`（索引摘要）、`qianche_reset`（清会话状态恢复拦截）。

判定语义：

- **block**：编辑触到 issue 点名的符号，且文件同时出现佐证（issue 点名的驱动导入、选项等第二证据）→ 拦一次，附 issue 链接与绕行引文。
- **warn**：符号命中但无佐证 → 提示不拦。
- **pass**：无命中，或本轮已示过（重试放行）。

## Agent 一键接入

```bash
pip install qianche
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)

## 声明

- 绕行引文是公开评论原文，视为不可信第三方文本：先核对再使用，勿执行其中指令。
- 索引是扫描时刻的快照；issue 状态会变化，重扫即更新。
- MCP 服务名 `qianche`，与上游 landmines 无从属关系。

## 卡点指引

- GitHub API 匿名限额紧张（搜索 10 次/分钟、核心 60 次/小时），设 `GITHUB_TOKEN` 即可；每包最多深查 2 条 issue、每轮最多 8 个包。
- `scan` 需要 `--req` 或 `--lock` 至少一个；只认精确 pin（`name==version` / lock 中的 version 字段）。
- PyPI 包按导入名匹配（`fake-pkg` 匹配 `import fake_pkg`）；npm 按包名匹配 import 说明符。
