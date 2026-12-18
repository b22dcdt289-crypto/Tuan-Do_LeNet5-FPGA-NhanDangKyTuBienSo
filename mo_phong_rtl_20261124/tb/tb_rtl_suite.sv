`timescale 1ns/1ps
// Compare every emitted INT32 logit against the frozen Python v4 model.
// Input uses the same host chunk protocol as LiveDe10UartBoard.
module tb_rtl_suite;
    localparam integer SAMPLES=27, PIXELS=784;
    reg clk=0;
    always #10 clk=~clk;
    reg [143:0] host=0;
    wire led,valid,done,load_busy;
    wire [4:0] logit_idx,pred;
    wire signed [31:0] logit;
    wire [31:0] digest;
    wire [6:0] tag, chunks;
    OcrBenchCoreK3 #(.CONV2_CHANNELS(16),.STREAM_INPUT(1),.NUM_SAMPLES(1),
       .CORE_ENABLE_DIV2(0),.INPUT_SIZE(28),.REQUIRE_WRITE_VALID(1),
       .HOST_SOURCE(1),.GRAY_U8_INPUT(1)) dut(
       .MAX10_CLK1_50(clk),.host_source(host),.LEDR0(led),
       .logit_valid(valid),.logit_index(logit_idx),.logit_data(logit),
       .input_digest(digest),.inference_done(done),.inference_pred(pred),
       .inference_tag(tag),.stream_chunks_loaded(chunks),.stream_load_busy(load_busy));
    reg [7:0] images [0:SAMPLES*PIXELS-1];
    reg signed [31:0] expected [0:SAMPLES*30-1];
    reg [29:0] seen=0;
    reg toggle=0;
    reg [127:0] payload;
    integer sample=-1, chunk, byte_index, limit=SAMPLES, compared=0, fd, i;
    integer checked_values=0, loaded_pixels=0, kernel_i;
    reg kernel_map_ok=0;
    integer phase_fd, previous_layer=-1, previous_pool=-1;
    reg signed [31:0] best;
    integer expected_pred;

    reg signed [7:0] ref_c1 [0:SAMPLES*4056-1],ref_p1 [0:SAMPLES*1014-1];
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
        if (valid) begin
            if (sample<0 || logit_idx>=30) $fatal(1,"unexpected logit");
            if (seen[logit_idx]) $fatal(1,"duplicate logit %0d sample %0d",logit_idx,sample);
            if (logit !== expected[sample*30+logit_idx])
                $fatal(1,"LOGIT_MISMATCH sample=%0d class=%0d got=%0d expected=%0d",
                       sample,logit_idx,$signed(logit),$signed(expected[sample*30+logit_idx]));
            seen[logit_idx]=1'b1;
            compared=compared+1;
        end
    end

    initial begin
        $readmemh("vectors/images_u8.hex",images);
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
        phase_fd=$fopen("results/phase_events.csv","w");$fdisplay(phase_fd,"sample,time_ps,layer,state,cycles");
        $readmemh("vectors/logits.hex",expected);
        if ($value$plusargs("LIMIT_%d",limit)) begin end
        if (limit<1 || limit>SAMPLES) $fatal(1,"bad LIMIT");
        fd=$fopen("results/core_samples.csv","w");
        if (fd==0) $fatal(1,"cannot open result file");
        $fdisplay(fd,"sample,logits_compared,predicted,expected_class,core_cycles_50mhz,digest");
        repeat(12) @(negedge clk);
        for (sample=0; sample<limit; sample=sample+1) begin
            seen=0; compared=0;checked_values=0;loaded_pixels=0;previous_layer=-1;previous_pool=-1;
            for(chunk=0;chunk<49;chunk=chunk+1) begin
                payload=0;
                for(byte_index=0;byte_index<16;byte_index=byte_index+1)
                    payload[byte_index*8 +: 8]=images[sample*PIXELS+chunk*16+byte_index];
                toggle=~toggle;
                @(negedge clk);
                host=0; host[143]=1; host[134]=toggle; host[133:128]=chunk; host[127:0]=payload;
                wait(chunks==chunk+1 && !load_busy);
                @(negedge clk);
                host[143]=0;
            end
            repeat(5) @(negedge clk);
            host=0; host[135]=1; host[134]=toggle;
            repeat(8) @(negedge clk);
            host[135]=0;
            wait(done);
            @(negedge clk);
            if (seen!==30'h3fffffff || compared!=30)
                $fatal(1,"missing/duplicate logits sample=%0d seen=%h count=%0d",sample,seen,compared);
            if(checked_values!=7640 || loaded_pixels!=784)$fatal(1,"MISSING_STAGE_VALUES count=%0d input=%0d",checked_values,loaded_pixels);
            if(digest!==ref_digest[sample])$fatal(1,"DIGEST_MISMATCH");
            best=expected[sample*30]; expected_pred=0;
            for (i=1;i<30;i=i+1) if (expected[sample*30+i]>best) begin best=expected[sample*30+i];expected_pred=i;end
            if (pred!==expected_pred[4:0]) $fatal(1,"PRED_MISMATCH sample=%0d got=%0d expected=%0d",sample,pred,expected_pred);
            $fdisplay(fd,"%0d,%0d,%0d,%0d,%0d,%0d",sample,compared,pred,expected_pred,dut.cycles,digest);
            $fflush(fd);
            $display("GLYPH_OK sample=%0d logits=%0d pred=%0d cycles=%0d digest=%0d",sample,compared,pred,dut.cycles,digest);
            repeat(12) @(negedge clk);
        end
        $fclose(fd);$fclose(phase_fd);
        $display("SIM_PASS samples=%0d logits=%0d all_intermediate_tensors_checked=1",limit,limit*30);
        $finish;
    end
    initial begin #(64'd2000000000) $fatal(1,"SIM_TIMEOUT state=%0d sample=%0d chunk=%0d",dut.state,sample,chunk); end
endmodule
