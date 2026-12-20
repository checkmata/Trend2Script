import json
from datetime import datetime
from pathlib import Path
import streamlit as st
from cloud import Cloud
from pipeline import run, store_brief
from brief import markdown

st.set_page_config(page_title='Trend2Script',page_icon='📈',layout='wide')
st.markdown("""<style>
[data-testid="stMetric"]{border:1px solid #85949a55;padding:14px 20px;border-radius:14px}
[data-testid="stSidebar"] button {width:100%}
h1 {letter-spacing:-1.8px}
</style>""",unsafe_allow_html=True)
st.caption('TREND2SCRIPT    /    MOROCCO     •     LOCAL FLOCI')
st.title('Reel planning studio')
st.caption('Demo videos are simulated. MOCK briefs are offline templates. CODEX_MANUAL briefs are imported by a human.')
c=Cloud()
try:
    with st.sidebar:
        st.header('Collection')
        mode=st.radio('Brief mode',['MOCK','CODEX_MANUAL'])
        for label,stage in [('1   Collect mock baseline','initial'),('2   Simulate 35 → 5','jump'),
                            ('3   Replay snapshot','repeat'),('Collect live YouTube MA','live')]:
            if st.button(label,type='primary' if stage=='jump' else 'secondary'):
                with st.spinner('Processing local events…'):
                    r=run(c,stage,mode)
                st.success(f"{r['alerts']} new alerts · {r['briefs']} new briefs")
        st.button('Refresh data')
        st.divider()
        confirm=st.checkbox('Delete demo snapshots and briefs')
        if st.button('Reset demo',disabled=not confirm):
            c.reset()
            st.success('Demo cleared')
    rows=dict(c.rows())
except Exception as e:
    st.error(str(e))
    st.info('Check Floci using start.ps1. Refresh after correcting the problem.')
    st.stop()

def group(prefix):
    return [v for k,v in rows.items() if k.startswith(prefix+'/')]

videos=sorted(group('video'),key=lambda v:-v['score'])
alerts=sorted(group('alert'),key=lambda v:-v['ts'])
briefs=group('brief')
for col,label,n in zip(st.columns(4),['Tracked videos','Unique trends','Creative briefs','Highest current score'],
                       [len(videos),len(alerts),len(briefs),str(videos[0]['score'])+'/100' if videos else '—']):
    col.metric(label,n)
overview,studio,manual,ops=st.tabs(['Trends','Brief library','Codex exchange','AWS activity'])
with overview:
    if not videos:
        st.info('Collect a baseline, then simulate the Moroccan rank jump using the sidebar.')
    else:
        st.dataframe([{'Source':v['id'].split('-')[0],'Title':v['title'],'Rank':v['rank'],
                      'Places gained':v['jump'],'Views':v['views'],'Growth %':v['growth_pct'],
                      'Engagement %':v['engagement_pct'],'Score':v['score'],
                      'Alert saved':'Yes' if 'alert/'+v['id'] in rows else '—'} for v in videos],hide_index=True,use_container_width=True)
        v=st.selectbox('Inspect a video',videos,format_func=lambda x:x['title']+' · '+x['id'])
        a,b=st.columns([2,1])
        with a:
            st.subheader('Rank by collection')
            st.line_chart({'Rank':[h['rank'] for h in v['history']]})
            st.caption('Lower rank is better. '+ ' → '.join('#'+str(h['rank']) for h in v['history']))
        with b:
            st.subheader('Score breakdown')
            for k,cap in zip(['rank','growth','engagement'],[45,35,20]):
                n=v['parts'][k]
                st.progress(n/cap,text=f'{k.title()}   {n} / {cap}')
            st.caption('Alert threshold 65 points, top 20 and a previous observation.')
    if alerts:
        st.subheader('Detected trends')
        for d in alerts:
            st.write(f"{d['id']} · {d['title']} · #{d['rank']} · {d['score']}/100")
with studio:
    if not briefs:
        st.info('No briefs yet. Use MOCK for automatic generation or import a Codex result.')
    else:
        entry=st.selectbox('Saved in Floci S3',briefs,format_func=lambda x:x['id']+' · '+x['mode'])
        b=c.load(entry['path'])
        md=markdown(b)
        a,z=st.columns(2)
        a.download_button('Download JSON',json.dumps(b,indent=2),'brief.json','application/json')
        z.download_button('Download Markdown',md,'brief.md','text/markdown')
        st.markdown(md)
with manual:
    st.download_button('Download reusable prompt',Path('CODEX_PROMPT.md').read_text(encoding='utf8'),'CODEX_PROMPT.md')
    if alerts:
        trend=st.selectbox('Export a trend',alerts,format_func=lambda x:x['id'])
        st.download_button('Export trend JSON',json.dumps(trend,indent=2),'trend.json','application/json')
        f=st.file_uploader('Upload one completed Codex brief',type='json')
        if st.button('Validate and import',disabled=f is None):
            try:
                if f.size>200000:
                    raise ValueError('Maximum 200 KB')
                if store_brief(c,trend['id'],'CODEX_MANUAL',json.loads(f.getvalue())):
                    st.success('Saved. Refresh data to view in Brief library.')
                else:
                    st.warning('Already imported')
            except (ValueError,TypeError) as exc:
                st.error(str(exc))
    else:
        st.info('Detect a trend before exporting.')
with ops:
    st.subheader('Local resources')
    st.json(c.resources())
    st.subheader('Processing timeline')
    for e in sorted(group('log'),key=lambda x:-x['time'])[:100]:
        st.text(datetime.fromtimestamp(e['time']/1e9).strftime('%H:%M:%S')+'   '+e['message'])
