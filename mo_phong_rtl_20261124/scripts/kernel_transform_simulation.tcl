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
log_wave {/tb_rtl_suite/kernel_map_ok}
add_wave {/tb_rtl_suite/kernel_map_ok}
log_wave {/tb_rtl_suite/output_group}
add_wave {/tb_rtl_suite/output_group}
log_wave {/tb_rtl_suite/dut/weight_addr}
add_wave {/tb_rtl_suite/dut/weight_addr}
log_wave {/tb_rtl_suite/kernel_lanes}
add_wave {/tb_rtl_suite/kernel_lanes}
log_wave {/tb_rtl_suite/kernel_lane0}
add_wave {/tb_rtl_suite/kernel_lane0}
log_wave {/tb_rtl_suite/kernel_lane7}
add_wave {/tb_rtl_suite/kernel_lane7}
log_wave {/tb_rtl_suite/dut/issued_tap}
add_wave {/tb_rtl_suite/dut/issued_tap}
log_wave {/tb_rtl_suite/dut/consumed_tap}
add_wave {/tb_rtl_suite/dut/consumed_tap}
log_wave {/tb_rtl_suite/lane0_accum}
add_wave {/tb_rtl_suite/lane0_accum}
log_wave {/tb_rtl_suite/lane7_accum}
add_wave {/tb_rtl_suite/lane7_accum}
run all
save_wave_config {waveconfigs/kernel_transform_simulation.wcfg}
quit
