const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const site = "https://sai8951.github.io/vox-picta/";

module.exports = async function checkSharing(page, folder) {
  const title = page.locator("#art-title");
  const share = page.locator("#share");
  const options = page.locator("#share-options");
  const copy = page.locator("#copy-url");
  const save = page.locator("#save-share");
  const original = await page.locator("#save").getAttribute("href");
  assert(await share.isVisible());
  assert.equal((await share.textContent()).trim(),"シェア");
  await page.evaluate(() => {
    window.shares = [];
    window.events = [];
    window.open = () => {
      window.events.push("open");
      return window.blocked ? null : {location:{replace(url){window.postUrl=url;}}};
    };
    navigator.canShare = ({files}) => files.length === 1 && files[0].type === "image/png";
    navigator.share = async data => {
      window.shares.push({...data, active: navigator.userActivation.isActive});
      if (window.failure) throw new DOMException("test", window.failure);
    };
    Object.defineProperty(navigator, "clipboard", {configurable:true, value:{
      write: async ([item]) => {
        if (window.denied) throw new DOMException("denied","NotAllowedError");
        window.image = await item.getType("image/png");
        window.events.push("copied");
      },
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
      const {files:[file],title,url,active} = window.shares.at(-1);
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
      return {active,title,url,width:bitmap.width,height:bitmap.height,
        same:raw.every((v,i)=>v===top[i]), white:band.slice(0,1600*4).every(v=>v===255),
        ink:band.some(v=>v!==255), labels:window.labels.splice(0),
        data:await new Promise(resolve=>{
          const reader=new FileReader();
          reader.onload=()=>resolve(reader.result.split(",")[1]);
          reader.readAsDataURL(file);
        })};
    });
    assert.equal(result.title,expected);
    assert.equal(result.url,site);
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

  await title.fill("春の声");
  await share.click();
  await page.click("#share-other");
  assert.match(await page.locator("#share-help").textContent(), /クリップボード/);
  const height = await checkFile("春の声","share");
  const long = "夕暮れのアリアと星空".repeat(6);
  await title.fill(long);
  await share.click();
  await page.click("#share-other");
  assert(await checkFile(long,"share-long") > height);
  assert.equal(await page.locator("#save").getAttribute("href"), original);
  await page.evaluate(() => window.failure="AbortError");
  await page.click("#share-other");
  assert(await options.isVisible());
  assert.equal(await page.locator("#share-status").textContent(),"");
  await page.evaluate(() => window.failure="NotAllowedError");
  await page.click("#share-other");
  assert.match(await page.locator("#share-status").textContent(), /直接共有/);
  await page.keyboard.press("Escape");
  assert(await options.isHidden());
  assert.equal(await share.getAttribute("aria-expanded"),"false");
  await title.fill("夏の声");
  assert(await options.isHidden());
  await page.evaluate(() => { navigator.canShare=()=>false; });
  await share.click();
  assert(await page.locator("#share-other").isHidden());
  const artwork = options.getByRole("group", { name: "作品をシェア" });
  const links = options.getByRole("group", { name: "Vox Pictaを紹介" });
  assert(await artwork.locator("#share-x").isVisible());
  assert(await links.locator("#copy-url").isVisible());
  const xDraft = site + "\n#vox_picta";
  for (const [name, endpoint, key, value = site] of [
    ["X", "https://x.com/intent/tweet", "text", xDraft],
    ["Facebook", "https://www.facebook.com/sharer/sharer.php", "u"],
    ["LINE", "https://social-plugins.line.me/lineit/share", "url"],
  ]) {
    const link = links.getByRole("link", { name, exact:true });
    assert(await link.isVisible());
    assert.equal(await link.getAttribute("href"), endpoint+"?"+key+"="+encodeURIComponent(value));
    assert.equal(await link.getAttribute("rel"), "noopener noreferrer");
  }
  await page.click("#share-x");
  await page.waitForFunction(()=>window.postUrl);
  assert.deepEqual(await page.evaluate(()=>window.events),["copied","open"]);
  const intent = new URL(await page.evaluate(()=>window.postUrl));
  assert.equal(intent.origin+intent.pathname,"https://x.com/intent/tweet");
  assert.deepEqual([...intent.searchParams], [["text", xDraft]]);
  assert(!intent.href.includes(encodeURIComponent("夏の声")));
  const [download] = await Promise.all([page.waitForEvent("download"),save.click()]);
  assert.equal(download.suggestedFilename(),"夏の声-share.png");
  const png = fs.readFileSync(await download.path());
  assert.equal(png.readUInt32BE(16),1600);
  assert.equal(png.readUInt32BE(20),height);
  assert(await page.evaluate(async () => {
    const image = await window.image.arrayBuffer();
    const saved = await (await fetch(document.querySelector("#save-share").href)).arrayBuffer();
    const bytes = new Uint8Array(saved);
    return image.byteLength===saved.byteLength && new Uint8Array(image).every((v,i)=>v===bytes[i]);
  }));
  await page.evaluate(()=>window.blocked=true);
  await page.click("#share-x");
  await page.waitForSelector("#open-x");
  await page.evaluate(()=>window.denied=true);
  await page.click("#share-x");
  assert.match(await page.locator("#share-status").textContent(), /コピーできません/);
  assert.deepEqual(await page.evaluate(()=>window.events),["copied","open","copied","open"]);
  await page.evaluate(()=>window.denied=false);
  await page.click("#copy-image");
  await page.waitForFunction(()=>window.events.length===5);
  const [insta] = await Promise.all([page.waitForEvent("download"),page.click("#share-instagram")]);
  assert(fs.readFileSync(await insta.path()).equals(png));
  assert(await page.locator("#open-instagram").isVisible());
  await copy.click();
  assert.equal(await page.evaluate(()=>window.copied),site);
  await page.evaluate(()=>{navigator.clipboard.writeText=async()=>{throw Error("blocked");};});
  await copy.click();
  assert.equal(await page.locator("#site-url").inputValue(),site);
  for (const width of [320,390,1280]) {
    await page.setViewportSize({width,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    const a=await share.boundingBox(), b=await page.locator("#save").boundingBox();
    assert.equal(a.y,b.y);
    assert(b.x>=a.x+a.width);
  }
  await page.setViewportSize({width:390,height:844});
  await page.click("[data-language=en]");
  await page.evaluate(() => { navigator.share = undefined; navigator.canShare = undefined; });
  await title.fill("Sunrise");
  await share.click();
  assert(await options.isVisible());
  assert.equal(await save.getAttribute("download"),"Sunrise-share.png");
  assert.equal(await copy.textContent(),"Copy site URL");
  assert(await options.getByRole("group",{name:"Share Vox Picta"}).isVisible());
  await page.setViewportSize({width:1280,height:900});
  await options.screenshot({path:path.join(folder,"social-desktop.png")});
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.evaluate(()=>window.shares.length),4);
  await page.click("[data-language=ja]");
  // Repeat at the same width with touch as the primary input.
  const session = await page.context().newCDPSession(page);
  await session.send("Emulation.setTouchEmulationEnabled", {enabled:true, maxTouchPoints:5});
  await page.waitForFunction(()=>matchMedia("(pointer: coarse)").matches);
  await title.fill("春の声");
  await share.click();
  const help = page.locator("#share-help");
  assert.equal(await help.textContent(),"X・Instagramでは保存した画像を選んで投稿してください。");
  await share.click();
  await page.evaluate(()=>{
    navigator.share = async () => {};
    navigator.canShare = () => true;
    window.events = [];
    window.blocked = false;
    window.postUrl = null;
    document.querySelector("#save-share").addEventListener("click",()=>window.events.push("download"));
  });
  await share.click();
  assert.equal(await help.textContent(),"「アプリで共有」から直接シェアできます。X・Instagramでは保存した画像を選んで投稿してください。");
  await page.locator(".gallery").screenshot({path:path.join(folder,"social-mobile.png")});
  const [mobile] = await Promise.all([page.waitForEvent("download"),page.click("#share-x")]);
  assert.equal(mobile.suggestedFilename(),"春の声-share.png");
  assert(fs.readFileSync(await mobile.path()).equals(fs.readFileSync(path.join(folder,"share.png"))));
  assert.deepEqual(await page.evaluate(()=>window.events),["download","open"]);
  assert.equal(await page.evaluate(()=>window.postUrl),intent.href);
  await page.click("[data-language=en]");
  assert.match(await help.textContent(),/select the saved image/);
  await page.click("[data-language=ja]");
  await session.send("Emulation.setTouchEmulationEnabled", {enabled:false});
  await session.detach();
  await title.fill("Happy_Birthday_Vox-Picta");
  await title.blur();
};
