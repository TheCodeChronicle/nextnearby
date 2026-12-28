import {test,expect} from '@playwright/test';
test.use({viewport:{width:360,height:800},geolocation:{latitude:35.5843,longitude:-78.8},permissions:['geolocation']});
test('community homepage loads and remains usable at 360px',async({page})=>{
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:8765/');
 await expect(page.locator('#nn-list .nn-home-card').first()).toBeVisible({timeout:30000});
 await expect(page.locator('#nn-freshness')).toContainText('source records synced');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(361);
 await page.locator('#nn-technical').click();
 await expect(page.locator('#nn-technical')).toHaveAttribute('aria-pressed','true');
 await expect(page.locator('#nn-list details').first()).toHaveAttribute('open','');
 await page.locator('#nn-overview').click();
 await page.locator('#nn-starters select').selectOption('apex');
 await page.getByRole('button',{name:'Follow town',exact:true}).click();
 await expect(page.locator('#nn-home-town-count')).toContainText('(1)');
 await expect(page.locator('#followed-home')).toContainText('Apex');
 await page.reload();
 await expect(page.locator('#nn-home-town-count')).toContainText('(1)');
 await page.locator('[data-nn-gps]').first().click();
 await expect(page.locator('#nn-gps-status')).toContainText('Location active');
 await page.locator('#nn-clear-gps').click();
 await expect(page.locator('#nn-gps-status')).toBeHidden();
 await page.locator('#nn-list button').filter({hasText:'Record details'}).first().click();
 await expect(page.getByRole('dialog',{name:'Record Details'})).toBeVisible();
 await page.getByRole('dialog',{name:'Record Details'}).getByRole('button',{name:'Close',exact:true}).click();
 expect(errors).toEqual([]);
});

test('Spanish homepage controls, dynamic counts and English restoration',async({page})=>{
 await page.goto('http://127.0.0.1:8765/');
 await expect(page.locator('#nn-list .nn-home-card').first()).toBeVisible({timeout:30000});
 await page.getByRole('button',{name:'Español',exact:true}).click();
 await expect(page.locator('html')).toHaveAttribute('lang','es');
 await expect(page.locator('#nn-overview')).toHaveText('Resumen');
 await expect(page.locator('#nn-technical')).toHaveText('Detalles técnicos');
 await expect(page.locator('#nn-list-status')).toContainText('registros encontrados');
 await page.locator('#nn-starters select').selectOption('apex');
 await page.getByRole('button',{name:'Seguir municipio',exact:true}).click();
 await expect(page.locator('#nn-home-town-count')).toHaveText('Mis municipios (1)');
 await page.reload();
 await expect(page.locator('html')).toHaveAttribute('lang','es');
 await expect(page.locator('#nn-home-town-count')).toHaveText('Mis municipios (1)');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(361);
 await page.getByRole('button',{name:'English',exact:true}).click();
 await expect(page.locator('#nn-overview')).toHaveText('Overview');
 await expect(page.locator('#nn-home-town-count')).toHaveText('My Towns (1)');
});

test('illustrations load and card layouts adapt to phone, tablet and desktop',async({page})=>{
 await page.goto('http://127.0.0.1:8765/');
 const first=page.locator('#nn-list .nn-illustrated-card').first();
 await expect(first).toBeVisible({timeout:30000});
 await first.scrollIntoViewIfNeeded();
 const image=first.locator('figure img');
 await expect(first.locator('figcaption')).toHaveText('Illustrative image');
 await expect(image).toHaveAttribute('loading','lazy');
 await expect.poll(()=>image.evaluate(i=>i.complete&&i.naturalWidth===320)).toBe(true);
 for(const [width,cols] of [[360,1],[768,2],[1440,3]]){
  await page.setViewportSize({width,height:900});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width+1);
  expect(await page.locator('#nn-list').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length)).toBe(cols);
 }
 await first.getByRole('button',{name:'Record details'}).click();
 await expect(page.getByRole('dialog').locator('figcaption')).toHaveText('Illustrative image');
});

test('regional discovery, account and premium previews work',async({page})=>{
 await page.setViewportSize({width:1440,height:900});
 await page.goto('http://127.0.0.1:8765/');
 await expect(page.locator('#nn-list .nn-home-card').first()).toBeVisible({timeout:30000});
 const region=page.locator('#nn-region-filter');
 await expect(region).toHaveValue('triangle');
 await region.selectOption('all');
 const all=Number((await page.locator('#nn-list-status').innerText()).match(/^\d+/)[0]);
 await region.selectOption('triangle');
 const triangle=Number((await page.locator('#nn-list-status').innerText()).match(/^\d+/)[0]);
 expect(triangle).toBeGreaterThan(0);expect(triangle).toBeLessThan(all);
 await region.selectOption('sandhills');await page.reload();
 await expect(region).toHaveValue('sandhills');
 await page.locator('#nn-account-preview').click();
 await expect(page.getByRole('dialog',{name:'Your account'})).toContainText('No password or payment is requested');
 await page.getByRole('dialog').getByRole('button',{name:'Close',exact:true}).click();
 await page.locator('#nn-plus-preview').click();
 await expect(page.getByRole('dialog',{name:'NextNearby Plus'})).toContainText('not available for purchase yet');
 await page.getByRole('dialog').getByRole('button',{name:'Close',exact:true}).click();
 await page.locator('[data-nn-gps]').first().click();
 await expect(region).toHaveValue('all');
 await page.locator('#nn-clear-gps').click();
 await expect(region).toHaveValue('sandhills');
});
