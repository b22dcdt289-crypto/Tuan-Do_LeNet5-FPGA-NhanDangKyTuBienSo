open_vcd {minh_hoa_waveform/vcd/cnn_full_simulation.vcd}
log_vcd [get_objects {/tb_rtl_suite/clk}]
log_vcd [get_objects {/tb_rtl_suite/sample}]
log_vcd [get_objects {/tb_rtl_suite/scheduler_state}]
log_vcd [get_objects {/tb_rtl_suite/active_layer}]
log_vcd [get_objects {/tb_rtl_suite/chunks}]
log_vcd [get_objects {/tb_rtl_suite/load_busy}]
log_vcd [get_objects {/tb_rtl_suite/input_sample}]
log_vcd [get_objects {/tb_rtl_suite/output_group}]
log_vcd [get_objects {/tb_rtl_suite/active_output}]
log_vcd [get_objects {/tb_rtl_suite/activated_value}]
log_vcd [get_objects {/tb_rtl_suite/pool_sum}]
log_vcd [get_objects {/tb_rtl_suite/pool_result}]
log_vcd [get_objects {/tb_rtl_suite/valid}]
log_vcd [get_objects {/tb_rtl_suite/logit_idx}]
log_vcd [get_objects {/tb_rtl_suite/logit}]
log_vcd [get_objects {/tb_rtl_suite/pred}]
log_vcd [get_objects {/tb_rtl_suite/done}]
log_vcd [get_objects {/tb_rtl_suite/dut/cycles}]
log_vcd [get_objects {/tb_rtl_suite/checked_values}]
log_vcd [get_objects {/tb_rtl_suite/loaded_pixels}]
run all
close_vcd
quit
