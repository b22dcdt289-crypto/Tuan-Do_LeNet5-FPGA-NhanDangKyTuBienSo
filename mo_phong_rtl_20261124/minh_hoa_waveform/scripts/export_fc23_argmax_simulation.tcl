open_vcd {minh_hoa_waveform/vcd/fc23_argmax_simulation.vcd}
log_vcd [get_objects {/tb_rtl_suite/clk}]
log_vcd [get_objects {/tb_rtl_suite/sample}]
log_vcd [get_objects {/tb_rtl_suite/scheduler_state}]
log_vcd [get_objects {/tb_rtl_suite/active_layer}]
log_vcd [get_objects {/tb_rtl_suite/output_group}]
log_vcd [get_objects {/tb_rtl_suite/dut/issued_tap}]
log_vcd [get_objects {/tb_rtl_suite/dut/consumed_tap}]
log_vcd [get_objects {/tb_rtl_suite/active_output}]
log_vcd [get_objects {/tb_rtl_suite/lane0_accum}]
log_vcd [get_objects {/tb_rtl_suite/lane7_accum}]
log_vcd [get_objects {/tb_rtl_suite/activated_value}]
log_vcd [get_objects {/tb_rtl_suite/valid}]
log_vcd [get_objects {/tb_rtl_suite/logit_idx}]
log_vcd [get_objects {/tb_rtl_suite/logit}]
log_vcd [get_objects {/tb_rtl_suite/dut/best_score}]
log_vcd [get_objects {/tb_rtl_suite/pred}]
log_vcd [get_objects {/tb_rtl_suite/done}]
run all
close_vcd
quit
