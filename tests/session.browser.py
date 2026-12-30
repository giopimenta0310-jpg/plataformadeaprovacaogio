"""Run with Playwright Chromium. Exercise two isolated profiles and local logout."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
origin = 'https://approval.test/'
stub = """
window.gio={
 auth:{
  getSession:async()=>({data:{session:localStorage.token?{access_token:localStorage.token}:null}}),
  signOut:async options=>{
   if(options.scope!=='local')throw Error('unexpected scope');
   localStorage.removeItem('token');return {};
  },
  signInWithOAuth:async options=>{window.provider=options.provider;return {}},
  onAuthStateChange:()=>{}
 },
 rpc:async name=>{
  if(name==='is_admin'&&!sessionStorage.attempt){sessionStorage.attempt=1;return {error:true}}
  return {data:name==='is_admin'?true:{posts:[]}};
 },
 from:()=>({select(){return this},eq(){return this},order(){return this},limit(){return this},data:[]}),
 hydrate:()=>{},preview:()=>''
}
"""
def respond(route):
    if route.request.url.split('?')[0] == origin:
        return route.fulfill(path=root/'index.html')
    if route.request.url == origin+'entrar-google.js':
        return route.fulfill(path=root/'entrar-google.js')
    if route.request.url == origin+'gio-neon.js':
        return route.fulfill(body=stub,content_type='application/javascript')
    route.abort()

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    pages = []
    for device in ('one','two'):
        page = browser.new_page()
        page.set_default_timeout(6000)
        page.route('**/*', respond)
        page.goto(origin)
        page.evaluate('value=>localStorage.token=value',device)
        page.reload()
        page.wait_for_selector('#mgmtNav:not([hidden])', state='attached')
        pages.append(page)
    pages[0].locator('#btnLogin').click()
    pages[0].wait_for_selector('#googleLogin')
    pages[1].reload()
    pages[1].wait_for_selector('#mgmtNav:not([hidden])',state='attached')
    pages[0].goto(origin+'?c=00000000-0000-4000-8000-000000000000')
    pages[0].wait_for_function("document.querySelector('#btnLogin').dataset.out === ''")
    pages[0].click('#googleLogin')
    assert pages[0].evaluate('window.provider')=='google'
    browser.close()
    print('PASS: local logout, permission retry, independent sessions, Google button')
