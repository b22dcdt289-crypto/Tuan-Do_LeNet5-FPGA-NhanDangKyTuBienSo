`timescale 1ns/1ps
// End-to-end RTL protocol test: UART bytes -> FPGA -> validated 25-byte reply.
// Checks 16 glyphs from two complete independent input plates and CRC recovery.
module tb_uart_latest;
    localparam integer DIV=10, SAMPLES=27;
    reg clk=0, rx=1;
    wire tx,led0,led1,led2;
    always #10 clk=~clk;
    LiveDe10UartBoard #(.UART_DIV(DIV)) dut(.MAX10_CLK1_50(clk),.UART_RX(rx),.UART_TX(tx),.LEDR0(led0),.LEDR1(led1),.LEDR2(led2));
    reg [7:0] images [0:SAMPLES*784-1];
    reg [7:0] expected_raw [0:SAMPLES-1], expected_pred [0:SAMPLES-1], expected_accept [0:SAMPLES-1];
    reg [15:0] expected_q15 [0:SAMPLES-1];
    reg [31:0] expected_digest [0:SAMPLES-1];
    reg [7:0] response [0:24];
    reg [7:0] expected_second[0:SAMPLES-1],expected_third[0:SAMPLES-1],expected_bin[0:SAMPLES-1];
    reg [15:0] expected_q2[0:SAMPLES-1],expected_q3[0:SAMPLES-1],expected_support[0:SAMPLES-1];
    reg [15:0] expected_probabilities[0:SAMPLES*30-1];
    integer probability_index,probabilities_checked=0,sample;
    always @(posedge clk)if(dut.control_state==11)begin
      for(probability_index=0;probability_index<30;probability_index=probability_index+1)begin
        if(dut.probability_q15[probability_index]!==expected_probabilities[sample*30+probability_index])$fatal(1,"Q15_NORMALIZER_MISMATCH sample=%0d class=%0d",sample,probability_index);
        probabilities_checked=probabilities_checked+1;
      end
    end
    reg [15:0] send_crc,resp_crc;
    reg [7:0] sampled_byte;
    reg all_accepted;
    integer pos,round,i,received_count=0;
    reg [31:0] measured_cycles;
    time plate_start;

    function automatic [15:0] crc_byte(input [15:0] crc_in,input [7:0] value);
        reg [15:0] c; integer k;
        begin c=crc_in^{value,8'h00}; for(k=0;k<8;k=k+1)c=c[15]?(c<<1)^16'h1021:c<<1;crc_byte=c;end
    endfunction
    task automatic send_uart(input [7:0] value);
        integer bitidx;
        begin
            @(negedge clk);rx=0;repeat(DIV) @(negedge clk);
            for(bitidx=0;bitidx<8;bitidx=bitidx+1) begin rx=value[bitidx];repeat(DIV) @(negedge clk);end
            rx=1;repeat(DIV) @(negedge clk);
        end
    endtask
    task automatic send_crc_byte(input [7:0] value);
        begin send_crc=crc_byte(send_crc,value);send_uart(value);end
    endtask
    task automatic send_packet(input integer glyph,input [7:0] frame,input [7:0] index,input bit corrupt);
        integer n;
        begin
            send_crc=16'hffff;
            send_crc_byte(8'ha5);send_crc_byte(8'h01);send_crc_byte(frame);send_crc_byte(index);
            for(n=0;n<784;n=n+1)send_crc_byte(images[glyph*784+n]);
            send_uart(send_crc[15:8]);send_uart(corrupt?(send_crc[7:0]^8'h01):send_crc[7:0]);
        end
    endtask
    task automatic recv_uart(output reg [7:0] value);
        integer bitidx;
        begin
            @(negedge tx);repeat(DIV/2) @(posedge clk);
            if(tx!==0)$fatal(1,"UART bad start");
            for(bitidx=0;bitidx<8;bitidx=bitidx+1)begin repeat(DIV) @(posedge clk);value[bitidx]=tx;end
            repeat(DIV) @(posedge clk);if(tx!==1)$fatal(1,"UART bad stop");
        end
    endtask
    task automatic recv_packet;
        integer n;
        begin
            for(n=0;n<25;n=n+1)begin recv_uart(sampled_byte);response[n]=sampled_byte;end
            resp_crc=16'hffff;
            for(n=2;n<=22;n=n+1)resp_crc=crc_byte(resp_crc,response[n]);
            if(response[0]!==8'h5a || response[1]!==8'ha5)$fatal(1,"bad response sync");
            if({response[23],response[24]}!==resp_crc)$fatal(1,"bad response CRC got=%h expected=%h",{response[23],response[24]},resp_crc);
            received_count=received_count+1;
        end
    endtask
    task automatic transaction(input integer glyph,input [7:0] frame,input [7:0] index,input bit corrupt);
        begin
            fork
                send_packet(glyph,frame,index,corrupt);
                recv_packet();
            join
            if(response[2]!==frame || response[3]!==index)$fatal(1,"response frame/position mismatch");
            if(corrupt)begin
                if(response[4]!==1 || response[5]!==0)$fatal(1,"corrupt request not rejected");
                $display("UART_BAD_CRC_REJECTED frame=%0d position=%0d",frame,index);
            end else begin
                if(response[4]!==0)$fatal(1,"valid request status=%0d",response[4]);
                if(response[6]!==expected_raw[glyph] || response[10]!==expected_pred[glyph])
                    $fatal(1,"class mismatch glyph=%0d raw=%0d/%0d pred=%0d/%0d",glyph,response[6],expected_raw[glyph],response[10],expected_pred[glyph]);
                if(response[5][0]!==expected_accept[glyph][0])$fatal(1,"accept mismatch glyph=%0d",glyph);
                if({response[12],response[11]}!==expected_q15[glyph])
                    $fatal(1,"top1 q15 mismatch glyph=%0d got=%0d expected=%0d",glyph,{response[12],response[11]},expected_q15[glyph]);
                if(response[13]!==expected_second[glyph] || response[16]!==expected_third[glyph])$fatal(1,"TOP23_CLASS_MISMATCH");
                if({response[15],response[14]}!==expected_q2[glyph] || {response[18],response[17]}!==expected_q3[glyph])$fatal(1,"TOP23_PROBABILITY_MISMATCH");
                if(response[7]!==expected_bin[glyph] || {response[9],response[8]}!==expected_support[glyph])$fatal(1,"CALIBRATION_METADATA_MISMATCH");
                if(response[10]==response[13] || response[10]==response[16] || response[13]==response[16])
                    $fatal(1,"duplicate top3 glyph=%0d",glyph);
                if(index==2 && (response[10]<10 || response[13]<10 || response[16]<10))$fatal(1,"invalid letter top3");
                if(index!=2 && (response[10]>=10 || response[13]>=10 || response[16]>=10))$fatal(1,"invalid digit top3");
                if(dut.input_digest!==expected_digest[glyph])$fatal(1,"input digest mismatch glyph=%0d got=%0d expected=%0d",glyph,dut.input_digest,expected_digest[glyph]);
                all_accepted=all_accepted&&expected_accept[glyph][0];
                if(response[5][1]!==((index==7)&&all_accepted))$fatal(1,"plate accept mismatch glyph=%0d",glyph);
                measured_cycles={response[22],response[21],response[20],response[19]};
                if(measured_cycles==0 || measured_cycles>52000)$fatal(1,"unexpected core cycles %0d",measured_cycles);
                $display("UART_GLYPH_OK frame=%0d position=%0d raw=%0d pred=%0d q15=%0d accepted=%0d cycles=%0d",frame,index,response[6],response[10],{response[12],response[11]},response[5][0],measured_cycles);
            end
            repeat(100) @(negedge clk);
        end
    endtask

    initial begin
        $readmemh("vectors/images_u8.hex",images);
        $readmemh("vectors/second.hex",expected_second);$readmemh("vectors/third.hex",expected_third);
        $readmemh("vectors/bin.hex",expected_bin);$readmemh("vectors/support.hex",expected_support);
        $readmemh("vectors/q2.hex",expected_q2);$readmemh("vectors/q3.hex",expected_q3);
        $readmemh("vectors/probabilities_q15.hex",expected_probabilities);
        $readmemh("vectors/raw.hex",expected_raw);
        $readmemh("vectors/pred.hex",expected_pred);
        $readmemh("vectors/accept.hex",expected_accept);
        $readmemh("vectors/q1.hex",expected_q15);
        $readmemh("vectors/digest.hex",expected_digest);
        repeat(66000) @(negedge clk);
        for(round=0;round<2;round=round+1)begin
            all_accepted=1;
            plate_start=$time;
            for(pos=0;pos<8;pos=pos+1)begin
                sample=(round==0?0:16)+pos;
                transaction(sample,8'h42+round,pos,0);
            end
            $display("UART_PLATE_TIME_NS frame=%0d elapsed=%0d",8'h42+round,$time-plate_start);
            if(round==0)transaction(0,8'h55,0,1);
        end
        if(probabilities_checked!=480)$fatal(1,"MISSING_PROBABILITY_CHECKS");
        if(received_count!=17)$fatal(1,"wrong transaction count");
        $display("UART_SIM_PASS valid_glyphs=16 bad_crc=1 replies=17");$finish;
    end
    initial begin #(64'd2000000000) $fatal(1,"UART_SIM_TIMEOUT state=%0d",dut.control_state);end
endmodule
