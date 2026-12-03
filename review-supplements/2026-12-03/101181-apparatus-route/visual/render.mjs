import { createHash } from 'node:crypto';
import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const root = fileURLToPath(new URL('.', import.meta.url));
const vizModule = await import(process.env.REVIEW_VIZ_MODULE || '@viz-js/viz');
const viz = await vizModule.instance();
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const quote = s => JSON.stringify(String(s));
const font = 'Microsoft YaHei';
const attrs = values => Object.entries(values).map(([k,v]) => k + '=' + quote(v)).join(',');
const xml = s => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');

const themes = {
  journal: {
    background: '#F8F0DC', ink: '#193C64', pale: '#E8EDF4', data: '#F3E0DB',
    border: '#355E86', edge: '#244D78', red: '#A63634', stage: '#FCF7EA',
    ranksep: 0.57, nodesep: 0.43, text: 14
  },
  screen: {
    background: '#F4E8CA', ink: '#123662', pale: '#DAE5F2', data: '#EFCFCA',
    border: '#285584', edge: '#183D6B', red: '#9F252A', stage: '#FCF3DF',
    ranksep: 0.67, nodesep: 0.47, text: 16
  },
};
const schematicLabels = {
  binds: '结合', recruits: '招募', activates: '激活',
  'upregulates-gene': '上调转录', inhibits: '抑制',
};

function wrap(text, limit) {
  const result = [];
  let line = '', width = 0;
  for (const token of text.match(/[\x21-\x7e]+|\s+|[^\x00-\x7f]/gu) || []) {
    const weight = /^[\x00-\x7f]+$/.test(token) ? token.length * 0.58 : 1;
    if (width + weight > limit && line.trim()) {
      result.push(line.trim());
      line = '';
      width = 0;
    }
    if (!line && /^\s+$/.test(token)) continue;
    line += token;
    width += weight;
  }
  if (line.trim()) result.push(line.trim());
  return result.join('\n');
}

function compile(input, caseName, style) {
  const t = themes[style];
  const isSchematic = caseName === 'schematic';
  const isRoute = caseName === 'route';
  const routeSpine = new Set(input.entities.filter(n => n.kind !== 'material').map(n => n.id));
  const title = isSchematic ? 'NF-κB 激活示意 · 教学示例' : input.title.replace('（示例用，非正式案例）', '');
  const ids = new Set(input.entities.map(({id}) => id));
  if (ids.size !== input.entities.length) throw new Error('duplicate entity id');
  const direction = style === 'screen' && !isRoute ? 'LR' : 'TB';
  const header = [
    'digraph research {',
    'graph [' + attrs({
      bgcolor: t.background, fontname: font, fontcolor: t.ink, fontsize: t.text + 4,
      label: title, labelloc: 't', labeljust:'c', pad:0.47, margin:0.11,
      rankdir:direction, ranksep:t.ranksep, nodesep:t.nodesep,
      splines: 'polyline', outputorder: 'edgesfirst'
    }) + '];',
    'node [' + attrs({
      fontname:font, fontsize:t.text, fontcolor:t.ink, color:t.border, penwidth:1.15,
      shape:'box', style:'rounded,filled', fillcolor:t.pale,
      margin:'0.35,0.14', width:isSchematic?1.3:1.72
    }) + '];',
    'edge [' + attrs({
      fontname:font, fontsize:t.text-2, fontcolor:t.ink, color:t.edge,
      penwidth:1.45, arrowhead:'normal', arrowsize:0.71
    }) + '];'
  ];
  for (const n of input.entities) {
    const kind = n.kind || n.type;
    const name = n.label || n.name;
    if (!n.source || !name) throw new Error('missing node evidence: ' + n.id);
    const label = wrap((n.step_no ? n.step_no + ' · ' : '') + name, style === 'screen' ? 14 : 17);
    const data = ['data','material','product','waste','gene'].includes(kind);
    header.push(quote(n.id) + ' [' + attrs({
      id:'entity-' + n.id, label, tooltip:n.source,
      shape: data && kind!=='gene' ? 'note' : 'box',
      style: data && kind!=='gene' ? 'filled' : 'rounded,filled',
      fillcolor:data?t.data:t.pale,
      color:data?t.red:t.border,
      group:isRoute && routeSpine.has(n.id) ? 'route-spine' : ''
    }) + '];');
  }
  if (isRoute && style === 'screen') {
    const stages = [...new Set(input.entities.map(n=>n.stage).filter(Boolean))];
    for (const [i,stage] of stages.entries()) {
      const nodeStatements = input.entities.filter(n=>n.stage===stage).map(n=>quote(n.id)+';').join(' ');
      header.push('subgraph cluster_stage_'+i+' { graph ['+attrs({
        label:stage, labelloc:'t', labeljust:'c', fontname:font, fontsize:15,
        fontcolor:t.red, color:t.border, bgcolor:t.stage, style:'rounded', margin:17
      })+']; '+nodeStatements+' }');
    }
  }
  if (new Set(input.relations.map(({id}) => id)).size !== input.relations.length) throw new Error('duplicate relation id');
  for (const r of input.relations) {
    if (!ids.has(r.from) || !ids.has(r.to) || !r.source) throw new Error('invalid relation ' + r.id);
    const connect = r.kind === 'connect';
    const emph = connect || ['activates','inhibits','upregulates-gene'].includes(r.kind);
    const label = isSchematic ? schematicLabels[r.kind] || r.label || r.kind : (isRoute && r.label==='流向')?'':r.label || r.kind;
    header.push(quote(r.from) + ' -> ' + quote(r.to) + ' [' + attrs({
      id:'relation-' + r.id, label, tooltip:r.id+' '+r.kind+' '+r.source,
      color:emph?t.red:t.edge, fontcolor:emph?t.red:t.ink,
      arrowhead:connect?'none':r.kind==='inhibits'?'tee':r.kind==='binds'?'empty':'normal',
      style:connect?'dashed':'solid',
      penwidth:r.kind==='activates'?2.1:1.45,
      weight:isRoute && routeSpine.has(r.from) && routeSpine.has(r.to) ? 12 : 1
    }) + '];');
  }
  return header.concat('}').join('\n') + '\n';
}

const inputRoot = join(root,'input'), out = join(root,'output');
await mkdir(out,{recursive:true});
const ledger = [];
for (const file of (await readdir(inputRoot)).filter(s=>s.endsWith('.json')).sort()) {
  const caseName = file.slice(0,-5);
  const bytes = await readFile(join(inputRoot,file));
  const data = JSON.parse(bytes);
  for (const style of Object.keys(themes)) {
    const code = compile(data,caseName,style);
    const base = caseName+'-'+style;
    const evidence = {
      case:caseName, style, inputSha256:sha(bytes), nodes:data.entities.map(({id,source})=>({id,source})),
      edges:data.relations.map(({id,from,to,kind,source})=>({id,from,to,kind,source})),
      renderer:'Graphviz through @viz-js/viz 3.31.0',
    };
    const svg = viz.renderString(code,{format:'svg',engine:'dot'}).replace(/(<svg[\s\S]*?>)/,
      '$1\n<metadata id="research-evidence">'+xml(JSON.stringify(evidence))+'</metadata>');
    for (const {id} of evidence.nodes) if (!svg.includes('id="entity-'+id.replaceAll('-','&#45;')+'"') && !svg.includes('id="entity-'+id+'"')) {
      if (!svg.includes('id="entity&#45;'+id+'"')) throw new Error('render dropped ' + id);
    }
    for (const {id} of evidence.edges) if (!svg.includes('id="relation-'+id+'"') && !svg.includes('id="relation&#45;'+id+'"')) throw new Error('render dropped ' + id);
    await writeFile(join(out,base+'.dot'), code);
    await writeFile(join(out,base+'.svg'), svg);
    ledger.push({...evidence, svgSha256:sha(svg), output:base+'.svg'});
  }
}
await writeFile(join(out,'render-receipt.json'),JSON.stringify(ledger,null,2)+'\n');
console.log(ledger.map(e=>e.output+' '+e.nodes.length+' nodes, '+e.edges.length+' edges').join('\n'));
