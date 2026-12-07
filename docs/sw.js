// Оболочка открывается и без сети; свежая версия берётся из сети, когда она есть
const C='lm-tv-1';self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(['./','lock.json','data.json'])).catch(()=>{}))});
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!='GET'||u.origin!=location.origin)return;const k=u.origin+u.pathname;e.respondWith(fetch(e.request).then(r=>{if(r.ok){const x=r.clone();caches.open(C).then(c=>c.put(k,x))}return r}).catch(async()=>{const r=await caches.match(k);if(!r)return Response.error();const h=new Headers(r.headers);h.set('x-cached','1');return new Response(await r.blob(),{status:200,headers:h})}))});
