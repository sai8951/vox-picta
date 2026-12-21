// Run scripts/build_pages.py with and without --preview first.
// Serve both builds in memory under project paths, with a synthetic microphone only.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const localMono = process.argv.includes("--local");
const folder = localMono ? "build/mono/browser-fixtures" : "studio/browser/pages";
const previewPath = localMono ? "build/mono/preview" : "build/preview";
const releasePath = localMono ? "build/mono/site" : "dist";
const root = "http://127.0.0.1:8775/preview/";
const release = "http://127.0.0.1:8775/vox-picta/";
const rate = 48000;

function fixture(name, signal) {
  const frames = rate * 3;
  const wav = Buffer.alloc(44 + 2 * frames);
  wav.write("RIFF");
  wav.writeUInt32LE(wav.length - 8, 4);
  wav.write("WAVEfmt ", 8);
  wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20);
  wav.writeUInt16LE(1, 22);
  wav.writeUInt32LE(rate, 24);
  wav.writeUInt32LE(rate * 2, 28);
  wav.writeUInt16LE(2, 32);
  wav.writeUInt16LE(16, 34);
  wav.write("data", 36);
  wav.writeUInt32LE(frames * 2, 40);
  for (let i = 0; i < frames; i++) wav.writeInt16LE(signal(i/rate)*32767, 44+i*2);
  const file = path.resolve(folder, name+".wav");
  fs.writeFileSync(file, wav);
  return file;
}

async function main() {
  fs.mkdirSync(folder, { recursive: true });
  const three = fixture("phrase", t => t%1 < .48 ? .21*Math.sin(440*Math.PI*t) : 0);
  const zero = fixture("silence", () => 0);
  let state = 37;
  const noise = fixture("noise", () => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return (state / 2**32 - .5) * .1;
  });
  const browser = await chromium.launch({
    channel: "chrome", headless: true,
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
           "--use-file-for-fake-audio-capture="+three],
  });
  try {
    const page = await browser.newPage({ locale: "ja", viewport: {width:390, height:844} });
    const title = page.locator("#art-title");
    const art = page.locator("#art");
    async function checkOriginal(name, expected) {
      assert.equal((await title.inputValue())+".png", name);
      assert((await bytes("#art")).equals(expected));
    }
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("console", msg => { if (msg.type() === "error") console.error(msg.text()); });
    page.setDefaultTimeout(45000);
    await page.context().route("**/*", route => {
      const url = route.request().url();
      const base = url.startsWith(root) ? root : release;
      if (!url.startsWith(base)) {
        const host = new URL(url).hostname;
        if (/(^|\.)(pypi\.org|pythonhosted\.org)$/.test(host)) {
          errors.push(`Unexpected runtime package request to ${host}`);
        }
        return route.abort();
      }
      const directory = path.resolve(base === root ? previewPath : releasePath);
      const relative = new URL(url).pathname.slice(new URL(base).pathname.length);
      const file = path.resolve(directory, relative || "index.html");
      if (!file.startsWith(directory+path.sep) || !fs.existsSync(file)) {
        return route.fulfill({status:404});
      }
      return route.fulfill({path:file});
    });
    await page.goto(root + "?debug");

    async function bytes(selector) {
      const encoded = await page.locator(selector).evaluate(async el => {
        const blob = await (await fetch(el.src || el.href)).blob();
        return new Promise(resolve => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result.split(",")[1]);
          reader.readAsDataURL(blob);
        });
      });
      return Buffer.from(encoded,"base64");
    }
    async function run(file, name) {
      const prev = await page.locator("#art").getAttribute("src");
      if (file) await page.locator("#recording").setInputFiles(file);
      else {
        await page.click("#record-mic");
        await page.waitForSelector("#record-mic[data-active=true]");
        await page.waitForTimeout(2650);
        await page.click("#record-mic");
      }
      await page.waitForFunction(old => document.querySelector("#art").getAttribute("src") !== old ||
        document.querySelector(".is-error"), prev);
      await page.waitForSelector("#recording:enabled", {state:"attached"});
      console.log(name, await page.locator("#status").textContent());
      assert.equal(await page.locator(".is-error").count(), 0);
      const png = await bytes("#art");
      fs.writeFileSync(path.join(folder, name+".png"), png);
      if (await page.locator("#inspector").count() === 0) return { png };
      const json = await bytes("#inspector a");
      fs.writeFileSync(path.join(folder, name+".json"), json);
      console.log(await page.locator("#inspector p").textContent());
      return { png, ...JSON.parse(json) };
    }

    const guide = page.locator("#duration-guide");
    assert.match(await guide.textContent(), /0\.1秒から.*約5分.*15分程度/s);
    const first = await run(three,"first");
    const repeat = await run(three,"repeat");
    assert.equal(first.meta.style.layout, "field");
    assert.equal(first.strokes.length, 3);
    assert.deepEqual(first.frames,repeat.frames);
    assert.deepEqual(first.strokes,repeat.strokes);
    assert(first.png.equals(repeat.png));
    await page.locator("#art").click();
    assert.match(await page.locator("#inspector output").textContent(), /px/);
    assert((await run(null,"mic")).strokes.length >= 2);
    assert((await run("web/assets/Happy_Birthday_Vox-Picta.m4a","demo")).strokes.length > 1);
    assert.equal((await run(zero,"zero")).strokes.length,0);
    assert.match(await page.locator("#status").textContent(), /無音/);
    await page.click("[data-language=en]");
    assert.match(await guide.textContent(), /From 0\.1 sec.*Around 5 min.*Around 15 min/s);
    assert.equal((await run(noise,"noise")).strokes.length,0);
    assert.match(await page.locator("#status").textContent(), /No voice/);
    for (const [layout, layers] of [["phrase","impasto"], ["field","reserve"], ["field","timbre"], ["field","articulation"]]) {
      await page.goto(root + "?debug&layout="+layout+"&layers="+layers);
      const test = await run(three, layout+"-"+layers);
      if (layers === "timbre" || layers === "articulation") {
        assert.deepEqual(test.strokes.map(s => s.xy), first.strokes.map(s => s.xy));
        for (const s of test.strokes) assert.equal(s.technique.length, s.xy.length);
        assert(test.png.equals((await run(three, layers+"-again")).png));
      }
      assert.equal(test.meta.style.layout, layout);
      assert.equal(test.meta.style.layers, layers);
      assert.deepEqual(test.strokes.map(s => s.rgb), first.strokes.map(s => s.rgb));
      assert.equal(await page.locator('select[name=layout]').inputValue(), layout);
      assert.equal(await page.locator('select[name=layers]').inputValue(), layers);
      assert(!first.png.equals(test.png));
    }
    await page.goto(root);
    assert(first.png.equals((await run(three,"normal")).png));
    assert.equal(await page.locator("#inspector").count(),0);
    const demo = "web/assets/Happy_Birthday_Vox-Picta.m4a";
    await page.goto(root+"?debug&whisper=1");
    const reference = await run(demo, "reference");
    assert.equal(reference.meta.style.whisper, "cool");
    await page.click("[data-language=ja]");
    await page.goto(release);
    await page.locator("#art").evaluate(el => el.decode());
    assert.equal(await page.locator("#art").evaluate(el => el.naturalWidth), 1328);
    assert(await title.isHidden());
    assert(await page.locator("#share").isHidden());
    assert(await page.locator("#copy-site").isVisible());
    const galleryTitle = page.locator("#gallery-title");
    const saveHint = page.locator(".gallery .save-hint");
    assert(await saveHint.isHidden());
    assert.equal(await galleryTitle.textContent(),"サンプル作品");
    await page.click("[data-language=en]");
    assert.equal(await galleryTitle.textContent(),"Sample Artwork");
    await page.click("[data-language=ja]");
    const input = page.locator("#recording");
    const formats = (await page.locator("#input-hint").innerText()).match(/\b[A-Z0-9]{2,4}\b/gi);
    assert.equal(await input.getAttribute("accept"),formats.map(ext=>"."+ext.toLowerCase()).join(","));
    const sample = await art.getAttribute("src");
    // A readable WAV with an unlisted suffix must stop before decoding.
    await input.setInputFiles({name:"voice.wav.avi",mimeType:"audio/wav",buffer:fs.readFileSync(three)});
    assert.equal(await page.locator("#feedback.is-error #status").textContent(),
      "このファイル形式には対応していません。");
    await page.click("[data-language=en]");
    await page.locator("#drop-zone").evaluate(zone => {
      const dataTransfer = new DataTransfer();
      dataTransfer.items.add(new File(["test"],"recording",{type:"video/mp4"}));
      zone.dispatchEvent(new DragEvent("drop",{dataTransfer,bubbles:true,cancelable:true}));
    });
    assert.equal(await page.locator("#feedback.is-error #status").textContent(),
      "This file format is not supported.");
    assert.equal(await art.getAttribute("src"),sample);
    assert(await input.isEnabled());
    await page.click("[data-language=ja]");
    const published = await run(demo, "published");
    assert(await saveHint.isVisible());
    assert.equal(await galleryTitle.textContent(),"あなたの作品");
    assert(published.png.equals(reference.png));
    assert.equal(await page.locator("#inspector").count(), 0);
    assert(await page.locator("#share").isVisible());
    assert.equal(await title.inputValue(), "Happy_Birthday_Vox-Picta");
    await checkOriginal("Happy_Birthday_Vox-Picta.png", published.png);
    assert.equal(await page.locator(".extension").textContent(), ".png");
    assert.equal(await page.locator("#art-details").textContent(), "1600 × 900 (px)");
    await page.locator(".wordmark").screenshot({path:path.join(folder,"wordmark-mobile.png")});
    const touch = await page.context().newCDPSession(page);
    await touch.send("Emulation.setTouchEmulationEnabled",{enabled:true});
    for (const lang of ["en","ja"]) {
      await page.click("[data-language="+lang+"]");
      const hintBox = await saveHint.boundingBox();
      const headingBox = await galleryTitle.boundingBox();
      const frame = await page.locator(".art-frame").boundingBox();
      assert(hintBox.x >= headingBox.x + headingBox.width && hintBox.y + hintBox.height <= frame.y);
      assert(Math.abs(hintBox.x + hintBox.width - frame.x - frame.width) < 1);
      await page.locator(".gallery").screenshot({path:path.join(folder,"gallery-touch-"+lang+".png")});
    }
    await touch.send("Emulation.setTouchEmulationEnabled",{enabled:false});
    await touch.detach();
    await page.setViewportSize({width:1440,height:1000});
    for (const lang of ["en","ja"]) {
      await page.click("[data-language="+lang+"]");
      await page.locator(".gallery").screenshot({path:path.join(folder,"gallery-pc-"+lang+".png")});
      await page.screenshot({path:path.join(folder,"desktop-"+lang+".png"),fullPage:true});
    }
    await page.setViewportSize({width:390,height:844});
    await page.locator(".gallery").screenshot({path:path.join(folder,"caption-mobile.png")});
    await require("./share.cjs")(page, folder);
    await title.fill("春の声.png");
    await title.press("Enter");
    assert.equal(await title.inputValue(), "春の声");
    await checkOriginal("春の声.png", published.png);
    await title.fill("temporary");
    await title.press("Escape");
    assert.equal(await title.inputValue(), "春の声");
    await title.fill("夜/空:1");
    await title.blur();
    assert.equal(await title.inputValue(), "夜_空_1");
    // Both the upload name and later edits are untrusted text, never markup or a URL.
    const imageURL = await art.getAttribute("src");
    await title.fill('../<b id="name-marker">空</b>\u202e');
    assert.equal(await page.locator("#name-marker").count(), 0);
    await title.blur();
    assert(!/[<>"/\\\u202e]/u.test(await title.inputValue()));
    assert.equal(await art.getAttribute("src"), imageURL);
    await title.fill("CON.png.PNG");
    await title.blur();
    await checkOriginal("_CON.png", published.png);
    await title.fill("長い名前".repeat(55));
    await title.blur();
    assert(Buffer.byteLength((await title.inputValue())+".png") <= 255);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await title.fill("   ");
    await title.blur();
    assert.equal((await title.inputValue())+".png", "Happy_Birthday_Vox-Picta.png");
    await page.setViewportSize({width:1280,height:900});
    await title.fill("夕暮れのアリア");
    await title.blur();
    await page.locator(".wordmark").screenshot({path:path.join(folder,"wordmark-desktop.png")});
    for (const lang of ["en","ja"]) {
      await page.click("[data-language="+lang+"]");
      assert.equal(await galleryTitle.textContent(),lang==="en" ? "Your Artwork" : "あなたの作品");
      for (const width of [900,1280,1440]) {
        await page.setViewportSize({width,height:900});
        await page.waitForFunction(() => {
          const top = selector => document.querySelector(selector).getBoundingClientRect().top;
          return Math.abs(top(".recording-guide")-top(".site-share")) < 1;
        },null,{timeout:2000});
      }
    }
    await page.locator(".studio").screenshot({path:path.join(folder,"dividers-desktop.png")});
    await page.locator(".gallery").screenshot({path:path.join(folder,"caption-desktop.png")});
    await checkOriginal("夕暮れのアリア.png", published.png);
    await page.setViewportSize({width:390,height:844});
    await run({name: "<em>声\u202e.WAV", mimeType: "audio/wav", buffer: fs.readFileSync(three)}, "upload-name");
    assert.equal(await page.locator(".art-caption em").count(), 0);
    assert.equal(await title.inputValue(), "_em_声");
    await page.goto(release+"?debug&layers=reserve&layout=spiral&whisper=pure");
    const query = await run(demo, "query");
    assert(query.png.equals(published.png));
    assert.equal(await page.locator("#inspector").count(), 0);
    assert.equal(await page.locator('a[download$=".json"]').count(), 0);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    const live = await run(null, "release-mic");
    assert.equal(await title.inputValue(), "マイクの歌声");
    await title.fill("ひと声");
    await checkOriginal("ひと声.png", live.png);
    assert.equal(await page.locator("#inspector").count(), 0);
    const silent = await run(zero, "release-zero");
    assert.equal(await title.inputValue(), "人の声が聴こえない");
    assert.match(await page.locator("#status").textContent(), /無音/);
    await checkOriginal("人の声が聴こえない.png", silent.png);
    await title.fill("静寂");
    await page.click("[data-language=en]");
    assert.equal(await title.inputValue(), "静寂");
    await checkOriginal("静寂.png", await bytes("#art"));
    await run(noise,"release-noise");
    assert.equal(await title.inputValue(), "No voice detected");
    assert.match(await page.locator("#status").textContent(), /No voice/);

    const home = page.locator("a.wordmark");
    assert.equal(await home.textContent(), "Vox Picta");
    assert.equal(await home.locator("span").textContent(), "i");
    const prompts = [];
    let accept = false;
    page.on("dialog", dialog => {
      prompts.push(dialog.message());
      return accept ? dialog.accept() : dialog.dismiss();
    });
    async function checkHome() {
      await Promise.all([page.waitForEvent("load"), home.click()]);
      assert.equal(page.url(), release);
      assert(await page.locator("#sample-title").isVisible());
      assert(await saveHint.isHidden());
      assert(await page.locator("#share").isHidden());
      assert(await title.isHidden());
    }
    await home.hover();
    assert(await home.evaluate(el => getComputedStyle(el).color === getComputedStyle(el.parentElement).color &&
      getComputedStyle(el).textDecorationLine === "none"));
    await checkHome();
    assert.deepEqual(prompts, []);
    assert.equal(await home.getAttribute("aria-label"), "Vox Picta — Return to the sample");

    // Click during file analysis before even a short clip can finish.
    await page.evaluate(() => document.addEventListener("change", () => {
      document.querySelector(".wordmark").click();
    }, { once: true }));
    await run(three, "continue-processing");
    assert.deepEqual(prompts, ["Stop creating this painting and return to the sample?"]);
    assert(await page.locator("#share").isVisible());

    await page.click("[data-language=ja]");
    await page.click("#record-mic");
    await page.waitForSelector("#record-mic[data-active=true]");
    await home.click();
    assert.equal(prompts[1], "マイク入力を中止してサンプルに戻りますか？");
    assert.match(await page.locator("#status").textContent(), /マイク入力中/);
    assert.equal(await page.locator("#record-mic").getAttribute("data-active"), "true");
    accept = true;
    await checkHome();
    assert.equal(prompts[2], prompts[1]);
    assert.equal(await home.getAttribute("aria-label"), "Vox Picta — サンプルに戻る");

    // Hold permission pending so the exact Cancel threshold is independent of device speed.
    await page.clock.install({time: new Date("2026-01-01T00:00:00Z")});
    await page.clock.pauseAt(new Date("2026-01-01T00:00:05Z"));
    await page.evaluate(() => {
      navigator.mediaDevices.getUserMedia = () => new Promise(() => {});
    });
    const label = page.locator("#mic-label");
    const clickMic = () => page.locator("#record-mic").evaluate(el => el.click());
    const actionBoxes = () => page.locator(".input-actions .button").evaluateAll(buttons =>
      buttons.map(button => {
        const {x, y, width, height} = button.getBoundingClientRect();
        return [x, y, width, height];
      }));
    for (const width of [390, 1280]) {
      await page.setViewportSize({width, height: 844});
      for (const [lang, start, cancel] of [["ja", "マイクで歌う", "キャンセル"], ["en", "Sing into your mic", "Cancel"]]) {
        await page.locator(`[data-language=${lang}]`).evaluate(el => el.click());
        const before = await actionBoxes();
        await clickMic();
        await page.clock.runFor(499);
        assert.equal(await label.textContent(), start);
        assert.deepEqual(await actionBoxes(), before);
        await page.clock.runFor(1);
        assert.equal(await label.textContent(), cancel);
        assert.deepEqual(await actionBoxes(), before);
        await clickMic();
        assert.equal(await label.textContent(), start);
      }
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
