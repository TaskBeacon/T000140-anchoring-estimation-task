"""Task-specific assignment and numeric outcome logic; no runtime ownership."""
import re

def validate_subject_id(value):
    if isinstance(value,bool) or not re.fullmatch(r'[1-9][0-9]{2}',str(value)) or not 101<=int(value)<=999:
        raise ValueError('subject_id must be a three-digit integer from101 through999')
    return int(value)

def assigned_conditions(item_ids,arms,subject_id):
    sid=validate_subject_id(subject_id)
    if (not item_ids or len(item_ids)%3 or len(set(item_ids))!=len(item_ids)
            or len(arms)!=3 or set(arms)!={'high_anchor','low_anchor','baseline'}):
        raise ValueError('Need unique items in multiples of three and all three anchoring arms')
    return [f'{item}:{arms[(i+sid%3)%3]}' for i,item in enumerate(item_ids)]

def numeric_outcome(text,submitted,rt_s,item):
    raw='' if text is None else str(text)
    clean=raw.strip()
    syntax=bool(re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',clean))
    value=float(clean) if syntax else None
    in_range=syntax and 0<=value<=item['max_value']
    valid=bool(submitted and in_range)
    status='timeout' if not submitted else ('blank' if not clean else ('invalid_format' if not syntax else ('out_of_range' if not in_range else 'valid')))
    return dict(estimate_text=raw,estimate_submitted=bool(submitted),estimate_valid=valid,estimate_status=status,
                estimate_value=value if valid else None,estimate_draft_value=value if in_range else None,
                estimate_submit_rt_s=float(rt_s) if submitted and rt_s is not None else None,
                relative_error=(value-item['truth'])/item['truth'] if valid else None,
                anchor_scaled_estimate=(value-item['low'])/(item['high']-item['low']) if valid else None)
