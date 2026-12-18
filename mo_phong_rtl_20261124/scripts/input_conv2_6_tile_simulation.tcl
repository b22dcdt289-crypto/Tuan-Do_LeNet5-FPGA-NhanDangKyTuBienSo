set cfg [current_wave_config]
if {$cfg eq ""} {create_wave_config}
log_wave {/tb_rtl_suite/clk}
add_wave {/tb_rtl_suite/clk}
log_wave {/tb_rtl_suite/sample}
add_wave {/tb_rtl_suite/sample}
log_wave {/tb_rtl_suite/scheduler_state}
add_wave {/tb_rtl_suite/scheduler_state}
log_wave {/tb_rtl_suite/active_layer}
add_wave {/tb_rtl_suite/active_layer}
log_wave {/tb_rtl_suite/dut/ox}
add_wave {/tb_rtl_suite/dut/ox}
log_wave {/tb_rtl_suite/dut/oy}
add_wave {/tb_rtl_suite/dut/oy}
log_wave {/tb_rtl_suite/dut/ic}
add_wave {/tb_rtl_suite/dut/ic}
log_wave {/tb_rtl_suite/dut/kx}
add_wave {/tb_rtl_suite/dut/kx}
log_wave {/tb_rtl_suite/dut/ky}
add_wave {/tb_rtl_suite/dut/ky}
log_wave {/tb_rtl_suite/dut/conv2_addr}
add_wave {/tb_rtl_suite/dut/conv2_addr}
log_wave {/tb_rtl_suite/conv2_six_windows}
add_wave {/tb_rtl_suite/conv2_six_windows}
log_wave {/tb_rtl_suite/input_sample}
add_wave {/tb_rtl_suite/input_sample}
log_wave {/tb_rtl_suite/dut/issued_tap}
add_wave {/tb_rtl_suite/dut/issued_tap}
log_wave {/tb_rtl_suite/dut/consumed_tap}
add_wave {/tb_rtl_suite/dut/consumed_tap}
run all
save_wave_config {waveconfigs/input_conv2_6_tile_simulation.wcfg}
quit
