// node tools/encrypt.mjs <сводка.json> : шифрует сводку открытым ключом в docs/data.json. Код и закрытый ключ не нужны.
import {webcrypto as c} from 'node:crypto';import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
const root=path.join(path.dirname(fileURLToPath(import.meta.url)),'..'),b=x=>Buffer.from(x).toString('base64');
const d=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
if(!d.month||!Array.isArray(d.shops)||!Array.isArray(d.channels)||!d.updatedAt)throw new Error('сводка неполная, ничего не записано');
const pub=await c.subtle.importKey('spki',Buffer.from(fs.readFileSync(path.join(root,'tools/public-key.txt'),'utf8').trim(),'base64'),{name:'RSA-OAEP',hash:'SHA-256'},false,['encrypt']);
const raw=c.getRandomValues(new Uint8Array(32)),iv=c.getRandomValues(new Uint8Array(12)),aes=await c.subtle.importKey('raw',raw,'AES-GCM',false,['encrypt']);
fs.writeFileSync(path.join(root,'docs/data.json'),JSON.stringify({v:1,k:b(await c.subtle.encrypt('RSA-OAEP',pub,raw)),iv:b(iv),d:b(await c.subtle.encrypt({name:'AES-GCM',iv},aes,new TextEncoder().encode(JSON.stringify(d))))})+'\n');
console.log('docs/data.json обновлён');
