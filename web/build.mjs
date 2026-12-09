import {mkdir, copyFile, readFile, writeFile} from 'node:fs/promises';
await mkdir('dist', {recursive:true});
for (const file of ['index.html','signin.html','style.css','app.mjs','engine.mjs']) {
  await copyFile(file, 'dist/' + file);
}

// Import the private assets into the function bundle so it can run from any directory.
const assets = {};
for (const file of ['private/workspace.html','examples/marketplace_records.csv','examples/settlement_batch_001.csv']) {
  assets[file] = await readFile(file,'utf8');
}
await writeFile('private/bundled.mjs','export default '+JSON.stringify(assets)+';\n');
