#!/bin/sh
cd "$(dirname "$0")"
echo "Ouvre http://localhost:8000 dans ton navigateur."
(command -v xdg-open >/dev/null && xdg-open http://localhost:8000) || (command -v open >/dev/null && open http://localhost:8000) &
python3 -m http.server 8000
