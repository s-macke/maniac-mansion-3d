import {test,expect} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import {modelFiles} from './shared-fixture';

test('room and shared downloads negotiate gzip and retain the exact optimized GLB',async({request})=>{
 for(const {url,room,path} of modelFiles()){
  const plain=await request.get(url,{headers:{'Accept-Encoding':'identity'}});
  expect(plain.status()).toBe(200);expect(plain.headers()['content-encoding']).toBeUndefined();
  const packed=await request.get(url,{headers:{'Accept-Encoding':'gzip'}});
  expect(packed.status()).toBe(200);expect(packed.headers()['content-encoding']).toBe('gzip');
  expect(packed.headers()['vary']).toBe('Accept-Encoding');
  const gzipBytes=Number(packed.headers()['content-length']);
  if(room==='kitchen')expect(gzipBytes).toBeLessThanOrEqual(200_000);
  else expect(gzipBytes).toBeLessThan(room==='living_room'?700000:1800000);
  // Playwright decodes HTTP compression; these bytes must match the raw GLB.
  expect(Buffer.compare(await packed.body(),await plain.body())).toBe(0);
  expect(Buffer.compare(await plain.body(),await readFile(path))).toBe(0);
  await plain.dispose();await packed.dispose();
  const disabled=await request.head(url,{headers:{'Accept-Encoding':'gzip;q=0'}});expect(disabled.headers()['content-encoding']).toBeUndefined();
 }
});
