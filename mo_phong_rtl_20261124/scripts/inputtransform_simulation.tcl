set cfg [current_wave_config]
if {$cfg eq ""} {create_wave_config}
log_wave {/tb_rtl_suite/clk}
add_wave {/tb_rtl_suite/clk}
log_wave {/tb_rtl_suite/host}
add_wave {/tb_rtl_suite/host}
log_wave {/tb_rtl_suite/chunks}
add_wave {/tb_rtl_suite/chunks}
log_wave {/tb_rtl_suite/load_busy}
add_wave {/tb_rtl_suite/load_busy}
log_wave {/tb_rtl_suite/dut/chunk_latch}
add_wave {/tb_rtl_suite/dut/chunk_latch}
log_wave {/tb_rtl_suite/dut/write_pos}
add_wave {/tb_rtl_suite/dut/write_pos}
log_wave {/tb_rtl_suite/dut/load_addr}
add_wave {/tb_rtl_suite/dut/load_addr}
log_wave {/tb_rtl_suite/dut/payload_latch}
add_wave {/tb_rtl_suite/dut/payload_latch}
log_wave {/tb_rtl_suite/loaded_int8}
add_wave {/tb_rtl_suite/loaded_int8}
log_wave {/tb_rtl_suite/loaded_pixels}
add_wave {/tb_rtl_suite/loaded_pixels}
log_wave {/tb_rtl_suite/digest}
add_wave {/tb_rtl_suite/digest}
run all
save_wave_config {waveconfigs/inputtransform_simulation.wcfg}
quit
