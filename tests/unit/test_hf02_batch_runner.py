from xtrust.application.batch_runner import BatchRunner

def test_sequential_results_and_blocked():
    calls=[]
    def execute(t,a,p):
        calls.append(a)
        return {'status':'COMPLETED','result':{'job':a}}
    runner=BatchRunner(execute,lambda j:{'status':'COMPLETED','result':{'state':'COMPLETED','result':{'method':j}}})
    runner.start('tab',[{'action':'a','status':'READY','parameters':{}},{'action':'b','status':'BLOCKED'},{'action':'c','status':'READY','parameters':{}}])
    for _ in range(5): result=runner.tick()
    assert calls==['a','c']
    assert not result['running']
    assert [r['status'] for r in result['rows']]==['COMPLETED','BLOCKED','COMPLETED']
    assert result['rows'][2]['result']=={'method':'c'}

def test_rejected_submission():
    runner=BatchRunner(lambda *a:{'status':'BLOCKED'},lambda j:None)
    runner.start('tab',[{'action':'a','status':'READY','parameters':{}}])
    assert runner.tick()['rows'][0]['status']=='FAILED'
