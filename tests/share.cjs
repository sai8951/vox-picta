const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const site = "https://sai8951.github.io/vox-picta/";

module.exports = async function checkSharing(page, folder) {
  const title = page.locator("#art-title");
  const share = page.locator("#share");
  const dialog = page.locator("#share-dialog");
  const preview = page.locator("#share-preview");
  const original = await page.locator("#art").getAttribute("src");
  const post = site + "\n#VoxPicta";
  const draft = "『春の声』\n" + post;
  const native = dialog.locator("#share-image");
  assert.equal(await page.locator("[download]").count(),0);
  assert.equal(await page.locator("#art").evaluate(img=>img.naturalWidth),1600);
  await page.waitForFunction(()=>document.querySelector("#share-preview").naturalWidth===1600);
  await page.evaluate(() => {
    window.shares = [];
    window.probes = [];
    navigator.canShare = data => {
      window.probes.push(data);
      return true;
    };
    navigator.share = async data => {
      window.shares.push({data, active:navigator.userActivation.isActive, checked:window.probes.includes(data)});
      if (window.failure) throw new DOMException("test", window.failure);
    };
    Object.defineProperty(navigator, "clipboard", {configurable:true, value:{
      writeText: async text => { window.copied = text; },
    }});
    // Record the actual caption text and layout in addition to checking the PNG.
    window.labels = [];
    const fill = CanvasRenderingContext2D.prototype.fillText;
    CanvasRenderingContext2D.prototype.fillText = function (value,x,y,...args) {
      const bounds = this.measureText(value);
      window.labels.push({value, left:x-bounds.actualBoundingBoxLeft, right:x+bounds.actualBoundingBoxRight,
                          y, font:this.font, color:this.fillStyle});
      return fill.call(this,value,x,y,...args);
    };
  });

  async function checkFile(expected, name) {
    const result = await page.evaluate(async () => {
      const {data:{files:[file]},active} = window.shares.at(-1);
      const preview = document.querySelector("#share-preview");
      const shown = new Uint8Array(await (await fetch(preview.src)).arrayBuffer());
      const bytes = new Uint8Array(await file.arrayBuffer());
      const image = document.querySelector("#art");
      const bitmap = await createImageBitmap(file);
      const canvas = document.createElement("canvas");
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      const ctx = canvas.getContext("2d", {willReadFrequently:true});
      ctx.drawImage(bitmap,0,0);
      const pixels = () => ctx.getImageData(0,0,1600,900).data;
      const top = pixels();
      const band = ctx.getImageData(0,900,bitmap.width,bitmap.height-900).data;
      ctx.drawImage(image,0,0);
      const raw = pixels();
      return {active, exact:shown.length===bytes.length && shown.every((v,i)=>v===bytes[i]),width:bitmap.width,height:bitmap.height,
        same:raw.every((v,i)=>v===top[i]), white:band.slice(0,1600*4).every(v=>v===255),
        ink:band.some(v=>v!==255), labels:window.labels.splice(0),
        data:await new Promise(resolve=>{
          const reader=new FileReader();
          reader.onload=()=>resolve(reader.result.split(",")[1]);
          reader.readAsDataURL(file);
        })};
    });
    assert(result.exact);
    assert(result.active && result.same && result.white && result.ink);
    assert.equal(result.width,1600);
    const credit=result.labels.pop();
    assert.equal(credit.value,"Vox Picta: "+site);
    assert.equal(credit.color,"#696969");
    assert.equal(result.labels.map(l=>l.value).join(""),expected);
    assert(result.labels.every(l=>l.left===credit.left-2 && l.y>900 && l.y<credit.y));
    assert(Math.abs(Math.max(...[credit,...result.labels].map(l=>l.right))-1544)<1);
    assert(parseFloat(credit.font)<parseFloat(result.labels[0].font));
    fs.writeFileSync(path.join(folder,name+".png"),Buffer.from(result.data,"base64"));
    return result.height;
  }

  async function downloadImage(selector, name) {
    const [download] = await Promise.all([page.waitForEvent("download"), page.click(selector)]);
    assert.equal(download.suggestedFilename(),name);
    return fs.readFileSync(await download.path());
  }

  const cdp = await page.context().newCDPSession(page);
  async function checkHints(desktop, mobile, galleryMobile = mobile) {
    for (const enabled of [false,true]) {
      await cdp.send("Emulation.setTouchEmulationEnabled",{enabled});
      assert.equal(await page.locator(".gallery .save-hint").innerText(),enabled ? galleryMobile : desktop);
      assert.equal(await dialog.locator(".save-hint").innerText(),enabled ? mobile : desktop);
    }
    await cdp.send("Emulation.setTouchEmulationEnabled",{enabled:false});
  }
  await title.fill("春の声.png");
  for (const [id, key, value] of [["x","text",post],["facebook","u",site],["line","url",site]]) {
    const link = page.locator("#site-"+id);
    assert(await link.isVisible());
    assert.deepEqual([...new URL(await link.getAttribute("href")).searchParams],[[key,value]]);
  }
  await page.click("#copy-site");
  assert.equal(await page.evaluate(()=>window.copied),site);
  assert.match(await page.locator("#site-status").textContent(),/コピーしました/);
  await page.waitForFunction(()=>document.querySelector("#site-status").textContent==="",null,{timeout:3500});
  const headingStyle = () => page.locator("#share-heading").evaluate(el=>{
    const style = getComputedStyle(el);
    return [style.fontWeight, style.fontStyle];
  });
  assert.deepEqual(await headingStyle(),["700","normal"]);
  const raw = await downloadImage("#art","春の声.png");
  assert(raw.equals(fs.readFileSync(path.join(folder,"published.png"))));
  await share.click();
  await preview.waitFor();
  assert.equal(await native.getAttribute("aria-label"),"画像を共有");
  assert.equal(await page.evaluate(()=>document.activeElement.id),"share-heading");
  await dialog.screenshot({path:path.join(folder,"save-share-mobile.png")});
  await page.keyboard.press("Tab");
  assert(await page.locator("#close-share").evaluate(el=>
    el.matches(":focus-visible") && getComputedStyle(el).outlineStyle==="solid"));
  await native.click();
  const payloads = await page.evaluate(()=>window.shares.map(({data,active,checked})=>{
    const {files,...fields} = data;
    if (!active || !checked || files.length!==1 || !(files[0] instanceof File)
        || files[0].type!=="image/png" || files[0]!==window.shares[0].data.files[0]) throw Error("invalid share");
    return fields;
  }));
  assert.deepEqual(payloads,[{}]);
  assert.equal(await page.evaluate(()=>window.shares.at(-1).data.files[0].name),"春の声_with-caption.png");
  await checkHints("作品をクリックして原寸保存","作品を長押しして原寸保存");
  const height = await checkFile("春の声","share");
  const saved = await downloadImage("#share-preview","春の声_with-caption.png");
  assert(saved.equals(fs.readFileSync(path.join(folder,"share.png"))));
  const first = await preview.getAttribute("src");
  for (const selector of ["#art","#share-preview"]) {
    assert(await page.locator(selector).evaluate(img =>
      img.tagName==="IMG" && img.dispatchEvent(new MouseEvent("contextmenu",{bubbles:true,cancelable:true}))));
  }
  const intent = new URL(await dialog.locator("#share-x").getAttribute("href"));
  assert.equal(intent.origin+intent.pathname,"https://x.com/intent/tweet");
  assert.deepEqual([...intent.searchParams],[["text",draft]]);
  assert.equal(await dialog.locator("#share-x").getAttribute("target"),"_blank");
  await page.click("#copy-link");
  assert.equal(await page.evaluate(()=>window.copied),draft);
  assert.match(await page.locator("#copy-status").textContent(),/コピーしました/);
  await page.evaluate(()=>{navigator.clipboard.writeText=async()=>{throw Error("blocked");};});
  await page.click("#copy-link");
  assert.equal(await page.locator("#copy-manual").inputValue(),draft);
  await page.evaluate(()=>window.failure="AbortError");
  await native.click();
  assert.equal(await page.locator("#share-status").textContent(),"");
  await page.evaluate(()=>window.failure="NotAllowedError");
  await native.click();
  assert.match(await page.locator("#share-status").textContent(),/NotAllowedError.*test/);
  await page.keyboard.press("Escape");
  assert(await dialog.isHidden());
  await share.click();
  assert.equal(await preview.getAttribute("src"),first);
  const box = await dialog.boundingBox();
  const inside = [box.x + 6, box.y + 30];
  await page.mouse.click(...inside);
  assert(await dialog.isVisible());
  await page.mouse.move(...inside);
  await page.mouse.down();
  await page.mouse.move(2,2);
  await page.mouse.up();
  assert(await dialog.isVisible());
  await page.mouse.click(2,2);
  assert(await dialog.isHidden());
  await cdp.send("Emulation.setTouchEmulationEnabled",{enabled:true});
  await share.scrollIntoViewIfNeeded();
  const open = await share.boundingBox();
  await cdp.send("Input.dispatchTouchEvent",{type:"touchStart",touchPoints:[{x:open.x+20,y:open.y+20}]});
  await cdp.send("Input.dispatchTouchEvent",{type:"touchEnd",touchPoints:[]});
  await dialog.waitFor({state:"visible",timeout:3000});
  assert.equal(await page.evaluate(()=>document.activeElement.id),"share-heading");
  assert.equal(await page.locator("#close-share").evaluate(el=>getComputedStyle(el).outlineStyle),"none");
  assert.equal(await preview.getAttribute("src"),first);
  await cdp.send("Input.dispatchTouchEvent",{type:"touchStart",touchPoints:[{x:2,y:2}]});
  await cdp.send("Input.dispatchTouchEvent",{type:"touchEnd",touchPoints:[]});
  await dialog.waitFor({state:"hidden",timeout:3000});
  assert(await dialog.isHidden());
  await cdp.send("Emulation.setTouchEmulationEnabled",{enabled:false});
  await share.click();
  await page.click("#close-share");
  await page.evaluate(()=>{window.failure=null; });
  const long = "夕暮れのアリアと星空".repeat(6);
  await title.fill("途中");
  await title.fill(long);
  await share.click();
  await native.click();
  assert.equal(await page.evaluate(()=>window.shares.at(-1).data.files[0].name),long+"_with-caption.png");
  assert(await checkFile(long,"share-long")>height);
  assert.notEqual(await preview.getAttribute("src"), first);
  assert.equal(await page.locator("#art").getAttribute("src"),original);
  for (const width of [320,390,1280]) {
    await page.setViewportSize({width,height:844});
    assert(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth));
    const tops = await dialog.locator(".share-actions .button").evaluateAll(items=>items.map(item=>item.offsetTop));
    assert.equal(tops.length,3);
    assert(tops.every(top=>top===tops[0]));
  }
  await page.click("#close-share");
  const oversized = "歌".repeat(83);
  await title.fill(oversized);
  await share.click();
  await native.click();
  const filename = "歌".repeat(79)+"_with-caption.png";
  assert.equal(await preview.getAttribute("data-named-save"),filename);
  assert.equal(await page.evaluate(()=>window.shares.at(-1).data.files[0].name),filename);
  assert.equal(await page.locator("#copy-manual").inputValue(),"『"+oversized+"』\n"+post);
  await page.click("#close-share");
  await page.click("[data-language=en]");
  assert.deepEqual(await headingStyle(),["700","italic"]);
  await page.click("#copy-site");
  assert.equal(await page.locator("#site-url").inputValue(),site);
  assert(await page.locator("#site-url").isVisible());
  assert.equal(await page.locator("#site-heading").textContent(),"Share Vox Picta");
  assert.equal(await page.locator("#copy-manual").inputValue(),"“"+oversized+"”\n"+post);
  await page.evaluate(()=>{navigator.share=undefined; navigator.canShare=undefined;});
  await title.fill("Evening & light");
  await share.click();
  await preview.waitFor();
  await checkHints("Click the artwork to save it at full resolution","Long-press the artwork to save it at full resolution","Long-press to save");
  await cdp.detach();
  assert(await native.isDisabled());
  assert.equal(await native.getAttribute("aria-label"),"Share image");
  assert.match(await dialog.locator("#share-status").textContent(),/Sharing unavailable/);
  assert.equal(await dialog.locator("#copy-link").textContent(),"Copy post text");
  const english = "“Evening & light”\n"+post;
  assert.equal(await page.locator("#copy-manual").inputValue(),english);
  assert.deepEqual([...new URL(await dialog.locator("#share-x").getAttribute("href")).searchParams],[["text",english]]);
  await dialog.screenshot({path:path.join(folder,"save-share-desktop.png")});
  await page.click("#close-share");
  await page.setViewportSize({width:390,height:844});
  await page.click("[data-language=ja]");
  await title.fill("Happy_Birthday_Vox-Picta");
  await title.blur();
};
