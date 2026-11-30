@echo off
echo Lancement de Porto Fiamma - L Echo Dore...
echo Ouvre http://localhost:8000 dans ton navigateur.
start http://localhost:8000
python -m http.server 8000 || py -m http.server 8000
pause
