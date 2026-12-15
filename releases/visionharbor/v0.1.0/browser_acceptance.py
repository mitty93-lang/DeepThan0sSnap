"""Exact packaged desktop and phone-width chat with real local inference and explicit failure tests."""
import json,os,subprocess,sys,time,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parent
base='http://127.0.0.1:18095'
runtime=[os.environ['VH_RUNTIME'],os.environ['VH_MODEL'],os.environ['VH_PROJECTOR']]
command=[sys.executable,str(D/'visionharbor.py'),'--runtime',runtime[0],'--model',runtime[1],'--projector',runtime[2],'serve','--port','18095']
with subprocess.Popen(command,stdout=subprocess.DEVNULL) as proc:
    try:
        for _ in range(160):
            if proc.poll() is not None:raise RuntimeError('vision server stopped')
            try:
                with urllib.request.urlopen(base,timeout=.4):break
            except OSError:time.sleep(.25)
        else:raise RuntimeError('local UI startup timeout')
        rows=[];blocked=[]
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ['VH_BROWSER'],args=['--no-sandbox','--disable-background-networking'])
            plan=json.loads((D/'cases/plan.json').read_text())
            for width,height in ((1220,850),(390,844)):
                ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=width==390)
                def allow(route):
                    if route.request.url.startswith(base+'/'):route.continue_()
                    else:blocked.append(route.request.url);route.abort()
                ctx.route('**/*',allow)
                for r in ({'session':'missing','revision':0,'mode':'follow','question':'test'},):
                    bad=ctx.request.post(base+'/chat/turn',data=r)
                    assert bad.status==410
                cross=ctx.request.post(base+'/chat/start',headers={'Origin':'https://example.invalid'},data={})
                assert cross.status==403
                page=ctx.new_page();page.goto(base)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                current={}
                def turn(color,question,new=False):
                    case=next(c for c in plan if c['id']=='01-'+color)
                    if new: page.locator('#image').set_input_files(D/'cases'/case['file'])
                    page.locator('#question').fill(question)
                    with page.expect_response(lambda r:r.url.endswith('/chat/turn')) as resp:page.locator('#send').click()
                    response=resp.value
                    assert response.status==200,(response.status,response.text())
                    result=response.json(); payload=response.request.post_data_json
                    assert ('image' in payload)==new and payload['mode']==('replace' if new else 'follow')
                    current.update(session=payload['session'],revision=result['revision'])
                    page.locator('#status').filter(has_text='Answer ready').wait_for(timeout=10000)
                    assert result['finish']=='stop' and result['image_sha256']==case['sha256']
                    assert page.locator('#history li').last.locator('p').inner_text()==result['answer']
                    assert color in result['answer'].lower(),result
                    assert result['context_turns']==(0 if new else 1)
                    rows.append(dict(width=width,mode=payload['mode'],expected=color,**result))
                turn('red','What color is the large shape? Answer with one word.',True)
                turn('red','And what color is it? Reply using one word.')
                time.sleep(.15)
                stale=ctx.request.post(base+'/chat/reset',data=dict(session=current['session'],revision=0))
                assert stale.status==409 and stale.json()['error']=='stale_revision'
                turn('blue','What color is the large shape? Answer with one word.',True)
                assert page.locator('#history li').count()==1
                turn('blue','And what color is it? Reply using one word.')
                with page.expect_response(lambda r:r.url.endswith('/chat/reset')) as reset:page.locator('#reset').click()
                assert reset.value.status==200
                rev=reset.value.json()['revision']
                page.locator('#status').filter(has_text='Conversation reset').wait_for()
                assert page.locator('#history li').count()==0
                blank=ctx.request.post(base+'/chat/turn',data=dict(session=current['session'],revision=rev,mode='follow',question='What color is it?'))
                assert blank.status==422 and blank.json()['error']=='no_active_image'
                turn('red','What color is the large shape? Answer with one word.',True)
                invalid=ctx.request.post(base+'/chat/turn',data=dict(**current,mode='replace',question='Try invalid replacement',image='YQ==',sha256='0'*64))
                assert invalid.status==422
                def share_revision(_):
                    data=json.dumps(dict(**current,mode='follow',question='And what color is it? Reply using one word.')).encode()
                    req=urllib.request.Request(base+'/chat/turn',data=data,headers={'Content-Type':'application/json'},method='POST')
                    try:
                        with urllib.request.urlopen(req,timeout=30) as reply:return reply.status,json.load(reply)
                    except urllib.error.HTTPError as exc:return exc.code,json.load(exc)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    outcomes=sorted(pool.map(share_revision,range(2)),key=lambda row:row[0])
                assert [status for status,_ in outcomes]==[200,409]
                assert outcomes[0][1]['image_sha256']==next(c['sha256'] for c in plan if c['id']=='01-red')
                assert outcomes[1][1]['error']=='stale_revision'
                rows.append(dict(width=width,mode='concurrent_follow',expected='red',**outcomes[0][1]))
                ctx.close()
            browser.close()
        assert not blocked
        print(json.dumps(dict(browser_rows=rows,external_browser_requests=blocked,negative_status=[403,410,409,422],concurrent_outcomes=[200,409]),indent=2))
    finally:
        proc.terminate()
        try:proc.wait(8)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
