P=$(pgrep -u lalo -fx "qs -c ii")
top -H -b -n 3 -d 3 -p $P | awk '/^top -/{n++} n==3 && $1 ~ /^[0-9]+$/ {print $12, $9}' | head -4 | tr '\n' ' '; echo
