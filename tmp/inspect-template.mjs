import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from '@oai/artifact-tool';
const src = 'C:/Users/Administrator/.codex/plugins/cache/openai-curated-remote/openai-templates/0.1.0/skills/artifact-template-simple-light-mode/assets/reference.pptx';
const out = process.argv[2];
await fs.mkdir(out,{recursive:true});
const p = await PresentationFile.importPptx(await FileBlob.load(src));
await fs.writeFile(out+'/inspect.ndjson',(await p.inspect({kind:'slide,textbox,shape,notes,layout',maxChars:100000})).ndjson);
for (const [i,s] of p.slides.items.entries()) {
 const b=await p.export({slide:s,format:'png',scale:1});
 await fs.writeFile(`${out}/slide-${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await b.arrayBuffer()));
 const l=await s.export({format:'layout'}); await fs.writeFile(`${out}/slide-${String(i+1).padStart(2,'0')}.json`,await l.text());
}
console.log('slides',p.slides.items.length);
