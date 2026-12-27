D=${EARLY_CALL_WORK:-early_call_work}; mkdir -p $D; UA='central_park_tmax/0.1 (research)'
for y in 2021 2022 2023 2024 2025 2026; do curl -s -m 60 -A "$UA" "https://mesonet.agron.iastate.edu/json/cli.py?station=KNYC&year=$y" -o $D/cli_$y.json; done; echo cli done
for m in NBS GFS NAM; do for y in 2021 2022 2023 2024 2025 2026; do
 for a in 1 2 3; do curl -s -m 170 -A "$UA" "https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py?station=KNYC&model=$m&sts=$y-01-01T00:00Z&ets=$((y+1))-01-01T00:00Z&format=csv" -o $D/mos_${m}_$y.csv; [ $(wc -l < $D/mos_${m}_$y.csv) -gt 100 ] && break; sleep 5; done; echo $m $y $(wc -l < $D/mos_${m}_$y.csv); done; done; echo DONE
