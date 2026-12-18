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
log_wave {/tb_rtl_suite/dut/poc}
add_wave {/tb_rtl_suite/dut/poc}
log_wave {/tb_rtl_suite/dut/px}
add_wave {/tb_rtl_suite/dut/px}
log_wave {/tb_rtl_suite/dut/py}
add_wave {/tb_rtl_suite/dut/py}
log_wave {/tb_rtl_suite/dut/pool_tap}
add_wave {/tb_rtl_suite/dut/pool_tap}
log_wave {/tb_rtl_suite/dut/pool_addr}
add_wave {/tb_rtl_suite/dut/pool_addr}
log_wave {/tb_rtl_suite/dut/a_q}
add_wave {/tb_rtl_suite/dut/a_q}
log_wave {/tb_rtl_suite/pool_sum}
add_wave {/tb_rtl_suite/pool_sum}
log_wave {/tb_rtl_suite/pool_result}
add_wave {/tb_rtl_suite/pool_result}
log_wave {/tb_rtl_suite/dut/pool_idx}
add_wave {/tb_rtl_suite/dut/pool_idx}
log_wave {/tb_rtl_suite/checked_values}
add_wave {/tb_rtl_suite/checked_values}
run all
save_wave_config {waveconfigs/average_pool_current.wcfg}
quit
