from psyflow import StimUnit, next_trial_id, set_trial_context
from .utils import numeric_outcome

def run_trial(win,kb,settings,condition,stim_bank,trigger_runtime,block_id=None,block_idx=None):
    trial_id=next_trial_id()
    item_id,arm=condition.split(':');item=settings.items[item_id]
    anchor=item['high'] if arm=='high_anchor' else item['low'] if arm=='low_anchor' else None
    row=dict(trial_id=trial_id,block_id=block_id,block_idx=block_idx,condition=condition,item_id=item_id,
             subject_id=int(settings.subject_id),schedule_seed=settings.block_seed[0],run_mode=settings.run_mode,
             assigned_arm=arm,anchor_value=anchor,low_anchor=item['low'],high_anchor=item['high'],truth=item['truth'],unit=item['unit'],
             assignment_list=int(settings.subject_id)%3,material_version=settings.material_version,
             synthetic_fixture=bool(getattr(settings,'synthetic_fixture',False)),comparison_response=None,comparison_rt=None)
    fixation=StimUnit('fixation',win,kb,runtime=trigger_runtime).add_stim(stim_bank.get('fixation'))
    set_trial_context(fixation,trial_id=trial_id,phase='fixation',deadline_s=settings.fixation_duration,valid_keys=[],block_id=block_id,condition_id=condition,stim_id='fixation')
    fixation.show(duration=settings.fixation_duration,onset_trigger=settings.triggers['fixation_onset']).to_dict(row)
    if anchor is not None:
        comparison=StimUnit('comparison',win,kb,runtime=trigger_runtime).add_stim(stim_bank.get_and_format('question',question=item['question'])).add_stim(stim_bank.get_and_format('comparison',anchor=anchor,unit=item['unit'])).add_stim(stim_bank.get('comparison_options'))
        set_trial_context(comparison,trial_id=trial_id,phase='comparison',deadline_s=settings.comparison_duration,valid_keys=settings.comparison_keys,block_id=block_id,condition_id=condition,stim_id='question+comparison+comparison_options')
        comparison.capture_response(keys=settings.comparison_keys,duration=settings.comparison_duration,terminate_on_response=True,onset_trigger=settings.triggers['comparison_onset'],response_trigger={settings.comparison_keys[0]:settings.triggers['comparison_lower'],settings.comparison_keys[1]:settings.triggers['comparison_higher']},timeout_trigger=settings.triggers['comparison_timeout']).to_dict(row)
    editor=stim_bank.rebuild('editor',update_cache=True,text=getattr(settings,'synthetic_text_by_item',{}).get(item_id,''),editable=True)
    editor.hasFocus=True
    estimate=StimUnit('estimate',win,kb,runtime=trigger_runtime).add_stim(stim_bank.get_and_format('question',question=item['question'])).add_stim(stim_bank.get_and_format('estimate_label',unit=item['unit'])).add_stim(editor).add_stim(stim_bank.get('entry_hint'))
    set_trial_context(estimate,trial_id=trial_id,phase='estimate',deadline_s=settings.estimate_duration,valid_keys=[settings.submit_key],block_id=block_id,condition_id=condition,stim_id='question+estimate_label+editor+entry_hint',task_factors={'item_id':item_id,'assigned_arm':arm})
    estimate.capture_response(keys=[settings.submit_key],duration=settings.estimate_duration,terminate_on_response=True,onset_trigger=settings.triggers['estimate_onset'],response_trigger={settings.submit_key:settings.triggers['estimate_submit']},timeout_trigger=settings.triggers['estimate_timeout'])
    editor.editable=False;editor.hasFocus=False
    raw=str(editor.getText() or '')
    estimate.set_state(response_text=raw);estimate.to_dict(row)
    row.update(numeric_outcome(raw,estimate.get_state('response')==settings.submit_key,estimate.get_state('rt'),item))
    row['comparison_missing']=anchor is not None and row['comparison_response'] is None
    row['primary_eligible']=row['estimate_valid'] and not row['comparison_missing']
    for phase in ['confidence','knowledge']:
        keys=getattr(settings,phase+'_keys');duration=getattr(settings,phase+'_duration')
        rating=StimUnit(phase,win,kb,runtime=trigger_runtime).add_stim(stim_bank.get(phase))
        set_trial_context(rating,trial_id=trial_id,phase=phase,deadline_s=duration,valid_keys=keys,block_id=block_id,condition_id=condition,stim_id=phase)
        rating.capture_response(keys=keys,duration=duration,terminate_on_response=True,onset_trigger=settings.triggers[phase+'_onset'],response_trigger={k:settings.triggers[phase+'_response'] for k in keys},timeout_trigger=settings.triggers[phase+'_timeout']).to_dict(row)
        response=rating.get_state('response');row[phase+'_rating']=int(response) if response in keys else None
    saved=StimUnit('saved',win,kb,runtime=trigger_runtime).add_stim(stim_bank.get('saved'))
    set_trial_context(saved,trial_id=trial_id,phase='saved',deadline_s=settings.saved_duration,valid_keys=[],block_id=block_id,condition_id=condition,stim_id='saved')
    saved.show(duration=settings.saved_duration,onset_trigger=settings.triggers['saved_onset']).to_dict(row)
    return row
