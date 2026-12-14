from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import jinja2
root=Path(__file__).resolve().parents[1]
t=root/'results/tables'
f=root/'results/figures'
d=pd.read_csv(t/'checks.csv',index_col=0)
r=np.load(t/'paths.npy')
data={x:pd.read_csv(t/f'irf{x}.csv').set_index(['variable','month']) for x in ['6','3','first']}
def v(key,h,col='mid',model='6',digits=3):
    return f'{data[model].loc[(key,h),col]:.{digits}f}'.replace('-','−')
blue='#12487a'
ink='#172b3b'
plt.rcParams.update({'font.size':11,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'axes.spines.top':False,'axes.spines.left':False,'axes.spines.right':False,'axes.spines.bottom':False})
def save(name):
    plt.savefig(f/(name+'.png'),dpi=300,bbox_inches='tight',pad_inches=.09)
    plt.close()
grid=np.arange(37)
for key,label in [('FF','Federal funds rate  ·  basis points'),('IP','Industrial production  ·  %'),('PCE','PCE price index  ·  %')]:
    x=data['6'].loc[key]
    fig,ax=plt.subplots(figsize=(6.6,2.1))
    ax.set_title(label,loc='left',weight='bold',fontsize=12,pad=10)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#e2e7ea')
    ax.fill_between(grid,x.lo,x.hi,color='#deebf4')
    ax.fill_between(grid,x.l68,x.u68,color='#91bddb')
    ax.axhline(0,color='#94442c',ls='--',lw=1)
    ax.plot(grid,x.mid,color=blue,lw=2.3)
    ax.scatter([36],[x.mid.iloc[-1]],color=blue,zorder=5)
    ax.set(xticks=grid[::6],xlim=(-.3,36.5))
    ax.tick_params(length=0,pad=5)
    save(key)
colors=[blue,'#bc5836','#008573','#82588a']
fig,axes=plt.subplots(2,1,figsize=(7,3.8),layout='constrained')
for i,ax in enumerate(axes):
    for j,line in enumerate(r[:,36,i].reshape(4,-1)):
        ax.plot(np.arange(1,251),line[:250],lw=.85,color=colors[j],alpha=.8,label=f'Chain {j+1}')
    ax.set_title(['Industrial production','PCE price level'][i]+'  ·  month 36 (%)',loc='left',weight='bold',fontsize=11)
    ax.set_xlim(1,250)
    ax.axhline(0,color=ink,lw=.6,ls=':')
axes[1].set_xlabel('Retained draw within each chain')
fig.legend(*axes[0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
save('trace')
base=data['6']
onset=int(base.loc['PCE'].query('lo>0').index.min())
prob=100*base.loc[('IP',36),'negative']
stable=np.loadtxt(t/'radius6.csv')<1
print('month',onset,'stable only',np.median(r[stable,36],axis=0))
template=jinja2.Template("rows={{rows}}\nrate12={{v('FF',12,digits=1)}}\noutput12={{v('IP',12)}}\noutput36={{v('IP',36)}}\ndown={{'%.1f'|format(prob)}}\noutputLow={{v('IP',36,'lo')}}\noutputHigh={{v('IP',36,'hi')}}\nup={{'%.1f'|format(100-prob)}}\nonset={{onset}}\nprice36={{v('PCE',36)}}\npriceLow={{v('PCE',36,'lo')}}\npriceHigh={{v('PCE',36,'hi')}}\nrhat={{'%.4f'|format(d.rhat.max())}}\nbulk={{'{:,.0f}'.format(d.bulk.min())}}\ntail={{'{:,.0f}'.format(d['tail'].min())}}\nshort={{v('IP',36,model='3')}}\nfirstOutput={{v('IP',36,model='first')}}\nfirstPrice={{v('PCE',36,model='first')}}\ngap={{v('IP',36,digits=2)|replace('−','')}}\nprice={{v('PCE',36,digits=2)}}\nipESS={{'{:,.0f}'.format(d.loc['IP36','bulk'])}}\npriceESS={{'{:,.0f}'.format(d.loc['PCE36','bulk'])}}\nstable={{'%.3f'|format(100*(1-stable.mean()))}}",undefined=jinja2.StrictUndefined)
(t/'values.txt').write_text(template.render(rows=[[base.loc[(key,h)].iloc[:5].tolist() for key in ["FF","IP","PCE"]] for h in range(37)],v=v,d=d,onset=onset,prob=prob,stable=stable),encoding='utf8')
pd.DataFrame([np.median(x[:,36],axis=0) for x in (r,r[stable])],columns=['IP_pct','PCE_pct','FF_bp'],index=['All draws','Stable only']).to_csv(t/'stability.csv')
