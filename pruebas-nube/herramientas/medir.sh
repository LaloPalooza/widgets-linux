P=$(pgrep -u lalo -fx "qs -c ii"); C=$(pgrep -x cava)
echo "cava=$C"; top -b -n 4 -d 3 -p $P | awk -v p=$P '$1==p{print $9}' | tail -3 | tr '\n' ' '; echo
