"""Collect a new normal baseline from a fixed, uncovered physical sensor."""
import argparse,csv,json,math,statistics,time
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import urlopen
FEATURES={'temperature':.5,'humidity':1.,'lightRaw':12.}
def fit(rows,node):
    if len(rows)!=50:raise ValueError('Need 30 train + 20 validation observations')
    means={k:statistics.mean(r[k] for r in rows[:30]) for k in FEATURES}
    scales={k:max(floor,statistics.stdev(r[k] for r in rows[:30])) for k,floor in FEATURES.items()}
    scores=sorted(max(abs((r[k]-means[k])/scales[k]) for k in FEATURES) for r in rows[30:])
    return {'mean':means,'scale':scales,'threshold':max(3.,scores[18]),'node':node,
            'splitCounts':{'train':30,'validation':20,'test':0},'evaluation':None,
            'calibration':{'thresholdPolicy':'max(3, normal validation 95th percentile)',
                           'condition':'user-confirmed fixed uncovered sensor; stable room lighting',
                           'firstSample':rows[0]['time'],'lastSample':rows[-1]['time']}}
def observation(state,now,node):
    if not state.get('live') or state.get('dhtValid') is not True or state.get('sampled') is not True:
        raise ValueError('Board offline/sensor invalid; old model unchanged')
    if not 0<=(now-datetime.fromisoformat(state['lastSeen'])).total_seconds()<=12:
        raise ValueError('Stale gateway observation; old model unchanged')
    values={k:float(state[k]) for k in FEATURES}
    if not all(math.isfinite(v) for v in values.values()):raise ValueError('Nonfinite sample')
    if not 5<values['lightRaw']<4090:
        raise ValueError('LDR ADC near 0/4095; use suitable normal lighting before calibration; old model unchanged')
    if not -20<=values['temperature']<=60 or not 0<=values['humidity']<=100:raise ValueError('Measurement out of range')
    return {'time':state['lastSeen'],'node':node,'boot':state['bootId'],'seq':state['sampleSeq'],**values}
def main():
    p=argparse.ArgumentParser(description=__doc__);root=Path(__file__).resolve().parents[1]
    p.add_argument('--gateway-url',default='http://127.0.0.1:8080');p.add_argument('--node',default='room')
    p.add_argument('--output',type=Path,default=root/'ai/model.json')
    p.add_argument('--evidence-dir',type=Path,default=root/'docs/evidence/ai-calibration');a=p.parse_args()
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');a.evidence_dir.mkdir(parents=True,exist_ok=True)
    capture=a.evidence_dir/f'{stamp}-normal.csv';rows=[];seen=set();boot=None;started=last_new=time.monotonic()
    print('Keep LDR fixed and uncovered; keep normal room lighting. Collecting 30 train + 20 validation.',flush=True)
    with capture.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['time','node','boot','seq',*FEATURES,'split','label']);w.writeheader()
        while len(rows)<50:
            if time.monotonic()-started>420 or time.monotonic()-last_new>20:raise RuntimeError('Fresh observations stopped; old model unchanged')
            with urlopen(a.gateway_url.rstrip('/')+'/api/state',timeout=4) as r:s=json.load(r)[a.node]
            row=observation(s,datetime.now(timezone.utc),a.node);key=(row['boot'],row['seq'])
            if key not in seen:
                if boot is not None and boot!=row['boot']:raise RuntimeError('Board rebooted; retry; old model unchanged')
                boot=row['boot'];seen.add(key);rows.append(row);last_new=time.monotonic()
                w.writerow({**row,'split':'train' if len(rows)<=30 else 'validation','label':'normal'});f.flush()
                if len(rows)==1 or len(rows)%5==0:print(f"{len(rows)}/50 T={row['temperature']} RH={row['humidity']} ADC={row['lightRaw']}",flush=True)
            if len(rows)<50:time.sleep(1)
    model=fit(rows,a.node);model['modelId']='normal-baseline-'+stamp;model['calibration']['sourceCsv']=capture.name
    target=a.output;target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():(a.evidence_dir/f'{stamp}-previous-model.json').write_bytes(target.read_bytes())
    payload=json.dumps(model,indent=2)+'\n';(a.evidence_dir/f'{stamp}-model.json').write_text(payload)
    temp=target.with_suffix('.json.tmp');temp.write_text(payload);temp.replace(target)
    print('SAVED',target,'threshold=',round(model['threshold'],3),flush=True)
    print('No test accuracy claimed. Restart gateway, then run a separate live cover/uncover test.',flush=True)
if __name__=='__main__':main()
