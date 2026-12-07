// Разовый запуск: создаёт пару ключей. Открытый ключ шифрует сводку, закрытый лежит в docs/lock.json под кодом.
import {webcrypto as c,randomInt} from 'node:crypto';import fs from 'node:fs';
const b=x=>Buffer.from(x).toString('base64'),code=Array.from({length:16},()=>randomInt(10)).join(''),iter=600000;
const k=await c.subtle.generateKey({name:'RSA-OAEP',modulusLength:3072,publicExponent:new Uint8Array([1,0,1]),hash:'SHA-256'},true,['encrypt','decrypt']);
const salt=c.getRandomValues(new Uint8Array(16)),iv=c.getRandomValues(new Uint8Array(12));
const w=await c.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt,iterations:iter},await c.subtle.importKey('raw',new TextEncoder().encode(code),'PBKDF2',false,['deriveKey']),{name:'AES-GCM',length:256},false,['encrypt']);
fs.writeFileSync('docs/lock.json',JSON.stringify({v:1,iter,salt:b(salt),iv:b(iv),key:b(await c.subtle.encrypt({name:'AES-GCM',iv},w,await c.subtle.exportKey('pkcs8',k.privateKey)))})+'\n');
fs.writeFileSync('tools/public-key.txt',b(await c.subtle.exportKey('spki',k.publicKey))+'\n');
fs.writeFileSync(process.argv[2],code,{mode:0o600});
