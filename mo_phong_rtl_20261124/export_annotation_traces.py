"""Export actual XSim transitions for publication-quality annotated figures."""
from pathlib import Path
import subprocess,json
from run_suite import ROOT,BIN,SPECS
OUT=ROOT/'minh_hoa_waveform'
def main():
    for d in ('vcd','scripts','logs','hinh_chu_thich','vivado_goc','output/pdf'):(OUT/d).mkdir(parents=True,exist_ok=True)
    rows=[]
    for name,snapshot,limit,signals,note in SPECS:
        top={'rtl_suite':'tb_rtl_suite','uart_latest':'tb_uart_latest','max_pool_ref':'tb_max_pool_reference'}[snapshot]
        paths=['/'+top+'/'+s for s in signals]
        # Preserve the original WDB and configs; this is a separate trace export.
        script=OUT/'scripts'/f'export_{name}.tcl'
        lines=[f'open_vcd {{minh_hoa_waveform/vcd/{name}.vcd}}']
        lines += ['log_vcd [get_objects {'+p+'}]' for p in paths]
        lines += ['run 4000000 ns' if snapshot=='uart_latest' else 'run all','close_vcd','quit']
        script.write_text('\n'.join(lines)+'\n')
        args=[str(BIN/'xsim.bat'),snapshot,'--onerror','quit','--onfinish','stop','--wdb',f'minh_hoa_waveform/vcd/{name}.wdb','--tclbatch',script.as_posix()]
        if limit:args+=['--testplusarg',f'LIMIT_{2 if name=="scheduler_simulation" else 1}']
        r=subprocess.run(args,cwd=ROOT,capture_output=True,timeout=180)
        log=(r.stdout+r.stderr).decode('utf-8','replace');(OUT/'logs'/f'{name}.log').write_text(log,encoding='utf-8')
        vcd=OUT/'vcd'/f'{name}.vcd'
        if r.returncode or not vcd.exists() or vcd.stat().st_size<100:raise RuntimeError(log[-5000:])
        rows.append({'name':name,'source_snapshot':snapshot,'scope':note,'vcd':str(vcd.relative_to(OUT))})
        print(name,'exported',vcd.stat().st_size,flush=True)
    (OUT/'trace_manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
