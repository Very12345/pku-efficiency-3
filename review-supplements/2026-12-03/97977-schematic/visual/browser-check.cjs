const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const pw=require(process.env.REVIEW_PLAYWRIGHT_MODULE||'playwright');
(async()=>{
 const browser=await pw.chromium.launch({headless:true,executablePath:process.env.REVIEW_CHROME_EXE});
 const output=path.resolve(process.argv[2]||'output');
 const receipts=[];
 for(const file of fs.readdirSync(output).filter(x=>x.endsWith('.svg')).sort()){
  const page=await browser.newPage({viewport:{width:2400,height:2050},deviceScaleFactor:1});
  await page.goto(pathToFileURL(path.join(output,file)).href);
  const report=await page.evaluate(()=>{
   const svg=document.documentElement;
   const vb=svg.viewBox.baseVal;
   const scale=Math.min(1.6,2100/vb.width,1750/vb.height);
   svg.setAttribute('width',Math.round(vb.width*scale));
   svg.setAttribute('height',Math.round(vb.height*scale));
   svg.style.display='block';
   const win=svg.getBoundingClientRect();
   const hasRect=(box)=>box.width>0&&box.height>0;
   const includes=(outer,inner,pad=1.3)=>inner.left>=outer.left-pad && inner.right<=outer.right+pad &&
     inner.top>=outer.top-pad && inner.bottom<=outer.bottom+pad;
   const intersects=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>2 &&
     Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2;
   const nodes=[...svg.querySelectorAll('g.node')];
   const edges=[...svg.querySelectorAll('g.edge')];
   const nodeRects=nodes.map(g=>({id:g.id,box:g.querySelector('polygon,path,ellipse,rect')?.getBoundingClientRect()})).filter(x=>x.box);
   const outsideNode=[];
   for(const g of nodes){
    const frame=nodeRects.find(x=>x.id===g.id)?.box;
    for(const text of g.querySelectorAll('text'))if(frame&&!includes(frame,text.getBoundingClientRect()))outsideNode.push(g.id);
   }
   const edgeLabelOverlap=[];
   for(const g of edges)for(const label of g.querySelectorAll('text')){
    if(nodeRects.some(n=>intersects(n.box,label.getBoundingClientRect())))edgeLabelOverlap.push(g.id);
   }
   const outsideCanvas=[...svg.querySelectorAll('text')].filter(t=>hasRect(t.getBoundingClientRect())&&
      !includes(win,t.getBoundingClientRect())).map(t=>t.textContent);
   const manifest=JSON.parse(svg.querySelector('metadata#research-evidence').textContent);
   if(nodes.length!==manifest.nodes.length||edges.length!==manifest.edges.length)throw Error("DOM relationship count changed");
   for (const item of manifest.nodes) {
     const node=nodes.find(n=>n.id==='entity-'+item.id);
     if(node?.querySelector('title')?.textContent!==item.id)throw Error("DOM node identity changed: "+item.id);
   }
   for (const item of manifest.edges) {
     const edge=edges.find(n=>n.id==='relation-'+item.id);
     if(edge?.querySelector('title')?.textContent!==item.from+'->'+item.to)throw Error("DOM edge endpoints changed: "+item.id);
   }
   return {nodes:nodes.length,edges:edges.length,nodeIdsVerified:true,edgeEndpointsVerified:true,outsideNode,edgeLabelOverlap,outsideCanvas,width:win.width,height:win.height};
  });
  await page.locator('svg').screenshot({path:path.join(output,file.replace(/\.svg$/,'.png'))});
  receipts.push({file,...report});
  await page.close();
 }
 await browser.close();
 fs.writeFileSync(path.join(output,'browser-receipt.json'),JSON.stringify(receipts,null,2)+'\n');
 console.log(JSON.stringify(receipts));
 if(receipts.some(r=>r.outsideNode.length||r.edgeLabelOverlap.length||r.outsideCanvas.length))process.exitCode=2;
})().catch(error=>{console.error(error.message);process.exitCode=1;});
