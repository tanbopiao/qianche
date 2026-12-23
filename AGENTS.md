# AGENTS.md — 给智能体的仓库说明

**qianche**：前车 qianche 复刻 devanshranjan10/landmines（MIT）的核心支柱：scan＋编辑前 hook＋MCP 按需查询。

## 仓库结构

- `qianche.py（单文件主体：scan＋check＋MCP）`
- `test_qianche.py（9 用例）`
- `pyproject.toml`

## 常用命令

```bash
pip install qianche
python qianche.py scan --req requirements.txt      # 或 --lock package-lock.json
python qianche.py check --file src/db.ts --session s1
python qianche.py mcp                              # stdio MCP 服务
```

## 自检

```bash
python test_qianche.py
```

## 约定

- 修改代码后先跑自检再提交；自检命令见上。
- 只注入缺失项，已有内容只增不改不删。
- 公开仓不含凭据、内部标识与数据目录；push 前核对 `git status`。

## 归属与上游

复刻自 devanshranjan10/landmines（MIT）；引擎依赖（20 家智能体插件自动安装、托管 MCP 等）不收。

## 给智能体的提示

- 本仓定位与用法以 README 为准；接入步骤见 `docs/agent-setup.md`；声称与对账见 `docs/EVIDENCE.md`。
