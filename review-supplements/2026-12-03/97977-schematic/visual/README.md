# 复测科研示意图

在本目录运行。使用 Node.js 20 或更新版本，安装 Graphviz 的 WebAssembly 包。

```sh
npm ci
node render.mjs
```

程序读取 `input/` 中的清单，产出两套 `output/*.dot`、`*.svg` 和渲染记录。改样式时调整 `render.mjs` 的预设，核对每个结果的关系编号与来源。

浏览器复验使用本机 Chrome 和 Playwright。Windows 的示例命令如下。

```powershell
npm install --no-save playwright
$env:REVIEW_CHROME_EXE = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
node browser-check.cjs output
```

Chrome 导出实际呈现的 PNG，并把节点数、连线数、起止点检查和文字越界检查写入 `output/browser-receipt.json`。本次中文字体采用 Microsoft YaHei。

`input/schematic.json` 是原参评包内教学示例执行后保存的已验证清单。旧图和新图可以按实体、边及其端点逐项核对。
