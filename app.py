import streamlit as st
import psycopg
from psycopg.types.json import Jsonb
from pathlib import Path
from random import sample, choice
from datetime import datetime, timezone
from html import escape
from io import BytesIO
import math, wave, struct, uuid
from openpyxl import load_workbook
from bank import read_questions, validate, export_questions

st.set_page_config(page_title='Ordnance Treasure Island',page_icon='🏝️',layout='centered')
ROOT=Path(__file__).parent

def db(sql,args=(),fetch=False):
    with psycopg.connect(st.secrets['database_url']) as c:
        with c.cursor() as cur:
            cur.execute(sql,args)
            return cur.fetchall() if fetch else cur.rowcount

@st.cache_resource
def initialize():
    with psycopg.connect(st.secrets['database_url']) as c:
        c.execute('CREATE TABLE IF NOT EXISTS oti_users(email text PRIMARY KEY)')
        c.execute('CREATE TABLE IF NOT EXISTS oti_questions(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, norm text UNIQUE NOT NULL, data jsonb NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS oti_runs(id uuid PRIMARY KEY, email text NOT NULL, mode text NOT NULL, correct int NOT NULL, wrong int NOT NULL, deaths int NOT NULL, completed boolean NOT NULL, reward text, created timestamptz DEFAULT now())')
        c.execute('CREATE TABLE IF NOT EXISTS oti_meta(key text PRIMARY KEY)')
        if c.execute("INSERT INTO oti_meta VALUES ('seeded') ON CONFLICT DO NOTHING RETURNING key").fetchone():
            for r in read_questions(ROOT/'Ordnance_Treasure_Island.xlsx'):
                c.execute('INSERT INTO oti_questions(norm,data) VALUES (%s,%s) ON CONFLICT DO NOTHING',(r[2].casefold(),Jsonb(r)))
    return True

def add_rows(rows):
    count=0
    with psycopg.connect(st.secrets['database_url']) as c:
        for r in rows:
            count+=c.execute('INSERT INTO oti_questions(norm,data) VALUES (%s,%s) ON CONFLICT DO NOTHING',(r[2].casefold(),Jsonb(r))).rowcount
    return count

try:
    auth_config = st.secrets["auth"]
    required_keys = [
        "redirect_uri",
        "cookie_secret",
        "client_id",
        "client_secret",
        "server_metadata_url"
    ]

    if any(not auth_config.get(key) for key in required_keys):
        st.error("Google authentication configuration is incomplete.")
        st.stop()

except (KeyError, FileNotFoundError):
    st.error("Configure authentication in Streamlit Secrets.")
    st.stop()

if not getattr(st.user, "is_logged_in", False):
    st.title('🏝️ Ordnance Treasure Island'); st.write('Private expedition — authorized players only.')
    if st.button('Sign in securely',type='primary'): st.login()
    st.stop()
email=str(st.user.get('email','')).strip().lower()
if not email or st.user.get('email_verified') is not True:
    st.error('A verified Google email is required.'); st.stop()
admin=email in [str(x).lower() for x in st.secrets.get('admin_emails',[])]
try: initialize()
except Exception:
    st.error('Database unavailable. Check deployment configuration.'); st.stop()
if not admin and not db('SELECT 1 FROM oti_users WHERE email=%s',(email,),True):
    st.error('Access not authorized. Contact the administrator.')
    if st.button('Sign out'): st.logout()
    st.stop()
with st.sidebar:
    st.write(email)
    if st.button('Sign out'):
        st.session_state.clear(); st.logout()
    page=st.radio('Navigation',['Quest','Study mode','Leaderboard','My statistics']+(['Administrator'] if admin else []))
    sound=st.toggle('Sound effects',value=False)

st.markdown('''<style>.island{padding:1.2rem;border-radius:18px;background:linear-gradient(#87d7e0,#e8f6e6 60%,#e9cc85);color:#163b36;text-align:center}.ship{font-size:3rem;animation:float 3s ease-in-out infinite}@keyframes float{50%{transform:translateY(-8px)}}@media(prefers-reduced-motion:reduce){.ship{animation:none}}</style><div class="island"><div class="ship">⛵ 🏝️ 🗺️</div><h2>Ordnance Treasure Island</h2>Explore • Learn • Discover</div>''',unsafe_allow_html=True)

def tone(good):
    if not sound:return
    b=BytesIO()
    with wave.open(b,'wb') as w:
        w.setparams((1,2,16000,0,'NONE','not compressed'))
        w.writeframes(b''.join(struct.pack('<h',int(3500*math.sin(2*math.pi*(660 if good else 220)*i/16000)*(1-i/4800))) for i in range(4800)))
    st.audio(b.getvalue(),format='audio/wav',autoplay=True)

def banks():
    w=load_workbook(ROOT/'Ordnance_Treasure_Island.xlsx',read_only=True,data_only=True)
    try:return [list(dict.fromkeys(str(r[1]) for r in list(w[n].values)[1:] if r[1])) for n in ('Prompt Bank','Failed Bank','Reward Bank')]
    finally:w.close()

def save(g,completed=False):
    db('INSERT INTO oti_runs(id,email,mode,correct,wrong,deaths,completed,reward) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET correct=EXCLUDED.correct,wrong=EXCLUDED.wrong,deaths=EXCLUDED.deaths,completed=EXCLUDED.completed,reward=EXCLUDED.reward',(g['id'],email,g['mode'],g['right'],g['wrong'],g['death'],completed,g.get('reward')))

def certificate(row):
    ident,reward,created=row
    return f'''<!doctype html><html><meta charset="utf-8"><title>Quest certificate</title><body style="font-family:Georgia;text-align:center;padding:60px;border:12px double #b88732"><h1>Certificate of Quest Completion</h1><h2>Ordnance Treasure Island</h2><p>Awarded to</p><h2>{escape(email)}</h2><p>For answering 25 questions correctly.</p><h3>Reward: {escape(reward or '')}</h3><p>{created:%Y-%m-%d} UTC • Quest {ident}</p><p>Unofficial study-game achievement; not a Navy qualification.</p><button onclick="window.print()">Print / Save as PDF</button></body></html>'''

if page in ('Quest','Study mode'):
    mode=page; key='game_'+mode
    if key not in st.session_state: st.session_state[key]={'stage':'welcome'}
    g=st.session_state[key]
    if g['stage']=='welcome':
        st.header('Welcome to the Ordnance Treasure Island')
        if st.button('Y — Continue'):g['stage']='start';st.rerun()
    elif g['stage']=='start':
        st.header('Would you like to start your Ordnance exploration?')
        if st.button('Y — Start exploration'):
            qs=[r[0] for r in db('SELECT data FROM oti_questions',fetch=True)]; p,f,r=banks()
            if len(qs)<27 or len(p)<26:st.error('At least 27 questions and 26 prompts are required.');st.stop()
            g.update(stage='question',id=uuid.uuid4(),mode=mode,qs=sample(qs,len(qs)),prompts=sample(p,len(p)),failed=f,rewards=r,right=0,wrong=0,death=0,index=0)
            st.rerun()
    else:
        total=db('SELECT COALESCE(sum(deaths),0) FROM oti_runs WHERE email=%s',(email,),True)[0][0]
        a,b,c=st.columns(3);a.metric('Correct',g['right']);b.metric('Wrong',g['wrong']);c.metric('Lifetime deaths',total)
        st.progress(min(g['right']/25,1))
        if g['stage']=='question':
            i=g['index']; q=g['qs'][i]
            st.subheader('🪂 You have jumped from a plane and you are falling.' if i==0 else g['prompts'][i-1])
            st.write(q[2]); options={k:v for k,v in zip('ABCD',q[3:7]) if v}
            with st.form('answer_'+str(g['id'])+'_'+str(i)):
                ans=st.radio('Choose your answer',list(options),format_func=lambda k:f'{k}. {options[k]}',index=None)
                submitted=st.form_submit_button('Submit answer',type='primary')
            if submitted:
                if ans is None:st.warning('Choose an answer first.')
                else:
                    good=ans==q[7];g['right']+=int(good);g['wrong']+=int(not good)
                    dead=mode=='Quest' and not good and (i==0 or g['wrong']>=3)
                    g['death']=int(dead);g['good']=good;g['message']=('You were not able to open your parachute in time. Game over.' if i==0 else choice(g['failed'])+' Game over.') if dead else ('You were able to open your parachute.' if i==0 and good else '')
                    g['done']=g['right']>=25;g['reward']=choice(g['rewards']) if g['done'] else None
                    save(g,g['done']);g['stage']='feedback';st.rerun()
        elif g['stage']=='feedback':
            q=g['qs'][g['index']]; good=g['good'];tone(good)
            if good:st.success('Correct answer!')
            else:st.error(f'Incorrect answer. Correct answer: {q[7]}. {q[3+"ABCD".index(q[7])]}');st.write(f'Reference: {q[8]} — {q[9]}');st.write(q[10])
            if g['message']:st.write(g['message'])
            if st.button('Y — Start over' if g['death'] else 'Y — Continue'):
                if g['death']:st.session_state[key]={'stage':'welcome'}
                elif g['done']:g['stage']='complete'
                elif g['index']+1>=min(len(g['qs']),len(g['prompts'])+1):g['stage']='exhausted'
                else:g['index']+=1;g['stage']='question'
                st.rerun()
        elif g['stage']=='complete':
            st.success('Congratulations on completing the quest! Your reward is '+g['reward']);st.balloons()
            if mode=='Quest':
                row=db('SELECT id,reward,created FROM oti_runs WHERE id=%s',(g['id'],),True)[0];st.download_button('Download printable certificate',certificate(row),'certificate.html','text/html')
            if st.button('Y — Start over'):st.session_state[key]={'stage':'welcome'};st.rerun()
        else:
            st.info('All unique questions or prompts have been used. Start a new session to continue studying.')
            if st.button('Y — Start over'):st.session_state[key]={'stage':'welcome'};st.rerun()
elif page=='Leaderboard':
    st.header('🏆 Quest leaderboard')
    rows=db("SELECT email,max(correct),count(*) FILTER (WHERE completed),sum(deaths) FROM oti_runs WHERE mode='Quest' GROUP BY email ORDER BY max(correct) DESC,count(*) FILTER (WHERE completed) DESC,email LIMIT 100",fetch=True)
    st.dataframe([{'Player':r[0].split('@')[0]+'…','High score':r[1],'Completed quests':r[2],'Deaths':r[3]} for r in rows],use_container_width=True,hide_index=True)
elif page=='My statistics':
    st.header('My expedition statistics')
    r=db('SELECT COALESCE(sum(correct),0),COALESCE(sum(wrong),0),COALESCE(sum(deaths),0),COALESCE(max(correct) FILTER (WHERE mode=\'Quest\'),0),count(*) FILTER (WHERE completed AND mode=\'Quest\') FROM oti_runs WHERE email=%s',(email,),True)[0]
    for label,v in zip(['Total correct','Total incorrect','Deaths','Quest high score','Completed quests'],r):st.metric(label,v)
    for row in db("SELECT id,reward,created FROM oti_runs WHERE email=%s AND completed AND mode='Quest' ORDER BY created DESC",(email,),True):st.download_button(f'Certificate — {row[2]:%Y-%m-%d} — {row[1]}',certificate(row),f'{row[0]}.html','text/html',key=str(row[0]))
elif page=='Administrator' and admin:
    st.header('Administrator dashboard')
    tab1,tab2,tab3=st.tabs(['Question repository','Authorized players','Performance'])
    with tab1:
        rows=db('SELECT id,data FROM oti_questions ORDER BY id',fetch=True);st.metric('Stored questions',len(rows))
        st.download_button('Export current question bank',export_questions([r[1] for r in rows]),'Question_Bank.xlsx')
        st.download_button('Download original workbook',(ROOT/'Ordnance_Treasure_Island.xlsx').read_bytes(),'Ordnance_Treasure_Island.xlsx')
        upload=st.file_uploader('Import Excel question bank',type=['xlsx'])
        if upload and st.button('Validate and permanently import'):
            try:
                incoming=read_questions(upload);n=add_rows(incoming);st.success(f'Imported {n}; skipped {len(incoming)-n} duplicates. Refresh to see updated list.')
            except Exception as e:st.error(f'Import failed: {e}')
        lookup={r[0]:r[1] for r in rows}; selected=st.selectbox('Select question to edit', [None]+list(lookup),format_func=lambda x:'Add new question' if x is None else f'{x}: {lookup[x][2][:90]}')
        old=lookup.get(selected,['','MCQ','','','','','','A','','',''])
        with st.form('edit_'+str(selected)):
            labels=['External ID','Type (MCQ or TF)','Question','Answer A','Answer B','Answer C','Answer D','Correct letter','Publication','Chapter / section / page','Explanation']
            vals=[st.text_input(label,value=v) for label,v in zip(labels,old)]
            if st.form_submit_button('Save question'):
                try:
                    r=validate(vals)
                    if selected is None:
                        if not add_rows([r]):raise ValueError('Duplicate question')
                    else:db('UPDATE oti_questions SET norm=%s,data=%s WHERE id=%s',(r[2].casefold(),Jsonb(r),selected))
                    st.rerun()
                except Exception as e:st.error(str(e))
        if selected is not None and st.checkbox('Confirm permanent deletion',key='delete_'+str(selected)) and st.button('Delete selected question'):
            db('DELETE FROM oti_questions WHERE id=%s',(selected,));st.rerun()
    with tab2:
        target=st.text_input('Authorized Google email').strip().lower()
        if st.button('Grant access') and '@' in target:db('INSERT INTO oti_users VALUES (%s) ON CONFLICT DO NOTHING',(target,));st.rerun()
        users=[r[0] for r in db('SELECT email FROM oti_users ORDER BY email',fetch=True)]
        revoke=st.selectbox('Revoke player access',[None]+users)
        if revoke and st.button('Revoke access'):db('DELETE FROM oti_users WHERE email=%s',(revoke,));st.rerun()
        st.write(users)
    with tab3:
        st.dataframe([dict(zip(['Email','Correct','Wrong','Deaths','Completed quests'],r)) for r in db("SELECT email,sum(correct),sum(wrong),sum(deaths),count(*) FILTER (WHERE completed AND mode='Quest') FROM oti_runs GROUP BY email",fetch=True)],hide_index=True)
