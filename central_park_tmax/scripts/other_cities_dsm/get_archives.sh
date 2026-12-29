UA='central_park_tmax/0.1 (research)'
for s in TTN SFO SEA SDF SAT SAN PHX MCO OKC MSY MSP LAS HOU EWR DCA DFW BOS ATL PHL MIA LAX DEN MDW AUS NYC; do for y in 2025 2026; do o=zips/${s}_$y.zip
 for i in 1 2 3 4 5 6 7; do [ -s $o ] && break; curl -s -m 170 -A "$UA" "https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=DSM$s&sdate=$y-01-01T00:00Z&edate=$((y+1))-01-01T00:00Z&limit=9999&fmt=zip" -o t/z; if file t/z | grep -q Zip; then mv t/z $o; else sleep $((i*5)); fi; done
 [ -s $o ] && echo "$o $(stat -c %s $o)" || echo "FAIL $o"; sleep 2; done; done; echo END
