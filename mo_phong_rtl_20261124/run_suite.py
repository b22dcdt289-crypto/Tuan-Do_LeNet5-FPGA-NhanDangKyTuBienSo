"""Compile and run the frozen current RTL in Vivado XSim; save separate waves."""
from pathlib import Path
import os
import shutil
import subprocess,json,time,sys
ROOT=Path(__file__).resolve().parent
VIVADO_BIN = os.environ.get('VIVADO_BIN')
DEFAULT_BIN = Path(r'D:\DXilinxVivado2019.1\Vivado\2019.1\bin')

CORE='/tb_rtl_suite'
COMMON=['clk','sample','scheduler_state','active_layer']
SPECS=[
 ('max_pool','max_pool_ref',0,['clk','valid_in','a','b','c','d','valid_out','maximum','checked'],'separate signed Max Pool reference; not integrated'),
 ('output_simulation','rtl_suite',1,COMMON+['active_output','feature_write_address','activated_value','dut/ox','dut/oy','dut/save_lane','checked_values'],'Conv1 output / Tanh / feature map write'),
 ('kernel_transform_simulation','rtl_suite',1,COMMON+['kernel_map_ok','output_group','dut/weight_addr','kernel_lanes','kernel_lane0','kernel_lane7','dut/issued_tap','dut/consumed_tap','lane0_accum','lane7_accum'],'offline 8-lane ROM packing; no Winograd transform'),
 ('inputtransform_simulation','rtl_suite',1,['clk','host','chunks','load_busy','dut/chunk_latch','dut/write_pos','dut/load_addr','dut/payload_latch','loaded_int8','loaded_pixels','digest'],'U8-to-INT8 and 49 chunks x 16 pixels'),
 ('post_processing_simulation','uart_latest',0,['clk','rx','tx','dut/control_state','dut/core_done','dut/score_valid','dut/score_index','dut/score_data','dut/raw_class','dut/class_index','dut/exp_sum','dut/probability_q15','dut/confidence_bin','dut/support_q','dut/blend_q','dut/adjusted_probability_q','dut/top1_class','dut/top2_class','dut/top3_class','dut/top1_probability','dut/top2_probability','dut/top3_probability','dut/character_accepted','dut/plate_accepted','dut/response_status','dut/accepted_mask','received_count'],'complete UART / calibration / Top3 / accept / reject / bad CRC'),
 ('input_conv2_6_tile_simulation','rtl_suite',1,COMMON+['dut/ox','dut/oy','dut/ic','dut/kx','dut/ky','dut/conv2_addr','conv2_six_windows','input_sample','dut/issued_tap','dut/consumed_tap'],'six input channel windows of 3x3; direct convolution'),
 ('output_conv2_2group_simulation','rtl_suite',1,COMMON+['output_group','dut/ox','dut/oy','dut/save_lane','active_output','feature_write_address','lane0_accum','lane7_accum','activated_value','checked_values'],'two groups x eight output channels = sixteen Conv2 channels'),
 ('fc23_argmax_simulation','rtl_suite',1,COMMON+['output_group','dut/issued_tap','dut/consumed_tap','active_output','lane0_accum','lane7_accum','activated_value','valid','logit_idx','logit','dut/best_score','pred','done'],'FC2 120-to-84 / FC3 84-to-30 / signed argmax'),
 ('cnn_full_simulation','rtl_suite',27,COMMON+['chunks','load_busy','input_sample','output_group','active_output','activated_value','pool_sum','pool_result','valid','logit_idx','logit','pred','done','dut/cycles','checked_values','loaded_pixels'],'27 vectors / every intermediate tensor / 810 logits'),
 ('scheduler_simulation','rtl_suite',2,COMMON+['host','chunks','load_busy','dut/busy','dut/ox','dut/oy','output_group','dut/issued_tap','dut/consumed_tap','dut/save_lane','dut/pool_idx','dut/pool_tap','dut/cycles','done'],'actual load / convolution / pooling / FC FSM; repeated inference'),
 ('average_pool_current','rtl_suite',1,COMMON+['dut/poc','dut/px','dut/py','dut/pool_tap','dut/pool_addr','dut/a_q','pool_sum','pool_result','dut/pool_idx','checked_values'],'deployed signed average pooling with (sum+2) >>> 2'),
]

def execute(name,args,timeout=240):
    tool = args[0]
    executable = (
        Path(VIVADO_BIN) / tool if VIVADO_BIN
        else Path(shutil.which(tool) or DEFAULT_BIN / tool)
    )
    if not executable.is_file():
        raise FileNotFoundError(f'{tool} not found. Set VIVADO_BIN to the Vivado bin directory.')
    start=time.monotonic()
    r=subprocess.run([str(executable)]+args[1:],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    text=r.stdout.decode('utf-8','replace');(ROOT/'logs'/f'{name}.log').write_text(text,encoding='utf-8')
    print(f'{name}: exit={r.returncode} elapsed={time.monotonic()-start:.2f}s',flush=True)
    if r.returncode:print(text[-7000:]);raise RuntimeError(name)
    return text

def main():
    execute('compile',['xvlog.bat','--sv','rtl/OcrBenchCoreK3_parallel8.sv','rtl/LiveDe10UartBoard.sv','tb/tb_rtl_suite.sv','tb/tb_uart_latest.sv','tb/tb_max_pool_reference.sv'])
    for top,snap in [('tb_rtl_suite','rtl_suite'),('tb_uart_latest','uart_latest'),('tb_max_pool_reference','max_pool_ref')]:
        execute('elaborate_'+snap,['xelab.bat','--debug','all','--relax',top,'--snapshot',snap])
    saved=ROOT/'results'/'suite_results.json'
    outcomes=json.loads(saved.read_text(encoding='utf-8')) if len(sys.argv)>1 and saved.exists() else []
    for name,snapshot,limit,signals,note in SPECS:
        if len(sys.argv)>1 and name not in sys.argv[1:]:continue
        top={'rtl_suite':'tb_rtl_suite','uart_latest':'tb_uart_latest','max_pool_ref':'tb_max_pool_reference'}[snapshot]
        tcl=['set cfg [current_wave_config]','if {$cfg eq ""} {create_wave_config}']
        for signal in signals:
            path='/'+top+'/'+signal
            tcl+=['log_wave {'+path+'}','add_wave {'+path+'}']
        tcl+=['run all',f'save_wave_config {{waveconfigs/{name}.wcfg}}','quit']
        script=ROOT/'scripts'/f'{name}.tcl';script.write_text('\n'.join(tcl)+'\n')
        args=['xsim.bat',snapshot,'--onerror','quit','--onfinish','stop','--wdb',f'waveforms/{name}.wdb','--tclbatch',script.as_posix()]
        if limit:args+=['--testplusarg',f'LIMIT_{limit}']
        start=time.monotonic();text=execute(name,args)
        passed=('SIM_PASS' in text or 'MAX_POOL_REFERENCE_PASS' in text) and 'Fatal:' not in text and 'FATAL' not in text
        if not passed:print(text[-5000:]);raise RuntimeError('Missing pass marker: '+name)
        outcomes=[row for row in outcomes if row['name']!=name]
        outcomes.append({'name':name,'pass':passed,'sample_limit':limit,'elapsed_host_s':time.monotonic()-start,'waveform':f'waveforms/{name}.wdb','config':f'waveconfigs/{name}.wcfg','log':f'logs/{name}.log','scope':note})
        # Preserve per-run checking results before another run replaces them.
        for f in ('core_samples.csv','phase_events.csv'):
            src=ROOT/'results'/f
            if snapshot=='rtl_suite' and src.exists():(ROOT/'results'/f'{name}_{f}').write_bytes(src.read_bytes())
        (ROOT/'results'/'suite_results.json').write_text(json.dumps(outcomes,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'passed':len(outcomes),'results':str(ROOT/'results'/'suite_results.json')},indent=2))
if __name__=='__main__':main()
