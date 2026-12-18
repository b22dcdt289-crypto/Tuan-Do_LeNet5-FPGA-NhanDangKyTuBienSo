open_vcd {minh_hoa_waveform/vcd/input_conv2_6_tile_simulation.vcd}
log_vcd [get_objects {/tb_rtl_suite/clk}]
log_vcd [get_objects {/tb_rtl_suite/sample}]
log_vcd [get_objects {/tb_rtl_suite/scheduler_state}]
log_vcd [get_objects {/tb_rtl_suite/active_layer}]
log_vcd [get_objects {/tb_rtl_suite/dut/ox}]
log_vcd [get_objects {/tb_rtl_suite/dut/oy}]
log_vcd [get_objects {/tb_rtl_suite/dut/ic}]
log_vcd [get_objects {/tb_rtl_suite/dut/kx}]
log_vcd [get_objects {/tb_rtl_suite/dut/ky}]
log_vcd [get_objects {/tb_rtl_suite/dut/conv2_addr}]
log_vcd [get_objects {/tb_rtl_suite/conv2_six_windows}]
log_vcd [get_objects {/tb_rtl_suite/input_sample}]
log_vcd [get_objects {/tb_rtl_suite/dut/issued_tap}]
log_vcd [get_objects {/tb_rtl_suite/dut/consumed_tap}]
run all
close_vcd
quit
