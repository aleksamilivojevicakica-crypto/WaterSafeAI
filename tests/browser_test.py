"""Optional Playwright smoke test. Run with installed Chromium and Playwright."""
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM_PATH') or None,args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((ROOT/'WaterSafeAI.html').as_uri());page.wait_for_selector('h1');page.wait_for_timeout(200)
    assert 'Water quality overview' in page.locator('h1').inner_text()
    page.screenshot(path=str(ROOT.parent/'watersafe-dashboard.png'),full_page=False)
    page.locator('[data-page=forecast]').click();assert 'Next-day forecast' in page.locator('h1').inner_text();page.screenshot(path=str(ROOT.parent/'watersafe-forecast.png'))
    page.locator('[data-page=map]').click();page.locator('[data-station="01463500"]').click();assert page.locator('#station').input_value()=='01463500';page.screenshot(path=str(ROOT.parent/'watersafe-map.png'))
    page.locator('[data-page=simulation]').click();before=page.locator('#scenario-score').inner_text();page.locator('#turbidity_today').evaluate('(el)=>{el.value=120;el.dispatchEvent(new Event("input",{bubbles:true}))}');assert page.locator('#scenario-score').inner_text()!=before;page.screenshot(path=str(ROOT.parent/'watersafe-simulation.png'));page.locator('#reset-sim').click();assert page.locator('#scenario-score').inner_text()==before
    for name in ['Random Forest','Gradient Boosting','XGBoost','Persistence baseline','Linear Regression']:page.locator('#sim-model').select_option(name);assert page.locator('#scenario-score').inner_text()!='—'
    page.locator('[data-page=analytics]').click();assert page.locator('table').count()==1;page.locator('[data-metric=rmse]').click();page.screenshot(path=str(ROOT.parent/'watersafe-analytics.png'))
    page.locator('[data-page=data]').click();page.locator('#next').click();assert 'Page 2' in page.locator('.pagination').inner_text()
    with page.expect_download() as e:page.locator('#download').click()
    download=e.value;assert download.suggested_filename.endswith('.csv');assert download.path().stat().st_size>100
    page.screenshot(path=str(ROOT.parent/'watersafe-data.png'))
    page.locator('#theme').click();assert page.locator('body').evaluate('(e)=>e.classList.contains("dark")')
    page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(200);page.locator('#menu').click();page.locator('[data-page=dashboard]').click();assert page.locator('h1').inner_text()=='Water quality overview';assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    page.screenshot(path=str(ROOT.parent/'watersafe-mobile.png'))
    assert not errors,errors
    browser.close();print('Browser smoke test passed: six pages, station selection, scenario, four models, CSV, theme, responsive navigation.')
