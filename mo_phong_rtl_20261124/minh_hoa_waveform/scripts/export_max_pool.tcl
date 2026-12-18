open_vcd {minh_hoa_waveform/vcd/max_pool.vcd}
log_vcd [get_objects {/tb_max_pool_reference/clk}]
log_vcd [get_objects {/tb_max_pool_reference/valid_in}]
log_vcd [get_objects {/tb_max_pool_reference/a}]
log_vcd [get_objects {/tb_max_pool_reference/b}]
log_vcd [get_objects {/tb_max_pool_reference/c}]
log_vcd [get_objects {/tb_max_pool_reference/d}]
log_vcd [get_objects {/tb_max_pool_reference/valid_out}]
log_vcd [get_objects {/tb_max_pool_reference/maximum}]
log_vcd [get_objects {/tb_max_pool_reference/checked}]
run all
close_vcd
quit
