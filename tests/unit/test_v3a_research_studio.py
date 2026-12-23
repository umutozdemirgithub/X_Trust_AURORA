"""Native worker/project integration for every current train research route."""
import copy
import csv
import json
import time
from pathlib import Path

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

from xtrust.application.project_workbench import ProjectWorkbench
from xtrust.application.projected_worker import validate_result
from xtrust.domain.artifacts import digest
from xtrust.domain.research_capsule import CONTRACTS
from xtrust.domain.research_planner import METHODS,_hash
from xtrust.domain.research_studio import catalog, descriptor, prepare_request, prospective
from xtrust.infrastructure.projects import Projects
from tests.unit.test_v3a_integrated_qualification import CASES

LEGACY={
    'descriptive_profile':({'values':'x'},{}),
    'bootstrap_mean':({'values':'x'},{'replicates':200}),
    'permutation_mean':({'outcome':'x','group':'binary'},{'replicates':200}),
    'regression_influence':({'rows':['x','z'],'target':'y'},{}),
    'ridge_regression':({'rows':['x','z'],'target':'y'},{}),
    'weibull_lifetime':({'values':'duration'},{}),
    'exploratory_factor_analysis':({'rows':['x','z','w','duration']},{'factors':2}),
    'cluster_profile':({'rows':['x','z']},{}),
    'principal_components':({'rows':['x','z']},{}),
    'factorability':({'rows':['x','z','w']},{}),
    'random_effects_meta':({'effects':'x','standard_errors':'se'},{}),
    'generalized_linear_model':({'rows':['x','z'],'target':'truth'},{}),
    'quantile_regression':({'rows':['x','z'],'target':'y'},{}),
    'instrumental_variables':({'rows':['x'],'target':'y','instruments':['w']},{}),
    'rank_omnibus':({'outcome':'x','group':'group'},{}),
    'beta_binomial_posterior':({'binary':'binary'},{}),
    'fixed_effect_meta':({'effects':'x','standard_errors':'se'},{}),
    'variance_inflation':({'rows':['x','z','w']},{}),
    'one_way_anova':({'outcome':'x','group':'group'},{}),
    'fixed_effects_panel':({'rows':['x','z'],'target':'y','groups':'group'},{}),
    'nominal_krippendorff':({'ratings':['binary','truth']},{}),
    'bland_altman':({'values':['x','z']},{}),
    'cronbach_alpha':({'values':['x','z','w']},{}),
    'association':({'x':'x','y':'z'},{}),
    'normality_screen':({'values':'x'},{}),
    'categorical_association':({'first':'group','second':'binary'},{}),
    'paired_binary_test':({'first':'binary','second':'truth'},{}),
    'linear_regression':({'rows':['x','z'],'target':'y'},{}),
    'two_sample_inference':({'outcome':'x','group':'binary'},{}),
    'rank_comparison':({'outcome':'x','group':'binary'},{}),
    'variance_diagnostics':({'outcome':'x','group':'group'},{}),
    'paired_inference':({'first':'x','second':'z'},{}),
    'individuals_moving_range':({'values':'x'},{}),
    'process_capability':({'values':'x'},{'lower':-5,'upper':5}),
    'haar_decomposition':({'values':'x'},{'levels':2,'time_axis_unit':'s'}),
    'combined_sum_uncertainty':({'estimates':'x','standard_uncertainties':'se'},{}),
    'cohen_kappa':({'first':'truth','second':'binary'},{}),
    'binary_item_analysis':({'values':['truth','binary']},{}),
    'spectral_profile':({'values':'x'},{'sampling_hz':1,'time_axis_unit':'s'}),
    'coherence_profile':({'first':'x','second':'z'},{'sampling_hz':1,'segment_length':16,'time_axis_unit':'s'}),
    'time_frequency_profile':({'values':'x'},{'sampling_hz':1,'segment_length':16,'time_axis_unit':'s'}),
    'paired_snr':({'reference':'x','observed':'z'},{}),
    'kaplan_meier':({'durations':'duration','events':'binary'},{}),
    'logrank_two_sample':({'durations':'duration','events':'binary','groups':'truth'},{}),
}
ROUTES={**LEGACY,**CASES}

@pytest.fixture(scope='module')
def project(tmp_path_factory):
    root=tmp_path_factory.mktemp('research_project')
    projects=Projects(root/'project.db')
    p=projects.create('Research worker qualification')
    wb=ProjectWorkbench(trusted_local=True)
    rng=np.random.default_rng(45)
    data=root/'data.csv'
    with data.open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f)
        writer.writerow(['time','x','z','y','binary','truth','group','p','se','duration','w','secret','mixed_group','mixed_y'])
        for i in range(120):
            x,z=rng.normal(size=2);y=2*x+z+x*z+rng.normal()
            writer.writerow([i,x,z,y,i%2,(i//2)%2,str(i%3),.2+.1*(i%6),.1+.01*i,1.+i/10,x+.3*rng.normal(),'secret-'+str(i),str(i%6),2*x+z+3*(i%6)+rng.normal(scale=.5)])
    def pem():
        return rsa.generate_private_key(public_exponent=65537,key_size=3072).public_key().public_bytes(
            serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    args=(projects,p['project'],p['revision'])
    vault=wb.execute(*args,'Local & File Upload','import_sealed_csv',json.dumps(dict(
        path=str(data),sha256=digest(data.read_bytes()),method='temporal',
        roles=['time','feature','feature','target','feature','target','feature','feature','feature','feature','feature','id','feature','target'],
        kinds=['integer','float','float','float','integer','integer','category','float','float','float','float','text','category','float'],
        validation_public_pem=pem(),test_public_pem=pem())))['vault']
    yield wb,args,vault
    wb.close()

def test_catalog_exact():
    assert set(ROUTES)==set(CONTRACTS)
    assert {r['method'] for r in catalog()}==set(METHODS)
    for r in catalog():
        assert len({p['name'] for p in r['parameters']})==len(r['parameters'])
    assert {'first','second'}.isdisjoint({p['name'] for p in descriptor('two_sample_inference')['parameters']})
    assert {'successes','trials'}.isdisjoint({p['name'] for p in descriptor('beta_binomial_posterior')['parameters']})

@pytest.mark.parametrize('method',sorted(ROUTES))
def test_project_worker_route(method,project):
    wb,args,vault=project
    bindings,params=ROUTES[method]
    options=dict(method=method,bindings=bindings,parameters=params)
    job=wb.research_submit(*args,vault,options)['job']
    wb._core._queue().wait(job,60)
    result=wb.research_status(*args,job)
    assert result['state']=='COMPLETED',str(result)
    payload=result['output']['receipt']['payload']
    assert payload['method']==method and payload['sample_size']==72
    assert payload['scope']=='TRAIN_CAPSULE_INTERNAL'
    assert not payload['authorization'] and not payload['os_isolation_verified']
    assert result['sha256']==_hash(result['output'])
    assert wb.research_read(*args,result['artifact'])['sha256']==result['sha256']
    assert result['artifact'] in wb.research_history(*args,vault)
    assert wb.research_status(*args,job)['artifact']==result['artifact']
    assert 'secret-' not in json.dumps(result)

def test_research_security(project):
    wb,args,vault=project
    opt=dict(method='distribution_profile',bindings={'values':'x'},parameters={})
    raw,info=wb._core._sealed_capsule(vault)
    sha=info['capsule_sha256']
    assert b'secret-' not in raw
    with pytest.raises(PermissionError):
        ProjectWorkbench().research_submit(*args,vault,opt)
    for invalid in [
        dict(opt,bindings={'values':'secret'}),
        dict(opt,bindings={'values':'time'}),
        dict(opt,parameters={'values':[1,2,3]}),
        dict(opt,parameters={'mode':'confirmatory'}),
        dict(opt,method='adjust_pvalues'),
        dict(opt,method='__cv_internal__'),
    ]:
        with pytest.raises(ValueError): wb.research_submit(*args,vault,invalid)
    with pytest.raises(PermissionError):
        wb.execute(*args,'Ingestion & Validation Queue','queue_sealed',json.dumps(dict(vault=vault,method='__research_internal__',options=opt)))
    job=wb.research_submit(*args,vault,opt)['job']
    with pytest.raises(PermissionError):
        wb.execute(*args,'Compute & Memory Profiling','queue_status',json.dumps({'job':job}))
    wb._core._queue().wait(job,60)
    result=wb.research_status(*args,job)
    receipt=result['output']['receipt']
    validate_result(receipt,raw,sha,'__research_internal__',[],opt)
    for key,value in [('method','shapiro_normality'),('authorization',True),('sample_size',120),('bindings',{'values':'truth'}),('dataset_hash','0'*64)]:
        bad=copy.deepcopy(receipt);bad['payload'][key]=value;bad['sha256']=_hash(bad['payload'])
        with pytest.raises(ValueError): validate_result(bad,raw,sha,'__research_internal__',[],opt)
    other=args[0].create('Other project')
    foreign=(args[0],other['project'],other['revision'])
    with pytest.raises(PermissionError): wb.research_read(*foreign,result['artifact'])
    with pytest.raises(PermissionError): wb.research_submit(*foreign,vault,opt)
    # Persisted receipt remains recoverable across session/core recreation.
    assert wb.research_read(*args,result['artifact'])['sha256']==result['sha256']

@pytest.mark.parametrize('method,params',[
    ('independent_t_power',{'n_per_group':30,'effect':.5}),
    ('independent_t_sample_size',{'effect':.5}),
    ('proportion_precision_sample_size',{'margin':.05}),
])
def test_design_routes(method,params):
    r=prospective(method,params)
    assert r['payload']['scope']=='PROSPECTIVE_DESIGN'
    assert r['sha256']==_hash(r['payload'])

def test_uncertainty_resource_and_scale():
    from xtrust.domain.research_quality import combined_sum_uncertainty
    result=combined_sum_uncertainty(np.ones(100000),np.full(100000,1e150))
    assert result['standard_uncertainty']/1e150==pytest.approx(np.sqrt(100000))
    with pytest.raises(ValueError):
        combined_sum_uncertainty(np.ones(1025),np.ones(1025),correlation=[[1.]])

def test_verified_family_in_project(project):
    wb,args,vault=project
    artifacts=[]
    for method,bindings in [('association',{'x':'x','y':'z'}),('kendall_tau_b',{'first':'x','second':'z'})]:
        job=wb.research_submit(*args,vault,dict(method=method,bindings=bindings,parameters={}))['job']
        wb._core._queue().wait(job,60)
        artifacts.append(wb.research_status(*args,job)['artifact'])
    result=wb.research_adjust(*args,vault,artifacts,'holm',.05)
    assert result['payload']['scope']=='DERIVED_EXPLORATORY_RESULTS'
    assert result['payload']['result']['family_size']==2
    assert wb.research_read(*args,result['artifact'])['sha256']==result['sha256']
    with pytest.raises(ValueError):wb.research_adjust(*args,vault,[artifacts[0]]*2,'holm',.05)
