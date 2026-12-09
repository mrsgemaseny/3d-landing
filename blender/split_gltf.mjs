// Plain multi-file glTF: model.gltf + model.bin + one file per texture (each reviewable on its own)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import fs from 'fs';
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const json = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const resources = {};
json.buffers.forEach((b, i) => { const k = `buf${i}.bin`; resources[k] = new Uint8Array(Buffer.from(b.uri.split(',')[1], 'base64')); b.uri = k; });
const doc = await io.readJSON({ json, resources });
doc.getRoot().listBuffers().forEach(b => b.setURI('apartment.bin'));
doc.getRoot().listTextures().forEach((t, i) => t.setURI(`tex/t${String(i).padStart(2, '0')}.${t.getMimeType() === 'image/png' ? 'png' : 'jpg'}`));
fs.mkdirSync(process.argv[3] + '/tex', { recursive: true });
await io.write(process.argv[3] + '/apartment.gltf', doc);
