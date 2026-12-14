from pathlib import Path
import numpy as np
import pandas as pd
from arviz_stats.base import array_stats as az
from scipy.stats import invwishart
from statsmodels.tsa.stattools import adfuller

root=Path(__file__).resolve().parents[1]
tables=root/'results/tables'
fig=root/'results/figures'
for path in [tables,fig,root/'data/processed']:
    path.mkdir(exist_ok=True,parents=True)
raw=pd.read_csv(root/'data/raw/fred.csv',index_col=0,parse_dates=True)
assert raw.index.equals(pd.date_range('1983-12','2007-12',freq='MS')) and (raw>0).all().all()
series=raw.copy()
series.iloc[:,:2]=100*np.log(raw.iloc[:,:2]).diff()
series=series.iloc[1:]
series.to_csv(root/'data/processed/monthly.csv')
pd.Series({x:adfuller(series[x],result_object=False)[1] for x in series}).to_csv(tables/'adf.csv')
Y=series.values
scale=Y.std(0)
Z=(Y-Y.mean(0))/scale
def fit(p):
    # Rows are observations. The first coefficient row is the intercept.
    X=np.column_stack([np.ones(len(Z)-p)]+[Z[p-j:len(Z)-j] for j in range(1,p+1)])
    y=Z[p:]
    k=X.shape[1]
    M=np.zeros((k,3))
    M[3,2]=.95
    V0inv=np.diag([.01]+[float(j/.25)**2 for j in range(1,p+1) for _ in range(3)])
    K=X.T@X+V0inv
    L=np.linalg.cholesky(np.linalg.inv(K))
    B=np.linalg.solve(K,X.T@y+V0inv@M)
    S=2*np.eye(3)+(y-X@B).T@(y-X@B)+(B-M).T@V0inv@(B-M)
    n=12000
    def chain(i):
        rng=np.random.default_rng(202611+i)
        # Bartlett draws with identity scale. Transform each by its conditional scale.
        W=invwishart.rvs(6+len(y)+k,np.eye(3),size=n,random_state=rng)
        E=L@rng.standard_normal((n,k,3))
        b=np.empty_like(E)
        C=np.empty_like(W)
        cov=np.eye(3)*(.1*3**i)
        for j in range(n):
            delta=E[j]@np.linalg.cholesky(cov).T
            b[j]=B+delta
            A=np.linalg.cholesky(S+delta.T@K@delta)
            cov=A@W[j]@A.T
            C[j]=cov
        return b[2000:],C[2000:]
    draws=list(map(chain,range(4)))
    b,c=[np.concatenate(x) for x in zip(*draws)]
    F=np.zeros((len(b),3*p,3*p))
    F[:,:3]=b[:,1:].transpose(0,2,1)
    F[:,3:,:-3]=np.eye(3*(p-1))
    radius=np.abs(np.linalg.eigvals(F)).max(1)
    print('unstable',p,(radius>=1).mean(),flush=True)
    np.savetxt(tables/f'radius{p}.csv',radius)
    def response(order):
        impact=np.linalg.cholesky(c[:,order][:,:,order])[:,:,order.index(2)][:,np.argsort(order)]
        v=np.zeros((len(b),3*p,1))
        v[:,:3,0]=impact/impact[:,2:]*.25/scale[2]
        out=[]
        for h in range(37):
            out.append(v[:,:3,0]*scale)
            v=F@v
        R=np.stack(out,axis=1)
        R[:,:,:2]=100*np.expm1(R[:,:,:2].cumsum(axis=1)/100)
        R[:,:,2]*=100
        assert np.allclose(R[:,0,2],25)
        return R
    R=response([0,1,2])
    assert np.allclose(R[:,0,:2],0)
    if p==6:
        summarize(response([2,0,1]),'first')
        np.save(tables/'paths.npy',R)
        checks={f'b{i}_{j}':b[:,i,j] for i in range(k) for j in range(3)}
        checks.update({f's{i}_{j}':c[:,i,j] for i in range(3) for j in range(i+1)})
        checks.update({f'{name}{h}':R[:,h,j] for j,name in enumerate(['IP','PCE','FF']) for h in range(1,37)})
        def diag(x):
            x=x.reshape(4,-1)
            return [float(az.rhat(x,method='rank')),float(az.ess(x,method='bulk')),float(az.ess(x,method='tail',prob=.05)),np.corrcoef(x[:,:-1].flatten(),x[:,1:].flatten())[0,1]]
        d=pd.DataFrame({key:diag(x) for key,x in checks.items()},index=['rhat','bulk','tail','ac1']).T
        print(d.agg(['min','max']))
        d.to_csv(tables/'checks.csv')
    summarize(R,str(p))
def summarize(R,name):
    frames=[]
    for j,label in enumerate(['IP','PCE','FF']):
        df=pd.DataFrame(np.quantile(R[:,:,j],[.05,.16,.5,.84,.95],axis=0).T,columns=['lo','l68','mid','u68','hi'])
        df['negative']=(R[:,:,j]<0).mean(0)
        df['variable']=label
        frames.append(df)
    pd.concat(frames).to_csv(tables/f'irf{name}.csv',index_label='month')
fit(6)
fit(3)
