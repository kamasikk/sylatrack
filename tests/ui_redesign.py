"""Browser test: purely synthetic Firebase account, all external traffic intercepted."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import contextlib, functools, json, os, sys, tempfile, datetime
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
snapshot={'name':'Тестовий учень','username':'test_user','email':'demo@example.invalid','data':{'profile':{'name':'Тестовий учень','weight':70,'goal':'Набір сили'},'workouts':[{'id':'demo-1','name':'День ніг','duration':55,'completedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'exercises':[{'name':'Присідання зі штангою','muscles':['quads','glutes'],'sets':[{'weight':50,'reps':8},{'weight':55,'reps':8}]}]}],'exercises':[],'favorites':[],'coachUsage':{'date':'','count':0},'coachHistory':[]}}
jsapp="export const initializeApp=()=>({});"
jsauth="""const user={uid:'mock-user',displayName:'Тестовий учень',email:'demo@example.invalid',emailVerified:true,getIdToken:async()=> 'synthetic-token'};
const auth={currentUser:globalThis.FM_SIGNED_OUT?null:user};let callback;
export const getAuth=()=>auth;export const onAuthStateChanged=(a,cb)=>{callback=cb;queueMicrotask(()=>cb(a.currentUser))};export const signOut=async()=>{auth.currentUser=null;callback?.(null)};export const signInWithEmailAndPassword=async()=>({user});export const createUserWithEmailAndPassword=async()=>({user});export const updateProfile=async()=>{};export const sendEmailVerification=async()=>{};"""
jsdb="""globalThis.FM_RECORD="""+json.dumps(snapshot,ensure_ascii=False)+""";globalThis.FM_WRITES=0;
export const getFirestore=()=>({});export const doc=(...args)=>args;
export const getDoc=async()=>({exists:()=>true,data:()=>structuredClone(globalThis.FM_RECORD)});
export const setDoc=async(ref,v)=>{globalThis.FM_RECORD={...globalThis.FM_RECORD,...structuredClone(v)};globalThis.FM_WRITES++};
export const updateDoc=async(ref,v)=>{globalThis.FM_RECORD={...globalThis.FM_RECORD,...v};globalThis.FM_WRITES++};"""
def install(ctx):
 def route(r):
  x=r.request.url
  if x.startswith(base):
   if x.endswith('/api/coach'):return r.fulfill(status=200,content_type='application/json',body=json.dumps({'available':True,'answer':'Синтетична тестова відповідь.'}))
   return r.continue_()
  if x.endswith('/firebase-app.js'):v=jsapp
  elif x.endswith('/firebase-auth.js'):v=jsauth
  elif x.endswith('/firebase-firestore.js'):v=jsdb
  else:return r.abort()
  return r.fulfill(status=200,content_type='application/javascript',headers={'Access-Control-Allow-Origin':'*'},body=v)
 ctx.route('**/*',route)
def no_overflow(p):
 assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),p.evaluate('({w:innerWidth,sw:document.documentElement.scrollWidth})')
def visit(p,view):
 button=p.locator('#nav [data-view="'+view+'"]:visible')
 if button.count():button.click()
 else:
  p.locator('#nav [data-view="more"]').click();p.locator('main [data-view="'+view+'"]').click()
 p.wait_for_function("document.body.dataset.view==="+json.dumps(view));no_overflow(p)
def screenshot(p,name):
 out=Path(os.getenv('FITMIND_SHOTS',str(root.parent/'fitmind-qa')))
 out.mkdir(exist_ok=True);p.screenshot(path=str(out/name),full_page=False)
def test(browser,engine,width,height):
 ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=width<760,is_mobile=width<760)
 install(ctx);p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(base);p.wait_for_selector('.today-hero');assert p.locator('link[rel=apple-touch-icon]').count()==1;assert p.locator('link[rel=icon][type="image/svg+xml"]').count()==1;no_overflow(p);assert p.locator('.today-cta').is_visible();screenshot(p,f'{engine}-{width}-home.png')
 if width<760:
  old_bottom=p.locator('.sidebar').bounding_box()['y']+p.locator('.sidebar').bounding_box()['height']
  # Simulate the hosting provider's fixed frame; no real provider or user data.
  p.evaluate('''()=>{const f=document.createElement('iframe');f.id='nl-badge-frame';f.title='Powered by Netlify';f.style.cssText='position:fixed;right:0;bottom:0;width:197px;height:64px;border:0;z-index:2147483647';f.srcdoc='<button>Powered by Netlify</button>';document.body.appendChild(f)}''')
  p.wait_for_function("document.querySelector('.sidebar').getBoundingClientRect().bottom <= document.querySelector('#nl-badge-frame').getBoundingClientRect().top - 4")
  for target in ['home','workouts','recovery','exercises','more']:
   nav=p.locator('#nav [data-view="'+target+'"]'); assert nav.is_visible(); nav.click();p.wait_for_function("document.body.dataset.view==="+json.dumps(target))
  no_overflow(p); screenshot(p,f'{engine}-{width}-with-badge.png')
  p.evaluate("document.querySelector('#nl-badge-frame').style.display='none'")
  p.wait_for_function("(previous)=>Math.abs(document.querySelector('.sidebar').getBoundingClientRect().bottom-previous)<2",arg=old_bottom)
  p.evaluate("document.querySelector('#nl-badge-frame').remove()")
  visit(p,'home')

 # Access all features in both mobile+desktop navigation; exercises search favorites and programs.
 visit(p,'workouts');p.locator('[data-workout="demo-1"]').click();p.wait_for_function("document.body.dataset.view==='detail'");assert p.locator('#edit-workout').is_visible();assert p.locator('.detail-delete').is_visible()
 p.locator('#edit-workout').click();assert p.locator('dialog').is_visible();p.locator('dialog [data-close]').click()
 visit(p,'recovery');assert p.locator('.body-map').is_visible();screenshot(p,f'{engine}-{width}-recovery.png')
 visit(p,'exercises');n=p.locator('#exercise-results article').count();assert n>10;p.locator('#exercise-search').fill('жим');assert 0<p.locator('#exercise-results article').count()<n
 fav=p.locator('#exercise-results [data-favorite]').first;name=fav.get_attribute('data-favorite');fav.click()
 p.wait_for_function("(name)=>FM_RECORD.data.favorites.includes(name)",arg=name);p.locator('[data-exercise-category="favorites"]').click();assert p.locator('#exercise-results [data-favorite]').count()==1
 p.locator('[data-library-tab="templates"]').click();assert p.locator('[data-template]').count()>0;screenshot(p,f'{engine}-{width}-programs.png')
 if width<760:
  visit(p,'more');assert p.locator('.more-card .quick-link').count()==3
  assert 'undefined' not in p.locator('.more-card').inner_text()
  screenshot(p,f'{engine}-{width}-more.png')
 visit(p,'progress');assert p.locator('h1').inner_text()=='Прогрес'
 visit(p,'calendar');assert p.locator('.cal-day').count()==42 and p.locator('.cal-day.trained').count()==1;screenshot(p,f'{engine}-{width}-calendar.png')
 visit(p,'coach');p.locator('.prompt-details summary').click();assert p.locator('.prompt-details [data-prompt]').count()==7
 p.locator('#coach-input').fill('Тестове запитання');p.locator('#coach-form button').click();p.wait_for_selector('.ai-msg:has-text("Синтетична тестова відповідь")');assert p.locator('.coach-quota').inner_text().find('2')>=0
 visit(p,'home');p.locator('.today-cta').click();p.wait_for_selector('#workout-form');assert p.locator('#workout-form [name="name"]').is_hidden()
 cat=p.locator('#workout-form [data-category]').first;cat.select_option(index=1);p.locator('#workout-form [name="exercise"]').first.select_option(index=1)
 p.locator('#workout-form [name="weight"]').first.fill('25');p.locator('#workout-form [name="reps"]').first.fill('10');p.locator('#add-exercise').click();assert p.locator('.exercise-editor').count()==2
 p.locator('.remove-exercise').last.click();p.locator('#workout-form button[type="submit"], #workout-form button.primary').last.click()
 p.wait_for_function("FM_RECORD.data.workouts.length===2");p.wait_for_function("document.body.dataset.view==='workouts'");assert p.locator('.workout-open').count()==2;assert p.locator('.workout-row [data-delete]').count()==0
 p.locator('#profile-btn').click();assert p.locator('#profile-form').is_visible();p.locator('#profile-form [name="weight"]').fill('71');p.locator('#profile-form button.primary').click();p.wait_for_function('FM_RECORD.data.profile.weight===71');p.wait_for_selector('dialog',state='hidden')
 p.locator('#profile-btn').click();p.locator('#logout').click();p.wait_for_selector('#login-form',state='visible');assert p.locator('.auth-logo img.brand-avatar').is_visible();p.wait_for_function("document.querySelector('.auth-logo img.brand-avatar').complete && document.querySelector('.auth-logo img.brand-avatar').naturalWidth>0");assert not p.locator('#nav').is_visible();screenshot(p,f'{engine}-{width}-login.png')
 p.locator('[data-auth="register"]').click();assert p.locator('#register-form').is_visible();no_overflow(p)
 assert not errors,errors
 print('PASS',engine,width,'nav/home/recovery/search/favorite/program/calendar/coach/create/edit-modal/profile/logout/register',flush=True)
 ctx.close()
with sync_playwright() as pw:
 for engine in os.getenv('FITMIND_ENGINES','webkit,chromium').split(','):
  b=pw.webkit.launch(headless=True) if engine=='webkit' else pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
  for w,h in [(320,568),(390,844),(1366,900)]:test(b,engine,w,h)
  b.close()
server.shutdown()
