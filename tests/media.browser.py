"""Exercise the actual browser encoders locally without contacting Supabase."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
html = (root/'index.html').read_text()
start = html.index('const LIMIT =')
end = html.index('const blob = path', start)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.route('**/*', lambda route: route.fulfill(path=root/'mediabunny.js') if
        route.request.url.endswith('/mediabunny.js') else route.fulfill(content_type='text/html', body='<html></html>'))
    page.goto('https://media.test/')
    page.add_script_tag(content=html[start:end])
    print(page.evaluate("""async () => {
      const canvas = document.createElement('canvas');
      canvas.width = 1600; canvas.height = 900;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = 'orange';
      ctx.fillRect(50,50,1500,800);
      const png = new File([await new Promise(r => canvas.toBlob(r))], 'art.png', {type:'image/png'});
      for (const width of [1080,720]){
        const out = await optimizeImage(png,width);
        const bitmap = await createImageBitmap(out);
        if (out.size >= png.size || bitmap.width !== width || out.type !== 'image/webp') throw Error('image');
        const check = document.createElement('canvas').getContext('2d');
        check.drawImage(bitmap,0,0);
        if (check.getImageData(0,0,1,1).data[3] !== 0) throw Error('alpha');
      }
      for (const type of ['image/gif','image/webp','image/jpeg']){
        const small = new File(['test'],'image',{type});
        if (await optimizeImage(small) !== small) throw Error('fallback');
      }
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      const osc = audio.createOscillator(); osc.connect(dest); osc.start();
      const stream = canvas.captureStream(24);
      stream.addTrack(dest.stream.getAudioTracks()[0]);
      const rec = new MediaRecorder(stream,{mimeType:'video/webm;codecs=vp8,opus'});
      const chunks = [];
      rec.ondataavailable = e => chunks.push(e.data);
      const done = new Promise(r => rec.onstop=r);
      rec.start();
      for(let i=0;i<24;i++){
        ctx.fillRect(i,0,20,20);
        await new Promise(r => setTimeout(r,50));
      }
      rec.stop(); await done; await audio.close();
      const video = await compressVideo(new File(chunks,'sample.webm',{type:'video/webm'}));
      const M = window.Mediabunny;
      const input = new M.Input({source:new M.BlobSource(video),formats:M.ALL_FORMATS});
      const v = await input.getPrimaryVideoTrack();
      if (!await input.getPrimaryAudioTrack() || v.displayWidth !== 1280 || v.displayHeight !== 720) throw Error('video');
      return 'PASS WebP, alpha, fallback, 720p video with audio';
    }"""))
    browser.close()
