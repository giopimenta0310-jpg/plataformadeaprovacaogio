from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
stub = """
let tries=0;
window.gio={
 auth:{getSession:async()=>({data:{session:++tries>1?{}:null}}),
       onAuthStateChange:fn=>{window.notify=fn}},
 rpc:async name=>{
   if(name!=='central_agencia')throw Error(name);
   return {data:{clients:['A','B','C'].map((nome,id)=>({id,nome,ativo:true,slug:nome,
     tipo:id===2?'diagramacao':'social',token_publico:'test'+id})),
     profiles:[],rounds:[],posts:[],works:[{cliente_id:2,status:'finalizado'}],events:[]}};
 }
};
"""
def respond(route):
    name=route.request.url.split('/')[-1]
    if name=='central-agencia':
        return route.fulfill(path=root/'central-agencia.html')
    if name=='gio-neon.js':
        return route.fulfill(content_type='application/javascript',body=stub)
    route.fulfill(body='')

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page()
    page.route('**/*',respond)
    page.goto('https://approval.test/central-agencia')
    page.wait_for_selector('[data-client]',timeout=5000)
    assert page.locator('#metricClients').inner_text()=='3'
    assert page.locator('#googleLogin').is_hidden()
    for width in (1280,390):
        page.set_viewport_size({'width':width,'height':820})
        assert page.locator('[data-client]').count()==3
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.evaluate('''async()=>{
      const fixture=(await gio.rpc('central_agencia')).data;
      gio.rpc=async name=>name==='is_admin'?{data:true}:{error:{code:'PGRST202'}};
      gio.from=table=>({select(){return this},eq(){return {data:fixture.clients}},error:true});
      await iniciar();
    }''')
    assert page.locator('#metricClientsNote').inner_text()=='Estatísticas incompletas'
    assert page.locator('[data-client]').count()==3
    page.fill('#clientSearch','C')
    assert page.locator('[data-client]:visible').count()==1
    browser.close()
    print('PASS Central and delayed login')

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page()
    calls=[]
    def exchange(route):
        url=route.request.url
        if '/retorno-google' in url:
            return route.fulfill(path=root/'retorno-google.html')
        if '/api/auth/get-session' in url:
            calls.append(url.split('get-session')[1])
            return route.fulfill(json={'session':{},'user':{}})
        respond(route)
    page.route('**/*',exchange)
    page.goto('https://approval.test/retorno-google?neon_auth_session_verifier=fixture')
    page.wait_for_url('https://approval.test/central-agencia')
    assert calls==['?neon_auth_session_verifier=fixture','']
    browser.close()
    print('PASS single exchange and session check')
