open_vcd {minh_hoa_waveform/vcd/inputtransform_simulation.vcd}
log_vcd [get_objects {/tb_rtl_suite/clk}]
log_vcd [get_objects {/tb_rtl_suite/host}]
log_vcd [get_objects {/tb_rtl_suite/chunks}]
log_vcd [get_objects {/tb_rtl_suite/load_busy}]
log_vcd [get_objects {/tb_rtl_suite/dut/chunk_latch}]
log_vcd [get_objects {/tb_rtl_suite/dut/write_pos}]
log_vcd [get_objects {/tb_rtl_suite/dut/load_addr}]
log_vcd [get_objects {/tb_rtl_suite/dut/payload_latch}]
log_vcd [get_objects {/tb_rtl_suite/loaded_int8}]
log_vcd [get_objects {/tb_rtl_suite/loaded_pixels}]
log_vcd [get_objects {/tb_rtl_suite/digest}]
run all
close_vcd
quit
