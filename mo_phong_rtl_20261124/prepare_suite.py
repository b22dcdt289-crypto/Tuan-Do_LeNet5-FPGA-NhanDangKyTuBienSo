"""Freeze the last programmed RTL and build independent tensor-level vectors."""
from pathlib import Path
import hashlib,json,shutil
import numpy as np

ROOT=Path(__file__).resolve().parent
SOURCE=Path(r'D:\TOTNGHIEP\test_toc_do_70fps_20261124\fpga_5M')
OLD=Path(r'C:\Users\OS\Documents\Codex\2026-09-21\b-n-c-k-t-n\uart_image_link\fpga_optimization_20261116')

def read(p,bits=0):
    a=np.array([int(v,16) for v in p.read_text().split()],dtype=np.int64)
    if bits:a=np.where(a>=(1<<(bits-1)),a-(1<<bits),a)
    return a
def dump(name,a,width=2):
    mask=(1<<(width*4))-1
    (ROOT/'vectors'/name).write_text(''.join(f'{int(v)&mask:0{width}x}\n' for v in np.asarray(a).ravel()),encoding='ascii')
def main():
    for d in ('rtl','generated','vectors','tb','scripts','logs','results','waveforms','waveconfigs'):(ROOT/d).mkdir(exist_ok=True)
    sources=[]
    for p in list(SOURCE.glob('*.sv'))+list((SOURCE/'generated').glob('*')):
        if not p.is_file():continue
        dest=ROOT/('rtl' if p.suffix=='.sv' else 'generated')/p.name
        shutil.copy2(p,dest)
        sources.append({'source':str(p),'snapshot':str(dest.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    shutil.copy2(OLD/'sim_vectors.json',ROOT/'vectors'/'input_provenance.json')
    images=read(OLD/'sim_images_u8.hex').reshape(-1,28,28)
    dump('images_u8.hex',images)
    g=ROOT/'generated';w=read(g/'weights.hex',8);b=read(g/'biases.hex',32)
    lut=read(g/'tanh.hex',8);shifts=read(g/'shifts.hex')
    manifest=json.loads((g/'quant_manifest.json').read_text())
    names=list(manifest['layers'])
    def weights(i):
        layer=manifest['layers'][names[i]];shape=layer['weight_shape'];offset=layer['weight_offset'];n=int(np.prod(shape))
        return w[offset:offset+n].reshape(shape),b[layer['bias_offset']:layer['bias_offset']+shape[0]]
    def activate(x,i):return lut[np.clip(x>>int(shifts[i]),-128,128)+128]
    def conv(x,i):
        ww,bb=weights(i)
        windows=np.lib.stride_tricks.sliding_window_view(x,(3,3),axis=(1,2))
        return activate(np.einsum('cxyij,ocij->oxy',windows,ww,optimize=True)+bb[:,None,None],i)
    def pool(x):
        hh=x.shape[1]//2;ww=x.shape[2]//2
        return (x[:,:hh*2:2,:ww*2:2]+x[:,1:hh*2:2,:ww*2:2]+x[:,:hh*2:2,1:ww*2:2]+x[:,1:hh*2:2,1:ww*2:2]+2)>>2
    def fc(x,i):
        ww,bb=weights(i);out=ww@x.ravel()+bb
        return out if i==4 else activate(out,i)
    stages={k:[] for k in ('input_i8','conv1','pool1','conv2','pool2','fc1','fc2','logits')}
    for im in images:
        x=np.where(im<128,im-127,im-128)[None,:,:]
        c1=conv(x,0);p1=pool(c1);c2=conv(p1,1);p2=pool(c2);f1=fc(p2,2);f2=fc(f1,3);f3=fc(f2,4)
        for key,value in zip(stages,(x,c1,p1,c2,p2,f1,f2,f3)):stages[key].append(value)
    for key,values in stages.items():dump(key+'.hex',np.asarray(values),8 if key=='logits' else 2)
    # Verify the independent tensor model against the previously frozen logits.
    logits=np.asarray(stages['logits'])
    np.testing.assert_array_equal(logits,read(OLD/'sim_expected_logits.hex',32).reshape(-1,30))
    digest=((np.asarray(stages['input_i8']).reshape(-1,784)&255)*np.arange(1,785)).sum(axis=1)&0xffffffff
    dump('digest.hex',digest,8)
    # Independently transpose scalar weights/biases into eight-lane ROM words.
    pw=[];pb=[]
    for i in range(5):
        ww,bb=weights(i);ww=ww.reshape(len(bb),-1)
        for group in range((len(bb)+7)//8):
            pb.append(sum((int(bb[group*8+k])&0xffffffff)<<(32*k) for k in range(8) if group*8+k<len(bb)))
            for tap in range(ww.shape[1]):pw.append(sum((int(ww[group*8+k,tap])&255)<<(8*k) for k in range(8) if group*8+k<len(bb)))
    (ROOT/'vectors'/'packed_weights.hex').write_text(''.join(f'{v:016x}\n' for v in pw))
    (ROOT/'vectors'/'packed_biases.hex').write_text(''.join(f'{v:064x}\n' for v in pb))
    assert pw==[int(v,16) for v in (g/'weights_parallel8.hex').read_text().split()]
    assert pb==[int(v,16) for v in (g/'biases_parallel8.hex').read_text().split()]
    # Q15 postprocessing oracle uses the exact deployed ROM and integer rules.
    exp=read(g/'exp_q15.hex');post=read(g/'confusion_posterior_q15.hex');meta=read(g/'confusion_meta.hex')
    expected=[];probs=[];all_q=[]
    for i,score in enumerate(logits):
        raw=int(np.argmax(score));delta=np.maximum(score[raw]-score,0)
        expval=exp[np.minimum(delta//128,256)];q=(expval*32768)//int(expval.sum())
        conf=int(np.searchsorted([16384,22938,27853,31130,32441],q[raw],side='right'))
        metadata=int(meta[raw*6+conf]);blend=metadata&65535;support=metadata>>16
        adjusted=(((32768-blend)*q+blend*post[np.arange(30)*180+raw*6+conf]+16384)>>15)&65535
        allowed=list(range(10,30)) if i%8==2 else list(range(10))
        rank=sorted(allowed,key=lambda k:(-int(adjusted[k]),k))[:3]
        accepted=int(adjusted[rank[0]]>=23593 and adjusted[rank[0]]-adjusted[rank[1]]>=9831 and (rank[0]==raw or support>=20))
        expected.append([raw,rank[0],rank[1],rank[2],accepted,conf,support]);probs.append([adjusted[k] for k in rank]);all_q.append(q)
    expected=np.asarray(expected);probs=np.asarray(probs)
    for k,name in enumerate(('raw','pred','second','third','accept','bin','support')):dump(name+'.hex',expected[:,k],4 if name=='support' else 2)
    for k in range(3):dump(f'q{k+1}.hex',probs[:,k],4)
    dump('probabilities_q15.hex',all_q,4)
    shutil.copy2(OLD/'tb_uart_parallel8.sv',ROOT/'tb'/'tb_uart_latest.sv')
    p=ROOT/'tb'/'tb_uart_latest.sv';s=p.read_text().replace('tb_uart_parallel8','tb_uart_latest').replace('DIV=27','DIV=10')
    for name,new in [('sim_images_u8','images_u8'),('sim_expected_raw','raw'),('sim_expected_pred','pred'),('sim_expected_accept','accept'),('sim_expected_q15','q1'),('sim_expected_digest','digest')]:s=s.replace('"'+name+'.hex"','"vectors/'+new+'.hex"')
    s=s.replace('    reg [7:0] response [0:24];','''    reg [7:0] response [0:24];
    reg [7:0] expected_second[0:SAMPLES-1],expected_third[0:SAMPLES-1],expected_bin[0:SAMPLES-1];
    reg [15:0] expected_q2[0:SAMPLES-1],expected_q3[0:SAMPLES-1],expected_support[0:SAMPLES-1];
    reg [15:0] expected_probabilities[0:SAMPLES*30-1];
    integer probability_index,probabilities_checked=0,sample;
    always @(posedge clk)if(dut.control_state==11)begin
      for(probability_index=0;probability_index<30;probability_index=probability_index+1)begin
        if(dut.probability_q15[probability_index]!==expected_probabilities[sample*30+probability_index])$fatal(1,"Q15_NORMALIZER_MISMATCH sample=%0d class=%0d",sample,probability_index);
        probabilities_checked=probabilities_checked+1;
      end
    end''')
    s=s.replace('integer pos,round,sample,i,received_count=0;','integer pos,round,i,received_count=0;')
    s=s.replace('                if(response[10]==response[13]', '''                if(response[13]!==expected_second[glyph] || response[16]!==expected_third[glyph])$fatal(1,"TOP23_CLASS_MISMATCH");
                if({response[15],response[14]}!==expected_q2[glyph] || {response[18],response[17]}!==expected_q3[glyph])$fatal(1,"TOP23_PROBABILITY_MISMATCH");
                if(response[7]!==expected_bin[glyph] || {response[9],response[8]}!==expected_support[glyph])$fatal(1,"CALIBRATION_METADATA_MISMATCH");
                if(response[10]==response[13]''')
    s=s.replace('        $readmemh("vectors/images_u8.hex",images);','''        $readmemh("vectors/images_u8.hex",images);
        $readmemh("vectors/second.hex",expected_second);$readmemh("vectors/third.hex",expected_third);
        $readmemh("vectors/bin.hex",expected_bin);$readmemh("vectors/support.hex",expected_support);
        $readmemh("vectors/q2.hex",expected_q2);$readmemh("vectors/q3.hex",expected_q3);
        $readmemh("vectors/probabilities_q15.hex",expected_probabilities);''')
    s=s.replace('        if(received_count!=17)', '        if(probabilities_checked!=480)$fatal(1,"MISSING_PROBABILITY_CHECKS");\n        if(received_count!=17)')
    p.write_text(s)
    (ROOT/'SOURCE_MANIFEST.json').write_text(json.dumps({'hardware_project':str(SOURCE),'architecture':'LeNet-K3 6/16/120/84/30, INT8, Tanh LUT, signed average pooling, 8 MAC lanes','clock_hz':50000000,'uart_baud':5000000,'samples':len(images),'files':sources,'reference':'independent NumPy integer tensors, all 27 previous frozen logits verified','max_pool':'separate non-integrated reference only','winograd':'not implemented; kernel view is ROM lane packing; input view is U8-to-INT8 chunk loading'},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'samples':len(images),'tensor_values_per_sample':7640,'packed_words':len(pw),'all_previous_logits_match':True}))
if __name__=='__main__':main()
