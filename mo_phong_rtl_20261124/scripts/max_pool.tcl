set cfg [current_wave_config]
if {$cfg eq ""} {create_wave_config}
log_wave {/tb_max_pool_reference/clk}
add_wave {/tb_max_pool_reference/clk}
log_wave {/tb_max_pool_reference/valid_in}
add_wave {/tb_max_pool_reference/valid_in}
log_wave {/tb_max_pool_reference/a}
add_wave {/tb_max_pool_reference/a}
log_wave {/tb_max_pool_reference/b}
add_wave {/tb_max_pool_reference/b}
log_wave {/tb_max_pool_reference/c}
add_wave {/tb_max_pool_reference/c}
log_wave {/tb_max_pool_reference/d}
add_wave {/tb_max_pool_reference/d}
log_wave {/tb_max_pool_reference/valid_out}
add_wave {/tb_max_pool_reference/valid_out}
log_wave {/tb_max_pool_reference/maximum}
add_wave {/tb_max_pool_reference/maximum}
log_wave {/tb_max_pool_reference/checked}
add_wave {/tb_max_pool_reference/checked}
run all
save_wave_config {waveconfigs/max_pool.wcfg}
quit
