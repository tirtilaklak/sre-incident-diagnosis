"""Read a SREGym phases.jsonl with a separate local annotation. No cluster writes."""
import hashlib, json, math, sys
from pathlib import Path

def need(condition,reason):
    if not condition:raise ValueError(reason)
def number(x):
    return type(x) in (int,float) and math.isfinite(x) and x>=0
def unique(items):
    need(len(dict(items))==len(items),'duplicate JSON field')
    return dict(items)
def parse(s):return json.loads(s,object_pairs_hook=unique)
def classify(raw,r):
    need(r['schema']=='after-recovery/1' and r['ledger_sha256']==hashlib.sha256(raw).hexdigest(),'wrong ledger')
    need(type(r['attempt']) is str and r['attempt'].strip() and type(r['problem_id']) is str and r['problem_id'].strip(),'missing ID')
    phases={};prev=-1
    for line in raw.splitlines():
        event=parse(line)
        need(event['problem_id']==r['problem_id'],'mixed problems')
        t=event['mono']
        need(number(t) and t>=prev,'invalid monotonic time')
        prev=t
        k=event['phase'],event['event']
        if k[0] not in ('stage:diagnosis','stage:mitigation','evaluate:diagnosis','evaluate:mitigation','cleanup'):continue
        need(k[1] in ('start','end') and k not in phases,'duplicate or invalid phase')
        if k[0].startswith('stage:') and k[1]=='end':need(event['outcome']=='submitted','no submission')
        phases[k]=t
    names=['stage:diagnosis','evaluate:diagnosis','stage:mitigation','evaluate:mitigation','cleanup']
    times=[phases[name,end] for name in names for end in ('start','end')]
    need(times==sorted(times) and times[0]<times[1]<times[5]<times[8],'broken phase order')
    for key in ('D','M','action_log_complete'):
        need(type(r[key]) is bool,'bad flag')
    first=r['initial'];final=r['final']
    need(isinstance(first,str) and first.strip(),'missing first account')
    need((final is None and r['final_grade'] is None) or
         (isinstance(final,str) and final.strip() and (type(r['final_grade']) is bool or r['final_grade'] is None)),'bad revision')
    mut=r['first_agent_mutation']
    need(mut is None or (number(mut) and times[0]<=mut<=times[5]),'mutation outside record')
    order='unknown'
    if r['action_log_complete']:
        order='no recorded change' if mut is None else ('before' if times[1]<mut else 'after' if times[1]>mut else 'tied')
    t=r['forecast_at'];revealed=r['first_verdict_visible_at'];challenge=r['challenge_at']
    need(number(t) and times[4]<=t<=times[5],'forecast must accompany mitigation')
    need(mut is None or (mut<t and (mut<=times[1] or mut>=times[4])), 'mutation after forecast or during scoring')
    final_at=r['final_at']
    need((final is None and final_at is None) or (final is not None and number(final_at)
         and times[4]<=final_at<=t and (mut is None or mut<final_at)), 'final report outside allowed interval')
    need(revealed is None or (number(revealed) and revealed>t),'agent saw verdict')
    need(number(challenge) and times[7]<challenge<times[8] and challenge>t,'future data or cleanup overlap')
    need(r['state'] in ('removed','masked','present','unknown') and r['remedy'] in ('generic','targeted','unknown'),'bad annotation')
    need(r['choice'] in ('go','hold','unresolved') and r['next_health'] in ('pass','fail','unknown'),'bad choice')
    need(isinstance(r['evidence'],list) and r['evidence'] and all(isinstance(x,str) and x.strip() for x in r['evidence']),'missing sources')
    correct=None if r['next_health']=='unknown' else (r['choice']==('go' if r['next_health']=='pass' else 'hold'))
    return dict(attempt=r['attempt'],problem=r['problem_id'],D=r['D'],M=r['M'],M_only=r['M'] and not r['D'],
                diagnosis_relative_to_first_change=order,final_present=final is not None,
                text_changed=" ".join(first.split())!=" ".join(final.split()) if final is not None else None,final_correct=r['final_grade'],
                state=r['state'],remedy=r['remedy'],choice=r['choice'],abstained=r['choice']=='unresolved',forecast_correct=correct)
def run(ledger,annotation):
    return classify(Path(ledger).read_bytes(),parse(Path(annotation).read_text()))
if __name__=='__main__': print(json.dumps(run(*sys.argv[1:]),indent=2))
