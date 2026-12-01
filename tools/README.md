# 文档维护工具

`md_to_docx.py` 用于本包两份主文档的转换。它支持当前文档使用的标题、段落、链接、列表、表格与代码块，并在保存前后检查文本和超链接一致性；它不是通用 Markdown 或 Mermaid 排版引擎。

本轮实际依赖为 Python 3.12.14、python-docx 1.2.0，字体 Noto Sans CJK SC 与 DejaVu Sans Mono。核心 RelayPatch 运行时不依赖 python-docx。

在交接包根目录运行：

```bash
python tools/md_to_docx.py 01_PROJECT_PROPOSAL.md 02_EXECUTION_PLAN.md --output-dir artifacts/updated-docx --audit artifacts/updated-docx/content-check.json
```

有 python-docx 的现有环境可以直接运行。需要安装新依赖时，使用当前环境已授权的依赖管理方式；不要为运行核心演示安装办公软件。

转换输出的 `visual_qa` 默认 PENDING。修改文档后必须重新渲染并逐页检查，不能复制本包旧 PASS 标记。本轮使用 documents 技能提供的 render_docx.py 进行渲染；其执行路径和逐页记录保存在 `validation/docx_validation.json`。该渲染器属于执行环境，不随包复制。没有它时可使用合法安装的 LibreOffice 或 Word 导出 PDF，再逐页检查；不能把无渲染能力当作视觉验收通过。

验证报告中的原始绝对路径只描述本次构建环境，重新运行时应使用解压后路径。QA PNG/PDF 不在发行包中；已包含最终 DOCX、内容哈希与逐页检查记录。
