import {spawnSync} from 'node:child_process';
import {copyFile, mkdir, readFile, writeFile} from 'node:fs/promises';
import {platform} from 'node:os';
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import {resolve} from 'node:path';

const root = resolve('.');
const scratch = '.local/demo';
await mkdir(scratch,{recursive:true});
const shots = [
  ['explorer','Select Beacon Gateway to review the relationships recorded by independent source documents.'],
  ['reasoning','Follow Signal Relay to Harbor Store, then to its operating region, West Basin.'],
  ['path','Highlight both supporting assertions in the graph and open their original source versions.'],
  ['temporal','Separate the effective date of a claim from the date the document made it visible.'],
  ['conflict','In July, two source records claim ownership of Beacon Gateway. NexusGraph shows both.'],
  ['correction','Advance the recorded date to August. The retroactive retraction resolves the visible dispute.'],
  ['retrieval','Compare the evidence returned by BM25, iterative text search and bounded graph traversal.'],
  ['evaluation','On 384 held-out HotpotQA cases, graph plus text found the complete support set 70.3% of the time.'],
];
const durations = [10,11,9,10,10,10,11,13];
const bench = JSON.parse(await readFile('evidence/hotpot-retrieval.json','utf8')).summary;
shots.at(-1)[1] = 'On ' + bench.n + ' held-out HotpotQA cases, graph plus text found the complete support set ' +
  (100 * bench.methods['graph-hybrid'].complete).toFixed(1) + '% of the time.';
let startMs = 0;
const captions = shots.map(([,text],index) => {
  const caption = {text,startMs,endMs:startMs+1000*durations[index],timestampMs:startMs,confidence:null};
  startMs = caption.endMs;
  return caption;
});
const props = {names:shots.map(([name])=>name), captions, durations};
await writeFile(scratch+'/props.json',JSON.stringify(props,null,2)+'\n');
await writeFile('docs/demo/captions.json',JSON.stringify(captions,null,2)+'\n');
for (const [name] of shots) await copyFile('docs/screenshots/'+name+'.png',scratch+'/'+name+'.png');

function checked(executable,args) {
  const result = spawnSync(executable,args,{stdio:'inherit',cwd:root,windowsHide:true});
  if (result.error || result.status !== 0) throw result.error ?? new Error(executable + ' exited ' + result.status);
}
const serveUrl = await bundle({entryPoint: resolve('scripts/remotion-entry.jsx'), publicDir: resolve(scratch)});
const composition = await selectComposition({serveUrl, id:'NexusGraph', inputProps:props});
const normalized = [];
for (const [index,caption] of captions.entries()) {
  const frame = caption.startMs / 1000 * 24;
  const file = 'scene-' + index + '.png';
  await renderStill({serveUrl, composition, inputProps:props, frame, output:resolve(scratch,file),
    imageFormat:'png', logLevel:'warn'});
  normalized.push(file);
}
const stem = platform()==='win32' ? 'win32-x64-msvc' : 'linux-x64-gnu';
const suffix = platform()==='win32' ? '.exe' : '';
const compositor = resolve('node_modules/@remotion/compositor-'+stem);
const timeline = normalized.flatMap((file,index)=>["file '"+file+"'",'duration '+durations[index]]);
timeline.push("file '"+normalized.at(-1)+"'");
await writeFile(scratch+'/timeline.txt',timeline.join('\n')+'\n');
checked(resolve(compositor,'ffmpeg'+suffix),['-y','-v','error','-f','concat','-safe','1','-i',scratch+'/timeline.txt',
  '-t','84','-r','24','-pix_fmt','yuv420p','-c:v','libx264','-crf','19','-movflags','+faststart','docs/demo/nexusgraph.mp4']);
const probe = spawnSync(resolve(compositor,'ffprobe'+suffix),['-v','error','-show_entries',
  'format=duration:stream=codec_name,width,height','-of','json','docs/demo/nexusgraph.mp4'],{encoding:'utf-8'});
if (probe.status !== 0) throw new Error(probe.stderr);
const report = JSON.parse(probe.stdout);
if (Number(report.format.duration) < 75 || Number(report.format.duration) > 100) throw new Error('Invalid duration');
await writeFile('docs/demo/ffprobe.json',JSON.stringify(report,null,2)+'\n');
