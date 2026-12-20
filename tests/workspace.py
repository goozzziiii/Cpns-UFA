"""Run against the local static server or a published Pages URL."""
import os, json
from playwright.sync_api import sync_playwright

url = os.getenv('TEST_URL', 'http://127.0.0.1:8765/Cpnsquant/')
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path='/usr/bin/chromium')
    for width in [360, 768, 1440]:
        page = browser.new_page(viewport=dict(width=width,height=940),
                                ignore_https_errors=os.getenv('TEST_PROXY_TLS')=='1')
        page.set_default_timeout(8000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append(m.text) if m.type=='error' else None)
        el = page.locator

        def done():
            page.wait_for_function("document.querySelector('#status').textContent.startsWith('Selesai')",timeout=60000)

        def visit(tab):
            if width < 1000:
                el('header button').first.click()
            el(f'#nav [data-tab="{tab}"]').click()
            assert el('#'+tab).is_visible()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),tab

        assert page.goto(url).ok
        for key, value in zip(['TWK','TIU','TKP'],['100','150','200']):
            el('#first'+key).fill(value)
        assert el('#firstTotal').inner_text()=='450 / 550'
        el('#onboard button').click()
        done()
        assert page.evaluate('results.length===245 && config.iterations===400 && config.seed===123')
        for tab in page.evaluate('Object.keys(modules)'):
            visit(tab)
        visit('analytics')
        assert el('#viz circle').count()==245
        el("#comparison").select_option("best")
        assert el("#viz title").count()==255
        visit('historical')
        el('#histStage').select_option('final')
        assert el('#histTable tr').count()>2 and el('#histViz title').count()
        visit('screener')
        if width==360:
            el('#filters summary').click()
        for key in ['p10','q','ratio','p','robust']:
            el('#sort').select_option(key)
            assert page.evaluate("""k=>{
              const value=r=>k==='ratio'?-r.n/r.q:r[k];
              return document.querySelector('#ranking .job').textContent===[...results].sort((a,b)=>value(b)-value(a))[0].job
            }""",key)
        el('#filter').select_option(index=1)
        assert el('#ranking .job').count()
        el('#filter').select_option(index=0)
        el('#search').fill('no-such-formation')
        assert not el('#ranking .job').count()
        el('#search').fill('')
        el('[aria-label="Halaman berikut"]').click()
        assert el('#pages').inner_text().startswith('2 /')
        star=el('#ranking [aria-pressed]').first
        identity=star.get_attribute('aria-label').split()[-1]
        star.click()
        el('#watchOnly').check()
        assert el('#ranking .job').count()==1
        el('#ranking .job').first.click()
        assert identity in el('#detail').inner_text()
        visit('settings')
        page.get_by_text('Conservative',exact=True).click()
        done()
        assert page.evaluate('resultConfig.risk===75')
        el('#dataset').select_option('workbook')
        done()
        assert page.evaluate('results.length===23')
        visit('data')
        with page.expect_download() as download:
            page.get_by_text('Export hasil CSV').click()
        assert len(download.value.path().read_text().splitlines())>=24
        record=dict(inst='Test',job='Test job',unit='Unit',education='S1',q=3)
        el('#customFile').set_input_files(dict(name='test.json',mimeType='application/json',buffer=json.dumps([record]).encode()))
        page.get_by_text('Import dan simulasikan').click()
        page.wait_for_function("dataset==='custom'")
        done()
        assert page.evaluate("results.length===1 && results[0].job==='Test job'")
        visit('data')
        el('#overrides').fill('1000000;42')
        page.get_by_text('Validasi & simpan',exact=True).first.click()
        el('header .primary').click()
        done()
        assert page.evaluate('results[0].n===42')
        page.reload()
        assert page.evaluate("watch.length===1 && config.risk===75 && dataset==='custom' && over[1000000]===42")
        assert not errors,errors
        page.close()
        print('PASS',width,flush=True)
