import hashlib, json, subprocess, tempfile, unittest
from pathlib import Path
from closure_gate import verify

class ClosureTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.git('init','-q'); self.git('config','user.name','Fixture'); self.git('config','user.email','fixture@example.invalid')
        self.put('app.py','original\n'); self.commit(); baseline=self.head()
        self.contract={'schema':1,'project':'Fixture','batch_id':'B1','approval_reference':'owner fixture','baseline_sha':baseline,'objectives':[{'id':'O1','kind':'engineering','requirements':['R1','R2'],'depends_on':[],'deliverables':['app.py'],'acceptance_ids':['A1'],'test_inputs':[]}]}
        self.put('contract.json',self.contract); self.commit(); self.pin=self.head()
        self.put('app.py','implemented\n'); self.put('receipt.txt','fixture evidence\n'); self.commit(); self.src=self.head()
        self.row={'schema':'eel-closure-1.1','project':'Fixture','batch_id':'B1','approval_sha':self.pin,'objectives':{'O1':{'requirements':{r:{'stage':'not_started','evidence':{}} for r in ('R1','R2')}}},'readiness':{}}
        for s in ('engineered','integrated','verified','accepted'):
            self.row['readiness'][s]={'ready':True,'evidence':self.proof(s,'R1')}
    def tearDown(self): self.tmp.cleanup()
    def git(self,*a): return subprocess.check_output(['git','-C',str(self.root),*a],stderr=subprocess.PIPE).decode().strip()
    def commit(self): self.git('add','.'); self.git('commit','-qm','fixture')
    def head(self): return self.git('rev-parse','HEAD')
    def put(self,p,x): (self.root/p).write_text(x if isinstance(x,str) else json.dumps(x))
    def hash(self,p): return hashlib.sha256((self.root/p).read_bytes()).hexdigest()
    def proof(self,s,r): return {'author':'maker','reviewer':'checker','review_reference':'independent-fixture','environment':'fixture','outcome':'fixture','source_sha':self.src,'path':'receipt.txt','sha256':self.hash('receipt.txt'),'result':'passed','objective_id':'O1','requirement_id':r,'phase':s,'inputs':{'app.py':self.hash('app.py')},'acceptance_ids':['A1'],'qualification':'native_independent'}
    def stage(self,r,s):
        states=('engineered','integrated','verified','accepted'); self.row['objectives']['O1']['requirements'][r]={'stage':s,'evidence':{x:self.proof(x,r) for x in states[:states.index(s)+1]}}
    def run_gate(self,phase='status'):
        self.put('ledger.json',self.row); self.commit(); return verify(self.root,self.pin,'contract.json','ledger.json',phase)
    def test_start_reports_work(self): self.assertEqual(len(self.run_gate('start')['executable']),2)
    def test_partial_not_closed(self): self.stage('R1','accepted'); self.assertFalse(self.run_gate()['closure_allowed'])
    def test_close_denies_partial(self):
        self.stage('R1','engineered')
        with self.assertRaisesRegex(ValueError,'macro incomplete'): self.run_gate('close')
    def test_full_closure(self):
        self.stage('R1','accepted'); self.stage('R2','accepted'); self.assertTrue(self.run_gate('close')['closure_allowed'])
    def test_missing_requirement(self):
        del self.row['objectives']['O1']['requirements']['R2']
        with self.assertRaisesRegex(ValueError,'omission'): self.run_gate()
    def test_self_review(self):
        self.stage('R1','accepted'); self.row['objectives']['O1']['requirements']['R1']['evidence']['accepted']['reviewer']='maker'
        with self.assertRaisesRegex(ValueError,'independent'): self.run_gate()
    def test_synthetic_acceptance_denied(self):
        self.stage('R1','accepted'); self.row['objectives']['O1']['requirements']['R1']['evidence']['accepted']['qualification']='isolated'
        with self.assertRaisesRegex(ValueError,'unqualified'): self.run_gate()
    def test_stale_source(self):
        self.stage('R1','engineered'); self.put('app.py','changed\n')
        with self.assertRaisesRegex(ValueError,'stale input'): self.run_gate()
    def test_unready(self):
        self.row['readiness']={}
        with self.assertRaisesRegex(ValueError,'no executable'): self.run_gate('start')
    def test_actionable_blocker_keeps_other_work(self):
        self.row['objectives']['O1']['requirements']['R1']['blocker']={'dependency':'runtime','owner':'operator','unblock_action':'install runtime','evidence_reference':'probe'}
        x=self.run_gate(); self.assertEqual(len(x['executable']),1); self.assertEqual(len(x['blockers']),1)
    def test_scope_change_denied(self):
        self.contract['approval_reference']='changed'; self.put('contract.json',self.contract)
        with self.assertRaisesRegex(ValueError,'contract changed'): self.run_gate()
    def test_no_phase_skipping(self):
        self.stage('R1','accepted'); del self.row['objectives']['O1']['requirements']['R1']['evidence']['verified']
        with self.assertRaisesRegex(ValueError,'phase evidence'): self.run_gate()

if __name__=='__main__': unittest.main()
