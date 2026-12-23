# EVIDENCE · 声称即对账

## 声称即对账表

| 产品声称 | 证据类型 | 如何复现 | 预期结果 |
| --- | --- | --- | --- |
| scan：锁定文件（requirements.txt 精确 pin / package-lock.json v2/v3）→ 按精确版本匹配开放 bug issue → 离线索引 | 功能实测 | python qianche.py scan --req requirements.txt | 索引生成，含 issue 链接与绕行引文 |
| 编辑前拦截三态：block（符号命中＋佐证）/ warn（仅符号命中）/ pass（无命中或已示过） | 功能实测 | python qianche.py check --file src/db.ts --session s1 | 命中时 block 一次，原样重试即放行 |
| MCP 三工具按需查询 | MCP 实测 | python qianche.py mcp 接入客户端后列工具 | qianche_check/qianche_list/qianche_reset 可见 |
| 9 用例自测通过 | 自测脚本 | python test_qianche.py | 全部用例通过，退出码 0 |

> 性能与规模数字以本机重跑为准；本表不承诺跨机一致的具体数值。

## 一键复现

```bash
pip install qianche
python test_qianche.py
```

## 回链

维护者站点与成果总册：[huodouai.com](https://huodouai.com)