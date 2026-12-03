# 第三期作品补充材料

[合订版补充说明 · 36 页 PDF](review-supplement.pdf)

| 作品 | 原参评编号 | 补充说明 | 作品压缩包 |
| --- | ---: | --- | --- |
| 让装置与步骤都能顺着图读下来 | 101181 | [实验装置与技术路线图](101181-apparatus-route/) · [PDF](101181-apparatus-route/supplement-101181.pdf) | [101181 ZIP](downloads/101181-apparatus-route.zip) |
| 让每页汇报都能回到论文 | 97973 | [论文转学术 PPT](97973-paper-to-ppt/) · [PDF](97973-paper-to-ppt/supplement-97973.pdf) | [97973 ZIP](downloads/97973-paper-to-ppt.zip) |
| 让科研示意图把关系说清楚 | 97977 | [科研示意图生成与编辑](97977-schematic/) · [PDF](97977-schematic/supplement-97977.pdf) | [97977 ZIP](downloads/97977-schematic.zip) |

三件作品共用一套做法。先从材料中定位来源，把每条连线或每页主张写进清单，再交给程序排版。生成后用浏览器或演示软件打开成品，查图中文字、箭头、刻度和来源是否真的可见。本轮用纸黄色底板、深蓝与偏粉的红色建立统一的识别方式。各作品仍按期刊或汇报的阅读距离调整版式。

每件作品的 12 页 PDF 附有原图与修订图、两套版式、人工反馈与实际复测记录。各作品的 `original/skill/` 保存原参评归档中的技能文件及逐文件校验记录。补充渲染位于 `visual/`，含示例输入、代码、可编辑产物和实测记录。每份 ZIP 对应该作品的目录，含 PDF 与可修改的文稿。

重新生成文档时，用含 Markdown 与 PyMuPDF 的 Python 环境和含 Playwright 的 Node.js 环境运行 `node build-review-pdf.cjs`。
