// LM_CODE=<код> node tools/open.mjs <куда.json> : расшифровывает docs/data.json кодом. Файл держать вне репозитория. Нужен только для озвучки в GitHub Actions.
import {webcrypto as c} from 'node:crypto';import fs from 'node:fs';
const B=s=>Buffer.from(s,'base64'),J=f=>JSON.parse(fs.readFileSync(new URL('../docs/'+f,import.meta.url),'utf8')),l=J('lock.json'),e=J('data.json'),s=c.subtle,code=(process.env.LM_CODE||'').replace(/\D/g,'');
const k=await s.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:B(l.salt),iterations:l.iter},await s.importKey('raw',new TextEncoder().encode(code),'PBKDF2',false,['deriveKey']),{name:'AES-GCM',length:256},false,['decrypt']);
let p;try{p=await s.decrypt({name:'AES-GCM',iv:B(l.iv)},k,B(l.key))}catch{console.error('Код LM_CODE не подошёл');process.exit(1)}
const pk=await s.importKey('pkcs8',p,{name:'RSA-OAEP',hash:'SHA-256'},false,['decrypt']),a=await s.importKey('raw',await s.decrypt('RSA-OAEP',pk,B(e.k)),'AES-GCM',false,['decrypt']);
fs.writeFileSync(process.argv[2],Buffer.from(await s.decrypt({name:'AES-GCM',iv:B(e.iv)},a,B(e.d))));
