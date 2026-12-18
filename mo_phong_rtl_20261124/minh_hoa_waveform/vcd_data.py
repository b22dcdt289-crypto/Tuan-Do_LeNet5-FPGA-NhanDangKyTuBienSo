from pathlib import Path
from bisect import bisect_right
class Signal:
    def __init__(self,name,width):self.name=name;self.width=width;self.times=[];self.values=[]
    def add(self,t,value):
        try:v=int(value,2) if not any(x in value.lower() for x in 'xz') else None
        except ValueError:v=None
        if self.times and self.times[-1]==t:self.values[-1]=v
        elif not self.values or self.values[-1]!=v:self.times.append(t);self.values.append(v)
    def at(self,t,signed=False):
        i=bisect_right(self.times,t)-1;v=self.values[i] if i>=0 else None
        return v-(1<<self.width) if signed and v is not None and v>=(1<<(self.width-1)) else v
    def changes(self,lo,hi):
        i=max(0,bisect_right(self.times,lo)-1)
        for j in range(i,len(self.times)):
            if self.times[j]>hi:break
            yield self.times[j],self.values[j]
class VCD:
    def __init__(self,path):
        self.signals={};ids={};scopes=[];t=0;header=True
        for line in Path(path).read_text().splitlines():
            line=line.strip()
            if header:
                p=line.split()
                if line.startswith('$scope'):scopes.append(p[2])
                elif line.startswith('$upscope'):scopes.pop()
                elif line.startswith('$var'):
                    name='/'.join(scopes+[p[4]]);sig=Signal(name,int(p[2]));self.signals[name]=sig;ids.setdefault(p[3],[]).append(sig)
                elif line.startswith('$enddefinitions'):header=False
            elif line.startswith('#'):t=int(line[1:])
            elif line and line[0] in 'bBrR':
                p=line.split()
                if len(p)==2:
                    for sig in ids.get(p[1],[]):sig.add(t,p[0][1:])
            elif line and line[0] in '01xXzZ':
                for sig in ids.get(line[1:],[]):sig.add(t,line[0])
        self.end=t
    def get(self,suffix):
        a=[v for k,v in self.signals.items() if k==suffix or k.endswith('/'+suffix)]
        if len(a)!=1:raise KeyError((suffix,[v.name for v in a]))
        return a[0]
    def when(self,suffix,value,after=0):
        return next(t for t,v in self.get(suffix).changes(after,self.end) if t>=after and v==value)
if __name__=='__main__':
    r=Path(__file__).resolve().parent
    for name,suffix,lo,hi in [('average_pool_current','scheduler_state',303900000,304500000),('output_simulation','scheduler_state',20000000,21000000),('post_processing_simulation','dut/control_state',3910000000,3980000000),('max_pool','maximum',0,160000)]:
        v=VCD(r/'vcd'/f'{name}.vcd');s=v.get(suffix)
        print(name,len(v.signals),'end_ps',v.end,'events',list(s.changes(lo,hi))[:35])
