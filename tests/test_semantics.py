import sys,json,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.utils import assigned_conditions,numeric_outcome,validate_subject_id
from psyflow import load_config,TaskSettings,BlockUnit
import src.run_trial as trial_module
from main import configure_assignment, run

CFG=yaml.safe_load((ROOT/'config/config.yaml').read_text(encoding='utf8'))
class Tests(unittest.TestCase):
 def test_zero_missing_invalid_and_timeout(self):
  item=CFG['task']['items']['earth_ocean']
  self.assertEqual(numeric_outcome('0',True,.2,item)['estimate_value'],0)
  self.assertTrue(numeric_outcome('0',True,.2,item)['estimate_valid'])
  self.assertEqual(numeric_outcome(0,True,.2,item)['estimate_value'],0)
  for raw,status in [('', 'blank'),('1,000','invalid_format'),('1e2','invalid_format'),('-1','invalid_format'),('101','out_of_range')]:
   out=numeric_outcome(raw,True,.2,item);self.assertEqual(out['estimate_status'],status);self.assertIsNone(out['estimate_value'])
  out=numeric_outcome('71',False,None,item);self.assertEqual(out['estimate_draft_value'],71);self.assertFalse(out['estimate_valid']);self.assertEqual(out['estimate_status'],'timeout')
 def test_assignment(self):
  items=CFG['task']['item_ids'];arms=CFG['task']['conditions']
  for sid in range(101,1000):
   labels=assigned_conditions(items,arms,sid)
   self.assertEqual(len({x.split(':')[0] for x in labels}),9)
   for arm in arms:self.assertEqual(sum(x.endswith(':'+arm) for x in labels),3)
  for i in range(9):self.assertEqual({assigned_conditions(items,arms,sid)[i].split(':')[1] for sid in [141,142,143]},set(arms))
  for x in [None,True,100,1000,'1e2','101.0',101.1,' 101','001']:
   with self.assertRaises(ValueError):validate_subject_id(x)
 def test_facts_and_no_default(self):
  for item in CFG['task']['items'].values():self.assertLess(item['low'],item['truth']);self.assertLess(item['truth'],item['high'])
  self.assertEqual(CFG['stimuli']['editor']['text'],'')
  self.assertNotIn('synthetic_text_by_item',CFG['task'])
 def test_reject_synthetic_human_sessions_before_registration(self):
  for profile in ('config_qa.yaml','config_sampler_sim.yaml','config_scripted_sim.yaml'):
   with self.assertRaisesRegex(ValueError,'blank editor'):
    run(SimpleNamespace(mode='human',config_path=ROOT/'config'/profile))
 def test_reject_unbalanced_plans(self):
  cfg=load_config(str(ROOT/'config/config.yaml'))
  for change in ({'total_trials':6},{'conditions':['high_anchor','baseline','baseline']},
                 {'item_ids':[]},{'condition_weights':[1,2,3]},{'total_blocks':3}):
   settings=TaskSettings.from_dict(cfg['task_config'])
   settings.subject_id=140
   for k,v in change.items():setattr(settings,k,v)
   with self.assertRaises(ValueError):configure_assignment(settings)
 def test_actual_trial_branches_and_prefixed_states(self):
  cfg=load_config(str(ROOT/'config/config.yaml'));settings=TaskSettings.from_dict(cfg['task_config']);settings.add_subinfo({'subject_id':140});settings.triggers=cfg['trigger_config']
  settings.run_mode='qa'
  configure_assignment(settings)
  class Editor:
   def getText(self):return self.text
  class Bank:
   def get(self,*a):return object()
   def get_and_format(self,*a,**k):return object()
   def rebuild(self,*a,**k):e=Editor();e.text=raw;return e
  class Unit:
   def __init__(self,label,*a,**k):self.label=label;self.state={};phases.append(label)
   def add_stim(self,*a):return self
   def show(self,**k):return self
   def capture_response(self,**k):
    response=responses.get(self.label,k['keys'][0]);self.set_state(response=response,rt=.25 if response else None);return self
   def get_state(self,k):return self.state.get(self.label+'_'+k)
   def set_state(self,**kw):self.state.update({self.label+'_'+k:v for k,v in kw.items()});return self
   def to_dict(self,row):row.update(self.state);return self
  for arm,raw,responses,eligible,status in [('baseline','0',{},True,'valid'),('high_anchor','100',{'comparison':None},False,'valid'),('low_anchor','88',{'estimate':None},False,'timeout'),('high_anchor','bad',{},False,'invalid_format')]:
   phases=[]
   with patch.object(trial_module,'StimUnit',Unit),patch.object(trial_module,'set_trial_context'),patch.object(trial_module,'next_trial_id',return_value=77):
    row=trial_module.run_trial(None,None,settings,'mercury_year:'+arm,Bank(),None,'test',0)
   self.assertEqual(row['primary_eligible'],eligible);self.assertEqual(row['estimate_status'],status)
   self.assertEqual((row['subject_id'],row['schedule_seed']),(140,140171))
   self.assertEqual(row['run_mode'],'qa')
   self.assertEqual('comparison' in phases,arm!='baseline');self.assertEqual(phases[-3:],['confidence','knowledge','saved'])
   if arm=='baseline':self.assertEqual(row['estimate_value'],0);self.assertIsNone(row['anchor_value'])
 def test_native_schedule_replays_archived_orders(self):
  cfg=load_config(str(ROOT/'config/config.yaml'))
  cases=json.loads((ROOT/'references/validation/python_schedule.json').read_text(encoding='utf8'))
  self.assertEqual([case['subject_id'] for case in cases],[101,102,103,140,999])
  for case in cases:
   s=TaskSettings.from_dict(cfg['task_config'])
   s.subject_id=case['subject_id']
   configure_assignment(s)
   b=BlockUnit('anchoring',0,s).generate_conditions(condition_labels=s.assigned_conditions)
   self.assertEqual(b.seed,140031+s.subject_id)
   self.assertEqual(s.assigned_conditions,case['labels'])
   self.assertEqual(list(b.conditions),case['order'])

if __name__=='__main__':unittest.main()
