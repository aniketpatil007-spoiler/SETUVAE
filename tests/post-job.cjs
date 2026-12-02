// Run with Playwright installed: node tests/post-job.cjs
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
for(const mobile of [false,true]){
 const context=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1280,height:900}});
 const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:8000');
 await page.getByRole('link',{name:'Post a Job',exact:true}).click();
 await page.evaluate(()=>fillDemo('employer'));
 await page.locator('#authBtn').click();
 assert(await page.locator('#view-postjob').isVisible(),'Auth returns to posting form');
 await page.getByRole('button',{name:'Publish Job →',exact:true}).click();
 assert.match(await page.locator('#postError').textContent(),/job title/);
 await page.locator('#f_title').fill('Carpenter regression '+(mobile?'mobile':'desktop'));
 await page.locator('#f_cat').selectOption('Carpenter');
 await page.locator('#f_salary').fill('-1');
 await page.getByRole('button',{name:'Publish Job →',exact:true}).click();
 assert.match(await page.locator('#postError').textContent(),/greater than zero/);
 await page.locator('#f_salary').fill('800');
 await page.locator('#f_city').fill('Guntur');
 await page.getByRole('button',{name:'Save as Draft',exact:true}).click();
 await page.reload();
 await page.locator('#sideMenu').getByRole('button',{name:'Post a Job'}).click();
 assert.equal(await page.locator('#f_title').inputValue(),'Carpenter regression '+(mobile?'mobile':'desktop'));
 await page.getByRole('button',{name:'Publish Job →',exact:true}).click();
 assert(await page.locator('#postResult').isVisible(),'Confirmation visible');
 await page.getByRole('button',{name:'View my posted job'}).click();
 assert(await page.locator('#jobsGrid').getByRole('heading',{name:'Carpenter regression '+(mobile?'mobile':'desktop'),exact:true}).isVisible(),'Job visible in category');
 await page.reload();
 await page.evaluate(()=>goLanding());
 assert(await page.locator('#jobsGrid').getByRole('heading',{name:'Carpenter regression '+(mobile?'mobile':'desktop'),exact:true}).isVisible(),'Job persists after refresh');
 await page.getByRole('link',{name:'Post a Job',exact:true}).click();
 assert(await page.locator('#view-postjob').isVisible(),'Signed-in employer can reopen form');
 assert.deepEqual(errors,[],'No JS errors');
 console.log('PASS '+(mobile?'mobile':'desktop')+': auth redirect, required fields, negative pay, draft restore, publish confirmation, category listing, persistence, signed-in entry');
 await context.close();
}
await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
