# 复测论文转学术 PPT

在本目录运行，Python 读取候选演示文件并生成两套可编辑 PPTX。

```sh
python -m pip install -r requirements.txt
python make_styles.py
```

`input/academic_deck.pptx` 是同一教学输入的已修订候选，修复时使图表恢复自然比例并清除模板裁切。本轮脚本在其上设置两种风格和页级出处行。示例的页面规格和证据表也在 `input/`。旧版同输入演示文件在 `../evidence/`，第 5 页可直接对照。

Windows 上使用已注册的演示软件 COM 导出放映图。

```powershell
pwsh -NoProfile -File ./export_office.ps1
```

本机的 PowerPoint.Application 由 WPS Office 12.1.0.28488 实现，实际使用的是 WPS 演示。`build-receipt.json` 记录文字、表格内容、嵌入媒体和备注比对。`office-receipt.json` 记录实际渲染页和输入、输出哈希。二者均在 `output/`。
