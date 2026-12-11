cd /home/claude/r
: > logs/r1b.log
for R in 30 60 90; do
  for A in A B; do
    NATRIUM_TURBINE_RESTART_MIN=$R ARCHITECTURE=$A CAMPUS_HALLS=8 timeout 3000 python3 fp_harness.py g5_gfm runs_${A}_h8_gfm logs/r1b_${A}_${R}.json 92,S7a 2>&1 | grep -av "^<" | tail -1 | sed "s/^/restart $R min arch $A: /" >> logs/r1b.log
  done
done
ARCHITECTURE=A CAMPUS_HALLS=8 timeout 3000 python3 fp_harness.py g5_gfm runs_A_h8_gfm logs/r1b_A_base.json 92,S7a 2>&1 | grep -av "^<" | tail -1 | sed "s/^/published arch A: /" >> logs/r1b.log
echo DONE >> logs/r1b.log
