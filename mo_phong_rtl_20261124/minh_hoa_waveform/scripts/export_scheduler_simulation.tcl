open_vcd {minh_hoa_waveform/vcd/scheduler_simulation.vcd}
log_vcd [get_objects {/tb_rtl_suite/clk}]
log_vcd [get_objects {/tb_rtl_suite/sample}]
log_vcd [get_objects {/tb_rtl_suite/scheduler_state}]
log_vcd [get_objects {/tb_rtl_suite/active_layer}]
log_vcd [get_objects {/tb_rtl_suite/host}]
log_vcd [get_objects {/tb_rtl_suite/chunks}]
log_vcd [get_objects {/tb_rtl_suite/load_busy}]
log_vcd [get_objects {/tb_rtl_suite/dut/busy}]
log_vcd [get_objects {/tb_rtl_suite/dut/ox}]
log_vcd [get_objects {/tb_rtl_suite/dut/oy}]
log_vcd [get_objects {/tb_rtl_suite/output_group}]
log_vcd [get_objects {/tb_rtl_suite/dut/issued_tap}]
log_vcd [get_objects {/tb_rtl_suite/dut/consumed_tap}]
log_vcd [get_objects {/tb_rtl_suite/dut/save_lane}]
log_vcd [get_objects {/tb_rtl_suite/dut/pool_idx}]
log_vcd [get_objects {/tb_rtl_suite/dut/pool_tap}]
log_vcd [get_objects {/tb_rtl_suite/dut/cycles}]
log_vcd [get_objects {/tb_rtl_suite/done}]
run all
close_vcd
quit
