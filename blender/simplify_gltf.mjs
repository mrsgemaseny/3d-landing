// Lighten the tour model: share identical meshes, weld, then simplify only the heavy ones.
import { NodeIO, Document, Format } from '@gltf-transform/core';
import { dedup, weld, simplify, prune } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import fs from 'fs';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const json = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
// embedded data: URIs -> resources map that NodeIO.readJSON understands
const resources = {};
json.buffers.forEach((b, i) => { const d = b.uri.split(',')[1]; const k = `buf${i}.bin`; resources[k] = new Uint8Array(Buffer.from(d, 'base64')); b.uri = k; });
(json.images || []).forEach((im, i) => { if (im.uri && im.uri.startsWith('data:')) { const d = im.uri.split(',')[1]; const k = `img${i}`; resources[k] = new Uint8Array(Buffer.from(d, 'base64')); im.uri = k; } });
const doc = await io.readJSON({ json, resources });
const tris = () => doc.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().reduce((a, p) => a + (p.getIndices() ? p.getIndices().getCount() / 3 : 0), 0), 0);
console.log('before', tris());
await doc.transform(dedup(), weld());
await MeshoptSimplifier.ready;
// error bound keeps flat walls and small parts as they are; only dense organic meshes really drop
await doc.transform(simplify({ simplifier: MeshoptSimplifier, ratio: 0.2, error: 0.0015, lockBorder: true }));
console.log('after', tris());
await doc.transform(prune());
// GLB layout: one buffer, images stored as bufferViews (one data: URI in the file, like the original export)
const out = await io.writeJSON(doc, { format: Format.GLB });
// re-embed as data URIs (the tour loads a single JSON file)
const j = out.json;
const keys = Object.keys(out.resources);
j.buffers.forEach((b, i) => { const r = out.resources[b.uri] ?? out.resources[keys[i]]; b.uri = 'data:application/octet-stream;base64,' + Buffer.from(r).toString('base64'); });
(j.images || []).forEach(im => { if (im.uri && out.resources[im.uri]) im.uri = `data:${im.mimeType || 'image/jpeg'};base64,` + Buffer.from(out.resources[im.uri]).toString('base64'); });
fs.writeFileSync(process.argv[3], JSON.stringify(j));
