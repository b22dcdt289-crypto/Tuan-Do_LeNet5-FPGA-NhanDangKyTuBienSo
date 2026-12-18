open_vcd {minh_hoa_waveform/vcd/kernel_transform_simulation.vcd}
log_vcd [get_objects {/tb_rtl_suite/clk}]
log_vcd [get_objects {/tb_rtl_suite/sample}]
log_vcd [get_objects {/tb_rtl_suite/scheduler_state}]
log_vcd [get_objects {/tb_rtl_suite/active_layer}]
log_vcd [get_objects {/tb_rtl_suite/kernel_map_ok}]
log_vcd [get_objects {/tb_rtl_suite/output_group}]
log_vcd [get_objects {/tb_rtl_suite/dut/weight_addr}]
log_vcd [get_objects {/tb_rtl_suite/kernel_lanes}]
log_vcd [get_objects {/tb_rtl_suite/kernel_lane0}]
log_vcd [get_objects {/tb_rtl_suite/kernel_lane7}]
log_vcd [get_objects {/tb_rtl_suite/dut/issued_tap}]
log_vcd [get_objects {/tb_rtl_suite/dut/consumed_tap}]
log_vcd [get_objects {/tb_rtl_suite/lane0_accum}]
log_vcd [get_objects {/tb_rtl_suite/lane7_accum}]
run all
close_vcd
quit
