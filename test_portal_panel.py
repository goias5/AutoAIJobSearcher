"""O painel usa porta efêmera. Todas as páginas de vagas e envios são simulados."""
import threading
import time
import pytest
import uvicorn
from playwright.sync_api import sync_playwright, expect
import main, other_forms, routing
from test_app import J
from test_routing import LI, IN, MID, GH
from test_submit import document, fields


def test_panel_import_and_continue(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DATA',tmp_path/'db')
    monkeypatch.setattr(main.semantic,'available',lambda:False)
    monkeypatch.setattr(main.submission,'run',lambda *args:pytest.fail('Envio inesperado'))
    def single(board,number):
        return J.copy(),dict(id=1,title=J['title'],absolute_url=GH,questions=[
            dict(required=True,label=k,fields=[dict(name=k,type='input_text')])
            for k in ('first_name','email','resume')])
    monkeypatch.setattr(main.listings,'single',single)
    with main.db() as c:
        main.put(c,'profile',dict(boards='test',verified=True,name='Ana',surname='Teste',phone='123',email=fields['email']))
        main.store_pdf(c,document())
        main.add(c,dict(J,key='gh:test:2',url=GH[:-1]+'2'))
        main.put(c,'forms',{'gh:test:2':dict(questions=[],resume=True,checked=time.time())})
    server=uvicorn.Server(uvicorn.Config(main.app,host='127.0.0.1',port=0,log_level='error'))
    thread=threading.Thread(target=server.run,daemon=True)
    thread.start()
    try:
        for _ in range(120):
            if server.started:break
            time.sleep(.05)
        base='http://127.0.0.1:'+str(server.servers[0].sockets[0].getsockname()[1])
        monkeypatch.setattr(main,'BASE',base)
        with sync_playwright() as pw:
            b=pw.chromium.launch(headless=True,channel='msedge')
            page=b.new_page()
            page.set_default_timeout(5000)
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(base)
            page.locator('#b1').wait_for()
            for origin in (LI,IN):
                page.get_by_role('button',name='Job sites',exact=True).click()
                page.locator('#routeLinks').fill('\n'.join([origin,MID,GH]))
                page.locator('#importLink').click()
                expect(page.locator('#otherBox')).to_be_hidden()
                expect(page.locator('#view')).to_contain_text('Greenhouse')
            expect(page.locator('#view')).to_contain_text('Indeed Brazil')
            expect(page.locator('#view')).to_contain_text('LinkedIn Jobs')
            expect(page.locator('#list button')).to_have_count(2)
            expect(page.locator('#batch')).to_contain_text('(2)')
            page.locator('#q').fill('Indeed')
            expect(page.locator('#batch')).to_contain_text('(1)')
            page.locator('#batch').click()
            expect(page.locator('#batchInfo')).not_to_contain_text(GH[:-1]+'2')
            page.locator('#finishBatch').click()
            page.locator('#q').fill('')
            calls=[]
            def intercept(route):
                calls.append(route.request.url)
                if len(calls)==1:
                    route.fulfill(status=409,json={'detail':'Formulário alterado'})
                else:
                    route.fulfill(json='Conferir envio')
            page.route('**/submit/*',intercept)
            page.locator('#batch').click()
            expect(page.locator('#goBatch')).to_be_disabled()
            page.locator('#batchAllow').check()
            page.locator('#goBatch').click()
            expect(page.locator('#progress')).to_contain_text('Verify submission')
            expect(page.locator('#batchResult')).to_have_text('Confirmed applications: 0 of 2')
            assert [url.split('/')[-1] for url in calls]==[node.get_attribute('id')[1:] for node in page.locator('#list button').all()]
            page.locator('#finishBatch').click()
            with main.db() as c:
                main.put(c,'profile',dict(main.profile(c),contracts='clt'))
            page.reload()
            expect(page.locator('#batch')).to_contain_text('(0)')
            expect(page.locator('#tabs')).to_contain_text('Action needed 2')
            page.locator('#batch').click()
            expect(page.locator('#batchIssues')).to_contain_text('Verify the contract type')
            expect(page.locator('#goBatch')).to_be_hidden()
            options=page.locator('#batchIssues input')
            options.first.check()
            page.locator('#batchAllow').check()
            options.last.check()
            expect(page.locator('#batchAllow')).not_to_be_checked()
            page.locator('#batchAllow').check()
            page.unroute('**/submit/*')
            pending=[]
            page.route('**/submit/*',lambda route:pending.append(route))
            page.locator('#goBatch').click()
            expect(page.locator('#batchResult')).to_contain_text('Applying · 1 / 2 · Teste')
            page.locator('#finishBatch').click()
            assert pending[0].request.post_data_json['accepted_contract_review']
            pending[0].fulfill(json='Enviada')
            expect(page.locator('#batchResult')).to_contain_text('Stopped with 1 remaining')
            assert len(pending)==1 and not errors
            b.close()
    finally:
        server.should_exit=True
        thread.join(5)


def test_edge_popup_route(monkeypatch):
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,channel='msedge')
        ctx=b.new_context()
        def fake(route):
            if route.request.url==LI:
                route.fulfill(content_type='text/html',body=f'<a href="{MID}" target="_blank">Abrir</a>')
            else:
                route.fulfill(content_type='text/html',body=f'<a href="{GH}">Continuar</a>')
        ctx.route('**/*',fake)
        tab=ctx.new_page()
        nav=other_forms.Navigation(tab)
        nav.watch(tab)
        monkeypatch.setattr(other_forms,'navigation',nav)
        tab.goto(LI)
        with tab.expect_popup(timeout=5000) as opened:
            tab.locator('a').click()
        popup=opened.value
        popup.locator('a').click(timeout=5000)
        popup.wait_for_url(GH,timeout=5000)
        chain=other_forms.route()
        assert chain==[LI,MID,GH],(nav.message,nav.last,nav.urls)
        assert routing.resolve(chain)[0]==('gh','test','1')
        b.close()
