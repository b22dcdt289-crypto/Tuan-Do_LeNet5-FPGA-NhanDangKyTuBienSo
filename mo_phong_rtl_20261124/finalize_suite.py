from pathlib import Path
import json,hashlib,xml.etree.ElementTree as ET,csv
from run_suite import SPECS
R=Path(__file__).resolve().parent

def main():
    results=json.loads((R/'results/suite_results.json').read_text())
    assert len(results)==11 and all(x['pass'] for x in results)
    manifest=json.loads((R/'SOURCE_MANIFEST.json').read_text())
    for f in manifest['files']:
        assert hashlib.sha256((R/f['snapshot']).read_bytes()).hexdigest()==f['sha256']
        original = Path(f['source'])
        if original.is_file():
            assert hashlib.sha256(original.read_bytes()).hexdigest() == f['sha256']
    core=list(csv.DictReader((R/'results/cnn_full_simulation_core_samples.csv').open()))
    assert len(core)==27 and all(int(row['logits_compared'])==30 and row['predicted']==row['expected_class'] for row in core)
    ranges={'max_pool':(0,5000),'output_simulation':(20000,24000),'kernel_transform_simulation':(486400,490000),'inputtransform_simulation':(0,22000),'post_processing_simulation':(3917000,3945000),'input_conv2_6_tile_simulation':(486400,490000),'output_conv2_2group_simulation':(486400,490000),'fc23_argmax_simulation':(1001000,1038500),'cnn_full_simulation':(0,1038500),'scheduler_simulation':(0,2080000),'average_pool_current':(303900,304800)}
    for row in results:
        wdb=R/row['waveform'];assert wdb.stat().st_size>1000
        cfg=R/row['config'];tree=ET.parse(cfg);root=tree.getroot()
        zoom=root.find('zoom_setting');zoom.clear();lo,hi=ranges[row['name']]
        for key,value in [('ZoomStartTime',lo),('ZoomEndTime',hi),('Cursor1Time',lo)]:ET.SubElement(zoom,key,{'time':str(value*1000000)+'fs'})
        cols=root.find('column_width_setting');cols.clear()
        ET.SubElement(cols,'NameColumnWidth',{'column_width':'250'});ET.SubElement(cols,'ValueColumnWidth',{'column_width':'160'})
        tree.write(cfg,encoding='UTF-8',xml_declaration=True)
        row['waveform_sha256']=hashlib.sha256(wdb.read_bytes()).hexdigest()
        row['waveform_bytes']=wdb.stat().st_size
    (R/'results/suite_results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
    order=[x for x in SPECS if x[0]!='cnn_full_simulation']+[x for x in SPECS if x[0]=='cnn_full_simulation']
    lines=['cd [file normalize [file join [file dirname [info script]] ..]]','set wave_open_log [open {results/gui_open_log.txt} w]']
    for name,*_ in order:
        lines += [f'if {{[catch {{open_wave_database {{waveforms/{name}.wdb}}; open_wave_config {{waveconfigs/{name}.wcfg}}}} msg]}} {{puts $wave_open_log "ERROR {name}: $msg"}} else {{puts $wave_open_log "OPENED {name}"}}']
        one=f'cd [file normalize [file join [file dirname [info script]] ..]]\nopen_wave_database {{waveforms/{name}.wdb}}\nopen_wave_config {{waveconfigs/{name}.wcfg}}\n'
        (R/'scripts'/f'open_{name}.tcl').write_text(one)
    lines+=['close $wave_open_log'];(R/'scripts/open_all.tcl').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'waveforms':len(results),'core_vectors':len(core),'snapshot_hashes_verified':True}))
if __name__=='__main__':main()
