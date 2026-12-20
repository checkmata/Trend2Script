"""One foreground consumer per demo. Start a run from the CLI or UI."""
import time
from brief import example, validate


_last = 0


def timestamp():
    global _last
    _last = max(time.time_ns(), _last + 1)
    return _last


def samples(stage):
    high=stage=='jump'
    return [
        dict(id='demo-MA-tea',region='MA',title='Moroccan mint tea by ear',
             rank=5 if high else 35,views=20000 if high else 10000,
             likes=1500 if high else 450,comments=100 if high else 50),
        dict(id='demo-MA-art',region='MA',title='Sketching Rabat at sunset',
             rank=12,views=15000,likes=640,comments=35)]


def log(c,scope,message):
    stamp=timestamp()
    c.put(f'log/{scope}-{stamp}',dict(time=stamp,message=message))


def store_brief(c, key, mode, data=None):
    if mode not in ['MOCK','CODEX_MANUAL'] or not c.get('alert/'+key):
        raise ValueError('Expected an existing trend and supported mode')
    if mode=='CODEX_MANUAL':
        validate(data,key)
    pk='brief/'+key+'/'+mode
    if c.get(pk):
        return False
    if mode=='MOCK':
        data=example(c.get('alert/'+key))
    path=key.split('-')[0]+'/'+pk+'.json'
    c.save(path,data)
    if not c.put(pk,dict(mode=mode,id=key,path=path),once=True):
        return False
    log(c,key,f'{mode} brief → S3 {path} + DynamoDB index')
    return True


def analyze(c,event):
    snap=c.load(event['path'])
    count=0
    for row in snap['items']:
        key=row['id']
        pk='video/'+key
        old=c.get(pk)
        if old and old['ts']>=snap['ts']:
            continue
        result=c.score(row,old)
        history=(old['history'] if old else [])+[
            dict(ts=snap['ts'],rank=row['rank'],views=row['views'],score=result['score'])]
        record=dict(**row,**result,ts=snap['ts'],history=history[-50:])
        c.put(pk,record)
        log(c,key,f"Lambda → DynamoDB · {key} #{row['rank']} · {result['score']}/100")
        if result['detected'] and c.put('alert/'+key,record,once=True):
            c.publish(dict(id=key,mode=snap['mode']))
            count+=1
            log(c,key,'SNS published trend → SQS alerts')
    return count


def run(c,stage,mode='MOCK'):
    if stage not in ['initial','jump','live','repeat'] or mode not in ['MOCK','CODEX_MANUAL']:
        raise ValueError('Unknown stage or mode')
    scope='live' if stage=='live' else 'demo'
    source=c.source()
    ts=timestamp()
    path=f'{scope}/snapshots/{ts}.json'
    if stage=='repeat':
        saved=c.get('alert/demo-MA-tea')
        if not saved:
            raise ValueError('Simulate a jump before replaying')
        path=f"demo/snapshots/{saved['ts']}.json"
    else:
        if stage=='live':
            if source=='MOCK':
                raise ValueError('Configure a YouTube key in local SSM first')
            from lambdas.collector.handler import fetch_region
            try:
                items=fetch_region('MA',source)
            except Exception:
                raise RuntimeError('YouTube request failed. Check key and connectivity.') from None
            for r in items:
                r['id']='live-MA-'+r['video_id']
        else:
            old=c.get('video/demo-MA-tea')
            if stage=='jump' and not old:
                raise ValueError('Collect initial data first')
            if stage=='initial' and old:
                raise ValueError('Reset demo before collecting another baseline')
            items=samples(stage)
        c.save(path,dict(items=items,ts=ts,mode=mode))
    c.emit(dict(path=path))
    log(c,scope,f'{stage} · S3 {path} → EventBridge → SQS jobs')
    alerts=c.consume('jobs',lambda e:analyze(c,e))
    def plan(msg):
        if msg['mode']=='MOCK':
            return int(store_brief(c,msg['id'],'MOCK'))
        log(c,msg['id'],'CODEX_MANUAL · awaiting import')
        return 0
    briefs=sum(c.consume('alerts',plan) for _ in range(alerts))
    log(c,scope,f'{stage} completed · {alerts} new alerts · {briefs} new briefs')
    return dict(alerts=alerts,briefs=briefs)


def demonstrate(c):
    key='demo-MA-tea'
    for stage,rank,score,expected in [('initial',35,10,0),('jump',5,96,1),('repeat',5,96,0)]:
        result=run(c,stage)
        row=c.get('video/'+key)
        print(stage,'rank',row['rank'],'score',row['score'],result)
        if result!=dict(alerts=expected,briefs=expected) or (row['rank'],row['score'])!=(rank,score):
            raise RuntimeError('Unexpected demo result')
    if len(row['history'])!=2:
        raise RuntimeError('Replay changed the timeline')
    return validate(c.load(c.get('brief/'+key+'/MOCK')['path']),key)


if __name__=='__main__':
    import sys
    import json
    from pathlib import Path
    from cloud import Cloud
    action=sys.argv[1]
    if action=='rehearse':
        from test_project import Local
        print('REHEARSAL ONLY - memory test double, no Floci or AWS calls')
        c=Local()
    else:
        c=Cloud()
    if action=='setup':
        c.setup()
        print(c.resources())
    elif action=='reset':
        c.reset()
        print('Demo records removed')
    elif action in ['demo','rehearse']:
        if action=='demo':
            print(c.resources())
        from brief import markdown
        brief=demonstrate(c)
        out=Path('exchange') if action=='demo' else Path('exchange/rehearsal')
        out.mkdir(exist_ok=True,parents=True)
        (out/'brief.md').write_text(markdown(brief),encoding='utf8')
        (out/'brief.json').write_text(json.dumps(brief,indent=2),encoding='utf8')
        print('Verified brief and exported to',out)
    elif action=='key':
        import getpass
        c.ssm.put_parameter(Name='/t2s/youtube',Type='SecureString',Overwrite=True,
                            Value=getpass.getpass('YouTube key or MOCK: '))
    else:
        print(run(c,action))
