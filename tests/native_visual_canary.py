import sys,time,json,threading
from pathlib import Path
import pyautogui
from psychopy import prefs
from psychopy.hardware import keyboard
automation_keyboard=keyboard.Keyboard(backend='event')
from psyflow import load_config,TaskSettings,StimBank,StimUnit,initialize_exp,initialize_triggers
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.run_trial import run_trial
from main import configure_assignment
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'references/validation';OUT.mkdir(exist_ok=True)
cfg=load_config(str(ROOT/'config/config.yaml'));s=TaskSettings.from_dict(cfg['task_config']);s.add_subinfo({'subject_id':140});s.triggers=cfg['trigger_config'];s.synthetic_fixture=True
s.run_mode='qa'
configure_assignment(s)
win,kb=initialize_exp(s);bank=StimBank(win,cfg['stim_config']).preload_all();bank.get('editor').editable=False
runtime=initialize_triggers(mock=True)
# Activate only this canary's PsychoPy window; no other app interaction.
win.winHandle.activate()
import ctypes
from ctypes import wintypes
rect=wintypes.RECT();ctypes.windll.user32.GetClientRect(win.winHandle._hwnd,ctypes.byref(rect))
point=wintypes.POINT(0,0);ctypes.windll.user32.ClientToScreen(win.winHandle._hwnd,ctypes.byref(point))
capture_rect=[point.x,point.y,rect.right,rect.bottom]

def screenshot_after(name,delay=.7,key=None,text=None):
 def act():
  time.sleep(delay);pyautogui.screenshot(region=tuple(capture_rect)).save(OUT/name)
  if text is not None:
   pyautogui.write(text,interval=.06);time.sleep(.15);pyautogui.screenshot(region=tuple(capture_rect)).save(OUT/name.replace('.png','_typed.png'))
  if key:pyautogui.press(key)
 t=threading.Thread(target=act);t.start();return t
screenshot_after('native_instruction.png')
StimUnit('inspection',win,kb,runtime=runtime).add_stim(bank.get('instruction')).show(duration=2)
original=StimUnit.capture_response
threads=[];entry='0';count=0

def capture(self,*a,**kw):
 global count
 phase=self.label if hasattr(self,'label') else self.unit_label
 # Identifying only public phase labels; response travels through real OS keyboard.
 key={'comparison':'f','estimate':'enter','confidence':'3','knowledge':'2'}.get(phase)
 if key:
  threads.append(screenshot_after(f'native_{count}_{phase}.png',.8,key,entry if phase=='estimate' else None))
 return original(self,*a,**kw)
StimUnit.capture_response=capture
rows=[]
for count,(arm,entry) in enumerate([('baseline','0'),('high_anchor','260.5'),('low_anchor','88')]):
 rows.append(run_trial(win,kb,s,'mercury_year:'+arm,bank,runtime,'native_canary',0))
for t in threads:t.join()
(OUT/'native_os_canary.json').write_text(json.dumps(dict(rows=rows,method='Test-only repeated-item canary, not research session. PsychoPy event keyboard backend (default PTB does not recognize injected automation keys). Real OS pyautogui ASCII keyboard events in actual run_trial with original capture_response; no responder/no prefill',passed=all(r['estimate_valid'] for r in rows) and [r['estimate_value'] for r in rows]==[0,260.5,88]),ensure_ascii=False,indent=2,default=str),encoding='utf8')
win.close();runtime.close()
assert all(r['estimate_valid'] for r in rows),rows
