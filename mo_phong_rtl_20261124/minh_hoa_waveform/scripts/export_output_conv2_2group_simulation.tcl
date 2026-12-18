open_vcd {minh_hoa_waveform/vcd/output_conv2_2group_simulation.vcd}
log_vcd [get_objects {/tb_rtl_suite/clk}]
log_vcd [get_objects {/tb_rtl_suite/sample}]
log_vcd [get_objects {/tb_rtl_suite/scheduler_state}]
log_vcd [get_objects {/tb_rtl_suite/active_layer}]
log_vcd [get_objects {/tb_rtl_suite/output_group}]
log_vcd [get_objects {/tb_rtl_suite/dut/ox}]
log_vcd [get_objects {/tb_rtl_suite/dut/oy}]
log_vcd [get_objects {/tb_rtl_suite/dut/save_lane}]
log_vcd [get_objects {/tb_rtl_suite/active_output}]
log_vcd [get_objects {/tb_rtl_suite/feature_write_address}]
log_vcd [get_objects {/tb_rtl_suite/lane0_accum}]
log_vcd [get_objects {/tb_rtl_suite/lane7_accum}]
log_vcd [get_objects {/tb_rtl_suite/activated_value}]
log_vcd [get_objects {/tb_rtl_suite/checked_values}]
run all
close_vcd
quit
