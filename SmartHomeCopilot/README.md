# AI Hand Gesture Smart Home Copilot

Local Wi-Fi project: React dashboard → FastAPI → HTTP → ESP32. Laptop OpenCV camera → MediaPipe landmarks → rule-based gesture classification → same HTTP command handler. No MQTT, Firebase or custom model training.

## 1. Requirements
Windows instructions below; Python 3.11 (64-bit) recommended, Node.js 22 LTS, Arduino IDE with ESP32 board package, DHT sensor library by Adafruit (and Adafruit Unified Sensor), ESP32Servo. Use a trusted private 2.4 GHz Wi-Fi network with client-to-client access. Do not expose these unauthenticated APIs to the internet.

## 2. Start in simulation mode
Extract ZIP and open the SmartHomeCopilot folder in VS Code. In PowerShell terminal 1:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
cd backend
..\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
```

In terminal 2 (project root):

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dashboard shows SIMULATION, sample sensor readings, and working simulated device states. Click Start camera to use the laptop camera; close other apps using the webcam. Allow OS camera permission. Stop camera when finished. On macOS/Linux use `python3.11 -m venv .venv`, `.venv/bin/python`, `cp` instead of Copy-Item, and the corresponding relative paths.

## 3. Connect real ESP32
Open firmware/smart_home/smart_home.ino in Arduino IDE. Replace SSID and PASSWORD, select your ESP32 board and port, upload. Serial Monitor 115200 baud shows the actual IP. Wiring:

| Output | GPIO |
|---|---|
| Room simple LED (220–330 ohm series resistor) | 5 |
| AC RGB indicator | 4 |
| DHT11 data | 21 |
| Servo signal | 18 |
| L298N IN1 / IN2 | 16 / 17 |

Servo: 60° closed, 0° open, 50 Hz, 1000–2000 µs. Fan driver ENA enabled. Use adequately rated regulated servo and motor supplies, shared ground, no motor current through GPIO. Do not assume laptop USB can power both motors. GPIO5 is a strapping pin on classic ESP32; disconnect LED temporarily if boot/upload fails. The RGB indicator must have appropriate current limiting. The AC is an indicator only. Firmware starts LEDs/fan off and gate closed. Fan request pauses for one second after gate movement then resumes; fan status represents requested state, not instantaneous motion. This does not solve inadequate power or mechanical binding.

Test ESP32 independently in PowerShell (replace IP):

```powershell
Invoke-RestMethod http://192.168.1.105/status
Invoke-RestMethod -Method Post http://192.168.1.105/light/on
Invoke-RestMethod -Method Post http://192.168.1.105/light/off
```

Then edit backend/.env: set MOCK_MODE=false and ESP32_URL=http://YOUR_ACTUAL_IP. Restart backend (Ctrl+C, repeat uvicorn command). Test manual dashboard controls before gestures. If Wi-Fi IP changes update .env and restart. Firmware waits for Wi-Fi at startup; check credentials if it prints dots indefinitely.

## 4. Gesture guide
Hold a single hand steadily for about 0.7 seconds. Thumb up/down must be vertical; use palm facing camera and good lighting. For numbered gestures fold the thumb and unused fingers. For four fingers fold thumb; open palm extend all five. Release hand or show another stable gesture before repeating. Unknown patterns do nothing. Thresholds in backend/gesture.py may need calibration on your camera. Commands are explicit, not toggles.

| Gesture | Action |
|---|---|
| Thumbs up / down | Light on / off |
| Two fingers / index only | Fan on / off |
| Three / four fingers | AC on / off |
| Open palm / fist | Gate open / close |

## 5. Phone access
On Windows use `ipconfig` to find laptop Wi-Fi IPv4. On phone open http://LAPTOP_IP:5173 (same Wi-Fi, allow private-network firewall access to Node and Python as necessary). Camera is the laptop webcam, streamed to the dashboard; phone is a controller/viewer. No phone camera permission needed. Do not use localhost on phone.

Optional production-style local serving: run `npm run build` inside frontend, restart backend, then open http://localhost:8000 or http://LAPTOP_IP:8000. No separate Node server is needed after build.

## 6. Troubleshooting / verification
- API docs: http://localhost:8000/docs. GET /api/status; POST /api/command with JSON such as {"device":"fan","action":"on"}.
- If backend offline, verify uvicorn is running and port 8000 available. If ESP32 offline, verify actual IP and same network; guest networks often isolate clients.
- If MediaPipe cannot install, use 64-bit Python 3.11, not newest Python. Pinned packages are intended for legacy MediaPipe Hands API.
- If camera fails, close other webcam applications or change CAMERA_INDEX in .env and restart backend.
- If gate fails, disconnect motor power safely and test servo alone; verify regulated power and common ground. No LED PWM is used.
- Sensor null means no valid DHT measurement; inspect wiring. States are commanded states, not physical feedback. Logs are in-memory only.
- Run `python -m unittest discover -s tests` from project root for included pure Python tests.

Verification at packaging: Python syntax and two pure Python tests passed. React dependencies were not available in the offline cache; frontend build, actual camera, firmware compilation and physical ESP32 integration were not verified. No credentials or installed dependencies included. Install the dependencies on your laptop.
