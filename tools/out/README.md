`board_kicad7.kicad_pcb` is the board as generated in the cloud by `tools/build_pcb.py` + `finalize.py`
(KiCad 7 format, zones filled, DRC in `docs/drc_report_kicad7.txt`). It is upgraded to KiCad 10 on the PC
(`kicad-cli pcb upgrade`) and copied over `UHF_Varactor_Phase_Shifter.kicad_pcb`; this file is then removed.
