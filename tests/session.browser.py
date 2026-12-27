"""Run with Playwright Chromium. All backend calls are simulated."""
from pathlib import Path
import time
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
origin = 'https://approval.test/'
logouts = []
checks = []

def respond(route):
    url = route.request.url
    if url == origin:
        return route.fulfill(path=root/'index.html')
    if url.startswith(origin) and url[len(origin):] in ('config.js', 'supabase.js', 'planejamento-import.js'):
        return route.fulfill(path=root/url[len(origin):])
    if '/auth/v1/otp' in url:
        return route.fulfill(status=402, json={'message':'Service restricted: exceed_storage_size_quota'})
    if '/rpc/is_admin' in url:
        checks.append(url)
        if len(checks) == 1:
            return route.fulfill(status=503, json={'message':'offline'})
        return route.fulfill(json=True)
    if '/auth/v1/logout' in url:
        logouts.append(url)
        return route.fulfill(status=204)
    route.fulfill(json=[])

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    pages = []
    for device in ('one','two'):
        page = browser.new_page()
        page.set_default_timeout(6000)
        page.route('**/*', respond)
        page.route_web_socket('**/*', lambda ws: None)
        page.add_init_script("window.confirm = () => false")
        page.goto(origin)
        page.evaluate("""session => {
          const ref = new URL(APROVACAO_CONFIG.url).hostname.split('.')[0];
          localStorage.setItem('sb-'+ref+'-auth-token', JSON.stringify(session));
        }""", dict(access_token=device, refresh_token='refresh-'+device,
                   expires_at=int(time.time())+3600, user={'id':'same-user'}))
        page.reload()
        page.wait_for_selector('#mgmtNav:not([hidden])', state='attached')
        pages.append(page)
    assert len(checks) >= 3
    pages[0].evaluate("document.querySelector('#btnLogin').click()")
    pages[0].wait_for_selector('#btnLogout[hidden]', state='attached')
    assert len(logouts) == 1 and 'scope=local' in logouts[0]
    for i, page in enumerate(pages):
        page.reload()
        page.wait_for_function("document.querySelector('#btnLogin').dataset.out === " + ("'1'" if i else "''"))
    pages[0].locator('#btnLogin').click()
    pages[0].fill('#lEmail', 'test@example.com')
    pages[0].click('#lSend')
    pages[0].wait_for_selector('#lMsg:has-text("cota de armazenamento")')
    browser.close()
    print('PASS: restore, retry permissions, local logout, independent sessions')
