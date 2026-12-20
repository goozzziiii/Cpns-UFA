import os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for mobile in (False,True):
  page=b.new_page(viewport={'width':390,'height':844} if mobile else {'width':1440,'height':900})
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(os.getenv('TEST_URL',(root/'index.html').as_uri()))
  assert page.locator('#onboard').is_visible()
  for k,n in [('firstTWK','100'),('firstTIU','150'),('firstTKP','200')]:page.locator('#'+k).fill(n)
  assert page.locator('#firstTotal').inner_text()=='450 / 550'
  page.locator('#onboard button[type=submit]').click()
  page.locator('#status').wait_for(state='visible');page.wait_for_function("document.getElementById('status').textContent.startsWith('Selesai')",timeout=60000)
  assert page.locator('#ranking tr').count()>0
  assert page.locator('#detail').text_content().find('Historical calibration')>=0
  if not mobile:page.screenshot(path=str(root.parent/'private/desktop.png'),full_page=True)
  else:page.screenshot(path=str(root.parent/'private/mobile.png'),full_page=True)
  page.evaluate("show('historical')")
  assert page.locator('#historyCards .card').count()==4
  assert page.locator('#histTable tr').count()>0
  page.locator('#histStage').select_option('final')
  assert page.locator('#histTable tr').count()>2
  page.evaluate("show('analytics');visuals()")
  assert page.locator('#viz svg').count()>=3
  page.evaluate("show('overview')")
  page.locator('#dataset').select_option('workbook')
  page.wait_for_function("document.getElementById('status').textContent.startsWith('Selesai')",timeout=60000)
  assert page.locator('#scopeSummary').inner_text().startswith('23 / 23')
  page.locator('#dataset').select_option('kementan')
  page.locator('#scopeSummary').click()
  page.locator('#eduFilter').fill('KIMIA')
  page.locator('#eduFilter').press('Tab')
  page.wait_for_function("document.getElementById('status').textContent.startsWith('Selesai')",timeout=60000)
  assert page.locator('#ranking tr').count()>0
  assert not errors,errors
  print('PASS',('mobile' if mobile else 'desktop'),flush=True)
  page.close()
 b.close()
