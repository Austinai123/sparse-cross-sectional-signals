# Dataframe: `austinai123/sparse_cross_sectional_signals:minute_returns` - One-minute return panel


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T19:07:14+00:00" title="2026-12-09 19:07 UTC">2026-12-09</time></p>
```


Built by `src/build_minute_panel.py` (doit task `minute_panel`) from TAQ trades aggregated to minute bars in SQL by `src/pull_taq_minute_bars.py`, for the stocks in the sample universe. A minute with no trade carries the last price forward, up to the staleness limit in `settings.py`. Read by `src/run_lasso_day.py`.


## DataFrame Glimpse

```text
Rows: 390
Columns: 1488
$ A               <f32> null, null, -0.0004314064, 0.0034527406, 0.0
$ AA              <f32> null, 0.004263693, -0.0013063357, -0.0029431002, -0.0055755987
$ AAI             <f32> null, -0.012096774, -0.010204081, -0.0020618557, -0.007231405
$ AAP             <f32> null, null, -0.0013853613, 0.0023121387, 0.0
$ ABC             <f32> null, null, null, 0.0, 0.0008652016
$ ABG             <f32> null, null, null, null, -0.0035971224
$ ABI             <f32> null, -0.003958436, 0.003477397, null, -0.004950495
$ ABK             <f32> null, null, 0.00049079757, 0.0, 0.00024527838
$ ABM             <f32> null, null, 0.0027027028, -0.0010781671, 0.0
$ ABR             <f32> null, null, null, 0.0, 0.0
$ ABS             <f32> null, null, 0.0, 0.0012897678, 0.00042936884
$ ABT             <f32> null, 0.0008626267, -0.0015082957, 0.00064738886, -0.00043131335
$ ACC             <f32> null, null, null, null, null
$ ACF             <f32> null, 0.0021141649, -0.00042194093, 0.0, 0.00042211905
$ ACI             <f32> null, null, null, null, null
$ ACO             <f32> null, null, 0.0, null, -0.005063291
$ ACR             <f32> null, null, 0.0, null, null
$ ACS             <f32> null, 0.0011976048, -0.0003417635, 0.0013675214, -0.0029020144
$ ACV             <f32> null, null, null, 0.0, 0.0010227041
$ AD              <f32> null, null, -0.0014164306, 0.0014184397, -0.0016997167
$ ADC             <f32> null, null, null, null, null
$ ADI             <f32> null, 0.0019931663, -0.0025575447, 0.0, -0.0028490028
$ ADM             <f32> null, null, null, null, null
$ ADP             <f32> null, 0.005787037, -0.0018411968, 0.0, 0.0
$ ADS             <f32> null, null, 0.0021762785, -0.0021715527, -0.00609358
$ AEA             <f32> null, null, null, null, 0.0
$ AEC             <f32> null, null, null, null, null
$ AEE             <f32> null, null, 0.0, -0.00081933633, -0.00061500614
$ AEL             <f32> null, null, null, null, null
$ AEP             <f32> null, null, null, -0.00029533374, -0.00029542096
$ AES             <f32> null, null, 0.0022970904, 0.0, -0.0015278839
$ AET             <f32> null, null, null, null, null
$ AF              <f32> null, null, null, null, null
$ AFC             <f32> null, null, -0.0009279307, 0.0024767802, -0.002470661
$ AFG             <f32> null, null, null, -0.0009746589, 0.0022764227
$ AFL             <f32> null, 0.0012591287, 0.0010060362, 0.003517588, 0.00050075114
$ AG              <f32> null, 0.0009573959, -0.00095648016, -0.0019147918, -0.0004796163
$ AGE             <f32> null, null, null, 0.00023601604, -0.0018876828
$ AGI             <f32> null, 0.004713276, 0.00078186084, -0.00234375, -0.0031323414
$ AGL             <f32> null, null, null, null, 0.0
$ AGN             <f32> null, null, 0.0, 0.0012602394, 0.0
$ AGP             <f32> null, 0.0, 0.00080428954, null, 0.002009108
$ AGY             <f32> null, null, 0.00043243243, -0.00043224552, 0.0010810811
$ AH              <f32> null, null, null, -0.02, 0.00022675737
$ AHC             <f32> null, null, 0.0, 0.0033962263, -0.0010028833
$ AHG             <f32> null, 0.0015394088, -0.0006148171, -0.00030759766, -0.0015384615
$ AHM             <f32> null, null, -0.000617284, 0.00061766524, -0.0018518518
$ AHR             <f32> null, null, null, -0.004132231, 0.0024896266
$ AHS             <f32> null, null, null, null, null
$ AHT             <f32> null, null, null, null, 0.0
$ AIC             <f32> null, null, null, null, null
$ AIG             <f32> null, 0.0013491231, -0.0001497006, 0.0023955682, -0.00044809558
$ AIN             <f32> null, null, null, 0.0008807986, -0.00088002346
$ AIQ             <f32> null, null, 0.0, 0.0, null
$ AIR             <f32> null, null, -0.0031274434, 0.0031372549, -0.0031274434
$ AIT             <f32> null, null, null, 0.0, -0.003537736
$ AIV             <f32> null, null, -0.0013175231, 0.0018469658, -0.00052673166
$ AIZ             <f32> null, -0.00066577893, null, -0.0016655563, -0.000333667
$ AJG             <f32> null, -0.0009419152, 0.00282841, null, null
$ AKS             <f32> null, 0.0045454544, -0.0060331826, 0.0030349013, -0.0075642965
$ ALB             <f32> null, null, null, null, null
$ ALD             <f32> null, null, null, 0.0, 0.0
$ ALE             <f32> null, null, null, null, null
$ ALG             <f32> null, null, null, null, null
$ ALK             <f32> null, null, null, -0.00063979527, -0.0012804097
$ ALL             <f32> null, null, 0.00058835064, -0.00019600157, 0.00078416
$ ALO             <f32> null, null, null, null, null
$ ALV             <f32> null, 0.0, 0.0, null, 0.00042194093
$ ALX             <f32> null, null, null, null, null
$ AM              <f32> null, null, 0.0, -0.0024660912, -0.0028842192
$ AMB             <f32> null, null, null, null, null
$ AMD             <f32> null, 0.005413386, -0.005384239, 0.00492126, -0.00048971595
$ AME             <f32> null, null, 0.0, -0.001727613, -0.012114219
$ AMG             <f32> null, null, null, 0.0, null
$ AMH             <f32> null, null, -0.00067430886, 0.0031488978, -0.00089686096
$ AMN             <f32> null, null, null, null, null
$ AMR             <f32> null, null, null, 0.0, 0.0
$ AMT             <f32> null, 0.0005577245, -0.0011148272, -0.00055803574, 0.0011166945
$ AN              <f32> null, null, null, null, null
$ ANF             <f32> null, 0.002538071, -0.0018987341, -0.00042274361, -0.0009515754
$ ANH             <f32> null, -0.004821601, 0.004844961, -0.0028929606, -0.001934236
$ ANL             <f32> null, null, 0.0, null, null
$ ANN             <f32> null, null, null, -0.00048614488, -0.00097276265
$ ANT             <f32> null, null, null, 0.0015544042, 0.012674599
$ AOC             <f32> null, 0.0, 0.0038510913, 0.00042625747, -0.00042607583
$ AOS             <f32> null, null, null, null, -0.0006993007
$ AP              <f32> null, null, null, null, null
$ APA             <f32> null, null, -0.0020942409, 0.0039874082, -0.0002090301
$ APC             <f32> null, null, 0.0, 0.0016313214, -0.0020521174
$ APD             <f32> null, null, null, null, null
$ APH             <f32> null, null, -0.0014200511, null, 0.0036973835
$ APN             <f32> null, -0.01058201, 0.010695187, null, 0.0
$ ARB             <f32> null, null, -0.00079009746, null, 0.0007907222
$ ARC             <f32> null, null, 0.0, 0.0, 0.0
$ ARE             <f32> null, 0.0, 0.0, null, null
$ ARG             <f32> null, null, 0.0, -0.008076923, -0.0015509888
$ ARI             <f32> null, null, 0.0, null, null
$ ARJ             <f32> null, null, null, null, null
$ ARL             <f32> null, null, null, null, null
$ ARM             <f32> null, null, null, null, -0.0009337068
$ ARO             <f32> null, 0.0017117426, 0.0017088176, -0.0027294438, -0.00034211428
$ ARS             <f32> null, 0.0, 0.0, -0.012903226, -0.003267974
$ ARW             <f32> null, null, null, null, null
$ ASD             <f32> null, null, null, 0.0, 0.0036630037
$ ASF             <f32> null, null, 0.0, null, -0.002473207
$ ASH             <f32> null, null, null, 0.0, 0.00035714285
$ ASO             <f32> null, 0.0, 0.0, 0.00038610038, -0.00077190273
$ AT              <f32> null, -0.0049581127, 0.004982818, -0.0023935717, 0.00017137961
$ ATG             <f32> null, null, null, null, null
$ ATI             <f32> null, null, null, 0.0, 0.0015143866
$ ATK             <f32> null, null, -0.00031595575, 0.00047408344, 0.0018954352
$ ATN             <f32> null, null, 0.0, null, -0.0047393367
$ ATO             <f32> null, null, null, null, 0.0
$ ATR             <f32> null, null, -0.0019493178, 0.0, 0.0013671875
$ ATU             <f32> null, 0.0, 0.0, -0.001611279, 0.0
$ ATW             <f32> null, 0.0012111425, 0.0002016129, null, -0.0022172949
$ AV              <f32> null, null, 0.0058616647, -0.0023310024, 0.009929907
$ AVA             <f32> null, null, 0.0, 0.0005820722, null
$ AVB             <f32> null, 0.0, 0.0, -0.0033981241, -0.003409711
$ AVL             <f32> null, null, null, 0.0050068274, -0.0049818843
$ AVO             <f32> null, 0.0032770354, -0.0012562814, -0.00025157232, -0.002767992
$ AVP             <f32> null, -0.0007949126, -0.0018562715, -0.0002656748, -0.00053149083
$ AVT             <f32> null, null, null, null, null
$ AVX             <f32> null, null, null, -0.00084961765, 0.006802721
$ AVY             <f32> null, null, null, null, null
$ AW              <f32> null, null, null, null, null
$ AWA             <f32> null, null, null, null, null
$ AWR             <f32> null, null, null, null, -0.0015325671
$ AXE             <f32> null, null, -0.0017079419, -0.000285144, 0.0019965773
$ AXL             <f32> null, -0.0013582343, 0.0003400204, -0.00033990483, 0.0
$ AXP             <f32> null, -0.0009081003, -0.00018178513, -0.00018181818, 0.0
$ AXR             <f32> null, null, null, null, null
$ AYE             <f32> null, null, null, null, 0.0
$ AYI             <f32> null, null, -0.003327787, -0.003338898, -0.0033500837
$ AZO             <f32> null, -0.0012323549, -0.001794728, 0.00078660523, -0.00011228385
$ AZR             <f32> null, null, null, null, null
$ AZZ             <f32> null, null, null, null, null
$ B               <f32> null, null, null, null, null
$ BA              <f32> null, -0.0024, -0.0004009623, 0.0014039311, -0.0014019627
$ BAC             <f32> null, 0.0021910605, -0.0010931351, 0.0008754651, 0.0015307238
$ BAX             <f32> null, null, 0.0, -0.0018181818, 0.0009541157
$ BBA             <f32> null, null, 0.0, null, -0.005769231
$ BBG             <f32> null, null, null, -0.0016835016, null
$ BBT             <f32> null, null, -0.0014381591, null, null
$ BBW             <f32> null, null, null, null, null
$ BBX             <f32> null, null, null, null, 0.0
$ BBY             <f32> null, 0.001393971, -0.0006960153, 0.00069650006, -0.0017400383
$ BC              <f32> null, null, -0.001447178, 0.001863354, 0.0006199628
$ BCF             <f32> null, null, null, null, null
$ BCO             <f32> null, null, 0.0, -0.006084656, 0.0
$ BCR             <f32> null, null, -0.00046446818, 0.000464684, -0.0037157454
$ BDC             <f32> null, null, -0.00044843048, 0.00044863168, -0.00044843048
$ BDK             <f32> null, null, null, null, -0.00092378753
$ BDX             <f32> null, null, 0.00072124053, -0.00072072074, -0.0010818609
$ BDY             <f32> null, null, 0.0, -0.005717916, -0.0031948881
$ BE              <f32> null, null, null, null, 0.0039421814
$ BEC             <f32> null, null, 0.0010718113, -0.004282655, -0.00076804915
$ BED             <f32> null, null, -0.0022132054, 0.0044362294, null
$ BEN             <f32> null, null, null, -0.0008668015, 0.0010121458
$ BER             <f32> null, 0.000215378, 0.0012919897, -0.0012903226, 0.002799311
$ BEV             <f32> null, null, null, null, null
$ BEZ             <f32> null, 0.0, 0.0, 0.00037037037, -0.00037023326
$ BFS             <f32> null, null, null, 0.0024725276, -0.0024664293
$ BGC             <f32> null, null, null, null, -0.00464756
$ BGG             <f32> null, 0.0012437811, -0.0027329193, null, 0.0
$ BGP             <f32> null, -0.0024711697, -0.00082576385, null, 0.0
$ BHE             <f32> null, null, 0.0012515645, -0.00125, null
$ BHI             <f32> null, null, null, null, -0.001447178
$ BHS             <f32> null, 0.00030441402, 0.0006086427, null, null
$ BID             <f32> null, null, null, 0.0011267606, 0.0005627462
$ BJ              <f32> null, -0.00035984168, -0.0003599712, 0.0, 0.0
$ BJS             <f32> null, null, -0.0006758279, 0.0024797115, -0.002248707
$ BK              <f32> null, null, 0.0012288786, 0.0, 0.0012273703
$ BKE             <f32> null, null, null, null, null
$ BKH             <f32> null, null, null, null, 0.0
$ BKI             <f32> null, null, null, null, -0.004032258
$ BKS             <f32> null, null, null, 0.0016155089, -0.0038709678
$ BLC             <f32> null, null, -0.0031274434, null, 0.00039215686
$ BLI             <f32> null, 0.0008764242, 0.008756568, 0.0, -0.010416667
$ BLK             <f32> null, null, 0.0, null, null
$ BLL             <f32> null, null, null, null, null
$ BLS             <f32> null, null, -0.002189781, -0.00036576446, 0.0
$ BLT             <f32> null, -0.0011494253, -0.002301496, -0.002306805, 0.0
$ BMC             <f32> null, null, null, null, 0.0005988024
$ BMM             <f32> null, null, null, null, -0.0051020407
$ BMR             <f32> null, null, null, -0.0019047619, null
$ BMS             <f32> null, null, null, null, null
$ BMY             <f32> null, null, null, null, 0.0
$ BN              <f32> null, null, null, 0.0, -0.0020385052
$ BNE             <f32> null, null, null, null, null
$ BNI             <f32> null, -0.0004415986, 0.00066269055, -0.00066225167, 0.00066269055
$ BNK             <f32> null, null, null, null, null
$ BNT             <f32> null, null, null, 0.0009250694, null
$ BOH             <f32> null, null, 0.0, 0.0006060606, 0.0
$ BOL             <f32> null, null, 0.0, -0.00031670625, null
$ BOW             <f32> null, null, null, null, null
$ BOY             <f32> null, null, null, null, null
$ BR              <f32> null, null, null, null, null
$ BRC             <f32> null, null, null, null, -0.0013540961
$ BRE             <f32> null, 0.002026856, null, -0.002528445, null
$ BRL             <f32> null, null, null, null, 0.0020066889
$ BRO             <f32> null, null, null, null, null
$ BRW             <f32> null, null, null, null, null
$ BRY             <f32> null, null, null, null, 0.0
$ BSC             <f32> null, null, 0.0, 0.0011850682, 0.0004931939
$ BSG             <f32> null, -0.003125, 0.0031347962, -0.00625, -0.003144654
$ BSX             <f32> null, -0.00029146022, 0.002915452, -0.002616279, -0.0020402216
$ BTH             <f32> null, null, -0.00035014006, 0.0, -0.0017513135
$ BTU             <f32> null, null, -0.00013180441, 0.0, null
$ BUD             <f32> null, null, null, -0.001194981, -0.0001994018
$ BVC             <f32> null, null, null, 0.0, null
$ BW              <f32> null, null, null, null, null
$ BWA             <f32> null, null, null, null, null
$ BWS             <f32> null, null, null, -0.0017301039, -0.0017331023
$ BXC             <f32> null, null, 0.0, -0.0036363637, null
$ BXG             <f32> null, null, null, null, null
$ BXP             <f32> null, null, 0.0, 0.0, -0.0019258546
$ BXS             <f32> null, null, null, -0.00042176296, 0.0
$ BYD             <f32> null, null, 0.0022779044, -0.0025252525, 0.0020253165
$ BZ              <f32> null, null, null, null, null
$ BZH             <f32> null, 0.00095133553, -0.00087732123, 0.0004390458, 0.0
$ C               <f32> null, 0.0018695472, -0.0022807382, -0.0004156276, 0.0
$ CA              <f32> null, null, null, 0.0033557047, -0.0013377926
$ CAB             <f32> null, null, 0.0, 0.0, -0.009786477
$ CAE             <f32> null, null, null, null, -0.002538071
$ CAG             <f32> null, -0.0003423485, -0.0037671232, 0.0017188037, 0.0010295127
$ CAH             <f32> null, null, null, -0.00035984168, 0.0
$ CAI             <f32> null, null, 0.0, -0.001754386, -0.0006390797
$ CAL             <f32> null, -0.003322259, 0.004166667, -0.009958507, 0.001676446
$ CAM             <f32> null, 0.0017188693, 0.00095328887, -0.00038095238, -0.0009527439
$ CAO             <f32> null, null, 0.0, -0.000630517, -0.0006309148
$ CAT             <f32> null, null, null, 0.0010605579, 0.00063566054
$ CB              <f32> null, null, null, null, null
$ CBC             <f32> null, null, 0.0, null, null
$ CBG             <f32> null, null, null, null, -0.0006079027
$ CBH             <f32> null, -0.00063979527, -0.0014404609, -0.0009616926, 0.0
$ CBK             <f32> null, null, null, null, null
$ CBL             <f32> null, null, 0.000276434, 0.00041453642, -0.00013812154
$ CBM             <f32> null, null, null, null, null
$ CBR             <f32> null, null, null, null, -0.0010822511
$ CBT             <f32> null, null, 0.0, 0.0, null
$ CBU             <f32> null, null, null, null, -0.004876219
$ CC              <f32> null, null, null, null, null
$ CCC             <f32> null, null, null, null, 0.0
$ CCE             <f32> null, 0.0004789272, -0.0014360938, 0.0009587728, null
$ CCI             <f32> null, null, null, null, -0.00060753344
$ CCK             <f32> null, null, null, null, null
$ CCU             <f32> null, null, 0.0006148171, -0.009831029, -0.0018616196
$ CD              <f32> null, null, null, null, 0.0
$ CDI             <f32> null, null, null, null, null
$ CDL             <f32> null, null, null, null, null
$ CDN             <f32> null, 0.0007535795, 0.0, 0.0, 0.0
$ CDR             <f32> null, null, null, 0.0, -0.003533569
$ CDX             <f32> null, null, null, 0.0, null
$ CEC             <f32> null, null, 0.0002594707, -0.0010376135, 0.0
$ CEG             <f32> null, null, 0.0002320724, 0.0006960557, -0.00046371436
$ CEI             <f32> null, null, 0.0, null, -0.0027948574
$ CEN             <f32> null, null, -0.0028280544, 0.0, null
$ CEY             <f32> null, null, null, null, null
$ CFB             <f32> null, null, null, -0.0006980803, null
$ CFC             <f32> null, 0.0, -0.0006100943, -0.0018868971, 0.00083402835
$ CFI             <f32> null, null, 0.0, null, null
$ CFR             <f32> null, null, -0.0010517458, null, null
$ CG              <f32> null, -0.00377877, 0.0037931034, null, -0.0048093437
$ CGC             <f32> null, null, null, null, null
$ CGI             <f32> null, -0.002337619, null, -0.0008368201, -0.0023450586
$ CGX             <f32> null, null, null, null, null
$ CHB             <f32> null, null, null, 0.0033333334, -0.007475083
$ CHD             <f32> null, 0.0033742331, 0.0003057169, null, null
$ CHE             <f32> null, null, null, null, null
$ CHG             <f32> null, null, 0.0, null, -0.0010570824
$ CHH             <f32> null, null, null, -0.0015940489, 0.0
$ CHK             <f32> null, null, null, null, -0.00064935064
$ CHP             <f32> null, null, null, null, 0.0
$ CHS             <f32> null, 0.00022883296, -0.0002287806, 0.0, 0.0
$ CHZ             <f32> null, null, null, null, -0.0017857143
$ CI              <f32> null, 0.0020070246, 0.0015022533, 0.001875, -0.0014971928
$ CIA             <f32> null, null, null, -0.0066115703, 0.0
$ CIN             <f32> null, null, null, null, null
$ CIR             <f32> null, null, null, null, -0.004415011
$ CIT             <f32> null, null, null, null, null
$ CIX             <f32> null, null, null, null, null
$ CK              <f32> null, null, -0.0070609003, -0.006222222, 0.0
$ CKH             <f32> null, null, null, null, -0.001116279
$ CKP             <f32> null, null, 0.0, 0.0028686174, 0.00057208235
$ CKR             <f32> null, null, null, null, null
$ CL              <f32> null, null, null, 0.0016286644, 0.0040650405
$ CLC             <f32> null, null, null, 0.0, 0.0011607661
$ CLE             <f32> null, null, null, null, 0.009378085
$ CLF             <f32> null, null, null, 0.0016289961, -0.0018296401
$ CLI             <f32> null, null, 0.00044573212, -0.00044553351, null
$ CLK             <f32> null, null, null, null, null
$ CLX             <f32> null, null, 0.0, 0.0051768767, -0.0013733906
$ CMA             <f32> null, null, 0.0, 0.0, 0.0
$ CMC             <f32> null, null, null, null, 0.0010012015
$ CME             <f32> null, null, null, null, null
$ CMI             <f32> null, null, null, null, -0.0017632241
$ CMM             <f32> null, null, 0.0, null, null
$ CMN             <f32> null, null, null, null, null
$ CMO             <f32> null, 0.0, 0.0, 0.002020202, null
$ CMP             <f32> null, null, null, -0.0025795356, 0.0
$ CMS             <f32> null, -0.0019512195, -0.0048875855, 0.0, 0.0049115913
$ CMX             <f32> null, null, null, null, null
$ CNA             <f32> null, 0.00038372984, 0.0030686613, null, null
$ CNB             <f32> null, 0.0, -0.0062560155, 0.0, 0.0024213076
$ CNC             <f32> null, null, -0.0028571428, -0.0003581662, 0.0028663562
$ CNF             <f32> null, null
... (cut at 20,000 characters)
```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `austinai123/sparse_cross_sectional_signals:minute_returns`, of pipeline `austinai123/sparse_cross_sectional_signals`     |
| Where                          | `./_data/minute_panel/returns_20050105.parquet`                                                                 |
| Content                        | `sha256:5b3186548a4eab10763970d8784ad0d49f1b2ff4442bb964eb0522f2ed9c77ce` · 2,070,809 bytes · 390 rows · 1488 columns                                                               |
| Built by                       | `doit` in `austinai123/sparse_cross_sectional_signals`                                 |
| Series                         | 1488 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | One-minute return panel                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [minute_returns](../austinai123--sparse_cross_sectional_signals/minute_returns.md)                                       |
| Sources                        | NYSE TAQ (WRDS), CRSP Daily Stock File (WRDS)                                          |
| Providers                      | NYSE, CRSP                                        |
| Provider Links                 | https://www.nyse.com/market-data/historical, https://www.crsp.org/                                   |
| Tags                           | Taq, Minute Returns, Lasso Input                                             |
| Access Types                   | Subscription,Subscription                                      |
| How is data pulled?            | TAQ trades aggregated to minute bars in SQL, then differenced                                                   |
| Dataframe Path                 | `./_data/minute_panel/returns_20050105.parquet`                                                        |


**Linked Charts:**

- None


## Pipeline Manifest

| Pipeline Name                   | sparse cross sectional signals                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [austinai123/sparse_cross_sectional_signals](../../../index.md)              |
| Maintainer                      | Jarin Sutton               |
| Contributors                    | Jarin Sutton, Spyros Notis, Michal Czaplinski, Austin Ai |
| Repository                     | https://github.com/Austinai123/sparse-cross-sectional-signals                  |
| Pipeline Web Page               | <a href="file:///C:/Users/wsq/Desktop/Uchicago/Finm32800/sparse-cross-sectional-signals/docs/index.html">Pipeline Web Page</a> |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [austinai123/sparse_cross_sectional_signals:cik_link](../../dataframes/austinai123--sparse_cross_sectional_signals/cik_link.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_8k](../../dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_8k_by_permno](../../dataframes/austinai123--sparse_cross_sectional_signals/edgar_8k_by_permno.md)<br>  [austinai123/sparse_cross_sectional_signals:edgar_timestamp_check](../../dataframes/austinai123--sparse_cross_sectional_signals/edgar_timestamp_check.md)<br>  [austinai123/sparse_cross_sectional_signals:factors_daily](../../dataframes/austinai123--sparse_cross_sectional_signals/factors_daily.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration_benchmark](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_benchmark.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_concentration_by_day](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_concentration_by_day.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_month_pairs](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_month_pairs.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_persistence_summary](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_persistence_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_regression_monthly](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_monthly.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_regression_summary](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_regression_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_robust_regression_monthly](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_monthly.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_robust_regression_summary](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_robust_regression_summary.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_run_lengths](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_run_lengths.md)<br>  [austinai123/sparse_cross_sectional_signals:influence_shuffled](../../dataframes/austinai123--sparse_cross_sectional_signals/influence_shuffled.md)<br>  [austinai123/sparse_cross_sectional_signals:lasso_forecasts](../../dataframes/austinai123--sparse_cross_sectional_signals/lasso_forecasts.md)<br>  [austinai123/sparse_cross_sectional_signals:lasso_selected](../../dataframes/austinai123--sparse_cross_sectional_signals/lasso_selected.md)<br>  [austinai123/sparse_cross_sectional_signals:minute_returns](../../dataframes/austinai123--sparse_cross_sectional_signals/minute_returns.md)<br>  [austinai123/sparse_cross_sectional_signals:news_event_attrition](../../dataframes/austinai123--sparse_cross_sectional_signals/news_event_attrition.md)<br>  [austinai123/sparse_cross_sectional_signals:news_events](../../dataframes/austinai123--sparse_cross_sectional_signals/news_events.md)<br>  [austinai123/sparse_cross_sectional_signals:news_selection_panel](../../dataframes/austinai123--sparse_cross_sectional_signals/news_selection_panel.md)<br>  [austinai123/sparse_cross_sectional_signals:panel_coverage](../../dataframes/austinai123--sparse_cross_sectional_signals/panel_coverage.md)<br>  [austinai123/sparse_cross_sectional_signals:predictive_influence](../../dataframes/austinai123--sparse_cross_sectional_signals/predictive_influence.md)<br>  [austinai123/sparse_cross_sectional_signals:replication_estimates](../../dataframes/austinai123--sparse_cross_sectional_signals/replication_estimates.md)<br>  [austinai123/sparse_cross_sectional_signals:spreads_daily](../../dataframes/austinai123--sparse_cross_sectional_signals/spreads_daily.md)<br>  [austinai123/sparse_cross_sectional_signals:universe](../../dataframes/austinai123--sparse_cross_sectional_signals/universe.md)<br>  [austinai123/sparse_cross_sectional_signals:universe_attrition](../../dataframes/austinai123--sparse_cross_sectional_signals/universe_attrition.md)<br>  |


**Build Commands:**
```
doit
```

