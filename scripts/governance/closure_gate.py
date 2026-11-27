#!/usr/bin/env python3
"""EOSES EEL 1.1: requirement closure gate. Python 3.10+, Git, stdlib."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

STATES = ('engineered', 'integrated', 'verified', 'accepted')
SHA = re.compile(r'[0-9a-f]{40}')
DIGEST = re.compile(r'[0-9a-f]{64}')

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def nonempty(x):
    return isinstance(x, str) and bool(x.strip())

def unique(xs):
    return isinstance(xs, list) and bool(xs) and all(map(nonempty, xs)) and len(set(xs)) == len(xs)

def path(x):
    need(nonempty(x) and '\\' not in x and ':' not in x, 'unsafe path')
    p = PurePosixPath(x)
    need(not p.is_absolute() and not {'..', '.git'}.intersection(p.parts) and str(p) == x and x != '.', 'unsafe path')
    return x

def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.PIPE)

def load(raw):
    def pairs(items):
        d = {}
        for k, v in items:
            need(k not in d, 'duplicate JSON key: ' + k)
            d[k] = v
        return d
    return json.loads(raw, object_pairs_hook=pairs)

def current(root, head, name):
    name = path(name)
    p = (root / name).resolve()
    need(p.is_relative_to(root) and p.is_file(), 'missing file: ' + name)
    b = git(root, 'show', head + ':' + name)
    need(p.read_bytes() == b, 'uncommitted or changed file: ' + name)
    return b

def ancestor(root, older, newer):
    need(isinstance(older, str) and SHA.fullmatch(older), 'full SHA required')
    need(subprocess.run(['git','-C',str(root),'merge-base','--is-ancestor',older,newer],capture_output=True).returncode == 0, 'non-ancestor evidence')

def proof(root, head, p, independent=False):
    need(isinstance(p, dict) and nonempty(p.get('author')) and nonempty(p.get('environment')) and nonempty(p.get('outcome')), 'incomplete evidence receipt')
    if independent:
        need(nonempty(p.get('reviewer')) and p['reviewer'] != p['author'] and nonempty(p.get('review_reference')), 'independent review missing')
    ancestor(root, p.get('source_sha'), head)
    raw = current(root, head, p['path'])
    need(bool(raw.strip()) and DIGEST.fullmatch(p.get('sha256','')) and hashlib.sha256(raw).hexdigest() == p['sha256'], 'evidence content mismatch')
    return p

def functional(name):
    p = PurePosixPath(name.lower())
    return not ({'tests','test','docs','evidence','fixtures','coverage','__tests__','governance'} & set(p.parts)) and not (p.suffix in {'.md','.log','.rst'} or '.test.' in p.name or '.spec.' in p.name or p.name.startswith('test_'))

def verify(root, approval, contract_path, ledger_path, phase):
    root = root.resolve()
    head = git(root,'rev-parse','HEAD').decode().strip()
    ancestor(root, approval, head)
    raw = current(root,head,contract_path)
    need(raw == git(root,'show',approval+':'+path(contract_path)), 'approved contract changed')
    contract = load(raw)
    need(contract.get('schema') == 1 and nonempty(contract.get('project')) and nonempty(contract.get('batch_id')) and nonempty(contract.get('approval_reference')), 'approved contract identity missing')
    ancestor(root,contract['baseline_sha'],approval)
    ledger = load(current(root,head,ledger_path))
    need(ledger.get('schema') == 'eel-closure-1.1' and all(ledger.get(k)==contract[k] for k in ('project','batch_id')) and ledger.get('approval_sha')==approval, 'closure ledger identity mismatch')
    objs = contract['objectives']
    ids = [o['id'] for o in objs]
    need(unique(ids) and set(ledger['objectives']) == set(ids), 'objective omission/substitution')
    completed = {s:set() for s in STATES}
    work, blockers, counts, req_counts = [], [], {s:0 for s in STATES}, {s:0 for s in STATES}
    nreq = 0
    readiness = ledger.get('readiness',{})
    need(isinstance(readiness,dict), 'readiness missing')
    for o in objs:
        oid=o['id']; reqs=o['requirements']; deps=o['depends_on']; paths=o['deliverables']; kind=o['kind']
        need(kind in ('engineering','reconciliation','verification') and unique(reqs) and unique(paths) and isinstance(deps,list) and len(set(deps))==len(deps) and all(d in ids[:ids.index(oid)] for d in deps), 'invalid approved requirement or dependency: '+oid)
        need(unique(o['acceptance_ids']), 'missing acceptance criteria: '+oid)
        row=ledger['objectives'][oid]; rr=row['requirements']; need(set(rr)==set(reqs), 'requirement omission/substitution: '+oid)
        nreq+=len(reqs)
        for rid in reqs:
            r=rr[rid]; stage=r.get('stage','not_started'); need(stage in ('not_started','in_engineering',*STATES), 'invalid stage: '+rid)
            rank=STATES.index(stage)+1 if stage in STATES else 0
            receipts=r.get('evidence',{}); need(set(receipts)==set(STATES[:rank]), 'missing or surplus phase evidence: '+rid)
            for state in STATES[:rank]:
                p=proof(root,head,receipts[state],state=='accepted')
                need(p.get('result')=='passed' and p.get('requirement_id')==rid and p.get('objective_id')==oid and p.get('phase')==state, 'phase evidence not bound: '+rid)
                files=p.get('inputs'); need(isinstance(files,dict) and bool(files) and set(files)<=set(paths+o.get('test_inputs',[])), 'undeclared or missing inputs: '+rid)
                for f, h in files.items():
                    b=current(root,head,f); need(hashlib.sha256(b).hexdigest()==h and git(root,'show',p['source_sha']+':'+path(f))==b,'stale input: '+f)
                if state=='engineered':
                    need(bool(set(files)&set(paths)), 'missing functional deliverable: '+rid)
                    if kind=='engineering':
                        need(any(functional(f) and subprocess.run(['git','-C',str(root),'diff','--quiet',contract['baseline_sha'],p['source_sha'],'--',f]).returncode==1 for f in set(files)&set(paths)), 'no functional change from baseline: '+rid)
                if state=='accepted':
                    need(set(p.get('acceptance_ids',[]))==set(o['acceptance_ids']), 'acceptance coverage missing: '+rid)
                    need(set(files)==set(paths+o.get('test_inputs',[])), 'full acceptance input coverage missing: '+rid)
                    need(p.get('qualification')=='native_independent', 'isolated or unqualified acceptance: '+rid)
                req_counts[state]+=1
        for state in STATES:
            if all(STATES.index(rr[r]['stage'])>=STATES.index(state) for r in reqs if rr[r]['stage'] in STATES) and all(rr[r]['stage'] in STATES for r in reqs):
                if all(d in completed[state] for d in deps):
                    completed[state].add(oid); counts[state]+=1
        if all(rr[r]['stage']=='accepted' for r in reqs):
            need(oid in completed['accepted'], 'dependency acceptance missing: '+oid)
        if oid in completed['accepted']: continue
        for rid in reqs:
            r=rr[rid]; stage=r['stage']
            if stage=='accepted': continue
            next_phase=STATES[STATES.index(stage)+1] if stage in STATES else 'engineered'
            b=r.get('blocker')
            if b is not None:
                need(isinstance(b,dict) and all(nonempty(b.get(k)) for k in ('dependency','owner','unblock_action','evidence_reference')), 'non-actionable blocker: '+rid)
                blockers.append({'objective':oid,'requirement':rid,'phase':next_phase,**b}); continue
            if any(d not in completed[next_phase] for d in deps): continue
            cap=readiness.get(next_phase)
            if not isinstance(cap,dict) or cap.get('ready') is not True:
                blockers.append({'objective':oid,'requirement':rid,'phase':next_phase,'dependency':'execution environment','owner':'execution operator','unblock_action':'establish and document required runtime and access','evidence_reference':'readiness:'+next_phase}); continue
            proof(root,head,cap['evidence'])
            need(cap['evidence'].get('result')=='passed' and cap['evidence'].get('phase')==next_phase,'readiness proof mismatch')
            work.append({'objective':oid,'requirement':rid,'phase':next_phase})
    # Reconcile the previous committed ledger, never silently erase a completed
    # requirement or a blocker. Regression requires an explicit reason.
    history=git(root,'log','--format=%H',approval+'..'+head,'--',path(ledger_path)).decode().splitlines()
    if len(history)>1:
        old=load(git(root,'show',history[1]+':'+path(ledger_path)))
        for oid in ids:
            for rid,r in ledger['objectives'][oid]['requirements'].items():
                prev=old['objectives'][oid]['requirements'][rid]
                order=('not_started','in_engineering',*STATES)
                if order.index(r['stage'])<order.index(prev['stage']):
                    need(nonempty(r.get('regression_reason')), 'unexplained stage regression: '+rid)
                if prev.get('blocker') and not r.get('blocker'):
                    need(nonempty(r.get('blocker_resolution')), 'unexplained blocker removal: '+rid)
    allowed=counts['accepted']==len(ids)
    receipt={'batch_id':contract['batch_id'],'head':head,'objectives_total':len(ids),'requirements_total':nreq,'objective_counts':counts,'requirement_counts':req_counts,'executable':work,'blockers':blockers,'closure_allowed':allowed,'decision':'CLOSED' if allowed else 'EXECUTE_READY' if work else 'BLOCKED_ESCALATE'}
    if phase=='close': need(allowed,'macro incomplete: '+json.dumps(receipt,separators=(',',':')))
    if phase=='start': need(allowed or bool(work),'no executable approved work: '+json.dumps(receipt,separators=(',',':')))
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('phase',choices=['start','status','close']); p.add_argument('--root',default='.'); p.add_argument('--approval-sha',required=True); p.add_argument('--contract',required=True); p.add_argument('--ledger',required=True); a=p.parse_args()
    try:
        print(json.dumps(verify(Path(a.root),a.approval_sha,a.contract,a.ledger,a.phase),indent=2)); return 0
    except Exception as e:
        print(json.dumps({'decision':'DENIED','reason':str(e),'closure_allowed':False})); return 1

if __name__=='__main__': sys.exit(main())
