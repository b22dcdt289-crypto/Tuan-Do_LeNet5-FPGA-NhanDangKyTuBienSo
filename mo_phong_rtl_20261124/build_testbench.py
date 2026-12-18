from pathlib import Path
ROOT=Path(__file__).resolve().parent
OLD=Path(r'C:\Users\OS\Documents\Codex\2026-09-21\b-n-c-k-t-n\uart_image_link\fpga_optimization_20261116')
s=(OLD/'tb_parallel8.sv').read_text().replace('tb_parallel8','tb_rtl_suite')
s=s.replace('"LIMIT=%d"','"LIMIT_%d"')
s=s.replace('"sim_images_u8.hex"','"vectors/images_u8.hex"').replace('"sim_expected_logits.hex"','"vectors/logits.hex"')
s=s.replace('integer sample=-1, chunk, byte_index, limit=SAMPLES, compared=0, fd, i;', 'integer sample=-1, chunk, byte_index, limit=SAMPLES, compared=0, fd, i;\n    integer checked_values=0, loaded_pixels=0, kernel_i;\n    reg kernel_map_ok=0;\n    integer phase_fd, previous_layer=-1, previous_pool=-1;')
s=s.replace('    always @(posedge clk) begin\n        if (valid)', '''    reg signed [7:0] ref_c1 [0:SAMPLES*4056-1],ref_p1 [0:SAMPLES*1014-1];
    reg signed [7:0] ref_c2 [0:SAMPLES*1936-1],ref_p2 [0:SAMPLES*400-1];
    reg signed [7:0] ref_f1 [0:SAMPLES*120-1],ref_f2 [0:SAMPLES*84-1];
    reg signed [7:0] ref_input [0:SAMPLES*784-1];
    reg [31:0] ref_digest [0:SAMPLES-1];
    reg [63:0] ref_packed_w [0:7772];reg [255:0] ref_packed_b [0:32];
    wire [4:0] scheduler_state=dut.state;
    wire [2:0] active_layer=dut.layer;
    wire [4:0] output_group=dut.group_id;
    wire [7:0] active_output=dut.output_id;
    wire [12:0] feature_write_address=dut.output_addr;
    wire signed [7:0] activated_value=dut.tanh_lut[dut.selected_lut_index];
    wire signed [7:0] input_sample=dut.operand;
    wire [63:0] kernel_lanes=dut.weight_q;
    wire signed [7:0] kernel_lane0=dut.weight_q[7:0],kernel_lane7=dut.weight_q[63:56];
    wire signed [31:0] lane0_accum=dut.accum[0],lane7_accum=dut.accum[7];
    wire signed [10:0] pool_sum=dut.pool_sum;
    wire signed [7:0] pool_result=(dut.pool_sum+11'sd2)>>>2;
    wire signed [7:0] loaded_int8=dut.load_byte;
    wire [431:0] conv2_six_windows;
    genvar channel,tap;
    generate for(channel=0;channel<6;channel=channel+1)begin:window_channels
      for(tap=0;tap<9;tap=tap+1)begin:window_taps
        assign conv2_six_windows[channel*72+tap*8 +: 8]=dut.act_b[channel*169+(dut.oy+tap/3)*13+dut.ox+tap%3];
      end
    end endgenerate
    always @(posedge clk) begin
      if(sample>=0 && sample<limit)begin
        if(dut.state==1)begin
          if(dut.load_byte !== ref_input[sample*784+dut.load_addr])$fatal(1,"INPUT_TRANSFORM_MISMATCH sample=%0d addr=%0d",sample,dut.load_addr);
          loaded_pixels=loaded_pixels+1;
        end
        if(dut.state==5 && (dut.consumed_tap>=dut.taps || dut.group_id>=dut.group_count))$fatal(1,"SCHEDULER_BOUNDS");
        if(dut.state==6 && dut.output_id<dut.output_count)begin
          case(dut.layer)
            0:if(activated_value!==ref_c1[sample*4056+dut.output_addr])$fatal(1,"CONV1_MISMATCH");
            1:if(activated_value!==ref_c2[sample*1936+dut.output_addr])$fatal(1,"CONV2_MISMATCH sample=%0d group=%0d addr=%0d",sample,dut.group_id,dut.output_addr);
            2:if(activated_value!==ref_f1[sample*120+dut.output_addr])$fatal(1,"FC1_MISMATCH");
            3:if(activated_value!==ref_f2[sample*84+dut.output_addr])$fatal(1,"FC2_MISMATCH");
          endcase
          checked_values=checked_values+1;
        end
        if(dut.state==10)begin
          if(dut.layer==0 && pool_result!==ref_p1[sample*1014+dut.pool_idx])$fatal(1,"AVG_POOL1_MISMATCH sample=%0d addr=%0d",sample,dut.pool_idx);
          if(dut.layer==1 && pool_result!==ref_p2[sample*400+dut.pool_idx])$fatal(1,"AVG_POOL2_MISMATCH");
          checked_values=checked_values+1;
        end
        if(dut.busy && (previous_layer!=dut.layer || (dut.state==8 && previous_pool!=dut.layer)))begin
          $fdisplay(phase_fd,"%0d,%0t,%0d,%0d,%0d",sample,$time,dut.layer,dut.state,dut.cycles);
          previous_layer=dut.layer;if(dut.state==8)previous_pool=dut.layer;
        end
      end
    end
    always @(posedge clk) begin
        if (valid)''')
s=s.replace('        $readmemh("vectors/images_u8.hex",images);','''        $readmemh("vectors/images_u8.hex",images);
        $readmemh("vectors/input_i8.hex",ref_input);
        $readmemh("vectors/conv1.hex",ref_c1);$readmemh("vectors/pool1.hex",ref_p1);
        $readmemh("vectors/conv2.hex",ref_c2);$readmemh("vectors/pool2.hex",ref_p2);
        $readmemh("vectors/fc1.hex",ref_f1);$readmemh("vectors/fc2.hex",ref_f2);
        $readmemh("vectors/digest.hex",ref_digest);
        $readmemh("vectors/packed_weights.hex",ref_packed_w);$readmemh("vectors/packed_biases.hex",ref_packed_b);
        #1;
        for(kernel_i=0;kernel_i<7773;kernel_i=kernel_i+1)if(dut.weights_packed[kernel_i]!==ref_packed_w[kernel_i])$fatal(1,"KERNEL_PACK_MISMATCH");
        for(kernel_i=0;kernel_i<33;kernel_i=kernel_i+1)if(dut.biases_packed[kernel_i]!==ref_packed_b[kernel_i])$fatal(1,"BIAS_PACK_MISMATCH");
        kernel_map_ok=1;
        phase_fd=$fopen("results/phase_events.csv","w");$fdisplay(phase_fd,"sample,time_ps,layer,state,cycles");''')
s=s.replace('"parallel8_sim_results.csv"','"results/core_samples.csv"')
s=s.replace('            seen=0; compared=0;', '            seen=0; compared=0;checked_values=0;loaded_pixels=0;previous_layer=-1;previous_pool=-1;')
s=s.replace('            best=expected[sample*30]; expected_pred=0;', '''            if(checked_values!=7640 || loaded_pixels!=784)$fatal(1,"MISSING_STAGE_VALUES count=%0d input=%0d",checked_values,loaded_pixels);
            if(digest!==ref_digest[sample])$fatal(1,"DIGEST_MISMATCH");
            best=expected[sample*30]; expected_pred=0;''')
s=s.replace('        $fclose(fd);','        $fclose(fd);$fclose(phase_fd);')
s=s.replace('SIM_PASS samples=%0d logits=%0d','SIM_PASS samples=%0d logits=%0d all_intermediate_tensors_checked=1')
(ROOT/'tb'/'tb_rtl_suite.sv').write_text(s)
