open_vcd {minh_hoa_waveform/vcd/average_pool_current.vcd}
log_vcd [get_objects {/tb_rtl_suite/clk}]
log_vcd [get_objects {/tb_rtl_suite/sample}]
log_vcd [get_objects {/tb_rtl_suite/scheduler_state}]
log_vcd [get_objects {/tb_rtl_suite/active_layer}]
log_vcd [get_objects {/tb_rtl_suite/dut/poc}]
log_vcd [get_objects {/tb_rtl_suite/dut/px}]
log_vcd [get_objects {/tb_rtl_suite/dut/py}]
log_vcd [get_objects {/tb_rtl_suite/dut/pool_tap}]
log_vcd [get_objects {/tb_rtl_suite/dut/pool_addr}]
log_vcd [get_objects {/tb_rtl_suite/dut/a_q}]
log_vcd [get_objects {/tb_rtl_suite/pool_sum}]
log_vcd [get_objects {/tb_rtl_suite/pool_result}]
log_vcd [get_objects {/tb_rtl_suite/dut/pool_idx}]
log_vcd [get_objects {/tb_rtl_suite/checked_values}]
run all
close_vcd
quit
