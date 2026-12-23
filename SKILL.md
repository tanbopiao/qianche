---
name: qianche
description: 依赖精确版本的已知开源 bug 编辑前拦截器：锁定文件进、已知 bug 出，符号命中＋文件佐证才拦、拦一次即放行，支持 stdio MCP。需要在编码智能体写代码前拦已知依赖坑时使用。
---

# qianche

前车 qianche 复刻 devanshranjan10/landmines（MIT）的核心支柱：scan＋编辑前 hook＋MCP 按需查询。

## 何时使用

- 需要在编辑代码前检查所用依赖精确版本是否有已知开放 bug issue
- 需要给编码智能体接一个编辑前拦截 MCP（block/warn/pass 三态）
- 需要离线索引与拦一次放行的会话状态机

## 最小用法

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
