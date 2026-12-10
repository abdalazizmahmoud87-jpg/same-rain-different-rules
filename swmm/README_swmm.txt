Same Rain, Different Rules - EPA SWMM 5.2 model (continuous simulation, 1991-2025)

Files
  SameRain_STL_1991-2025.inp  : the model (all scenarios in one file)
  stl_1991_2025.dat           : hourly rainfall, St. Louis Lambert (STL) ASOS via Iowa Environmental Mesonet,
                                SWMM user format (STL YYYY MM DD HH MM inches). Keep it in the SAME folder as the .inp.
  SameRain_STL_1991-2025.rpt  : status report from the run (continuity errors -0.005% runoff, 0.008% routing)

Scenarios (each = identical 5-ac commercial subcatchment -> its own pond -> its own outfall O_<name>)
  S_PRE    pre-development meadow, CN 71 (width calibrated so the 2-yr Type II peak = 4.87 cfs, the code release target)
  NONE     post-development, no control (85% impervious, pervious CN 74)
  EDW      Edwardsville least-cost dry pond          (storage P_EDW, rating curve Q_EDW)
  MAD      Madison Co. least-cost dry pond           (P_MAD, Q_MAD)
  MSD      MSD 2027 draft pond (WQv + CPv + Qp)      (P_MSD, Q_MSD)
  EDW_PP / MAD_PP : same ponds + porous asphalt LID "PP" on the parking (2.58 ac), roof routed onto it
  MSD_PP   porous asphalt + MSD pond downsized by the CN-modification credit
  PP_ONLY  porous asphalt, no pond

Ponds: square bottom, 3:1 side slopes; stage-area (STORAGE curves A_*) and the full multi-stage
stage-discharge (RATING curves Q_*) are exported from the design engine, so SWMM routes through the exact designed outlet.

Running in the GUI: File > Open the .inp, then Run. Report step is 5 min, so the binary .out file is ~3 GB;
for browsing in the GUI, set Options > Dates > Reporting step to 1 hour to keep it small.
