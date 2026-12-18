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
log_wave {/tb_rtl_suite/output_group}
add_wave {/tb_rtl_suite/output_group}
log_wave {/tb_rtl_suite/dut/ox}
add_wave {/tb_rtl_suite/dut/ox}
log_wave {/tb_rtl_suite/dut/oy}
add_wave {/tb_rtl_suite/dut/oy}
log_wave {/tb_rtl_suite/dut/save_lane}
add_wave {/tb_rtl_suite/dut/save_lane}
log_wave {/tb_rtl_suite/active_output}
add_wave {/tb_rtl_suite/active_output}
log_wave {/tb_rtl_suite/feature_write_address}
add_wave {/tb_rtl_suite/feature_write_address}
log_wave {/tb_rtl_suite/lane0_accum}
add_wave {/tb_rtl_suite/lane0_accum}
log_wave {/tb_rtl_suite/lane7_accum}
add_wave {/tb_rtl_suite/lane7_accum}
log_wave {/tb_rtl_suite/activated_value}
add_wave {/tb_rtl_suite/activated_value}
log_wave {/tb_rtl_suite/checked_values}
add_wave {/tb_rtl_suite/checked_values}
run all
save_wave_config {waveconfigs/output_conv2_2group_simulation.wcfg}
quit
